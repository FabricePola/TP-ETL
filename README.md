# Collisions routières à Montréal : où et dans quelles circonstances ?

Atelier 420-T83-OQ « Des données au tableau de bord », par Fabrice Tachago Pola.

**Objectif :** identifier les endroits et les circonstances associés à davantage d'accidents.
**Périmètre :** Ville de Montréal (19 arrondissements), 2012-2021, 197 768 collisions déclarées.

---

## Point d'entrée : `Presentation.html`

**Commencez par ouvrir [Presentation.html](Presentation.html)**  C'est la page qui répond à l'objectif : 4 diapositives pour présenter le travail fait. Elle contient un lien vers **[graphiques_explicatifs.html](graphiques_explicatifs.html)** qui contient 16 graphiques, chacun accompagné de son constat chiffré. Les autres pages en sont des synthèses ou des prolongements.

### 1. Lire d'abord l'en-tête

- **Les indicateurs** (collisions, victimes, décès, collisions mortelles ou graves…) donnent les ordres de grandeur.
- **L'encadré « Comment lire »** explique les deux mesures utilisées partout :

| Mesure | Ce qu'elle dit | Question à laquelle elle répond |
|---|---|---|
| **Nombre de collisions** | où et quand il y en a le plus | « Où y a-t-il le plus d'accidents ? » |
| **Taux de gravité (‰)** | part des collisions avec au moins un décès ou un blessé grave, pour 1 000 collisions | « Où un accident a-t-il le plus de chances d'être grave ? » |

Les deux ne vont pas toujours ensemble : la nuit, il y a **moins** de collisions, mais elles sont **plus graves**. Gardez cette distinction en tête pour tous les graphiques.

### 2. Suivre les trois questions, dans l'ordre

| Section | Ce qu'on y regarde | Graphiques |
|---|---|---|
| **1. Où ?** | arrondissements, points chauds, intersections, rues, types de voie | carte de densité par arrondissement, collisions graves par arrondissement, carte des points chauds, 15 intersections et 15 rues les plus touchées, artères et intersections |
| **2. Quand ?** | heure, jour, saison, évolution sur dix ans | grille jour × heure, gravité selon l'heure, saisonnalité piétons / cyclistes, évolution annuelle |
| **3. Dans quelles circonstances ?** | usagers, éclairage, chaussée, vitesse autorisée | piétons et cyclistes, éclairement, vitesse autorisée, état de la chaussée |

### 3. Dans chaque carte, lire dans cet ordre

1. **Le titre** : c'est la conclusion du graphique, formulée en une phrase.
2. **Le sous-titre** : ce qui est mesuré, l'unité et la période.
3. **Le graphique** : survolez les barres, cases ou zones pour afficher les valeurs exactes.
4. **Le constat** (texte avec un filet coloré à gauche) : les chiffres clés, calculés par le code.
5. **« Voir les données »** : le tableau des valeurs, pour vérifier ou réutiliser les chiffres.

### 4. Terminer par « Limites à garder en tête »

En bas de page : ce que les données ne permettent pas d'affirmer (pas de données de circulation, localisations imprécises, rupture de 2014 dans les petites collisions, association ≠ cause…). À lire avant de citer un chiffre.

---

## Les autres pages, une fois les graphiques explicatifs lus

| Page | Rôle | Quand l'utiliser |
|---|---|---|
| [tableau_de_bord.html](tableau_de_bord.html) | synthèse sur un seul écran 16:9 : 6 indicateurs, 6 graphiques, 4 constats (Où, Quand, Qui, Circonstances) | pour une vue d'ensemble rapide ou une projection |
| [presentation.html](presentation.html) | 4 diapositives : jeu de données, prétraitement, tableau de bord, méthodes | pour présenter le travail. Flèches ← → pour naviguer, **F** pour le plein écran, **T** pour le thème |
| [vue_interactive.html](vue_interactive.html) | exploration libre : filtres par période, arrondissement, usager, gravité, éclairement, chaussée ; graphiques recalculés à chaque choix | pour répondre à une question précise (ex. : les cyclistes dans Le Plateau-Mont-Royal la nuit) |

Toutes les pages ont un bouton **thème clair / sombre** (choix mémorisé). Elles chargent ECharts depuis Internet : une connexion est nécessaire à l'ouverture.

**Version v2 :** le dossier [v2/](v2/) contient les mêmes quatre pages, avec les mêmes données et constats, mises en forme selon le design system Pola IA. Le point d'entrée y est le même : [v2/graphiques_explicatifs.html](v2/graphiques_explicatifs.html).

---

## D'où viennent les chiffres

| Fichier | Rôle |
|---|---|
| `collisions_routieres.csv` | données brutes (SAAQ / SPVM), jamais modifiées |
| `MUN.csv` | répertoire des municipalités (MAMH) : code, population, superficie |
| `limites-administratives-agglomeration.geojson` | limites des arrondissements et villes liées |
| [Traitement.py](Traitement.py) | prétraitement tracé : 9 traitements, puis export de `collisions_routieres_nettoyes.csv` |
| [Graphiques_explicatifs.py](Graphiques_explicatifs.py) | agrégats et constats → `graphiques_explicatifs.html` |
| [Tableau_de_bord.py](Tableau_de_bord.py) | → `tableau_de_bord.html` |
| [Presentation.py](Presentation.py) | → `presentation.html` (intègre le tableau de bord) |
| [Vue_interactive.py](Vue_interactive.py) | → `vue_interactive.html` |

Les fichiers `*_modele.html` sont les gabarits des pages : les scripts y injectent les données calculées.

### Tout regénérer

Depuis ce dossier, dans cet ordre (puis la même chose dans `v2/` pour la version Pola IA, sans `Traitement.py`) :

```powershell
python Traitement.py
python Graphiques_explicatifs.py
python Tableau_de_bord.py
python Presentation.py
python Vue_interactive.py
```

Prérequis : Python 3 avec `pandas`, `numpy` et `shapely`.
