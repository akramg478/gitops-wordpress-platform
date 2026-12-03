# wordpress:7.1.5-php8.2-apache
FROM wordpress:7.1.5-php8.2-apache@sha256:2786db67508e6571257ecd08b7aab47130f16b4cd7625ccd17abae5574d74114

# /var/www/html is a VOLUME in the parent image, so files copied there during
# build are dropped. Serve the copy that already lives in the image.
COPY images/wordpress/apache/ports.conf /etc/apache2/ports.conf
COPY images/wordpress/apache/000-default.conf /etc/apache2/sites-available/000-default.conf
COPY images/wordpress/php/platform.ini /usr/local/etc/php/conf.d/zz-platform.ini
COPY images/wordpress/wp-config.php /usr/src/wordpress/wp-config.php
COPY images/wordpress/healthz.php /usr/src/wordpress/healthz.php
COPY src/theme/ /usr/src/wordpress/wp-content/themes/plainpress/

ENV APACHE_RUN_DIR=/var/run/apache2 \
    APACHE_PID_FILE=/var/run/apache2/apache2.pid \
    APACHE_LOCK_DIR=/var/lock/apache2 \
    APACHE_LOG_DIR=/var/log/apache2 \
    APACHE_RUN_USER=www-data \
    APACHE_RUN_GROUP=www-data

RUN mkdir -p /var/run/apache2 /var/lock/apache2 /usr/src/wordpress/wp-content/uploads \
    && chown www-data:www-data \
        /var/run/apache2 \
        /var/lock/apache2 \
        /usr/src/wordpress/wp-config.php \
        /usr/src/wordpress/healthz.php \
        /usr/src/wordpress/wp-content/uploads \
    && chown -R www-data:www-data /usr/src/wordpress/wp-content/themes/plainpress

# www-data
USER 33

EXPOSE 8080

ENTRYPOINT ["/usr/sbin/apache2"]
CMD ["-DFOREGROUND"]
