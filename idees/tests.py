"""Tests du mur et du classement. Aucun appel réel à OpenRouter."""
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APITestCase

from .models import Categorie, Idee
from .services import classifier_idee


class IdeeTestCase(APITestCase):
    def setUp(self):
        # Bloquer le réseau même si le code appelle le service par erreur.
        reseau = patch("idees.services.requests.post", side_effect=AssertionError("Appel HTTP inattendu"))
        reseau.start()
        self.addCleanup(reseau.stop)
        simulation = patch("idees.serializers.classifier_idee", return_value=None)
        self.ia = simulation.start()
        self.addCleanup(simulation.stop)
        self.auteur, self.autre = [
            get_user_model().objects.create_user(
                email=f"{nom}@example.com", first_name=nom, last_name="Test",
                password="SunuTest@2026!"
            ) for nom in ("Aminata", "Fatou")
        ]
        self.cat = Categorie.objects.create(nom="Pédagogie")
        self.autre_cat = Categorie.objects.create(nom="Événement")
        self.inactive = Categorie.objects.create(nom="Ancienne", is_active=False)
        self.donnees = {"titre": "Cours de soutien", "description": "Réviser ensemble le samedi."}
        self.idee = Idee.objects.create(auteur=self.auteur, categorie=self.cat, **self.donnees)
        self.mur = "/api/idees/"
        self.detail = f"{self.mur}{self.idee.pk}/"
        self.like = self.detail + "like/"

    def publier(self, **champs):
        self.client.force_authenticate(self.auteur)
        return self.client.post(self.mur, {**self.donnees, **champs}, format="json")

    def test_categories_actives(self):
        r = self.client.get("/api/categories/")
        self.assertEqual(r.status_code, 200)
        self.assertCountEqual([c["id"] for c in r.data], [self.cat.pk, self.autre_cat.pk])

    def test_anonymat(self):
        for ligne in (self.client.get(self.detail).data, self.client.get(self.mur).data["results"][0]):
            self.assertFalse(ligne["est_auteur"])
            for champ in ("auteur", "auteur_id", "email", "first_name", "last_name"):
                self.assertNotIn(champ, ligne)
            self.assertNotIn(self.auteur.email, str(ligne))

    def test_acces_anonyme(self):
        self.assertEqual(self.client.post(self.mur, self.donnees, format="json").status_code, 401)
        self.assertEqual(self.client.get("/api/mes-idees/").status_code, 401)
        self.assertEqual(self.client.post(self.like).status_code, 401)
        self.ia.assert_not_called()

    def test_categorie_manuelle(self):
        r = self.publier(categorie_id=self.autre_cat.pk)
        self.assertEqual(r.status_code, 201, r.data)
        objet = Idee.objects.get(pk=r.data["id"])
        self.assertEqual(objet.categorie, self.autre_cat)
        self.assertEqual(objet.auteur, self.auteur)
        self.ia.assert_not_called()

    def test_categorie_automatique(self):
        self.ia.return_value = self.cat.pk
        r = self.publier()
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data["categorie"]["id"], self.cat.pk)
        self.ia.assert_called_once_with(self.donnees["titre"], self.donnees["description"])

    def test_categories_invalides(self):
        for pk in (self.inactive.pk, 999999):
            with self.subTest(pk=pk):
                r = self.publier(categorie_id=pk)
                self.assertEqual(r.status_code, 400)
                self.assertIn("categorie_id", r.data)
        self.ia.assert_not_called()

    def test_classification_impossible(self):
        r = self.publier()
        self.assertEqual(r.status_code, 400)
        self.assertIn("categorie_id", r.data)
        self.assertEqual(Idee.objects.count(), 1)

    def test_modification_sans_reclassification(self):
        self.client.force_authenticate(self.auteur)
        r = self.client.patch(self.detail, {"titre": "Travaux pratiques"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.idee.refresh_from_db()
        self.assertEqual(self.idee.titre, "Travaux pratiques")
        self.assertEqual(self.idee.categorie, self.cat)
        self.ia.assert_not_called()

    def test_suppression_auteur(self):
        self.client.force_authenticate(self.auteur)
        self.assertEqual(self.client.delete(self.detail).status_code, 204)
        self.assertFalse(Idee.objects.filter(pk=self.idee.pk).exists())

    def verifier_interdiction(self):
        r = self.client.patch(self.detail, {"titre": "Modification interdite"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.client.delete(self.detail).status_code, 403)

    def test_autre_utilisateur(self):
        self.client.force_authenticate(self.autre)
        self.verifier_interdiction()

    def test_archivage_et_restauration_admin(self):
        gestion = admin.site._registry[Idee]
        selection = Idee.objects.filter(pk=self.idee.pk)
        gestion.archiver_idees(None, selection)
        self.assertEqual(self.client.get(self.mur).data["count"], 0)
        self.assertEqual(self.client.get(self.mur, {"archivee": "true"}).data["count"], 1)
        self.client.force_authenticate(self.auteur)
        self.verifier_interdiction()
        self.assertEqual(self.client.post(self.like).status_code, 404)
        gestion.restaurer_idees(None, selection)
        self.assertEqual(self.client.get(self.mur).data["count"], 1)

    def test_like_unique_et_retrait(self):
        self.client.force_authenticate(self.auteur)
        self.assertEqual(self.client.post(self.like).status_code, 201)
        self.assertEqual(self.client.post(self.like).status_code, 400)
        ligne = self.client.get(self.mur).data["results"][0]
        self.assertTrue(ligne["est_auteur"])
        self.assertTrue(ligne["a_like"])
        self.assertEqual(ligne["nombre_likes"], 1)
        self.assertEqual(self.client.delete(self.like).status_code, 204)
        self.assertEqual(self.client.get(self.detail).data["nombre_likes"], 0)

    def test_mes_idees(self):
        Idee.objects.create(auteur=self.autre, categorie=self.cat, **self.donnees)
        Idee.objects.create(auteur=self.auteur, categorie=self.cat, archivee=True, **self.donnees)
        self.client.force_authenticate(self.auteur)
        url = "/api/mes-idees/"
        self.assertEqual(self.client.get(url).data["count"], 2)
        for valeur in ("true", "false"):
            r = self.client.get(url, {"archivee": valeur})
            self.assertEqual(r.data["count"], 1)
            self.assertTrue(r.data["results"][0]["est_auteur"])
            self.assertEqual(r.data["results"][0]["archivee"], valeur == "true")

    def test_pagination_et_filtre(self):
        for i in range(4):
            Idee.objects.create(auteur=self.autre, categorie=self.autre_cat,
                                titre=f"Atelier {i}", description="Atelier collectif.")
        page = self.client.get(self.mur).data
        self.assertEqual(page["count"], 5)
        self.assertEqual(len(page["results"]), 4)
        self.assertTrue(page["next"])
        self.assertEqual(len(self.client.get(self.mur, {"page": 2}).data["results"]), 1)
        self.assertEqual(self.client.get(self.mur, {"categorie": self.cat.pk}).data["count"], 1)

    def test_filtres_invalides(self):
        for filtre in ({"archivee": "abc"}, {"categorie": "abc"}, {"categorie": "-1"}):
            self.assertEqual(self.client.get(self.mur, filtre).status_code, 400)
        self.client.force_authenticate(self.auteur)
        self.assertEqual(self.client.get("/api/mes-idees/?archivee=abc").status_code, 400)


@override_settings(OPENROUTER_API_KEY="simulation", OPENROUTER_MODEL="principal",
                   OPENROUTER_FALLBACK_MODEL="secours")
class ClassificationTestCase(TestCase):
    def setUp(self):
        self.defaut = Categorie.objects.create(nom="Amélioration technique")
        self.evenement = Categorie.objects.create(nom="Événement")
        simulation = patch("idees.services.appeler_openrouter")
        self.appel = simulation.start()
        self.addCleanup(simulation.stop)

    def classer(self):
        return classifier_idee("Tournoi", "Organiser un tournoi sportif.")

    def test_principal(self):
        self.appel.return_value = str(self.evenement.pk)
        self.assertEqual(self.classer(), self.evenement.pk)
        self.assertEqual(self.appel.call_count, 1)
        self.assertEqual(self.appel.call_args.args[1], "principal")

    def test_secours(self):
        for echec in (None, "invalide", "999999"):
            with self.subTest(echec=echec):
                self.appel.reset_mock()
                self.appel.side_effect = [echec, str(self.evenement.pk)]
                self.assertEqual(self.classer(), self.evenement.pk)
                self.assertEqual([c.args[1] for c in self.appel.call_args_list],
                                 ["principal", "secours"])

    def test_double_echec(self):
        self.appel.return_value = None
        self.assertEqual(self.classer(), self.defaut.pk)
        self.assertEqual(self.appel.call_count, 2)

    def test_defaut_inactif(self):
        self.defaut.is_active = False
        self.defaut.save()
        self.appel.return_value = str(self.defaut.pk)
        self.assertIsNone(self.classer())

    def test_aucune_categorie_active(self):
        Categorie.objects.update(is_active=False)
        self.assertIsNone(self.classer())
        self.appel.assert_not_called()
