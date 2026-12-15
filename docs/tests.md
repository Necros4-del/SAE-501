# Rapport des tests après application — 14 décembre 2026

## Périmètre et sauvegardes

Les opérations ont été autorisées uniquement pour les neuf conteneurs SAE501. OPNsense et les services de jeux n’ont pas été redémarrés. Les résultats avant application et ceux fournis par le binôme sont conservés dans [le rapport précédent](tests-avant-application.md).

Une sauvegarde cohérente des vrais volumes a été créée dans `backups/20261214T132246319056375---data` : Grafana et Prometheus ont été arrêtés pendant la copie, puis redémarrés. Les sommes SHA-256, l’intégrité SQLite et le démarrage depuis des volumes restaurés ont été vérifiés. Deux points historiques Prometheus ont été retrouvés à l’identique.

Les copies restaurées validées sont conservées sous les noms suivants :

- `sae501-restore-preapply-20261214t132245z-validated-prometheus`
- `sae501-restore-preapply-20261214t132245z-validated-grafana`

Un retour arrière est préparé avec les images d’origine, les configurations publiques figées et soit les volumes d’origine, soit ces copies restaurées. Les systèmes de fichiers et journaux des neuf anciens conteneurs ont été exportés avant recréation. L’image SSH d’origine était absente du magasin Docker : son système de fichiers a été réimporté sous une étiquette de secours avant de remplacer le conteneur. Le retour arrière complet n’a pas été déclenché, puisqu’aucun incident ne l’a nécessité.

## Tests fonctionnels après recréation

Commande : `python3 tests/run-tests.py`. Rapport : `/home/necros4/sae501/tests/results/functional-20261214T141521Z.json`. Résultat : **20/20**.

La vérification finale après les seuls changements de sources de reconstruction et de documentation passe aussi **20/20** : `tests/results/functional-20261214T145119Z.json`. Les neuf conteneurs sont restés opérationnels, sans recréation supplémentaire.

| Test | Résultat observé |
|---|---|
| neuf conteneurs actifs | PASS |
| OPNsense actif | PASS |
| passerelle USERS | PASS |
| résolution DNS locale | PASS |
| HTTP 10.10.20.20 | PASS |
| HTTP web.sae.test | PASS |
| SSH ADMIN par clé et identité vérifiée | PASS — code 0 |
| clé hôte SSH protégée contre adminuser | PASS |
| SSH mot de passe refusé | PASS — code 255 |
| SSH root refusé | PASS — code 255 |
| SSH USERS interdit | PASS — code 1, durée 3.1s ; preuve de filtrage réseau, sans attribution à une règle |
| Grafana USERS interdit | PASS — code 1, durée 3.2s ; preuve de filtrage réseau, sans attribution à une règle |
| Grafana base saine | PASS |
| Prometheus prêt | PASS |
| cAdvisor collecté | PASS |
| neuf conteneurs dans Prometheus | PASS |
| container_cpu_usage_seconds_total | PASS |
| container_memory_usage_bytes | PASS |
| aucune série active hors SAE après filtrage | PASS — nombre 0 |
| règles SAE chargées | PASS |

## Limites et protections réellement appliquées

Commande : `python3 tests/check-runtime-security.py`. Rapport : `/home/necros4/sae501/tests/results/runtime-security-20261214T141513Z.json`. Les neuf services passent. Les contrôles portent sur Docker et sur les valeurs des cgroups et processus dans le noyau. Aucun événement OOM kill n’a été observé.

| Service | RAM maximale (Mio) | CPU maximal | PID maximum |
|---|---:|---:|---:|
| admin | 256 | 0.5 | 128 |
| cadvisor | 512 | 0.5 | 128 |
| client1 | 128 | 0.25 | 128 |
| client2 | 128 | 0.25 | 128 |
| dns | 64 | 0.25 | 128 |
| grafana | 768 | 0.75 | 256 |
| prometheus | 512 | 0.5 | 128 |
| ssh-server | 128 | 0.25 | 128 |
| web | 128 | 0.25 | 128 |

Les neuf conteneurs sont non privilégiés, avec `no-new-privileges` actif et des capacités bornées aux exceptions déclarées. Sept ont une racine en lecture seule ; SSH et ADMIN gardent les écritures nécessaires à leur usage. La rotation des journaux est appliquée. Les PID et la RAM n’ont pas été saturés artificiellement sur le serveur partagé.

## Persistance réelle

Commande : `python3 tests/check-persistence.py`. Dernier rapport : `/home/necros4/sae501/tests/results/persistence-20261214T141015Z.json`. Les neuf identifiants de conteneurs ont changé et les noms des deux volumes sont restés identiques.

Les deux requêtes historiques Prometheus à des dates antérieures à la sauvegarde donnent les mêmes résultats. Grafana conserve un utilisateur avec les mêmes informations d’authentification, une source de données et le tableau de bord `sae501-containers` à neuf panneaux. L’identité ED25519 du SSH est inchangée. Aucun mot de passe, sel ou clé privée n’est affiché dans le rapport.

Grafana 13 utilise le stockage unifié. Le premier contrôle interrogeait la table historique `dashboard`, vide ; il a été corrigé pour lire les ressources `dashboard.grafana.app` dans `resource`. La restauration a été retestée avec le provisioning correspondant à la sauvegarde. Sans ces fichiers, Grafana peut supprimer les tableaux provisionnés de la copie de test. Les archives originales et les bases actives n’ont pas été supprimées. Voir la [documentation Grafana 13](https://grafana.com/docs/grafana/latest/upgrade-guide/upgrade-v13/upgrade-v13.0/).

Le contenu du tableau a été comparé avant/après recréation. La fenêtre CPU a ensuite été portée à cinq minutes : une minute pouvait donner des courbes absentes pour les conteneurs inactifs à cause de l’intervalle de collecte variable. Les neuf séries CPU sont présentes avec cette correction. Le contenu effectivement provisionné correspond aux sources actuelles.

## Conteneur réellement arrêté puis redémarré

Commande : `python3 tests/test-stopped-container.py --allow-stop`. Rapport : `/home/necros4/sae501/tests/results/stopped-20261214T134629Z.json`.

- Seul `sae-client2` a été arrêté.
- Son état calculé est passé à 0, puis l’alerte `SAEConteneurAbsent` s’est déclenchée.
- Le script l’a redémarré ; son état est revenu à 1.
- L’alerte a disparu et DNS/HTTP fonctionnent depuis ce client.
- La séquence complète a duré moins de six minutes.

Le contrôle complémentaire de retour à l’état normal est dans `/home/necros4/sae501/tests/results/recovery-20261214T135001Z.json`. La mémoire et les anciennes métriques peuvent encore apparaître pendant un moment après un arrêt ; le tableau utilise donc la fraîcheur de `container_last_seen`, et pas la seule présence du nom. Les scénarios promtool restent identifiés comme simulations distinctes.

## Captures et journaux

Commande : `python3 tests/capture-flows.py`. Rapport : `/home/necros4/sae501/tests/results/captures-20261214T134429Z.json`. Les captures suivantes ont réellement été produites après durcissement.

| Fichier | Paquets | SHA-256 |
|---|---:|---|
| `pcaps/20261214T134429Z-dns-http.pcap` | 18 | `e04243a1f27469a2c05e0368c7f392a45e4f7aa4b69c5c05a29bd1a5e668b509` |
| `pcaps/20261214T134429Z-ssh-interdit.pcap` | 3 | `3e635fc65688bbc9cb59e43203a11a0bf3609663222154fe8600c9a29585f3f6` |
| `pcaps/20261214T134429Z-ssh-admin.pcap` | 43 | `de7a99e40879fb546f3323625cc9dbd7a033bbe85b5d1020c12c7399a026083f` |

DNS puis HTTP passent, le SSH USERS montre des SYN sans réponse et le SSH ADMIN accompagne une authentification réussie. La tentative HTTP vers un chemin inexistant renvoie 404 et ses lignes sont retrouvées dans les journaux Nginx. `tcpdump -Z root` permet ces captures avec `NET_RAW` sans ajouter de capacités de changement d’utilisateur.

Ces captures et délais montrent les flux bloqués, mais ne permettent pas d’attribuer le blocage à une règle précise OPNsense. Le journal du pare-feu reste à consulter avec un accès autorisé.

## Grafana et cAdvisor

Rapport : `/home/necros4/sae501/tests/results/tailscale-and-cadvisor-20261214T134434Z.json`. Le relais répond sur `http://100.125.77.27:3300/`, la page de connexion renvoie 200, la base est saine et l’API sans authentification renvoie 401. USERS ne peut pas joindre ce relais. Les neuf requêtes de panneaux sont valides et renvoient des données. Le rendu dans le navigateur distant n’a pas été observé ici.

cAdvisor collecte bien présence, CPU et RAM sans mode privilégié. Ses trois montages sont `/sys` et les sockets Docker/containerd en lecture seule. La nature Unix des sockets a été vérifiée. Le montage `ro` ne limite pas les méthodes d’API : leur accès conserve un risque d’administration de l’hôte. Aucun appel d’écriture dangereux n’a été tenté pour le démontrer.

L’endpoint brut cAdvisor expose encore 2 noms hors SAE, sans les afficher dans les rapports. Les nouvelles séries stockées par Prometheus sont filtrées sur les neuf noms SAE ; les anciennes données restent jusqu’à expiration de la rétention. Les API natives ne sont pas relayées vers Tailscale.

## Dernière vérification des sources et des risques résiduels

- Lecture autorisée du XML privé : neuf règles MVC, sept actives, deux autorisations générales désactivées, aucun `pass any` général actif ; interfaces conformes. Le XML date du 5 novembre et ne suffit pas à valider PF actif. Relevé privé : `local/opnsense-audit-mvc.json`.
- Deux clones réellement indépendants préparés et déplacés avec espaces : nouveaux secrets distincts, clés vérifiées, répétition idempotente, volumes standards sans récupération des anciens noms, rendu Compose et relecture FAT réussis. Rapport : `tests/results/fresh-clone-20261214T144522Z.json`. Aucun volume ni VM ni service des clones n'a été créé. Les échecs initiaux ont révélé deux défauts SSH, corrigés avant le passage réussi.
- Trois tests hors infrastructure passent : booléens MVC, génération/validité cryptographique des nouveaux identifiants et conservation sans écrasement, absence de secrets importés dans le modèle public. Commande : `python3 -m unittest discover -s tests -p 'test_offline_*.py'`.
- Essai cAdvisor sans sockets : présence, CPU et RAM des neuf cgroups disponibles, aucun autre identifiant Docker dans ces échantillons. Rapport privé : `local/cadvisor-socketless.json`, à 14:43:15 UTC. Le rapprochement des noms est fait côté test ; cette variante n'est pas déployée et nécessite une maintenance des identifiants lors des recréations. Le collecteur temporaire a été nettoyé, sans interruption des neuf conteneurs.
- Gitleaks 8.30.1 : zéro détection dans l'historique de toutes les références et les sources publiables. L'audit local des objets et chemins ne détecte pas de secret connu. Rapports privés : `local/publication-audit/`. Aucun historique réécrit. L'état de publication et la vérification GitHub sont détaillés dans [la procédure GitHub](publication-github.md).
- La CI GitLab initiale n'a pas été exécutée à distance. Elle est remplacée par GitHub Actions ; le workflow passe Actionlint 1.7.12. La consultation du résultat distant nécessite l'accès Actions du dépôt, que la clé SSH de déploiement ne fournit pas.
- Deux nouvelles sondes ciblées à 14:48 UTC donnent un timeout de 3,2 secondes vers SSH et Grafana depuis USERS. Elles sont consignées dans `tests/results/opnsense-probes-20261214T144838Z.json` ; l'attribution à une règle reste fausse dans ce rapport, faute de journaux PF authentifiés.
- Les identifiants, dates de démarrage, états et compteurs de redémarrage des deux conteneurs hors SAE sont identiques au relevé antérieur à l'application. Aucun collecteur temporaire de cet essai ne reste présent. Relevé privé : `local/non-sae-final-publication-check.json`.

## Points restant non validés

- Politique PF active, exceptions automatiques et attribution des blocages dans les journaux OPNsense ; l'audit du XML local est terminé.
- Import/installateur OPNsense et reconstruction complète sur une autre machine.
- Lecture visuelle depuis le navigateur distant et démonstration orale.
- Participation Git effective des deux étudiants.

## Clôture du 15 décembre

Le workflow GitHub Actions **SAE501 - Sources et secrets** a réellement réussi en **31 secondes** sur `main`, commit `e3cd823`, selon la confirmation du binôme après consultation de GitHub. Ce résultat distant complète les contrôles locaux sans être attribué à une lecture API par l'agent.

Le nouveau contrôle `tests/check-dashboard.py` vérifie les expressions des neuf panneaux, leurs séries sur quinze minutes et les alertes. Au relevé du 15 décembre, tous passent : neuf CPU, neuf RAM, neuf états à 1, total actif 9, absent 0, collecte et configuration valides, durée de collecte disponible, zéro échec d'évaluation. Les douze règles sont chargées, les deux alertes saines et inactives. Aucun nouvel arrêt de client2 n'a été effectué.

Chromium a réellement rendu la page de connexion Grafana en HTTP 200. La tentative avec les identifiants d'initialisation a reçu HTTP 401. La capture publiée représente donc la page de connexion et pas le tableau authentifié. La récupération du mot de passe est préparée mais non appliquée ; son aide CLI, ses options et l'ID administrateur dans la sauvegarde ont été contrôlés sans modification de base.

Un clone neuf direct de GitHub e3cd823 passe la préparation et les contrôles hors infrastructure ; les deux modèles systemd pour les chemins avec espaces ont été corrigés et analysés sans installation. La reconstruction d'une nouvelle VM reste non exécutée. Les rapports et les trois PCAP du 14 décembre ont été centralisés et relus, sans rejouer leurs scénarios. Voir [le dossier de preuves](preuves/2026-12-15/README.md) et [le bilan de clôture](cloture-technique.md).
