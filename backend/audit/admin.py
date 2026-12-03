from django.contrib import admin

from .models import JournalAudit


@admin.register(JournalAudit)
class JournalAuditAdmin(admin.ModelAdmin):
    list_display = (
        "date",
        "action",
        "auteur",
        "objet_type",
        "objet_id",
        "adresse_ip",
    )
    list_filter = ("action", "objet_type", "date")
    search_fields = ("auteur__username", "objet_type", "objet_id")
    readonly_fields = (
        "auteur",
        "action",
        "objet_type",
        "objet_id",
        "adresse_ip",
        "metadonnees",
        "date",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
