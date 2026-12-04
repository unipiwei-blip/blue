(function () {
  'use strict';

  // 顶部导航：滚动后转为实底
  var header = document.querySelector('.site-header');
  var onScroll = function () {
    if (!header) return;
    header.classList.toggle('is-solid', window.scrollY > 40);
  };
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  // 移动端菜单
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.querySelector('.main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      toggle.classList.toggle('is-open', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.setAttribute('aria-label', open ? '关闭菜单' : '打开菜单');
    });
    nav.addEventListener('click', function (e) {
      if (e.target.closest('a')) {
        nav.classList.remove('is-open');
        toggle.classList.remove('is-open');
        toggle.setAttribute('aria-expanded', 'false');
      }
    });
  }

  // 入场序列：只动 opacity / transform
  var items = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('in');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px' });
    items.forEach(function (el) { io.observe(el); });
  } else {
    items.forEach(function (el) { el.classList.add('in'); });
  }

  // 新闻中心 / 成员单位筛选
  document.querySelectorAll('[data-filter-group]').forEach(function (group) {
    var btns = group.querySelectorAll('[data-filter]');
    var targets = document.querySelectorAll(group.getAttribute('data-filter-group'));
    btns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        btns.forEach(function (b) { b.classList.remove('is-active'); });
        btn.classList.add('is-active');
        var key = btn.getAttribute('data-filter');
        targets.forEach(function (t) {
          t.hidden = key !== 'all' && t.getAttribute('data-cat') !== key;
        });
        document.dispatchEvent(new CustomEvent('news:filter'));
      });
    });
  });

  // 新闻中心分页：每页固定条数，筛选后自动回到第一页
  var paginatedList = document.querySelector('[data-paginate]');
  var pager = document.querySelector('[data-pagination]');
  if (paginatedList && pager) {
    var cards = Array.prototype.slice.call(paginatedList.children);
    var pageSize = parseInt(paginatedList.getAttribute('data-page-size'), 10) || 9;
    var currentPage = 1;
    var renderPager = function () {
      var visible = cards.filter(function (card) { return !card.hidden; });
      var pageCount = Math.max(1, Math.ceil(visible.length / pageSize));
      if (currentPage > pageCount) currentPage = pageCount;
      visible.forEach(function (card, index) {
        var inPage = index >= (currentPage - 1) * pageSize && index < currentPage * pageSize;
        card.classList.toggle('page-hidden', !inPage);
        if (inPage) card.classList.add('in');
      });
      cards.forEach(function (card) { if (card.hidden) card.classList.remove('page-hidden'); });
      pager.innerHTML = '';
      var addButton = function (label, page, disabled, active) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.textContent = label;
        if (disabled) btn.disabled = true;
        if (active) btn.className = 'is-active';
        if (!disabled) btn.setAttribute('data-page', page);
        pager.appendChild(btn);
      };
      addButton('上一页', 'prev', currentPage === 1, false);
      for (var i = 1; i <= pageCount; i++) {
        addButton(String(i), i, false, i === currentPage);
      }
      addButton('下一页', 'next', currentPage === pageCount, false);
      var info = document.createElement('span');
      info.className = 'pagination__info';
      info.textContent = '第 ' + currentPage + ' / ' + pageCount + ' 页';
      pager.appendChild(info);
    };
    document.addEventListener('news:filter', function () { currentPage = 1; renderPager(); });
    pager.addEventListener('click', function (e) {
      var btn = e.target.closest('button[data-page]');
      if (!btn) return;
      var action = btn.getAttribute('data-page');
      var visibleCount = cards.filter(function (card) { return !card.hidden; }).length;
      var pageCount = Math.max(1, Math.ceil(visibleCount / pageSize));
      if (action === 'prev' && currentPage > 1) currentPage -= 1;
      else if (action === 'next' && currentPage < pageCount) currentPage += 1;
      else if (action !== 'prev' && action !== 'next') currentPage = parseInt(action, 10);
      renderPager();
      paginatedList.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    renderPager();
  }

  // 微信分享：标题、描述、缩略图均取自页面 OG 标签；未指定分享图时统一使用网站 LOGO
  var getMeta = function (selector) {
    var el = document.querySelector(selector);
    return el ? (el.getAttribute('content') || '') : '';
  };
  var shareData = {
    title: getMeta('meta[property="og:title"]') || document.title,
    desc: getMeta('meta[property="og:description"]') || getMeta('meta[name="description"]'),
    imgUrl: getMeta('meta[property="og:image"]') || 'https://blue.baydea.com/assets/img/share-brand.jpg',
    link: window.location.href.split('#')[0]
  };
  var setWechatShare = function () {
    if (!window.WeixinJSBridge) return;
    var appMessage = {
      title: shareData.title,
      desc: shareData.desc,
      link: shareData.link,
      imgUrl: shareData.imgUrl,
      type: 'link',
      success: function () {}, cancel: function () {}, fail: function () {}
    };
    var timeline = {
      title: shareData.title,
      link: shareData.link,
      imgUrl: shareData.imgUrl,
      success: function () {}, cancel: function () {}, fail: function () {}
    };
    window.WeixinJSBridge.invoke('onMenuShareAppMessage', appMessage);
    window.WeixinJSBridge.invoke('onMenuShareTimeline', timeline);
    window.WeixinJSBridge.invoke('onMenuShareQQ', appMessage);
    window.WeixinJSBridge.invoke('onMenuShareWeibo', appMessage);
    window.WeixinJSBridge.invoke('onMenuShareQZone', appMessage);
  };
  if (window.WeixinJSBridge) setWechatShare();
  else document.addEventListener('WeixinJSBridgeReady', setWechatShare, false);
})();
