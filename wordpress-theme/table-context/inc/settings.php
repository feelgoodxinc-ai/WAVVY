<?php
defined('ABSPATH') || exit;

// ── Admin settings page ───────────────────────────────────────────────────────
add_action('admin_menu', function () {
    add_options_page(
        'Table Context 설정',
        'Table Context',
        'manage_options',
        'table-context-settings',
        'tc_render_settings_page'
    );
});

add_action('admin_init', function () {
    register_setting('tc_settings_group', 'tc_news_query',       ['sanitize_callback' => 'sanitize_text_field', 'default' => '외식업 트렌드']);
    register_setting('tc_settings_group', 'tc_news_source',      ['sanitize_callback' => 'sanitize_text_field', 'default' => 'auto']);
    register_setting('tc_settings_group', 'tc_anthropic_api_key',['sanitize_callback' => 'sanitize_text_field', 'default' => '']);
    register_setting('tc_settings_group', 'tc_naver_client_id',  ['sanitize_callback' => 'sanitize_text_field', 'default' => '']);
    register_setting('tc_settings_group', 'tc_naver_client_secret', ['sanitize_callback' => 'sanitize_text_field', 'default' => '']);

    add_settings_section('tc_news_section',  '뉴스 설정',  '__return_false', 'table-context-settings');
    add_settings_section('tc_api_section',   'API 연동',   '__return_false', 'table-context-settings');

    add_settings_field('tc_news_query', '기본 검색어', function () {
        $val = esc_attr(get_option('tc_news_query', '외식업 트렌드'));
        echo "<input type='text' name='tc_news_query' value='{$val}' class='regular-text'>";
        echo "<p class='description'>홈페이지 뉴스 피드에 사용할 검색어. 예: <code>외식업 트렌드</code>, <code>카페 레스토랑</code></p>";
    }, 'table-context-settings', 'tc_news_section');

    add_settings_field('tc_news_source', '뉴스 소스', function () {
        $val = get_option('tc_news_source', 'auto');
        $opts = ['auto' => '자동 (네이버 키 있으면 네이버, 없으면 Google)', 'google' => 'Google News RSS', 'naver' => '네이버 뉴스 API'];
        echo "<select name='tc_news_source'>";
        foreach ($opts as $k => $label) {
            $selected = selected($val, $k, false);
            echo "<option value='{$k}' {$selected}>{$label}</option>";
        }
        echo "</select>";
    }, 'table-context-settings', 'tc_news_section');

    add_settings_field('tc_anthropic_api_key', 'Anthropic API Key', function () {
        $val = esc_attr(get_option('tc_anthropic_api_key', ''));
        echo "<input type='password' name='tc_anthropic_api_key' value='{$val}' class='regular-text'>";
        echo "<p class='description'>Claude AI 에디터 한 줄 평 생성에 사용. 없으면 기본 문구로 대체됩니다.</p>";
    }, 'table-context-settings', 'tc_api_section');

    add_settings_field('tc_naver_client_id', '네이버 Client ID', function () {
        $val = esc_attr(get_option('tc_naver_client_id', ''));
        echo "<input type='text' name='tc_naver_client_id' value='{$val}' class='regular-text'>";
        echo "<p class='description'>네이버 개발자센터에서 발급한 Client ID</p>";
    }, 'table-context-settings', 'tc_api_section');

    add_settings_field('tc_naver_client_secret', '네이버 Client Secret', function () {
        $val = esc_attr(get_option('tc_naver_client_secret', ''));
        echo "<input type='password' name='tc_naver_client_secret' value='{$val}' class='regular-text'>";
    }, 'table-context-settings', 'tc_api_section');
});

function tc_render_settings_page(): void {
    if (!current_user_can('manage_options')) return;
    ?>
    <div class="wrap">
        <h1>Table Context 설정</h1>
        <?php settings_errors('tc_settings_group'); ?>
        <form method="post" action="options.php">
            <?php
            settings_fields('tc_settings_group');
            do_settings_sections('table-context-settings');
            submit_button('설정 저장');
            ?>
        </form>

        <hr>
        <h2>뉴스 캐시 초기화</h2>
        <p>뉴스 피드가 업데이트되지 않을 때 아래 버튼을 누르세요 (30분마다 자동 갱신).</p>
        <?php
        if (isset($_POST['tc_clear_cache']) && check_admin_referer('tc_clear_cache_nonce')) {
            global $wpdb;
            $wpdb->query("DELETE FROM {$wpdb->options} WHERE option_name LIKE '_transient_tc_%' OR option_name LIKE '_transient_timeout_tc_%'");
            echo '<div class="notice notice-success"><p>캐시가 초기화됐습니다.</p></div>';
        }
        ?>
        <form method="post">
            <?php wp_nonce_field('tc_clear_cache_nonce'); ?>
            <input type="hidden" name="tc_clear_cache" value="1">
            <button type="submit" class="button">캐시 초기화</button>
        </form>
    </div>
    <?php
}
