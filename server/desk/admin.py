from urllib.parse import urlencode
from django.utils.html import format_html
from django.contrib import admin
from .models import Client, Ticket, Notice

admin.site.site_header = "FindCarsUSA · Operations"
admin.site.site_url = "/desk/"


@admin.register(Ticket)
class Support(admin.ModelAdmin):
    list_display = ["client", "created", "resolved"]
    readonly_fields = ["client", "created", "message"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Notice)
class Mail(admin.ModelAdmin):
    list_display = ["order", "title", "created", "sent", "attempts"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Client)
class Customers(admin.ModelAdmin):
    list_display = ["email", "code", "history", "invited"]
    search_fields = ["email", "code"]
    readonly_fields = ["email", "code", "history", "invited"]

    def history(self, obj):
        return format_html(
            '<a href="/desk/?{}">Searches and referrals</a>',
            urlencode({"q": obj.email}),
        )

    def invited(self, obj):
        return obj.invites.count()

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return False
