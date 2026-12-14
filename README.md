# SAE5.01 — Mini-laboratoire réseau et cybersécurité

Le laboratoire de BUT3 R&T utilise OPNsense dans une VM KVM et neuf conteneurs Docker Compose. Les réseaux macvlan USERS, SERVERS et ADMIN conservent le plan IP initial. Les autres services de drashserver sont hors du périmètre.

## État de la reprise du 14 décembre 2026

Les neuf conteneurs ont été recréés avec la configuration durcie après sauvegarde et vérification des vraies données. Les tests fonctionnels, les limites dans le noyau, la persistance et l’arrêt/redémarrage contrôlé de client2 passent. OPNsense reste actif et inchangé. Le rapport final détaille les preuves et les limites.

Grafana est accessible sur **http://100.125.77.27:3300/** par un relais utilisateur réservé à Tailscale. La page de connexion et la santé de la base ont été vérifiées depuis l'hôte. Le test dans le navigateur distant reste à faire. La console DrashSERVER n'a pas été modifiée.

```bash
./deploy.sh --check
python3 tests/run-tests.py
python3 scripts/grafana-access.py status
```

Le XML privé OPNsense est désormais lisible avec une ACL ciblée. Son audit relève neuf règles MVC, dont sept actives, sans autorisation générale active. Le fichier date du 5 novembre : les règles compilées et les journaux de la VM restent à vérifier dans une console authentifiée. L'installation complète sur un autre hôte n'est pas encore validée.

La préparation depuis **deux vrais clones indépendants** a réussi : secrets distincts, clés neuves, volumes nommés standards, idempotence, chemins déplacés avec espaces et relecture exacte du XML sur FAT. Aucune VM ni aucun volume supplémentaire n'a été créé. Sur un nouveau clone, utiliser `./deploy.sh --prepare-fresh` ; sur le laboratoire actuel, conserver `--prepare`.

Les sources finalisées sont dans la branche locale `finalisation-sae501-20261214`. La branche `main` initiale est conservée. Le commit d’assistance Codex ne vaut pas contribution du second étudiant.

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
- [Préparation de la publication GitLab](docs/publication-gitlab.md)

## Préparation et application

`./deploy.sh --prepare` crée `.env`, conserve les volumes et l'identité SSH existants et ne remplace pas les clés privées. Les clés et mots de passe restent hors Git. Ne pas afficher `docker compose config` sans `--quiet` : son rendu peut contenir le mot de passe local Grafana.

Sur le laboratoire actif, **ne lancer la commande suivante qu'après validation d'une interruption** :

```bash
./deploy.sh --apply --allow-recreate
```

Aucun script ne redémarre globalement Docker, ne fait de `prune`, ni ne supprime de volume existant. Les scripts de test nettoient seulement les conteneurs temporaires qu'ils ont eux-mêmes créés.
