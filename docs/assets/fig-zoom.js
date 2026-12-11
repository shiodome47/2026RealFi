// 図（.fig の SVG）と解説のイラスト（.illus の画像）をタップ（クリック）で拡大する。
// 各回のまとめページは <script src="../assets/fig-zoom.js" defer> で読み込み、
// standalone.html には tools/build_standalone.py がこの中身をそのまま埋め込む。
//
// スマホでは図が画面幅まで縮むので、図の中の文字は本文の半分ほどになる。
// 拡大表示では図を固定の幅（CSS の .fig-overlay-inner svg）で描き、はみ出した分は
// スクロールで見せる。ピンチでの拡大もそのまま使える。
(function () {
  'use strict';

  var TEXT = {
    ja: { close: '閉じる', closeLabel: '拡大表示を閉じる', hint: '横にスクロールすると全体が見られます' },
    en: { close: 'Close', closeLabel: 'Close the enlarged figure', hint: 'Scroll sideways to see the whole figure' }
  };

  function lang() {
    return document.documentElement.getAttribute('data-lang') === 'en' ? 'en' : 'ja';
  }

  var overlay = null;
  var lastFocus = null;
  var prevOverflow = '';

  function focusables() {
    return overlay ? overlay.querySelectorAll('button, a[href]') : [];
  }

  function onKey(e) {
    if (!overlay) return;
    if (e.key === 'Escape') {
      e.preventDefault();
      close();
    } else if (e.key === 'Tab') {
      // 拡大表示の外にフォーカスが出ないようにする
      var f = focusables();
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  }

  function close() {
    if (!overlay) return;
    overlay.parentNode.removeChild(overlay);
    overlay = null;
    document.documentElement.style.overflow = prevOverflow;
    document.removeEventListener('keydown', onKey);
    if (lastFocus && lastFocus.focus) lastFocus.focus();
  }

  function open(fig, trigger) {
    var svg = fig.querySelector('svg, img');
    if (!svg) return;
    if (overlay) close();
    var t = TEXT[lang()];
    lastFocus = trigger || document.activeElement;

    overlay = document.createElement('div');
    overlay.className = 'fig-overlay';
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-label', svg.getAttribute('aria-label') || svg.getAttribute('alt') || '');

    var bar = document.createElement('div');
    bar.className = 'fig-overlay-bar';
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'fig-overlay-close';
    btn.setAttribute('aria-label', t.closeLabel);
    btn.textContent = '× ' + t.close;
    btn.addEventListener('click', close);
    var hint = document.createElement('span');
    hint.className = 'fig-overlay-hint';
    hint.textContent = t.hint;
    hint.hidden = true;
    bar.appendChild(hint);
    bar.appendChild(btn);

    var stage = document.createElement('div');
    stage.className = 'fig-overlay-stage';
    var inner = document.createElement('div');
    inner.className = 'fig-overlay-inner';
    inner.appendChild(svg.cloneNode(true));
    stage.appendChild(inner);
    var cap = fig.querySelector('.figcap');
    if (cap) stage.appendChild(cap.cloneNode(true));

    // 図の外側（余白）をタップしても閉じる。図そのものはスクロールや拡大の操作に使うので閉じない
    stage.addEventListener('click', function (e) {
      if (e.target === stage || e.target === inner) close();
    });

    overlay.appendChild(bar);
    overlay.appendChild(stage);
    document.body.appendChild(overlay);
    // 図が画面より広いときだけ、横にスクロールできることを知らせる
    hint.hidden = inner.scrollWidth <= stage.clientWidth;
    prevOverflow = document.documentElement.style.overflow;
    document.documentElement.style.overflow = 'hidden';
    document.addEventListener('keydown', onKey);
    btn.focus();
  }

  function init() {
    var figs = document.querySelectorAll('.fig, .illus');
    for (var i = 0; i < figs.length; i++) {
      (function (fig) {
        var svg = fig.querySelector('svg, img');
        if (!svg || fig.querySelector('.fig-zoom')) return;
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'fig-zoom';
        // 表示中の言語のほうだけが読み上げ名になる（もう片方は display:none）
        b.innerHTML = '<span aria-hidden="true">⤢</span> ' +
          '<span class="l-ja">タップで拡大</span><span class="l-en">Tap to enlarge</span>';
        b.addEventListener('click', function () { open(fig, b); });
        svg.addEventListener('click', function () { open(fig, b); });
        var cap = fig.querySelector('.figcap');
        if (cap) fig.insertBefore(b, cap); else fig.appendChild(b);
      })(figs[i]);
    }
  }

  // （図の拡大とは別の小さな処理）ページ内リンクの飛び先が、閉じた折りたたみ（details）の
  // 中にあるときは開いてから見せる。本文の用語に付けたリンクから解説へ飛べるようにするため。
  function openHash() {
    if (!location.hash) return;
    var el = null;
    try { el = document.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) { return; }
    if (!el) return;
    var opened = false;
    for (var n = el; n; n = n.parentElement) {
      if (n.tagName === 'DETAILS' && !n.open) { n.open = true; opened = true; }
    }
    if (opened) el.scrollIntoView();
  }
  window.addEventListener('hashchange', openHash);

  function start() { init(); openHash(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else start();
})();
