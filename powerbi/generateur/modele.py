"""Modèle sémantique Power BI (format TMDL), en DirectQuery sur PostgreSQL.

DirectQuery : Power BI interroge la base à chaque affichage, donc le rapport montre
toujours les données chargées par Airflow, sans actualisation manuelle.
"""
import uuid
from dataclasses import dataclass, field

ESPACE = uuid.UUID("6f1c2a52-58d4-4a8e-9a39-0b5a5f3c7e11")
T = "\t"


def tag(*parties: str) -> str:
    """lineageTag stable (identique d'une génération à l'autre)."""
    return str(uuid.uuid5(ESPACE, "/".join(parties)))


@dataclass(frozen=True)
class Colonne:
    nom: str
    type: str  # string, int64, double, dateTime, boolean
    masquee: bool = False
    format: str | None = None
    tri_par: str | None = None
    categorie: str | None = None  # dataCategory (WebUrl...)


# Noms lisibles affichés dans Power BI (colonne SQL -> libellé). Absent = nom SQL conservé.
LIBELLES: dict[str, dict[str, str]] = {
    "fait_offre": {"titre": "Intitulé", "metier": "Métier", "type_contrat": "Contrat", "source": "Source",
                   "entreprise": "Entreprise", "date_publication": "Date de publication",
                   "collectee_le": "Arrivée le", "a_description": "Avec description",
                   "nb_competences": "Nb compétences", "lien": "Lien"},
    "dim_lieu": {"ville": "Ville", "code_departement": "N° département", "departement": "Département",
                 "region": "Région"},
    "dim_competence": {"competence": "Compétence", "categorie": "Famille"},
    "dim_date": {"date_jour": "Date", "annee": "Année", "mois": "N° mois", "nom_mois": "Mois", "annee_mois": "Année-mois",
                 "semaine_iso": "Semaine ISO", "debut_semaine": "Semaine du", "jour_semaine": "Jour"},
    "journal_chargement": {"charge_le": "Exécution", "nb_offres": "Offres chargées",
                           "nb_nouvelles_24h": "Nouvelles (24 h)", "nb_lieux_identifies": "Localisées",
                           "nb_avec_competences": "Avec compétences", "duree_secondes": "Durée (s)"},
}


def affiche(table: str, colonne: str) -> str:
    """Nom de la colonne tel qu'il apparaît dans Power BI."""
    return LIBELLES.get(table, {}).get(colonne, colonne)


def nom_tmdl(nom: str) -> str:
    """Nom entre quotes si besoin (espaces, accents...), apostrophes doublées."""
    return nom if nom.isidentifier() and nom.isascii() else "'" + nom.replace("'", "''") + "'"


@dataclass(frozen=True)
class Mesure:
    nom: str
    dax: str
    format: str = "#,##0"
    dossier: str = ""


@dataclass(frozen=True)
class Table:
    nom: str
    colonnes: tuple[Colonne, ...]
    mesures: tuple[Mesure, ...] = field(default_factory=tuple)
    masquee: bool = False


DATE = "dd/MM/yyyy"
F = "fait_offre"

MESURES = (
    Mesure("Offres", f"COUNTROWS('{F}')", dossier="Volumes"),
    Mesure("Alternances", f"CALCULATE([Offres], '{F}'[Contrat] = \"Alternance\")", dossier="Volumes"),
    Mesure("Stages", f"CALCULATE([Offres], '{F}'[Contrat] = \"Stage\")", dossier="Volumes"),
    Mesure("Part d'alternance", "DIVIDE([Alternances], [Offres])", "0.0 %", "Volumes"),
    Mesure("Entreprises", f"DISTINCTCOUNT('{F}'[Entreprise])", dossier="Volumes"),
    Mesure("Offres des 7 derniers jours",
           f"CALCULATE([Offres], '{F}'[Date de publication] >= TODAY() - 6)", dossier="Volumes"),
    Mesure("Arrivées sur 24 h", f"CALCULATE([Offres], '{F}'[Arrivée le] >= NOW() - 1)", dossier="Volumes"),
    Mesure("Offres citant la compétence",
           "DISTINCTCOUNT('pont_offre_competence'[offre_id])", dossier="Compétences"),
    Mesure("Offres analysables",
           f"CALCULATE([Offres], '{F}'[Nb compétences] > 0, REMOVEFILTERS('dim_competence'))",
           dossier="Compétences"),
    Mesure("Part des offres analysables",
           "DIVIDE([Offres citant la compétence], [Offres analysables])", "0 %", "Compétences"),
    Mesure("Taux de localisation",
           "DIVIDE(CALCULATE([Offres], 'dim_lieu'[Région] <> \"Non précisé\"), [Offres])", "0 %", "Qualité"),
    Mesure("Part avec description",
           f"DIVIDE(CALCULATE([Offres], '{F}'[Avec description] = TRUE()), [Offres])", "0 %", "Qualité"),
    Mesure("Part avec compétences",
           f"DIVIDE(CALCULATE([Offres], '{F}'[Nb compétences] > 0), [Offres])", "0 %", "Qualité"),
    Mesure("Dernier chargement", "MAX('journal_chargement'[Exécution])", "dd/MM HH:mm", "Qualité"),
)

TABLES = (
    Table(F, (
        Colonne("offre_id", "string", masquee=True), Colonne("titre", "string"),
        Colonne("metier", "string"), Colonne("type_contrat", "string"),
        Colonne("contrat_brut", "string", masquee=True), Colonne("source", "string"),
        Colonne("entreprise", "string"), Colonne("lieu_id", "int64", masquee=True),
        Colonne("date_publication", "dateTime", format=DATE),
        Colonne("collectee_le", "dateTime", format="dd/MM/yyyy HH:mm"),
        Colonne("a_description", "boolean"), Colonne("nb_competences", "int64"),
        Colonne("lien", "string", categorie="WebUrl"),
    ), MESURES),
    Table("dim_lieu", (
        Colonne("lieu_id", "int64", masquee=True), Colonne("ville", "string"),
        Colonne("code_departement", "string"), Colonne("departement", "string"),
        Colonne("region", "string"),
    )),
    Table("dim_competence", (
        Colonne("competence_id", "int64", masquee=True), Colonne("competence", "string"),
        Colonne("categorie", "string"),
    )),
    Table("pont_offre_competence", (
        Colonne("offre_id", "string", masquee=True), Colonne("competence_id", "int64", masquee=True),
    ), masquee=True),
    Table("dim_date", (
        Colonne("date_jour", "dateTime", format=DATE), Colonne("annee", "int64"),
        Colonne("mois", "int64", masquee=True), Colonne("nom_mois", "string", tri_par="mois"),
        Colonne("annee_mois", "string"), Colonne("semaine_iso", "int64"),
        Colonne("debut_semaine", "dateTime", format=DATE),
        Colonne("jour_semaine", "string", tri_par="num_jour_semaine"),
        Colonne("num_jour_semaine", "int64", masquee=True),
    )),
    Table("journal_chargement", (
        Colonne("execution_id", "int64", masquee=True),
        Colonne("charge_le", "dateTime", format="dd/MM/yyyy HH:mm"),
        Colonne("nb_offres", "int64"), Colonne("nb_nouvelles_24h", "int64"),
        Colonne("nb_lieux_identifies", "int64"), Colonne("nb_avec_competences", "int64"),
        Colonne("duree_secondes", "double", format="0.0"),
    )),
)

# (de, vers, filtrage dans les deux sens ?)
RELATIONS = (
    (f"{F}.lieu_id", "dim_lieu.lieu_id", False),
    (f"{F}.date_publication", "dim_date.date_jour", False),
    ("pont_offre_competence.offre_id", f"{F}.offre_id", True),
    ("pont_offre_competence.competence_id", "dim_competence.competence_id", False),
)


def _colonne_tmdl(table: str, c: Colonne) -> list[str]:
    lignes = [f"{T}column {nom_tmdl(affiche(table, c.nom))}", f"{T*2}dataType: {c.type}"]
    if c.masquee:
        lignes.append(f"{T*2}isHidden")
    if c.format:
        lignes.append(f"{T*2}formatString: {c.format}")
    elif c.type in ("int64", "double"):
        lignes.append(f"{T*2}formatString: 0")
    if c.categorie:
        lignes.append(f"{T*2}dataCategory: {c.categorie}")
    if c.tri_par:
        lignes.append(f"{T*2}sortByColumn: {nom_tmdl(affiche(table, c.tri_par))}")
    lignes += [f"{T*2}lineageTag: {tag(table, c.nom)}", f"{T*2}summarizeBy: none",
               f"{T*2}sourceColumn: {c.nom}", "", f"{T*2}annotation SummarizationSetBy = Automatic"]
    if c.type == "dateTime" and c.format == DATE:
        lignes += ["", f"{T*2}annotation UnderlyingDateTimeDataType = Date"]
    return lignes + [""]


def _mesure_tmdl(table: str, m: Mesure) -> list[str]:
    nom = m.nom.replace("'", "''")  # TMDL : apostrophe doublée dans un nom entre quotes
    lignes = [f"{T}measure '{nom}' = {m.dax}", f"{T*2}formatString: {m.format}"]
    if m.dossier:
        lignes.append(f"{T*2}displayFolder: {m.dossier}")
    return lignes + [f"{T*2}lineageTag: {tag(table, 'mesure', m.nom)}", ""]


def table_tmdl(t: Table) -> str:
    lignes = [f"table {t.nom}"]
    if t.masquee:
        lignes.append(f"{T}isHidden")
    lignes += [f"{T}lineageTag: {tag(t.nom)}", ""]
    for m in t.mesures:
        lignes += _mesure_tmdl(t.nom, m)
    for c in t.colonnes:
        lignes += _colonne_tmdl(t.nom, c)
    lignes += [
        f"{T}partition {t.nom} = m", f"{T*2}mode: directQuery", f"{T*2}source =",
        f"{T*4}let", f"{T*4}    Source = PostgreSQL.Database(Serveur, Base),",
        f"{T*4}    Donnees = Source{{[Schema=\"observatoire\",Item=\"{t.nom}\"]}}[Data]",
        f"{T*4}in", f"{T*4}    Donnees", "",
        f"{T}annotation PBI_ResultType = Table", "",
    ]
    return "\n".join(lignes)


def expressions_tmdl(serveur: str, base: str) -> str:
    lignes = []
    for nom, valeur in (("Serveur", serveur), ("Base", base)):
        lignes += [
            f'expression {nom} = "{valeur}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
            f"{T}lineageTag: {tag('parametre', nom)}", "",
            f"{T}annotation PBI_ResultType = Text", "",
        ]
    return "\n".join(lignes)


def model_tmdl() -> str:
    ordre = ", ".join(f'"{t.nom}"' for t in TABLES)
    lignes = [
        "model Model", f"{T}culture: fr-FR", f"{T}defaultPowerBIDataSourceVersion: powerBI_V3",
        f"{T}discourageImplicitMeasures", f"{T}sourceQueryCulture: fr-FR",
        f"{T}dataAccessOptions", f"{T*2}legacyRedirects", f"{T*2}returnErrorValuesAsNull", "",
        f"annotation PBI_QueryOrder = [\"Serveur\", \"Base\", {ordre}]", "",
        "annotation __PBI_TimeIntelligenceEnabled = 0", "",
    ]
    lignes += [f"ref table {t.nom}" for t in TABLES]
    return "\n".join(lignes) + "\n"


def relations_tmdl() -> str:
    lignes = []
    def reference(chemin: str) -> str:
        table, colonne = chemin.split(".")
        return f"{table}.{nom_tmdl(affiche(table, colonne))}"

    for de, vers, deux_sens in RELATIONS:
        lignes.append(f"relationship {tag('relation', de, vers)}")
        if deux_sens:
            lignes.append(f"{T}crossFilteringBehavior: bothDirections")
        lignes += [f"{T}fromColumn: {reference(de)}", f"{T}toColumn: {reference(vers)}", ""]
    return "\n".join(lignes)


def fichiers_modele(serveur: str, base: str) -> dict[str, str]:
    """Chemins relatifs (dans Observatoire.SemanticModel) -> contenu."""
    fichiers = {
        "definition/database.tmdl": f"database\n{T}compatibilityLevel: 1601\n",
        "definition/model.tmdl": model_tmdl(),
        "definition/expressions.tmdl": expressions_tmdl(serveur, base),
        "definition/relationships.tmdl": relations_tmdl(),
    }
    for t in TABLES:
        fichiers[f"definition/tables/{t.nom}.tmdl"] = table_tmdl(t)
    return fichiers
