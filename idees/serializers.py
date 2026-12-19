from rest_framework import serializers
from .models import Categorie, Idee


class CategorieSerializer(serializers.ModelSerializer):
    """Expose l'identifiant et le nom des catégories en lecture seule"""
    class Meta:
        model = Categorie
        fields = ['id', 'nom']
        read_only_fields = fields


class IdeeSerializer(serializers.ModelSerializer):
    """Gère la création et la sérialisation des idées anonymes"""

    # Afficher les informations de la catégorie dans la réponse JSON.
    categorie = CategorieSerializer(read_only=True)

    # Accepter uniquement les catégories actives.
    categorie_id = serializers.PrimaryKeyRelatedField(
        queryset=Categorie.objects.filter(is_active=True),
        source='categorie',
        write_only=True,
        error_messages={
            'does_not_exist': 'Cette catégorie est inexistante ou désactivée.',
            'required': 'Veuillez sélectionner une catégorie.',
            'incorrect_type': 'Identifiant de catégorie invalide.'
        }
    )

    # Nombre de likes reçus par l'idée, calculé dans la vue.
    nombre_likes = serializers.IntegerField(read_only=True, default=0)

    # Indique si l'utilisateur connecté est l'auteur de l'idée.
    est_auteur = serializers.SerializerMethodField()

    # Indique si l'utilisateur connecté a déjà liké cette idée.
    a_like = serializers.BooleanField(read_only=True, default=False)

    class Meta:
        model = Idee
        fields = [
            'id',
            'titre',
            'description',
            'categorie',
            'categorie_id',
            'archivee',
            'nombre_likes',
            'est_auteur',
            'a_like',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'archivee',
            'created_at',
            'updated_at',
        ]

    def get_est_auteur(self, obj):
        """Vérifie si l'idée appartient à l'utilisateur connecté."""

        request = self.context.get('request')

        if not request or not request.user.is_authenticated:
            return False

        return obj.auteur_id == request.user.id