<?php
defined('ABSPATH') || exit;

// ── 카테고리 목록 수집 ─────────────────────────────────────────────────────────
$all_cats = get_terms([
    'taxonomy'   => 'store_cat',
    'hide_empty' => true,
    'orderby'    => 'count',
    'order'      => 'DESC',
]);

get_header();
?>

<div class="tc-masthead">
  <div class="tc-masthead__inner">
    <span class="tc-label">Store Archive</span>
    <h1 class="tc-masthead__title">독립 매장 아카이브</h1>
    <p class="tc-masthead__desc">
      Table Context가 직접 기록한 한국의 독립 F&amp;B 매장.<br>
      공간의 철학과 작동 방식을 담습니다.
    </p>
  </div>
</div>

<!-- 카테고리 필터 -->
<div class="tc-filter-row" id="filterRow">
  <span class="tc-filter-label">카테고리</span>
  <button class="tc-filter-chip on" data-cat="all" type="button">전체</button>
  <?php if (!is_wp_error($all_cats)) : ?>
    <?php foreach ($all_cats as $cat) : ?>
      <button class="tc-filter-chip"
              data-cat="<?php echo esc_attr($cat->slug); ?>"
              type="button">
        <?php echo esc_html($cat->name); ?>
        <span class="tc-filter-chip__count"><?php echo (int) $cat->count; ?></span>
      </button>
    <?php endforeach; ?>
  <?php endif; ?>
</div>

<div class="tc-wrap">
  <p class="tc-count-label js-count-label">
    <?php echo have_posts() ? sprintf('%d개 매장', $wp_query->found_posts) : '0개 매장'; ?>
  </p>

  <div class="tc-stores-grid tc-stores-grid--wide" id="storesGrid">
    <?php if (have_posts()) : ?>
      <?php while (have_posts()) : the_post();
        $meta   = tc_get_store_meta(get_the_ID());
        $icon   = tc_store_icon($meta['category']);
        $cats   = get_the_terms(get_the_ID(), 'store_cat');
        $cat_slugs = (!is_wp_error($cats) && $cats) ? implode(' ', wp_list_pluck($cats, 'slug')) : '';
      ?>
        <a href="<?php the_permalink(); ?>"
           class="tc-store-card js-store-card"
           data-cat="<?php echo esc_attr($cat_slugs); ?>">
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
            <?php if ($meta['name_en']) : ?>
              <div class="tc-store-card__name-en"><?php echo esc_html($meta['name_en']); ?></div>
            <?php endif; ?>
            <?php if ($meta['short_desc']) : ?>
              <div class="tc-store-card__desc"><?php echo esc_html($meta['short_desc']); ?></div>
            <?php else : ?>
              <div class="tc-store-card__desc"><?php the_excerpt(); ?></div>
            <?php endif; ?>
            <?php if ($meta['highlight']) : ?>
              <div class="tc-store-card__highlight">★ <?php echo esc_html($meta['highlight']); ?></div>
            <?php endif; ?>
            <?php if ($meta['tags']) : ?>
              <div class="tc-store-card__tags">
                <?php foreach (array_slice($meta['tags'], 0, 4) as $tag) : ?>
                  <span class="tc-store-tag"><?php echo esc_html($tag); ?></span>
                <?php endforeach; ?>
              </div>
            <?php endif; ?>
            <span class="tc-store-card__link">자세히 보기 →</span>
          </div>
        </a>
      <?php endwhile; ?>
    <?php else : ?>
      <div class="tc-empty">등록된 매장이 없습니다.</div>
    <?php endif; ?>
  </div>

  <?php
  // 페이지네이션
  $pagination = paginate_links(['type' => 'array', 'prev_text' => '← 이전', 'next_text' => '다음 →']);
  if ($pagination) :
  ?>
    <div class="tc-pagination">
      <?php foreach ($pagination as $p) : ?>
        <?php echo $p; ?>
      <?php endforeach; ?>
    </div>
  <?php endif; ?>

</div>

<?php get_footer(); ?>
