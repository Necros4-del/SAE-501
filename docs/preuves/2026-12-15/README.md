# Dossier de preuves SAE5.01

Les fichiers réunis ici sont des résultats réellement obtenus, relus pour publication. `manifest.json` indique leur origine, leur taille et leur SHA-256. Les originaux et l'ensemble des rapports intermédiaires sont conservés dans le dossier privé `local/preuves-finales-20261215T102207Z/` sur le serveur. Les sauvegardes de bases, clés, cookies et XML privés restent exclus du dépôt.

| Preuve | Fichier | Ce qu'elle établit |
|---|---|---|
| Tests des services | [Rapport fonctionnel](tests/functional-20261214T145119Z.json) | vingt contrôles réussis le 14 décembre |
| Protections et ressources | [Rapport noyau/Docker](tests/runtime-security-20261214T141513Z.json) | limites et protections des neuf services |
| Persistance | [Rapport de persistance](tests/persistence-20261214T141015Z.json) | vraies données conservées après recréation |
| Conteneur arrêté | [Arrêt et retour](tests/stopped-20261214T134629Z.json), [récupération](tests/recovery-20261214T135001Z.json) | arrêt réel, alerte et redémarrage de client2 |
| Captures et erreur Web | [Rapport](tests/captures-20261214T134429Z.json) | captures réelles et 404 observé dans les logs |
| DNS puis HTTP | [PCAP, 18 paquets](reseau/20261214T134429Z-dns-http.pcap) | résolution puis échange HTTP |
| SSH interdit | [PCAP, 3 paquets](reseau/20261214T134429Z-ssh-interdit.pcap) | SYN USERS sans réponse ; aucune attribution PF à lui seul |
| SSH autorisé | [PCAP, 43 paquets](reseau/20261214T134429Z-ssh-admin.pcap) | échange ADMIN correspondant au test SSH réussi |
| Neuf panneaux et alertes | [Relevé Prometheus du 15 décembre](grafana/panneaux-metriques-alertes.json) | expressions valides, neuf séries CPU/RAM/états ; pas un contrôle du rendu authentifié |
| Accès graphique | [Page de connexion Grafana](captures/grafana-connexion.png) | vraie capture Chromium du 15 décembre, champs vides |
| VM OPNsense | [Console](captures/opnsense-console.png) | version/interfaces et invite de connexion ; pas un relevé PF |
| XML OPNsense | [Audit sans secrets](opnsense/audit-xml-sans-secrets.json) | sept règles actives dans la sauvegarde XML du 5 novembre |
| cAdvisor sans sockets | [Essai isolé](tests/cadvisor-sans-sockets.json) | présence, CPU et RAM des neuf cgroups, essai non déployé |
| Clone GitHub neuf | [Rapport](reproductibilite/clone-github.json) | préparation, FAT, syntaxe et tests hors infrastructure sur e3cd823 |
| GitHub Actions | [Confirmation du binôme](github-actions.json) | succès réel en 31 secondes sur main/e3cd823, confirmé dans GitHub par le binôme |

Les PCAP ont été relus sans émettre de trafic et conservent les nombres de paquets d'origine. Les fichiers d'arrêt, de persistance et de sécurité ne sont pas présentés comme de nouveaux essais du 15 décembre. Le succès CI est une confirmation du binôme ; aucun journal distant, identifiant d'exécution ou capture GitHub supplémentaire n'est inventé.

Les captures manquantes sont celles du tableau Grafana après authentification et des règles/journaux PF actifs après connexion OPNsense. Les deux images présentes ci-dessus ne les remplacent pas. Voir [le bilan de clôture](../../cloture-technique.md).
