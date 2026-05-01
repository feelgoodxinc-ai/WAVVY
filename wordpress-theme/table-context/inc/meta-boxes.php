<?php
defined('ABSPATH') || exit;

// ── Register meta boxes ───────────────────────────────────────────────────────
add_action('add_meta_boxes', function () {
    add_meta_box(
        'tc_store_info',
        '📋 매장 기본 정보',
        'tc_render_store_info_box',
        'store',
        'normal',
        'high'
    );
    add_meta_box(
        'tc_store_details',
        '🕐 운영 정보',
        'tc_render_store_details_box',
        'store',
        'normal',
        'default'
    );
    add_meta_box(
        'tc_store_editorial',
        '✏️ 에디터 노트 (Table Context)',
        'tc_render_store_editorial_box',
        'store',
        'normal',
        'default'
    );
});

// ── Helper: text field ────────────────────────────────────────────────────────
function tc_meta_field(string $label, string $key, string $desc = '', string $placeholder = '', string $type = 'text'): void {
    global $post;
    $val = esc_attr(get_post_meta($post->ID, $key, true));
    echo "<tr><th style='width:140px;padding:8px 0;vertical-align:top;'><label for='{$key}'>{$label}</label></th><td style='padding:4px 0;'>";
    if ($type === 'textarea') {
        echo "<textarea id='{$key}' name='{$key}' rows='4' style='width:100%;'>" . esc_textarea(get_post_meta($post->ID, $key, true)) . "</textarea>";
    } else {
        echo "<input type='{$type}' id='{$key}' name='{$key}' value='{$val}' placeholder='" . esc_attr($placeholder) . "' style='width:100%;'>";
    }
    if ($desc) echo "<p class='description' style='margin-top:4px;'>{$desc}</p>";
    echo "</td></tr>";
}

// ── Box 1: 기본 정보 ──────────────────────────────────────────────────────────
function tc_render_store_info_box(WP_Post $post): void {
    wp_nonce_field('tc_store_meta_save', 'tc_store_meta_nonce');
    echo "<table style='width:100%;border-collapse:collapse;'>";

    tc_meta_field('영문 이름', '_tc_name_en', '예: Maru Roastery', 'Maru Roastery');
    tc_meta_field('지역', '_tc_region', '예: 서울 성수동', '서울 성수동');
    tc_meta_field('짧은 소개', '_tc_short_desc',
        '카드·목록에 표시되는 한두 줄 요약 (50~80자 권장)',
        '매장의 핵심을 한 문장으로',
        'textarea'
    );
    tc_meta_field('하이라이트', '_tc_highlight',
        '★ 표시와 함께 보여지는 이 매장만의 핵심 포인트',
        '예: 매일 직로스팅 싱글오리진 커피'
    );

    echo "</table>";
    echo "<p style='margin-top:12px;color:#888;font-size:12px;'>※ 본문(아래 에디터)에는 매장 상세 소개글을 자유롭게 작성하세요.</p>";
}

// ── Box 2: 운영 정보 ──────────────────────────────────────────────────────────
function tc_render_store_details_box(WP_Post $post): void {
    echo "<table style='width:100%;border-collapse:collapse;'>";

    tc_meta_field('오픈 연도', '_tc_opened', '', '2022');
    tc_meta_field('좌석 수', '_tc_seats', '숫자만 입력. 예: 18', '18', 'number');
    tc_meta_field('운영 시간', '_tc_hours',
        '예: 화–일 10:00–19:00 (월 휴무)',
        '화–일 10:00–19:00 (월 휴무)'
    );
    tc_meta_field('가격대', '_tc_price_range',
        '예: 6,000–12,000원',
        '6,000–12,000원'
    );

    echo "</table>";
}

// ── Box 3: 에디터 노트 ────────────────────────────────────────────────────────
function tc_render_store_editorial_box(WP_Post $post): void {
    $val = get_post_meta($post->ID, '_tc_editor_note', true);
    echo "<p style='margin-bottom:8px;color:#555;font-size:13px;'>에디터의 관점에서 이 매장을 한두 문장으로 평가합니다. 상세 페이지에 '에디터 노트'로 표시됩니다.</p>";
    echo "<textarea name='_tc_editor_note' rows='4' style='width:100%;'>" . esc_textarea($val) . "</textarea>";
    echo "<p class='description'>예: 공간과 재료의 맥락이 일치하는 베이커리. 북촌이라는 장소가 빵의 방향성과 자연스럽게 이어진다.</p>";
}

// ── Save meta ─────────────────────────────────────────────────────────────────
add_action('save_post_store', function (int $post_id): void {
    if (!isset($_POST['tc_store_meta_nonce'])) return;
    if (!wp_verify_nonce($_POST['tc_store_meta_nonce'], 'tc_store_meta_save')) return;
    if (defined('DOING_AUTOSAVE') && DOING_AUTOSAVE) return;
    if (!current_user_can('edit_post', $post_id)) return;

    $text_fields = [
        '_tc_name_en', '_tc_region', '_tc_short_desc',
        '_tc_highlight', '_tc_opened', '_tc_hours',
        '_tc_price_range', '_tc_editor_note',
    ];
    foreach ($text_fields as $field) {
        if (isset($_POST[$field])) {
            update_post_meta($post_id, $field, sanitize_textarea_field($_POST[$field]));
        }
    }
    if (isset($_POST['_tc_seats'])) {
        update_post_meta($post_id, '_tc_seats', absint($_POST['_tc_seats']));
    }
});

// ── Helper for templates ───────────────────────────────────────────────────────
function tc_get_store_meta(int $post_id): array {
    return [
        'name_en'     => get_post_meta($post_id, '_tc_name_en', true),
        'region'      => get_post_meta($post_id, '_tc_region', true),
        'short_desc'  => get_post_meta($post_id, '_tc_short_desc', true),
        'highlight'   => get_post_meta($post_id, '_tc_highlight', true),
        'opened'      => get_post_meta($post_id, '_tc_opened', true),
        'seats'       => get_post_meta($post_id, '_tc_seats', true),
        'hours'       => get_post_meta($post_id, '_tc_hours', true),
        'price_range' => get_post_meta($post_id, '_tc_price_range', true),
        'editor_note' => get_post_meta($post_id, '_tc_editor_note', true),
        'category'    => tc_get_store_category($post_id),
        'tags'        => tc_get_store_tags($post_id),
    ];
}

function tc_get_store_category(int $post_id): string {
    $terms = get_the_terms($post_id, 'store_cat');
    if (!$terms || is_wp_error($terms)) return '';
    return $terms[0]->name;
}

function tc_get_store_tags(int $post_id): array {
    $terms = get_the_terms($post_id, 'post_tag');
    if (!$terms || is_wp_error($terms)) return [];
    return wp_list_pluck($terms, 'name');
}

function tc_store_icon(string $category): string {
    if (str_contains($category, '커피') || str_contains($category, '로스터리')) return '☕';
    if (str_contains($category, '와인') || str_contains($category, '비스트로')) return '🍷';
    if (str_contains($category, '베이커리')) return '🍞';
    if (str_contains($category, '이자카야')) return '🍶';
    return '🍽';
}
