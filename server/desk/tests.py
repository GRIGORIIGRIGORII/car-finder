import hashlib, hmac, json, time
from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase, override_settings, Client as Browser
from django.core.management import call_command
from django.core import mail
from django.utils import timezone
from .models import Client, Order
from .service import paid


class Workflow(TestCase):
    def setUp(self):
        self.c = Client.objects.create(email="driver@example.org")
        self.ref = Client.objects.create(email="ref@example.org")
        self.o = Order.objects.create(
            client=self.c, criteria={"Make": "Toyota"}, referred_by=self.ref
        )
        self.admin = Browser()
        self.admin.force_login(User.objects.create_superuser("staff"))
        self.url = f"/desk/{self.o.pk}/action/"

    def start(self):
        self.client.post(self.url, {"action": "Pay"})
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Review")
        self.admin.post(self.url, {"action": "Accept"})
        call_command("process")
        from urllib.parse import urlsplit

        pay = urlsplit(mail.outbox[-1].body.split()[-1]).path
        self.assertTrue(pay.startswith("/pay/"))
        self.assertContains(self.client.get(pay), "Simulate payment")
        self.client.post(pay)
        self.assertContains(self.client.post(pay), "not awaiting payment")
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Active")
        self.assertEqual((self.o.deadline.date() - self.o.started.date()).days, 30)

    def deliver(self, n):
        self.admin.post(
            self.url,
            dict(
                action="Deliver",
                vin=str(n).zfill(17),
                url=f"https://example.org/car/{n}",
                details="Toyota 2022",
                verified="on",
            ),
        )

    def expire(self):
        self.o.deadline = timezone.now() - timedelta(seconds=1)
        self.o.save(update_fields=["deadline"])
        call_command("process")
        self.o.refresh_from_db()

    def test_guarantee(self):
        self.start()
        self.deliver(1)
        self.deliver(1)
        self.deliver(2)
        self.expire()
        self.assertEqual(self.o.matches.count(), 2)
        self.assertEqual(self.o.state, "Refunded")
        self.assertFalse(self.o.reward)
        count = len(mail.outbox)
        call_command("process")
        self.assertEqual(count, len(mail.outbox))
        self.assertEqual(count, 6)

    def test_uncapped(self):
        self.start()
        for n in range(4):
            self.deliver(n)
        self.expire()
        self.assertEqual(self.o.matches.count(), 4)
        self.assertEqual(self.o.state, "Completed")
        self.assertEqual(self.o.reward, "Eligible")
        other = Order.objects.create(
            client=self.c, criteria={}, state="Accepted", referred_by=self.ref
        )
        paid(other, "demo_2")
        self.assertFalse(other.reward)
        self.assertContains(self.admin.get("/desk/"), "$20 referrals")
        self.assertEqual(self.client.get("/desk/").status_code, 302)

    def test_cancel(self):
        self.start()
        self.admin.post(self.url, dict(action="Stop", confirm="on", count="0"))
        call_command("process")
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Refunded")

    def test_cancel_after(self):
        self.start()
        self.deliver(1)
        self.admin.post(self.url, dict(action="Stop", confirm="on", count="0"))
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Active")
        self.admin.post(self.url, dict(action="Stop", confirm="on", count="1"))
        self.expire()
        self.assertEqual(self.o.state, "Canceled")
        self.assertFalse(self.o.reward)

    def test_access(self):
        self.client.post(self.url, dict(action="Accept"))
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Review")
        other = Order.objects.create(client=self.ref, criteria={})
        self.assertEqual(self.client.get(f"/desk/{other.pk}/").status_code, 302)
        self.assertEqual(
            self.client.post(
                f"/desk/{other.pk}/action/", {"action": "Pay"}
            ).status_code,
            404,
        )
        self.assertEqual(
            Browser(enforce_csrf_checks=True).post(self.url).status_code, 403
        )
        self.assertEqual(self.client.get("/server/db.sqlite3").status_code, 404)

    @override_settings(STRIPE_KEY="sk_test_mock", HOOK="whsec_mock")
    def test_webhook(self):
        self.o.state = "Accepted"
        self.o.checkout = "cs_test"
        self.o.save()

        def send(amount):
            body = json.dumps(
                dict(
                    object="event",
                    type="checkout.session.completed",
                    livemode=False,
                    data=dict(
                        object=dict(
                            object="checkout.session",
                            id="cs_test",
                            metadata=dict(order=str(self.o.pk)),
                            mode="payment",
                            payment_intent="pi_1",
                            payment_status="paid",
                            amount_total=amount,
                            currency="usd",
                        )
                    ),
                )
            )
            t = int(time.time())
            sig = hmac.new(
                b"whsec_mock", f"{t}.{body}".encode(), hashlib.sha256
            ).hexdigest()
            self.client.post(
                "/stripe/",
                body,
                content_type="application/json",
                HTTP_STRIPE_SIGNATURE=f"t={t},v1={sig}",
            )
            self.o.refresh_from_db()

        self.assertEqual(
            self.client.post(
                "/stripe/", b"{}", content_type="application/json"
            ).status_code,
            400,
        )
        send(100)
        self.assertEqual(self.o.state, "Accepted")
        send(29900)
        send(29900)
        self.assertEqual(self.o.state, "Active")
        self.assertEqual(self.o.events.count(), 1)

    def test_no_account(self):
        import re

        for path in ["/chat/", "/login/", "/account.html", "/favorite/1/"]:
            self.assertEqual(self.client.get(path).status_code, 404)
        r = self.client.get("/request-car.html")
        self.assertContains(r, 'name="Email" required')
        data = dict.fromkeys(
            ["Accuracy", "Scope", "Completion", "Agreement", "Privacy"], "on"
        )
        data.update(
            {
                "Email": "new@example.org",
                "Full name": "Sample",
                "Budget from ($)": 10000,
                "Budget to ($)": 20000,
                "token": re.search('name="token" value="(.*?)"', r.content.decode())[1],
            }
        )
        self.assertContains(self.client.post("/submit/", data), "No account needed")
        self.assertEqual(
            Order.objects.get(client__email="new@example.org").state, "Review"
        )
        self.assertContains(self.admin.get(f"/desk/{self.o.pk}/"), self.o.number)
        self.assertEqual(self.client.get("/pay/invalid/").status_code, 400)

    def test_delivery(self):
        from unittest.mock import patch

        self.start()
        with patch("desk.views.send_mail", return_value=0):
            self.deliver(1)
        self.assertFalse(self.o.matches.exists())
        self.deliver(1)
        self.assertEqual(self.o.matches.count(), 1)
        self.assertIn("https://example.org/car/1", mail.outbox[-1].body)
        self.assertEqual(mail.outbox[-1].to, [self.c.email])
        self.assertNotIn("/desk/", mail.outbox[-1].body)
