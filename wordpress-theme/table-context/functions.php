<?php
defined('ABSPATH') || exit;

// ── Includes ────────────────────────────────────────────────────────────────
require_once get_template_directory() . '/inc/settings.php';
require_once get_template_directory() . '/inc/cpt-store.php';
require_once get_template_directory() . '/inc/meta-boxes.php';
require_once get_template_directory() . '/inc/news-feed.php';
require_once get_template_directory() . '/inc/claude-api.php';

// ── Theme setup ──────────────────────────────────────────────────────────────
add_action('after_setup_theme', function () {
    add_theme_support('title-tag');
    add_theme_support('post-thumbnails');
    add_theme_support('html5', ['search-form', 'comment-form', 'gallery', 'caption']);
    load_theme_textdomain('table-context', get_template_directory() . '/languages');
});

// ── Enqueue ──────────────────────────────────────────────────────────────────
add_action('wp_enqueue_scripts', function () {
    $ver = wp_get_theme()->get('Version');

    wp_enqueue_style(
        'table-context-fonts',
        'https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@400;600;700&family=Noto+Sans+KR:wght@400;500;600;700&display=swap',
        [],
        null
    );
    wp_enqueue_style(
        'table-context-main',
        get_template_directory_uri() . '/assets/css/main.css',
        ['table-context-fonts'],
        $ver
    );
    wp_enqueue_script(
        'table-context-main',
        get_template_directory_uri() . '/assets/js/main.js',
        [],
        $ver,
        true
    );
});

// ── Flush rewrite rules on activation ────────────────────────────────────────
add_action('after_switch_theme', function () {
    tc_register_store_cpt();
    flush_rewrite_rules();
});

// ── RSS cache: SimplePie 30 min ───────────────────────────────────────────────
add_filter('wp_feed_cache_transient_lifetime', fn() => 30 * MINUTE_IN_SECONDS);

// ── Nav menus ────────────────────────────────────────────────────────────────
add_action('after_setup_theme', function () {
    register_nav_menus([
        'primary' => __('기본 메뉴', 'table-context'),
    ]);
});
