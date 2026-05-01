<?php
defined('ABSPATH') || exit;

get_header();
the_post();

$meta  = tc_get_store_meta(get_the_ID());
$icon  = tc_store_icon($meta['category']);
?>

<div class="tc-store-hero">

  <!-- Breadcrumb -->
  <div class="tc-breadcrumb">
    <a href="<?php echo esc_url(home_url('/')); ?>">홈</a>
    <span>›</span>
    <a href="<?php echo esc_url(get_post_type_archive_link('store')); ?>">매장 아카이브</a>
    <span>›</span>
    <span><?php the_title(); ?></span>
  </div>

  <div class="tc-store-hero__layout">

    <!-- Left: 핵심 정보 -->
    <div class="tc-store-hero__left">
      <?php if ($meta['category']) : ?>
        <div class="tc-store-hero__cat"><?php echo esc_html($meta['category']); ?></div>
      <?php endif; ?>

      <h1 class="tc-store-hero__name"><?php the_title(); ?></h1>

      <?php if ($meta['name_en']) : ?>
        <div class="tc-store-hero__name-en"><?php echo esc_html($meta['name_en']); ?></div>
      <?php endif; ?>

      <?php if ($meta['region']) : ?>
        <div class="tc-store-hero__region">📍 <?php echo esc_html($meta['region']); ?></div>
      <?php endif; ?>

      <?php if ($meta['short_desc']) : ?>
        <p class="tc-store-hero__short"><?php echo esc_html($meta['short_desc']); ?></p>
      <?php endif; ?>

      <?php if ($meta['highlight']) : ?>
        <div class="tc-store-hero__highlight">★ <?php echo esc_html($meta['highlight']); ?></div>
      <?php endif; ?>

      <?php if ($meta['tags']) : ?>
        <div class="tc-store-hero__tags">
          <?php foreach ($meta['tags'] as $tag) : ?>
            <span class="tc-hero-tag"># <?php echo esc_html($tag); ?></span>
          <?php endforeach; ?>
        </div>
      <?php endif; ?>
    </div>

    <!-- Right: 운영 정보 카드 -->
    <div class="tc-info-card">
      <div class="tc-info-card__head">매장 정보</div>
      <div class="tc-info-card__rows">
        <?php if ($meta['opened']) : ?>
          <div class="tc-info-row">
            <span class="tc-info-row__label">오픈</span>
            <span class="tc-info-row__val"><?php echo esc_html($meta['opened']); ?>년</span>
          </div>
        <?php endif; ?>
        <?php if ($meta['region']) : ?>
          <div class="tc-info-row">
            <span class="tc-info-row__label">위치</span>
            <span class="tc-info-row__val"><?php echo esc_html($meta['region']); ?></span>
          </div>
        <?php endif; ?>
        <?php if ($meta['hours']) : ?>
          <div class="tc-info-row">
            <span class="tc-info-row__label">운영</span>
            <span class="tc-info-row__val"><?php echo esc_html($meta['hours']); ?></span>
          </div>
        <?php endif; ?>
        <?php if ($meta['seats']) : ?>
          <div class="tc-info-row">
            <span class="tc-info-row__label">좌석</span>
            <span class="tc-info-row__val"><?php echo esc_html($meta['seats']); ?>석</span>
          </div>
        <?php endif; ?>
        <?php if ($meta['price_range']) : ?>
          <div class="tc-info-row">
            <span class="tc-info-row__label">가격대</span>
            <span class="tc-info-row__val"><?php echo esc_html($meta['price_range']); ?></span>
          </div>
        <?php endif; ?>
      </div>
    </div>

  </div><!-- /hero layout -->
</div><!-- /store-hero -->

<!-- Main content -->
<div class="tc-wrap tc-store-wrap">

  <div class="tc-store-main">

    <!-- 대표 이미지 -->
    <?php if (has_post_thumbnail()) : ?>
      <div class="tc-store-thumb-full">
        <?php the_post_thumbnail('large'); ?>
      </div>
    <?php endif; ?>

    <!-- 매장 소개 본문 -->
    <?php if (have_posts()) : // reset loop for content ?>
    <?php endif; ?>
    <?php
    $content = get_the_content();
    if ($content) :
    ?>
      <div class="tc-store-section">
        <h3>매장 소개</h3>
        <div class="tc-store-prose">
          <?php the_content(); ?>
        </div>
      </div>
    <?php endif; ?>

    <!-- 에디터 노트 -->
    <?php if ($meta['editor_note']) : ?>
      <div class="tc-store-section">
        <h3>에디터 노트</h3>
        <div class="tc-editor-note">
          <span class="tc-editor-note__label">Editor's Note — Table Context</span>
          <p><?php echo esc_html($meta['editor_note']); ?></p>
        </div>
      </div>
    <?php endif; ?>

  </div><!-- /store-main -->

  <div class="tc-store-sidebar">
    <a href="<?php echo esc_url(get_post_type_archive_link('store')); ?>"
       class="tc-back-btn">← 매장 목록으로</a>
  </div>

</div><!-- /tc-wrap -->

<?php get_footer(); ?>
