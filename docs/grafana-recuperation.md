# Retrouver l'accès Grafana sans perdre les données

Cette procédure est préparée, **non appliquée**. Le 15 décembre, la page de connexion a été rendue dans Chromium, mais les identifiants d'initialisation de `.env` ont donné HTTP 401. La base conserve les identifiants existants. Les neuf requêtes de panneaux sont valides et les deux alertes sont saines. La capture disponible montre la page de connexion, pas le tableau authentifié.

Si le binôme connaît le mot de passe actuel, se connecter directement sur `http://100.125.77.27:3300/` suffit. La procédure ci-dessous concerne uniquement un mot de passe perdu. Elle modifie l'authentification de l'administrateur dans la base existante, tout en conservant tableaux, sources de données et historique Prometheus.

## 1. Sauvegarder avant toute réinitialisation

Choisir un créneau pour l'arrêt bref des seuls Grafana et Prometheus pendant la sauvegarde cohérente. Depuis le projet :

```bash
./scripts/backup.sh --data --allow-stop
```

Le script redémarre les deux services qui étaient actifs et indique un nouveau dossier de sauvegarde. Recopier ce chemin dans la commande suivante. Ne pas utiliser une ancienne sauvegarde pour représenter l'état courant.

```bash
python3 - backups/DOSSIER_RETOURNE <<'PY'
import hashlib, json, os, sqlite3, sys, tarfile, tempfile
from pathlib import Path
os.umask(0o077)
folder = Path(sys.argv[1])
manifest = json.loads((folder/'manifest.json').read_text())
for name, expected in manifest['sha256'].items():
    digest = hashlib.sha256()
    with (folder/name).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            digest.update(chunk)
    assert digest.hexdigest() == expected, 'Somme incorrecte : '+name
with tarfile.open(folder/'grafana-data.tar.gz') as archive:
    member = next(m for m in archive.getmembers() if m.name.lstrip('./') == 'grafana.db')
    with tempfile.TemporaryDirectory(prefix='sae501-check-grafana-') as name:
        path = Path(name)/'grafana.db'
        path.write_bytes(archive.extractfile(member).read())
        db = sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)
        assert db.execute('PRAGMA integrity_check').fetchall() == [('ok',)]
        assert db.execute('SELECT is_admin FROM user WHERE id=1').fetchone() == (1,)
        db.close()
print('PASS sommes des archives, intégrité SQLite et administrateur ID 1')
PY
```

Si ce contrôle échoue, arrêter la procédure. L'ID administrateur 1 a été confirmé dans la sauvegarde cohérente du 14 décembre ; le contrôle ci-dessus le confirme à nouveau dans la nouvelle sauvegarde. L'ouverture de SQLite porte uniquement sur une copie privée, sans afficher les informations d'authentification.

## 2. Préparer un nouveau secret local

```bash
umask 077
python3 - <<'PY'
from pathlib import Path
import secrets
path = Path('local/grafana-reset.password')
path.parent.mkdir(parents=True, exist_ok=True)
with path.open('x') as stream:
    stream.write(secrets.token_urlsafe(32)+'\n')
path.chmod(0o600)
print('Nouveau secret créé en mode 600, sans affichage.')
PY
```

Le fichier est hors Git grâce à l'exclusion de `local/`. La création refuse un fichier existant. Conserver ce nouveau mot de passe dans le coffre du binôme et le consulter uniquement dans un contexte privé. Il ne doit pas apparaître dans les captures, un ticket ou le chat.

## 3. Réinitialiser uniquement l'administrateur existant

Commande **à exécuter par le binôme**, après les étapes précédentes :

```bash
docker exec -i sae-grafana grafana cli \
  --homepath /usr/share/grafana \
  --config /etc/grafana/grafana.ini \
  --configOverrides cfg:default.paths.data=/var/lib/grafana \
  admin reset-admin-password --user-id 1 --password-from-stdin \
  < local/grafana-reset.password
```

Les options ont été vérifiées avec `--help` sur le binaire Grafana 13.2.2 réellement installé. Les chemins désignent sa configuration et son volume existants. L'entrée standard évite de placer le secret dans les arguments du processus ou l'historique du terminal. Ce mécanisme est décrit dans la [documentation de la CLI Grafana](https://grafana.com/docs/grafana/latest/administration/cli/). Aucune commande de réinitialisation n'a été exécutée pendant la clôture.

## 4. Contrôler et prendre les captures

Se connecter avec le compte administrateur existant et le nouveau mot de passe. Ouvrir `SAE501 - Supervision des conteneurs` (`sae501-containers`), plage « 15 dernières minutes », puis vérifier les neuf panneaux. Photographier l'ensemble du tableau et, si nécessaire, les détails CPU/RAM et états, sans afficher les identifiants. Ajouter les fichiers dans le dossier privé des preuves avant toute publication revue.

Le nombre attendu est neuf actifs, zéro absent, collecte et configuration à 1, zéro échec d'évaluation. Les neuf noms doivent apparaître pour CPU, mémoire et états. Les deux alertes doivent être inactives en situation normale. L'arrêt réel de client2 et son retour ont déjà été démontrés le 14 décembre ; il n'est pas nécessaire de recommencer cet arrêt pour obtenir les captures courantes.

Une réinitialisation de mot de passe ne nécessite pas de supprimer les volumes ni de reconstruire les conteneurs. Si un autre incident impose une restauration, conserver la sauvegarde fraîche et suivre le [guide d'exploitation](exploitation.md), qui restaure dans de nouveaux volumes avant une bascule validée.
