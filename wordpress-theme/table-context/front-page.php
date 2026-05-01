<?php
defined('ABSPATH') || exit;

// ── Data ──────────────────────────────────────────────────────────────────────
$query      = isset($_GET['q']) ? sanitize_text_field(wp_unslash($_GET['q'])) : get_option('tc_news_query', '외식업 트렌드');
$news_data  = tc_fetch_articles($query, 10);
$articles   = $news_data['articles'];
$source     = $news_data['source'];
$keywords   = tc_extract_top_keywords($articles, 5);

foreach ($keywords as &$kw) {
    $kw['one_liner'] = tc_claude_fnb_one_liner($kw['word'], $articles, $query);
}
unset($kw);

$spotlight = new WP_Query([
    'post_type'      => 'store',
    'posts_per_page' => 3,
    'orderby'        => 'date',
    'order'          => 'DESC',
    'post_status'    => 'publish',
]);

$source_label = $source === 'naver' ? '네이버 뉴스' : 'Google News';
$updated_at   = current_time('Y-m-d H:i');

get_header();
?>

<!-- MASTHEAD -->
<div class="tc-masthead">
  <div class="tc-masthead__inner">
    <span class="tc-label">An independent F&amp;B media archive</span>
    <h1 class="tc-masthead__title">외식업 트렌드와 독립 매장의<br>작동 방식을 기록합니다.</h1>
    <div class="tc-masthead__meta">
      <span>업데이트: <?php echo esc_html($updated_at); ?></span>
      <span class="dot">·</span>
      <span>소스: <?php echo esc_html($source_label); ?></span>
      <span class="dot">·</span>
      <span>검색어: <?php echo esc_html($query); ?></span>
    </div>
    <form class="tc-search" method="get" action="<?php echo esc_url(home_url('/')); ?>">
      <input class="tc-search__input" type="text" name="q"
             value="<?php echo esc_attr($query); ?>"
             placeholder="외식업 트렌드, 카페, 배달…">
      <button class="tc-search__btn" type="submit">검색</button>
    </form>
  </div>
</div>

<div class="tc-wrap">

  <!-- KEYWORDS -->
  <div class="tc-section-hd">
    <h2>이주의 F&amp;B 키워드</h2>
    <span class="tc-section-hd__hint">기사 전체에서 추출한 핵심어 · 클릭하면 기사 필터</span>
  </div>

  <div class="tc-keywords" id="keywordsWrap">
    <?php if ($keywords) : ?>
      <?php foreach ($keywords as $kw) : ?>
        <div class="tc-kw" role="button" tabindex="0"
             data-keyword="<?php echo esc_attr($kw['word']); ?>">
          <div class="tc-kw__word"><?php echo esc_html($kw['word']); ?></div>
          <div class="tc-kw__count"><?php echo esc_html($kw['count']); ?>회 등장 · 점수 <?php echo esc_html($kw['score']); ?></div>
          <div class="tc-kw__one">
            <span class="tc-kw__label">Editor</span><br>
            <?php echo esc_html($kw['one_liner']); ?>
          </div>
        </div>
      <?php endforeach; ?>
    <?php else : ?>
      <div class="tc-kw" style="grid-column:1/-1;">
        <div class="tc-kw__word">키워드 없음</div>
        <div class="tc-kw__count">뉴스를 가져오지 못했거나 본문이 비어 있습니다</div>
      </div>
    <?php endif; ?>
  </div>

  <!-- ARTICLES -->
  <div class="tc-section-hd">
    <h2>최신 F&amp;B 뉴스</h2>
    <span class="tc-section-hd__hint">
      <?php echo $source === 'naver' ? '관련도 순' : 'Google News 상위 노출 순'; ?>
    </span>
  </div>

  <div class="tc-articles">
    <div class="tc-articles__head">
      <h3>뉴스 피드 — <?php echo esc_html($query); ?></h3>
      <span class="tc-articles__sub"><?php echo count($articles); ?>건 수집</span>
    </div>

    <div class="tc-filterbar js-filterbar" style="display:none;">
      <div class="tc-filterbar__left">
        <span class="tc-filterchip js-active-chip"></span>
        <button class="tc-filterclear js-filter-clear" type="button">필터 해제</button>
      </div>
      <span class="tc-matchcount js-match-count"></span>
    </div>

    <?php if ($articles) : ?>
      <?php foreach ($articles as $i => $a) : ?>
        <article class="tc-article js-article"
                 data-text="<?php echo esc_attr(strtolower(($a['title'] ?? '') . ' ' . ($a['summary'] ?? ''))); ?>">
          <div class="tc-article__row">
            <div class="tc-article__rank"><?php echo $i + 1; ?></div>
            <div class="tc-article__body">
              <p class="tc-article__title">
                <a href="<?php echo esc_url($a['url'] ?? '#'); ?>"
                   target="_blank" rel="noreferrer noopener">
                  <?php echo esc_html($a['title'] ?? ''); ?>
                </a>
              </p>
              <?php if (!empty($a['summary'])) : ?>
                <p class="tc-article__summary"><?php echo esc_html($a['summary']); ?></p>
              <?php endif; ?>
              <div class="tc-article__meta">
                <?php if (!empty($a['source'])) : ?>
                  <span class="tc-tag"><?php echo esc_html($a['source']); ?></span>
                <?php endif; ?>
                <?php if (!empty($a['published'])) : ?>
                  <span class="tc-tag"><?php echo esc_html($a['published']); ?></span>
                <?php endif; ?>
              </div>
            </div>
          </div>
        </article>
      <?php endforeach; ?>
    <?php else : ?>
      <div class="tc-article">
        <p class="tc-article__summary">
          뉴스를 가져오지 못했습니다. 잠시 후 새로고침하거나 관리자 설정을 확인해 주세요.
        </p>
      </div>
    <?php endif; ?>
  </div>

  <!-- STORE SPOTLIGHT -->
  <?php if ($spotlight->have_posts()) : ?>
    <div class="tc-section-hd">
      <h2>매장 스포트라이트</h2>
      <a href="<?php echo esc_url(get_post_type_archive_link('store')); ?>"
         class="tc-section-hd__link">전체 보기 →</a>
    </div>

    <div class="tc-stores-grid">
      <?php while ($spotlight->have_posts()) : $spotlight->the_post();
        $meta     = tc_get_store_meta(get_the_ID());
        $icon     = tc_store_icon($meta['category']);
        $store_url = get_permalink();
      ?>
        <a href="<?php echo esc_url($store_url); ?>" class="tc-store-card">
          <div class="tc-store-card__thumb">
            <?php if (has_post_thumbnail()) : ?>
              <?php the_post_thumbnail('medium', ['class' => 'tc-store-card__img']); ?>
            <?php else : ?>
              <span class="tc-store-card__icon"><?php echo $icon; ?></span>
            <?php endif; ?>
            <?php if ($meta['category']) : ?>
              <span class="tc-store-card__badge"><?php echo esc_html($meta['category']); ?></span>
            <?php endif; ?>
          </div>
          <div class="tc-store-card__body">
            <?php if ($meta['region']) : ?>
              <div class="tc-store-card__region"><?php echo esc_html($meta['region']); ?></div>
            <?php endif; ?>
            <div class="tc-store-card__name"><?php the_title(); ?></div>
            <?php if ($meta['short_desc']) : ?>
              <div class="tc-store-card__desc"><?php echo esc_html($meta['short_desc']); ?></div>
            <?php else : ?>
              <div class="tc-store-card__desc"><?php the_excerpt(); ?></div>
            <?php endif; ?>
            <?php if ($meta['tags']) : ?>
              <div class="tc-store-card__tags">
                <?php foreach (array_slice($meta['tags'], 0, 3) as $tag) : ?>
                  <span class="tc-store-tag"><?php echo esc_html($tag); ?></span>
                <?php endforeach; ?>
              </div>
            <?php endif; ?>
            <span class="tc-store-card__link">자세히 보기 →</span>
          </div>
        </a>
      <?php endwhile; wp_reset_postdata(); ?>
    </div>

    <div class="tc-all-stores">
      <a href="<?php echo esc_url(get_post_type_archive_link('store')); ?>"
         class="tc-all-stores__btn">매장 아카이브 전체 보기 →</a>
    </div>
  <?php endif; ?>

</div><!-- /tc-wrap -->

<?php get_footer(); ?>
