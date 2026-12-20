"""Tests de l'inscription, de la connexion, du profil et des JWT."""
from rest_framework.test import APITestCase

from .models import User


class InscriptionTestCase(APITestCase):
    def setUp(self):
        self.url = "/api/auth/register/"
        self.donnees = dict(first_name="Aminata", last_name="Ndiaye",
                            email="aminata@example.com", password="SunuTest@2026!",
                            confirm_password="SunuTest@2026!")

    def inscrire(self, donnees):
        return self.client.post(self.url, donnees, format="json")

    def verifier_refus(self, champ):
        reponse = self.inscrire(self.donnees)
        self.assertEqual(reponse.status_code, 400, reponse.data)
        self.assertIn(champ, reponse.data)

    def test_inscription_reussie(self):
        r = self.inscrire(self.donnees)
        self.assertEqual(r.status_code, 201, r.data)
        compte = User.objects.get(email=self.donnees["email"])
        self.assertTrue(compte.check_password(self.donnees["password"]))
        self.assertNotIn("password", r.data)
        self.assertNotIn("confirm_password", r.data)

    def test_inscription_email_existant(self):
        self.assertEqual(self.inscrire(self.donnees).status_code, 201)
        self.verifier_refus("email")
        self.assertEqual(User.objects.count(), 1)

    def test_mots_de_passe_differents(self):
        self.donnees["confirm_password"] = "AutreTest@2026!"
        self.verifier_refus("confirm_password")
        self.assertFalse(User.objects.exists())

    def test_mot_de_passe_faible(self):
        self.donnees["password"] = self.donnees["confirm_password"] = "123"
        self.verifier_refus("password")
        self.assertFalse(User.objects.exists())

    def test_champs_obligatoires_manquants(self):
        r = self.inscrire({})
        self.assertEqual(r.status_code, 400)
        for champ in self.donnees:
            self.assertIn(champ, r.data)
        self.assertFalse(User.objects.exists())


class ConnexionTestCase(APITestCase):
    def setUp(self):
        self.url = "/api/auth/login/"
        self.donnees = dict(email="aminata@example.com", password="SunuTest@2026!")
        self.user = User.objects.create_user(
            first_name="Aminata", last_name="Ndiaye", **self.donnees
        )

    def connecter(self):
        return self.client.post(self.url, self.donnees, format="json")

    def verifier_refus(self, code=401):
        r = self.connecter()
        self.assertEqual(r.status_code, code)
        self.assertNotIn("access", r.data)
        self.assertNotIn("refresh", r.data)
        return r

    def test_connexion_reussie(self):
        r = self.connecter()
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["access"])
        self.assertTrue(r.data["refresh"])

    def test_mot_de_passe_incorrect(self):
        self.donnees["password"] = "AutreTest@2026!"
        self.verifier_refus()

    def test_email_inexistant(self):
        self.donnees["email"] = "absent@example.com"
        self.verifier_refus()

    def test_compte_desactive(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        self.verifier_refus()

    def test_champs_connexion_manquants(self):
        self.donnees = {}
        r = self.verifier_refus(400)
        self.assertIn("email", r.data)
        self.assertIn("password", r.data)


class JWTTestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="test@example.com", password="SunuTest@2026!",
            first_name="Aminata", last_name="Ndiaye"
        )
        login = self.client.post("/api/auth/login/", {
            "email": self.user.email, "password": "SunuTest@2026!"
        }, format="json")
        self.assertEqual(login.status_code, 200)
        self.access = login.data["access"]
        self.refresh = login.data["refresh"]

    def renouveler(self, jeton):
        return self.client.post("/api/auth/refresh/", {"refresh": jeton}, format="json")

    def test_rotation_et_revocation(self):
        r = self.renouveler(self.refresh)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["access"])
        self.assertNotEqual(r.data["refresh"], self.refresh)
        self.assertEqual(self.renouveler(self.refresh).status_code, 401)
        self.assertEqual(self.renouveler(r.data["refresh"]).status_code, 200)

    def test_deconnexion(self):
        r = self.client.post("/api/auth/logout/", {"refresh": self.refresh}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.renouveler(self.refresh).status_code, 401)

    def test_jeton_invalide(self):
        self.assertEqual(self.renouveler("invalide").status_code, 401)

    def test_profil_prive(self):
        self.assertEqual(self.client.get("/api/auth/profile/").status_code, 401)

    def test_profil_connecte(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.access}")
        r = self.client.get("/api/auth/profile/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["email"], self.user.email)
        self.assertNotIn("password", r.data)
