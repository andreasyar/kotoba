#!/bin/bash
# Runs once on first MariaDB volume init.
set -euo pipefail

SQL_DIR=/docker-entrypoint-initdb.d/sql
MYSQL=(mysql -uroot -p"${MYSQL_ROOT_PASSWORD}")

echo "Importing Kotoba schema into ${MYSQL_DATABASE} ..."

# create_struct.sql also seeds initial rows and creates the database.
# Strip CREATE DATABASE / USE — the image already created MYSQL_DATABASE.
sed -E '/^CREATE[[:space:]]+DATABASE/Id; /^USE[[:space:]]+/Id' \
    "${SQL_DIR}/create_struct.sql" | "${MYSQL[@]}" "${MYSQL_DATABASE}"

echo "Importing stored procedures ..."
"${MYSQL[@]}" "${MYSQL_DATABASE}" < "${SQL_DIR}/create_procedures.sql"

echo "Database bootstrap complete."
