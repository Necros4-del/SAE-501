# Suivi du cahier des charges après application

État au 14 décembre 2026. Les contrôles sur les conteneurs actifs sont distingués des simulations et des points restant ouverts.

| Exigence | État réellement vérifié | Reste à faire |
|---|---|---|
| Cinq conteneurs et quatre rôles minimum | validé : neuf conteneurs, clients, DNS, Web, SSH, administration et supervision | — |
| Trois segments | validé : USERS, SERVERS et ADMIN ; plan IP conservé | — |
| Deux images personnalisées minimum | validé : cinq Dockerfiles, images construites puis déployées | — |
| Docker Compose | validé : déploiement exécuté, neuf conteneurs recréés | — |
| Volumes, variables, dépendances, redémarrage | validé : configuration appliquée, volumes d’origine réutilisés, persistance réelle contrôlée | — |
| Routage et refus par défaut | routage et flux testés ; XML lu : sept règles actives restrictives, deux autorisations générales désactivées | règles PF actives, exceptions automatiques et journalisation à confirmer depuis une session authentifiée |
| DNS, HTTP et administration SSH | validé : résolution, page SAE5.01, clé autorisée depuis ADMIN, refus root et mot de passe | — |
| Communications autorisées/interdites | validé : tests réseau et trois captures réelles après durcissement | attribuer les refus à une règle dans les logs OPNsense |
| Cinq mesures de sécurité justifiées et testées | validé : capacités, no-new-privileges, racines RO, quotas, SSH et segmentation testés ; au moins cinq mesures distinctes | exception élevée des sockets cAdvisor documentée, sans garantie d’isolation absolue |
| Conteneurs actifs/arrêtés, ressources, erreurs et journaux | validé : arrêt réel de client2, alerte, retour actif et résolution ; CPU/RAM des neuf ; 404 et logs vérifiés | rendu visuel du navigateur distant à contrôler avant soutenance |
| Sauvegarde/restauration et persistance | validé : archives cohérentes, sommes, SQLite, restauration des vraies bases et historique Prometheus ; contenu du tableau conservé | retour arrière intégral non déclenché, absence d’incident |
| Infrastructure depuis Git | modèle OPNsense public sans secrets ; deux clones indépendants, secrets neufs, chemins déplacés, supports FAT et Compose vérifiés | installation/import OPNsense et reconstruction complète sur autre hôte |
| Automatisation maximale | Docker appliqué ; préparation neuve et orchestration hôte ajoutées ; refus de reconstruction sur hôte occupé testé | installateur DVD encore interactif ; parcours complet de la nouvelle VM non exécuté |
| Publication du dépôt | GitHub choisi ; clé dédiée vérifiée, accès SSH au dépôt confirmé ; historique initial GitHub intégré sans réécriture ; workflow Actions et audit Gitleaks | exécution distante Actions à vérifier par le binôme dans son navigateur |
| Contribution des deux étudiants | un seul auteur étudiant identifié dans l’historique initial | vraie contribution et commit du second étudiant ; les commits Codex ne comptent pas |
| Documentation technique | fournie et mise à jour après application | — |
| Guide d’exploitation | fourni avec sauvegardes, restauration et secours réellement préparé | — |
| Rapport de tests | résultats réels, simulations et limites séparés | compléter les preuves OPNsense après accès autorisé |
| Démonstration vingt minutes | déroulé et preuves préparés | répétition et démonstration orale non effectuées |

Le distant est maintenant `git@github.com:Necros4-del/SAE-501.git`. Les quatre commits initiaux et le commit initial GitHub `1378ea2` sont conservés dans la fusion. Aucun dépôt externe sans rapport n'a été récupéré et aucune participation humaine n'a été fabriquée. Les réglages SSH/Git sont limités à ce dépôt ; aucune configuration Git globale du serveur n'a été modifiée.

## Autorisations ciblées pour OPNsense

L'ACL `user:drash62:r--` sur le seul XML privé est maintenant accordée et la lecture a réellement réussi. Aucun droit d'écriture ni changement récursif n'est nécessaire. L'ancien support d'import a aussi été revérifié en mode 600, propriétaire root. Son contenu n'a pas été lu par un autre chemin pour accéder au XML.

La configuration locale date du 5 novembre. L'examen des règles actives et de Live View nécessite une session administrateur OPNsense authentifiée, que la console ouverte demande encore. Les commandes précises sont dans [l'audit OPNsense](opnsense.md). Aucun mot de passe n'a été essayé ni publié. Aucun refus PF effectif n'est déclaré validé sans ces relevés.
