<?php

declare(strict_types=1);

function plainpress_setup(): void
{
    add_theme_support('title-tag');
    add_theme_support('post-thumbnails');
    add_theme_support(
        'html5',
        array('search-form', 'comment-form', 'comment-list', 'gallery', 'caption', 'style', 'script')
    );
}

add_action('after_setup_theme', 'plainpress_setup');

function plainpress_assets(): void
{
    wp_enqueue_style('plainpress', get_stylesheet_uri(), array(), '1.0.0');
}

add_action('wp_enqueue_scripts', 'plainpress_assets');
