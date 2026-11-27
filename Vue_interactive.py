"""Bonus - vue web dynamique pour explorer les collisions (filtres et graphiques recalculés dans le navigateur).

Chaque collision de collisions_routieres_nettoyes.csv est encodée en petits entiers (une colonne par variable),
compressée (gzip) puis intégrée en base64 dans vue_interactive.html : la page recalcule tous les agrégats
à chaque filtre, sans serveur. Les arrondissements, la géométrie et les superficies viennent de
Graphiques_explicatifs.py (mêmes chiffres que les autres pages).
"""
import base64
import gzip
import json

import numpy as np
import pandas as pd

import Graphiques_explicatifs as G

d = G.d.copy()
N = len(d)


def coder(serie, ordre, defaut):
    """Remplace chaque modalité par son rang dans `ordre` ; toute autre valeur -> `defaut`."""
    table = {v: i for i, v in enumerate(ordre)}
    return serie.map(table).fillna(defaut).astype(np.uint8).to_numpy()


ARR = [a["nom"] for a in sorted(G.arrondissements, key=lambda a: a["nom"])]
USAGERS = ["Véhicule routier", "Objet fixe", "Piéton", "Cycliste", "Sans collision"]  # 5 = autres / non précisé
GRAVITE = ["Dommages matériels inférieurs au seuil de rapportage", "Dommages matériels seulement", "Léger", "Grave", "Mortel"]
ECLAIR = ["Jour et clarté", "Jour et demi-obscurité", "Nuit, chemin éclairé", "Nuit, chemin non éclairé"]  # 4 = NP
SURFACE = {"Sèche": 0, "Mouillée": 1, "Aquaplanage": 1, "Enneigée": 2, "Glacée": 2, "Gadoue/neige fondante": 2,
           "Neige durcie": 2}  # 3 = autre / non précisé
ROUTE = ["Artère principale", "Rue résidentielle", "Stationnement"]  # 3 = autres
LOCAL = ["En intersection (< 5 m)", "Près d'une intersection (5-100 m)", "Entre intersections (100 m et +)"]  # 3 = autre
VITESSE = ["10-20 km/h", "30 km/h", "40 km/h", "50 km/h", "60 km/h et +"]  # 5 = inconnue

# Intersections : les 300 plus touchées, avec leur position médiane (localisations fiables)
top = d["INTERSECTION"].value_counts().head(300)
coords = d[d["LOC_FIABLE"]].groupby("INTERSECTION")[["LOC_LONG", "LOC_LAT"]].median()
inter_idx = {k: i for i, k in enumerate(top.index)}
intersections = [[G.affichage(k), round(coords.loc[k, "LOC_LONG"], 5), round(coords.loc[k, "LOC_LAT"], 5)]
                 for k in top.index]

# Carte de chaleur : même grille (~150 m) que la page explicative ; 65535 = localisation non fiable ou hors arrondissement
fiable = d["LOC_FIABLE"] & (d["TYPE_TERRITOIRE"] == "Arrondissement")
ci = np.floor(d["LOC_LAT"] / G.PAS_LAT).fillna(0).astype(int)
cj = np.floor(d["LOC_LONG"] / G.PAS_LON).fillna(0).astype(int)
cles = pd.Series(list(zip(ci, cj)), index=d.index)[fiable]
cellules = sorted(set(cles))
cell_idx = {c: k for k, c in enumerate(cellules)}
cell = np.full(N, 65535, dtype=np.uint16)
cell[fiable.to_numpy()] = cles.map(cell_idx).to_numpy()
centres = [[round((j + .5) * G.PAS_LON, 5), round((i + .5) * G.PAS_LAT, 5)] for i, j in cellules]

colonnes = {
    "an": (d["AN"] - d["AN"].min()).astype(np.uint8).to_numpy(),
    "mois": (d["MOIS"] - 1).astype(np.uint8).to_numpy(),
    "jour": coder(d["JR_SEMN_ACCDN"], G.JOURS, 7),
    "heure": d["HEURE"].fillna(24).astype(np.uint8).to_numpy(),
    "arr": coder(d["TERRITOIRE"].where(d["TYPE_TERRITOIRE"] == "Arrondissement"), ARR, 19),
    "usager": coder(d["GENRE_ACCIDENT"], USAGERS, 5),
    "grav": coder(d["GRAVITE"], GRAVITE, 0),
    "eclair": coder(d["ECLAIREMENT"], ECLAIR, 4),
    "surface": d["SURFACE"].map(SURFACE).fillna(3).astype(np.uint8).to_numpy(),
    "route": coder(d["CATEGORIE_ROUTE"], ROUTE, 3),
    "loc": coder(d["LOCALISATION"], LOCAL, 3),
    "vitesse": coder(d["VITESSE_CLASSE"].astype(object), VITESSE, 5),
    "vict": d["NB_VICTIMES_TOTAL"].clip(upper=255).astype(np.uint8).to_numpy(),
    "morts": d["NB_MORTS"].astype(np.uint8).to_numpy(),
    "inter": d["INTERSECTION"].map(inter_idx).fillna(65535).astype(np.uint16).to_numpy(),
    "cell": cell,
}
# Contrôles : l'encodage ne perd aucune collision ni aucune victime
assert all(len(v) == N for v in colonnes.values())
assert int(colonnes["vict"].astype(int).sum()) == int(d["NB_VICTIMES_TOTAL"].sum())
assert int((colonnes["grav"] >= 3).sum()) == G.N_KG

brut = b"".join(colonnes[k].tobytes() for k in colonnes)  # colonnes mises bout à bout (petit-boutiste)
compresse = gzip.compress(brut, 9)
print(f"Encodage : {N} collisions × {len(colonnes)} variables = {len(brut) / 1e6:.1f} Mo, "
      f"{len(compresse) / 1e6:.2f} Mo compressé")

donnees = {
    "n": N, "an0": int(d["AN"].min()), "nb_ans": G.NB_ANS, "population": G.POPULATION,
    "colonnes": [[k, str(v.dtype)] for k, v in colonnes.items()],
    "arr": ARR, "km2": {a["nom"]: a["km2"] for a in G.arrondissements},
    "geo": G.geo, "villes_liees": G.villes_liees, "intersections": intersections, "cellules": centres,
    "usagers": ["Entre véhicules", "Contre un objet fixe", "Avec un piéton", "Avec un cycliste", "Sans collision", "Autres / non précisé"],
    "eclair": ["De jour", "Demi-obscurité", "De nuit, rue éclairée", "De nuit, rue non éclairée", "Non précisé"],
    "surface": ["Sèche", "Mouillée", "Neige ou glace", "Autre / non précisé"],
    "route": ["Artère principale", "Rue résidentielle", "Stationnement", "Autres"],
    "loc": ["En intersection", "Près d'une intersection", "Entre intersections", "Autre / non précisé"],
    "vitesse": VITESSE + ["Inconnue"], "jours": G.JOURS_LIB,
}
gabarit = (G.DOSSIER / "vue_interactive_modele.html").read_text(encoding="utf-8")
page = (gabarit.replace("/*__DONNEES__*/null", json.dumps(donnees, ensure_ascii=False, separators=(",", ":")))
        .replace("__COLLISIONS_GZIP_B64__", base64.b64encode(compresse).decode()))
sortie = G.DOSSIER / "vue_interactive.html"
sortie.write_text(page, encoding="utf-8")
print(f"Page écrite : {sortie.name} ({sortie.stat().st_size / 1e6:.1f} Mo)")
