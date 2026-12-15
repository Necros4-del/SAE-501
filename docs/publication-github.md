# Publication GitHub et vérification de la CI

Le dépôt du binôme est [Necros4-del/SAE-501](https://github.com/Necros4-del/SAE-501). GitHub remplace le projet de publication GitLab. Le commit initial GitHub `1378ea2`, qui contenait uniquement le titre du README, est fusionné avec l'historique local. La documentation technique finale est conservée lors de cette fusion. Aucun historique n'est réécrit et aucun push forcé n'est utilisé.

## Accès dédié au dépôt

La clé ED25519 nommée `SSHSAE501` dans les Deploy keys est une clé neuve dédiée à ce seul dépôt. Sa partie privée reste dans le répertoire SSH privé de drash62, **hors du dossier Git**, avec le mode 600 dans un répertoire 700. Elle n'est ni copiée dans Git ni fournie à GitHub Actions. L'empreinte dérivée de la clé privée a été comparée à celle fournie par le binôme :

```text
SHA256:Hq+3NwT8fv8gFQ1zvKm51tikWjaqRLexcLLrmx2svqM
```

GitHub a confirmé l'authentification pour `Necros4-del/SAE-501`. La lecture des références et du commit initial distant a réussi. Le serveur GitHub est vérifié avec une entrée `known_hosts` dédiée obtenue depuis [ses métadonnées officielles](https://api.github.com/meta) et comparée aux [empreintes publiées](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints).

`origin` et `core.sshCommand` sont configurés **localement dans ce dépôt**. La commande SSH choisit uniquement cette clé, désactive l'agent et utilise la vérification stricte de l'hôte. Les autres projets et la configuration Git globale ne sont pas modifiés. Les autres membres utilisent leurs propres accès GitHub ; ne pas leur distribuer cette clé privée.

## Audit avant chaque publication

```bash
python3 scripts/fetch-gitleaks.py
python3 scripts/check-publication.py
git -c safe.directory="$PWD" status --short
git -c safe.directory="$PWD" log --all --format='%h %an <%ae> %s'
```

Gitleaks 8.30.1 est téléchargé dans `local/tools/gitleaks/` avec une empreinte SHA-256 d'archive fixée. Un binaire existant différent n'est pas écrasé. Le contrôle complémentaire du projet recherche les chemins sensibles et les secrets connus dans les objets de toutes les références Git et des reflogs. Gitleaks examine l'historique complet et les fichiers suivis/non ignorés. Les rapports restent dans `local/publication-audit/`, avec les valeurs sensibles masquées.

Les audits précédant cette publication ne détectent aucun secret connu. Les clés SSH, `.env`, XML privés, sauvegardes, supports d'import et captures restent ignorés. Le modèle OPNsense public contient un marqueur remplacé uniquement dans la configuration privée générée localement. Aucun scanner ne garantit la détection de tous les secrets possibles : relire aussi les configurations avant un ajout. Ne pas afficher un rendu Compose complet contenant les variables.

## Mise à jour du dépôt distant

L'accès en écriture est vérifié par une simulation de push, puis par le push réel et la comparaison des références distantes. La branche `main` doit contenir la version finalisée, tout en gardant les ancêtres locaux et le commit initial distant. La branche locale `finalisation-sae501-20261214` conserve le travail de reprise.

Pour une publication suivante, après un vrai commit et un nouvel audit :

```bash
git -c safe.directory="$PWD" fetch origin
git -c safe.directory="$PWD" push --dry-run origin HEAD:main
git -c safe.directory="$PWD" push origin HEAD:main
git -c safe.directory="$PWD" ls-remote origin refs/heads/main
```

Si le distant a avancé, intégrer ses nouveaux commits et examiner les éventuels conflits avant de réessayer. Ne pas utiliser `--force`. Les commits Codex sont identifiés comme assistance et ne remplacent pas une contribution réelle du second étudiant. Le commit initial GitHub est préservé avec son auteur d'origine ; il ne suffit pas à lui seul à établir la participation pédagogique des deux personnes.

## GitHub Actions

Le workflow `.github/workflows/checks.yml` s'exécute sur les pushes vers `main` et la branche de finalisation, sur les pull requests et sur déclenchement manuel. Il utilise un runner GitHub, une image Python 3.13 fixée par empreinte et `actions/checkout` fixé au commit de la version 7.0.1. Git est installé avant checkout pour éviter son mode de téléchargement sans historique. `fetch-depth: 0` récupère l'historique ; les identifiants de checkout ne sont pas conservés.

Le job effectue dans l'ordre : installation des outils publics, récupération du dépôt, installation de PyYAML 6.0.3, `--prepare-fresh`, contrôle YAML et invariants, trois tests hors infrastructure, téléchargement vérifié de Gitleaks, audit des sources et de l'historique. Il dispose seulement de `contents: read`. Il ne lance pas Docker Compose et n'a aucun accès au serveur SAE, à ses volumes, à libvirt, à Tailscale ni à la clé de déploiement.

L'ancien `.gitlab-ci.yml` reste un modèle historique ; GitHub ne l'exécute pas. Le script de sauvegarde des sources inclut maintenant `.github/`.

Le workflow est contrôlé localement avec **Actionlint 1.7.12** et les commandes de test sont vérifiées dans un clone neuf. Ces contrôles ne remplacent pas le résultat du runner distant. Pour la vérification réelle, ouvrir [l'onglet Actions](https://github.com/Necros4-del/SAE-501/actions), choisir le workflow « SAE501 - Sources et secrets », vérifier le SHA du commit, le résultat de chaque étape et la conclusion finale.

Le binôme a ensuite confirmé le succès réel du workflow sur **main/e3cd823 en 31 secondes**. Cette validation vient de sa consultation de GitHub, et non d'une lecture API par l'agent. Le [relevé de confirmation](preuves/2026-12-15/github-actions.json) conserve cette origine sans inventer d'identifiant d'exécution ou de journaux. Les nouveaux commits ne sont pas assimilés à cette exécution passée. La clé SSH permet les opérations Git, pas la consultation de l'API Actions d'un dépôt privé. Aucun jeton personnel n'est nécessaire pour la publication, et aucun n'est ajouté au workflow ou au dépôt. La syntaxe et les paramètres sont décrits dans [la documentation GitHub Actions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax).
