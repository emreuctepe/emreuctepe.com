"use strict";

/* Profil fotografindaki "gunun kelimesi" baloncugu. Kelimeler rastgele sirayla,
   gunde bir tane gelir: ayni gun herkes ayni kelimeyi gorur ve liste bitmeden
   hicbir kelime tekrar etmez. Liste build sirasinda uretiliyor. */
(function() {
  let bubble = document.querySelector('#word-bubble');
  if (!bubble) return;

  // Tohumlu karistirma (mulberry32): ayni tur numarasi hep ayni sirayi verir
  function shuffled(count, seed) {
    let order = Array.from({ length: count }, function(_, i) { return i; });
    let state = seed * 2654435761;
    function random() {
      state = (state + 0x6D2B79F5) | 0;
      let t = Math.imul(state ^ (state >>> 15), 1 | state);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    }
    for (let i = count - 1; i > 0; i--) {
      let j = Math.floor(random() * (i + 1));
      [order[i], order[j]] = [order[j], order[i]];
    }
    return order;
  }

  function pick(count, date) {
    let day = Math.floor(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / 86400000);
    let round = Math.floor(day / count);
    let order = shuffled(count, round);
    // Yeni tur, dunku kelimeyle baslamasin (iki kelimede takas ertesi gunu bozar)
    if (count > 2 && order[0] === shuffled(count, round - 1)[count - 1]) {
      [order[0], order[1]] = [order[1], order[0]];
    }
    return order[day % count];
  }

  function show() {
    bubble.hidden = false;
    if (bubble.animate && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      bubble.animate([
        { transform: 'translateX(-8px)', clipPath: 'inset(0 -4px 55% -4px)' },
        { transform: 'translateX(5px)', clipPath: 'inset(35% -4px -8px -4px)' },
        { transform: 'translateX(-2px)', clipPath: 'inset(-4px -4px -8px -4px)' },
      ], { duration: 180, easing: 'steps(3, end)' });
    }
  }

  // Kok sayfa JS ile cevrilebiliyor; sozluk baglantilari da o dile gitsin
  let lang = document.documentElement.lang;
  let link = document.querySelector('#content #dictionary-link');
  if (link && lang !== 'tr') link.href = '/' + lang + '/dictionary/';

  fetch('/dictionary/words.json').then(function(r) {
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }).then(function(words) {
    if (!words.length) return;
    let root = (lang === 'tr' ? '' : '/' + lang) + '/dictionary/';
    let shown;

    function update() {
      let word = words[pick(words.length, new Date())];
      if (word === shown) return;
      shown = word;
      bubble.querySelector('span').textContent = word[1];
      bubble.href = root + encodeURIComponent(word[0]) + '/';
    }
    update();
    // Acik kalan sekme gece yarisindan sonra eski kelimede takilmasin
    setInterval(update, 60000);
    document.addEventListener('visibilitychange', update);

    // Acilis animasyonu bitene kadar bekle; mv.js bu sirada basligi gizli tutar
    let header = document.querySelector('#header-content');
    if (header.style.visibility !== 'hidden') return show();
    let observer = new MutationObserver(function() {
      if (header.style.visibility === 'hidden') return;
      observer.disconnect();
      show();
    });
    observer.observe(header, { attributes: true, attributeFilter: ['style'] });
  }).catch(function() {}); // Liste gelmezse baloncuk hic gorunmez
})();
