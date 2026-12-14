# Suivi du cahier des charges

État au 14 décembre 2026. « Préparé » ne signifie pas « appliqué ». Une exigence partielle reste à valider avant la soutenance.

| Exigence | État vérifié | Reste à faire |
|---|---|---|
| Au moins cinq conteneurs et quatre rôles | validé : neuf conteneurs, clients, DNS, Web, SSH, administration, supervision | — |
| Trois segments | validé : USERS, SERVERS, ADMIN et leurs bridges/macvlan | — |
| Deux images personnalisées minimum | validé : cinq Dockerfiles, rôles reconstruits et testés isolément | intégration de leurs nouvelles versions sur le labo actif |
| Docker Compose | validé : laboratoire existant et nouveau rendu contrôlé | appliquer la nouvelle configuration avec accord |
| Volumes, variables, dépendances, redémarrage | présents dans les sources ; volumes réels identifiés et conservés | vérifier après recréation ; essai réel de persistance |
| Routage et refus par défaut | passerelle et flux testés ; refus USERS observés | auditer règles actives, règles automatiques et refus par défaut OPNsense |
| DNS, HTTP et SSH | validé par les tests fournis et les contrôles exécutés | — |
| Communications autorisées/interdites | captures DNS/HTTP, SSH interdit et SSH ADMIN réellement produites | journal de refus OPNsense avec attribution à la règle |
| Cinq mesures de sécurité justifiées et testées | mesures réseau/SSH actives et profils Docker candidats testés, détaillés dans securite.md | confirmer le durcissement sur les neuf conteneurs actifs |
| Conteneurs actifs/arrêtés, ressources, erreurs, logs | neuf conteneurs et CPU/RAM observés ; erreur 404 retrouvée dans les logs ; scénarios d'absence simulés avec promtool | arrêt contrôlé réel, chargement des règles et vérification visuelle distante |
| Infrastructure depuis Git | dépôt local et clone contrôlés ; sources et secrets séparés | configuration OPNsense assainie et reconstruction complète sur autre hôte |
| Automatisation maximale | scripts corrigés et protections contre écrasement ; format de support testé | installation/import OPNsense de bout en bout ; étape installateur encore opérateur |
| Participation des deux étudiants | historique initial : un seul auteur étudiant identifié | vraie contribution et commit du second membre ; aucun auteur fictif à utiliser |
| Documentation technique | fournie dans docs/architecture.md et docs/automatisation.md | relire après toute modification appliquée |
| Guide d'exploitation | fourni avec sauvegarde/restauration et retour arrière | valider la restauration des vraies données |
| Rapport de tests | fourni avec distinction tests réels/simulation/non effectués | compléter les points restant ouverts |
| Démonstration environ vingt minutes | déroulé préparé | répétition et démonstration effective |

Un distant Git n'est pas obligatoire pour constater le dépôt local, mais il faudra choisir avec le binôme comment partager les sources. Aucun dépôt externe n'a été récupéré et aucune participation humaine n'a été fabriquée.

Les sources de cette reprise sont enregistrées dans une branche locale de finalisation. Le commit d’assistance est attribué explicitement à Codex ; il ne constitue pas une contribution du second étudiant. L’historique étudiant initial est conservé.
