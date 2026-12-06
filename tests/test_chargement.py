"""Tests de construire_modele (schéma en étoile, sans base de données)."""
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dags"))

from observatoire_lib.chargement import construire_modele  # noqa: E402


def _offre(offre_id: str, **champs) -> dict:
    base = {"offre_id": offre_id, "titre": "Stage Data Analyst", "entreprise": "ACME",
            "adresse": "Paris (75)", "departement": None, "publiee_le": "2026-12-01",
            "contrat": "Stage", "competences": None, "description": "SQL et Python",
            "source": "Indeed", "lien": "https://exemple.fr",
            "collectee_le": datetime(2026, 12, 2, tzinfo=timezone.utc)}
    return {**base, **champs}


def test_construire_modele_cree_une_etoile_coherente():
    lignes = [_offre("a"), _offre("b", adresse="Toulouse", description="Power BI"),
              _offre("c", adresse="Paris (75)", entreprise="", description="")]
    modele = construire_modele(lignes, aujourd_hui=date(2026, 12, 6))

    assert len(modele.faits) == 3
    assert len(modele.lieux) == 2  # Paris partagé par a et c
    ids_lieux = {lieu[0] for lieu in modele.lieux}
    assert all(f[7] in ids_lieux for f in modele.faits)
    ids_comp = {c[0] for c in modele.competences}
    assert all(p[1] in ids_comp for p in modele.ponts)
    assert {p[0] for p in modele.ponts} == {"a", "b"}  # « c » n'a ni description ni compétence
    assert modele.faits[2][11] == 0
    assert modele.faits[2][6] == "Non précisée"
    assert modele.faits[2][10] is False


def test_construire_modele_couvre_toutes_les_dates():
    lignes = [_offre("a", publiee_le="2026-11-28"), _offre("b", publiee_le="2026-12-06")]
    modele = construire_modele(lignes, aujourd_hui=date(2026, 12, 6))
    jours = [d[0] for d in modele.dates]
    assert jours[0] == date(2026, 11, 28)
    assert jours[-1] == date(2026, 12, 6)
    assert len(jours) == 9


def test_date_future_ou_invalide_est_ramenee():
    lignes = [_offre("a", publiee_le="2027-01-15"), _offre("b", publiee_le="hier")]
    modele = construire_modele(lignes, aujourd_hui=date(2026, 12, 6))
    assert modele.faits[0][8] == date(2026, 12, 6)
    assert modele.faits[1][8] == date(2026, 12, 2)
