from django.core import signing
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.db import transaction
from desk.emailing import send_update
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
                end(Order.objects.select_for_update().get(pk=pk))
        for pk in Order.objects.filter(state="Refund due").values_list("pk", flat=True):
            try:
                with transaction.atomic():
                    o = Order.objects.select_for_update().get(pk=pk)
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
            link = ""
            if n.title == "Request accepted":
                if o.state != "Accepted":
                    n.delete()
                    continue
                token = signing.dumps(o.pk, salt="checkout")
                link = f"{settings.ORIGIN}/pay/{token}/"
                body += f"\n\n{link}"
            if n.title.startswith("Payment confirmed"):
                body += f"\n\nYour referral code: {o.client.code}\n{settings.ORIGIN}/?ref={o.client.code}\nYou may earn $20 per qualifying referral. Disclose this reward when sharing."
            if settings.SUPPORT_EMAIL:
                body = f"Support: {settings.SUPPORT_EMAIL}\n\n{body}"
            try:
                recipient = None
                if n.internal:
                    if not settings.OPS_EMAIL:
                        self.stderr.write("Set FC_OPS_EMAIL for staff alerts")
                        continue
                    recipient = settings.OPS_EMAIL
                if send_update(o, n.title, body, link=link, recipient=recipient):
                    n.sent = timezone.now()
                    n.save()
            except Exception as e:
                self.stderr.write(f"Message {pk}: {type(e).__name__}")
