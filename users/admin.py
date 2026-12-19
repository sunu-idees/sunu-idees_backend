from django.contrib import admin

from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Personnalise l'administration des utilisateurs pour une authentification par e-mail"""
    list_display = (
        'email', 'first_name', 'last_name',
        'is_staff', 'is_active'
    )

    search_fields = ('email', 'first_name', 'last_name')
    ordering = ('email',)

    # Organiser les champs du formulaire de modification d'un utilisateur.
    fieldsets = (
        (None, {
            'fields': ('email', 'password')
        }),
        ('Informations personnelles', {
            'fields': ('first_name', 'last_name')
        }),
        ('Permissions', {
            'fields': (
                'is_active', 'is_staff', 'is_superuser',
                'groups', 'user_permissions'
            )
        }),
        ('Dates importantes', {
            'fields': ('last_login', 'date_joined')
        }),
    )
    
    # Adapter le formulaire de création au modèle utilisateur sans username.
    add_fieldsets = (
        (None, {
            'fields': (
                'email', 'first_name', 'last_name',
                'password1', 'password2'
            )
        }),
    )
