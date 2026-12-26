from smtplib import SMTPException
import secrets, re
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.core import signing
from .emailing import send_update, prepare_photos
from django.db.models import Q, Count, Sum
from django.core.validators import validate_email, URLValidator
from django.core.exceptions import ValidationError
from django.http import HttpResponse, Http404
from django.shortcuts import redirect, render, get_object_or_404
from django.db import transaction
from django.utils import timezone
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils.html import escape
from django.utils.crypto import salted_hmac
from django.contrib.auth import logout
from .models import Order, Listing, Client, Ticket, Attempt, Notice
from .service import paid, notify, end


def staff(r):
    return r.user.is_active and r.user.is_superuser


@transaction.atomic
def limit(key, max_count):
    key = salted_hmac("limits", key).hexdigest()
    Attempt.objects.filter(created__lt=timezone.now() - timedelta(minutes=10)).delete()
    if Attempt.objects.filter(key=key).count() >= max_count:
        return True
    Attempt.objects.create(key=key)
    return False


@require_POST
def leave(r):
    logout(r)
    return redirect("/")


def desk(r, pk=None):
    if not staff(r):
        return redirect("/admin/login/?next=/desk/")
    admin = True
    orders = Order.objects.select_related("client").order_by("-id")
    data = {
        "admin": admin,
        "origin": settings.ORIGIN,
        "demo": not settings.STRIPE_KEY,
    }
    if admin:
        data["stats"] = {
            s: orders.filter(state=s).count()
            for s in [
                "Review",
                "Accepted",
                "Declined",
                "Active",
                "Completed",
                "Refund due",
                "Refund review",
                "Refunded",
                "Canceled",
            ]
        }
        data["tickets"] = Ticket.objects.filter(resolved=False)
        data["gross"] = orders.aggregate(
            value=Sum("received_usd", default=0) - Sum("refunded_usd", default=0)
        )["value"]
        data["due"] = 20 * orders.filter(reward="Eligible").count()
    if pk:
        data["order"] = get_object_or_404(orders, pk=pk)
    else:
        data["refunded"] = orders.aggregate(value=Sum("refunded_usd", default=0))[
            "value"
        ]
        data["outstanding"] = (
            299 * orders.filter(state__in=["Refund due", "Refund review"]).count()
        )
        data["recorded"] = orders.aggregate(value=Sum("bonus_usd", default=0))["value"]
        data["failed"] = Notice.objects.filter(sent=None, attempts__gte=10).count()
        q = r.GET.get("q", "").strip()[:280]
        data["q"] = q
        state = r.GET.get("state")
        if state in data["stats"]:
            orders = orders.filter(state=state)
            data["state"] = state
        if q:
            match = Q(client__email__icontains=q) | Q(referred_by__email__icontains=q)
            num = q.upper().removeprefix("FC-")
            if num.isdecimal() and len(num) < 16:
                match |= Q(pk=int(num))
            parts = q.split()
            if len(parts) == 2:
                key = parts[0].upper().removeprefix("FC-")
                match = (
                    Q(pk=int(key), client__email=parts[1].lower())
                    if key.isdecimal() and len(key) < 16
                    else Q(pk__in=[])
                )
            orders = orders.filter(match)
        data["orders"] = orders.annotate(
            total=Count("matches", filter=Q(matches__exclusion=""))
        ).select_related("referred_by")
    return render(r, "portal.html", data)


@require_POST
@transaction.atomic
def submit(r):
    p = r.POST
    email = p.get("Email", "").strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        return HttpResponse("Check your email address.", status=400)
    if limit("submit-ip" + r.META["REMOTE_ADDR"], 20) or limit("submit" + email, 8):
        return HttpResponse(status=429)
    if len(email) > 254 or p.get("website") or any(len(v) > 2000 for v in p.values()):
        return HttpResponse("Please check the length of your answers.", status=400)
    if p.get("Service") == "Contact":
        if not p.get("Message", "").strip():
            return HttpResponse(status=400)
        number = p.get("Request number", "").strip().upper()
        if number:
            pk = number.removeprefix("FC-")
            if not (
                pk.isdecimal()
                and len(pk) < 16
                and Order.objects.filter(pk=int(pk), client__email=email).exists()
            ):
                return HttpResponse(
                    "Check the request number and email together.", status=400
                )
        Ticket.objects.create(
            client=Client.objects.get_or_create(email=email)[0],
            message=" · ".join(
                p.get(k, "") for k in ["Subject", "Request number", "Message"]
            ),
        )
        return render(
            r, "notice.html", {"message": "Your sample message was received."}
        )
    if not all(
        p.get(k) == "on"
        for k in ["Accuracy", "Scope", "Completion", "Agreement", "Privacy"]
    ):
        return HttpResponse("Please confirm all terms.", status=400)
    if p.get("token") != r.session.pop("request_id", None) or not p.get("token"):
        return HttpResponse("Reload the form.", status=400)
    fields = [
        "Full name",
        "Phone",
        "Make",
        "Model",
        "Year from",
        "Year to",
        "Max mileage",
        "Budget from ($)",
        "Budget to ($)",
        "ZIP code / city",
        "Colors (comma-separated or Any)",
        "Fuel",
        "Transmission",
        "Seller type",
        "Must-have features",
        "Deal breakers (e.g. no accidents)",
        "Preferences",
    ]
    d = {k: p[k].strip() for k in fields if p.get(k, "").strip()}
    try:
        if not (
            10000 <= int(d["Budget from ($)"]) <= int(d["Budget to ($)"])
            and len(d["Full name"]) <= 120
            and int(d.get("Max mileage", 0)) >= 0
            and all(
                1900 <= int(d[k]) <= timezone.now().year + 1
                for k in ("Year from", "Year to")
                if k in d
            )
            and int(d.get("Year from", 0)) <= int(d.get("Year to", 9999))
        ):
            raise ValueError
    except (ValueError, KeyError):
        return HttpResponse("Check name, budget and years.", status=400)
    c = Client.objects.get_or_create(email=email)[0]
    ref = (
        Client.objects.exclude(pk=c.pk)
        .filter(code=p.get("Referral code", "").strip().upper())
        .first()
    )
    o, created = Order.objects.get_or_create(
        client=c, defaults={"criteria": d, "referred_by": ref}
    )
    if not created:
        return HttpResponse(
            "Use a different email for each search request. For an existing request, contact support from its original email.",
            status=409,
        )
    notify(
        o,
        "Request received",
        "We’ll review your requirements and availability before payment.",
    )
    return render(
        r,
        "notice.html",
        {
            "message": f"Request {o.number} received. After approval, we’ll email a payment link. No account needed."
        },
    )


@require_POST
@transaction.atomic
def act(r, pk):
    admin = staff(r)
    if not admin:
        raise Http404
    o = get_object_or_404(Order.objects.select_for_update(), pk=pk)
    a = r.POST.get("action")
    if a in {"Stop", "Exclude", "Record"} and not o.matches_identity(r.POST):
        return HttpResponse("Check the request number and email together.", status=400)
    end(o)
    if admin and a in ["Accept", "Decline"] and o.state == "Review":
        o.state = "Accepted" if a == "Accept" else "Declined"
        notify(
            o,
            "Request " + o.state.lower(),
            (
                "Your request was accepted. Use the private payment link below within 48 hours. One-time fee $299 (about $9.97/day)."
                if a == "Accept"
                else "No payment was taken."
            ),
        )
    elif a == "Resend" and o.state == "Accepted":
        notify(
            o,
            "Request accepted",
            "Your private payment link is valid for 48 hours. One-time fee $299 (about $9.97/day).",
        )
    elif admin and a == "Deliver" and o.state == "Active":
        vin = r.POST.get("vin", "").strip().upper()
        url = r.POST.get("url", "").strip()
        details = r.POST.get("details", "").strip()
        try:
            URLValidator(schemes=["https"])(url)
        except ValidationError:
            return HttpResponse("Use an HTTPS listing.", status=400)
        if not (
            re.fullmatch("[A-HJ-NPR-Z0-9]{17}", vin)
            and details
            and r.POST.get("verified")
            and len(url) <= 1024
        ):
            return HttpResponse("Check vehicle details.", status=400)
        if o.matches.filter(vin=vin).exists() or o.matches.filter(url=url).exists():
            messages.error(r, "Vehicle already delivered.")
        else:
            specs = {
                k: r.POST.get(k, "").strip()[:280]
                for k in ["vehicle", "price", "mileage", "city", "seller"]
            }
            if not (
                specs["vehicle"]
                and specs["city"]
                and all(
                    re.fullmatch(r"[0-9]{1,9}", specs[k]) for k in ("price", "mileage")
                )
            ):
                return HttpResponse("Check car, city, price and mileage.", status=400)
            try:
                photos = prepare_photos(r.FILES.getlist("photos"))
            except ValidationError as exc:
                return HttpResponse(exc.messages[0], status=400)
            listing = Listing.objects.create(
                order=o, vin=vin, url=url, details=details, specs=specs
            )
            summary = " · ".join(
                v
                for v in [
                    specs["vehicle"],
                    "$" + specs["price"] if specs["price"] else "",
                    specs["mileage"] + " mi" if specs["mileage"] else "",
                    specs["city"],
                    specs["seller"],
                ]
                if v
            )
            body = f"{summary}\n{details}\nVIN {vin}\n{url}\n\nVerified by phone at {timezone.now():%Y-%m-%d %H:%M} UTC. Price and availability can change.\nListings sent: {o.qualifying} · Days left: {o.days}"
            try:
                sent = send_update(
                    o, "New verified listing", body, listing=listing, photos=photos
                )
            except (OSError, SMTPException):
                sent = 0
            if not sent:
                transaction.set_rollback(True)
                return HttpResponse(
                    "Email failed. Listing not counted. Please retry.", status=502
                )
            Notice.objects.create(
                order=o,
                title="New verified listing",
                body=body,
                sent=timezone.now(),
                attempts=1,
            )
    elif a == "Exclude" and o.state in ("Active", "Completed", "Canceled"):
        reason = r.POST.get("reason", "").strip()
        if not 1 <= len(reason) <= 250:
            return HttpResponse("Document the reason for exclusion.", status=400)
        match = get_object_or_404(o.matches, pk=r.POST.get("listing"), exclusion="")
        match.exclusion = reason
        match.save(update_fields=["exclusion"])
        notify(
            o,
            "Listing count corrected",
            f"We removed VIN {match.vin} from your count. {o.qualifying} qualifying listings remain.",
        )
        if (o.state == "Completed" and o.qualifying < 3) or (
            o.state == "Canceled" and not o.qualifying
        ):
            o.state = "Active"
            end(o, cancel=True)
    elif a == "Stop" and o.state == "Active" and r.POST.get("confirm"):
        if str(o.qualifying) != r.POST.get("count"):
            messages.error(r, "Listings changed. Review before stopping.")
        else:
            end(o, True)
    elif (
        admin
        and a == "Record"
        and o.reward == "Eligible"
        and o.referred_by_id
        and o.state == "Completed"
        and not o.bonus_usd
        and o.received_usd == 299
    ):
        o.reward = "Recorded"
        o.bonus_usd = 20
        o.bonus_recorded_at = timezone.now()
        o.save(update_fields=["reward", "bonus_usd", "bonus_recorded_at"])
    return redirect("order", pk=pk)


@transaction.atomic
def pay(r, token):
    try:
        pk = signing.loads(token, salt="checkout", max_age=48 * 3600)
    except signing.BadSignature:
        return HttpResponse("Invalid or expired link. Contact support.", status=400)
    o = get_object_or_404(Order.objects.select_for_update(), pk=pk)
    if o.state == "Active" and o.checkout:
        return render(
            r,
            "notice.html",
            {
                "message": "Payment received. Your search is active. Check your email for your start date and deadline."
            },
        )
    if o.state != "Accepted":
        return render(
            r, "notice.html", {"message": "This order is not awaiting payment."}
        )
    if r.method == "POST":
        c = o.client
        if not settings.STRIPE_KEY:
            paid(o, "demo_" + o.number)
        else:
            from stripe import StripeClient

            api = StripeClient(settings.STRIPE_KEY).v1.checkout.sessions
            session = api.retrieve(o.checkout) if o.checkout else None
            back = settings.ORIGIN + r.path
            if not session or session.status == "expired":
                session = api.create(
                    dict(
                        mode="payment",
                        customer_email=c.email,
                        metadata={"order": str(pk)},
                        success_url=back,
                        cancel_url=back,
                        line_items=[
                            dict(
                                quantity=1,
                                price_data=dict(
                                    currency="usd",
                                    unit_amount=29900,
                                    product_data={
                                        "name": "FindCarsUSA · 30-day listing search"
                                    },
                                ),
                            )
                        ],
                    ),
                    options={"idempotency_key": f"checkout-{pk}-{o.checkout}"},
                )
                o.checkout = session.id
                o.save()
            if session.url:
                return redirect(session.url)
            return render(
                r,
                "notice.html",
                {"message": "Awaiting payment confirmation. Check your email."},
            )
        return render(
            r,
            "notice.html",
            {"message": "Simulated payment complete. Updates will be sent by email."},
        )
    return render(
        r,
        "notice.html",
        {
            "message": f"{o.number} · 30 days of search · One payment of $299 (about $9.97/day)",
            "pay": True,
            "order": o,
            "demo": not settings.STRIPE_KEY,
        },
    )


@csrf_exempt
@require_POST
@transaction.atomic
def webhook(r):
    if not settings.STRIPE_KEY:
        raise Http404
    import stripe

    try:
        event = stripe.Webhook.construct_event(
            r.body, r.headers.get("Stripe-Signature", ""), settings.HOOK
        )
    except (ValueError, stripe.SignatureVerificationError):
        return HttpResponse(status=400)
    if not event.livemode and event.type in [
        "checkout.session.completed",
        "checkout.session.async_payment_succeeded",
    ]:
        s = event.data.object
        if (
            s.payment_status == "paid"
            and s.amount_total == 29900
            and s.currency == "usd"
            and s.mode == "payment"
            and s.payment_intent
        ):
            o = Order.objects.select_for_update().filter(checkout=s.id).first()
            if o and s.metadata.order == str(o.pk):
                if (
                    getattr(s, "customer_email", "") or ""
                ).strip().lower() != o.client.email:
                    return HttpResponse("Checkout email mismatch", status=400)
                paid(o, s.payment_intent)
    return HttpResponse("ok")


def page(r, name="index"):
    root = settings.BASE_DIR.parent
    if name not in (
        "index",
        "contact",
        "request-car",
        "terms",
        "agreement",
        "privacy",
        "pricing",
        "referral",
        "faq",
    ):
        raise Http404
    html = (root / (name + ".html")).read_text()
    ref = r.GET.get("ref", "").upper()
    if re.fullmatch("[0-9A-F]{12}", ref):
        r.session["ref"] = ref
    if name == "referral":
        html = re.sub(
            "Preview only.*?try sharing.",
            "Sandbox · Use the code from your email. No real payouts.",
            html,
            flags=re.S,
        )
    if name in ["request-car", "contact"]:
        token = secrets.token_hex(16)
        if name == "request-car":
            r.session["request_id"] = token
        html = re.sub(
            r'<p(?: id="email-support")? class="notice">.*?</p>',
            '<p class="notice">Sandbox · Use sample details only. No real charges.</p>',
            html,
            flags=re.S,
        )
        html = re.sub(
            r"Skip these fields.*?review your search.",
            "Use a sample email address for this preview.",
            html,
            flags=re.S,
        )
        html = html.replace(
            'method="post">',
            f'method="post" action="/submit/"><input hidden name="website" autocomplete="off"><input type="hidden" name="token" value="{token}"><input type="hidden" name="csrfmiddlewaretoken" value="{get_token(r)}">',
        )
        html = html.replace("Preview Payment — $299", "Submit for review →").replace(
            'id="review"', 'class="btn" id="review"'
        )
        html = html.replace(
            'name="Referral code"',
            'name="Referral code" value="' + escape(r.session.get("ref", "")) + '"',
        )
        html = html.replace(
            "</head>", "<style>#checkout{display:none!important}</style></head>"
        ).replace("site.js?v=catalog1", "site.js?v=orders1")
    html = html.replace(
        "<head>", '<head><meta name="robots" content="noindex,nofollow">'
    )
    if settings.SUPPORT_EMAIL:
        html = html.replace("support@findcarsusa.com", escape(settings.SUPPORT_EMAIL))
    if name == "contact":
        html = html.replace("Preview Message", "Submit test message")
    return HttpResponse(html)


def asset(r, path):
    root = settings.BASE_DIR.parent
    file = (root / path).resolve()
    if (
        not file.is_relative_to(root)
        or not file.is_file()
        or file.suffix
        not in [".css", ".js", ".svg", ".webp", ".mp4", ".png", ".jpg", ".woff2"]
    ):
        raise Http404
    from django.views.static import serve

    response = serve(r, path, document_root=root)
    response["Cache-Control"] = (
        "public, max-age=86400"
        if file.suffix in (".webp", ".woff2", ".svg", ".mp4")
        else "public, max-age=300"
    )
    return response


class Gate:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, r):
        if (
            r.method == "POST"
            and r.path.startswith("/admin/")
            and not staff(r)
            and limit("staff" + r.META["REMOTE_ADDR"], 10)
        ):
            return HttpResponse("Try again in ten minutes.", status=429)
        response = self.get_response(r)
        if r.path.startswith(("/desk/", "/pay/", "/submit/", "/admin/")):
            response["Cache-Control"] = "private, no-store"
        return response
