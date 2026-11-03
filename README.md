# Kotoba

Имейджборда на PHP + MySQL (mysqli, stored procedures, Smarty; частично PHPTAL).

Текущая версия в дереве: **2.0.0** (см. `CHANGELOG.md`).

## Разработка

Docker Compose: веб-сервер с bind-mount проекта и отдельная MariaDB.

```bash
make up
# → http://localhost:8080/
```

Подробности: [docs/DEV.md](docs/DEV.md).

## Релизный дистрибутив

Собрать архив приложения (со Smarty/PHPTAL, без Docker):

```bash
make dist
# → dist/kotoba-2.0.0-YYYYMMDD.tar.gz
```

Установка из архива: [docs/INSTALL.md](docs/INSTALL.md).
