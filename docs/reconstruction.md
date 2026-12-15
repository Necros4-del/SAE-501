# Reconstruction sur une autre machine

La partie Docker a été reconstruite et appliquée sur le laboratoire, avec des sauvegardes vérifiées. La reconstruction complète incluant une nouvelle installation/importation OPNsense n’a pas encore été exécutée de bout en bout. Ne pas l'essayer en lançant un second laboratoire complet sur drashserver : la mémoire disponible ne le permet pas confortablement. Prévoir un autre hôte KVM/libvirt amd64 ou un créneau validé.

## Sources et prérequis locaux

Le dépôt du binôme est `git@github.com:Necros4-del/SAE-501.git`. La version finalisée est destinée à `main` ; la branche locale de finalisation est `finalisation-sae501-20261214`. Le dépôt GitLab `nicolas_lorang/sae501` est sans rapport avec ce projet. Le dossier du clone peut être choisi librement, y compris avec des espaces. Les scripts retrouvent leur racine depuis leur emplacement.

```bash
git clone --branch main git@github.com:Necros4-del/SAE-501.git laboratoire
cd laboratoire
sudo ./scripts/install-deps.sh --apply
./scripts/reconstruct.sh --prepare
```

Il faut fournir un ISO OPNsense compatible avec le modèle (version observée sur la VM : 26.7) et vérifier sa somme à partir d'une source officielle. L'ISO reste hors Git. Le modèle public contient maintenant les interfaces et règles sans les secrets du serveur. `reconstruct.sh --prepare` crée `.env`, les deux identités SSH et `local/opnsense/config.xml`, avec de nouveaux secrets, puis le support partitionné. Il ne consulte pas Docker pour récupérer d'anciens volumes ou l'identité du serveur actif. Il conserve les fichiers générés lors d'un second passage.

Le mot de passe root neuf est dans `local/opnsense/root-password.txt`, en mode 600 ; le consulter uniquement dans un contexte privé pour l'installation. Il n'est jamais affiché par les scripts. Les nouveaux volumes seront `sae501_grafana-data` et `sae501_prometheus-data` et seront créés par `prepare-volumes.py` pendant le déploiement, sans restauration obligatoire des anciennes bases. Le tableau Grafana et la source Prometheus sont provisionnés depuis Git.

Le chemin existant `/home/necros4/sae501`, le volume anonyme historique Prometheus, les anciennes clés et l'ancien support `runtime/` ne sont pas nécessaires à cette préparation. `--prepare` sans `fresh` reste réservé à la reprise d'un laboratoire existant et préserve ses volumes et son identité.

Les bases Docker Debian et Nginx et les images de supervision sont fixées par empreinte. Les paquets APT sont récupérés dans la distribution Debian 13 ; cela donne une reconstruction fonctionnelle avec ses mises à jour, pas une garantie d'identité binaire des paquets à toute date.

## Création sur un hôte neuf

La voie regroupée est la suivante, après avoir téléchargé l'ISO et vérifié sa somme :

```bash
export OPNSENSE_ISO=/chemin/vers/OPNsense-dvd-amd64.iso
export OPNSENSE_ISO_SHA256=SOMME_OFFICIELLE_VERIFIEE
./scripts/reconstruct.sh --create-new-host
```

Le script refuse un hôte possédant déjà des conteneurs ou des VM avant toute modification système. Ce garde-fou a été testé sur drashserver. Il installe les dépendances manquantes, prépare les fichiers locaux, installe le seul service des bridges SAE puis crée la VM. Il utilise `sudo` uniquement pour ces étapes hôte ; le compte doit posséder les droits libvirt/Docker nécessaires, à accorder par l'administrateur du nouvel hôte. Il ne modifie pas les groupes lui-même. Utiliser un hôte Debian/Ubuntu compatible avec Compose v2 ; le script contrôle la commande `docker compose` et échoue si elle manque.

Les étapes séparées restent possibles sur cet autre hôte :

```bash
sudo ./scripts/install-host-services.sh --apply
./scripts/create-opnsense-config-disk.sh --config /chemin/prive/config.xml
```

Le premier script ne manipule que les bridges SAE. Il ne fait pas de `netplan apply` global. Le second nécessite `dosfstools` et `mtools`. Dans la session de reprise, `mtools` a été extrait dans `local/tools` depuis APT sans installation système ; `scripts/fetch-local-tools.sh` reproduit ce téléchargement local.

Création de la VM, uniquement sur l'hôte neuf, avec les paramètres locaux renseignés :

```bash
sudo env OPNSENSE_ISO=/chemin/OPNsense-dvd-amd64.iso \
  OPNSENSE_ISO_SHA256=REMPLACER_PAR_LA_SOMME_VERIFIEE \
  OPNSENSE_CONFIG_DISK="$PWD/local/opnsense-config.img" \
  ./scripts/setup-opnsense.sh --apply
```

Le script refuse les disques orphelins présents plutôt que de les écraser. Une VM existante n'est jamais réinstallée. L'ISO et le support privé sont copiés avec des permissions limitées dans le répertoire libvirt de cette nouvelle VM.

Le réseau libvirt `default` doit être défini et actif sur le nouvel hôte. S'il ne l'est pas, sa mise en service relève de l'administrateur de cet hôte ; aucune modification du réseau libvirt général de drashserver n'a été effectuée.

## Import et installation OPNsense

Le média USB virtuel doit apparaître, normalement sous `da0`, avec une partition `da0s1`. Dans la console de la **nouvelle VM live**, identifier les disques avant tout import :

```sh
geom disk list
gpart show
opnsense-importer da0
```

Remplacer `da0` si nécessaire : l'argument explicite évite la sélection interactive du support. L'importeur cherche `/conf/config.xml` dans la partition FAT. Il remplace la configuration de l'environnement courant : **ne jamais l'exécuter sur le pare-feu actif**. Les adresses de passerelle et les identifiants peuvent changer dès l'import.

Vérifier ensuite les quatre interfaces et les trois adresses de passerelle, puis terminer `opnsense-installer` sur le disque destiné à la nouvelle VM. Les écrans, identifiants de l'installateur et le redémarrage doivent être suivis selon la [documentation officielle](https://docs.opnsense.org/manual/install.html). Une configuration importée peut changer les identifiants attendus : conserver les secrets localement et ne pas les mettre dans le rapport.

L'[enveloppe de l'installateur](https://github.com/opnsense/core/blob/master/src/sbin/opnsense-installer) lance `bsdinstall opnsense`, dont [le parcours officiel](https://github.com/opnsense/installer/blob/master/src/opnsense.sh) utilise des dialogues. Aucun mode sans interaction stable n'a été validé ici. Nous conservons cette étape opérateur plutôt qu'un pilotage fragile des touches ou un script de partitionnement non testé. La création de la VM et l'import explicite du support sont préparés ; **l'installation/importation complète n'est pas déclarée réussie**.

Après installation, contrôler l'amorçage sur le disque système et retirer les médias d'installation de la nouvelle VM après validation. Aucun détachement n'a été effectué sur la VM active.

## Docker et vérification

```bash
./deploy.sh --check
./scripts/reconstruct.sh --finish
python3 tests/run-tests.py
python3 scripts/grafana-access.py start
python3 scripts/install-grafana-user-service.py
```

Le relais nécessite Tailscale sur l'hôte et `socat`. Il se lie à l'IPv4 Tailscale détectée localement. Dans le `.env` neuf, renseigner `GRAFANA_ROOT_URL=http://IP_TAILSCALE_DU_NOUVEL_HOTE:3300/` avant le premier démarrage Grafana si cet accès est souhaité. Le premier démarrage utilise le mot de passe Grafana généré localement ; ce mécanisme ne réinitialise pas une base existante. L'installation/enrôlement Tailscale dépend du compte du binôme et reste une opération locale, sans clé d'authentification dans Git.

Une reconstruction réussie doit conserver le rapport des tests, les règles appliquées et les preuves de journalisation OPNsense. Un simple `docker compose config --quiet` ou un démarrage sur ISO ne suffit pas à valider cette exigence.

## Vérification réellement effectuée depuis Git

Commande : `python3 tests/test-fresh-clone.py`. Le test clone deux fois le dépôt sans partage des objets par lien dur, prépare deux jeux de secrets distincts, répète la préparation sans changement, déplace les clones dans des chemins avec espaces, valide Compose et les sources, puis crée et relit les deux supports FAT. Le garde-fou refuse toute création sur l'hôte déjà occupé. Rapport réussi : `tests/results/fresh-clone-20261214T144522Z.json`.

Ce test n'a créé ni volume, ni VM, ni réseau, et n'a lancé aucun des services des clones. Les deux premiers essais ont révélé des défauts de préparation SSH corrigés avant le passage réussi. Il valide la portabilité des sources et de la préparation ; le démarrage de tous les services et l'installation de la nouvelle VM restent à vérifier ensemble sur un autre hôte. Les sauvegardes permettent de retrouver les données historiques, mais elles ne sont pas obligatoires pour une installation neuve.

Le 15 décembre, un clone neuf a aussi été téléchargé directement depuis **GitHub/main, e3cd823**, dans un chemin contenant des espaces. Ses paramètres ont été générés sans reprendre ceux de drashserver. Mtools et socat ont été téléchargés dans ce clone sans installation système. Préparation, support FAT, Compose, contrôles statiques, trois tests hors infrastructure, compilation de 29 scripts Python et syntaxe de 17 scripts shell passent. Deux modèles systemd ont été corrigés pour entourer le chemin d'ExecStart de guillemets, puis validés avec `systemd-analyze verify` sur le chemin du clone. Aucune unité active n'a été réinstallée. [Rapport du clone](preuves/2026-12-15/reproductibilite/clone-github.json).

Pour fermer l'exigence restante sur un autre hôte, suivre exactement les étapes « création », « import et installation » puis « Docker et vérification » ci-dessus. Conserver la version et la somme ISO, l'import du modèle, l'amorçage depuis le disque, les quatre interfaces, `pfctl -s info`/`pfctl -vvsr`, les deux blocages journalisés et le rapport de `tests/run-tests.py`. L'opérateur renseigne ISO/somme, suit l'installation DVD et lance `--finish` ; aucune saisie de clé privée, volume historique ou chemin de drashserver n'est requise.
