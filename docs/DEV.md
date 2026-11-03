# Разработка в Docker

Стек: **Apache + PHP 7.4** и **MariaDB 10.11**. Код монтируется в контейнер — правки на хосте сразу видны в браузере.

## Быстрый старт

```bash
cp .env.example .env
# HOST_UID / HOST_GID = id -u / id -g
docker compose up --build
```

Открыть: http://localhost:8080/

При первом старте:

- в корне появляется `config.php` (из `docker/config.dev.php`);
- подтягиваются Smarty и PHPTAL в `smarty/libs` и `lib/`;
- создаётся `.htaccess`;
- в MariaDB один раз импортируются `res/create_struct.sql`, `res/create_procedures.sql` и сид доски `/b/` (`docker/db/init/02-dev-board.sql`);
- создаются каталоги `b/{img,thumb,other,arch}` под загрузки.

Капча на `/b/` выключена, гости могут постить (в т.ч. jpg/png/gif).

## Пользователь и права

В `Dockerfile` UID/GID `www-data` выставляются в `HOST_UID`/`HOST_GID`. Сессии, кэш Smarty и загрузки пишутся от вашего пользователя — без root-owned файлов в рабочей копии.

## Полезные команды

```bash
docker compose logs -f web
docker compose exec db mariadb -ukotoba -pkotoba kotoba
docker compose down          # остановить
docker compose down -v       # ещё и сбросить БД
```

Пересоздать только схему БД: `docker compose down -v && docker compose up --build`.

## Конфиг

`config.php` в git не попадает. Шаблон для docker — `docker/config.dev.php` (`DB_HOST=db`, `DIR_PATH=''`, `ABS_PATH=/var/www/html`).
