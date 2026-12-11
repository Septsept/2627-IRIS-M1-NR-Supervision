"""Génère une charge CPU pendant une durée donnée, pour voir la puissance monter.

    docker compose run --rm charge            # 120 s sur tous les cœurs
    docker compose run --rm charge 60 2       # 60 s sur 2 cœurs
"""

import multiprocessing
import os
import sys
import time


def bruler(fin):
    x = 0
    while time.time() < fin:
        x = (x * 31 + 7) % 1000003


if __name__ == "__main__":
    duree = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    coeurs = int(sys.argv[2]) if len(sys.argv) > 2 else os.cpu_count()
    fin = time.time() + duree
    print(f"Charge sur {coeurs} cœur(s) pendant {duree} s...", flush=True)
    travaux = [multiprocessing.Process(target=bruler, args=(fin,)) for _ in range(coeurs)]
    for t in travaux:
        t.start()
    for t in travaux:
        t.join()
    print("Terminé.")
