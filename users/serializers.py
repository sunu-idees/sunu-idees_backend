from rest_framework import serializers
from .models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

class RegisterSerializer(serializers.ModelSerializer):
    """Valide les données d'inscription et gère la création d'un compte utilisateur"""

    # Champ temporaire utilisé uniquement pour confirmer le mot de passe
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = [
            'first_name',
            'last_name',
            'email',
            'password',
            'confirm_password',
        ]

        # Exclure le mot de passe des réponses JSON de l'API
        extra_kwargs = {
            # L'unicité est déjà vérifiée dans validate_email()
            'email': {'validators': []},
            'password': {'write_only': True}
        }

    def validate_email(self, value):
        """Normalise l'adresse e-mail et vérifie son unicité indépendamment de la casse."""
        email = value.lower()

        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError(
                "Un utilisateur avec cette adresse e-mail existe déjà."
            )

        return email

    def validate(self, attrs):
        """Vérifie la correspondance des mots de passe et leur conformité aux règles de sécurité."""
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                'confirm_password': 'Les mots de passe ne correspondent pas.'
            })

        # Créer un utilisateur temporaire pour vérifier la similarité du mot de passe
        # avec ses informations personnelles, sans l'enregistrer en base.
        user = User(
            email=attrs['email'],
            first_name=attrs['first_name'],
            last_name=attrs['last_name']
        )

        # Appliquer les validateurs de mot de passe configurés dans settings.py
        try:
            validate_password(attrs['password'], user=user)
        except ValidationError as error:
            raise serializers.ValidationError({
                'password': error.messages
            })

        return attrs

    def create(self, validated_data):
        """Crée un utilisateur à partir des données validées par le serializer"""

        # Retirer le champ de confirmation, absent du modèle User.
        validated_data.pop('confirm_password')

        # Déléguer la création au UserManager pour garantir le hachage du mot de passe.
        return User.objects.create_user(**validated_data)



class ProfileSerializer(serializers.ModelSerializer):
    """Expose en lecture seule les informations du profil de l'utilisateur connecté"""
    class Meta:
        model = User
        fields = ['id', 'first_name', 'last_name', 'email']
        read_only_fields = fields