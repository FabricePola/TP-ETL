"""Graphiques explicatifs (Apache ECharts) - où et dans quelles circonstances surviennent les collisions à Montréal.

Entrée  : collisions_routieres_nettoyes.csv (produit par Traitement.py), MUN.csv,
          limites-administratives-agglomeration.geojson
Sortie  : graphiques_explicatifs.html (page autonome : données agrégées intégrées, ECharts chargé depuis un CDN)

Le script ne modifie pas les données : il agrège, vérifie les totaux et écrit la page.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from shapely.geometry import mapping, shape

sys.stdout.reconfigure(encoding="utf-8")

DOSSIER = Path(__file__).parent  # v2 : modèles et pages produites (design system Pola IA)
DONNEES = DOSSIER.parent         # données : dossier du TP (fichiers inchangés)
FICHIER_NETTOYE = DONNEES / "collisions_routieres_nettoyes.csv"
FICHIER_MUN = DONNEES / "MUN.csv"
FICHIER_LIMITES = DONNEES / "limites-administratives-agglomeration.geojson"
FICHIER_HTML = DOSSIER / "graphiques_explicatifs.html"

d = pd.read_csv(FICHIER_NETTOYE, low_memory=False)
mun = pd.read_csv(FICHIER_MUN, dtype=str).set_index("mcode").loc["66023"]
POPULATION = int(mun["mpopul"])
SUPERFICIE_TOTALE = float(mun["msuperf"])  # superficie totale (eau comprise), comparable au GeoJSON
an_min, an_max = int(d["AN"].min()), int(d["AN"].max())
NB_ANS = an_max - an_min + 1
N = len(d)
N_KG = int(d["MORTEL_OU_GRAVE"].sum())
print(f"{N} collisions, {an_min}-{an_max}, {N_KG} mortelles ou graves")


def pct(x, decimales=1):
    return round(100 * float(x), decimales)


def fr(x, decimales=0):
    """Nombre au format québécois : espace pour les milliers, virgule décimale."""
    return f"{x:,.{decimales}f}".replace(",", " ").replace(".", ",")


# ---------------------------------------------------------------- KPI
kpi = {
    "collisions": N,
    "par_an": N / NB_ANS,
    "par_1000_hab": N / NB_ANS / POPULATION * 1000,
    "victimes": int(d["NB_VICTIMES_TOTAL"].sum()),
    "deces": int(d["NB_MORTS"].sum()),
    "blesses_graves": int(d["NB_BLESSES_GRAVES"].sum()),
    "kg": N_KG,
    "part_intersection": d["LOCALISATION"].isin(["En intersection (< 5 m)", "Carrefour giratoire"]).mean(),
}

# ---------------------------------------------------------------- Où : arrondissements
limites = json.loads(FICHIER_LIMITES.read_text(encoding="utf-8"))
COS_LAT = np.cos(np.radians(45.55))
features, superficies = [], {}
for f in limites["features"]:
    geom = shape(f["geometry"])
    nom, type_ = f["properties"]["NOM"], f["properties"]["TYPE"]
    # superficie en km² (projection équirectangulaire locale, suffisante à l'échelle de l'île)
    superficies[nom] = geom.area * 111.320 * COS_LAT * 110.574
    simple = geom.simplify(0.0004, preserve_topology=True)
    g = json.loads(json.dumps(mapping(simple)), parse_float=lambda v: round(float(v), 5))
    features.append({"type": "Feature", "properties": {"name": nom, "type": type_}, "geometry": g})
geo = {"type": "FeatureCollection", "features": features}

arr = d[d["TYPE_TERRITOIRE"] == "Arrondissement"]
g = arr.groupby("TERRITOIRE").agg(n=("NO_SEQ_COLL", "size"), kg=("MORTEL_OU_GRAVE", "sum"),
                                  vict=("AVEC_VICTIMES", "sum"))
g["km2"] = g.index.map(superficies)
g["densite"] = g["n"] / g["km2"] / NB_ANS
g = g.sort_values("densite", ascending=False)
sup_arr = g["km2"].sum()
print(f"Contrôle superficie : 19 arrondissements (GeoJSON) = {sup_arr:.1f} km², "
      f"MUN.csv (Ville de Montréal, eau comprise) = {SUPERFICIE_TOTALE} km²")
arrondissements = [{"nom": k, "n": int(r.n), "kg": int(r.kg), "vict": int(r.vict), "km2": round(r.km2, 1),
                    "densite": round(r.densite, 1), "taux_kg": pct(r.kg / r.n, 2)} for k, r in g.iterrows()]
villes_liees = [f["properties"]["name"] for f in features if f["properties"]["type"] != "Arrondissement"]

# ---------------------------------------------------------------- Où : carte de chaleur (grille ~150 m)
pts = d[d["LOC_FIABLE"] & (d["TYPE_TERRITOIRE"] == "Arrondissement")]
PAS_LAT, PAS_LON = 0.00135, 0.0019
cell = pd.DataFrame({"i": np.floor(pts["LOC_LAT"] / PAS_LAT).astype(int),
                     "j": np.floor(pts["LOC_LONG"] / PAS_LON).astype(int)}).value_counts()
chaleur = [[round((j + .5) * PAS_LON, 5), round((i + .5) * PAS_LAT, 5), int(c)] for (i, j), c in cell.items()]
print(f"Carte de chaleur : {len(pts)} collisions localisées de façon fiable, {len(chaleur)} cellules")

# ---------------------------------------------------------------- Où : intersections et artères
def top_lieux(col, k):
    t = d.dropna(subset=[col]).groupby(col).agg(n=("NO_SEQ_COLL", "size"), vict=("AVEC_VICTIMES", "sum"),
                                                kg=("MORTEL_OU_GRAVE", "sum"))
    t = t.sort_values("n", ascending=False).head(k)
    return t


# Affichage seulement : les clés harmonisées (sans accents) retrouvent leur graphie usuelle
ACCENTS = {"Cremazie": "Crémazie", "Decarie": "Décarie", "Pare": "Paré", "Ix": "IX", "Metropolitain": "Métropolitain",
           "Cote": "Côte", "Rene": "René", "Levesque": "Lévesque", "St": "Saint", "Ste": "Sainte", "Belanger": "Bélanger",
           "Notre Dame": "Notre-Dame", "Henri Bourassa": "Henri-Bourassa", "Jean Talon": "Jean-Talon", "Pie IX": "Pie-IX"}


def affichage(cle):
    nom = re.sub(r"\b[A-Za-z]+\b", lambda m: ACCENTS.get(m.group(0), m.group(0)), cle.title())
    for brut, propre in ACCENTS.items():
        if " " in brut:
            nom = nom.replace(brut, propre)
    return re.sub(r"\bSaint(e?) (\w)", r"Saint\1-\2", nom)


ti = top_lieux("INTERSECTION", 15)
coords = d[d["LOC_FIABLE"]].groupby("INTERSECTION")[["LOC_LONG", "LOC_LAT"]].median()
intersections = [{"nom": affichage(k), "n": int(r.n), "vict": int(r.vict), "kg": int(r.kg),
                  "lon": round(coords.loc[k, "LOC_LONG"], 5), "lat": round(coords.loc[k, "LOC_LAT"], 5)}
                 for k, r in ti.iterrows()]
tr = top_lieux("RUE_NORM", 15)
rues = [{"nom": affichage(k), "n": int(r.n), "vict": int(r.vict), "kg": int(r.kg)} for k, r in tr.iterrows()]
n_inter_nommees = d["INTERSECTION"].notna().sum()
part_top15_inter = ti["n"].sum() / n_inter_nommees


def parts(col, groupes, autre="Autres / non précisé"):
    s = d[col].where(d[col].isin(groupes), autre)
    t = d.assign(_g=s).groupby("_g").agg(n=("NO_SEQ_COLL", "size"), kg=("MORTEL_OU_GRAVE", "sum"))
    t = t.reindex(groupes + [autre])
    return [{"nom": k, "n": int(r.n), "kg": int(r.kg), "part_n": pct(r.n / N), "part_kg": pct(r.kg / N_KG),
             "taux_kg": pct(r.kg / r.n, 2)} for k, r in t.iterrows()]


routes = parts("CATEGORIE_ROUTE", ["Artère principale", "Rue résidentielle", "Stationnement"])
localisation = parts("LOCALISATION", ["En intersection (< 5 m)", "Près d'une intersection (5-100 m)",
                                      "Entre intersections (100 m et +)"])

# ---------------------------------------------------------------- Quand
JOURS = ["LU", "MA", "ME", "JE", "VE", "SA", "DI"]
JOURS_LIB = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
h = d.dropna(subset=["HEURE"])
mat = pd.crosstab(h["JR_SEMN_ACCDN"], h["HEURE"].astype(int)).reindex(JOURS)
jour_heure = [[int(hh), j, int(mat.iloc[j, hh])] for j in range(7) for hh in range(24)]
pic = mat.stack().idxmax()
# nuits de fin de semaine (samedi et dimanche, 0 h-5 h) comparées aux nuits de semaine
ratio_nuit_we = mat.loc[["SA", "DI"], 0:4].to_numpy().mean() / mat.loc[["LU", "MA", "ME", "JE", "VE"], 0:4].to_numpy().mean()

par_heure = h.groupby(h["HEURE"].astype(int)).agg(n=("NO_SEQ_COLL", "size"), kg=("MORTEL_OU_GRAVE", "sum"))
par_heure["taux"] = par_heure["kg"] / par_heure["n"] * 1000
nuit = h[(h["HEURE"] >= 22) | (h["HEURE"] < 6)]
jour = h[(h["HEURE"] >= 8) & (h["HEURE"] < 18)]
taux_nuit, taux_jour = nuit["MORTEL_OU_GRAVE"].mean() * 1000, jour["MORTEL_OU_GRAVE"].mean() * 1000

mois = pd.crosstab(d["MOIS"], d["GENRE_ACCIDENT"])[["Piéton", "Cycliste"]] / NB_ANS
annee = pd.crosstab(d["AN"], d["GRAVITE"])
annee = pd.DataFrame({
    "seuil": annee["Dommages matériels inférieurs au seuil de rapportage"],
    "materiels": annee["Dommages matériels seulement"],
    "victimes": annee[["Léger", "Grave", "Mortel"]].sum(axis=1),
})
assert annee.to_numpy().sum() == N

# ---------------------------------------------------------------- Circonstances
usagers = parts("GENRE_ACCIDENT", ["Véhicule routier", "Objet fixe", "Piéton", "Cycliste", "Sans collision"])
pieton = next(u for u in usagers if u["nom"] == "Piéton")
cycliste = next(u for u in usagers if u["nom"] == "Cycliste")


def taux(col, ordre, min_n=0):
    t = d[d[col].isin(ordre)].groupby(col, observed=True).agg(
        n=("NO_SEQ_COLL", "size"), kg=("MORTEL_OU_GRAVE", "sum"), vict=("AVEC_VICTIMES", "sum")).reindex(ordre)
    t = t[t["n"] >= min_n]
    return [{"nom": k, "n": int(r.n), "kg": int(r.kg), "taux_kg": round(r.kg / r.n * 1000, 1),
             "taux_vict": pct(r.vict / r.n)} for k, r in t.iterrows()]


eclairement = taux("ECLAIREMENT", ["Jour et clarté", "Jour et demi-obscurité", "Nuit, chemin éclairé",
                                   "Nuit, chemin non éclairé"])
surface = taux("SURFACE", ["Sèche", "Mouillée", "Enneigée", "Glacée", "Gadoue/neige fondante", "Neige durcie"])
d["VITESSE_CLASSE"] = pd.cut(d["VITESSE_AUTOR"], [0, 20, 30, 40, 50, 200],
                             labels=["10-20 km/h", "30 km/h", "40 km/h", "50 km/h", "60 km/h et +"])
vitesse = taux("VITESSE_CLASSE", ["10-20 km/h", "30 km/h", "40 km/h", "50 km/h", "60 km/h et +"])
n_vitesse = d["VITESSE_CLASSE"].notna().sum()
# composition des collisions à 30 km/h : part des piétons/cyclistes et des secteurs scolaires
d30 = d[d["VITESSE_CLASSE"] == "30 km/h"]
d40 = d[d["VITESSE_CLASSE"] == "40 km/h"]
vuln30 = d30["GENRE_ACCIDENT"].isin(["Piéton", "Cycliste"]).mean()
vuln40 = d40["GENRE_ACCIDENT"].isin(["Piéton", "Cycliste"]).mean()
scol30 = (d30["ENVIRONNEMENT"] == "Scolaire").mean()
hiver = d["SURFACE"].isin(["Enneigée", "Glacée", "Gadoue/neige fondante", "Neige durcie"])

# ---------------------------------------------------------------- Constats (calculés, jamais saisis à la main)
art = routes[0]
inter = localisation[0]
ecl = {e["nom"]: e for e in eclairement}
srf = {s["nom"]: s for s in surface}
vit = {v["nom"]: v for v in vitesse}
a0 = arrondissements[0]
kg_arr = sorted(arrondissements, key=lambda a: -a["kg"])
cyc_ete = mois.loc[[6, 7, 8], "Cycliste"].sum() / mois["Cycliste"].sum()
pie_aut = mois.loc[[10, 11, 12], "Piéton"].sum() / mois["Piéton"].sum()
baisse_2020 = 1 - annee.loc[2020].sum() / annee.loc[2019].sum()
baisse_seuil = 1 - annee.loc[2014, "seuil"] / annee.loc[2013, "seuil"]
baisse_autres = 1 - annee.loc[2014, ["materiels", "victimes"]].sum() / annee.loc[2013, ["materiels", "victimes"]].sum()

constats = {
    "carte": f"{a0['nom']} concentre la plus forte densité : {fr(a0['densite'])} collisions par km² et par an, "
             f"loin devant la moyenne des arrondissements ({fr(g['n'].sum() / sup_arr / NB_ANS)}). "
             f"Les arrondissements centraux, traversés par les grandes artères, dominent.",
    "arr_kg": f"En nombre de collisions mortelles ou graves, {kg_arr[0]['nom']} ({kg_arr[0]['kg']}), "
              f"{kg_arr[1]['nom']} ({kg_arr[1]['kg']}) et {kg_arr[2]['nom']} ({kg_arr[2]['kg']}) arrivent en tête.",
    "chaleur": "Les points chauds suivent les grands axes (Sherbrooke, Henri-Bourassa, Notre-Dame, Décarie, "
               "Métropolitain/Crémazie) et le centre-ville. Les cercles orange marquent les 15 intersections les plus touchées (les 5 premières sont numérotées).",
    "intersections": f"Crémazie / Saint-Michel arrive nettement en tête ({fr(intersections[0]['n'])} collisions en "
                     f"{NB_ANS} ans). Plusieurs intersections du top 15 sont sur Crémazie et Décarie, "
                     f"deux axes liés à l'autoroute.",
    "rues": f"Sherbrooke ({fr(rues[0]['n'])} collisions) et Henri-Bourassa ({fr(rues[1]['n'])}) sont les plus touchées. "
            f"Ce sont aussi les plus longues artères de l'île : le nombre reflète en partie la longueur.",
    "route": f"Les artères principales comptent {fr(art['part_n'], 1)} % des collisions, mais "
             f"{fr(art['part_kg'], 1)} % des collisions mortelles ou graves. Les intersections : "
             f"{fr(inter['part_n'], 1)} % des collisions, {fr(inter['part_kg'], 1)} % des plus graves.",
    "jour_heure": f"Le pic se situe en semaine en fin d'après-midi ({JOURS_LIB[JOURS.index(pic[0])].lower()}, "
                  f"{pic[1]} h). Les fins de semaine sont plus calmes le jour, mais leurs nuits (samedi et dimanche, 0 h-5 h) "
                  f"comptent {fr(ratio_nuit_we, 1)} fois plus de collisions que celles de la semaine.",
    "heure": f"La nuit (22 h-6 h), une collision sur {fr(1000 / taux_nuit)} est mortelle ou grave, contre une sur "
             f"{fr(1000 / taux_jour)} le jour (8 h-18 h) : moins de collisions, mais elles sont environ "
             f"{fr(taux_nuit / taux_jour, 1)} fois plus graves.",
    "mois": f"{fr(100 * cyc_ete)} % des collisions avec un cycliste ont lieu de juin à août. "
            f"Les collisions avec un piéton culminent d'octobre à décembre ({fr(100 * pie_aut)} %), "
            f"quand la nuit tombe à l'heure de pointe.",
    "annee": f"La baisse de 2014 vient surtout des dommages sous le seuil de rapportage (-{fr(100 * baisse_seuil)} %, "
             f"contre -{fr(100 * baisse_autres)} % pour les autres). "
             f"2020 (pandémie) recule de {fr(100 * baisse_2020)} % par rapport à 2019.",
    "usagers": f"Les collisions avec un piéton représentent {fr(pieton['part_n'], 1)} % des collisions, mais "
               f"{fr(pieton['part_kg'], 1)} % des collisions mortelles ou graves ; les cyclistes, "
               f"{fr(cycliste['part_n'], 1)} % et {fr(cycliste['part_kg'], 1)} %.",
    "eclairement": f"Sur un chemin non éclairé la nuit, {fr(ecl['Nuit, chemin non éclairé']['taux_kg'], 1)} collisions "
                   f"sur 1 000 sont mortelles ou graves, plus du double du jour "
                   f"({fr(ecl['Jour et clarté']['taux_kg'], 1)}). Ces cas restent rares "
                   f"({fr(ecl['Nuit, chemin non éclairé']['n'])} collisions).",
    "surface": f"Les chaussées enneigées, glacées ou couvertes de gadoue totalisent {fr(hiver.sum())} collisions "
               f"({fr(100 * hiver.mean())} %), mais moins souvent avec victimes ({fr(srf['Enneigée']['taux_vict'])} % "
               f"sur chaussée enneigée, contre {fr(srf['Sèche']['taux_vict'])} % sur chaussée sèche). La chaussée "
               f"mouillée est la plus défavorable ({fr(srf['Mouillée']['taux_vict'])} %).",
    "vitesse": f"À 50 km/h, {fr(vit['50 km/h']['taux_kg'], 1)} collisions sur 1 000 sont mortelles ou graves, "
               f"contre {fr(vit['40 km/h']['taux_kg'], 1)} à 40 km/h. Le niveau à 30 km/h ({fr(vit['30 km/h']['taux_kg'], 1)}) "
               f"tient à la composition : on y trouve plus de piétons et de cyclistes ({fr(100 * vuln30, 1)} % contre "
               f"{fr(100 * vuln40, 1)} % à 40 km/h) et de secteurs scolaires ({fr(100 * scol30)} %).",
}

donnees_page = {
    "periode": f"{an_min}-{an_max}", "nb_ans": NB_ANS, "population": POPULATION, "kpi": kpi,
    "geo": geo, "arrondissements": arrondissements, "villes_liees": villes_liees, "chaleur": chaleur,
    "intersections": intersections, "rues": rues, "routes": routes, "localisation": localisation,
    "jours": JOURS_LIB, "jour_heure": jour_heure, "jour_heure_max": int(mat.to_numpy().max()),
    "par_heure": [{"h": int(k), "n": int(r.n), "kg": int(r.kg), "taux": round(r.taux, 1)}
                  for k, r in par_heure.iterrows()],
    "mois": [{"m": int(k), "pieton": round(r["Piéton"], 1), "cycliste": round(r["Cycliste"], 1)}
             for k, r in mois.iterrows()],
    "annee": [{"an": int(k), **{c: int(v) for c, v in r.items()}} for k, r in annee.iterrows()],
    "usagers": usagers, "eclairement": eclairement, "surface": surface, "vitesse": vitesse,
    "n_vitesse": int(n_vitesse), "n_heure": int(len(h)), "n_carte": int(len(pts)), "n_arr": int(len(arr)),
    "constats": constats,
}
# La page n'est écrite que si le script est lancé directement : Tableau_de_bord.py importe ce module
# pour réutiliser les mêmes agrégats (un seul calcul, des chiffres identiques sur les deux pages).
if __name__ == "__main__":
    for k, v in constats.items():
        print(f"- {k} : {v}")
    gabarit = (DOSSIER / "graphiques_explicatifs_modele.html").read_text(encoding="utf-8")
    html = gabarit.replace("/*__DONNEES__*/null", json.dumps(donnees_page, ensure_ascii=False, separators=(",", ":")))
    FICHIER_HTML.write_text(html, encoding="utf-8")
    print(f"Page écrite : {FICHIER_HTML.name} ({FICHIER_HTML.stat().st_size / 1e6:.1f} Mo)")
