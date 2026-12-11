"""Capteur de rejeu.

Expose sur http://0.0.0.0:8080/metrics des mesures enregistrées dans un fichier CSV,
avec les mêmes noms de métriques que Scaphandre. Sert aux machines qui ne peuvent pas
mesurer (Mac, Windows, machines virtuelles).

Le scénario tourne en boucle, calé sur l'horloge : tout le monde voit la même phase
au même moment.

Format du CSV : t,host_w,<processus 1>,<processus 2>,...
  t       secondes depuis le début du scénario
  host_w  puissance de la machine en watts
  autres  puissance attribuée à chaque processus, en watts
"""

import csv
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FICHIER = os.environ.get("REJEU_CSV", os.path.join(os.path.dirname(__file__), "scenario.csv"))
PORT = int(os.environ.get("REJEU_PORT", "8080"))


def charger(chemin):
    with open(chemin, newline="", encoding="utf-8") as f:
        lecteur = csv.reader(f)
        entete = next(lecteur)
        processus = entete[2:]
        lignes = [[float(v) for v in ligne] for ligne in lecteur if ligne]
    return processus, lignes


PROCESSUS, LIGNES = charger(FICHIER)
DUREE = LIGNES[-1][0] + (LIGNES[1][0] - LIGNES[0][0])
PIDS = {nom: 1200 + 37 * i for i, nom in enumerate(PROCESSUS)}


def valeurs_a(instant):
    """Valeurs interpolées au temps courant du scénario."""
    t = instant % DUREE
    for i in range(len(LIGNES) - 1):
        a, b = LIGNES[i], LIGNES[i + 1]
        if a[0] <= t <= b[0]:
            k = (t - a[0]) / (b[0] - a[0])
            return [x + (y - x) * k for x, y in zip(a, b)]
    return LIGNES[-1]


class Compteur:
    """Énergie cumulée de la machine, comme le compteur scaph_host_energy_microjoules."""

    def __init__(self):
        self.microjoules = 0.0
        self.dernier = time.time()
        self.verrou = threading.Lock()

    def lire(self, puissance_w):
        with self.verrou:
            maintenant = time.time()
            self.microjoules += puissance_w * (maintenant - self.dernier) * 1e6
            self.dernier = maintenant
            return self.microjoules


COMPTEUR = Compteur()


def page_metriques():
    v = valeurs_a(time.time())
    hote_w = v[1]
    energie = COMPTEUR.lire(hote_w)
    lignes = [
        "# HELP scaph_host_power_microwatts Power measurement on the whole host, in microwatts (rejeu)",
        "# TYPE scaph_host_power_microwatts gauge",
        f"scaph_host_power_microwatts {hote_w * 1e6:.0f}",
        "# HELP scaph_host_energy_microjoules Energy measurement for the whole host, in microjoules (rejeu)",
        "# TYPE scaph_host_energy_microjoules counter",
        f"scaph_host_energy_microjoules {energie:.0f}",
        "# HELP scaph_process_power_consumption_microwatts Power consumption due to the process, in microwatts (rejeu)",
        "# TYPE scaph_process_power_consumption_microwatts gauge",
    ]
    for nom, watts in zip(PROCESSUS, v[2:]):
        lignes.append(
            f'scaph_process_power_consumption_microwatts{{exe="{nom}",pid="{PIDS[nom]}",'
            f'cmdline="/usr/bin/{nom}"}} {max(watts, 0) * 1e6:.0f}'
        )
    lignes += [
        "# HELP rejeu_scenario_seconds Position dans le scenario rejoue, en secondes",
        "# TYPE rejeu_scenario_seconds gauge",
        f"rejeu_scenario_seconds {time.time() % DUREE:.0f}",
    ]
    return "\n".join(lignes) + "\n"


class Gestionnaire(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.rstrip("/") in ("/metrics", ""):
            corps = page_metriques().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Rejeu de {FICHIER} ({DUREE / 60:.0f} min en boucle) sur le port {PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Gestionnaire).serve_forever()
