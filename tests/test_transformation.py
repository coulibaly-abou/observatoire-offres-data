"""Tests unitaires des fonctions de transformation (pytest, sans base de données)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dags"))

from observatoire_lib.referentiel import DEPARTEMENTS  # noqa: E402
from observatoire_lib.transformation import (  # noqa: E402
    METIER_AUTRE,
    NON_PRECISE,
    competences_de,
    lieu_de,
    metier_de,
    type_contrat_de,
)


def test_referentiel_couvre_tous_les_departements():
    assert len(DEPARTEMENTS) == 101
    assert DEPARTEMENTS["11"] == ("Aude", "Occitanie")
    assert DEPARTEMENTS["2A"][1] == "Corse"


@pytest.mark.parametrize(
    ("adresse", "departement", "attendu"),
    [
        ("75001 Paris", None, ("Paris", "75", "Île-de-France")),
        ("61 RUE DE LYON 75012 PARIS", None, ("Paris", "75", "Île-de-France")),
        ("ZA DE TREHUINEC BAT C 56890 PLESCOP", None, ("Plescop", "56", "Bretagne")),
        ("Paris (75)", None, ("Paris", "75", "Île-de-France")),
        ("Nanterre - 92", None, ("Nanterre", "92", "Île-de-France")),
        ("Cholet - 49", None, ("Cholet", "49", "Pays de la Loire")),
        ("Paris (Sur site)", None, ("Paris", "75", "Île-de-France")),
        ("Toulouse", None, ("Toulouse", "31", "Occitanie")),
        ("Vélizy-Villacoublay", None, ("Vélizy-Villacoublay", "78", "Île-de-France")),
        ("20090 Ajaccio", None, ("Ajaccio", "2A", "Corse")),
        ("97400 Saint-Denis", None, ("Saint-Denis", "974", "La Réunion")),
        ("Ville inconnue", "33", ("Ville inconnue", "33", "Nouvelle-Aquitaine")),
    ],
)
def test_lieu_de_reconnait_les_formats(adresse, departement, attendu):
    lieu = lieu_de(adresse, departement)
    assert (lieu.ville, lieu.code_departement, lieu.region) == attendu


def test_lieu_de_region_seule():
    lieu = lieu_de("Île-de-France")
    assert lieu.region == "Île-de-France"
    assert lieu.code_departement == ""


def test_lieu_de_vide():
    lieu = lieu_de(None)
    assert lieu.ville == NON_PRECISE
    assert lieu.region == NON_PRECISE


def test_competences_de_trouve_les_outils():
    texte = "Maîtrise de SQL, Python et Power BI. Connaissances en R et Machine Learning."
    trouvees = competences_de("Stage Data Analyst", texte)
    for attendue in ("SQL", "Python", "Power BI", "R", "Machine Learning"):
        assert attendue in trouvees


def test_competences_de_evite_les_faux_positifs():
    texte = "Service R&D, tableau de bord mensuel, sas de sécurité"
    trouvees = competences_de(texte)
    assert "R" not in trouvees
    assert "Tableau" not in trouvees
    assert "SAS" not in trouvees
    assert "Data visualisation" in trouvees


def test_competences_de_sans_doublon():
    trouvees = competences_de("Python python PYTHON")
    assert trouvees.count("Python") == 1


@pytest.mark.parametrize(
    ("titre", "attendu"),
    [
        ("Stage Data Analyst H/F", "Data Analyst"),
        ("Stage – Data Scientist F/H", "Data Scientist"),
        ("Alternance Data Engineer", "Data Engineer"),
        ("Stage - Ingénieur IA Générative", "IA / Machine Learning"),
        ("Stage Business Intelligence / Power BI", "Business Intelligence"),
        ("Développeur - Webmaster Alternance H/F", "Développement"),
        ("DGSER - Data & Analytics engineer (H/F)", "Data Engineer"),
        ("Stage - Ingénieur(e) Data & Automatisation", "Data Engineer"),
        ("Chargé(e) d'études - Contrôle de gestion sociale F/H", "Data Analyst"),
        ("Chargé.e d’etudes et d’évaluation stagiaire", "Data Analyst"),
        ("International Business Analytics Internship (H/F)", "Data Analyst"),
        ("Chargé-e de mission géomatique projets aménagement", "SIG / Géomatique"),
        ("Stage supervision réseau", METIER_AUTRE),
        (None, METIER_AUTRE),
    ],
)
def test_metier_de(titre, attendu):
    assert metier_de(titre) == attendu


@pytest.mark.parametrize(
    ("contrat", "titre", "attendu"),
    [
        ("Stage", "Data Analyst", "Stage"),
        ("Apprentissage ; Professionnalisation", "Data Analyst", "Alternance"),
        ("", "Alternance Data Analyst H/F", "Alternance"),
        ("", "Data Analyst", NON_PRECISE),
    ],
)
def test_type_contrat_de(contrat, titre, attendu):
    assert type_contrat_de(contrat, titre) == attendu
