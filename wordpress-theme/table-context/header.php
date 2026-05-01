<!doctype html>
<html <?php language_attributes(); ?>>
<head>
  <meta charset="<?php bloginfo('charset'); ?>">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>

<nav class="tc-nav">
  <a href="<?php echo esc_url(home_url('/')); ?>" class="tc-nav__brand">
    <span class="tc-nav__wordmark">Table Context</span>
    <span class="tc-nav__sub">테이블 컨텍스트</span>
  </a>
  <div class="tc-nav__links">
    <a href="<?php echo esc_url(home_url('/')); ?>"
       class="<?php echo is_front_page() ? 'active' : ''; ?>">트렌드</a>
    <a href="<?php echo esc_url(get_post_type_archive_link('store')); ?>"
       class="<?php echo is_post_type_archive('store') || is_singular('store') ? 'active' : ''; ?>">매장</a>
    <a href="<?php echo esc_url(home_url('/about')); ?>">소개</a>
  </div>
</nav>
