from rest_framework import serializers
from .models import Categorie, Idee
from .services import classifier_idee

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

    # Accepter une catégorie active ou laisser l'IA la déterminer.
    categorie_id = serializers.PrimaryKeyRelatedField(
        queryset=Categorie.objects.filter(is_active=True),
        source='categorie',
        write_only=True,
        required=False,
        error_messages={
            'does_not_exist': 'Cette catégorie est inexistante ou désactivée.',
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

    def validate(self, attrs):
        """Détermine automatiquement la catégorie lors de la création."""

        # Classifier uniquement les nouvelles idées sans catégorie.
        if self.instance is None and 'categorie' not in attrs:

            categorie_id = classifier_idee(
                attrs['titre'],
                attrs['description']
            )

            # Vérifier que la catégorie proposée est toujours active.
            categorie = Categorie.objects.filter(
                id=categorie_id,
                is_active=True
            ).first()

            if not categorie:
                raise serializers.ValidationError({
                    'categorie_id': (
                        "Classification impossible. "
                        "Veuillez sélectionner une catégorie active."
                    )
                })

            # Ajouter la catégorie aux données validées.
            attrs['categorie'] = categorie

        return attrs

    def get_est_auteur(self, obj) -> bool:
        """Vérifie si l'idée appartient à l'utilisateur connecté."""

        request = self.context.get('request')

        if not request or not request.user.is_authenticated:
            return False

        return obj.auteur_id == request.user.id