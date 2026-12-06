"""Rapport Power BI (format PBIR) : 5 pages, thème sombre, logo, générées en Python."""
import base64
import hashlib
import json

from modele import affiche

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
F = "fait_offre"

# Palette sombre (accords avec le portfolio : nuit, cyan, rouge corail)
NUIT, CARTE, BORD = "#0B1220", "#131C2E", "#1E2A44"
TEXTE, TEXTE_DOUX, TEXTE_PALE = "#E2E8F0", "#94A3B8", "#64748B"
CYAN, CORAIL, AMBRE = "#38BDF8", "#F43F5E", "#FBBF24"


def _solide(couleur: str) -> dict:
    return {"solid": {"color": couleur}}


THEME = {
    "name": "Observatoire sombre",
    "dataColors": [CYAN, CORAIL, AMBRE, "#34D399", "#A78BFA", "#60A5FA", "#FB923C", TEXTE_DOUX],
    "background": CARTE, "foreground": TEXTE, "backgroundLight": "#1E293B", "backgroundNeutral": "#334155",
    "foregroundNeutralSecondary": TEXTE_DOUX, "foregroundNeutralTertiary": TEXTE_PALE, "tableAccent": CYAN,
    "textClasses": {"callout": {"color": "#F8FAFC", "fontFace": "Segoe UI Semibold"},
                    "title": {"color": TEXTE}, "header": {"color": TEXTE}, "label": {"color": "#CBD5E1"}},
    "visualStyles": {
        "page": {"*": {"background": [{"color": _solide(NUIT), "transparency": 0}],
                       "outspace": [{"color": _solide(NUIT), "transparency": 0}]}},
        "*": {"*": {
            "background": [{"show": True, "color": _solide(CARTE), "transparency": 0}],
            "border": [{"show": True, "color": _solide(BORD), "radius": 12}],
            "title": [{"fontColor": _solide(TEXTE), "fontSize": 12, "bold": True}],
            "visualHeader": [{"show": False}],
            "dropShadow": [{"show": False}],
            "categoryAxis": [{"labelColor": _solide("#CBD5E1"), "gridlineShow": False}],
            "valueAxis": [{"labelColor": _solide(TEXTE_DOUX), "gridlineColor": _solide(BORD)}],
            "labels": [{"color": _solide(TEXTE)}],
            "legend": [{"labelColor": _solide("#CBD5E1")}],
        }},
        "textbox": {"*": {"background": [{"show": False}], "border": [{"show": False}]}},
        "image": {"*": {"background": [{"show": False}], "border": [{"show": False}]}},
        "tableEx": {"*": {
            "grid": [{"gridHorizontalColor": _solide(BORD), "gridVertical": False, "rowPadding": 4}],
            "columnHeaders": [{"fontColor": _solide(TEXTE), "backColor": _solide("#1E293B")}],
            "values": [{"fontColorPrimary": _solide("#CBD5E1"), "backColorPrimary": _solide(CARTE),
                        "fontColorSecondary": _solide("#CBD5E1"), "backColorSecondary": _solide("#162036")}],
        }},
        "slicer": {"*": {"items": [{"fontColor": _solide(TEXTE), "background": _solide(CARTE)}]}},
    },
}

LOGO_SVG = f"""<svg xmlns='http://www.w3.org/2000/svg' width='520' height='120' viewBox='0 0 520 120'>
<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>
<stop offset='0' stop-color='{CYAN}'/><stop offset='1' stop-color='{CORAIL}'/></linearGradient></defs>
<rect x='6' y='10' width='100' height='100' rx='24' fill='url(#g)'/>
<text x='56' y='76' text-anchor='middle' font-family='Segoe UI, Arial' font-weight='700' font-size='44' fill='#FFFFFF'>AC</text>
<text x='128' y='58' font-family='Segoe UI, Arial' font-weight='700' font-size='38' fill='{TEXTE}'>Coulibaly</text>
<text x='130' y='94' font-family='Segoe UI, Arial' font-size='24' fill='{TEXTE_DOUX}'>Recherche d’alternance data</text>
</svg>"""


def _ident(*parties: str) -> str:
    return hashlib.sha1("/".join(parties).encode()).hexdigest()[:20]


def _lit(valeur: str) -> dict:
    return {"expr": {"Literal": {"Value": valeur}}}


def _texte_lit(texte: str) -> dict:
    return _lit("'" + texte.replace("'", "''") + "'")


def _couleur(couleur: str) -> dict:
    return {"solid": {"color": _texte_lit(couleur)}}


def colonne(table: str, nom_sql: str) -> tuple[dict, str]:
    nom = affiche(table, nom_sql)
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": nom}}, f"{table}.{nom}"


def mesure(nom: str, table: str = F) -> tuple[dict, str]:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": nom}}, f"{table}.{nom}"


def _conteneur(page: str, n: int, pos: tuple, contenu: dict) -> dict:
    x, y, w, h = pos
    return {
        "$schema": f"{SCHEMA}/visualContainer/1.6.0/schema.json",
        "name": _ident(page, str(n)),
        "position": {"x": x, "y": y, "z": n * 1000, "height": h, "width": w, "tabOrder": n * 1000},
        "visual": contenu,
    }


def visuel(page: str, n: int, type_: str, pos: tuple, roles: dict, titre: str | None = None,
           tri: tuple | None = None, objets: dict | None = None) -> dict:
    """Un visuel PBIR. roles = {"Category": [champ, ...], "Y": [...]}; tri = (champ, "Descending")."""
    etat = {role: {"projections": [{"field": c, "queryRef": ref, "active": True} if role == "Category"
                                   else {"field": c, "queryRef": ref} for c, ref in champs]}
            for role, champs in roles.items()}
    requete = {"queryState": etat}
    if tri:
        requete["sortDefinition"] = {"sort": [{"field": tri[0][0], "direction": tri[1]}]}
    contenu = {"visualType": type_, "query": requete, "drillFilterOtherVisuals": True}
    if objets:
        contenu["objects"] = objets
    if titre:
        contenu["visualContainerObjects"] = {"title": [{"properties": {
            "show": _lit("true"), "text": _texte_lit(titre)}}]}
    return _conteneur(page, n, pos, contenu)


def texte(page: str, n: int, pos: tuple, lignes: list[tuple[str, int, bool, str]]) -> dict:
    """Zone de texte : lignes = [(texte, taille_pt, gras, couleur)]."""
    paragraphes = [{"textRuns": [{"value": t, "textStyle": {
        "fontFamily": "Segoe UI Semibold" if gras else "Segoe UI", "fontSize": f"{taille}pt",
        "color": couleur, **({"fontWeight": "bold"} if gras else {})}}]} for t, taille, gras, couleur in lignes]
    contenu = {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paragraphes}}]},
               "drillFilterOtherVisuals": True}
    return _conteneur(page, n, pos, contenu)


def logo(page: str) -> dict:
    url = "data:image/svg+xml;base64," + base64.b64encode(LOGO_SVG.encode("utf-8")).decode()
    contenu = {"visualType": "image", "objects": {"general": [{"properties": {
        "imageUrl": _texte_lit(url)}}], "imageScaling": [{"properties": {"imageScalingType": _texte_lit("Fit")}}]},
        "drillFilterOtherVisuals": True}
    return _conteneur(page, 0, (16, 10, 250, 58), contenu)


def carte(page: str, n: int, pos: tuple, champ: tuple, libelle: str, couleur: str = CYAN) -> dict:
    objets = {"labels": [{"properties": {"fontSize": _lit("28D"), "color": _couleur(couleur)}}],
              "categoryLabels": [{"properties": {"show": _lit("false")}}]}
    return visuel(page, n, "card", pos, {"Values": [champ]}, libelle, objets=objets)


def segment(page: str, n: int, pos: tuple, champ: tuple, titre: str) -> dict:
    objets = {"data": [{"properties": {"mode": _texte_lit("Dropdown")}}],
              "header": [{"properties": {"show": _lit("false")}}]}
    return visuel(page, n, "slicer", pos, {"Values": [champ]}, titre, objets=objets)


OBJETS_BARRES = {
    "categoryAxis": [{"properties": {"showAxisTitle": _lit("false")}}],
    "valueAxis": [{"properties": {"show": _lit("false"), "showAxisTitle": _lit("false")}}],
    "labels": [{"properties": {"show": _lit("true"), "color": _couleur(TEXTE)}}],
}


def barres(page: str, n: int, pos: tuple, categorie: tuple, valeur: tuple, titre: str,
           type_: str = "clusteredBarChart", tri: tuple | None = None) -> dict:
    return visuel(page, n, type_, pos, {"Category": [categorie], "Y": [valeur]}, titre,
                  tri=tri or (valeur, "Descending"), objets=OBJETS_BARRES)


def tableau(page: str, n: int, pos: tuple, champs: list[tuple], titre: str, tri: tuple) -> dict:
    return visuel(page, n, "tableEx", pos, {"Values": champs}, titre, tri=tri)


def entete(page: str, titre: str, sous_titre: str, filtres: bool = True) -> list[dict]:
    visuels = [logo(page), texte(page, 1, (282, 10, 640, 64), [(titre, 20, True, TEXTE),
                                                                (sous_titre, 10, False, TEXTE_DOUX)])]
    if filtres:
        visuels += [segment(page, 2, (934, 14, 160, 58), colonne(F, "type_contrat"), "Contrat"),
                    segment(page, 3, (1104, 14, 160, 58), colonne(F, "metier"), "Métier")]
    return visuels


def page_vue_ensemble() -> tuple[str, list[dict]]:
    p = "vue_ensemble"
    cartes = [("Offres", "Offres suivies", CYAN), ("Alternances", "Alternances", CORAIL),
              ("Stages", "Stages", AMBRE), ("Entreprises", "Entreprises", CYAN),
              ("Arrivées sur 24 h", "Nouvelles (24 h)", "#34D399")]
    visuels = entete(p, "Le marché des offres data", "Stages et alternances repérés chaque jour · mis à jour par Airflow à 8 h")
    for k, (m, libelle, couleur) in enumerate(cartes):
        visuels.append(carte(p, 10 + k, (16 + k * 252, 84, 240, 96), mesure(m), libelle, couleur))
    visuels += [
        barres(p, 20, (16, 192, 760, 250), colonne("dim_date", "debut_semaine"), mesure("Offres"),
               "Offres publiées par semaine", "clusteredColumnChart",
               tri=(colonne("dim_date", "debut_semaine"), "Ascending")),
        visuel(p, 21, "donutChart", (788, 192, 476, 250),
               {"Category": [colonne(F, "type_contrat")], "Y": [mesure("Offres")]}, "Stage ou alternance ?",
               objets={"legend": [{"properties": {"show": _lit("true"), "position": _texte_lit("Bottom")}}],
                       "labels": [{"properties": {"labelStyle": _texte_lit("Data value, percent of total"),
                                                  "color": _couleur(TEXTE)}}]}),
        barres(p, 22, (16, 454, 520, 258), colonne(F, "metier"), mesure("Offres"), "Quels métiers ?"),
        tableau(p, 23, (548, 454, 716, 258),
                [colonne(F, "collectee_le"), colonne(F, "titre"), colonne(F, "entreprise"),
                 colonne("dim_lieu", "ville"), colonne(F, "type_contrat")],
                "Dernières offres arrivées", tri=(colonne(F, "collectee_le"), "Descending")),
    ]
    return "Vue d'ensemble", visuels


def page_competences() -> tuple[str, list[dict]]:
    p = "competences"
    return "Compétences", [
        *entete(p, "Les compétences demandées",
                "Part des offres analysables (avec un vrai texte d'annonce) qui citent chaque compétence"),
        barres(p, 10, (16, 84, 760, 628), colonne("dim_competence", "competence"),
               mesure("Part des offres analysables"), "Compétences citées dans les annonces"),
        barres(p, 11, (788, 84, 476, 300), colonne("dim_competence", "categorie"),
               mesure("Offres citant la compétence"), "Par famille de compétences"),
        carte(p, 12, (788, 396, 232, 110), mesure("Offres analysables"), "Offres analysables"),
        carte(p, 13, (1032, 396, 232, 110), mesure("Part avec compétences"), "Part du total", CORAIL),
        texte(p, 14, (788, 518, 476, 194), [
            ("À lire avec prudence", 11, True, AMBRE),
            ("Les alertes LinkedIn et Indeed ne donnent que le titre et la ville : seules les annonces "
             "HelloWork, PASS et France Travail ont un texte complet. Les pourcentages portent donc "
             "sur les offres analysables, pas sur toutes les offres.", 10, False, TEXTE_DOUX)]),
    ]


def page_geographie() -> tuple[str, list[dict]]:
    p = "geographie"
    return "Géographie", [
        *entete(p, "Où sont les offres ?", "Région, département et ville, déduits de l'adresse de l'annonce"),
        barres(p, 10, (16, 84, 600, 628), colonne("dim_lieu", "region"), mesure("Offres"), "Offres par région"),
        tableau(p, 11, (628, 84, 636, 384),
                [colonne("dim_lieu", "departement"), colonne("dim_lieu", "ville"), mesure("Offres"),
                 mesure("Alternances")], "Détail par ville", tri=(mesure("Offres"), "Descending")),
        carte(p, 12, (628, 480, 312, 110), mesure("Taux de localisation"), "Offres localisées"),
        carte(p, 13, (952, 480, 312, 110), mesure("Part d'alternance"), "Part d'alternance", CORAIL),
        texte(p, 14, (628, 602, 636, 110), [
            ("« Non précisé » : annonce sans adresse exploitable (souvent PASS) ou indiquant seulement « France ».",
             10, False, TEXTE_DOUX)]),
    ]


def page_offres() -> tuple[str, list[dict]]:
    p = "offres"
    return "Entreprises et offres", [
        *entete(p, "Qui recrute ?", "Les entreprises les plus actives et toutes les offres, avec leur lien"),
        barres(p, 10, (16, 84, 420, 628), colonne(F, "entreprise"), mesure("Offres"), "Entreprises"),
        tableau(p, 11, (448, 84, 816, 628),
                [colonne(F, "date_publication"), colonne(F, "titre"), colonne(F, "entreprise"),
                 colonne("dim_lieu", "ville"), colonne(F, "type_contrat"), colonne(F, "lien")],
                "Toutes les offres", tri=(colonne(F, "date_publication"), "Descending")),
    ]


def page_qualite() -> tuple[str, list[dict]]:
    p = "qualite"
    j = "journal_chargement"
    return "Qualité du pipeline", [
        *entete(p, "Qualité des données et suivi du pipeline",
                "Chaque exécution Airflow (8 h) est journalisée : ces indicateurs montrent la fiabilité des chiffres",
                filtres=False),
        carte(p, 10, (16, 84, 304, 110), mesure("Dernier chargement"), "Dernier chargement"),
        carte(p, 11, (332, 84, 304, 110), mesure("Taux de localisation"), "Offres localisées", "#34D399"),
        carte(p, 12, (648, 84, 304, 110), mesure("Part avec description"), "Avec description", AMBRE),
        carte(p, 13, (964, 84, 300, 110), mesure("Part avec compétences"), "Avec compétences", CORAIL),
        tableau(p, 14, (16, 206, 760, 506),
                [colonne(j, "charge_le"), colonne(j, "nb_offres"), colonne(j, "nb_nouvelles_24h"),
                 colonne(j, "nb_lieux_identifies"), colonne(j, "nb_avec_competences"), colonne(j, "duree_secondes")],
                "Historique des exécutions", tri=(colonne(j, "charge_le"), "Descending")),
        barres(p, 15, (788, 206, 476, 506), colonne(F, "source"), mesure("Offres"), "Offres par source"),
    ]


PAGES = (page_vue_ensemble, page_competences, page_geographie, page_offres, page_qualite)


def _json(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def fichiers_rapport(theme_de_base: str) -> dict[str, str]:
    """Chemins relatifs (dans Observatoire.Report) -> contenu."""
    fichiers = {
        "definition.pbir": _json({"version": "4.0", "datasetReference": {"byPath": {"path": "../Observatoire.SemanticModel"}}}),
        "definition/version.json": _json({"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"}),
        "definition/report.json": _json({
            "$schema": f"{SCHEMA}/report/1.2.0/schema.json",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61", "type": "SharedResources"},
                "customTheme": {"name": "Observatoire.json", "reportVersionAtImport": "5.61", "type": "RegisteredResources"}},
            "layoutOptimization": "None",
            "resourcePackages": [
                {"name": "SharedResources", "type": "SharedResources",
                 "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
                {"name": "RegisteredResources", "type": "RegisteredResources",
                 "items": [{"name": "Observatoire.json", "path": "Observatoire.json", "type": "CustomTheme"}]}],
            "settings": {"useStylableVisualContainerHeader": True, "defaultFilterActionIsDataFilter": True,
                         "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                         "useEnhancedTooltips": True},
        }),
        "StaticResources/SharedResources/BaseThemes/CY24SU10.json": theme_de_base,
        "StaticResources/RegisteredResources/Observatoire.json": _json(THEME),
    }
    noms = []
    for construire in PAGES:
        nom_affiche, visuels = construire()
        nom = construire.__name__.removeprefix("page_")
        noms.append(nom)
        fichiers[f"definition/pages/{nom}/page.json"] = _json({
            "$schema": f"{SCHEMA}/page/1.3.0/schema.json", "name": nom, "displayName": nom_affiche,
            "displayOption": "FitToPage", "height": 720, "width": 1280})
        for v in visuels:
            fichiers[f"definition/pages/{nom}/visuals/{v['name']}/visual.json"] = _json(v)
    fichiers["definition/pages/pages.json"] = _json({
        "$schema": f"{SCHEMA}/pagesMetadata/1.0.0/schema.json", "pageOrder": noms, "activePageName": noms[0]})
    return fichiers
