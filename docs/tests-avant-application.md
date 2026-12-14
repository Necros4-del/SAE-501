> Historique avant application. Le rapport courant est [tests.md](tests.md).

# Rapport des tests — 14 décembre 2026

## Résultats fournis avant la reprise

Le binôme a indiqué avoir testé le démarrage des neuf conteneurs et d’OPNsense, les trois macvlan, la passerelle USERS, le DNS, HTTP par IP et par nom, la page SAE5.01, les refus SSH/Grafana depuis USERS, SSH depuis ADMIN, la redirection Grafana vers /login, sa base saine, Prometheus prêt, cAdvisor up=1 et les métriques CPU/RAM des neuf conteneurs. Ces résultats fournis ne sont pas accompagnés ici de captures inventées.

La configuration SSH effective fournie était : root interdit, clés autorisées, mot de passe et clavier interactif interdits. La clé privée administrateur était en mode 600 ; l’identité ED25519 du serveur avait été vérifiée. Ces observations sont conservées comme résultats du binôme.

## Vérifications réellement exécutées pendant cette reprise

Commande : `python3 tests/run-tests.py`. Rapport local : `tests/results/functional-20261214T130545Z.json`. Date UTC : `20261214T130545Z`.

Résultat final : **18/18 vérifications réussies**.

| Test | Résultat observé |
|---|---|
| neuf conteneurs actifs | PASS |
| OPNsense actif | PASS |
| passerelle USERS | PASS |
| résolution DNS locale | PASS |
| HTTP 10.10.20.20 | PASS |
| HTTP web.sae.test | PASS |
| SSH ADMIN par clé et identité vérifiée | PASS — code 0 |
| SSH mot de passe refusé | PASS — code 255 |
| SSH root refusé | PASS — code 255 |
| SSH USERS interdit | PASS — code 1, durée 3.1s ; preuve de filtrage réseau, sans attribution à une règle |
| Grafana USERS interdit | PASS — code 1, durée 3.1s ; preuve de filtrage réseau, sans attribution à une règle |
| Grafana base saine | PASS |
| Prometheus prêt | PASS |
| cAdvisor collecté | PASS |
| neuf conteneurs dans Prometheus | PASS |
| container_cpu_usage_seconds_total | PASS |
| container_memory_usage_bytes | PASS |
| aucune série active hors SAE après filtrage | PASS — nombre 0 |

Les premiers essais du protocole ont révélé un problème de fichier known_hosts utilisé par le script, corrigé en utilisant un fichier temporaire de confiance. La disparition des séries hors SAE dans une requête instantanée a aussi demandé la fin de la fenêtre de recherche Prometheus. Les rapports intermédiaires sont conservés localement ; aucune panne SSH du laboratoire n’a été déduite de l’erreur de l’outil de test.

## Captures et erreur applicative

Commande réellement lancée : `python3 tests/capture-flows.py`. Rapport : `tests/results/captures-20261214T125158Z.json`. Les captures sont ciblées sur eth0 des conteneurs SAE, avec tcpdump sans mode promiscuité.

| Fichier réel | Paquets lus | Résultat | SHA-256 |
|---|---:|---|---|
| `pcaps/20261214T125158Z-dns-http.pcap` | 18 | PASS | `6a87f77bacc6fc2e25794f87833928ceead5e735e565a5c8adb7cef62432e89c` |
| `pcaps/20261214T125158Z-ssh-interdit.pcap` | 3 | PASS | `70c4365d4d9438aca5b83aeae2b3c9a65b2757ff6416e082d67ea3311aca79c5` |
| `pcaps/20261214T125158Z-ssh-admin.pcap` | 40 | PASS | `95c6a566138255cea270d7f62d21aa4a34308a2aa3d9a30eb07097c42d29d587` |

La capture interdite contient des SYN sans SYN-ACK. Elle ne prouve pas à elle seule quelle règle OPNsense les a bloqués. La capture ADMIN accompagne une authentification SSH réussie avec identité vérifiée. Les clés privées ne sont pas affichées ni capturées en clair.

Une requête vers un chemin Web aléatoire inexistant a renvoyé 404. Les lignes correspondantes ont été retrouvées dans `docker logs sae-web` et sont conservées dans le rapport JSON local.

## Essais isolés des profils Docker

Les commandes `python3 tests/test-images.py --build` puis le nouvel essai ciblé SSH ont construit les cinq rôles personnalisés sous des tags candidats distincts. Un seul conteneur candidat de rôle était démarré à la fois, sans réseau exposé. DNS, HTTP, client, administrateur et SSH passent avec les capacités, no-new-privileges et limites prévus. La paire SSH utilisée par ces essais était temporaire.

Le premier essai SSH candidat n’avait pas pu lire sa clé publique depuis l’hôte à cause des permissions de fixture ; le protocole a été corrigé puis a validé la connexion par clé, les refus root/mot de passe et `sshd -T`.

`python3 tests/test-monitoring-containers.py` a validé Grafana avec base temporaire saine et Prometheus avec ses douze règles chargées, sans utiliser les volumes actifs.

`python3 tests/test-cadvisor-isolated.py` a validé les neuf noms, le CPU et la RAM sans mode privilégié, sans montage de la racine hôte et sans stockage Docker monté. Le premier essai sans socket containerd ne collectait pas les conteneurs ; l’ajout de ce socket a été nécessaire et retesté. Le profil final ne collecte pas les métriques réseau.

## Alertes : simulation distincte d’un arrêt réel

`./tests/test-prometheus.sh` passe avec promtool : règles syntaxiquement valides et scénarios `healthy`, `web_missing`, `collector_down`. Il s’agit de séries de test injectées dans promtool, pas de l’arrêt d’un conteneur du laboratoire.

Les règles SAE ne sont pas encore chargées dans le Prometheus actif : son ancien montage ne comprend pas le répertoire des règles. `tests/test-stopped-container.py --allow-stop` est prêt mais n’a pas été exécuté, faute de validation d’une interruption.

## Support OPNsense et sauvegardes

Le support partitionné a été créé depuis `tests/fixtures/opnsense-minimal.xml`, relu par mtools, vérifié en mode 600, puis régénéré sans modification. Un contenu différent a été refusé et l’image précédente de test est restée identique. Ce test prouve le format et l’idempotence, pas un import réellement effectué par OPNsense. L’ancien support runtime est resté intact.

La sauvegarde des sources sans secrets a été exécutée et le contenu de l’archive contrôlé. La restauration dans deux volumes neufs a été testée avec des fichiers factices : contenu et propriétaires sont conservés ; un second essai refuse les volumes déjà présents. Seuls ces volumes temporaires créés pour le test ont ensuite été nettoyés. Les vraies bases Grafana/Prometheus n’ont pas été arrêtées ni restaurées.

## Accès Grafana et contrôles sans interruption

`python3 scripts/grafana-access.py start` a démarré le relais sur 100.125.77.27:3300. La page /login renvoie 200 depuis l’hôte, /api/health indique database=ok, et l’accès depuis USERS expire. Le service utilisateur est `enabled` et `active`. Son lancement après un vrai redémarrage serveur n’a pas été testé. Aucun test visuel depuis le navigateur distant n’est revendiqué.

`docker compose config --quiet`, `./deploy.sh --check`, la syntaxe shell/Python, les exclusions Git et les invariants de configuration ont été contrôlés. Les unités systemd initiales passent `systemd-analyze verify`.

Une copie Git locale de la branche de finalisation a été créée sans partage d’objets (`git clone --no-hardlinks`), puis les paramètres locaux et permissions des configurations publiques ont été préparés dans cette copie. Le rendu Compose et les contrôles des sources y passent. Aucun conteneur n’a été lancé depuis cette copie : ce test ne prouve pas une reconstruction complète. `deploy.sh --prepare` a aussi été exécuté depuis `/tmp` ; les paramètres locaux existants sont restés identiques.

Les dates de démarrage des neuf conteneurs ont été comparées à l’inventaire initial et n’ont pas changé. Le seul rechargement actif est celui de la configuration Prometheus par HUP. Aucun redémarrage Docker global ni intervention sur les serveurs de jeux n’a été effectué.

## Points non validés

- Lecture et comparaison du XML privé OPNsense, politique de refus par défaut et règles automatiques.
- Refus visible dans Live View OPNsense avec attribution à la règle.
- Import et installation OPNsense puis reconstruction complète sur une autre machine.
- Application des nouveaux profils aux neuf conteneurs actifs.
- Détection et alerte sur un vrai conteneur arrêté, puis retour à l’état actif.
- Persistance et restauration des vraies bases après recréation.
- Lecture visuelle du tableau de bord depuis le navigateur distant.
- Contribution Git réelle des deux étudiants.
