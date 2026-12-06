"""Construction du schéma en étoile (fonction pure) et chargement dans PostgreSQL."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from observatoire_lib.transformation import (
    COMPETENCES,
    NON_PRECISE,
    Lieu,
    competences_de,
    lieu_de,
    metier_de,
    type_contrat_de,
)

MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre")
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")

# Colonnes lues dans observatoire.stg_offres, dans cet ordre
COLONNES_STG = ("offre_id", "titre", "entreprise", "adresse", "departement", "publiee_le",
                "contrat", "competences", "description", "source", "lien", "collectee_le")


@dataclass(frozen=True)
class ModeleEtoile:
    dates: list[tuple]
    lieux: list[tuple]
    competences: list[tuple]
    faits: list[tuple]
    ponts: list[tuple]


def _date_publication(publiee_le: str | None, collectee_le: datetime | None) -> date:
    try:
        return date.fromisoformat((publiee_le or "")[:10])
    except ValueError:
        return (collectee_le or datetime.now()).date()


def ligne_date(jour: date) -> tuple:
    iso = jour.isocalendar()
    return (jour, jour.year, jour.month, MOIS[jour.month - 1], f"{jour:%Y-%m}", iso.week,
            jour - timedelta(days=jour.weekday()), JOURS[jour.weekday()], jour.weekday() + 1)


def construire_modele(lignes: list[dict], aujourd_hui: date) -> ModeleEtoile:
    """Transforme les offres brutes en tables de dimensions, de faits et de pont."""
    ids_competences = {nom: i for i, (nom, _, _) in enumerate(COMPETENCES, start=1)}
    ids_lieux: dict[Lieu, int] = {}
    faits, ponts, jours = [], [], set()

    for o in lignes:
        lieu = lieu_de(o["adresse"], o["departement"])
        lieu_id = ids_lieux.setdefault(lieu, len(ids_lieux) + 1)
        publication = min(_date_publication(o["publiee_le"], o["collectee_le"]), aujourd_hui)
        jours.add(publication)
        trouvees = competences_de(o["titre"], o["competences"], o["description"])
        faits.append((
            o["offre_id"], (o["titre"] or NON_PRECISE).strip(), metier_de(o["titre"]),
            type_contrat_de(o["contrat"], o["titre"]), o["contrat"], o["source"] or NON_PRECISE,
            (o["entreprise"] or "").strip() or "Non précisée", lieu_id, publication,
            o["collectee_le"], bool((o["description"] or "").strip()), len(trouvees), o["lien"],
        ))
        ponts.extend((o["offre_id"], ids_competences[nom]) for nom in trouvees)

    debut = min(jours, default=aujourd_hui)
    dates = [ligne_date(debut + timedelta(days=k)) for k in range((aujourd_hui - debut).days + 1)]
    lieux = [(i, l.ville, l.code_departement, l.departement, l.region) for l, i in ids_lieux.items()]
    competences = [(ids_competences[nom], nom, cat) for nom, cat, _ in COMPETENCES]
    return ModeleEtoile(dates, lieux, competences, faits, ponts)


TABLES_DANS_L_ORDRE = ("dim_date", "dim_lieu", "dim_competence", "fait_offre", "pont_offre_competence")


def _inserer(cur, table: str, lignes: list[tuple]) -> None:
    """INSERT compatible psycopg2 et psycopg 3 (executemany, paramètres %s)."""
    if lignes:
        marques = ", ".join(["%s"] * len(lignes[0]))
        cur.executemany(f"INSERT INTO observatoire.{table} VALUES ({marques})", lignes)


def charger(conn, modele: ModeleEtoile) -> None:
    """Remplace le contenu des tables en une seule transaction (lecteurs jamais à vide)."""
    donnees = dict(zip(TABLES_DANS_L_ORDRE, (modele.dates, modele.lieux, modele.competences,
                                             modele.faits, modele.ponts)))
    with conn.cursor() as cur:
        try:
            for table in reversed(TABLES_DANS_L_ORDRE):
                cur.execute(f"DELETE FROM observatoire.{table}")
            for table in TABLES_DANS_L_ORDRE:
                _inserer(cur, table, donnees[table])
            conn.commit()
        except Exception:
            conn.rollback()
            raise
