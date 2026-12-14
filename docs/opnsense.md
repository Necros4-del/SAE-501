# OPNsense : configuration, règles et preuves

Le 14 décembre 2026, une ACL de lecture sur le seul `configs/opnsense/config.xml` a permis son audit. Aucun fichier privé n'a été publié ni lu depuis l'ancien disque d'import pour contourner ses droits. Le relevé expurgé est dans `local/opnsense-audit-mvc.json`. Le fichier source date du **5 novembre 2026** : il constitue une sauvegarde locale, pas une preuve de l'état PF actuel.

La capture réelle de l'écran libvirt, conservée dans `local/opnsense-console-audit.ppm`, montre OPNsense **26.7**, WAN sur vtnet0, USERS sur vtnet1, SERVERS sur vtnet2 et ADMIN sur vtnet3, avec les passerelles attendues. La console graphique est à l'invite `login:`. La console série attachée avec `--safe` ne fournit pas de sortie ; elle a été détachée sans prendre une session occupée. Aucun identifiant n'a été essayé.

## Règles du XML examiné

Les règles sont dans `OPNsense/Firewall/Filter/rules/rule`. L'ancienne section `filter` est vide ; lire seulement `filter/rule` aurait donné un résultat trompeur. `lan` désigne ADMIN, `opt1` USERS et `opt2` SERVERS.

| Séquence | Entrée | Source → destination | Protocole/port | État |
|---|---|---|---|---|
| 1 | ADMIN | ADMIN → any | IPv4, tous | désactivée |
| 11 | ADMIN | ADMIN → any | IPv6, tous | désactivée |
| 111 | ADMIN | ADMIN → pare-feu `(self)` | TCP HTTPS | active |
| 211 | USERS | USERS → pare-feu `(self)` | ICMP IPv4 | active |
| 311 | USERS | USERS → 10.10.20.10 | TCP/UDP DNS | active |
| 411 | USERS | USERS → 10.10.20.20 | TCP HTTP | active |
| 611 | USERS | USERS → 10.10.20.20 | TCP HTTP | active, doublon de 411 |
| 711 | USERS | USERS → 10.10.20.10 | TCP/UDP DNS | active, doublon de 311 |
| 811 | ADMIN | ADMIN → 10.10.20.30 | TCP SSH | active |

Ces règles actives sont entrantes et `quick`. Aucune ne permet USERS vers SSH ou Grafana. Les doublons sont conservés pour ne pas modifier un pare-feu fonctionnel. Le NAT sortant est automatique. L'absence de désactivation de la journalisation du refus par défaut est cohérente avec les valeurs par défaut ; elle ne prouve pas qu'un paquet a été journalisé.

OPNsense ajoute des règles automatiques, dont le refus par défaut et la protection d'accès administrateur. Le moteur conserve aussi les états des connexions. Il faut donc lire les règles compilées, leurs ancres et les journaux avant de valider la politique effective. Voir [le fonctionnement des règles](https://docs.opnsense.org/manual/firewall.html) et [Live View](https://docs.opnsense.org/manual/logging_firewall.html).

## Collecte à terminer dans une console authentifiée

Cette étape reste à effectuer par une personne disposant des identifiants OPNsense. Il n'est pas nécessaire d'activer SSH, de réinitialiser un mot de passe ou de modifier une règle.

1. Se connecter dans la console graphique de la VM puis ouvrir le shell (option 8 du menu si présent).
2. Exécuter ces lectures et conserver leurs sorties privées :

```sh
date -u
opnsense-version -a
pfctl -s info
pfctl -vvsr
pfctl -a '*' -sr
```

3. Vérifier PF activé, la règle de base `block ... log`, les exceptions automatiques et l'absence de `pass` général pour USERS. Un `block` non `quick` peut être suivi de permissions plus précises ; sa présence seule ne suffit pas.
4. Ouvrir **Firewall → Log Files → Live View**, filtrer source `10.10.10.10`, action `block`. Dans le terminal du projet, lancer :

```bash
python3 tests/probe-opnsense.py
```

5. Exporter les deux lignes correspondant à SSH vers `10.10.20.30:22` et Grafana vers `10.10.30.21:3000`. Relever heure/fuseau, interface, action, adresses, ports et identifiant de règle. Comparer à l'info de règle et au relevé PF réalisé au même moment. Conserver les preuves dans `local/opnsense-evidence/`, hors Git, puis renseigner le rapport.

Si le script est transféré dans la VM par un moyen déjà autorisé, `sh collect-opnsense-evidence.sh` réalise les relevés PF et une capture `pflog0` de 30 secondes limitée à ces deux flux. Lancer les sondes pendant cette fenêtre. Il collecte aussi les lignes récentes de `filterlog` si elles existent. Ce script n'a pas été exécuté dans la VM lors de cette reprise ; il ne recharge pas le pare-feu et ne vide aucun état ni journal.

Pour obtenir un export actuel du XML, utiliser la sauvegarde de configuration dans l'interface OPNsense, la conserver localement en mode 600 puis lancer l'auditeur avec `--config` et un nouveau `--output`. Ne pas remplacer ni publier le XML privé existant. Ne pas considérer les seuls timeouts comme une attribution de blocage à une règle.

## Support privé et modèle public

`configs/opnsense/config.template.xml` reprend uniquement les paramètres nécessaires au laboratoire et les neuf règles du XML examiné. Il omet certificats, clés, API, OTP et informations de compte personnel. Le mot de passe root est un marqueur remplacé localement par `build-opnsense-config.py`. La nouvelle configuration et son secret restent sous `local/opnsense/`, en mode 600. L'installation doit générer son propre certificat HTTPS. Ce modèle est validé syntaxiquement ; son import et son amorçage ne sont pas encore validés sur une nouvelle VM.

L'ancien `runtime/opnsense-config.img`, auparavant en mode 644, a été revérifié : il est maintenant en **mode 600, propriétaire root**. Son contenu n'a pas été lu pour contourner les permissions du XML. L'ACL XML de lecture est en place ; aucune permission générale supplémentaire n'est nécessaire pour l'audit du fichier. La collecte PF et des journaux nécessite seulement une session administrateur OPNsense authentifiée.
