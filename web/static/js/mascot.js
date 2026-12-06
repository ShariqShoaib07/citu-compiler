/* Citu the robot: pixel art drawn from code, with moods.
   Everything is an SVG made of square "pixels" (crispEdges) so it stays sharp at any size. */
(function () {
  const W = 24, H = 30;

  const PAL = {
    friendly: { o: '#0f2a0f', g: '#39d41a', G: '#1f8f0e', h: '#a6ff6b', k: '#0b0d0b', K: '#171c17',
                y: '#f4e04d', a: '#a6ff00', e: '#1f8f0e', glow: '#a6ff00' },
    thinking: { o: '#0f2a0f', g: '#39d41a', G: '#1f8f0e', h: '#a6ff6b', k: '#0b0d0b', K: '#171c17',
                y: '#f4e04d', a: '#ff8a1f', e: '#1f8f0e', glow: '#a6ff00' },
    angry:    { o: '#24103a', g: '#8e44d8', G: '#5b2a96', h: '#c79bff', k: '#0b080f', K: '#1a1222',
                y: '#ffe14a', c: '#3be8ff', w: '#ffffff', t: '#ffe14a', a: '#ff8a1f', e: '#ff8a1f',
                glow: '#9b5cff' },
    professor:{ o: '#2a2f31', g: '#b9bfbb', G: '#7d847f', h: '#eef2ef', k: '#0b0d0b', K: '#171c17',
                y: '#f4e04d', w: '#ffffff', n: '#243252', a: '#ff8a1f', e: '#7d847f', glow: '#9aa7a0' },
    champion: { o: '#0f2a0f', g: '#39d41a', G: '#1f8f0e', h: '#a6ff6b', k: '#0b0d0b', K: '#171c17',
                y: '#ffd43b', Y: '#ffd43b', a: '#ff8a1f', e: '#1f8f0e', p: '#9b5cff', glow: '#ffd43b' }
  };

  const FACES = {
    friendly: [
      '............',
      '..yy....yy..',
      '..yy....yy..',
      '...y....y...',
      '....yyyy....'],
    blink: [
      '............',
      '............',
      '..yy....yy..',
      '...y....y...',
      '....yyyy....'],
    thinking: [
      '...yy....yy.',
      '...yy....yy.',
      '............',
      '............',
      '.....y.y.y..'],
    angry: [
      'ww........ww',
      '..ww....ww..',
      '...cw..cw...',
      '...cc..cc...',
      'tt.tt.tt.tt.'],
    professor: [
      '.wwww..wwww.',
      '.w..w..w..w.',
      '.w.yw..wy.w.',
      '.wwww..wwww.',
      '.....ww.....'],
    champion: [
      '............',
      '..y......y..',
      '.y.y....y.y.',
      '...yyyyyy...',
      '....yyyy....']
  };

  function grid() { return Array.from({ length: H }, () => Array(W).fill(null)); }
  function rect(g, x, y, w, h, c) {
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++)
      if (g[y + j] && x + i >= 0 && x + i < W) g[y + j][x + i] = c;
  }
  function px(g, x, y, c) { if (g[y] && x >= 0 && x < W) g[y][x] = c; }
  function art(g, x, y, rows, map) {
    rows.forEach((row, j) => [...row].forEach((ch, i) => {
      if (ch !== '.' && map[ch]) px(g, x + i, y + j, map[ch]);
    }));
  }

  function build(mood, blink) {
    const P = PAL[mood] || PAL.friendly;
    const g = grid();
    const R = (x, y, w, h, c) => rect(g, x, y, w, h, c);
    const Px = (x, y, c) => px(g, x, y, c);
    const HX = 4, HY = 3;

    /* legs and feet */
    R(8, 23, 3, 5, P.o); R(9, 23, 1, 4, P.G);
    R(13, 23, 3, 5, P.o); R(14, 23, 1, 4, P.G);
    R(7, 27, 5, 2, P.o); R(12, 27, 5, 2, P.o);

    /* torso */
    R(7, 16, 10, 7, P.o); R(8, 17, 8, 5, P.g); R(8, 21, 8, 1, P.G);
    R(9, 18, 6, 3, P.G); Px(12, 19, mood === 'angry' ? P.a : (P.y || P.h));
    Px(9, 17, P.h); Px(10, 17, P.h);

    /* neck */
    R(11, 14, 2, 2, P.o);

    /* arms */
    R(4, 17, 3, 7, P.o); R(5, 18, 1, 5, P.g); Px(4, 24, P.o); Px(6, 24, P.o);
    if (mood === 'champion') {
      R(17, 17, 3, 2, P.o); Px(18, 17, P.g);
      R(19, 11, 3, 7, P.o); R(20, 12, 1, 5, P.g);
      R(19, 8, 4, 3, P.o); R(20, 9, 2, 1, P.y);
    } else if (mood === 'professor') {
      R(17, 17, 3, 2, P.o); Px(18, 17, P.g);
      R(19, 14, 2, 5, P.o); R(19, 15, 1, 3, P.g);
      for (let i = 0; i < 8; i++) Px(21 + (i >> 1), 14 - i, P.a);
    } else {
      R(17, 17, 3, 7, P.o); R(18, 18, 1, 5, P.g); Px(17, 24, P.o); Px(19, 24, P.o);
    }

    /* ears */
    const earC = mood === 'angry' ? P.a : P.G;
    R(2, 6, 2, 4, earC); R(20, 6, 2, 4, earC);
    R(2, 6, 1, 4, P.o); R(21, 6, 1, 4, P.o);

    /* head */
    const rows = [];
    rows.push('..' + 'o'.repeat(12) + '..');
    rows.push('.o' + 'g'.repeat(12) + 'o.');
    rows.push('o' + 'g'.repeat(14) + 'o');
    for (let i = 0; i < 5; i++) rows.push('og' + 'k'.repeat(12) + 'go');
    rows.push('o' + 'G'.repeat(14) + 'o');
    rows.push('.o' + 'G'.repeat(12) + 'o.');
    rows.push('..' + 'o'.repeat(12) + '..');
    art(g, HX, HY, rows, { o: P.o, g: P.g, G: P.G, k: P.k });
    Px(HX + 2, HY + 1, P.h); Px(HX + 3, HY + 1, P.h); Px(HX + 1, HY + 2, P.h);
    for (let i = 0; i < 5; i += 2) for (let x = 0; x < 12; x++) if ((x + i) % 3 === 0) Px(HX + 2 + x, HY + 3 + i, P.K);

    /* face on the visor */
    const face = FACES[(mood === 'friendly' && blink) ? 'blink' : mood] || FACES.friendly;
    art(g, HX + 2, HY + 3, face, P);

    /* antenna / hats */
    if (mood === 'professor') {
      R(2, 1, 20, 1, P.n); R(6, 2, 12, 2, P.n); R(7, 0, 10, 1, P.n);
      Px(21, 2, P.a); Px(21, 3, P.a); Px(21, 4, P.a);
    } else if (mood === 'champion') {
      R(7, 2, 10, 2, P.Y);
      [7, 10, 13, 16].forEach(x => R(x, 0, 1, 2, P.Y));
      Px(8, 2, P.a); Px(15, 2, P.a);
    } else if (mood === 'angry') {
      R(11, 1, 2, 2, P.o); Px(12, 0, P.a); Px(13, 0, P.a); Px(13, 1, P.a); Px(14, 0, P.a);
    } else {
      R(11, 1, 2, 2, P.o); R(11, 0, 2, 1, P.a);
    }

    /* extras per mood */
    if (mood === 'champion') {
      [[1, 3], [22, 5], [1, 19], [22, 20], [3, 28]].forEach(([x, y]) => {
        Px(x, y, P.y); Px(x - 1, y, P.h); Px(x + 1, y, P.h); Px(x, y - 1, P.h); Px(x, y + 1, P.h);
      });
      R(10, 20, 4, 1, P.p);
    }
    if (mood === 'angry') {
      [[2, 2], [21, 1], [1, 14], [22, 16]].forEach(([x, y]) => Px(x, y, P.t));
    }
    if (mood === 'thinking') {
      Px(21, 3, P.h); Px(22, 2, P.h); Px(22, 0, P.h); Px(23, 0, P.h); Px(23, 1, P.h);
    }
    return g;
  }

  function svgOf(g, crop) {
    const [cx, cy, cw, ch] = crop || [0, 0, W, H];
    let rects = '';
    for (let y = cy; y < cy + ch; y++) {
      let x = cx;
      while (x < cx + cw) {
        const c = g[y][x];
        if (!c) { x++; continue; }
        let n = 1;
        while (x + n < cx + cw && g[y][x + n] === c) n++;
        rects += `<rect x="${x - cx}" y="${y - cy}" width="${n}" height="1" fill="${c}"/>`;
        x += n;
      }
    }
    return `<svg viewBox="0 0 ${cw} ${ch}" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Citu mascot">${rects}</svg>`;
  }

  const MOODS = {
    friendly:  { tag: 'Citu Bot',       anim: 'bob' },
    thinking:  { tag: 'Soch raha hoon', anim: 'bob' },
    angry:     { tag: 'Angry Citu',     anim: 'shake' },
    professor: { tag: 'Professor Citu', anim: 'bob' },
    champion:  { tag: 'Champion Citu',  anim: 'jump' }
  };

  const Mascot = {
    MOODS,
    tools: { grid, rect, px, art, svgOf },
    html(mood, crop) { return svgOf(build(mood, false), crop); },
    /* a live mascot element that blinks and can change mood */
    attach(el, tagEl) {
      let mood = 'friendly', timer = null;
      const draw = (blink) => { el.innerHTML = svgOf(build(mood, blink)); };
      const api = {
        get mood() { return mood; },
        set(m) {
          mood = MOODS[m] ? m : 'friendly';
          el.dataset.mood = mood;
          el.classList.remove('bob', 'shake', 'jump');
          void el.offsetWidth;
          el.classList.add(MOODS[mood].anim);
          if (tagEl) tagEl.textContent = MOODS[mood].tag;
          draw(false);
        }
      };
      timer = setInterval(() => {
        if (mood !== 'friendly' || document.hidden) return;
        draw(true); setTimeout(() => draw(false), 140);
      }, 3200);
      api.set('friendly');
      return api;
    }
  };
  window.Mascot = Mascot;
})();
