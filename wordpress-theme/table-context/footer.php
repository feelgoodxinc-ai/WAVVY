<footer class="tc-footer">
  <div class="tc-footer__inner">
    <div class="tc-footer__brand">
      <div class="tc-footer__wordmark">Table Context</div>
      <p>F&B trends, restaurant strategy, and independent dining stories.<br>
         한국과 해외 외식업 트렌드 및 독립 매장의 작동 방식을 기록합니다.</p>
    </div>
    <nav class="tc-footer__nav">
      <a href="<?php echo esc_url(home_url('/')); ?>">트렌드 뉴스</a>
      <a href="<?php echo esc_url(get_post_type_archive_link('store')); ?>">매장 아카이브</a>
      <a href="<?php echo esc_url(home_url('/about')); ?>">소개</a>
    </nav>
  </div>
  <div class="tc-footer__bottom">
    © <?php echo date('Y'); ?> Table Context · An independent F&amp;B media archive
  </div>
</footer>

<?php wp_footer(); ?>
</body>
</html>
