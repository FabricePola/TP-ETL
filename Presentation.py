"""Présentation web en 4 diapositives (atelier « Des données au tableau de bord »).

Calcule les chiffres des diapositives 1 (jeu de données) et 2 (prétraitement) à partir du fichier brut et du
fichier nettoyé, puis assemble presentation.html à partir de presentation_modele.html. La diapositive 3 est
le tableau de bord (tableau_de_bord.html, à générer avant avec Tableau_de_bord.py), intégré dans le fichier
(iframe srcdoc) : la présentation reste un seul fichier.
"""
import html
import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
DOSSIER = Path(__file__).parent  # v2 : modèles et pages produites (design system Pola IA)
DONNEES = DOSSIER.parent         # données : dossier du TP (fichiers inchangés)

brut = pd.read_csv(DONNEES / "collisions_routieres.csv", dtype=str)
net = pd.read_csv(DONNEES / "collisions_routieres_nettoyes.csv", low_memory=False)
tableau = (DOSSIER / "tableau_de_bord.html").read_text(encoding="utf-8")
D_tdb = json.loads(tableau.split("const D = ", 1)[1].split(";\nconst nf", 1)[0])

# ---------------------------------------------------------------- Variables utiles à l'analyse (listées en diapositive 1)
# Les valeurs renseignées sont comptées sur ces seules variables. « Non précisé » (HEURE_ACCDN) n'est pas une valeur.
VARIABLES_UTILES = [
    "LOC_LONG", "LOC_LAT", "RUE_ACCDN", "ACCDN_PRES_DE", "CD_CATEG_ROUTE", "CD_LOCLN_ACCDN",  # où
    "DT_ACCDN", "HEURE_ACCDN", "JR_SEMN_ACCDN",                                            # quand
    "GRAVITE", "NB_MORTS", "NB_BLESSES_GRAVES", "NB_VICTIMES_TOTAL",                       # gravité
    "CD_GENRE_ACCDN", "CD_ECLRM", "CD_ETAT_SURFC", "CD_COND_METEO", "VITESSE_AUTOR",       # circonstances
]


def renseignees(table):
    v = table[VARIABLES_UTILES].astype("string")
    return int((v.notna() & (v != "Non précisé")).sum().sum())


# ---------------------------------------------------------------- Diapositive 1 : le jeu de données
mtl_brut = brut[brut["CD_MUNCP"] == "66023"]
s1 = {
    "n_brut": len(brut), "cols_brut": brut.shape[1], "nb_utiles": len(VARIABLES_UTILES),
    "valeurs_brut": renseignees(brut), "cellules_brut": len(brut) * len(VARIABLES_UTILES), "n_mtl": len(net), "part_mtl": len(net) / len(brut),
    "annees": f"{net['AN'].min()}-{net['AN'].max()}", "n_municipalites": int(brut["CD_MUNCP"].nunique()),
}

# ---------------------------------------------------------------- Diapositive 2 : vérifications et préparations
manquants = [  # part de valeurs manquantes ou « Non précisé » dans les champs utiles à l'analyse (Montréal)
    ("Vitesse autorisée", net["VITESSE_AUTOR"].isna().mean()),
    ("Configuration de la route", (net["CONFIGURATION_ROUTE"] == "Non précisé").mean()),
    ("Localisation (intersection…)", (net["LOCALISATION"] == "Non précisé").mean()),
    ("Heure", net["HEURE"].isna().mean()),
    ("Météo", (net["METEO"] == "Non précisé").mean()),
    ("Éclairement", (net["ECLAIREMENT"] == "Non précisé").mean()),
    ("État de la chaussée", (net["SURFACE"] == "Non précisé").mean()),
    ("Rue", net["RUE_ACCDN"].isna().mean()),
    ("Genre de collision", (net["GENRE_ACCIDENT"] == "Non précisé").mean()),
    ("Coordonnées (long./lat.)", net["LOC_LAT"].isna().mean()),
]
hb = net[net["RUE_NORM"] == "HENRI BOURASSA"]
variantes = hb["RUE_ACCDN"].value_counts()
s2 = {
    "doublons_lignes": int(brut.duplicated().sum()), "doublons_id": int(brut["NO_SEQ_COLL"].duplicated().sum()),
    "muncp_vides": int(brut["CD_MUNCP"].isna().sum()),
    "reg_adm_graphies": sorted(mtl_brut["REG_ADM"].dropna().unique().tolist()),
    "manquants": [(k, round(100 * v, 1)) for k, v in manquants],
    "graphies_brut": int(net["RUE_ACCDN"].nunique()), "graphies_net": int(net["RUE_NORM"].nunique()),
    "hb_variantes": [(k, int(v)) for k, v in variantes.head(6).items()], "hb_nb_variantes": int(len(variantes)),
    "hb_brut": int((net["RUE_ACCDN"] == "HENRI BOURASSA").sum()), "hb_net": int(len(hb)),
    "intersections": int(net["INTERSECTION"].notna().sum()), "n_intersections": int(net["INTERSECTION"].nunique()),
    "vitesse_zero": int((mtl_brut["VITESSE_AUTOR"] == "0").sum()),
    "loc_non_fiable": int((~net["LOC_FIABLE"]).sum()),
    "hors_arr": int((net["TYPE_TERRITOIRE"] != "Arrondissement").sum()),
    "cols_net": net.shape[1], "valeurs_net": renseignees(net),
    "heure_np": int(net["HEURE"].isna().sum()),
}
print(json.dumps({"s1": s1, "s2": s2}, ensure_ascii=False, indent=1))

donnees = {"s1": s1, "s2": s2, "geo": D_tdb["geo"], "villes_liees": D_tdb["villes_liees"], "kpi": D_tdb["kpi"]}
gabarit = (DOSSIER / "presentation_modele.html").read_text(encoding="utf-8")
page = (gabarit.replace("/*__DONNEES__*/null", json.dumps(donnees, ensure_ascii=False, separators=(",", ":")))
        .replace("__TABLEAU_SRCDOC__", html.escape(tableau, quote=True)))
sortie = DOSSIER / "presentation.html"
sortie.write_text(page, encoding="utf-8")
print(f"Page écrite : {sortie.name} ({sortie.stat().st_size / 1e6:.1f} Mo)")
