from django.core import signing
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.db import transaction
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from desk.models import Order, Notice
from desk.service import end, process_refund


class Command(BaseCommand):
    help = "Close expired searches, reconcile refunds and send queued notifications"

    def handle(self, **kwargs):
        for pk in Order.objects.filter(
            state="Active", deadline__lte=timezone.now()
        ).values_list("pk", flat=True):
            with transaction.atomic():
                end(Order.objects.get(pk=pk))
        for pk in Order.objects.filter(state="Refund due").values_list("pk", flat=True):
            try:
                with transaction.atomic():
                    o = Order.objects.get(pk=pk)
                    if o.state == "Refund due":
                        process_refund(o)
            except Exception as e:
                self.stderr.write(f"Refund {pk}: {type(e).__name__}")
        for pk in Notice.objects.filter(
            sent=None, retry__lte=timezone.now(), attempts__lt=10
        ).values_list("pk", flat=True)[:100]:
            with transaction.atomic():
                n = Notice.objects.filter(
                    pk=pk, sent=None, retry__lte=timezone.now()
                ).first()
                if not n:
                    continue
                n.attempts += 1
                n.retry = timezone.now() + timedelta(minutes=min(60, 2**n.attempts))
                n.save()
            o = n.order
            body = n.body
            if n.title == "Request accepted":
                if o.state != "Accepted":
                    continue
                token = signing.dumps(o.pk, salt="checkout")
                body += f"\n\n{settings.ORIGIN}/pay/{token}/"
            if n.title.startswith("Payment confirmed"):
                body += f"\n\nYour referral code: {o.client.code}\n{settings.ORIGIN}/?ref={o.client.code}\nYou may earn $20 per qualifying referral. Disclose this reward when sharing."
            if settings.SUPPORT_EMAIL:
                body += f"\n\nSupport: {settings.SUPPORT_EMAIL}"
            try:
                if send_mail(
                    f"[FindCars sandbox] {o.number} · {n.title}",
                    body,
                    settings.DEFAULT_FROM_EMAIL,
                    [o.client.email],
                ):
                    n.sent = timezone.now()
                    n.save()
            except Exception as e:
                self.stderr.write(f"Message {pk}: {type(e).__name__}")
