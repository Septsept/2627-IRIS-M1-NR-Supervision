"""Génère scenario.csv : un scénario SIMULÉ de 20 minutes sur un PC portable.

Les valeurs sont des ordres de grandeur plausibles, pas une mesure réelle.
Pour rejouer une vraie mesure, utilisez enregistrer.py sur une machine Linux
qui fait tourner Scaphandre, puis remplacez scenario.csv.

Phases (en minutes depuis le début de la boucle) :
  0 à 4    repos
  4 à 9    navigation web
  9 à 13   visioconférence
  13 à 16  calcul intensif (charge CPU)
  16 à 20  retour au repos
"""

import csv
import math
import os
import random

random.seed(2627)
PAS = 2
DUREE = 20 * 60

PROCESSUS = ["gnome-shell", "firefox", "code", "pipewire", "stress-ng", "prometheus", "grafana", "scaphandre"]

# phase : (début s, fin s, cible hôte W, bruit hôte W, cibles processus W)
PHASES = [
    (0, 240, 6.5, 0.3, {"gnome-shell": 0.5, "firefox": 0.3, "code": 0.25}),
    (240, 540, 12.0, 2.2, {"gnome-shell": 0.9, "firefox": 4.2, "code": 0.25}),
    (540, 780, 17.0, 1.2, {"gnome-shell": 1.6, "firefox": 7.4, "code": 0.25, "pipewire": 0.6}),
    (780, 960, 38.0, 1.4, {"gnome-shell": 0.6, "firefox": 0.4, "code": 0.25, "stress-ng": 28.5}),
    (960, 1200, 6.8, 0.3, {"gnome-shell": 0.5, "firefox": 0.3, "code": 0.25}),
]
FOND = {"prometheus": 0.12, "grafana": 0.08, "scaphandre": 0.05}


def cible(t):
    for debut, fin, hote, bruit, procs in PHASES:
        if debut <= t < fin:
            return hote, bruit, {**FOND, **procs}
    return PHASES[-1][2], PHASES[-1][3], {**FOND, **PHASES[-1][4]}


def main():
    hote_prec, procs_prec = 6.5, {p: 0.0 for p in PROCESSUS}
    lignes = []
    for t in range(0, DUREE, PAS):
        hote, bruit, procs = cible(t)
        # lissage : le passage d'une phase à l'autre prend quelques secondes
        hote_lisse = hote_prec + (hote - hote_prec) * 0.45
        valeur_hote = max(3.0, hote_lisse + random.gauss(0, bruit))
        ligne = [t, round(valeur_hote, 3)]
        total = 0.0
        for p in PROCESSUS:
            v = procs_prec[p] + (procs.get(p, 0.0) - procs_prec[p]) * 0.45
            procs_prec[p] = v
            w = max(0.0, v * (1 + random.gauss(0, 0.12)))
            total += w
            ligne.append(round(w, 3))
        # la somme des processus reste sous la puissance de la machine (le repos n'est attribué à personne)
        if total > valeur_hote - 3.5:
            facteur = (valeur_hote - 3.5) / total
            ligne[2:] = [round(w * facteur, 3) for w in ligne[2:]]
        hote_prec = hote_lisse
        lignes.append(ligne)
    chemin = os.path.join(os.path.dirname(__file__), "scenario.csv")
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t", "host_w"] + PROCESSUS)
        w.writerows(lignes)
    moyenne = sum(l[1] for l in lignes) / len(lignes)
    print(f"{len(lignes)} lignes, puissance moyenne {moyenne:.1f} W, "
          f"énergie sur 20 min {moyenne * DUREE / 3600:.2f} Wh")


if __name__ == "__main__":
    main()
