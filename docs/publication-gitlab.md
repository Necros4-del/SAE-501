# Préparer la publication sur le GitLab du binôme

**Document historique, remplacé par [la procédure GitHub](publication-github.md).** Le binôme a finalement choisi GitHub. Les indications « aucun distant » et « aucun envoi » ci-dessous décrivent l'état avant ce choix ; elles ne constituent pas l'état courant. Le modèle `.gitlab-ci.yml` est conservé, mais la CI utilisée est GitHub Actions.

Le dépôt local initial avait quatre commits sur `main`, tous du même étudiant. Cette branche est conservée. La branche de finalisation est `finalisation-sae501-20261214`. Aucun distant n'est configuré et aucun envoi n'a été effectué. L'URL du GitLab du binôme reste à fournir ; ne pas utiliser un dépôt tiers portant le même nom.

## Contrôle des secrets

```bash
python3 scripts/check-publication.py
git -c safe.directory="$PWD" status --short
git -c safe.directory="$PWD" log --all --format='%h %an <%ae> %s'
```

Le premier contrôle analyse les chemins sensibles et les motifs connus dans les fichiers suivis/non ignorés ainsi que les objets Git de toutes les références et des reflogs. Gitleaks **8.30.1** examine ensuite l'historique complet des références et une copie des seuls fichiers publiables. Ses sorties sont entièrement masquées ; les rapports privés sont sous `local/publication-audit/`. Les clés, `.env`, XML privés, sauvegardes, supports d'import et captures restent ignorés. Les variables locales ne doivent pas être montrées dans un rendu Compose complet.

Le dossier partagé appartient à necros4 : `-c safe.directory="$PWD"` accorde la confiance Git à ce seul dossier pour la commande, sans modifier la configuration globale. Ce paramètre est facultatif dans un clone appartenant à votre propre compte.

Gitleaks a été téléchargé dans `local/tools/gitleaks/` depuis [sa version officielle](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1), avec vérification SHA-256 de l'archive à partir du manifeste de cette version. Il n'a pas été installé globalement. Sur un autre poste, installer cette version dans PATH ou au même emplacement local. Le script refuse de valider la publication si l'outil manque.

Résultat réellement obtenu : **zéro détection dans l'historique, zéro dans les sources publiables**, et aucun chemin privé suivi. Il s'agit d'une recherche par motifs et d'une revue des fichiers de configuration ; elle ne garantit pas la détection de tout secret imaginable. Aucun historique n'a été réécrit. Refaire le contrôle après toute nouvelle contribution, avant le premier push.

Le modèle OPNsense public est limité aux interfaces et règles de laboratoire ; le marqueur de mot de passe est remplacé seulement dans `local/`. Ne jamais ajouter le XML privé, même à un dépôt GitLab privé. Si un vrai secret est détecté plus tard, ne pas se contenter de supprimer sa dernière version : révoquer/renouveler le secret et décider avec le binôme d'un nettoyage de l'historique avant publication.

## Envoi à réaliser par le binôme

1. Créer sur votre GitLab un projet vide, privé, sans README ni commit initial. Ajouter les deux étudiants avec leurs comptes personnels.
2. Vérifier l'URL SSH dans ce projet et configurer le distant, sans jeton dans l'URL :

```bash
git -c safe.directory="$PWD" remote add origin git@VOTRE_GITLAB:VOTRE_GROUPE/sae501.git
git -c safe.directory="$PWD" push --dry-run origin main finalisation-sae501-20261214
git -c safe.directory="$PWD" push -u origin main finalisation-sae501-20261214
```

3. Créer une merge request de `finalisation-sae501-20261214` vers `main`, vérifier la CI puis fusionner après revue du binôme. Ne pas forcer l'envoi si le dépôt contient déjà des commits : examiner d'abord son historique. Les commandes ci-dessus ne sont pas exécutées automatiquement par les scripts.
4. Le second étudiant doit effectuer une **contribution réelle**, relue et testée, puis la committer sous sa propre identité. Exemple utile : compléter les vrais relevés PF et les journaux OPNsense après leur collecte. Les commits `Codex <codex@localhost>` décrivent une assistance ; ils ne prouvent pas la participation d'un second étudiant. Ne pas modifier artificiellement les auteurs existants.

## Vérifications GitLab CI

`.gitlab-ci.yml` prépare les clés et paramètres neufs, vérifie le YAML et les invariants de sécurité, recherche les secrets connus et lance les trois tests hors infrastructure. L'image Python est fixée par empreinte. `GIT_DEPTH: '0'` et `GIT_STRATEGY: clone` permettent une vérification d'historique sur un clone propre, selon [la documentation GitLab](https://docs.gitlab.com/ci/runners/configure_runners/).

Le runner doit pouvoir télécharger l'image et les dépendances publiques. Il n'a besoin d'aucun socket Docker, accès libvirt, secret du serveur ou conteneur privilégié. La CI ne déploie rien. Les commandes ont été exécutées localement ; le fichier YAML a été lu et contrôlé. **Aucune pipeline GitLab distante n'a encore été exécutée.** Le contrôle Gitleaks complet est une étape locale avant publication ; la CI conserve en complément l'audit par motifs du projet.
