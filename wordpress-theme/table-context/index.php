<?php
// Fallback template — WordPress requires this file to exist.
get_header();
?>
<div class="wrap" style="padding:80px 24px;text-align:center;color:var(--text2);">
  <p>콘텐츠를 찾을 수 없습니다.</p>
  <a href="<?php echo esc_url(home_url('/')); ?>" style="color:var(--amber);">홈으로 돌아가기</a>
</div>
<?php get_footer(); ?>
