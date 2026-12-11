"""Enregistre une vraie mesure Scaphandre dans un CSV rejouable.

À lancer sur une machine Linux où la stack tourne en mode mesure :
    python3 rejeu/enregistrer.py --duree 1200 --sortie rejeu/scenario.csv

Garde les processus les plus consommateurs (8 par défaut).
"""

import argparse
import csv
import re
import time
import urllib.request

MOTIF = re.compile(r'^scaph_process_power_consumption_microwatts\{(?P<labels>[^}]*)\}\s+(?P<val>\S+)')
EXE = re.compile(r'exe="([^"]*)"')


def lire(url):
    texte = urllib.request.urlopen(url, timeout=10).read().decode()
    hote, procs = None, {}
    for ligne in texte.splitlines():
        if ligne.startswith("scaph_host_power_microwatts "):
            hote = float(ligne.split()[1]) / 1e6
        m = MOTIF.match(ligne)
        if m:
            exe = EXE.search(m.group("labels"))
            nom = exe.group(1) if exe else "inconnu"
            procs[nom] = procs.get(nom, 0.0) + float(m.group("val")) / 1e6
    return hote, procs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://localhost:8080/metrics")
    p.add_argument("--duree", type=int, default=1200, help="durée en secondes")
    p.add_argument("--pas", type=int, default=2, help="intervalle en secondes")
    p.add_argument("--garder", type=int, default=8, help="nombre de processus gardés")
    p.add_argument("--sortie", default="scenario.csv")
    a = p.parse_args()

    mesures = []
    debut = time.time()
    while time.time() - debut < a.duree:
        t = round(time.time() - debut)
        hote, procs = lire(a.url)
        if hote is not None:
            mesures.append((t, hote, procs))
            print(f"\r{t:5d} s  {hote:6.2f} W", end="", flush=True)
        time.sleep(a.pas)
    print()

    cumul = {}
    for _, _, procs in mesures:
        for nom, w in procs.items():
            cumul[nom] = cumul.get(nom, 0.0) + w
    gardes = sorted(cumul, key=cumul.get, reverse=True)[: a.garder]

    with open(a.sortie, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t", "host_w"] + gardes)
        for t, hote, procs in mesures:
            w.writerow([t, round(hote, 3)] + [round(procs.get(n, 0.0), 3) for n in gardes])
    print(f"{len(mesures)} mesures écrites dans {a.sortie}")


if __name__ == "__main__":
    main()
