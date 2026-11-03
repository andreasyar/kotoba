# Dev web image: Apache + PHP 7.4 (legacy Kotoba / Smarty 3 API).
FROM php:7.4-apache-bullseye

ARG UID=1000
ARG GID=1000

# php:7.4 images are Bullseye-based; mirrors moved to archive.debian.org.
RUN sed -i \
        -e 's|deb.debian.org/debian|archive.debian.org/debian|g' \
        -e 's|security.debian.org/debian-security|archive.debian.org/debian-security|g' \
        /etc/apt/sources.list \
    && sed -i '/bullseye-updates/d' /etc/apt/sources.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        libfreetype6-dev \
        libjpeg62-turbo-dev \
        libpng-dev \
        libonig-dev \
        libzip-dev \
        unzip \
        curl \
        ca-certificates \
    && docker-php-ext-configure gd --with-freetype --with-jpeg \
    && docker-php-ext-install -j"$(nproc)" gd mysqli mbstring opcache \
    && a2enmod rewrite headers \
    && rm -rf /var/lib/apt/lists/*

# Match host developer UID/GID so bind-mounted files stay editable.
RUN groupmod -o -g "${GID}" www-data \
    && usermod -o -u "${UID}" -g "${GID}" www-data

# Vendored runtime deps (copied into the bind mount on first start).
ENV KOTOBA_DEPS_DIR=/opt/kotoba-deps
RUN mkdir -p "${KOTOBA_DEPS_DIR}/smarty" "${KOTOBA_DEPS_DIR}/phptal" \
    && curl -fsSL \
        "https://github.com/smarty-php/smarty/archive/refs/tags/v3.1.48.tar.gz" \
        -o /tmp/smarty.tar.gz \
    && tar -xzf /tmp/smarty.tar.gz -C /tmp \
    && cp -a /tmp/smarty-3.1.48/libs/. "${KOTOBA_DEPS_DIR}/smarty/" \
    && curl -fsSL \
        "https://github.com/phptal/PHPTAL/archive/refs/tags/1.6.0.tar.gz" \
        -o /tmp/phptal.tar.gz \
    && tar -xzf /tmp/phptal.tar.gz -C /tmp \
    && cp -a /tmp/PHPTAL-1.6.0/classes/. "${KOTOBA_DEPS_DIR}/phptal/" \
    && rm -rf /tmp/smarty* /tmp/phptal* /tmp/PHPTAL*

COPY apache-vhost.conf /etc/apache2/sites-available/000-default.conf
COPY php-kotoba.ini /usr/local/etc/php/conf.d/kotoba.ini
COPY entrypoint.sh /usr/local/bin/kotoba-entrypoint.sh
RUN chmod +x /usr/local/bin/kotoba-entrypoint.sh

WORKDIR /var/www/html

EXPOSE 80

ENTRYPOINT ["/usr/local/bin/kotoba-entrypoint.sh"]
CMD ["apache2-foreground"]
