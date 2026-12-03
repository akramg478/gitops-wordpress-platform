<?php

declare(strict_types=1);

function gitops_env(string $name): string
{
    $value = getenv($name);
    if ($value === false || $value === '') {
        error_log('wordpress missing environment variable ' . $name);
        http_response_code(500);
        exit('configuration error');
    }

    return $value;
}

if (isset($_SERVER['HTTP_X_FORWARDED_PROTO']) && $_SERVER['HTTP_X_FORWARDED_PROTO'] === 'https') {
    $_SERVER['HTTPS'] = 'on';
}

define('DB_NAME', gitops_env('WORDPRESS_DB_NAME'));
define('DB_USER', gitops_env('WORDPRESS_DB_USER'));
define('DB_PASSWORD', gitops_env('WORDPRESS_DB_PASSWORD'));
define('DB_HOST', gitops_env('WORDPRESS_DB_HOST'));
define('DB_CHARSET', 'utf8mb4');
define('DB_COLLATE', '');

define('AUTH_KEY', gitops_env('WORDPRESS_AUTH_KEY'));
define('SECURE_AUTH_KEY', gitops_env('WORDPRESS_SECURE_AUTH_KEY'));
define('LOGGED_IN_KEY', gitops_env('WORDPRESS_LOGGED_IN_KEY'));
define('NONCE_KEY', gitops_env('WORDPRESS_NONCE_KEY'));
define('AUTH_SALT', gitops_env('WORDPRESS_AUTH_SALT'));
define('SECURE_AUTH_SALT', gitops_env('WORDPRESS_SECURE_AUTH_SALT'));
define('LOGGED_IN_SALT', gitops_env('WORDPRESS_LOGGED_IN_SALT'));
define('NONCE_SALT', gitops_env('WORDPRESS_NONCE_SALT'));

$table_prefix = 'wp_';

define('DISALLOW_FILE_EDIT', true);
define('DISALLOW_FILE_MODS', true);
define('AUTOMATIC_UPDATER_DISABLED', true);
define('WP_AUTO_UPDATE_CORE', false);

if (!defined('ABSPATH')) {
    define('ABSPATH', __DIR__ . '/');
}

require_once ABSPATH . 'wp-settings.php';
