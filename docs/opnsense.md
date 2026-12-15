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

### Ouvrir la bonne console depuis DrashSERVER

Dans **Drash Console**, le menu réellement disponible est **Terminal**, réservé à un compte administrateur de cette console. L'accès direct est le fragment `#terminal` de son URL habituelle. Il n'existe pas de page VM/VNC intégrée dans la version examinée ; aucune entrée de menu ne doit être inventée.

Depuis ce terminal, les lectures suivantes identifient la VM et sa console :

```bash
virsh -c qemu:///system domstate opnsense
virsh -c qemu:///system vncdisplay opnsense
```

Le résultat VNC réellement relevé est `127.0.0.1:0`, soit le port 5900 local au serveur. La console graphique est celle de cette VM et demande `login:`. **Drash doit l'ouvrir avec son outil privé KVM/libvirt/VNC déjà autorisé**, puis le binôme s'authentifie dans OPNsense et ouvre le shell, option 8 du menu si présent. Le navigateur seul de Drash Console ne peut pas ouvrir directement un socket VNC local. Aucun port VNC n'a été publié et aucun service de console n'a été ajouté.

L'autre commande est `virsh -c qemu:///system console opnsense --safe`, mais la liaison série de cette VM ne fournit actuellement aucune sortie exploitable. Si elle reste vide, quitter avec **Ctrl + ]** ; cette combinaison détache la console sans arrêter la VM. Ne pas forcer une session occupée ni changer la configuration série pour cette collecte.

### Lectures après authentification OPNsense

1. Une fois le shell ouvert dans la console graphique :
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

5. Exporter les deux lignes correspondant à SSH vers `10.10.20.30:22` et Grafana vers `10.10.30.21:3000`. Relever heure/fuseau, interface, action, adresses, ports et identifiant de règle. Comparer à l'info de règle et au relevé PF réalisé au même moment. Conserver les preuves dans le sous-dossier `opnsense/` du dossier privé de clôture, puis renseigner le rapport.

Si Live View n'est pas accessible depuis le navigateur, les lectures suivantes dans le shell OPNsense fournissent la capture journalisée et les lignes du journal. Lancer les sondes du projet pendant la capture ; l'interrompre avec Ctrl+C après trente secondes au maximum si six lignes n'arrivent pas.

```sh
tcpdump -n -e -tttt -c 6 -i pflog0 'src host 10.10.10.10 and tcp and ((dst host 10.10.20.30 and dst port 22) or (dst host 10.10.30.21 and dst port 3000))'
grep -hF '10.10.10.10' /var/log/filter/latest.log | tail -n 30
```

Ces commandes lisent PF, pflog et les journaux. Elles ne rechargent aucune règle et ne vident aucun état. Si le fichier `latest.log` n'existe pas, relever les fichiers présents avec `ls -l /var/log/filter/` puis lire le journal courant indiqué. Conserver les sorties et captures authentiques ; un log absent reste un résultat non validé, pas une preuve de refus par défaut.

Si le script est transféré dans la VM par un moyen déjà autorisé, `sh collect-opnsense-evidence.sh` réalise les relevés PF et une capture `pflog0` de 30 secondes limitée à ces deux flux. Lancer les sondes pendant cette fenêtre. Il collecte aussi les lignes récentes de `filterlog` si elles existent. Ce script n'a pas été exécuté dans la VM lors de cette reprise ; il ne recharge pas le pare-feu et ne vide aucun état ni journal.

Pour obtenir un export actuel du XML, utiliser la sauvegarde de configuration dans l'interface OPNsense, la conserver localement en mode 600 puis lancer l'auditeur avec `--config` et un nouveau `--output`. Ne pas remplacer ni publier le XML privé existant. Ne pas considérer les seuls timeouts comme une attribution de blocage à une règle.

## Support privé et modèle public

`configs/opnsense/config.template.xml` reprend uniquement les paramètres nécessaires au laboratoire et les neuf règles du XML examiné. Il omet certificats, clés, API, OTP et informations de compte personnel. Le mot de passe root est un marqueur remplacé localement par `build-opnsense-config.py`. La nouvelle configuration et son secret restent sous `local/opnsense/`, en mode 600. L'installation doit générer son propre certificat HTTPS. Ce modèle est validé syntaxiquement ; son import et son amorçage ne sont pas encore validés sur une nouvelle VM.

L'ancien `runtime/opnsense-config.img`, auparavant en mode 644, a été revérifié : il est maintenant en **mode 600, propriétaire root**. Son contenu n'a pas été lu pour contourner les permissions du XML. L'ACL XML de lecture est en place ; aucune permission générale supplémentaire n'est nécessaire pour l'audit du fichier. La collecte PF et des journaux nécessite seulement une session administrateur OPNsense authentifiée.
