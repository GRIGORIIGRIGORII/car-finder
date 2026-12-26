import secrets
from django.db import models
from django.utils import timezone


def code():
    return secrets.token_hex(6).upper()


class Client(models.Model):
    notes = models.TextField(blank=True, max_length=2000)
    email = models.EmailField(unique=True)
    code = models.CharField(max_length=12, unique=True, default=code)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                models.functions.Lower(models.functions.Trim("email")),
                name="client_email_normalized",
            )
        ]

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.email


class Order(models.Model):
    client = models.ForeignKey(Client, on_delete=models.PROTECT)
    criteria = models.JSONField()
    submitted = models.DateTimeField(auto_now_add=True)
    terms = models.CharField(default="ongoing-30-v1", max_length=32)
    state = models.CharField(default="Review", max_length=24, db_index=True)
    referred_by = models.ForeignKey(
        Client, on_delete=models.PROTECT, null=True, related_name="invites"
    )
    reward = models.CharField(max_length=24, default="")
    started = models.DateTimeField(null=True)
    deadline = models.DateTimeField(null=True)
    intent = models.CharField(max_length=120, unique=True, null=True)
    checkout = models.CharField(max_length=120, null=True)
    refund = models.CharField(max_length=120, null=True)

    received_usd = models.PositiveIntegerField(default=0)
    refunded_usd = models.PositiveIntegerField(default=0)
    bonus_usd = models.PositiveIntegerField(default=0)
    bonus_recorded_at = models.DateTimeField(null=True)
    refunded_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["client"], name="one_search_per_client")
        ]

    @property
    def balance_usd(self):
        return self.received_usd - self.refunded_usd - self.bonus_usd

    def matches_identity(self, data):
        return (
            data.get("request_number", "").strip().upper() == self.number
            and data.get("request_email", "").strip().lower() == self.client.email
        )

    @property
    def number(self):
        return f"FC-{self.pk:06d}"

    @property
    def qualifying(self):
        return self.matches.filter(exclusion="").count()

    @property
    def days(self):
        return (
            max(0, (self.deadline.date() - timezone.now().date()).days)
            if self.state == "Active"
            else "—"
        )

    def __str__(self):
        return self.number


class Listing(models.Model):
    exclusion = models.CharField(max_length=250, blank=True)
    saved = models.BooleanField(default=False)
    specs = models.JSONField(default=dict, blank=True)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="matches")
    vin = models.CharField(max_length=17)
    url = models.URLField(max_length=1024)
    details = models.TextField()
    sent = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["order", "vin"], name="unique_vehicle"),
            models.UniqueConstraint(fields=["order", "url"], name="unique_ad"),
        ]


class Notice(models.Model):
    internal = models.BooleanField(default=False)
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="events")
    title = models.CharField(max_length=120)
    body = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
    sent = models.DateTimeField(null=True)
    attempts = models.PositiveIntegerField(default=0)
    retry = models.DateTimeField(default=timezone.now)


class Attempt(models.Model):
    key = models.CharField(max_length=64, db_index=True)
    created = models.DateTimeField(auto_now_add=True)


class Ticket(models.Model):
    client = models.ForeignKey(Client, on_delete=models.PROTECT)
    message = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
    reply = models.TextField(blank=True)
    resolved = models.BooleanField(default=False)


class ChatMessage(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE)
    text = models.CharField(max_length=1500)
    staff = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)
