"""DAG Airflow : observatoire des offres data (stages et alternance).

Chaque jour à 8h (après la collecte n8n de 7h) :
preparer_schema -> extraire -> transformer_charger -> controler_qualite -> journaliser
"""
import logging
import time
from datetime import date, timedelta
from pathlib import Path

import pendulum
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sdk import dag, task

from observatoire_lib.chargement import COLONNES_STG, charger, construire_modele

CONNEXION = "observatoire_pg"
DOSSIER_SQL = Path(__file__).resolve().parent.parent / "sql"
SEUIL_LIEUX_IDENTIFIES = 0.5  # en dessous : avertissement dans les journaux
journal = logging.getLogger(__name__)


def _hook() -> PostgresHook:
    return PostgresHook(postgres_conn_id=CONNEXION)


@dag(
    dag_id="observatoire_offres_data",
    schedule="0 8 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz="Europe/Paris"),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["observatoire", "etl", "power-bi"],
    doc_md=__doc__,
)
def observatoire_offres_data():
    @task
    def preparer_schema() -> None:
        _hook().run((DOSSIER_SQL / "02_schema.sql").read_text(encoding="utf-8"))

    @task
    def extraire() -> float:
        """Copie les colonnes utiles des offres n8n dans la zone de transit."""
        debut = time.time()
        conn = _hook().get_conn()
        try:
            with conn.cursor() as cur:
                cur.execute("TRUNCATE observatoire.stg_offres")
                cur.execute("""
                    INSERT INTO observatoire.stg_offres
                    SELECT id, titre, entreprise, adresse, departement, publiee_le, contrat,
                           competences, description, source, lien_candidature, ajoutee_le
                    FROM alternance.offres""")
                journal.info("%s offres copiées en zone de transit", cur.rowcount)
            conn.commit()
        finally:
            conn.close()
        return debut

    @task
    def transformer_charger(debut: float) -> float:
        colonnes = ", ".join(COLONNES_STG)
        lignes = [dict(zip(COLONNES_STG, r))
                  for r in _hook().get_records(f"SELECT {colonnes} FROM observatoire.stg_offres")]
        maintenant = pendulum.now("Europe/Paris")
        modele = construire_modele(lignes, date(maintenant.year, maintenant.month, maintenant.day))
        conn = _hook().get_conn()
        try:
            charger(conn, modele)
        finally:
            conn.close()
        journal.info("Chargé : %s offres, %s lieux, %s liens offre-compétence",
                     len(modele.faits), len(modele.lieux), len(modele.ponts))
        return debut

    @task
    def controler_qualite(debut: float) -> dict:
        nb_stg, nb_faits, sans_lieu, avec_comp, nouvelles = _hook().get_first("""
            SELECT (SELECT count(*) FROM observatoire.stg_offres),
                   (SELECT count(*) FROM observatoire.fait_offre),
                   (SELECT count(*) FROM observatoire.fait_offre f
                      JOIN observatoire.dim_lieu l USING (lieu_id) WHERE l.region = 'Non précisé'),
                   (SELECT count(*) FROM observatoire.fait_offre WHERE nb_competences > 0),
                   (SELECT count(*) FROM observatoire.fait_offre
                      WHERE collectee_le >= now() - interval '24 hours')""")
        if nb_faits == 0:
            raise ValueError("Aucune offre chargée : vérifier la collecte n8n.")
        if nb_faits != nb_stg:
            raise ValueError(f"Offres perdues pendant la transformation : {nb_stg} -> {nb_faits}")
        identifies = nb_faits - sans_lieu
        if identifies / nb_faits < SEUIL_LIEUX_IDENTIFIES:
            journal.warning("Seulement %s/%s offres localisées", identifies, nb_faits)
        return {"nb_offres": nb_faits, "nb_nouvelles_24h": nouvelles,
                "nb_lieux_identifies": identifies, "nb_avec_competences": avec_comp,
                "duree_secondes": round(time.time() - debut, 2)}

    @task
    def journaliser(stats: dict) -> None:
        _hook().run(
            """INSERT INTO observatoire.journal_chargement
               (nb_offres, nb_nouvelles_24h, nb_lieux_identifies, nb_avec_competences, duree_secondes)
               VALUES (%(nb_offres)s, %(nb_nouvelles_24h)s, %(nb_lieux_identifies)s,
                       %(nb_avec_competences)s, %(duree_secondes)s)""",
            parameters=stats,
        )
        journal.info("Exécution journalisée : %s", stats)

    debut = extraire()
    preparer_schema() >> debut
    journaliser(controler_qualite(transformer_charger(debut)))


observatoire_offres_data()
