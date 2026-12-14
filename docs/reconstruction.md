# Reconstruction sur une autre machine

La partie Docker a été reconstruite et appliquée sur le laboratoire, avec des sauvegardes vérifiées. La reconstruction complète incluant une nouvelle installation/importation OPNsense n’a pas encore été exécutée de bout en bout. Ne pas l'essayer en lançant un second laboratoire complet sur drashserver : la mémoire disponible ne le permet pas confortablement. Prévoir un autre hôte KVM/libvirt amd64 ou un créneau validé.

## Sources et prérequis locaux

Les changements sont dans la branche `finalisation-sae501-20261214` ; choisir cette branche pour la copie de finalisation. Aucun dépôt distant n'est configuré. Le dépôt GitLab `nicolas_lorang/sae501` est sans rapport avec ce projet. Une copie locale peut être clonée depuis le dépôt du binôme ; le chemin exact dépend de la machine de test.

```bash
git clone /chemin/vers/le/depot /chemin/vers/le/laboratoire
cd /chemin/vers/le/laboratoire
sudo ./scripts/install-deps.sh --apply
./deploy.sh --prepare
```

Il faut aussi fournir l'ISO OPNsense et vérifier sa somme à partir d'une source officielle, ainsi qu'une configuration privée autorisée. Ces fichiers restent hors Git. L'absence actuelle de configuration publique assainie contenant les règles est une limite : une reconstruction depuis Git seul n'est pas encore démontrée.

Les bases Docker Debian et Nginx et les images de supervision sont fixées par empreinte. Les paquets APT sont récupérés dans la distribution Debian 13 ; cela donne une reconstruction fonctionnelle avec ses mises à jour, pas une garantie d'identité binaire des paquets à toute date.

## Réseau et pare-feu sur l'hôte de test

```bash
sudo ./scripts/install-host-services.sh --apply
./scripts/create-opnsense-config-disk.sh --config /chemin/prive/config.xml
```

Le premier script ne manipule que les bridges SAE. Il ne fait pas de `netplan apply` global. Le second nécessite `dosfstools` et `mtools`. Dans la session de reprise, `mtools` a été extrait dans `local/tools` depuis APT sans installation système ; `scripts/fetch-local-tools.sh` reproduit ce téléchargement local.

Création de la VM, uniquement sur l'hôte neuf, avec les paramètres locaux renseignés :

```bash
sudo env OPNSENSE_ISO=/chemin/OPNsense-dvd-amd64.iso \
  OPNSENSE_ISO_SHA256=REMPLACER_PAR_LA_SOMME_VERIFIEE \
  ./scripts/setup-opnsense.sh --apply
```

Le script refuse les disques orphelins présents plutôt que de les écraser. Une VM existante n'est jamais réinstallée. L'ISO et le support privé sont copiés avec des permissions limitées dans le répertoire libvirt de cette nouvelle VM.

## Import et installation OPNsense

Le média USB virtuel doit apparaître, normalement sous `da0`, avec une partition `da0s1`. Dans l'environnement live, utiliser l'importeur et sélectionner le disque réellement présent. En shell OPNsense, `opnsense-importer da0` permet de désigner explicitement le support ; cette commande remplace la configuration de l'environnement concerné et ne doit pas être exécutée sur le pare-feu actif.

Vérifier ensuite les quatre interfaces et les trois adresses de passerelle, puis terminer `opnsense-installer` sur le disque destiné à la nouvelle VM. Les écrans, identifiants de l'installateur et le redémarrage doivent être suivis selon la [documentation officielle](https://docs.opnsense.org/manual/install.html). Une configuration importée peut changer les identifiants attendus : conserver les secrets localement et ne pas les mettre dans le rapport.

Après installation, contrôler l'amorçage sur le disque système et retirer les médias d'installation de la nouvelle VM après validation. Aucun détachement n'a été effectué sur la VM active.

## Docker et vérification

```bash
./deploy.sh --check
./deploy.sh --apply
python3 tests/run-tests.py
python3 scripts/grafana-access.py start
python3 scripts/install-grafana-user-service.py
```

Le relais nécessite Tailscale sur l'hôte et `socat`. Il se lie à l'IPv4 Tailscale détectée localement. Le premier démarrage Grafana utilise le mot de passe généré dans `.env` ; ce mécanisme ne réinitialise pas une base existante.

Une reconstruction réussie doit conserver le rapport des tests, les règles appliquées et les preuves de journalisation OPNsense. Un simple `docker compose config --quiet` ou un démarrage sur ISO ne suffit pas à valider cette exigence.
