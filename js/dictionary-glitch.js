"use strict";

/* Ana sayfadaki acilis glitch'inin (js/mv.js: createMasksWithStripes +
   showContent) sozluk icin kisaltilmis hali: icerik rastgele seritlere bolunmus,
   rastgele renkli 6 kopya olarak belirir, kayar ve yerine oturur. Ana sayfada
   yaklasik 1 sn, burada en fazla ~0.2 sn. Yalnizca site icinden gelince oynar.
   Acip kapatmak icin: dictionary.py'deki TRANSITION. */
(function() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  const COPIES = 6;
  const STRIPE = 10;
  let root = document.documentElement;

  // Tarayicinin kendi sayfa gecisi bununla ust uste binmesin
  let style = document.createElement('style');
  style.textContent = '@view-transition { navigation: none; }' +
    '.glitching main, .glitching nav { visibility: hidden; }' +
    '.glitch-copy { position: absolute; margin: 0; background: #101214; pointer-events: none; }';
  document.head.appendChild(style);

  function stripes(box) {
    let paths = Array.from({ length: COPIES }, function() { return ''; });
    let i = 0, x = 0, y = 0, h = STRIPE;
    while (y < box.height) {
      let w = Math.max(h * 10, Math.round(Math.random() * box.width));
      paths[i] += `M${x},${y}h${w}v${h}h${-w}Z`;
      i = (i + 1) % COPIES;
      x += w;
      if (x > box.width) {
        x = 0;
        y += h;
        h = Math.round(Math.random() * STRIPE + STRIPE / 2);
      }
    }
    return paths;
  }

  function copy(el, box, path) {
    let c = el.cloneNode(true);
    c.className = 'glitch-copy';
    c.setAttribute('aria-hidden', 'true');
    c.inert = true;
    c.style.cssText = `left:${box.left + scrollX}px;top:${box.top + scrollY}px;` +
      `width:${box.width}px;height:${box.height}px;clip-path:path("${path}");visibility:hidden`;
    c.querySelectorAll('h1, p, blockquote, rt, figcaption, a, .num, .term, .gloss').forEach(function(t) {
      t.style.color = window.randomVividColor();
    });
    return c;
  }

  function play() {
    let copies = [];
    document.querySelectorAll('main, nav').forEach(function(el) {
      let box = el.getBoundingClientRect();
      stripes(box).forEach(function(path, i) {
        copies.push({ el: copy(el, box, path), stays: i <= 3 });
      });
    });
    root.classList.add('glitching');

    let last = 0;
    copies.forEach(function(c) {
      let x = Math.round(Math.random() * 40 - 20);
      let d = Math.random() * 60;
      let move = function(px) { c.el.style.transform = px ? `translateX(${px}px)` : ''; };
      last = Math.max(last, d);
      move(x);
      document.body.appendChild(c.el);
      setTimeout(function() { c.el.style.visibility = 'visible'; }, d);
      setTimeout(function() { move(Math.round(x / -5)); }, d + 40);
      setTimeout(function() {
        move(0);
        if (!c.stays) c.el.remove();
      }, d + 65);
      if (c.stays) {
        setTimeout(function() { move(Math.round(x / -2)); }, d + 100);
        setTimeout(function() { c.el.remove(); }, d + 140);
      }
    });
    setTimeout(function() { root.classList.remove('glitching'); }, last);
  }

  if (document.referrer.startsWith(location.origin + '/')) {
    root.classList.add('glitching');
    document.addEventListener('DOMContentLoaded', play);
  }
  // Geri tusuyla bellekten gelen sayfa
  window.addEventListener('pageshow', function(e) {
    if (e.persisted) play();
  });
})();
