# Démonstration — environ vingt minutes

Ce déroulé est une préparation, pas un compte rendu de démonstration déjà effectuée.

Pour le compte rendu final, ouvrir [le dossier de preuves](preuves/2026-12-15/README.md) et [le bilan de clôture](cloture-technique.md). Les PCAP et rapports y sont directement disponibles. GitHub Actions est confirmé réussi sur e3cd823 en 31 secondes. Avant l'oral, les seules connexions encore nécessaires sont Grafana pour ses captures et OPNsense pour PF/les journaux. Les tests backend des neuf panneaux sont déjà validés ; ne pas présenter la capture de connexion comme une capture du tableau.

| Temps | Présentation et preuve |
|---|---|
| 0–3 min | Schéma logique : WAN libvirt, OPNsense, trois bridges/macvlan, neuf IP et rôles |
| 3–5 min | `docker compose ps --all`, `virsh -c qemu:///system domiflist opnsense`, explication des images et volumes |
| 5–8 min | DNS puis HTTP par nom ; lecture de la capture DNS/HTTP déjà produite dans Wireshark |
| 8–11 min | SSH ADMIN par clé ; comparaison SSH USERS interdit ; expliquer les refus root/mot de passe et montrer les résultats réels |
| 11–14 min | Live View OPNsense avec règle et heure d'un refus ; si ce test n'a pas été validé avant, ne pas annoncer un résultat acquis |
| 14–17 min | Grafana par Tailscale : neuf noms, CPU/RAM, collecte ; consulter un journal Nginx contenant le 404 de test |
| 17–19 min | Montrer le rapport réel de client2 : arrêt, état absent, alerte, redémarrage, disparition de l’alerte et retour DNS/HTTP. Les essais promtool restent des simulations distinctes |
| 19–20 min | Expliquer les étapes de reconstruction, sauvegarde et restauration, puis les limites réellement restantes |

Avant la soutenance, ouvrir Grafana dans le vrai navigateur distant et préparer les captures locales et le rapport final d’arrêt de client2. Les preuves Docker existent ; la collecte PF/Live View doit encore être terminée suivant [la procédure OPNsense](opnsense.md). Ne pas la présenter comme acquise avant exécution. Le rendu du navigateur et la démonstration orale restent à répéter. Ne pas montrer `.env`, les clés privées, les XML privés ou un rendu Compose contenant les variables.

L'arrêt d'un conteneur n'est pas une improvisation de démonstration sur le serveur partagé. Utiliser uniquement `tests/test-stopped-container.py --allow-stop` après accord ; il vise exclusivement `sae-client2` et le redémarre en sortie. Le délai normal de déclenchement peut approcher quatre à cinq minutes : préparer cette séquence avant la partie supervision ou présenter son rapport réel déjà obtenu.

## Commandes dans l'ordre

Préparer deux terminaux : A pour la démonstration, B seulement si l'arrêt de client2 est refait. Garder les navigateurs Grafana et OPNsense déjà ouverts avec les connexions nécessaires. Le répertoire utilisé ci-dessous est celui du serveur de démonstration, pas une contrainte de reconstruction.

**0:00–3:00 — architecture et inventaire (terminal A).** Expliquer les trois segments, les passerelles, les rôles et les flux qui traversent OPNsense. Les communications internes à ADMIN restent en couche 2.

```bash
cd /home/necros4/sae501
docker compose ps --all
virsh -c qemu:///system domstate opnsense
virsh -c qemu:///system domiflist opnsense
git -c safe.directory="$PWD" log -5 --format='%h %an %s'
```

Montrer neuf conteneurs et quatre cartes de la VM. Présenter les commits humains et l'assistance sans attribuer les commits Codex à un étudiant.

**3:00–6:00 — DNS et Web (A).** Les sorties doivent montrer l'adresse attendue, HTTP 200 et le contenu SAE5.01.

```bash
docker exec sae-client1 dig +time=2 +tries=1 web.sae.test
docker exec sae-client1 curl -I --max-time 5 http://10.10.20.20/
docker exec sae-client1 curl --fail --max-time 5 http://web.sae.test/
tcpdump -nn -r docs/preuves/2026-12-15/reseau/20261214T134429Z-dns-http.pcap -c 18
```

Expliquer la requête/réponse DNS puis l'ouverture TCP et HTTP. La capture est la vraie capture du 14 décembre après durcissement, pas une capture annoncée comme nouvelle.

**6:00 — lancer l'arrêt supervisé dans B, uniquement si prévu avec le binôme.**

```bash
cd /home/necros4/sae501
python3 tests/test-stopped-container.py --allow-stop
```

Laisser le script au premier plan dans B : il observe l'absence, attend l'alerte puis redémarre client2 et attend son retour. Il ne faut pas promettre un déclenchement instantané ; prévoir jusqu'à six minutes. Sans ce nouvel arrêt, présenter plus tard le rapport réel déjà obtenu.

**6:00–9:00 — SSH sécurisé (A).**

```bash
docker exec sae-admin ssh -F /dev/null -i /root/.ssh/id_ed25519 -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=yes adminuser@10.10.20.30 whoami
docker exec sae-admin ssh -F /dev/null -i /root/.ssh/id_ed25519 -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=yes -o PreferredAuthentications=password -o PubkeyAuthentication=no adminuser@10.10.20.30 true
docker exec sae-admin ssh -F /dev/null -i /root/.ssh/id_ed25519 -o BatchMode=yes -o ConnectTimeout=3 -o StrictHostKeyChecking=yes root@10.10.20.30 true
```

Attendus : `adminuser`, puis deux refus `Permission denied (publickey)` avec code 255. Les deux refus sont volontaires. `known_hosts` est déjà monté dans le poste ADMIN et la clé privée reste invisible.

**9:00–12:00 — filtrage (A + navigateur OPNsense).**

```bash
python3 tests/probe-opnsense.py
tcpdump -nn -r docs/preuves/2026-12-15/reseau/20261214T134429Z-ssh-interdit.pcap
```

Dans Live View, source `10.10.10.10`, action `block`, retrouver ces deux tentatives. Présenter heure, interface et identifiant de règle, puis le refus par défaut et les exceptions dans le relevé PF. Les timeouts et SYN seuls ne prouvent pas l'identité de la règle. Cette partie doit être préparée avec les vrais relevés avant l'oral.

**12:00–15:00 — supervision (navigateur Grafana et B).** Ouvrir `http://100.125.77.27:3300/`, tableau `sae501-containers`. Montrer les neuf noms, CPU/RAM, l'état de client2 et le panneau de collecte. La fenêtre CPU est de cinq minutes. Le retour de client2 et la disparition de l'alerte suivent la collecte.

```bash
python3 scripts/grafana-access.py status
docker exec sae-admin curl --fail --silent http://10.10.30.20:9090/-/ready
docker exec sae-admin curl --fail --silent 'http://10.10.30.20:9090/api/v1/query?query=up%7Bjob%3D%22cadvisor%22%7D'
cat docs/preuves/2026-12-15/tests/stopped-20261214T134629Z.json
```

Le dernier fichier est la preuve antérieure : le dire explicitement. Si l'essai B est refait, utiliser aussi son résultat affiché et son nouveau rapport. Vérifier que B a terminé et que client2 est revenu avant de quitter la démonstration.

**15:00–17:00 — sécurité, erreurs et journaux (A).**

```bash
python3 tests/check-runtime-security.py
docker exec sae-client1 curl --silent --max-time 5 -o /dev/null -w '%{http_code}\n' http://web.sae.test/sae501-demo-inexistant
docker logs --tail 8 sae-web
```

Commenter au moins cinq mesures : segmentation, SSH sans mot de passe, root refusé, capacités/NNP, racines RO, quotas CPU/RAM/PID. Le 404 est volontaire et doit apparaître dans les logs. Expliquer le risque résiduel des sockets cAdvisor, même montés `ro`, et l'essai sans sockets réalisé sans changer la production.

**17:00–20:00 — reproductibilité, données et bilan (A).**

```bash
python3 tests/check-sources.py --offline
cat docs/preuves/2026-12-15/reproductibilite/clone-github.json
cat docs/preuves/2026-12-15/tests/persistence-20261214T141015Z.json
docker compose ps --all
```

Montrer le modèle OPNsense public et le nom des scripts sans afficher les configurations privées. Expliquer `reconstruct.sh --create-new-host`, l'étape console DVD, `--finish`, le provisioning et les sauvegardes. Le rapport de clone valide la préparation ; il ne valide pas une nouvelle installation de VM. La persistance présentée provient des vraies données conservées après recréation, pas d'un simple fichier témoin. Terminer en annonçant exactement les points encore non validés le jour de l'oral.
