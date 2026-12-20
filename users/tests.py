from rest_framework.test import APITestCase
from rest_framework import status
from .models import User


class InscriptionTestCase(APITestCase):
    """Tests de l'inscription des utilisateurs."""

    def setUp(self):
        """Préparer les données nécessaires avant chaque test."""

        self.url = "/api/auth/register/"

        self.donnees = {
            "first_name": "Aminata",
            "last_name": "Ndiaye",
            "email": "aminata@example.com",
            "password": "SunuTest@2026!",
            "confirm_password": "SunuTest@2026!"
        }

    def test_inscription_reussie(self):
        """Vérifier qu'un utilisateur peut créer un compte."""

        # Envoyer une requête POST avec des données valides
        response = self.client.post(
            self.url,
            self.donnees,
            format="json"
        )

        # Vérifier le statut HTTP de la réponse
        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        # Vérifier que l'utilisateur existe dans la base de test
        self.assertTrue(
            User.objects.filter(email=self.donnees["email"]).exists()
        )

    def test_inscription_email_existant(self):
        """Vérifier que deux comptes ne peuvent pas avoir le même email."""

        # Créer un premier utilisateur
        User.objects.create_user(
            email=self.donnees["email"],
            password=self.donnees["password"],
            first_name=self.donnees["first_name"],
            last_name=self.donnees["last_name"]
        )

        # Tenter une inscription avec la même adresse email
        response = self.client.post(
            self.url,
            self.donnees,
            format="json"
        )

        # Vérifier que l'inscription est refusée
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        # Vérifier que l'erreur concerne l'adresse email
        self.assertIn("email", response.data)

        # Vérifier qu'aucun doublon n'a été enregistré
        self.assertEqual(User.objects.count(), 1)


    def test_mots_de_passe_differents(self):
        """Vérifier que les mots de passe doivent correspondre."""

        # Modifier uniquement la confirmation du mot de passe
        self.donnees["confirm_password"] = "AutrePassword@2026!"

        # Envoyer la requête d'inscription
        response = self.client.post(
            self.url,
            self.donnees,
            format="json"
        )

        # Vérifier que l'inscription est refusée
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        # Vérifier que l'erreur concerne la confirmation
        self.assertIn("confirm_password", response.data)

        # Vérifier qu'aucun utilisateur n'a été créé
        self.assertEqual(User.objects.count(), 0)


    def test_mot_de_passe_faible(self):
        """Vérifier qu'un mot de passe faible est refusé."""

        # Utiliser un mot de passe trop court et entièrement numérique
        self.donnees["password"] = "123"
        self.donnees["confirm_password"] = "123"

        response = self.client.post(
            self.url,
            self.donnees,
            format="json"
        )

        # Vérifier que l'inscription est refusée
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        # Vérifier que l'erreur concerne le mot de passe
        self.assertIn("password", response.data)

        # Vérifier qu'aucun utilisateur n'a été créé
        self.assertEqual(User.objects.count(), 0)


    def test_champs_obligatoires_manquants(self):
        """Vérifier que tous les champs obligatoires sont contrôlés."""

        # Envoyer une requête sans données
        response = self.client.post(
            self.url,
            {},
            format="json"
        )

        # Vérifier que l'inscription est refusée
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        # Vérifier la présence d'une erreur pour chaque champ obligatoire
        for champ in self.donnees:
            self.assertIn(champ, response.data)

        # Vérifier qu'aucun utilisateur n'a été créé
        self.assertEqual(User.objects.count(), 0)


class ConnexionTestCase(APITestCase):
    """Tests de connexion des utilisateurs avec JWT."""

    def setUp(self):
        """Créer un utilisateur avant chaque test de connexion."""

        self.url = "/api/auth/login/"

        self.donnees = {
            "email": "aminata@example.com",
            "password": "SunuTest@2026!"
        }

        # Créer un utilisateur dans la base de test
        self.user = User.objects.create_user(
            first_name="Aminata",
            last_name="Ndiaye",
            email=self.donnees["email"],
            password=self.donnees["password"]
        )

    def test_connexion_reussie(self):
        """Vérifier qu'un utilisateur peut se connecter et obtenir ses tokens."""

        # Envoyer les identifiants de connexion
        response = self.client.post(
            self.url,
            self.donnees,
            format="json"
        )

        # Vérifier que la connexion est réussie
        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        # Vérifier la présence des deux tokens JWT
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_mot_de_passe_incorrect(self):
        """Vérifier que la connexion échoue avec un mauvais mot de passe."""

        # Modifier uniquement le mot de passe envoyé
        self.donnees["password"] = "MauvaisPassword@2026!"

        response = self.client.post(
            self.url,
            self.donnees,
            format="json"
        )

        # Vérifier que l'authentification est refusée
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

        # Vérifier qu'aucun token n'est retourné
        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_email_inexistant(self):
        """Vérifier que la connexion échoue avec un email inconnu."""

        # Utiliser une adresse email inexistante
        self.donnees["email"] = "inconnu@example.com"

        response = self.client.post(
            self.url,
            self.donnees,
            format="json"
        )

        # Vérifier que l'authentification est refusée
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

        # Vérifier qu'aucun token n'est retourné
        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_compte_desactive(self):
        """Vérifier qu'un utilisateur désactivé ne peut pas se connecter."""

        # Désactiver le compte utilisateur
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])

        response = self.client.post(
            self.url,
            self.donnees,
            format="json"
        )

        # Vérifier que la connexion est refusée
        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED
        )

        # Vérifier qu'aucun token n'est retourné
        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)

    def test_champs_connexion_manquants(self):
        """Vérifier que l'email et le mot de passe sont obligatoires."""

        # Envoyer une requête sans identifiants
        response = self.client.post(
            self.url,
            {},
            format="json"
        )

        # Vérifier que la requête est invalide
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

        # Vérifier les erreurs sur les champs obligatoires
        self.assertIn("email", response.data)
        self.assertIn("password", response.data)

        # Vérifier qu'aucun token n'est retourné
        self.assertNotIn("access", response.data)
        self.assertNotIn("refresh", response.data)