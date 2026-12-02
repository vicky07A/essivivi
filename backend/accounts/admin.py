from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Agent, Client, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Rôle", {"fields": ("role",)}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Rôle", {"fields": ("role",)}),
    )
    list_display = ("username", "first_name", "last_name", "role", "is_active")
    list_filter = BaseUserAdmin.list_filter + ("role",)


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("raison_sociale", "user", "telephone")
    search_fields = ("raison_sociale", "user__username", "telephone")


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ("matricule", "user")
    search_fields = ("matricule", "user__username")
