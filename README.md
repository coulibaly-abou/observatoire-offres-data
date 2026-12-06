# Observatoire des offres data (stages et alternance)

Pipeline de données automatisé qui suit chaque jour le marché des offres de stage et d'alternance en data, et le présente dans un rapport Power BI toujours à jour.

```
Collecte n8n (7 h)            Airflow (8 h)                                   Power BI
API La bonne alternance  ─►  preparer_schema ─► extraire ─► transformer_charger ─► rapport 5 pages
Alertes e-mail (HelloWork,     │                                   │                (DirectQuery :
LinkedIn, Indeed, PASS...)     │                                   ▼                 toujours à jour)
        │                      │                         controler_qualite ─► journaliser
        ▼                      ▼
PostgreSQL  alternance.offres ─────────►  PostgreSQL  schéma « observatoire » (étoile)
```

![Page « Vue d'ensemble » du rapport Power BI](docs/apercu_vue_ensemble.png)

## Ce que fait le projet

- **Extraire** : copie chaque jour les offres collectées par un workflow n8n (12 colonnes « marché » seulement, droits SQL limités par colonne).
- **Transformer** (Python, testé) :
  - lieu : ville, département et région déduits d'adresses libres (« 75001 Paris », « Nanterre - 92 », « Paris (75) », ville seule, région seule) ;
  - métier : Data Analyst, Data Scientist, Data Engineer, IA / ML, BI, SIG… à partir du titre ;
  - contrat : stage ou alternance ;
  - compétences : 28 compétences reconnues par expressions régulières (SQL, Python, R, Power BI, Machine Learning, IA générative…), en évitant les faux positifs (« R&D », « tableau de bord »).
- **Charger** : schéma en étoile dans PostgreSQL, remplacé en une seule transaction (le rapport ne voit jamais de tables vides).
- **Contrôler** : aucune offre perdue, taux de localisation, journal de chaque exécution.
- **Restituer** : rapport Power BI en **DirectQuery**, sans actualisation manuelle.

## Modèle de données

| Table | Rôle |
|---|---|
| `fait_offre` | une ligne par offre : métier, contrat, source, entreprise, date, lien |
| `dim_lieu` | ville, département, région |
| `dim_date` | calendrier (semaine ISO, mois…) |
| `dim_competence` | 28 compétences et leur famille |
| `pont_offre_competence` | relation plusieurs-à-plusieurs offre ↔ compétence |
| `journal_chargement` | suivi des exécutions (page « Qualité ») |

## Rapport Power BI

1. **Vue d'ensemble** : volumes, offres par semaine, stage ou alternance, métiers, sources
2. **Compétences** : part des offres analysables qui citent chaque compétence
3. **Géographie** : régions, départements, villes
4. **Entreprises et offres** : qui recrute, liste des offres avec lien
5. **Qualité du pipeline** : dernier chargement, taux de localisation, historique des exécutions

Le rapport est stocké au format **PBIP** (fichiers texte TMDL + PBIR), généré par `powerbi/generateur/generer.py` : il est versionnable et relisible dans Git.

## Stack

Apache Airflow 3.4 (Docker) · PostgreSQL 16 · Python 3 · Power BI Desktop (PBIP, DirectQuery, DAX) · pytest · n8n (collecte)

## Installation

Prérequis : Docker Desktop, le projet n8n de collecte démarré (son PostgreSQL), Power BI Desktop (version Microsoft Store récente).

```powershell
.\initialiser.ps1                         # mots de passe (.env), rôles PostgreSQL, démarrage d'Airflow
python powerbi\generateur\generer.py      # (re)génère le projet Power BI
```

- Airflow : http://localhost:8085 (utilisateur `admin`, mot de passe `MDP_ADMIN_AIRFLOW` dans `.env`)
- Power BI : ouvrir `powerbi/Observatoire.pbip`, puis à la première connexion choisir **Base de données**, utilisateur `powerbi_lecteur`, mot de passe `MDP_POWERBI` (dans `.env`).

## Tests

```powershell
python -m pytest tests -q
```

## Limites connues

- Les alertes LinkedIn et Indeed ne fournissent que le titre et la ville : les compétences ne sont mesurables que sur les annonces avec un vrai texte (HelloWork, PASS, France Travail). Le rapport l'indique et calcule les pourcentages sur ces offres « analysables ».
- La détection des compétences par expressions régulières est volontairement simple et explicable ; elle peut manquer des formulations rares.
- Les offres reflètent les recherches de l'auteur (mots-clés data, préférence géographique) : c'est un observatoire de ce marché ciblé, pas de tout le marché français.

## Sécurité

- Aucun secret dans le dépôt : `.env` (généré) et `config/` sont ignorés par Git.
- Trois rôles PostgreSQL à droits minimaux : `airflow_etl` (lecture de 12 colonnes, écriture dans `observatoire`), `powerbi_lecteur` (lecture seule de `observatoire`), `airflow_meta` (base technique d'Airflow).
