from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAuthor(BasePermission):
    """Autorise la consultation publique et réserve les modifications à l'auteur"""

    message = "Vous ne pouvez pas modifier ou supprimer cette idée."

    def has_object_permission(self, request, view, obj):
        """Autorise la lecture publique et protège les idées traitées."""

        # Autoriser la consultation de toutes les idées.
        if request.method in SAFE_METHODS:
            return True

        # Interdire la modification et la suppression des idées traitées.
        if obj.archivee:
            return False

        return obj.auteur_id == request.user.id