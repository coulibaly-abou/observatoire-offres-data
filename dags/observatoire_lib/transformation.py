"""Transformation des offres brutes (table n8n alternance.offres) en lignes analysables.

Fonctions pures, sans base de données : testées dans tests/test_transformation.py.
"""
import re
from dataclasses import dataclass

from observatoire_lib.referentiel import (
    DEPARTEMENTS,
    REGIONS_PAR_LIBELLE,
    VILLES_CONNUES,
    normaliser,
)

NON_PRECISE = "Non précisé"


@dataclass(frozen=True)
class Lieu:
    ville: str
    code_departement: str
    departement: str
    region: str


LIEU_INCONNU = Lieu(NON_PRECISE, "", NON_PRECISE, NON_PRECISE)

# (nom affiché, catégorie, motif regex). Motifs insensibles à la casse sauf « R ».
COMPETENCES: tuple[tuple[str, str, str], ...] = (
    ("SQL", "Langage", r"\b(?:sql|t-sql|pl/sql)\b"),
    ("Python", "Langage", r"\bpython\b"),
    ("R", "Langage", r"(?-i:(?<![\w&/.-])R(?![\w&'’/.-]))|\brstudio\b|\br shiny\b"),
    ("SAS", "Langage", r"(?-i:\bSAS\b)"),
    ("VBA", "Langage", r"\bvba\b"),
    ("Java / Scala", "Langage", r"\b(?:java|scala)\b"),
    ("Power BI", "Visualisation", r"\bpower\s?bi\b"),
    ("Tableau", "Visualisation", r"(?-i:\bTableau\b)(?!\s+de\s+bord)|\btableau software\b"),
    ("Looker / Qlik", "Visualisation", r"\b(?:looker|qlik\s?(?:view|sense)?)\b"),
    ("DAX / Power Query", "Visualisation", r"\b(?:dax|power\s?query)\b"),
    ("Excel", "Bureautique", r"\bexcel\b"),
    ("Machine Learning", "IA", r"\b(?:machine learning|apprentissage automatique|scikit-learn|sklearn)\b"),
    ("Deep Learning", "IA", r"\b(?:deep learning|tensorflow|pytorch|keras|r[ée]seaux? de neurones)\b"),
    ("IA générative / LLM", "IA", r"\b(?:llm|ia g[ée]n[ée]rative|genai|gpt|rag|prompt)\b"),
    ("NLP", "IA", r"\b(?:nlp|traitement (?:automatique )?du langage)\b"),
    ("Statistiques", "Méthode", r"\bstatisti(?:que|ques|cal|cs)\b"),
    ("ETL", "Data engineering", r"\b(?:etl|elt|talend|informatica)\b"),
    ("Airflow / dbt", "Data engineering", r"\b(?:airflow|dbt)\b"),
    ("Spark / Databricks", "Data engineering", r"\b(?:spark|pyspark|databricks|hadoop)\b"),
    ("Snowflake / BigQuery", "Data engineering", r"\b(?:snowflake|bigquery|redshift)\b"),
    ("Cloud (Azure, AWS, GCP)", "Cloud", r"\b(?:azure|aws|gcp|google cloud)\b"),
    ("Docker / Git", "Outils", r"\b(?:docker|kubernetes|git|github|gitlab)\b"),
    ("Bases NoSQL", "Data engineering", r"\b(?:mongodb|nosql|elasticsearch|cassandra)\b"),
    ("SAP", "Outils", r"(?-i:\bSAP\b)"),
    ("Pandas / NumPy", "Langage", r"\b(?:pandas|numpy)\b"),
    ("Data visualisation", "Visualisation", r"\b(?:data ?vi[sz]|datavi[sz]ualisation|data visuali[sz]ation|dashboards?|tableaux? de bord)\b"),
    ("Anglais", "Savoir-être", r"\b(?:anglais|english)\b"),
)

_MOTIFS = tuple((nom, re.compile(motif, re.IGNORECASE)) for nom, _, motif in COMPETENCES)

# Ordre important : le premier motif trouvé dans le titre l'emporte.
METIERS: tuple[tuple[str, str], ...] = (
    ("Data Engineer", r"data\s?(?:& \w+ )?engineer|analytics engineer|ing[ée]nieur(?:\(?e\)?)? (?:de |des )?donn[ée]es"
                      r"|ing[ée]nieur(?:\(?e\)?)? data|data ops|big data"),
    ("Data Scientist", r"data\s?scien|scientifique des donn[ée]es|statisticien|biostatisti"),
    ("IA / Machine Learning", r"\bia\b|\bai\b|intelligence artificielle|machine learning|\bml\b|deep learning|\bllm|\bnlp\b|computer vision"),
    ("Data Analyst", r"data\s?analy|analyste|analyst|analytics|analyse des? donn[ée]es"
                     r"|charg[ée]\S* d.[ée]tudes"),
    ("SIG / Géomatique", r"g[ée]omati|g[ée]ospati|\bsig\b|cartograph"),
    ("Business Intelligence", r"\bbi\b|business intelligence|power ?bi|d[ée]cisionnel|reporting|dashboard|tableau de bord"),
    ("Développement", r"d[ée]velopp|developer|software|full ?stack|back-?end|front-?end|web"),
)
_METIERS = tuple((nom, re.compile(motif, re.IGNORECASE)) for nom, motif in METIERS)
METIER_AUTRE = "Autre métier data"


def competences_de(*textes: str | None) -> list[str]:
    """Compétences reconnues dans les textes (titre, description...), sans doublon."""
    texte = "\n".join(t for t in textes if t)
    return [nom for nom, motif in _MOTIFS if motif.search(texte)]


def metier_de(titre: str | None) -> str:
    for nom, motif in _METIERS:
        if titre and motif.search(titre):
            return nom
    return METIER_AUTRE


def type_contrat_de(contrat: str | None, titre: str | None) -> str:
    """Regroupe les libellés de contrat en « Stage » ou « Alternance »."""
    texte = normaliser(f"{contrat or ''} {titre or ''}")
    if re.search(r"alternan|apprenti|professionnalisation", texte):
        return "Alternance"
    if "stage" in texte or "stagiaire" in texte:
        return "Stage"
    return NON_PRECISE


def _depuis_code(code: str, ville: str) -> Lieu:
    nom, region = DEPARTEMENTS[code]
    return Lieu(ville or NON_PRECISE, code, nom, region)


def _code_depuis_postal(code_postal: str) -> str | None:
    if code_postal.startswith("97"):
        code = code_postal[:3]
    elif code_postal.startswith("20"):
        code = "2A" if int(code_postal) < 20200 else "2B"
    else:
        code = code_postal[:2]
    return code if code in DEPARTEMENTS else None


def _propre(ville: str) -> str:
    ville = re.sub(r"\((?:sur site|hybride|t[ée]l[ée]travail)[^)]*\)", "", ville, flags=re.IGNORECASE)
    ville = re.sub(r"\s+", " ", ville).strip(" -,")
    return ville.title() if ville.isupper() else ville


def lieu_de(adresse: str | None, departement: str | None = None) -> Lieu:
    """Ville, département et région à partir d'une adresse libre."""
    adresse = (adresse or "").strip()
    departement = (departement or "").strip().upper()

    # « 75001 Paris », « 61 RUE DE LYON 75012 PARIS »
    m = re.search(r"\b(\d{5})\s+([^\d,]+)$", adresse)
    if m and (code := _code_depuis_postal(m.group(1))):
        return _depuis_code(code, _propre(m.group(2)))

    # « Paris (75) », « Nanterre - 92 »
    m = re.match(r"^(.*?)\s*(?:\((\d{2,3}|2[AB])\)|-\s*(\d{2,3}|2[AB]))\s*$", adresse, re.IGNORECASE)
    if m:
        code = (m.group(2) or m.group(3)).upper()
        if code in DEPARTEMENTS:
            return _depuis_code(code, _propre(m.group(1)))

    ville = _propre(adresse.split(",")[0]) if adresse else ""
    if (code := VILLES_CONNUES.get(normaliser(ville))) is not None:
        return _depuis_code(code, ville)
    if (region := REGIONS_PAR_LIBELLE.get(normaliser(adresse))) is not None:
        return Lieu(NON_PRECISE, "", NON_PRECISE, region)
    if departement in DEPARTEMENTS:
        return _depuis_code(departement, ville)
    return Lieu(ville or NON_PRECISE, "", NON_PRECISE, NON_PRECISE)
