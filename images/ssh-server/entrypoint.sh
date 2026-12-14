#!/bin/sh
set -eu
umask 077
mkdir -p /run/sshd /etc/ssh/hostkeys /home/adminuser/.ssh
if [ ! -f /etc/ssh/hostkeys/ssh_host_ed25519_key ]; then
    ssh-keygen -q -t ed25519 -N '' -f /etc/ssh/hostkeys/ssh_host_ed25519_key
fi
chown root:root /etc/ssh/hostkeys /etc/ssh/hostkeys/ssh_host_ed25519_key /etc/ssh/hostkeys/ssh_host_ed25519_key.pub
chmod 755 /etc/ssh/hostkeys
chmod 600 /etc/ssh/hostkeys/ssh_host_ed25519_key
chmod 644 /etc/ssh/hostkeys/ssh_host_ed25519_key.pub
[ -s /tmp/admin_key.pub ] || { echo 'Clé publique administrateur absente' >&2; exit 1; }
cp /tmp/admin_key.pub /home/adminuser/.ssh/authorized_keys
chown adminuser:adminuser /home/adminuser/.ssh /home/adminuser/.ssh/authorized_keys
chmod 700 /home/adminuser/.ssh
chmod 600 /home/adminuser/.ssh/authorized_keys
/usr/sbin/sshd -t
exec /usr/sbin/sshd -D -e
