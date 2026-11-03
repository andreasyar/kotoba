#!/bin/bash
set -euo pipefail

ROOT=/var/www/html
DEPS="${KOTOBA_DEPS_DIR:-/opt/kotoba-deps}"

ensure_dir() {
    local path="$1"
    mkdir -p "$path"
    chown -R www-data:www-data "$path" 2>/dev/null || true
}

# Smarty / PHPTAL live in the image; copy into the bind mount once.
if [ ! -f "${ROOT}/smarty/libs/Smarty.class.php" ]; then
    echo "Installing Smarty libs into smarty/libs ..."
    mkdir -p "${ROOT}/smarty/libs"
    cp -a "${DEPS}/smarty/." "${ROOT}/smarty/libs/"
    chown -R www-data:www-data "${ROOT}/smarty/libs"
fi

if [ ! -f "${ROOT}/lib/PHPTAL.php" ]; then
    echo "Installing PHPTAL into lib/ ..."
    cp -a "${DEPS}/phptal/PHPTAL.php" "${ROOT}/lib/PHPTAL.php"
    cp -a "${DEPS}/phptal/PHPTAL" "${ROOT}/lib/PHPTAL"
    chown -R www-data:www-data "${ROOT}/lib/PHPTAL.php" "${ROOT}/lib/PHPTAL"
fi

# config.php is local-only; seed from the docker template when missing.
if [ ! -f "${ROOT}/config.php" ]; then
    if [ -f "${ROOT}/docker/config.dev.php" ]; then
        echo "Creating config.php from docker/config.dev.php ..."
        cp "${ROOT}/docker/config.dev.php" "${ROOT}/config.php"
        chown www-data:www-data "${ROOT}/config.php"
    else
        echo "WARNING: config.php is missing and docker/config.dev.php was not found." >&2
    fi
fi

# Pretty URLs for board/thread paths (DIR_PATH empty => site at /).
if [ ! -f "${ROOT}/.htaccess" ]; then
    echo "Creating .htaccess ..."
    cat > "${ROOT}/.htaccess" <<'EOF'
DirectoryIndex index.php
RewriteEngine On
RewriteRule ^([\w]{1,16})/$ /boards.php?board=$1 [NE,L]
RewriteRule ^([\w]{1,16})$ /boards.php?board=$1 [NE,L]
RewriteRule ^([\w]{1,16})/([\d]+)/$ /threads.php?board=$1&thread=$2 [NE,L]
RewriteRule ^([\w]{1,16})/([\d]+)$ /threads.php?board=$1&thread=$2 [NE,L]
RewriteRule ^([\w]{1,16})/p([\d]+)/$ /boards.php?board=$1&page=$2 [NE,L]
RewriteRule ^([\w]{1,16})/p([\d]+)$ /boards.php?board=$1&page=$2 [NE,L]
EOF
    chown www-data:www-data "${ROOT}/.htaccess"
fi

for lang in eng rus; do
    ensure_dir "${ROOT}/smarty/kotoba/templates_c/locale/${lang}"
    ensure_dir "${ROOT}/smarty/kotoba/cache/${lang}"
    ensure_dir "${ROOT}/smarty/kotoba/config/${lang}"
done

ensure_dir "${ROOT}/sessions"
ensure_dir "${ROOT}/log"
ensure_dir "${ROOT}/stat"
ensure_dir "${ROOT}/latexcache"
ensure_dir "${ROOT}/shi"

# Upload dirs for the docker seed board /b/ (see docker/db/init/02-dev-board.sql).
for sub in arch img thumb other; do
    ensure_dir "${ROOT}/b/${sub}"
done

# Keep ownership aligned with the remapped www-data (host UID/GID).
chown www-data:www-data "${ROOT}" 2>/dev/null || true

exec "$@"
