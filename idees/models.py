from django.db import models
from django.conf import settings


class Categorie(models.Model):
    """Représente une catégorie utilisée pour classer les idées"""
    nom = models.CharField(max_length=100, unique=True)

    # Permettre la désactivation d'une catégorie sans perdre les idées associées
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['nom']
        verbose_name = 'Catégorie'
        verbose_name_plural = 'Catégories'

    def __str__(self):
        return self.nom


class Idee(models.Model):
    """Représente une idée publiée anonymement sur le mur collaboratif"""
    titre = models.CharField(max_length=60)
    description = models.TextField(max_length=300)

    # Conserver l'auteur pour gérer les permissions tout en préservant
    # son anonymat dans les réponses publiques de l'API.
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='idees'
    )

    # Empêcher la suppression d'une catégorie associée à des idées existantes
    categorie = models.ForeignKey(
        Categorie,
        on_delete=models.PROTECT,
        related_name='idees'
    )

    # Retirer une idée du mur public sans la supprimer définitivement
    archivee = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # Afficher les idées les plus récentes en premier et garantir
        # un ordre stable pour la pagination.
        ordering = ['-created_at', '-id']
        verbose_name = 'Idée'
        verbose_name_plural = 'Idées'

    def __str__(self):
        return self.titre


class Like(models.Model):
    """Représente le like d'un utilisateur sur une idée."""
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='likes'
    )

    idee = models.ForeignKey(
        Idee,
        on_delete=models.CASCADE,
        related_name='likes'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Garantir en base de données qu'un utilisateur ne peut
        # liker qu'une seule fois une même idée.
        constraints = [
            models.UniqueConstraint(
                fields=['utilisateur', 'idee'],
                name='unique_like_utilisateur_idee'
            )
        ]

    def __str__(self):
        return f"Like de {self.utilisateur_id} sur l'idée {self.idee_id}"