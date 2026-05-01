<?php
defined('ABSPATH') || exit;

function tc_pick_evidence(string $keyword, array $articles, int $max = 5): string {
    $k    = strtolower(trim($keyword));
    $out  = [];
    foreach ($articles as $a) {
        $text = strtolower(($a['title'] ?? '') . ' ' . ($a['summary'] ?? ''));
        if (str_contains($text, $k)) {
            $out[] = '- ' . ($a['title'] ?? '') . ' :: ' . mb_substr($a['summary'] ?? '', 0, 180, 'UTF-8');
            if (count($out) >= $max) break;
        }
    }
    return $out ? implode("\n", $out) : '- (해당 키워드 관련 기사 요약이 충분하지 않습니다)';
}

function tc_claude_fnb_one_liner(string $keyword, array $articles, string $query): string {
    $k = trim($keyword);
    if (!$k) return '';

    $day       = current_time('Y-m-d');
    $cache_key = 'tc_claude_' . md5("{$day}:{$query}:{$k}");
    $cached    = get_transient($cache_key);
    if ($cached !== false) return $cached;

    $api_key = trim(get_option('tc_anthropic_api_key', ''));
    if (!$api_key) {
        $fallback = "'{$k}' 관련 움직임이 포착됩니다 — 업계 맥락과 함께 읽어볼 만합니다.";
        set_transient($cache_key, $fallback, DAY_IN_SECONDS);
        return $fallback;
    }

    $evidence = tc_pick_evidence($k, $articles);
    $system   = "너는 F&B(외식업) 전문 독립 미디어 에디터다. 뉴스를 바탕으로 외식업 트렌드 관점의 '에디터 한 줄 평'을 작성한다. 과도한 단정·홍보성 표현은 피하고, 업계 인사이트나 체크포인트를 1문장으로 제시하라. 한국어로 작성하고 40자~80자 사이로 유지하라.";
    $user_msg = "검색 주제: {$query}\n키워드: {$k}\n근거(제목/요약):\n{$evidence}\n\n출력: 에디터 한 줄 평 1문장만.";

    $response = wp_remote_post('https://api.anthropic.com/v1/messages', [
        'headers' => [
            'x-api-key'         => $api_key,
            'anthropic-version' => '2023-06-01',
            'content-type'      => 'application/json',
        ],
        'body'    => wp_json_encode([
            'model'      => 'claude-3-5-sonnet-latest',
            'max_tokens' => 90,
            'system'     => $system,
            'messages'   => [['role' => 'user', 'content' => $user_msg]],
        ]),
        'timeout' => 20,
    ]);

    $fallback = "'{$k}' 흐름은 단기 화제보다 구조적 변화 여부를 먼저 살펴볼 것.";

    if (is_wp_error($response)) {
        set_transient($cache_key, $fallback, DAY_IN_SECONDS);
        return $fallback;
    }

    $body = json_decode(wp_remote_retrieve_body($response), true);
    $text = '';
    foreach ($body['content'] ?? [] as $part) {
        if (($part['type'] ?? '') === 'text') $text .= $part['text'];
    }
    $text = trim(str_replace("\n", ' ', $text));
    $out  = $text ?: $fallback;

    set_transient($cache_key, $out, DAY_IN_SECONDS);
    return $out;
}
