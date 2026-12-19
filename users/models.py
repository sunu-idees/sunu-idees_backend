from django.db import models

from django.contrib.auth.models import AbstractUser, BaseUserManager


class UserManager(BaseUserManager):
    """Gère la création des utilisateurs et des superutilisateurs avec leur adresse e-mail"""

    def create_user(self, email, password=None, **extra_fields):
        """Crée et enregistre un utilisateur après normalisation de son e-mail et hachage de son mot de passe"""
        if not email:
            raise ValueError("L'adresse email est obligatoire.")

        # Uniformiser les adresses e-mail pour éviter les différences de casse
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Crée un superutilisateur et vérifie les privilèges nécessaires à l'administration"""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError("Un administrateur doit avoir is_staff=True.")

        if extra_fields.get('is_superuser') is not True:
            raise ValueError("Un superutilisateur doit avoir is_superuser=True.")

        # Réutiliser la logique de création avec les privilèges du superutilisateur
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Modèle utilisateur personnalisé utilisant l'adresse e-mail comme identifiant de connexion"""

    # L'adresse e-mail remplace le nom d'utilisateur hérité de Django
    username = None

    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)

    USERNAME_FIELD = 'email'

    # Champs supplémentaires demandés lors de la création d'un superutilisateur en ligne de commande
    REQUIRED_FIELDS = ['first_name', 'last_name']

    objects = UserManager()

    def __str__(self):
        return self.email