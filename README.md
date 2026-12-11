# Supervision et mesure d'impact : TP de la séance 1

Votre première chaîne de supervision énergétique :

```
Capteur (Scaphandre)  ->  Base de séries temporelles (Prometheus)  ->  Tableau de bord (Grafana)
   mesure la puissance        interroge le capteur toutes les 5 s         affiche et calcule
```

Ce tableau de bord est le point de départ de celui que vous construirez pendant l'UE.

Aucune ligne de code à écrire : toutes les commandes et les requêtes sont données. Copiez-les telles quelles.

---

## 0. Choisir votre mode

Scaphandre lit les compteurs d'énergie du processeur (RAPL). Il ne fonctionne que sous Linux, sur une machine physique, avec un processeur Intel ou AMD.

| Votre machine | Mode | Ce que vous verrez |
|---|---|---|
| Linux installé directement sur le PC (pas dans une VM), Docker Engine | **mesure** | La puissance réelle de votre machine |
| Mac (Intel ou Apple Silicon) | **rejeu** | Une mesure enregistrée, rejouée en boucle |
| Windows (y compris WSL2) | **rejeu** | Une mesure enregistrée, rejouée en boucle |
| Machine virtuelle, Docker Desktop sous Linux | **rejeu** | Une mesure enregistrée, rejouée en boucle |

Les deux modes produisent exactement les mêmes métriques : le reste du TP est identique.

Le scénario du mode rejeu est **simulé** : ce sont des valeurs plausibles pour un PC portable, pas une mesure réelle. Il dure 20 minutes et tourne en boucle, calé sur l'horloge :

| Minutes de la boucle | Activité simulée |
|---|---|
| 0 à 4 | Repos |
| 4 à 9 | Navigation web |
| 9 à 13 | Visioconférence |
| 13 à 16 | Calcul intensif (charge CPU) |
| 16 à 20 | Retour au repos |

## 1. Prérequis

- Docker installé et démarré
  - Mac et Windows : [Docker Desktop](https://docs.docker.com/get-started/get-docker/)
  - Linux en mode mesure : Docker Engine ([installation](https://docs.docker.com/engine/install/)). Docker Desktop pour Linux tourne dans une machine virtuelle et ne voit pas les compteurs du processeur.
- Un navigateur web

Vérifiez dans un terminal :

```bash
docker compose version
```

## 2. Récupérer le dépôt

Avec Git :

```bash
git clone https://github.com/Septsept/2627-IRIS-M1-NR-Supervision.git
cd 2627-IRIS-M1-NR-Supervision
```

Sans Git : bouton **Code** puis **Download ZIP** sur GitHub, décompressez, puis ouvrez un terminal dans le dossier.

## 3. Lancer la chaîne

### Mode mesure (Linux)

Vérifiez d'abord que le processeur expose ses compteurs :

```bash
ls /sys/class/powercap
```

Vous devez voir `intel-rapl:0` (le nom est le même sur AMD). Sinon :

```bash
sudo modprobe intel_rapl_common
```

Puis lancez :

```bash
docker compose --profile mesure up -d
```

### Mode rejeu (Mac, Windows, VM)

```bash
docker compose --profile rejeu up -d
```

Le premier lancement télécharge les images : patientez.

## 4. Vérifier les trois briques

Ouvrez ces trois adresses, dans l'ordre de la chaîne.

**Le capteur** : <http://localhost:8080/metrics>

Cherchez la ligne qui commence par `scaph_host_power_microwatts` (Ctrl+F). La valeur est en microwatts : divisez par 1 000 000 pour obtenir des watts.

**La base** : <http://localhost:9090/targets>

La cible `capteur` doit être à l'état **UP**.

**Le tableau de bord** : <http://localhost:3000>

Le tableau « Mesure d'impact : point de départ » s'ouvre directement, avec un premier panneau : la puissance de la machine en watts.

## 5. Observer le repos et la charge

**Mode mesure** : notez la puissance au repos (fermez ce qui tourne inutilement). Puis lancez une charge CPU de 2 minutes :

```bash
docker compose run --rm charge
```

Variante : `docker compose run --rm charge 60 2` pour 60 secondes sur 2 cœurs. Dans les métriques, la charge apparaît sous le nom de processus `python3.12`.

**Mode rejeu** : laissez tourner et repérez les phases du tableau de la partie 0.

## 6. Compléter le tableau de bord

Pour chaque panneau ci-dessous :

1. En haut à droite, **Modifier** (Edit), puis **Ajouter** (Add) > **Visualisation**
2. Choisissez le type de visualisation indiqué (liste à droite)
3. Dans l'onglet **Requête** (Query), passez l'éditeur en mode **Code** et collez la requête
4. Donnez le titre indiqué, réglez l'unité (Standard options > Unit)
5. Revenez au tableau, puis **Enregistrer** (Save)

### Panneau 2 : les 5 processus qui consomment le plus

- Type : **Time series**
- Requête :

```promql
topk(5, sum by (exe) (scaph_process_power_consumption_microwatts)) / 1e6
```

- Légende (Options > Legend) : `{{exe}}`
- Unité : Energy > **Watt (W)**

### Panneau 3 : énergie consommée sur la période affichée

- Type : **Stat**
- Requête :

```promql
avg_over_time(scaph_host_power_microwatts[$__range]) / 1e6 * $__range_s / 3600
```

- Dans Options, réglez **Type** sur **Instant**
- Unité : Energy > **Watt-hour (Wh)**

C'est la formule du cours : énergie = puissance moyenne x durée.

### Panneau 4 : émissions estimées sur la période affichée

- Type : **Stat**
- Requête :

```promql
avg_over_time(scaph_host_power_microwatts[$__range]) / 1e6 * $__range_s / 3600 / 1000 * $facteur
```

- Dans Options, réglez **Type** sur **Instant**
- Unité : tapez `suffix: g CO2e` dans le champ Unit, puis validez
- `$facteur` est le facteur d'émission en gCO2e/kWh, réglable en haut du tableau (51,9 par défaut, à saisir avec un point : `51.9`)

### Panneau 5 : puissance non attribuée aux processus

- Type : **Time series**
- Requête :

```promql
(scaph_host_power_microwatts - scalar(sum(scaph_process_power_consumption_microwatts))) / 1e6
```

- Unité : Energy > **Watt (W)**

## 7. Questions d'analyse

Répondez à partir de votre tableau de bord.

1. Quelle est la puissance de la machine au repos ? Et pendant la charge (ou le calcul intensif en rejeu) ?
2. Quel processus consomme le plus pendant la charge ? Et pendant la navigation ou la visioconférence ?
3. Réglez la période sur les 15 dernières minutes. Combien de Wh ? Combien de g CO2e ?
4. Remplacez le facteur par `19.6`. Pourquoi le résultat change-t-il autant ? Lequel garderiez-vous pour un bilan, et pourquoi ?
5. Le panneau 5 n'est jamais à zéro. Que représente cette puissance ?
6. Qu'est-ce que cette mesure ne compte pas dans la consommation réelle de votre PC ?

## 8. Arrêter

```bash
docker compose --profile mesure down     # ou --profile rejeu
```

Vos données et votre tableau de bord sont conservés pour la prochaine fois. Pour tout effacer : ajoutez `-v` à la commande.

## Dépannage

| Symptôme | Piste |
|---|---|
| `port is already allocated` | Un autre programme utilise le port 3000, 8080 ou 9090. Fermez-le, ou arrêtez l'ancienne stack. |
| Mode mesure : la cible `capteur` est DOWN | `docker compose logs scaphandre`. Vérifiez `/sys/class/powercap` (partie 3). |
| Mode mesure : la puissance reste à 0 | Machine virtuelle ou Docker Desktop : passez en mode rejeu. |
| Grafana affiche « No data » | Attendez 30 secondes, puis vérifiez la cible dans <http://localhost:9090/targets>. |
| Le panneau 4 n'affiche rien | Le facteur doit être saisi avec un point décimal (`51.9`). |

## Contenu du dépôt

| Fichier | Rôle |
|---|---|
| `docker-compose.yml` | Les services de la chaîne |
| `prometheus/prometheus.yml` | Ce que Prometheus interroge, et à quel rythme |
| `grafana/` | Connexion à Prometheus et tableau de bord de départ |
| `rejeu/` | Capteur de rejeu et scénario simulé (voir `rejeu/README.md`) |
| `charge/` | Générateur de charge CPU |

## Sources

- Scaphandre, documentation : <https://hubblo-org.github.io/scaphandre-documentation/>
- Facteur d'émission 51,9 gCO2e/kWh : ADEME, Base Empreinte, électricité, mix moyen France continentale 2024
- Intensité 19,6 gCO2e/kWh : RTE, Bilan électrique 2025 (émissions directes de la production)
