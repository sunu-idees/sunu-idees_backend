from django.contrib import admin

from .models import Categorie, Idee


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    """Permet à l'administrateur de gérer les catégories et leur activation"""
    list_display = ('nom', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('nom',)


@admin.register(Idee)
class IdeeAdmin(admin.ModelAdmin):
    """Permet à l'administrateur de consulter et de modérer les idées publiées"""
    list_display = (
        'titre', 'categorie', 'archivee', 'created_at'
    )
    list_filter = ('categorie', 'archivee')
    search_fields = ('titre', 'description')
    readonly_fields = ('created_at', 'updated_at')
