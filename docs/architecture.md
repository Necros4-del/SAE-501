# Architecture technique

Le pare-feu OPNsense est la passerelle entre les trois segments. Sa première carte est reliée au réseau NAT libvirt `default`. Les trois suivantes utilisent les bridges Linux sans carte physique `br-users`, `br-servers` et `br-admin`. Les conteneurs sont raccordés à ces bridges par macvlan.

| Segment | Réseau | Passerelle OPNsense | Conteneurs |
|---|---|---|---|
| USERS | 10.10.10.0/24 | 10.10.10.1 | client1 .10, client2 .11 |
| SERVERS | 10.10.20.0/24 | 10.10.20.1 | dns .10, web .20, ssh .30 |
| ADMIN | 10.10.30.0/24 | 10.10.30.1 | admin .10, prometheus .20, grafana .21, cadvisor .22 |

Le relevé libvirt confirme les MAC suivantes, dans cet ordre :

| Interface | Réseau | MAC |
|---|---|---|
| WAN / vtnet0 attendu | default | 52:54:00:ff:18:6d |
| USERS / vtnet1 attendu | br-users | 52:54:00:58:aa:2d |
| SERVERS / vtnet2 attendu | br-servers | 52:54:00:00:53:04 |
| ADMIN / vtnet3 attendu | br-admin | 52:54:00:d4:b9:fc |

L'ordre `vtnet` est confirmé par le XML privé et par l'écran de console de la VM : `lan` correspond à ADMIN, `opt1` à USERS et `opt2` à SERVERS. La VM active utilise deux vCPU, 3 Gio de RAM et le disque `/var/lib/libvirt/images/opnsense/opnsense.qcow2`. Elle est persistante et son autostart est activé.

## Services et communications

`dnsmasq` répond pour `web.sae.test` avec 10.10.20.20. Sa configuration `no-resolv` ne prévoit pas de résolution DNS Internet. Nginx sert la page SAE5.01. OpenSSH fournit l'administration du serveur par le compte `adminuser`.

| Source | Destination | Service | Résultat observé |
|---|---|---|---|
| USERS | 10.10.20.10 | DNS | résolution réussie |
| USERS | 10.10.20.20 | HTTP 80 | 200 par IP et par nom |
| USERS | 10.10.20.30 | SSH 22 | délai expiré |
| ADMIN | 10.10.20.30 | SSH 22 | connexion par clé réussie |
| USERS | 10.10.30.21 | Grafana 3000 | délai expiré |
| ADMIN | 10.10.30.21 | Grafana 3000 | connexion redirigée vers /login ; santé OK |
| Prometheus | cAdvisor | HTTP 8080 | collecte disponible, `up = 1` |
| Hôte par Tailscale | Grafana via sae-admin | HTTP 3300 | page /login en 200 |
| USERS | adresse Tailscale hôte:3300 | relais Grafana | délai expiré |

Les délais prouvent le comportement réseau observé, pas l'identité d'une règle de pare-feu. Le refus par défaut et la journalisation des règles doivent être confirmés dans OPNsense. Les communications entre machines d'un même segment restent en couche 2 et ne traversent pas OPNsense.

## Accès graphique

L'hôte porte 10.10.30.254/24 sur `br-admin`. Cette adresse ne lève pas l'isolation hôte/macvlan documentée par [Docker](https://docs.docker.com/engine/network/drivers/macvlan/).

L'accès actif suit ce chemin : navigateur Tailscale → adresse Tailscale hôte:3300 → `socat` → `docker exec` dans `sae-admin` → `netcat` → Grafana. Le relais n'écoute pas sur 0.0.0.0 et accepte seulement les sources 100.64.0.0/10. Il limite les connexions simultanées à huit et conserve l'authentification Grafana. Aucun endpoint Prometheus ou cAdvisor n'est publié.

Les anciens scripts d'interface `admin-host` ont été sécurisés et conservés comme solution alternative administrateur. Ils ne sont pas appliqués. La méthode active ne crée aucune interface ni route hôte supplémentaire et n'active pas le routage IP.

Le profil actif conserve les adresses de ce tableau. Les contrôles après recréation vérifient les flux précédents, les neuf noms supervisés et les protections du noyau. Le tableau Grafana est effectivement provisionné dans le stockage unifié de Grafana 13, avec neuf panneaux. Le CPU est affiché en moyenne sur cinq minutes pour tenir compte de la collecte des conteneurs inactifs.
