# Sécurité : mesures et limites

Les résultats sur le laboratoire actif et les tests de conteneurs candidats sont séparés. Les protections de `compose.yaml` ne sont pas encore appliquées aux neuf conteneurs existants.

| Mesure | Intérêt | Preuve obtenue | État |
|---|---|---|---|
| Segments USERS / SERVERS / ADMIN | séparer les usages et limiter les passages par le pare-feu | trois macvlan et quatre cartes OPNsense relevés | actif ; règle de refus par défaut à auditer |
| SSH SERVERS refusé depuis USERS | réserver l'administration à ADMIN | trois SYN sans réponse dans la capture interdite et délai expiré | actif |
| Grafana refusé depuis USERS | isoler la supervision | délai expiré vers .21:3000 et vers le relais Tailscale:3300 | actif |
| SSH par clé uniquement | éviter l'authentification par mot de passe | clé acceptée ; tentative par mot de passe refusée avec code 255 | actif et candidat |
| Connexion SSH root refusée | utiliser un compte d'administration identifié | refus publickey, code 255 | actif et candidat |
| `no-new-privileges` et capacités réduites | limiter les privilèges des processus | démarrage et fonctions des images candidates testés avec ces paramètres | prêt, application active en attente |
| Racines en lecture seule quand compatibles | limiter les écritures hors données et répertoires temporaires | DNS, Nginx, clients, Prometheus, Grafana et cAdvisor candidats testés | prêt, application active en attente |
| CPU, RAM et PID limités | maîtriser la consommation sur le serveur partagé | limites utilisées pendant les essais isolés | prêt, application active en attente |
| Images fixées par empreinte | éviter un changement implicite de `latest` | rendu Compose et cinq Dockerfiles contrôlés | sources vérifiées |
| Secrets hors Git | préserver les clés et identifiants | exclusions vérifiées ; aucun marqueur de clé privée dans l'historique examiné | vérifié pour le périmètre examiné |

## Limites de ressources préparées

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

La mesure initiale donnait environ 158 Mio pour Prometheus, 206 Mio pour Grafana et 283 Mio pour cAdvisor. Les limites gardent une marge de démarrage et de consultation. Ce sont des plafonds, pas des réservations de mémoire. Les essais isolés passent ; un test de charge prolongé reste à faire avant de les considérer comme dimensionnement définitif. Les PID sont plafonnés à 128, sauf Grafana à 256.

## Capacités conservées

Les clients gardent `NET_RAW` pour ICMP et les captures de laboratoire. L'administrateur conserve aussi `DAC_OVERRIDE`, nécessaire pour lire la clé privée montée en mode 600 avec le propriétaire actuel. Le DNS garde les capacités nécessaires au port 53 et à son changement d'utilisateur. Nginx conserve celles nécessaires au port 80 et aux workers. OpenSSH doit pouvoir préparer les fichiers, changer d'identité et utiliser son répertoire de séparation de privilèges. Ces exceptions sont plus explicables qu'une suppression aveugle de toutes les capacités.

## cAdvisor et serveur partagé

Le profil candidat fonctionne sans `privileged`, `/rootfs`, `/var/lib/docker`, `/dev/disk` ni `/dev/kmsg`. Il monte seulement `/sys` et les sockets Docker et containerd. La présence, le CPU et la RAM des neuf conteneurs sont vérifiés. Les métriques réseau et disque ne sont pas promises dans ce profil.

Les sockets restent une exception de sécurité forte : leur montage en lecture seule ne limite pas les appels d'API à de simples lectures. Ce collecteur n'est pas isolé aux seuls conteneurs SAE. `--docker_only` ne constitue pas un filtre de projet Docker.

Prometheus filtre les nouvelles métriques cAdvisor sur les neuf noms exacts. Le tableau de bord utilise le même périmètre. Les anciennes séries hors SAE restent dans l'historique jusqu'à expiration de la rétention ; aucune donnée n'a été supprimée. L'API brute cAdvisor peut encore exposer des informations hors SAE aux utilisateurs du segment ADMIN : elle n'est pas relayée vers Tailscale. Une séparation plus forte du collecteur nécessiterait une étude supplémentaire.

## SSH et identité du serveur

Les clés administrateur sont générées localement. Le fichier privé existant reste en mode 600. La clé hôte ED25519 du serveur actif est conservée dans `local/ssh-hostkeys`, hors Git, pour éviter de changer l'identité lors de la mise à jour. `known_hosts` est établi depuis la clé publique récupérée directement dans le conteneur de confiance ; les tests emploient `StrictHostKeyChecking=yes`.

La nouvelle image ne contient pas de clé hôte privée commune à tous les déploiements. Les options de mot de passe, clavier interactif et root sont définies explicitement dans `sshd_config`. Les transferts de ports, d'agent et X11 sont désactivés dans le profil candidat.

L’ancien support `runtime/opnsense-config.img` est en mode 644. Son contenu n’a pas été lu par un autre chemin pour accéder au XML protégé. Son propriétaire doit limiter sa lecture, car un support d’import peut contenir les secrets du pare-feu. Les nouveaux supports utilisent le mode 600 ; l’ancien fichier n’a pas été modifié.
