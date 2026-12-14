# Sécurité : mesures et limites

Les protections de `compose.yaml` sont appliquées aux neuf conteneurs et contrôlées dans Docker ainsi que dans les cgroups et processus du noyau. Les tests candidats antérieurs restent distingués des vérifications finales sur le laboratoire actif.

| Mesure | Intérêt | Preuve obtenue | État |
|---|---|---|---|
| Segments USERS / SERVERS / ADMIN | séparer les usages et limiter les passages par le pare-feu | trois macvlan et quatre cartes OPNsense relevés | actif ; règle de refus par défaut à auditer |
| SSH SERVERS refusé depuis USERS | réserver l'administration à ADMIN | trois SYN sans réponse dans la capture interdite et délai expiré | actif |
| Grafana refusé depuis USERS | isoler la supervision | délai expiré vers .21:3000 et vers le relais Tailscale:3300 | actif |
| SSH par clé uniquement | éviter l'authentification par mot de passe | clé acceptée ; tentative par mot de passe refusée avec code 255 | actif et candidat |
| Connexion SSH root refusée | utiliser un compte d'administration identifié | refus publickey, code 255 | actif et candidat |
| `no-new-privileges` et capacités réduites | limiter les privilèges des processus | démarrage et fonctions des services actifs testés avec ces paramètres | appliqué et vérifié |
| Racines en lecture seule quand compatibles | limiter les écritures hors données et répertoires temporaires | DNS, Nginx, clients, Prometheus, Grafana et cAdvisor actifs testés | appliqué et vérifié |
| CPU, RAM et PID limités | maîtriser la consommation sur le serveur partagé | valeurs Docker et cgroups vérifiées sur les neuf services | appliqué et vérifié |
| Images fixées par empreinte | éviter un changement implicite de `latest` | rendu Compose et cinq Dockerfiles contrôlés | appliqué, sources vérifiées |
| Secrets hors Git | préserver les clés et identifiants | exclusions, audit des objets Git et Gitleaks historique/sources : zéro détection | vérifié pour le périmètre examiné |

## Limites de ressources appliquées

| Rôle | RAM maximale | CPU maximal |
|---|---:|---:|
| Chaque client | 128 Mio | 0,25 |
| DNS | 64 Mio | 0,25 |
| Web | 128 Mio | 0,25 |
| SSH | 128 Mio | 0,25 |
| Administrateur | 256 Mio | 0,5 |
| Prometheus | 512 Mio | 0,5 |
| Grafana | 768 Mio | 0,75 |
| cAdvisor | 512 Mio | 0,5 |

La mesure initiale donnait environ 158 Mio pour Prometheus, 206 Mio pour Grafana et 283 Mio pour cAdvisor. Les limites gardent une marge de démarrage et de consultation. Ce sont des plafonds, pas des réservations de mémoire. Les essais isolés et les contrôles sur les services actifs passent ; un test de charge prolongé n’a pas été effectué. Aucun événement OOM kill n’a été observé lors de cette intervention. Les PID sont plafonnés à 128, sauf Grafana à 256.

## Capacités conservées

Les clients gardent `NET_RAW` pour ICMP et les captures de laboratoire. L'administrateur conserve aussi `DAC_OVERRIDE`, nécessaire pour lire la clé privée montée en mode 600 avec le propriétaire actuel. Le DNS garde les capacités nécessaires au port 53 et à son changement d'utilisateur. Nginx conserve celles nécessaires au port 80 et aux workers. OpenSSH doit pouvoir préparer les fichiers, changer d'identité et utiliser son répertoire de séparation de privilèges. Ces exceptions sont plus explicables qu'une suppression aveugle de toutes les capacités.

## cAdvisor et serveur partagé

Le profil actif fonctionne sans `privileged`, `/rootfs`, `/var/lib/docker`, `/dev/disk` ni `/dev/kmsg`. Il monte seulement `/sys` et les sockets Docker et containerd. La présence, le CPU et la RAM des neuf conteneurs sont vérifiés. Les métriques réseau et disque ne sont pas collectées dans ce profil.

Les sockets restent une exception de sécurité forte : leur montage en lecture seule ne limite pas les appels d'API à de simples lectures. Ce collecteur n'est pas isolé aux seuls conteneurs SAE. `--docker_only` ne constitue pas un filtre de projet Docker.

Prometheus filtre les nouvelles métriques cAdvisor sur les neuf noms exacts. Le tableau de bord utilise le même périmètre. Les anciennes séries hors SAE restent dans l'historique jusqu'à expiration de la rétention ; aucune donnée n'a été supprimée. L'API brute cAdvisor peut encore exposer des informations hors SAE aux utilisateurs du segment ADMIN : elle n'est pas relayée vers Tailscale.

Une réduction supplémentaire a été réellement testée avec `python3 tests/test-cadvisor-isolated.py --socketless` : un seul collecteur temporaire, réseau `none`, sans les deux sockets, sans `/proc` hôte, avec `/sys:ro` et neuf préfixes cgroups v2 exacts. Présence, CPU et RAM des neuf conteneurs sont disponibles ; aucun autre identifiant Docker n'est présent dans ces échantillons. Le collecteur temporaire a été supprimé par son propre test. Le profil de production n'a pas été modifié.

Cette option supprime l'accès direct aux deux API de démons. Elle ne conserve cependant pas les noms et labels Docker : le test fait le rapprochement avec les identifiants courants côté hôte. Ces identifiants et les préfixes changent à la recréation d'un conteneur. L'adopter demanderait de générer puis recharger une correspondance Prometheus à chaque recréation, et de retester alertes et tableau de bord. Pour cette finalisation, nous conservons la collecte fonctionnelle et documentons ce compromis plutôt que d'ajouter cette maintenance. Un simple proxy « lecture seule » du socket Docker ne résoudrait pas à lui seul l'accès containerd et la visibilité sur les autres conteneurs.

## SSH et identité du serveur

Les clés administrateur sont générées localement. Le fichier privé existant reste en mode 600. La clé hôte ED25519 du serveur actif est conservée dans `local/ssh-hostkeys`, hors Git, pour éviter de changer l'identité lors de la mise à jour. `known_hosts` est établi depuis la clé publique récupérée directement dans le conteneur de confiance ; les tests emploient `StrictHostKeyChecking=yes`.

La nouvelle image ne contient pas de clé hôte privée commune à tous les déploiements. Les options de mot de passe, clavier interactif et root sont définies explicitement dans `sshd_config`. Les transferts de ports, d'agent et X11 sont désactivés dans le profil actif.

L’ancien support `runtime/opnsense-config.img`, initialement en mode 644, est désormais vérifié en mode 600 avec root comme propriétaire. Son contenu n’a pas été lu par un autre chemin pour accéder au XML protégé. Les nouveaux supports utilisent aussi le mode 600.

La clé privée hôte ED25519 et son répertoire sont maintenant détenus par root dans le serveur SSH, avec une clé en mode 600. Une connexion réelle en tant qu’adminuser vérifie l’absence de droit de lecture de cette clé et de remplacement dans ce répertoire. L’identité du serveur reste identique.

Les sockets Docker et containerd restent une exception à risque élevé : sans filtre d’API vérifié, un collecteur compromis pourrait demander des opérations privilégiées aux démons et dépasser le périmètre SAE. Les capacités et no-new-privileges du processus ne bornent pas les pouvoirs du démon distant. Aucun test destructif de ce scénario n’a été lancé. Référence : [surface d’attaque du démon Docker](https://docs.docker.com/engine/security/).
