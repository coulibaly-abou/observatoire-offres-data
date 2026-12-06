-- Rôles et droits de l'observatoire (exécuté une fois par initialiser.ps1, en super-utilisateur).
-- Variables psql : mdp_meta, mdp_etl, mdp_powerbi, base_offres. Rejouable sans risque.

-- 1. Rôles (créés s'ils n'existent pas, mots de passe toujours remis à jour)
SELECT 'CREATE ROLE airflow_meta LOGIN' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'airflow_meta')\gexec
SELECT 'CREATE ROLE airflow_etl LOGIN' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'airflow_etl')\gexec
SELECT 'CREATE ROLE powerbi_lecteur LOGIN' WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'powerbi_lecteur')\gexec
ALTER ROLE airflow_meta PASSWORD :'mdp_meta';
ALTER ROLE airflow_etl PASSWORD :'mdp_etl';
ALTER ROLE powerbi_lecteur PASSWORD :'mdp_powerbi';

-- 2. Base technique d'Airflow (historique des exécutions), séparée des offres
SELECT 'CREATE DATABASE airflow_meta OWNER airflow_meta' WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'airflow_meta')\gexec

-- 3. Dans la base des offres
\connect :base_offres
CREATE SCHEMA IF NOT EXISTS observatoire AUTHORIZATION airflow_etl;

-- Airflow lit UNIQUEMENT les colonnes « marché » des offres (pas les candidatures ni les fichiers)
GRANT USAGE ON SCHEMA alternance TO airflow_etl;
REVOKE ALL ON alternance.offres FROM airflow_etl;
GRANT SELECT (id, titre, entreprise, adresse, departement, publiee_le, contrat, competences,
              description, source, lien_candidature, ajoutee_le)
    ON alternance.offres TO airflow_etl;

-- Power BI lit seulement le schéma observatoire
GRANT CONNECT ON DATABASE :"base_offres" TO powerbi_lecteur;
GRANT USAGE ON SCHEMA observatoire TO powerbi_lecteur;
GRANT SELECT ON ALL TABLES IN SCHEMA observatoire TO powerbi_lecteur;
ALTER DEFAULT PRIVILEGES FOR ROLE airflow_etl IN SCHEMA observatoire GRANT SELECT ON TABLES TO powerbi_lecteur;
