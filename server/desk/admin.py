from django.contrib import admin
from .models import Ticket, Notice

admin.site.site_header = "FindCars · Operations"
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
