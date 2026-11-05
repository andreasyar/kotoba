# Установка Kotoba (релизный дистрибутив)

Архив — готовое дерево приложения со Smarty и PHPTAL. Как именно его выкатывать (bare metal, свой Docker, shared hosting) — на усмотрение администратора.

## Требования

- PHP 7.4+ с расширениями: `mysqli`, `gd`, `mbstring`
- Apache с `mod_rewrite` (или эквивалент rewrite-правил на nginx)
- MySQL 5.7+ / MariaDB 10.3+ (нужны stored procedures)

Проверено на PHP 7.4 и MariaDB 10.11. В этой версии устанавливайте движок в
корень отдельного сайта (`DIR_PATH = ''`); поддержка URL-подкаталогов ещё не завершена.

## Шаги

1. Распаковать архив в каталог сайта, например `/var/www/html`.

2. Создать базу и импортировать схему:

   ```bash
   mysql -u root -p < res/create_struct.sql
   mysql -u root -p kotoba < res/create_procedures.sql
   ```

   `create_struct.sql` создаёт БД `kotoba`, таблицы и начальные данные (доски `n` / `misc`, группы, ACL).  
   `create_procedures.sql` использует клиентскую команду `delimiter |` — подавайте его через CLI `mysql`.

3. Скопировать и отредактировать конфиг:

   ```bash
   cp config.default config.php
   ```

   Обязательно задать:

   - `DIR_PATH` — URL-префикс от document root (`''` для корня сайта)
   - `ABS_PATH` — абсолютный путь на диске
   - `TMP_PATH` — каталог временных файлов
   - `DB_HOST`, `DB_USER`, `DB_PASS`, `DB_BASENAME`

   Чтобы `include "PHPTAL.php"` находил библиотеку из `lib/`, добавьте в PHP `include_path` каталог `lib` (или сделайте `include` с полным путём).

4. Rewrite-правила: скопируйте `.htaccess.example` → `.htaccess` и используйте правила для корня сайта из примера.

5. Права на запись для пользователя веб-сервера:

   - `sessions/`
   - `log/`
   - `smarty/kotoba/templates_c/`
   - `smarty/kotoba/cache/`
   - каталоги досок (`{board}/img`, `{board}/thumb`, `{board}/other`) — создаются при добавлении досок

6. В Apache для каталога установки разрешите `AllowOverride` (как минимум `FileInfo`), чтобы заработал `.htaccess`.

После этого откройте главную страницу в браузере и создайте доски через админку.
