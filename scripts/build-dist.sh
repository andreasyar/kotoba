#!/usr/bin/env bash
# Build a deployable Kotoba tarball (no Docker runtime).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

VERSION="$(
  sed -n 's/.*const version = "\([^"]*\)".*/\1/p' config.default | head -1
)"
VERSION="${VERSION:-0.0.0}"

STAMP="$(date -u +%Y%m%d)"
NAME="kotoba-${VERSION}"
OUT_DIR="${ROOT}/dist"
STAGE="${OUT_DIR}/${NAME}"
ARCHIVE="${OUT_DIR}/${NAME}-${STAMP}.tar.gz"

SMARTY_URL="https://github.com/smarty-php/smarty/archive/refs/tags/v3.1.48.tar.gz"
PHPTAL_URL="https://github.com/phptal/PHPTAL/archive/refs/tags/1.6.0.tar.gz"

echo "Building ${NAME} ..."
rm -rf "${STAGE}"
mkdir -p "${STAGE}" "${OUT_DIR}"

# Application tree (exclude local/dev/runtime noise).
tar -C "${ROOT}" \
  --exclude='./.git' \
  --exclude='./.env' \
  --exclude='./config.php' \
  --exclude='./.htaccess' \
  --exclude='./dist' \
  --exclude='./docker' \
  --exclude='./backups' \
  --exclude='./.work' \
  --exclude='./nbproject' \
  --exclude='./sessions/*' \
  --exclude='./log/*' \
  --exclude='./stat/*' \
  --exclude='./latexcache' \
  --exclude='./shi' \
  --exclude='./smarty/libs' \
  --exclude='./smarty/kotoba/templates_c' \
  --exclude='./smarty/kotoba/cache' \
  --exclude='./lib/PHPTAL' \
  --exclude='./lib/PHPTAL.php' \
  --exclude='./scripts' \
  --exclude='./.cursor' \
  --exclude='*.tar.gz' \
  --exclude='*.7z' \
  -cf - . | tar -C "${STAGE}" -xf -

# Keep empty runtime directories with deny-all htaccess where present.
mkdir -p \
  "${STAGE}/sessions" \
  "${STAGE}/log" \
  "${STAGE}/stat" \
  "${STAGE}/latexcache" \
  "${STAGE}/shi" \
  "${STAGE}/smarty/libs" \
  "${STAGE}/smarty/kotoba/templates_c/locale/eng" \
  "${STAGE}/smarty/kotoba/templates_c/locale/rus" \
  "${STAGE}/smarty/kotoba/cache/eng" \
  "${STAGE}/smarty/kotoba/cache/rus" \
  "${STAGE}/smarty/kotoba/config/eng" \
  "${STAGE}/smarty/kotoba/config/rus"

for d in sessions log stat smarty; do
  if [ -f "${ROOT}/${d}/.htaccess" ]; then
    cp "${ROOT}/${d}/.htaccess" "${STAGE}/${d}/.htaccess"
  fi
done

echo "Fetching Smarty 3.1.48 ..."
tmpdir="$(mktemp -d)"
trap 'rm -rf "${tmpdir}"' EXIT
curl -fsSL "${SMARTY_URL}" -o "${tmpdir}/smarty.tar.gz"
tar -xzf "${tmpdir}/smarty.tar.gz" -C "${tmpdir}"
cp -a "${tmpdir}/smarty-3.1.48/libs/." "${STAGE}/smarty/libs/"

echo "Fetching PHPTAL 1.6.0 ..."
curl -fsSL "${PHPTAL_URL}" -o "${tmpdir}/phptal.tar.gz"
tar -xzf "${tmpdir}/phptal.tar.gz" -C "${tmpdir}"
cp -a "${tmpdir}/PHPTAL-1.6.0/classes/PHPTAL.php" "${STAGE}/lib/PHPTAL.php"
cp -a "${tmpdir}/PHPTAL-1.6.0/classes/PHPTAL" "${STAGE}/lib/PHPTAL"

# Example Apache rewrite rules (DIR_PATH must match install location).
cat > "${STAGE}/.htaccess.example" <<'EOF'
DirectoryIndex index.php
RewriteEngine On
# If Kotoba is installed at DocumentRoot /kotoba, keep the /kotoba prefix:
RewriteRule ^([\w]{1,16})/$ /kotoba/boards.php?board=$1 [NE,L]
RewriteRule ^([\w]{1,16})$ /kotoba/boards.php?board=$1 [NE,L]
RewriteRule ^([\w]{1,16})/([\d]+)/$ /kotoba/threads.php?board=$1&thread=$2 [NE,L]
RewriteRule ^([\w]{1,16})/([\d]+)$ /kotoba/threads.php?board=$1&thread=$2 [NE,L]
RewriteRule ^([\w]{1,16})/p([\d]+)/$ /kotoba/boards.php?board=$1&page=$2 [NE,L]
RewriteRule ^([\w]{1,16})/p([\d]+)$ /kotoba/boards.php?board=$1&page=$2 [NE,L]
EOF

cp "${ROOT}/docs/INSTALL.md" "${STAGE}/INSTALL.md"

tar -C "${OUT_DIR}" -czf "${ARCHIVE}" "${NAME}"
rm -rf "${STAGE}"

echo "Created ${ARCHIVE}"
ls -lh "${ARCHIVE}"
