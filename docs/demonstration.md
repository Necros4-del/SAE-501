# Démonstration — environ vingt minutes

Ce déroulé est une préparation, pas un compte rendu de démonstration déjà effectuée.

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

Avant la soutenance, ouvrir Grafana dans le vrai navigateur distant et préparer les captures locales et le rapport final d’arrêt de client2. Les preuves existent ; le rendu du navigateur et la démonstration orale restent à répéter. Ne pas montrer `.env`, les clés privées, les XML privés ou un rendu Compose contenant les variables.

L'arrêt d'un conteneur n'est pas une improvisation de démonstration sur le serveur partagé. Utiliser uniquement `tests/test-stopped-container.py --allow-stop` après accord ; il vise exclusivement `sae-client2` et le redémarre en sortie. Le délai normal de déclenchement peut approcher quatre à cinq minutes : préparer cette séquence avant la partie supervision ou présenter son rapport réel déjà obtenu.
