"""Tableau de bord BI (diapositive 3) - collisions routières, Ville de Montréal.

Réutilise les agrégats de Graphiques_explicatifs.py (même calcul, mêmes chiffres) et ajoute les
croisements propres au tableau de bord. Sortie : tableau_de_bord.html (une vue 16:9, sans défilement).
"""
import json

import Graphiques_explicatifs as G

d, N, N_KG, fr = G.d, G.N, G.N_KG, G.fr
TAUX_MOYEN = N_KG / N * 1000

# ---------------------------------------------------------------- Facteurs de gravité (croisement de 5 colonnes)
# Taux de collisions mortelles ou graves (‰) selon une modalité de chaque circonstance, comparé au taux moyen.
FACTEURS = [
    ("Éclairement", "ECLAIREMENT", [("Jour et clarté", "De jour"), ("Nuit, chemin éclairé", "De nuit, rue éclairée"),
                                    ("Nuit, chemin non éclairé", "De nuit, rue non éclairée")]),
    ("Lieu", "LOCALISATION", [("En intersection (< 5 m)", "En intersection"),
                              ("Entre intersections (100 m et +)", "Entre intersections")]),
    ("Voie", "CATEGORIE_ROUTE", [("Artère principale", "Sur une artère"), ("Rue résidentielle", "Sur une rue résidentielle")]),
    ("Vitesse", "VITESSE_CLASSE", [("40 km/h", "Limite de 40 km/h"), ("50 km/h", "Limite de 50 km/h")]),
    ("Chaussée", "SURFACE", [("Mouillée", "Chaussée mouillée"), ("Sèche", "Chaussée sèche"), ("Enneigée", "Chaussée enneigée")]),
]
facteurs = []
for groupe, col, modalites in FACTEURS:
    for valeur, libelle in modalites:
        sous = d[d[col] == valeur]
        facteurs.append({"groupe": groupe, "nom": libelle, "n": int(len(sous)), "kg": int(sous["MORTEL_OU_GRAVE"].sum()),
                         "taux": round(sous["MORTEL_OU_GRAVE"].mean() * 1000, 1)})
for f in facteurs:
    print(f"  {f['groupe']:<12} {f['nom']:<26} {f['taux']:>5} ‰  (n = {f['n']})")

# ---------------------------------------------------------------- KPI complémentaires
vuln = d["GENRE_ACCIDENT"].isin(["Piéton", "Cycliste"])
inter = d["LOCALISATION"] == "En intersection (< 5 m)"
kpi = dict(G.kpi, taux_moyen=TAUX_MOYEN,
           vuln_part_n=vuln.mean(), vuln_part_kg=d.loc[vuln, "MORTEL_OU_GRAVE"].sum() / N_KG,
           inter_part_n=inter.mean(), inter_part_kg=d.loc[inter, "MORTEL_OU_GRAVE"].sum() / N_KG)

# ---------------------------------------------------------------- Constats (calculés)
a0 = G.arrondissements[0]
kg0 = G.kg_arr[0]
pieton = G.pieton
nuit_ne = next(f for f in facteurs if f["nom"] == "De nuit, rue non éclairée")
jour = next(f for f in facteurs if f["nom"] == "De jour")
art = next(f for f in facteurs if f["nom"] == "Sur une artère")
res = next(f for f in facteurs if f["nom"] == "Sur une rue résidentielle")
constats = [
    ("Où", f"{a0['nom']} est le plus dense ({fr(a0['densite'])} collisions/km²/an) ; {kg0['nom']} compte le plus de "
           f"collisions graves ({kg0['kg']}). {G.intersections[0]['nom']} est l'intersection n° 1 ({fr(G.intersections[0]['n'])})."),
    ("Quand", f"Pic en semaine de 15 h à 17 h. La nuit, les collisions sont {fr(G.taux_nuit / G.taux_jour, 1)} fois plus "
              f"souvent graves que le jour."),
    ("Qui", f"Piétons : {fr(pieton['part_n'])} % des collisions, mais {fr(pieton['part_kg'])} % des collisions mortelles "
            f"ou graves. Ils sont surtout touchés d'octobre à décembre."),
    ("Circonstances", f"Nuit non éclairée ({fr(nuit_ne['taux'], 1)} ‰ contre {fr(jour['taux'], 1)} ‰ le jour), artère "
                      f"({fr(art['taux'], 1)} ‰ contre {fr(res['taux'], 1)} ‰ en rue résidentielle) : les situations les plus graves."),
]
for c in constats:
    print(f"- {c[0]} : {c[1]}")

D = G.donnees_page
donnees = {
    "periode": D["periode"], "nb_ans": D["nb_ans"], "population": D["population"], "kpi": kpi,
    "geo": D["geo"], "arrondissements": D["arrondissements"], "villes_liees": D["villes_liees"],
    "intersections": D["intersections"][:10], "jours": D["jours"], "jour_heure": D["jour_heure"],
    "jour_heure_max": D["jour_heure_max"], "mois": D["mois"], "annee": D["annee"], "usagers": D["usagers"],
    "facteurs": facteurs, "taux_moyen": round(TAUX_MOYEN, 1), "n_arr": D["n_arr"], "n_heure": D["n_heure"],
    "constats": constats,
}
gabarit = (G.DOSSIER / "tableau_de_bord_modele.html").read_text(encoding="utf-8")
sortie = G.DOSSIER / "tableau_de_bord.html"
sortie.write_text(gabarit.replace("/*__DONNEES__*/null", json.dumps(donnees, ensure_ascii=False, separators=(",", ":"))),
                  encoding="utf-8")
print(f"Page écrite : {sortie.name} ({sortie.stat().st_size / 1e6:.1f} Mo)")
