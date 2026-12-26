from datetime import timedelta
from django.conf import settings
from django.utils import timezone
from .models import Notice, Order


def notify(order, title, body=""):
    order.save()
    Notice.objects.create(order=order, title=title, body=body)


def alert(order, title):
    if settings.OPS_EMAIL:
        Notice.objects.create(
            order=order,
            title=title,
            internal=True,
            body=f"{order.number} · $299 · {order.qualifying} verified listings. Check refund status in Operations.\n{settings.ORIGIN}/desk/{order.pk}/",
        )


def paid(order, intent):
    if order.state != "Accepted":
        return
    now = timezone.now()
    if (
        order.referred_by_id
        and not Order.objects.filter(
            client=order.client, started__isnull=False
        ).exists()
    ):
        order.reward = "Pending"
    order.received_usd = 299
    order.intent = intent
    order.started = now
    order.deadline = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(
        days=30
    )
    order.state = "Active"
    notify(
        order,
        "Payment confirmed · $299",
        f"Search started {now:%b %d, %Y}. We’ll send every verified match through {(order.deadline-timedelta(days=1)):%b %d, %Y} UTC, even after the third listing.",
    )


def end(order, cancel=False):
    if order.state != "Active":
        return
    expired = timezone.now() >= order.deadline
    if not expired and not cancel:
        return
    count = order.qualifying
    if count < (3 if expired else 1):
        order.state = "Refund due"
        if order.reward != "Recorded":
            order.reward = ""
        notify(
            order,
            "Full refund due",
            f"Your search ended with {count} verified listings. A $299 refund is due.",
        )
        alert(order, "Refund triggered")
    elif expired:
        order.state = "Completed"
        if order.reward == "Pending":
            order.reward = "Eligible"
        notify(
            order,
            "Search complete",
            f"{count} verified listings delivered in 30 calendar days.",
        )
    else:
        order.state = "Canceled"
        if order.reward != "Recorded":
            order.reward = ""
        notify(
            order,
            "Search stopped early",
            "You stopped after receiving a qualifying listing. The guarantee has ended and no refund is due, subject to applicable law.",
        )


def process_refund(order):
    if order.state != "Refund due":
        return
    if not order.intent or order.received_usd != 299 or order.refunded_usd:
        order.state = "Refund review"
        order.save(update_fields=["state"])
        alert(order, "Check original payment")
        return
    if order.intent.startswith("demo_"):
        order.refund = "demo_" + order.number
        status = "succeeded"
    else:
        from stripe import StripeClient

        api = StripeClient(settings.STRIPE_KEY).v1.refunds
        result = (
            api.retrieve(order.refund)
            if order.refund
            else api.create(
                {"payment_intent": order.intent, "amount": order.received_usd * 100},
                options={"idempotency_key": "refund-" + order.intent},
            )
        )
        order.refund = result.id
        status = result.status
    if status == "succeeded":
        order.refunded_usd = order.received_usd
        order.refunded_at = timezone.now()
        order.state = "Refunded"
        notify(
            order,
            "$299 refund confirmed",
            "Your bank may take additional time to post the funds.",
        )
    elif status in ["failed", "canceled", "requires_action"]:
        order.state = "Refund review"
        alert(order, "Refund needs review")
        order.save()
    else:
        order.save()
