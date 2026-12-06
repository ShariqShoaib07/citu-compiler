/* Optimizer Fight Club: the "Kachra Monster" (extra instructions) vs the three optimizers.
   Every number, every struck-through instruction comes from the real compiler stages. */
(function () {
  const h = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const sleep = (ms) => new Promise(r => setTimeout(r, ms));

  const FIGHTERS = [
    { id: 'codegen2', icon: '\u{1F527}', name: 'Code Gen 2', loc: 'Optimization Workshop', shout: 'POLISH ATTACK!' },
    { id: 'opt1', icon: '\u{1F6E0}️', name: 'Optimizer 1', loc: 'Jugaad Center', shout: 'JUGAAD COMBO!' },
    { id: 'opt2', icon: '\u{1F9F9}', name: 'Optimizer 2', loc: 'Global Safai Dept.', shout: 'SAFAI BLAST!' }
  ];

  /* ------------------------------------------------ pixel boss: the Kachra Monster */
  function bossSVG(state) {
    const T = Mascot.tools, g = T.grid();
    const body = state === 'ko' ? '#6b6f6c' : '#8e44d8', dark = state === 'ko' ? '#4a4d4b' : '#5b2a96',
          light = state === 'ko' ? '#9a9e9b' : '#c79bff', line = '#1a0a2e';
    const W = 20, H = 17, fill = (x, y) => y >= 1 && y <= 15 && (((x - 9.5) / 9.6) ** 2 + ((y - 8.6) / 7.6) ** 2) <= 1;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (fill(x, y)) g[y][x] = y >= 11 ? dark : body;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (!fill(x, y)) continue;
      if ([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => !fill(x + dx, y + dy))) g[y][x] = line;
    }
    [[4, 3], [5, 3], [3, 4], [4, 4], [6, 2]].forEach(([x, y]) => { if (g[y][x] === body) g[y][x] = light; });
    const P = (x, y, c) => T.px(g, x, y, c), R = (x, y, w, hh, c) => T.rect(g, x, y, w, hh, c);
    if (state === 'ko') {
      [[5, 6], [12, 6]].forEach(([x, y]) => { [[0, 0], [2, 0], [1, 1], [0, 2], [2, 2]].forEach(([dx, dy]) => P(x + dx, y + dy, '#ff8a1f')); });
      R(7, 11, 6, 2, '#ff4d5e'); R(8, 13, 3, 1, '#ff4d5e');
    } else {
      R(5, 6, 3, 3, '#ffffff'); R(12, 6, 3, 3, '#ffffff');
      R(6, 7, 2, 2, '#ff8a1f'); R(12, 7, 2, 2, '#ff8a1f'); P(7, 8, '#1a0a2e'); P(12, 8, '#1a0a2e');
      [[4, 4], [5, 4], [6, 5], [15, 4], [14, 4], [13, 5]].forEach(([x, y]) => P(x, y, '#ffffff'));
      R(5, 11, 10, 3, '#14081f');
      for (let x = 5; x < 15; x += 2) P(x, 11, '#ffe14a');
      for (let x = 6; x < 15; x += 2) P(x, 13, '#ffe14a');
      if (state === 'hurt') { P(2, 8, '#ff4d5e'); P(17, 9, '#ff4d5e'); P(9, 15, '#ff4d5e'); }
    }
    P(9, 0, line); P(10, 0, line); P(9, 1, '#ff8a1f'); P(10, 1, '#ff8a1f');       // antenna spark
    return T.svgOf(g, [0, 0, W, H]);
  }

  /* ------------------------------------------------------------- the club */
  const FightClub = {
    el: null, res: null, round: 0, playing: false, token: 0,

    init(el) {
      this.el = el;
      el.innerHTML =
        `<div class="card-head"><div class="title"><span class="dot orange"></span> Optimizer Fight Club</div>` +
        `<div class="head-tools"><button class="btn small" id="fightBtn" disabled>⚔ FIGHT!</button></div></div>` +
        `<div id="fightBody" class="fight-body"></div>`;
      el.querySelector('#fightBtn').addEventListener('click', () => this.play());
      this.empty('Kachra Monster abhi spawn nahi hua. Pehle RUN CODE dabao, phir optimizers us se ladenge.');
    },

    empty(text) {
      this.token++; this.playing = false;
      this.res = null;
      el('fightBody').innerHTML = `<div class="fight-empty"><div class="boss-sprite small dim">${bossSVG('normal')}</div><div class="muted">${esc(text)}</div></div>`;
      el('fightBtn').disabled = true;
    },

    setResult(res) {
      const ok = res.stages[3].status === 'pass' && res.stages[6].status === 'pass';
      if (!ok) { this.empty('Compile hi nahi hua, to optimizers ke liye koi TAC nahi bana. Courtroom mein ghalti theek karo!'); return; }
      this.res = res; this.round = 0;
      this.build();
      el('fightBtn').disabled = false;
    },

    stats() {
      const S = this.res.stages;
      const orig = S[3].data.count;
      const rounds = FIGHTERS.map((f, i) => {
        const st = S.find(s => s.id === f.id);
        return { ...f, before: st.data.before_count, after: st.data.count, dmg: st.data.before_count - st.data.count, data: st.data };
      });
      return { orig, rounds, final: rounds[2].after, total: orig - rounds[2].after };
    },

    build() {
      this.token++; this.playing = false;
      const st = this.stats(); this.st = st;
      const body = el('fightBody');
      body.innerHTML = '';
      const arena = h('div', 'arena');
      arena.innerHTML =
        `<div class="boss-side"><div class="boss-name">KACHRA MONSTER <small>(extra instructions)</small></div>` +
        `<div class="boss-sprite" id="boss">${bossSVG('normal')}<div class="dmg-pop" id="dmgPop"></div></div>` +
        `<div class="hp"><div class="hp-fill" id="hpFill" style="width:100%"></div></div>` +
        `<div class="hp-num"><span id="hpNum">${st.orig}</span> / ${st.orig} <span class="muted">instructions</span></div></div>` +
        `<div class="vs">VS</div>` +
        `<div class="fighters">${st.rounds.map((r, i) =>
          `<button class="fighter" data-i="${i}"><span class="f-icon">${r.icon}</span><span class="f-info"><b>${r.name}</b><small>${r.loc}</small></span>` +
          `<span class="f-dmg" id="fd${i}">—</span></button>`).join('')}</div>`;
      body.appendChild(arena);
      body.appendChild(h('div', 'ticker', `<span id="ticker">Round shuru hone wala hai...</span>`));

      const board = h('table', 'dtable scoreboard');
      board.innerHTML = '<thead><tr><th>Round</th><th>Fighter</th><th>Instructions</th><th>Udaaye</th><th>Boss ki HP</th></tr></thead><tbody>' +
        `<tr><td>0</td><td>Original TAC (Code Gen 1)</td><td>${st.orig}</td><td>—</td><td>100%</td></tr>` +
        st.rounds.map((r, i) => `<tr class="sb-row" id="sb${i}"><td>${i + 1}</td><td>${r.icon} ${r.name}</td><td id="sbc${i}">?</td><td id="sbd${i}">?</td><td id="sbp${i}">?</td></tr>`).join('') + '</tbody>';
      body.appendChild(board);

      const tabs = h('div', 'case-tabs round-tabs');
      st.rounds.forEach((r, i) => {
        const b = h('button', 'case-tab', `Round ${i + 1} · ${r.name}`);
        b.dataset.i = i; b.addEventListener('click', () => this.select(i));
        tabs.appendChild(b);
      });
      body.appendChild(h('div', 'ins-title', 'Har round ka asli diff (kaun si instruction udi)'));
      body.appendChild(tabs);
      body.appendChild(h('div', '', '')).id = 'combos';
      body.appendChild(h('div', '', '')).id = 'roundDiff';
      body.querySelectorAll('.fighter').forEach(b => b.addEventListener('click', () => this.select(+b.dataset.i)));
      this.select(0);
      this.play();
    },

    select(i) {
      if (!this.res || i < 0) return;
      this.round = i;
      const r = this.st.rounds[i];
      this.el.querySelectorAll('.round-tabs .case-tab').forEach(b => b.classList.toggle('on', +b.dataset.i === i));
      this.el.querySelectorAll('.fighter').forEach(b => b.classList.toggle('sel', +b.dataset.i === i));
      const moves = {};
      r.data.before_rows.forEach(x => { if (x.s !== 'keep' && x.hint) moves[x.hint] = (moves[x.hint] || 0) + 1; });
      const keys = Object.keys(moves);
      el('combos').innerHTML = keys.length
        ? `<div class="legend combos"><span class="muted small">Combo moves (andaaza):</span>${keys.map(k => `<span class="chip combo">${esc(k)} ×${moves[k]}</span>`).join('')}</div>`
        : `<div class="muted small">Is round mein ${esc(r.name)} ko kuch udaane ko nahi mila.</div>`;
      const box = el('roundDiff'); box.innerHTML = '';
      box.appendChild(Stages.diffView(r.data));
    },

    async play() {
      if (!this.res || this.playing) return;
      const token = ++this.token; this.playing = true;
      const st = this.st, btn = el('fightBtn'); btn.disabled = true;
      const boss = el('boss'), fill = el('hpFill'), num = el('hpNum'), ticker = el('ticker');
      // reset the visuals
      boss.firstElementChild.outerHTML = bossSVG('normal');
      boss.classList.remove('ko'); boss.style.transform = '';
      fill.style.width = '100%'; num.textContent = st.orig;
      st.rounds.forEach((r, i) => { el('fd' + i).textContent = '—'; el('sbc' + i).textContent = '?'; el('sbd' + i).textContent = '?'; el('sbp' + i).textContent = '?'; el('sb' + i).classList.remove('done'); });
      ticker.textContent = 'Kachra Monster zinda hai aur ' + st.orig + ' instructions ka ghamand lekar aaya hai!';
      await sleep(700);
      if (token !== this.token) return;
      let hp = st.orig;
      for (let i = 0; i < st.rounds.length; i++) {
        if (token !== this.token) return;
        const r = st.rounds[i], fighter = this.el.querySelector(`.fighter[data-i="${i}"]`);
        fighter.classList.add('attack');
        ticker.textContent = `Round ${i + 1}: ${r.icon} ${r.name} — ${r.shout}`;
        await sleep(420);
        if (token !== this.token) return;
        fighter.classList.remove('attack');
        const pop = el('dmgPop');
        if (r.dmg > 0) {
          boss.classList.remove('hit'); void boss.offsetWidth; boss.classList.add('hit');
          pop.textContent = '-' + r.dmg; pop.className = 'dmg-pop show';
          boss.firstElementChild.outerHTML = bossSVG('hurt');
        } else { pop.textContent = 'MISS'; pop.className = 'dmg-pop show miss'; }
        await this.tween(hp, r.after, fill, num, st.orig);
        if (token !== this.token) return;
        hp = r.after;
        el('fd' + i).textContent = r.dmg > 0 ? '-' + r.dmg : 'miss';
        el('sbc' + i).textContent = r.after; el('sbd' + i).textContent = r.dmg;
        el('sbp' + i).textContent = Math.round(1000 * r.after / st.orig) / 10 + '%';
        el('sb' + i).classList.add('done');
        ticker.textContent = r.dmg > 0 ? `${r.name} ne ${r.dmg} extra instruction(s) udaa di!` : `${r.name} ko kuch milta hi nahi: pehle wale kaam kar chuke the.`;
        await sleep(650);
        if (token !== this.token) return;
        pop.className = 'dmg-pop';
      }
      if (token !== this.token) return;
      const pct = st.orig ? Math.round(1000 * st.total / st.orig) / 10 : 0;
      if (pct >= 25) {
        boss.firstElementChild.outerHTML = bossSVG('ko'); boss.classList.add('ko');
        ticker.innerHTML = `<b class="ko-text">K.O.!</b> Extra code ki chhutti! Boss ke ${st.total} instructions (${pct}%) udd gaye. Bachay: ${st.final}.`;
        CituApp.say('K.O.! Extra code ki chhutti!', 'champion');
      } else if (st.total > 0) {
        ticker.textContent = `Boss zakhmi hua lekin zinda hai: sirf ${st.total} instruction (${pct}%) udi. Isay haraane ke liye "Optimizer Boss" example try karo!`;
      } else {
        ticker.textContent = 'Boss immune nikla: is program mein optimizers ko udane ko kuch nahi mila. "Optimizer Boss" example try karo!';
      }
      CituBus.emit('fight', { original: st.orig, final: st.final, reduction: pct, rounds: st.rounds.map(r => r.dmg) });
      this.playing = false; btn.disabled = false; btn.textContent = '⚔ PHIR LADO';
    },

    tween(from, to, fill, num, max) {
      return new Promise(res => {
        const t0 = performance.now(), D = 600;
        fill.style.width = (max ? 100 * to / max : 0) + '%';
        const tick = (t) => {
          const k = Math.min(1, (t - t0) / D);
          num.textContent = Math.round(from + (to - from) * k);
          k < 1 ? requestAnimationFrame(tick) : res();
        };
        requestAnimationFrame(tick);
      });
    }
  };

  function el(id) { return document.getElementById(id); }
  window.FightClub = FightClub;
})();
