# SAE5.01 — Mini-laboratoire réseau et cybersécurité

Le laboratoire de BUT3 R&T utilise OPNsense dans une VM KVM et neuf conteneurs Docker Compose. Les réseaux macvlan USERS, SERVERS et ADMIN conservent le plan IP initial. Les autres services de drashserver sont hors du périmètre.

## État de la reprise du 14 décembre 2026

Les neuf conteneurs et OPNsense fonctionnent. Les sources ont été corrigées et les profils Docker ont été essayés dans des conteneurs temporaires, un rôle à la fois. La nouvelle configuration Compose n'a pas encore remplacé les conteneurs actifs : cette opération demande une validation, car elle interrompt brièvement le laboratoire.

Grafana est accessible sur **http://100.125.77.27:3300/** par un relais utilisateur réservé à Tailscale. La page de connexion et la santé de la base ont été vérifiées depuis l'hôte. Le test dans le navigateur distant reste à faire. La console DrashSERVER n'a pas été modifiée.

```bash
./deploy.sh --check
python3 tests/run-tests.py
python3 scripts/grafana-access.py status
```

La configuration privée OPNsense est encore protégée contre la lecture par `drash62`. L'installation et l'import complets n'ont donc pas été validés depuis Git. Il ne faut pas présenter la reconstruction complète comme réussie.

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

## Préparation et application

`./deploy.sh --prepare` crée `.env`, conserve les volumes et l'identité SSH existants et ne remplace pas les clés privées. Les clés et mots de passe restent hors Git. Ne pas afficher `docker compose config` sans `--quiet` : son rendu peut contenir le mot de passe local Grafana.

Sur le laboratoire actif, **ne lancer la commande suivante qu'après validation d'une interruption** :

```bash
./deploy.sh --apply --allow-recreate
```

Aucun script ne redémarre globalement Docker, ne fait de `prune`, ni ne supprime de volume existant. Les scripts de test nettoient seulement les conteneurs temporaires qu'ils ont eux-mêmes créés.
