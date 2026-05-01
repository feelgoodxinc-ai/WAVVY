<?php
defined('ABSPATH') || exit;

// ── Custom Post Type: store (매장) ───────────────────────────────────────────
add_action('init', 'tc_register_store_cpt');

function tc_register_store_cpt(): void {
    register_post_type('store', [
        'labels' => [
            'name'               => '매장',
            'singular_name'      => '매장',
            'add_new'            => '새 매장 추가',
            'add_new_item'       => '새 매장 추가',
            'edit_item'          => '매장 수정',
            'new_item'           => '새 매장',
            'view_item'          => '매장 보기',
            'search_items'       => '매장 검색',
            'not_found'          => '매장이 없습니다',
            'not_found_in_trash' => '휴지통에 매장이 없습니다',
            'all_items'          => '전체 매장',
            'menu_name'          => '매장 아카이브',
        ],
        'public'            => true,
        'show_in_rest'      => true,
        'has_archive'       => true,
        'rewrite'           => ['slug' => 'stores'],
        'menu_icon'         => 'dashicons-store',
        'menu_position'     => 5,
        'supports'          => ['title', 'editor', 'thumbnail', 'excerpt', 'revisions'],
        'show_in_nav_menus' => true,
    ]);

    // ── Taxonomy: 매장 카테고리 ───────────────────────────────────────────────
    register_taxonomy('store_cat', 'store', [
        'labels' => [
            'name'              => '매장 카테고리',
            'singular_name'     => '카테고리',
            'add_new_item'      => '새 카테고리 추가',
            'new_item_name'     => '새 카테고리 이름',
            'edit_item'         => '카테고리 수정',
            'update_item'       => '카테고리 업데이트',
            'search_items'      => '카테고리 검색',
            'not_found'         => '카테고리 없음',
            'all_items'         => '전체 카테고리',
        ],
        'hierarchical'      => false,
        'public'            => true,
        'show_in_rest'      => true,
        'rewrite'           => ['slug' => 'store-category'],
        'show_admin_column' => true,
    ]);
}

// ── Admin list column: 지역 표시 ──────────────────────────────────────────────
add_filter('manage_store_posts_columns', function ($cols) {
    $new = [];
    foreach ($cols as $k => $v) {
        $new[$k] = $v;
        if ($k === 'title') {
            $new['store_region']   = '지역';
            $new['store_category'] = '업태';
            $new['store_opened']   = '오픈';
        }
    }
    return $new;
});

add_action('manage_store_posts_custom_column', function ($col, $post_id) {
    if ($col === 'store_region')   echo esc_html(get_post_meta($post_id, '_tc_region', true));
    if ($col === 'store_category') {
        $terms = get_the_terms($post_id, 'store_cat');
        if ($terms && !is_wp_error($terms)) {
            echo esc_html(implode(', ', wp_list_pluck($terms, 'name')));
        }
    }
    if ($col === 'store_opened') echo esc_html(get_post_meta($post_id, '_tc_opened', true));
}, 10, 2);
