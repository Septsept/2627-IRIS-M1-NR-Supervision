# Mode rejeu

`rejeu.py` expose sur le port 8080 les mêmes métriques que Scaphandre, lues dans `scenario.csv`. Le scénario tourne en boucle, calé sur l'horloge, pour que tout le monde voie la même phase au même moment.

## Le scénario fourni est simulé

`scenario.csv` est produit par `generer_scenario.py` : 20 minutes de valeurs plausibles pour un PC portable (repos, navigation, visioconférence, calcul intensif, repos). Ce n'est pas une mesure réelle.

Pour le régénérer :

```bash
python3 rejeu/generer_scenario.py
```

## Remplacer par une vraie mesure

Sur une machine Linux physique, stack lancée en mode mesure :

```bash
python3 rejeu/enregistrer.py --duree 1200 --sortie rejeu/scenario.csv
```

Pendant l'enregistrement, faites varier l'activité (repos, navigation, visio, puis `docker compose run --rm charge`). Le script garde les 8 processus les plus consommateurs.

## Format du CSV

```
t,host_w,<processus 1>,<processus 2>,...
```

- `t` : secondes depuis le début du scénario
- `host_w` : puissance de la machine, en watts
- colonnes suivantes : puissance attribuée à chaque processus, en watts
