from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAuthor(BasePermission):
    """Autorise la consultation publique et réserve les modifications à l'auteur"""

    message = "Vous ne pouvez pas modifier ou supprimer cette idée."

    def has_object_permission(self, request, view, obj):
        """Vérifie les droits de l'utilisateur sur l'idée concernée"""

        # Autoriser les opérations de consultation.
        if request.method in SAFE_METHODS:
            return True

        # Réserver les opérations d'écriture à l'auteur.
        return obj.auteur_id == request.user.id