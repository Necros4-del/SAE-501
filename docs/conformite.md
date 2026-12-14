# Suivi du cahier des charges après application

État au 14 décembre 2026. Les contrôles sur les conteneurs actifs sont distingués des simulations et des points restant ouverts.

| Exigence | État réellement vérifié | Reste à faire |
|---|---|---|
| Cinq conteneurs et quatre rôles minimum | validé : neuf conteneurs, clients, DNS, Web, SSH, administration et supervision | — |
| Trois segments | validé : USERS, SERVERS et ADMIN ; plan IP conservé | — |
| Deux images personnalisées minimum | validé : cinq Dockerfiles, images construites puis déployées | — |
| Docker Compose | validé : déploiement exécuté, neuf conteneurs recréés | — |
| Volumes, variables, dépendances, redémarrage | validé : configuration appliquée, volumes d’origine réutilisés, persistance réelle contrôlée | — |
| Routage et refus par défaut | routage et flux testés ; SSH/Grafana USERS et relais refusés | règle globale de refus par défaut et règles automatiques OPNsense à vérifier |
| DNS, HTTP et administration SSH | validé : résolution, page SAE5.01, clé autorisée depuis ADMIN, refus root et mot de passe | — |
| Communications autorisées/interdites | validé : tests réseau et trois captures réelles après durcissement | attribuer les refus à une règle dans les logs OPNsense |
| Cinq mesures de sécurité justifiées et testées | validé : capacités, no-new-privileges, racines RO, quotas, SSH et segmentation testés ; au moins cinq mesures distinctes | exception élevée des sockets cAdvisor documentée, sans garantie d’isolation absolue |
| Conteneurs actifs/arrêtés, ressources, erreurs et journaux | validé : arrêt réel de client2, alerte, retour actif et résolution ; CPU/RAM des neuf ; 404 et logs vérifiés | rendu visuel du navigateur distant à contrôler avant soutenance |
| Sauvegarde/restauration et persistance | validé : archives cohérentes, sommes, SQLite, restauration des vraies bases et historique Prometheus ; contenu du tableau conservé | retour arrière intégral non déclenché, absence d’incident |
| Infrastructure depuis Git | dépôt local, branche de finalisation et copie Git contrôlée | configuration OPNsense assainie et reconstruction complète sur autre hôte |
| Automatisation maximale | Docker appliqué par script ; clés et volumes conservés ; support partitionné testé | import/installateur OPNsense non validé, étape installateur encore opérateur |
| Contribution des deux étudiants | un seul auteur étudiant identifié dans l’historique initial | vraie contribution et commit du second étudiant ; les commits Codex ne comptent pas |
| Documentation technique | fournie et mise à jour après application | — |
| Guide d’exploitation | fourni avec sauvegardes, restauration et secours réellement préparé | — |
| Rapport de tests | résultats réels, simulations et limites séparés | compléter les preuves OPNsense après accès autorisé |
| Démonstration vingt minutes | déroulé et preuves préparés | répétition et démonstration orale non effectuées |

Le dépôt n’a pas de distant configuré. La branche initiale `main` est conservée. Aucun dépôt externe sans rapport n’a été récupéré et aucune participation humaine n’a été fabriquée.

## Autorisations ciblées pour OPNsense

Le projet est accessible, mais `configs/opnsense/config.xml` appartient à necros4 et reste en mode 600. Il faut seulement la lecture de ce fichier pour drash62, accordée par son propriétaire ou un administrateur dans un terminal habituel :

```bash
sudo setfacl -m u:drash62:r-- /home/necros4/sae501/configs/opnsense/config.xml
```

Aucun accès en écriture ni modification récursive de permissions n’est nécessaire. Le script `audit-opnsense.py` ne publie pas les identifiants, certificats ou clés. L’examen d’un XML local ne remplace pas la vérification des règles actives et de Live View.

L’ancien support d’import `runtime/opnsense-config.img` appartient à root et est en mode 644. Son contenu n’a pas été lu pour accéder indirectement au XML protégé. Son propriétaire peut le protéger avec la commande ciblée suivante, sans modifier la VM active :

```bash
sudo chmod 600 /home/necros4/sae501/runtime/opnsense-config.img
```
