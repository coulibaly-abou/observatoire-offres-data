"""Référentiels statiques : départements -> régions, grandes villes -> départements."""
import unicodedata


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, espaces réduits (pour comparer des libellés)."""
    sans_accents = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return " ".join(sans_accents.lower().replace("’", "'").split())


REGIONS = {
    "ARA": "Auvergne-Rhône-Alpes",
    "BFC": "Bourgogne-Franche-Comté",
    "BRE": "Bretagne",
    "CVL": "Centre-Val de Loire",
    "COR": "Corse",
    "GES": "Grand Est",
    "HDF": "Hauts-de-France",
    "IDF": "Île-de-France",
    "NOR": "Normandie",
    "NAQ": "Nouvelle-Aquitaine",
    "OCC": "Occitanie",
    "PDL": "Pays de la Loire",
    "PAC": "Provence-Alpes-Côte d'Azur",
    "GUA": "Guadeloupe",
    "MTQ": "Martinique",
    "GUF": "Guyane",
    "REU": "La Réunion",
    "MAY": "Mayotte",
}

# code;nom;région, séparés par « | »
_DEPARTEMENTS_BRUT = """
01;Ain;ARA|02;Aisne;HDF|03;Allier;ARA|04;Alpes-de-Haute-Provence;PAC|05;Hautes-Alpes;PAC
06;Alpes-Maritimes;PAC|07;Ardèche;ARA|08;Ardennes;GES|09;Ariège;OCC|10;Aube;GES|11;Aude;OCC
12;Aveyron;OCC|13;Bouches-du-Rhône;PAC|14;Calvados;NOR|15;Cantal;ARA|16;Charente;NAQ
17;Charente-Maritime;NAQ|18;Cher;CVL|19;Corrèze;NAQ|2A;Corse-du-Sud;COR|2B;Haute-Corse;COR
21;Côte-d'Or;BFC|22;Côtes-d'Armor;BRE|23;Creuse;NAQ|24;Dordogne;NAQ|25;Doubs;BFC|26;Drôme;ARA
27;Eure;NOR|28;Eure-et-Loir;CVL|29;Finistère;BRE|30;Gard;OCC|31;Haute-Garonne;OCC|32;Gers;OCC
33;Gironde;NAQ|34;Hérault;OCC|35;Ille-et-Vilaine;BRE|36;Indre;CVL|37;Indre-et-Loire;CVL
38;Isère;ARA|39;Jura;BFC|40;Landes;NAQ|41;Loir-et-Cher;CVL|42;Loire;ARA|43;Haute-Loire;ARA
44;Loire-Atlantique;PDL|45;Loiret;CVL|46;Lot;OCC|47;Lot-et-Garonne;NAQ|48;Lozère;OCC
49;Maine-et-Loire;PDL|50;Manche;NOR|51;Marne;GES|52;Haute-Marne;GES|53;Mayenne;PDL
54;Meurthe-et-Moselle;GES|55;Meuse;GES|56;Morbihan;BRE|57;Moselle;GES|58;Nièvre;BFC|59;Nord;HDF
60;Oise;HDF|61;Orne;NOR|62;Pas-de-Calais;HDF|63;Puy-de-Dôme;ARA|64;Pyrénées-Atlantiques;NAQ
65;Hautes-Pyrénées;OCC|66;Pyrénées-Orientales;OCC|67;Bas-Rhin;GES|68;Haut-Rhin;GES|69;Rhône;ARA
70;Haute-Saône;BFC|71;Saône-et-Loire;BFC|72;Sarthe;PDL|73;Savoie;ARA|74;Haute-Savoie;ARA
75;Paris;IDF|76;Seine-Maritime;NOR|77;Seine-et-Marne;IDF|78;Yvelines;IDF|79;Deux-Sèvres;NAQ
80;Somme;HDF|81;Tarn;OCC|82;Tarn-et-Garonne;OCC|83;Var;PAC|84;Vaucluse;PAC|85;Vendée;PDL
86;Vienne;NAQ|87;Haute-Vienne;NAQ|88;Vosges;GES|89;Yonne;BFC|90;Territoire de Belfort;BFC
91;Essonne;IDF|92;Hauts-de-Seine;IDF|93;Seine-Saint-Denis;IDF|94;Val-de-Marne;IDF|95;Val-d'Oise;IDF
971;Guadeloupe;GUA|972;Martinique;MTQ|973;Guyane;GUF|974;La Réunion;REU|976;Mayotte;MAY
"""


def _lire_departements() -> dict[str, tuple[str, str]]:
    resultat = {}
    for element in _DEPARTEMENTS_BRUT.replace("\n", "|").split("|"):
        if element.strip():
            code, nom, region = element.strip().split(";")
            resultat[code] = (nom, REGIONS[region])
    return resultat


# code département -> (nom du département, nom de la région)
DEPARTEMENTS: dict[str, tuple[str, str]] = _lire_departements()

# Villes souvent citées sans code postal (LinkedIn, PASS). Clés normalisées (normaliser()).
VILLES_CONNUES: dict[str, str] = {
    "paris": "75", "la defense": "92", "nanterre": "92", "courbevoie": "92", "puteaux": "92",
    "boulogne-billancourt": "92", "issy-les-moulineaux": "92", "levallois-perret": "92",
    "neuilly-sur-seine": "92", "rueil-malmaison": "92", "montrouge": "92", "clichy": "92",
    "suresnes": "92", "chatillon": "92", "saint-denis": "93", "saint-ouen": "93", "montreuil": "93",
    "creteil": "94", "ivry-sur-seine": "94", "massy": "91", "palaiseau": "91", "saclay": "91",
    "evry": "91", "velizy-villacoublay": "78", "guyancourt": "78", "versailles": "78",
    "saint-quentin-en-yvelines": "78", "poissy": "78", "marne-la-vallee": "77", "cergy": "95",
    "toulouse": "31", "blagnac": "31", "labege": "31", "montpellier": "34", "carcassonne": "11",
    "narbonne": "11", "perpignan": "66", "nimes": "30", "lyon": "69", "villeurbanne": "69",
    "grenoble": "38", "annecy": "74", "chambery": "73", "saint-etienne": "42",
    "clermont-ferrand": "63", "marseille": "13", "aix-en-provence": "13", "toulon": "83",
    "nice": "06", "sophia antipolis": "06", "valbonne": "06", "bordeaux": "33", "merignac": "33",
    "pessac": "33", "pau": "64", "bayonne": "64", "hendaye": "64", "biarritz": "64",
    "nantes": "44", "angers": "49", "le mans": "72", "rennes": "35", "brest": "29", "lille": "59",
    "roubaix": "59", "amiens": "80", "rouen": "76", "le havre": "76", "caen": "14",
    "strasbourg": "67", "metz": "57", "nancy": "54", "reims": "51", "dijon": "21",
    "besancon": "25", "tours": "37", "orleans": "45", "poitiers": "86", "limoges": "87",
    "la rochelle": "17", "niort": "79", "avignon": "84",
}

# Libellés de régions normalisés -> nom officiel (adresses du type « Île-de-France »).
REGIONS_PAR_LIBELLE: dict[str, str] = {normaliser(nom): nom for nom in REGIONS.values()}
