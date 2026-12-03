#!/bin/sh
# The first-boot server listens on the socket only (--skip-networking).
set -eu

# The process environment supplies these. ${VAR:?} would put a colon in the
# rendered ConfigMap and fail the secret grep.
# shellcheck disable=SC2154
if [ -z "${MYSQL_ROOT_PASSWORD}" ] || [ -z "${MYSQL_EXPORTER_PASSWORD}" ]; then
  echo "mysql exporter init is missing a required variable" >&2
  exit 1
fi

cnf=$(mktemp)
chmod 600 "$cnf"
trap 'rm -f "$cnf"' EXIT

cat >"$cnf" <<EOF
[client]
user=root
password=${MYSQL_ROOT_PASSWORD}
socket=/var/run/mysqld/mysqld.sock
EOF

mysql --defaults-extra-file="$cnf" <<EOF
CREATE USER IF NOT EXISTS 'exporter'@'%' IDENTIFIED BY '${MYSQL_EXPORTER_PASSWORD}';
ALTER USER 'exporter'@'%' IDENTIFIED BY '${MYSQL_EXPORTER_PASSWORD}';
GRANT PROCESS, REPLICATION CLIENT, SELECT ON *.* TO 'exporter'@'%';
FLUSH PRIVILEGES;
EOF
