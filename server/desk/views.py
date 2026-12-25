import secrets, time, re
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.core.validators import validate_email, URLValidator
from django.core.exceptions import ValidationError
from django.http import HttpResponse, Http404, FileResponse, JsonResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.db import transaction
from django.utils import timezone
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils.html import escape
from django.utils.crypto import salted_hmac
from django.contrib.auth import logout
from .models import Order, Listing, Client, Ticket, Attempt, ChatMessage
from .service import paid, notify, end


def staff(r):
    return r.user.is_active and r.user.is_superuser


def client(r):
    return Client.objects.filter(pk=r.session.get("client")).first()


@transaction.atomic
def limit(key, max_count):
    key = salted_hmac("limits", key).hexdigest()
    Attempt.objects.filter(created__lt=timezone.now() - timedelta(minutes=10)).delete()
    if Attempt.objects.filter(key=key).count() >= max_count:
        return True
    Attempt.objects.create(key=key)
    return False


def login(r):
    if r.method == "POST":
        email = r.POST.get("email", "").strip().lower()
        if limit("login" + r.META["REMOTE_ADDR"], 20):
            return HttpResponse("Try again in ten minutes.", status=429)
        if email:
            try:
                validate_email(email)
            except ValidationError:
                return HttpResponse("Invalid email.", status=400)
            if limit(email, 4):
                return HttpResponse("Try again in ten minutes.", status=429)
            pin = str(secrets.randbelow(10**8)).zfill(8)
            r.session["auth"] = [
                email,
                salted_hmac(email, pin).hexdigest(),
                time.time() + 600,
            ]
            send_mail(
                "FindCars sandbox sign-in",
                f"Your code is {pin}. It expires in ten minutes. Never share it.",
                settings.DEFAULT_FROM_EMAIL,
                [email],
            )
            return redirect("/login/")
        email, digest, expiry = r.session.get("auth", ["", "", 0])
        if expiry > time.time() and secrets.compare_digest(
            digest, salted_hmac(email, r.POST.get("pin", "")).hexdigest()
        ):
            dest = r.session.get("after_login", "/desk/")
            ref = r.session.get("ref", "")
            r.session.flush()
            r.session["ref"] = ref
            r.session["client"] = Client.objects.get_or_create(email=email)[0].pk
            return redirect(dest)
        messages.error(r, "Incorrect or expired code.")
    return render(r, "portal.html", {"login": True, "verify": r.session.get("auth")})


@require_POST
def leave(r):
    logout(r)
    return redirect("/")


def desk(r, pk=None):
    c = client(r)
    admin = staff(r)
    if not admin and not c:
        return redirect("/login/")
    orders = Order.objects.select_related("client").order_by("-id")
    data = {
        "admin": admin,
        "customer": c,
        "origin": settings.ORIGIN,
        "demo": not settings.STRIPE_KEY,
    }
    if not admin:
        orders = orders.filter(client=c)
        data["tickets"] = Ticket.objects.filter(client=c).order_by("-pk")
        data["earned"] = (
            20 * c.invites.filter(reward__in=["Eligible", "Recorded"]).count()
        )
    else:
        data["stats"] = {
            s: orders.filter(state=s).count()
            for s in [
                "Review",
                "Accepted",
                "Active",
                "Completed",
                "Refund due",
                "Refund review",
                "Refunded",
                "Canceled",
            ]
        }
        data["tickets"] = Ticket.objects.filter(resolved=False)
        data["gross"] = (
            299 * orders.filter(started__isnull=False).exclude(state="Refunded").count()
        )
        data["due"] = 20 * orders.filter(reward="Eligible").count()
    if pk:
        data["order"] = get_object_or_404(orders, pk=pk)
    else:
        data["orders"] = orders
    return render(r, "portal.html", data)


@require_POST
@transaction.atomic
def submit(r):
    c = client(r)
    if not c:
        return redirect("/login/")
    p = r.POST
    if limit("submit" + c.email, 15):
        return HttpResponse(status=429)
    if p.get("Service") == "Contact":
        if not p.get("Message", "").strip():
            return HttpResponse(status=400)
        Ticket.objects.create(
            client=c,
            message=" · ".join(
                p.get(k, "") for k in ["Subject", "Request number", "Message"]
            ),
        )
        messages.success(r, "Message received.")
        return redirect("/desk/")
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
            and d["Full name"]
            and int(d.get("Year from", 0)) <= int(d.get("Year to", 9999))
        ):
            raise ValueError
    except (ValueError, KeyError):
        return HttpResponse("Check name, budget and years.", status=400)
    ref = (
        Client.objects.exclude(pk=c.pk)
        .filter(code=p.get("Referral code", "").strip().upper())
        .first()
    )
    o = Order(client=c, criteria=d, referred_by=ref)
    notify(
        o,
        "Request received",
        "We’ll review your requirements and availability before payment.",
    )
    return redirect("order", pk=o.pk)


@require_POST
@transaction.atomic
def act(r, pk):
    admin = staff(r)
    c = client(r)
    if not admin and not c:
        raise Http404
    o = get_object_or_404(Order, pk=pk, **({} if admin else {"client": c}))
    a = r.POST.get("action")
    end(o)
    if admin and a in ["Accept", "Decline"] and o.state == "Review":
        o.state = "Accepted" if a == "Accept" else "Declined"
        notify(
            o,
            "Request " + o.state.lower(),
            (
                "Open your account for payment."
                if a == "Accept"
                else "No payment was taken."
            ),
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
                k: r.POST.get(k, "").strip()[:100]
                for k in ["vehicle", "price", "mileage", "city", "seller"]
            }
            Listing.objects.create(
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
            notify(o, "New verified listing", f"{summary}\n{details}\nVIN {vin}\n{url}")
    elif a == "Stop" and o.state == "Active" and r.POST.get("confirm"):
        if str(o.matches.count()) != r.POST.get("count"):
            messages.error(r, "Listings changed. Review before stopping.")
        else:
            end(o, True)
    elif admin and a == "Record" and o.reward == "Eligible":
        o.reward = "Recorded"
        notify(o, "Referral recorded")
    elif not admin and a == "Pay" and o.state == "Accepted":
        if not settings.STRIPE_KEY:
            paid(o, "demo_" + o.number)
        else:
            from stripe import StripeClient

            api = StripeClient(settings.STRIPE_KEY).v1.checkout.sessions
            session = api.retrieve(o.checkout) if o.checkout else None
            back = settings.ORIGIN + f"/desk/{pk}/"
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
                                        "name": "FindCars · 30-day listing search"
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
            messages.info(r, "Awaiting signed payment confirmation.")
    return redirect("order", pk=pk)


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
            o = Order.objects.filter(checkout=s.id).first()
            if o and s.metadata.order == str(o.pk):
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
            "Sandbox · Use your account code. No real payouts.",
            html,
            flags=re.S,
        )
        c = client(r)
        if c:
            html = html.replace('id="code"', f'id="code" value="{c.code}"')
    if name in ["request-car", "contact"]:
        c = client(r)
        if not c:
            r.session["after_login"] = "/" + name + ".html"
            messages.info(r, "Sign in to start your search or contact support.")
            return redirect("/login/")
        token = secrets.token_hex(16)
        if name == "request-car":
            r.session["request_id"] = token
        html = re.sub(
            r'<p class="notice">.*?</p>',
            '<p class="notice">Sandbox · Use sample details only. No real charges.</p>',
            html,
            flags=re.S,
        )
        html = re.sub(
            r"Skip these fields.*?review your search.",
            "Your verified email will receive listing updates.",
            html,
            flags=re.S,
        )
        html = html.replace(
            'name="Email"', f'name="Email" readonly value="{escape(c.email)}"'
        )
        html = html.replace(
            'method="post">',
            f'method="post" action="/submit/"><input type="hidden" name="token" value="{token}"><input type="hidden" name="csrfmiddlewaretoken" value="{get_token(r)}">',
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
    return HttpResponse(
        html.replace('href="account.html"', 'href="/desk/"').replace(
            "<body>", "<body data-server>"
        )
    )


@require_POST
def favorite(r, pk):
    c = client(r)
    if not c or staff(r):
        raise Http404
    value = r.POST.get("value")
    if value not in ("yes", "no"):
        return HttpResponse(status=400)
    if not Listing.objects.filter(pk=pk, order__client=c).update(saved=value == "yes"):
        raise Http404
    return JsonResponse({"saved": value})


def chat(r, pk=None):
    admin = staff(r)
    c = client(r)
    if admin:
        if pk is None:
            if r.method != "GET":
                return HttpResponse(status=405)
            from django.db.models import Max

            threads = (
                Client.objects.annotate(last=Max("chatmessage__id"))
                .filter(last__isnull=False)
                .order_by("-last")
            )
            return JsonResponse({"threads": list(threads.values("id", "email"))})
        c = get_object_or_404(Client, pk=pk)
    elif not c or pk is not None:
        raise Http404
    if r.method == "POST":
        message = r.POST.get("message", "").strip()
        if not 0 < len(message) <= 1500:
            return HttpResponse(status=400)
        if limit("message" + str(admin) + str(c.pk), 80):
            return HttpResponse(status=429)
        ChatMessage.objects.create(client=c, staff=admin, text=message)
    elif r.method != "GET":
        return HttpResponse(status=405)
    rows = (
        ChatMessage.objects.filter(client=c)
        .order_by("-pk")
        .values("id", "staff", "text")[:100]
    )
    return JsonResponse({"messages": list(rows)[::-1]})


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
    return FileResponse(file.open("rb"))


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
        if r.path.startswith(("/desk/", "/login/", "/submit/", "/admin/")):
            response["Cache-Control"] = "private, no-store"
        return response
