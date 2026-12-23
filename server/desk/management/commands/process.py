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
            try:
                if send_mail(
                    f"[FindCars sandbox] {o.number} · {n.title}",
                    f"{n.body}\n\n{settings.ORIGIN}/desk/{o.pk}/",
                    settings.DEFAULT_FROM_EMAIL,
                    [o.client.email],
                ):
                    n.sent = timezone.now()
                    n.save()
            except Exception as e:
                self.stderr.write(f"Message {pk}: {type(e).__name__}")
