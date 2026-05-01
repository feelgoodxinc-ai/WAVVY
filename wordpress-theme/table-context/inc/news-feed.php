<?php
defined('ABSPATH') || exit;

// ── F&B 용어 사전 ─────────────────────────────────────────────────────────────
function tc_get_fnb_terms(): array {
    return [
        '외식업', '레스토랑', '카페', '베이커리', '바', '이자카야', '비스트로',
        '브런치', '오마카세', '다이닝', '파인다이닝', '캐주얼다이닝', '주점',
        '팝업', '팝업스토어', '푸드테크', '배달', '로컬', '비건', '채식',
        '유기농', '스페셜티', '로스터리', '내추럴와인', '소믈리에', '발효',
        '셰프', '창업', '폐업', '임대료', '프랜차이즈', '독립', '매장',
        '커피', '와인', '칵테일', '주류', '음료', '막걸리', '사케',
        '미슐랭', '오픈', '신메뉴', '예약', '코스',
        '배달의민족', '쿠팡이츠', '요기요',
    ];
}

function tc_get_stopwords_ko(): array {
    return [
        '관련', '오늘', '이번', '내년', '지난', '최근', '기자', '단독', '속보',
        '분석', '뉴스', '이슈', '정부', '한국', '미국', '중국', '일본', '유럽',
        '대통령', '위원회', '기업', '대표', '가능', '확인', '공개', '발표',
        '기준', '대비', '수준', '이상', '이하', '반면', '위해', '통해', '따라',
        '대한', '에서', '으로', '하고', '했다', '한다', '음식', '식품',
    ];
}

function tc_get_stopwords_en(): array {
    return [
        'the', 'and', 'for', 'with', 'from', 'this', 'that', 'into', 'over',
        'will', 'are', 'was', 'were', 'has', 'have', 'had', 'its', 'their',
        'they', 'you', 'your', 'more', 'less', 'than', 'after', 'before',
        'amid', 'says', 'said',
    ];
}

// ── Tokenizer (한글 2자+, 영문 3자+) ─────────────────────────────────────────
function tc_tokenize(string $text): array {
    if (!$text) return [];
    preg_match_all('/[가-힣]{2,}|[A-Za-z]{3,}/u', $text, $matches);
    $tokens      = $matches[0];
    $stopwords_ko = tc_get_stopwords_ko();
    $stopwords_en = tc_get_stopwords_en();
    $out = [];
    foreach ($tokens as $t) {
        if (preg_match('/^[A-Za-z]{3,}$/', $t)) {
            $low = strtolower($t);
            if (in_array($low, $stopwords_en, true)) continue;
            $out[] = $low;
        } else {
            if (in_array($t, $stopwords_ko, true)) continue;
            $out[] = $t;
        }
    }
    return $out;
}

function tc_keyword_score(string $token, int $count): float {
    if (!$token) return 0.0;
    if (in_array($token, tc_get_stopwords_ko(), true) || in_array(strtolower($token), tc_get_stopwords_en(), true)) return 0.0;

    $base         = (float) $count;
    $len          = mb_strlen($token, 'UTF-8');
    $length_boost = 1.0 + min(0.25, max(0.0, ($len - 2) * 0.06));
    $fnb_boost    = 1.0;

    if (in_array($token, tc_get_fnb_terms(), true)) {
        $fnb_boost = 2.2;
    }
    foreach (['카페', '레스토랑', '배달', '외식', '커피', '와인', '셰프', '팝업', '오마카세', '베이커리'] as $k) {
        if (mb_strpos($token, $k, 0, 'UTF-8') !== false) {
            $fnb_boost = max($fnb_boost, 1.7);
            break;
        }
    }
    return $base * $length_boost * $fnb_boost;
}

function tc_extract_top_keywords(array $articles, int $top_n = 5): array {
    $parts = array_map(fn($a) => ($a['title'] ?? '') . ' ' . ($a['summary'] ?? ''), $articles);
    $tokens = tc_tokenize(implode(' ', $parts));

    $counts = [];
    foreach ($tokens as $t) {
        $counts[$t] = ($counts[$t] ?? 0) + 1;
    }

    $scored = [];
    foreach ($counts as $w => $c) {
        $s = tc_keyword_score($w, $c);
        if ($s <= 0) continue;
        $scored[] = ['word' => $w, 'count' => $c, 'score' => $s];
    }
    usort($scored, fn($a, $b) => $b['score'] <=> $a['score'] ?: $b['count'] <=> $a['count']);

    return array_map(function ($item) {
        $item['score'] = round($item['score'], 2);
        return $item;
    }, array_slice($scored, 0, $top_n));
}

// ── HTML 제거 ─────────────────────────────────────────────────────────────────
function tc_clean(string $text): string {
    $text = wp_strip_all_tags($text);
    $text = html_entity_decode($text, ENT_QUOTES | ENT_HTML5, 'UTF-8');
    return trim(preg_replace('/\s+/', ' ', $text));
}

// ── Google News RSS ───────────────────────────────────────────────────────────
function tc_fetch_google_rss(string $query, int $limit = 10): array {
    $url = 'https://news.google.com/rss/search?' . http_build_query([
        'q'    => $query . ' when:3d',
        'hl'   => 'ko',
        'gl'   => 'KR',
        'ceid' => 'KR:ko',
    ]);

    $feed = fetch_feed($url);
    if (is_wp_error($feed)) return [];

    $articles = [];
    foreach ($feed->get_items(0, $limit) as $item) {
        $title     = tc_clean($item->get_title() ?? '');
        $summary   = tc_clean($item->get_description() ?? '');
        $link      = $item->get_permalink() ?? '';
        $published = $item->get_date('Y.m.d H:i') ?? '';
        $source    = '';

        if (str_contains($title, ' - ')) {
            $parts        = explode(' - ', $title);
            $maybe_source = array_pop($parts);
            $maybe_title  = implode(' - ', $parts);
            if (mb_strlen($maybe_title) >= 4 && mb_strlen($maybe_source) <= 30) {
                $title  = trim($maybe_title);
                $source = trim($maybe_source);
            }
        }

        $articles[] = compact('title', 'summary', 'link', 'source', 'published');
        $articles[array_key_last($articles)]['url'] = $link;
    }
    return $articles;
}

// ── Naver News API ────────────────────────────────────────────────────────────
function tc_fetch_naver_news(string $query, int $limit = 10): array {
    $client_id     = get_option('tc_naver_client_id', '');
    $client_secret = get_option('tc_naver_client_secret', '');
    if (!$client_id || !$client_secret) return [];

    $response = wp_remote_get(
        'https://openapi.naver.com/v1/search/news.json?' . http_build_query(['query' => $query, 'display' => $limit, 'sort' => 'sim']),
        ['headers' => ['X-Naver-Client-Id' => $client_id, 'X-Naver-Client-Secret' => $client_secret], 'timeout' => 12]
    );

    if (is_wp_error($response)) return [];
    $data = json_decode(wp_remote_retrieve_body($response), true);

    return array_map(fn($it) => [
        'title'     => tc_clean($it['title'] ?? ''),
        'summary'   => tc_clean($it['description'] ?? ''),
        'url'       => $it['originallink'] ?? $it['link'] ?? '',
        'source'    => '네이버 뉴스',
        'published' => $it['pubDate'] ?? '',
    ], array_slice($data['items'] ?? [], 0, $limit));
}

// ── 메인 fetch 함수 (캐싱 포함) ───────────────────────────────────────────────
function tc_fetch_articles(string $query, int $limit = 10): array {
    $cache_key = 'tc_news_' . md5($query . $limit);
    $cached    = get_transient($cache_key);
    if ($cached !== false) return $cached;

    $source_setting = get_option('tc_news_source', 'auto');
    $has_naver      = get_option('tc_naver_client_id') && get_option('tc_naver_client_secret');

    $use_naver = ($source_setting === 'naver') || ($source_setting === 'auto' && $has_naver);

    if ($use_naver) {
        $articles = tc_fetch_naver_news($query, $limit);
        $source   = 'naver';
        if (!$articles) { $articles = tc_fetch_google_rss($query, $limit); $source = 'google'; }
    } else {
        $articles = tc_fetch_google_rss($query, $limit);
        $source   = 'google';
        if (!$articles && $has_naver) { $articles = tc_fetch_naver_news($query, $limit); $source = 'naver'; }
    }

    $result = ['source' => $source, 'articles' => $articles];
    set_transient($cache_key, $result, 30 * MINUTE_IN_SECONDS);
    return $result;
}
