# SAE5.01 — Mini-laboratoire réseau et cybersécurité

Le laboratoire de BUT3 R&T utilise OPNsense dans une VM KVM et neuf conteneurs Docker Compose. Les réseaux macvlan USERS, SERVERS et ADMIN conservent le plan IP initial. Les autres services de drashserver sont hors du périmètre.

Le dépôt du binôme est [Necros4-del/SAE-501 sur GitHub](https://github.com/Necros4-del/SAE-501). La branche publiée est `main`. L'historique local et le commit initial GitHub sont conservés sans réécriture. La branche locale de reprise reste `finalisation-sae501-20261214`.

## Architecture

OPNsense assure le routage et le filtrage entre les segments. Son WAN utilise le réseau NAT libvirt `default` ; les trois autres cartes sont reliées aux bridges Linux portant les macvlan Docker.

| Segment | Réseau / passerelle | Bridge | Conteneurs |
|---|---|---|---|
| USERS | 10.10.10.0/24 — 10.10.10.1 | br-users | client1 .10, client2 .11 |
| SERVERS | 10.10.20.0/24 — 10.10.20.1 | br-servers | DNS .10, Web .20, SSH .30 |
| ADMIN | 10.10.30.0/24 — 10.10.30.1 | br-admin | admin .10, Prometheus .20, Grafana .21, cAdvisor .22 |

Les services sont dnsmasq, Nginx, OpenSSH, Prometheus, Grafana et cAdvisor. Les clients résolvent `web.sae.test` vers `10.10.20.20` et accèdent au Web. SSH est réservé à ADMIN, avec une clé et le compte `adminuser`. Les interfaces de supervision restent dans ADMIN ; seul Grafana dispose d'un relais utilisateur lié à l'adresse Tailscale du serveur. La [matrice des flux](docs/architecture.md) distingue les autorisations et les blocages testés.

## Prérequis

- Un hôte Linux amd64 Debian/Ubuntu avec KVM disponible (`/dev/kvm`), libvirt et Docker Compose v2.
- Un compte autorisé à utiliser Docker et libvirt ; `sudo` est nécessaire pour installer les paquets, créer les bridges et créer la nouvelle VM. Ces droits sont à préparer avec l'administrateur du nouvel hôte.
- La mémoire pour OPNsense (3 Gio, deux vCPU) et les conteneurs, dont les plafonds sont détaillés dans [la sécurité](docs/securite.md).
- Un ISO OPNsense compatible avec le modèle (version observée : 26.7), téléchargé depuis la source officielle et vérifié par sa somme SHA-256. L'ISO reste hors Git.
- Un accès GitHub autorisé pour cloner le dépôt. Tailscale est facultatif pour le laboratoire interne et nécessaire pour son accès Grafana distant.

Les dépendances incluent Python 3 et PyYAML, OpenSSH client, OpenSSL, `dosfstools`, `mtools` et `socat`. `scripts/install-deps.sh` les contrôle ou installe les paquets manquants. La reconstruction est prévue sur **un autre hôte neuf**, pas en parallèle du laboratoire sur drashserver.

## Installation sur un hôte neuf

```bash
git clone --branch main git@github.com:Necros4-del/SAE-501.git SAE-501
cd SAE-501
export OPNSENSE_ISO=/chemin/vers/OPNsense-dvd-amd64.iso
export OPNSENSE_ISO_SHA256=SOMME_OFFICIELLE_VERIFIEE
./scripts/reconstruct.sh --create-new-host
```

Remplacer les deux valeurs locales avant exécution. Le script refuse un hôte possédant déjà des conteneurs ou des VM, vérifie la somme ISO, installe les dépendances, génère les secrets locaux et le support FAT, prépare les seuls bridges SAE et crée la VM. Il ne réutilise pas les volumes ni les clés du serveur actuel.

**L'installation DVD conserve une étape console** : identifier le support, importer sa configuration puis terminer `opnsense-installer` dans la nouvelle VM, conformément au [guide de reconstruction](docs/reconstruction.md). Ce parcours complet n'a pas encore été validé sur un autre hôte. Après installation et vérification des passerelles :

```bash
./scripts/reconstruct.sh --finish
./deploy.sh --check
```

Les images personnalisées sont construites, les volumes neufs préparés et les services démarrés avec leurs contrôles. `.env`, les clés et `local/opnsense/` sont générés localement et ignorés par Git ; aucun secret du serveur n'est requis pour une installation neuve.

Pour préparer seulement les fichiers sans créer l'infrastructure : `./deploy.sh --prepare-fresh`. Pour les sauvegardes, restaurations, incidents et mises à jour d'un laboratoire existant, suivre le [guide d'exploitation](docs/exploitation.md).

## Résultats réellement vérifiés

Les neuf conteneurs ont été recréés avec la configuration durcie après sauvegarde et vérification des vraies données. Les tests fonctionnels, les limites dans le noyau, la persistance et l’arrêt/redémarrage contrôlé de client2 passent. OPNsense reste actif et inchangé. Le rapport final détaille les preuves et les limites.

Grafana est accessible sur **http://100.125.77.27:3300/** par un relais utilisateur réservé à Tailscale. La page de connexion a réellement été rendue dans Chromium le 15 décembre. Les neuf requêtes de panneaux et les alertes sont valides ; le rendu du tableau authentifié reste à contrôler avec les identifiants actuels. La console DrashSERVER n'a pas été modifiée.

```bash
./deploy.sh --check
python3 tests/run-tests.py
python3 scripts/grafana-access.py status
```

Le XML privé OPNsense est désormais lisible avec une ACL ciblée. Son audit relève neuf règles MVC, dont sept actives, sans autorisation générale active. Le fichier date du 5 novembre : les règles compilées et les journaux de la VM restent à vérifier dans une console authentifiée. L'installation complète sur un autre hôte n'est pas encore validée.

La préparation depuis **deux vrais clones indépendants** a réussi : secrets distincts, clés neuves, volumes nommés standards, idempotence, chemins déplacés avec espaces et relecture exacte du XML sur FAT. Aucune VM ni aucun volume supplémentaire n'a été créé. Sur un nouveau clone, utiliser `./deploy.sh --prepare-fresh` ; sur le laboratoire actuel, conserver `--prepare`.

Les vérifications du laboratoire décrites ici ont été réalisées le **14 décembre 2026**. La publication GitHub ne modifie ni ne redémarre l'infrastructure. Les commits d'assistance Codex ne valent pas contribution du second étudiant.

## GitHub Actions

Le workflow [Sources et secrets](.github/workflows/checks.yml) prépare une installation neuve, contrôle les sources, exécute les tests hors infrastructure et audite les sources et l'historique avec Gitleaks. Il utilise un runner GitHub, une image et une action fixées par empreinte, sans accès à drashserver ni à la clé de déploiement. Il ne déploie rien. Le binôme a confirmé sa **réussite réelle en 31 secondes sur main/e3cd823** dans [Actions](https://github.com/Necros4-del/SAE-501/actions). L'ancien `.gitlab-ci.yml` est conservé comme modèle historique.

## Documents

- [Architecture et matrice des flux](docs/architecture.md)
- [Audit des scripts et automatisation](docs/automatisation.md)
- [Reconstruction et limites actuelles](docs/reconstruction.md)
- [Mesures de sécurité](docs/securite.md)
- [Guide d'exploitation, sauvegarde et restauration](docs/exploitation.md)
- [Rapport des tests](docs/tests.md)
- [Suivi du cahier des charges](docs/conformite.md)
- [Démonstration de vingt minutes](docs/demonstration.md)
- [Audit OPNsense et collecte des preuves](docs/opnsense.md)
- [Publication GitHub et GitHub Actions](docs/publication-github.md)
- [Bilan de clôture et seules opérations humaines restantes](docs/cloture-technique.md)
- [Preuves, captures et rapports centralisés](docs/preuves/2026-12-15/README.md)
- [Récupération sécurisée du compte Grafana, non appliquée](docs/grafana-recuperation.md)

## Préparation et application

`./deploy.sh --prepare` crée `.env`, conserve les volumes et l'identité SSH existants et ne remplace pas les clés privées. Les clés et mots de passe restent hors Git. Ne pas afficher `docker compose config` sans `--quiet` : son rendu peut contenir le mot de passe local Grafana.

Sur le laboratoire actif, **ne lancer la commande suivante qu'après validation d'une interruption** :

```bash
./deploy.sh --apply --allow-recreate
```

Aucun script ne redémarre globalement Docker, ne fait de `prune`, ni ne supprime de volume existant. Les scripts de test nettoient seulement les conteneurs temporaires qu'ils ont eux-mêmes créés.
