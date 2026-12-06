-- Schéma en étoile de l'observatoire (exécuté par la tâche preparer_schema du DAG).
-- Idempotent : peut être rejoué à chaque exécution.

-- Zone de transit : copie brute des colonnes utiles, remplacée à chaque exécution
CREATE TABLE IF NOT EXISTS observatoire.stg_offres (
    offre_id         TEXT PRIMARY KEY,
    titre            TEXT,
    entreprise       TEXT,
    adresse          TEXT,
    departement      TEXT,
    publiee_le       TEXT,
    contrat          TEXT,
    competences      TEXT,
    description      TEXT,
    source           TEXT,
    lien             TEXT,
    collectee_le     TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS observatoire.dim_date (
    date_jour       DATE PRIMARY KEY,
    annee           INTEGER NOT NULL,
    mois            INTEGER NOT NULL,
    nom_mois        TEXT NOT NULL,
    annee_mois      TEXT NOT NULL,   -- « 2026-11 », triable
    semaine_iso     INTEGER NOT NULL,
    debut_semaine   DATE NOT NULL,   -- lundi de la semaine
    jour_semaine    TEXT NOT NULL,
    num_jour_semaine INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS observatoire.dim_lieu (
    lieu_id          INTEGER PRIMARY KEY,
    ville            TEXT NOT NULL,
    code_departement TEXT NOT NULL,
    departement      TEXT NOT NULL,
    region           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS observatoire.dim_competence (
    competence_id INTEGER PRIMARY KEY,
    competence    TEXT NOT NULL UNIQUE,
    categorie     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS observatoire.fait_offre (
    offre_id          TEXT PRIMARY KEY,
    titre             TEXT NOT NULL,
    metier            TEXT NOT NULL,
    type_contrat      TEXT NOT NULL,
    contrat_brut      TEXT,
    source            TEXT NOT NULL,
    entreprise        TEXT NOT NULL,
    lieu_id           INTEGER NOT NULL REFERENCES observatoire.dim_lieu (lieu_id),
    date_publication  DATE NOT NULL REFERENCES observatoire.dim_date (date_jour),
    collectee_le      TIMESTAMPTZ,
    a_description     BOOLEAN NOT NULL,
    nb_competences    INTEGER NOT NULL,
    lien              TEXT
);

CREATE TABLE IF NOT EXISTS observatoire.pont_offre_competence (
    offre_id      TEXT NOT NULL REFERENCES observatoire.fait_offre (offre_id),
    competence_id INTEGER NOT NULL REFERENCES observatoire.dim_competence (competence_id),
    PRIMARY KEY (offre_id, competence_id)
);

-- Suivi des exécutions du pipeline (page « Qualité » du rapport)
CREATE TABLE IF NOT EXISTS observatoire.journal_chargement (
    execution_id         BIGSERIAL PRIMARY KEY,
    charge_le            TIMESTAMPTZ NOT NULL DEFAULT now(),
    nb_offres            INTEGER NOT NULL,
    nb_nouvelles_24h     INTEGER NOT NULL,
    nb_lieux_identifies  INTEGER NOT NULL,
    nb_avec_competences  INTEGER NOT NULL,
    duree_secondes       NUMERIC(8, 2) NOT NULL
);
