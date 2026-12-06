"""Génère le projet Power BI (Observatoire.pbip) dans le dossier powerbi/.

Usage : python powerbi/generateur/generer.py
Lit seulement BASE_OFFRES dans .env (jamais les mots de passe).
"""
import json
import shutil
import sys
from pathlib import Path

from modele import fichiers_modele
from rapport import fichiers_rapport

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[1]
SORTIE = RACINE / "powerbi"
SERVEUR = "localhost:5433"  # relais Docker (5432 = PostgreSQL Windows)


def lire_base() -> str:
    for ligne in (RACINE / ".env").read_text(encoding="utf-8").splitlines():
        if ligne.startswith("BASE_OFFRES="):
            return ligne.split("=", 1)[1].strip()
    raise SystemExit("BASE_OFFRES absent de .env : lancez d'abord initialiser.ps1")


def plateforme(type_: str) -> str:
    return json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": type_, "displayName": "Observatoire"},
        "config": {"version": "2.0", "logicalId": "00000000-0000-0000-0000-000000000000"},
    }, indent=2) + "\n"


def ecrire(dossier: Path, fichiers: dict[str, str]) -> None:
    for chemin, contenu in fichiers.items():
        cible = dossier / chemin
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_text(contenu, encoding="utf-8", newline="\n")


def main() -> None:
    theme_de_base = (ICI / "CY24SU10.json").read_text(encoding="utf-8")
    modele = SORTIE / "Observatoire.SemanticModel"
    rapport = SORTIE / "Observatoire.Report"
    for dossier in (modele / "definition", rapport / "definition"):
        if dossier.exists():
            shutil.rmtree(dossier)  # régénération complète, sans fichiers orphelins

    ecrire(modele, {**fichiers_modele(SERVEUR, lire_base()),
                    "definition.pbism": json.dumps({"version": "4.0", "settings": {}}, indent=2) + "\n",
                    ".platform": plateforme("SemanticModel")})
    ecrire(rapport, {**fichiers_rapport(theme_de_base), ".platform": plateforme("Report")})
    ecrire(SORTIE, {"Observatoire.pbip": json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": "Observatoire.Report"}}],
        "settings": {"enableAutoRecovery": True}}, indent=2) + "\n"})
    nb = sum(1 for _ in SORTIE.rglob("*") if _.is_file())
    sys.stdout.write(f"Projet Power BI généré : {SORTIE / 'Observatoire.pbip'} ({nb} fichiers)\n")


if __name__ == "__main__":
    main()
