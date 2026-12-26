import hashlib, hmac, json, time
from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase, override_settings, Client as Browser
from django.core.management import call_command
from django.core import mail
from django.utils import timezone
from .models import Client, Order
from django.db import IntegrityError, transaction


class Workflow(TestCase):
    def setUp(self):
        self.c = Client.objects.create(email="driver@example.org")
        self.ref = Client.objects.create(email="ref@example.org")
        self.o = Order.objects.create(
            client=self.c, criteria={"Make": "Toyota"}, referred_by=self.ref
        )
        self.pair = dict(request_number=self.o.number, request_email=self.c.email)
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
                vehicle="Toyota",
                city="Dallas",
                price="29900",
                mileage="45000",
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
        with self.assertRaises(IntegrityError), transaction.atomic():
            Order.objects.create(client=self.c, criteria={})
        self.assertContains(self.admin.get("/desk/"), "Referrals due<strong>$20")
        self.assertEqual(self.client.get("/desk/").status_code, 302)

    def test_cancel(self):
        self.start()
        self.admin.post(
            self.url, dict(**self.pair, action="Stop", confirm="on", count="0")
        )
        call_command("process")
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Refunded")

    def test_cancel_after(self):
        self.start()
        self.deliver(1)
        self.admin.post(
            self.url, dict(**self.pair, action="Stop", confirm="on", count="0")
        )
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Active")
        self.admin.post(
            self.url, dict(**self.pair, action="Stop", confirm="on", count="1")
        )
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

        def send(amount, email=self.c.email):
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
                            customer_email=email,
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
        send(29900, self.ref.email)
        self.assertEqual(self.o.state, "Accepted")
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
        data["token"] = self.client.get("/request-car.html").wsgi_request.session[
            "request_id"
        ]
        data["Email"] = " NEW@Example.ORG "
        self.assertEqual(self.client.post("/submit/", data).status_code, 409)
        self.assertEqual(
            Order.objects.get(client__email="new@example.org").state, "Review"
        )
        self.assertContains(self.admin.get(f"/desk/{self.o.pk}/"), self.o.number)
        self.assertEqual(self.client.get("/pay/invalid/").status_code, 400)

    def test_delivery(self):
        from unittest.mock import patch

        self.start()
        with patch("desk.views.send_update", return_value=0):
            self.deliver(1)
        self.assertFalse(self.o.matches.exists())
        self.deliver(1)
        self.assertEqual(self.o.matches.count(), 1)
        self.assertIn("https://example.org/car/1", mail.outbox[-1].body)
        self.assertEqual(mail.outbox[-1].to, [self.c.email])
        self.assertNotIn("/desk/", mail.outbox[-1].body)

    def test_photos(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from io import BytesIO
        from PIL import Image

        self.start()
        fields = dict(
            action="Deliver",
            vin="2" * 17,
            url="https://example.org/listing",
            details="<b>test</b>",
            vehicle="Toyota",
            price="20000",
            mileage="500",
            city="Dallas",
            verified="on",
        )
        fields["photos"] = SimpleUploadedFile("bad.jpg", b"invalid")
        self.assertEqual(self.admin.post(self.url, fields).status_code, 400)
        self.assertFalse(self.o.matches.exists())
        buf = BytesIO()
        Image.new("RGB", (40, 30)).save(buf, "PNG")
        fields["photos"] = [
            SimpleUploadedFile("test.png", buf.getvalue()) for _ in range(2)
        ]
        self.assertEqual(self.admin.post(self.url, fields).status_code, 302)
        letter = mail.outbox[-1]
        self.assertEqual(len(letter.attachments), 2)
        self.assertEqual(letter.attachments[0].mimetype, "image/jpeg")
        self.assertIn("&lt;b&gt;test", letter.alternatives[0].content)
        self.assertIn("View listing", letter.alternatives[0].content)

    @override_settings(OPS_EMAIL="operations@example.org")
    def test_correction(self):
        self.start()
        for n in range(3):
            self.deliver(n)
        self.expire()
        self.assertEqual(self.o.state, "Completed")
        self.admin.post(
            self.url,
            {
                **self.pair,
                "action": "Exclude",
                "listing": self.o.matches.first().pk,
                "reason": "Incorrect model",
            },
        )
        call_command("process")
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Refunded")
        self.assertEqual(self.o.qualifying, 2)
        self.assertEqual(
            len([m for m in mail.outbox if m.to == ["operations@example.org"]]), 1
        )
        self.assertContains(
            self.admin.get("/desk/?state=Refunded&q=FC-000001"), "Refunded<strong>$299"
        )

    def test_payout(self):
        self.start()
        call_command("process")
        self.assertIn("?ref=" + self.c.code, mail.outbox[-1].body)
        for n in range(3):
            self.deliver(n)
        self.expire()
        before = len(mail.outbox)
        for _ in range(2):
            self.admin.post(self.url, {**self.pair, "action": "Record"})
        call_command("process")
        self.assertEqual(before, len(mail.outbox))
        self.o.refresh_from_db()
        self.assertEqual(
            (self.o.received_usd, self.o.bonus_usd, self.o.balance_usd), (299, 20, 279)
        )
        self.assertContains(self.admin.get("/desk/"), "recorded · $20")
        self.assertContains(self.admin.get("/admin/desk/client/"), self.c.email)

    @override_settings(STRIPE_KEY="sk_test_mock")
    def test_refund_reconciliation(self):
        from unittest.mock import patch
        from desk.service import process_refund
        from types import SimpleNamespace

        self.o.state = "Refund due"
        self.o.received_usd = 299
        self.o.intent = "pi_test"
        self.o.save()
        with patch("stripe.StripeClient") as client:
            api = client.return_value.v1.refunds
            api.create.return_value = SimpleNamespace(id="re_test", status="pending")
            api.retrieve.return_value = SimpleNamespace(
                id="re_test", status="succeeded"
            )
            for _ in range(3):
                process_refund(self.o)
            api.create.assert_called_once_with(
                {"amount": 29900, "payment_intent": "pi_test"},
                options={"idempotency_key": "refund-pi_test"},
            )
            api.retrieve.assert_called_once_with("re_test")
            self.assertEqual(self.o.state, "Refunded")

    def test_spam(self):
        for _ in range(8):
            self.assertEqual(
                self.client.post(
                    "/submit/", {"Email": "spam@example.org", "website": "bot"}
                ).status_code,
                400,
            )
        self.assertEqual(
            self.client.post("/submit/", {"Email": "spam@example.org"}).status_code, 429
        )
        self.assertFalse(Client.objects.filter(email="spam@example.org").exists())

    @override_settings(STRIPE_KEY="sk_test_mock")
    def test_checkout_reuses_session(self):
        from unittest.mock import patch
        from django.core import signing
        from types import SimpleNamespace

        self.admin.post(self.url, {"action": "Accept"})
        url = "/pay/" + signing.dumps(self.o.pk, salt="checkout") + "/"
        with patch("stripe.StripeClient") as mock:
            api = mock.return_value.v1.checkout.sessions
            api.create.return_value = api.retrieve.return_value = SimpleNamespace(
                status="open", id="cs_test", url="https://checkout.stripe.com/test"
            )
            for _ in range(2):
                self.assertEqual(self.client.post(url).url, api.create.return_value.url)
            api.create.assert_called_once()
            self.assertEqual(
                api.create.call_args.args[0]["line_items"][0]["price_data"][
                    "unit_amount"
                ],
                29900,
            )
            api.retrieve.assert_called_once_with("cs_test")
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Accepted")

    def test_pair_required(self):
        self.start()
        for mismatch in [
            dict(request_number="FC-999999"),
            dict(request_email=self.ref.email),
        ]:
            post = {
                **self.pair,
                **mismatch,
                "action": "Stop",
                "confirm": "on",
                "count": "0",
            }
            self.assertEqual(self.admin.post(self.url, post).status_code, 400)
        self.o.refresh_from_db()
        self.assertEqual(self.o.state, "Active")
        self.assertIsNone(self.o.refund)

    def test_bonus_preserved_after_refund(self):
        self.start()
        for i in range(3):
            self.deliver(i)
        self.expire()
        self.admin.post(self.url, {**self.pair, "action": "Record"})
        self.admin.post(
            self.url,
            {
                **self.pair,
                "action": "Exclude",
                "listing": self.o.matches.first().pk,
                "reason": "Incorrect model",
            },
        )
        call_command("process")
        self.o.refresh_from_db()
        self.assertEqual(
            (
                self.o.received_usd,
                self.o.refunded_usd,
                self.o.bonus_usd,
                self.o.balance_usd,
            ),
            (299, 299, 20, -20),
        )
        self.assertIsNotNone(self.o.refunded_at)
        self.assertIsNotNone(self.o.bonus_recorded_at)

    def test_pair_search_and_support(self):
        for email, valid in [(self.c.email, True), (self.ref.email, False)]:
            response = self.admin.get("/desk/", {"q": self.o.number + " " + email})
            self.assertEqual(
                list(response.context["orders"]), [self.o] if valid else []
            )
            response = self.client.post(
                "/submit/",
                {
                    "Service": "Contact",
                    "Email": email,
                    "Request number": self.o.number,
                    "Message": "Question",
                },
            )
            self.assertEqual(response.status_code, 200 if valid else 400)
