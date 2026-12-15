# Bilan de clôture technique — 15 décembre 2026

Le laboratoire fonctionne avec son architecture OPNsense/KVM et ses neuf conteneurs sur trois macvlan. Les services actifs, leurs données et les autres services de Drash n'ont pas été modifiés pendant cette dernière vérification. Nous avons conservé les essais du 14 décembre et complété seulement les contrôles qui manquaient.

## Exigences vérifiées et preuves disponibles

Les vingt tests fonctionnels, les limites et protections des neuf conteneurs, l'authentification SSH, les captures DNS/HTTP et SSH, la persistance réelle et l'arrêt/redémarrage de client2 disposent de rapports conservés. Le [dossier de preuves](preuves/2026-12-15/README.md) réunit les fichiers revus et leurs empreintes ; les sources originales et les rapports intermédiaires restent dans le dossier privé du serveur.

Le 15 décembre, les neuf expressions du tableau de bord ont été interrogées dans Prometheus : neuf séries CPU, neuf séries mémoire, neuf états à 1, neuf conteneurs actifs et zéro absent. Les métriques de collecte et de configuration sont valides ; il n'y a pas d'échec d'évaluation. Les douze règles sont chargées, les deux alertes sont saines et inactives. L'essai d'alerte sur client2 du 14 décembre reste la preuve de déclenchement réel ; il n'a pas été recommencé.

Le navigateur disponible a réellement affiché la page de connexion Grafana. Les identifiants d'initialisation ont été refusés par la base existante. Aucune capture du tableau authentifié n'a donc été produite et aucune réinitialisation n'a été appliquée. La [procédure sécurisée](grafana-recuperation.md) préserve le volume existant et commence par une sauvegarde cohérente vérifiée.

GitHub Actions a réussi sur `main`, commit `e3cd823`, en **31 secondes**, selon la validation communiquée par le binôme dans l'interface GitHub. Le workflow, son historique et l'origine de cette preuve sont documentés. Les nouveaux commits de documentation ne sont pas assimilés à cette exécution précise.

Un clone neuf a été récupéré directement depuis GitHub sur le commit `e3cd823`. La préparation neuve, la génération des secrets locaux, le support FAT et sa relecture, Compose, les contrôles statiques, les trois tests hors infrastructure, la compilation de 29 scripts Python et la syntaxe de 17 scripts shell passent. Deux modèles systemd ont été corrigés pour les chemins avec espaces, puis vérifiés avec `systemd-analyze verify` dans le clone. Les unités actives n'ont pas été réinstallées.

## Limites techniques encore réelles

Le XML OPNsense autorisé est audité, mais date du 5 novembre. Les règles PF actives, les exceptions automatiques et les journaux de blocage n'ont pas été accessibles sans authentification. La console graphique montre les bonnes interfaces et une invite de connexion. Il serait incorrect de valider le refus par défaut sur les seuls timeouts et le XML local.

La création des bridges et de la VM, les secrets neufs, le support d'import et le déploiement Docker sont scriptés. L'importeur peut recevoir le nom explicite du support. L'installateur DVD conserve une étape interactive ; son parcours complet et l'amorçage du modèle n'ont pas été exécutés sur un autre hôte. Aucun second laboratoire n'a été lancé sur drashserver. La [procédure de reconstruction](reconstruction.md) précise les étapes et les résultats à conserver.

Les sockets du collecteur cAdvisor actif gardent un risque d'accès aux API de démons, même montés en lecture seule. La variante sans sockets a été testée, mais perd les noms Docker et exige une correspondance renouvelée à la recréation. Le profil actif reste conservé pour cette clôture.

## Seules opérations humaines indispensables

1. **Grafana :** se connecter avec le compte actuel. Si son mot de passe est perdu, appliquer la procédure préparée après sauvegarde, puis réaliser les captures du tableau de bord. Aucun changement de données ou de conteneur n'a été effectué pour cette récupération pendant l'intervention.
2. **OPNsense :** faire ouvrir la console graphique privée par Drash, s'authentifier, ouvrir le shell et exécuter les lectures PF et journaux décrites dans [la procédure OPNsense](opnsense.md). La version actuelle de Drash Console ne contient pas de vue VNC intégrée et sa console série ne fournit pas de sortie exploitable ; ces limites ne sont pas masquées par un nouveau service.
3. **Reconstruction complète :** exécuter le parcours préparé sur un autre hôte KVM/libvirt, terminer l'installateur DVD et conserver le rapport des services et du pare-feu de cette installation. La préparation depuis Git est validée ; l'installation complète ne l'est pas encore.

La participation pédagogique du second étudiant et la répétition de la soutenance restent des actions personnelles du binôme. Les auteurs Git existants et les commits Codex sont conservés tels quels. Le [scénario de vingt minutes](demonstration.md) fournit les commandes dans leur ordre d'exécution et distingue les démonstrations en direct des rapports déjà obtenus.
