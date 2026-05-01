(function () {
  'use strict';

  // ── 홈: 키워드 필터 ──────────────────────────────────────────────────────────
  var kwNodes   = Array.from(document.querySelectorAll('[data-keyword]'));
  var articles  = Array.from(document.querySelectorAll('.js-article'));
  var filterbar = document.querySelector('.js-filterbar');
  var chipEl    = document.querySelector('.js-active-chip');
  var countEl   = document.querySelector('.js-match-count');
  var clearBtn  = document.querySelector('.js-filter-clear');

  if (kwNodes.length && articles.length) {
    function setActive(keyword) {
      var k      = (keyword || '').trim();
      var active = k.length > 0;

      kwNodes.forEach(function (n) {
        n.classList.toggle('active', active && n.dataset.keyword === k);
      });

      var shown = 0;
      if (active) {
        var needle = k.toLowerCase();
        articles.forEach(function (a) {
          var ok = (a.dataset.text || '').indexOf(needle) !== -1;
          a.classList.toggle('js-hidden', !ok);
          if (ok) shown++;
        });
        if (filterbar) filterbar.style.display = '';
        if (chipEl)    chipEl.textContent  = '키워드: ' + k;
        if (countEl)   countEl.textContent = shown + '건 일치';
      } else {
        articles.forEach(function (a) { a.classList.remove('js-hidden'); });
        if (filterbar) filterbar.style.display = 'none';
        if (chipEl)    chipEl.textContent  = '';
        if (countEl)   countEl.textContent = '';
      }
    }

    kwNodes.forEach(function (n) {
      function handler() {
        setActive(n.classList.contains('active') ? '' : n.dataset.keyword);
      }
      n.addEventListener('click', handler);
      n.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); handler(); }
      });
    });

    if (clearBtn) clearBtn.addEventListener('click', function () { setActive(''); });
  }

  // ── 매장 목록: 카테고리 필터 ──────────────────────────────────────────────────
  var filterChips = Array.from(document.querySelectorAll('.tc-filter-chip'));
  var storeCards  = Array.from(document.querySelectorAll('.js-store-card'));
  var countLabel  = document.querySelector('.js-count-label');

  if (filterChips.length && storeCards.length) {
    function filterStores(cat) {
      filterChips.forEach(function (c) { c.classList.toggle('on', c.dataset.cat === cat); });
      var count = 0;
      storeCards.forEach(function (card) {
        var cats = (card.dataset.cat || '').split(' ');
        var show = cat === 'all' || cats.indexOf(cat) !== -1;
        card.style.display = show ? '' : 'none';
        if (show) count++;
      });
      if (countLabel) countLabel.textContent = count + '개 매장';
    }

    filterChips.forEach(function (chip) {
      chip.addEventListener('click', function () { filterStores(chip.dataset.cat); });
    });
  }
})();
