# Audit et automatisation

## Point de départ constaté

Le dépôt local possédait quatre commits sur `main`, tous de Connor Pinna, et aucun distant configuré. Les répertoires `docs/` et `tests/` étaient vides. Les clés et les deux XML privés OPNsense étaient déjà ignorés par Git ; aucun chemin sensible de ce type ni marqueur de clé privée n'a été trouvé dans l'historique examiné.

`deploy.sh` configurait le réseau, générait les clés, construisait les images et lançait Compose. Il ne lançait pas `setup-opnsense.sh`. Le script réseau copiait le YAML Netplan puis exécutait un `netplan apply` global, ce qui ne convenait pas à un serveur partagé.

`setup-opnsense.sh` créait une VM démarrant sur ISO, sans installation automatique du système et sans attacher le support de configuration. Le générateur de ce support effaçait le fichier existant, utilisait un montage loop et produisait un FAT sans table de partitions. L'[importeur OPNsense](https://github.com/opnsense/core/blob/master/src/sbin/opnsense-importer) cherche une partition FAT sur les disques partitionnés ; un périphérique brut est essayé comme CD ISO9660. La simple création de l'ancien fichier ne garantissait donc pas son import.

## Scripts actuels

| Script | Rôle et comportement |
|---|---|
| `deploy.sh --check` | lecture de l'état hôte et vérification des sources ; aucun déploiement |
| `deploy.sh --prepare` | paramètres locaux, sauvegarde de l'identité SSH, clés et known_hosts ; conserve les fichiers présents |
| `deploy.sh --prepare-fresh` | paramètres et clés neufs, sans rechercher les conteneurs ni les volumes du serveur actuel |
| `deploy.sh --apply` | construit et lance les services ; refuse un laboratoire existant sans `--allow-recreate` |
| `install-deps.sh` | contrôle les paquets ; `--apply` nécessite root, ne met pas à niveau un Docker déjà présent |
| `setup-network.sh` | vérifie les bridges ; `--apply` crée seulement les bridges manquants et leur adresse ADMIN |
| `setup-opnsense.sh` | conserve la VM existante ; création sur machine neuve avec ISO vérifié et support de configuration attaché |
| `create-opnsense-config-disk.sh` | MBR + partition FAT16 de 63 Mio ; copie et relit `/conf/config.xml` sans montage root |
| `build-opnsense-config.py` | modèle public vers XML privé avec un nouveau mot de passe root local, jamais affiché |
| `reconstruct.sh` | préparation, création sur hôte neuf avec refus d'un hôte occupé, puis déploiement après l'étape console |
| `collect-opnsense-evidence.sh` | lecture PF et capture bornée de deux flux ; à lancer dans la VM après authentification |
| `check-publication.py` | audit local des chemins et secrets, Gitleaks sur les sources publiables et l'historique |
| `prepare-volumes.py` | prépare seulement les volumes Grafana et Prometheus choisis dans `.env` |
| `reload-prometheus.sh` | valide puis recharge Prometheus par HUP, sans redémarrage |
| `grafana-access.py` | démarrage, état et arrêt du seul relais utilisateur Grafana |
| `install-grafana-user-service.py` | active l'autostart de ce relais dans le gestionnaire systemd utilisateur |
| `backup.sh`, `restore-data.py` | sauvegardes et restauration dans des volumes neufs ; procédure vérifiée avec les vraies données |

Les chemins des scripts sont calculés depuis leur emplacement, pas depuis le dossier courant. Les nouveaux fichiers sensibles utilisent un masque 077. `prepare-public-configs.py` règle uniquement la lisibilité des configurations publiques Prometheus/Grafana pour leurs utilisateurs non root ; il ne touche pas aux secrets. Une clé privée existante en mode 600 est conservée, même si seul son propriétaire peut la lire. L'authentification effective est contrôlée par le test SSH.

Le générateur FAT est idempotent : il conserve un support identique et refuse d'écraser un support différent. L'ancien `runtime/opnsense-config.img` n'a pas été modifié. Les tests de format ont utilisé un XML de fixture, jamais présenté comme la configuration du pare-feu actif.

## Limites de l'automatisation

La création de la VM et l'attachement du support sont préparés. Le passage par l'importeur et l'installateur OPNsense reste une étape opérateur, non validée sur une nouvelle VM. Il n'y a pas de preuve d'installation entièrement sans interaction.

L'ACL ciblée a permis la lecture du XML réel. L'auditeur traite maintenant les règles MVC et les booléens `0/1`, en plus du format historique. Neuf règles sont relevées : sept actives, deux autorisations générales désactivées et deux doublons parmi les règles actives. Aucun changement de règle n'a été appliqué. Le XML date du 5 novembre ; la console graphique affiche OPNsense 26.7 et les bonnes interfaces, mais demande une authentification. La console série ne fournit pas de sortie exploitable et a été détachée sans forcer une session. Voir [l'audit OPNsense](opnsense.md).

Le test de clone a mis en évidence et corrigé deux vrais défauts : le répertoire SSH ignoré par Git n'était pas créé avant `known_hosts`, et la comparaison de clés dépendait de l'absence de commentaire dans la sortie de `ssh-keygen -y`. Deux clones indépendants déplacés dans des chemins avec espaces passent maintenant la préparation répétée, les vérifications Compose/YAML et la création/relecture du support FAT. Leurs secrets sont distincts et ne proviennent pas du serveur actuel. Ce contrôle n'a démarré aucune infrastructure.

Le déploiement Docker complet a été exécuté après autorisation : sauvegardes cohérentes vérifiées, snapshots des neuf conteneurs, constructions séquentielles, recréation et tests sur les trois réseaux réels. Les douze règles Prometheus sont chargées. Le contrôle final valide aussi l’arrêt et le redémarrage de client2, ainsi que la persistance des vraies données. Les configurations de secours sont figées dans le dossier privé de cette intervention.
