/* CITU Arcade - missions: daily challenge, boss battles, Chaos Mode, badge wall.
   The browser only SENDS a goal; the Python server judges it with the real compiler. */
(function () {
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const M = { tab: 'daily', data: null, active: null, chaosLang: 'ur' };   // active: {kind,id,title,goal,xp,...}

  const root = () => $('arcade');
  function setCode(src) {
    CituApp.editor.value = src;
    try { localStorage.setItem('citu.code', JSON.stringify(src)); } catch (e) { /* ignore */ }
    $('editorBox').scrollIntoView({ behavior: 'smooth', block: 'center' });
  }
  const goalOf = (o) => { const g = {}; ['output', 'max_tac', 'requires'].forEach(k => { if (o[k] !== undefined) g[k] = o[k]; }); return g; };

  function bar() {
    const el = $('missionBar'); if (!el) return;
    const a = M.active;
    if (!a) { el.hidden = true; return; }
    el.hidden = false;
    el.innerHTML = `<span class="mb-tag">${esc(a.tag)}</span><span class="mb-title">${esc(a.title)}</span>
      <span class="mb-goal">Goal: output <code>${esc((a.goal.output || []).join(' '))}</code>${a.goal.max_tac ? ` &middot; TAC &le; ${a.goal.max_tac}` : ''}</span>
      <button class="btn mini" id="mbGiveUp">Chhod do</button>`;
    $('mbGiveUp').onclick = () => { M.active = null; bar(); CituApp.say('Mission chhod diya. Koi baat nahi, phir kabhi!', 'friendly'); };
  }
  function start(a, src) { M.active = a; bar(); setCode(src); CituApp.say(a.intro || 'Mission shuru! Code theek karo aur RUN dabao.', 'professor'); }

  /* ---------- results */
  CituBus.on('goal', ({ result, res }) => {
    const a = M.active; if (!a) return;
    if (result.passed) {
      M.active = null; bar();
      const S = Game.state, today = M.data && M.data.today;
      if (a.kind === 'daily') { if (!S.daily[today]) { S.daily[today] = 1; Game.addXp(50, 'aaj ka challenge!'); } Game.badge('daily'); }
      if (a.kind === 'boss') { if (!S.bosses[a.id]) { S.bosses[a.id] = 1; Game.addXp(a.xp, a.title + ' haara!'); } Game.badge('boss'); }
      if (a.kind === 'chaos') { S.chaos++; Game.addXp(30, 'chaos theek kiya!'); if (S.chaos >= 3) Game.badge('chaos'); }
      Game.save();
      CituApp.say(a.kind === 'boss' ? `${a.title} ko haraa diya! Tum to legend ho!` : 'Mission complete! Compiler ne khud tasdeeq ki.', 'champion');
      Game.toast('<b>✅ MISSION COMPLETE</b> <span>' + esc(a.title) + '</span>', 'lvl');
    } else {
      const w = result.why;
      const msg = w === 'output' ? `Output galat: mila <code>${esc((result.got || []).join(' ') || 'kuch nahi')}</code>, chahiye <code>${esc(a.goal.output.join(' '))}</code>.`
        : w === 'max_tac' ? `Output sahi, magar optimized code ${result.count} instructions ka hai. ${result.max} ya kam chahiye!`
        : w === 'requires' ? `Is mission mein <code>${esc(result.missing.join(', '))}</code> use karna zaroori hai.`
        : 'Pehle compile error theek karo - Courtroom dekho.';
      const el = $('missionBar'); if (el && !el.hidden) { let n = el.querySelector('.mb-msg'); if (!n) { n = document.createElement('div'); n.className = 'mb-msg'; el.appendChild(n); } n.innerHTML = '❌ ' + msg; }
    }
    render();
  });

  /* ---------- panels */
  const tabs = [['daily', 'Aaj ka Challenge'], ['boss', 'Boss Battles'], ['chaos', 'Chaos Mode'], ['badges', 'Badges']];
  function render() {
    const el = root(); if (!el) return;
    const S = Game.state;
    let body = '<div class="muted">Load ho raha hai...</div>';
    const d = M.data;
    if (M.tab === 'daily' && d) {
      const done = S.daily[d.today], c = d.daily;
      body = `<div class="mission"><div><h3>${esc(c.title)} ${done ? '<span class="ok-tag">DONE ✔</span>' : ''}</h3><p>${esc(c.desc)}</p>
        <p class="muted small">Reward: +50 XP &middot; Expected output: <code>${esc(c.output.join(' '))}</code></p></div>
        <button class="btn run" data-act="daily">${done ? 'Dobara try' : 'Shuru karo'}</button></div>`;
    } else if (M.tab === 'boss' && d) {
      body = '<div class="bosses">' + d.bosses.map(b => `<div class="boss ${S.bosses[b.id] ? 'beaten' : ''}" style="--tint:${b.tint}">
        <div class="boss-ico">${b.emoji}</div><h3>${esc(b.name)}</h3><p>${esc(b.desc)}</p>
        <button class="btn ${S.bosses[b.id] ? '' : 'run'}" data-boss="${b.id}">${S.bosses[b.id] ? 'Haara diya ✔ (dobara)' : 'Fight! +' + b.xp + ' XP'}</button></div>`).join('') + '</div>';
    } else if (M.tab === 'chaos') {
      body = `<div class="mission"><div><h3>Chaos Mode 🌪️</h3><p>Compiler ek random toota hua program banata hai. Tum theek karo - output wohi aana chahiye jo asal program ka tha.</p>
        <p class="muted small">Reward: +30 XP har baar &middot; Theek kiye: ${S.chaos}</p></div><button class="btn run" data-act="chaos">Chaos shuru karo</button></div>`;
    } else if (M.tab === 'badges') {
      body = '<div class="badges">' + Game.BADGES.map(b => { const got = S.badges[b.id]; return `<div class="bdg ${got ? 'got' : ''}" title="${esc(b.desc)}"><div class="bdg-ico">${got ? b.icon : '🔒'}</div><b>${esc(b.name)}</b><span>${esc(b.desc)}</span></div>`; }).join('') + '</div>' +
        `<div class="muted small badge-foot">Level ${Game.level()} &middot; ${S.xp} XP &middot; ${Object.keys(S.badges).length}/${Game.BADGES.length} badges <button class="btn mini" data-act="reset">Progress reset</button></div>`;
    }
    el.innerHTML = `<div class="card-head"><div class="title"><span class="dot lime"></span> Arcade &mdash; Missions</div>
      <div class="tabs">${tabs.map(t => `<button class="tab ${M.tab === t[0] ? 'on' : ''}" data-tab="${t[0]}">${t[1]}</button>`).join('')}</div></div><div class="arc-body">${body}</div>`;
    el.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => { M.tab = b.dataset.tab; render(); });
    el.querySelectorAll('[data-boss]').forEach(b => b.onclick = () => {
      const x = d.bosses.find(q => q.id === b.dataset.boss);
      start({ kind: 'boss', id: x.id, title: x.name, tag: '👑 BOSS', xp: x.xp, goal: goalOf(x), intro: `${x.name} samne aa gaya! ${x.desc}` }, x.starter);
    });
    el.querySelectorAll('[data-act]').forEach(b => b.onclick = async () => {
      const act = b.dataset.act;
      if (act === 'daily') { const c = d.daily; start({ kind: 'daily', id: c.id, title: c.title, tag: '📅 DAILY', goal: goalOf(c), intro: c.desc }, '// ' + c.title + ': ' + c.desc + '\n'); }
      if (act === 'chaos') {
        b.disabled = true;
        try {
          const c = await (await fetch('/api/chaos?lang=' + $('lang').value)).json();
          if (c.error) throw new Error(c.error);
          start({ kind: 'chaos', id: 'chaos' + c.seed, title: `Chaos #${c.seed}: ${c.base_title}`, tag: '🌪️ CHAOS', goal: c.goal,
            intro: 'Chaos! Is program mein ghalti hai - dhoondo aur theek karo.' }, c.source);
        } catch (e) { Game.toast('Chaos server se nahi aaya: ' + esc(e.message), ''); }
        b.disabled = false;
      }
      if (act === 'reset' && confirm('Saara XP aur badges mit jayenge. Pakka?')) Game.reset();
    });
  }

  async function init() {
    render();
    try { M.data = await (await fetch('/api/challenges')).json(); } catch (e) { M.data = null; }
    render();
  }
  CituBus.on('game:change', render);
  window.Missions = { goal: () => (M.active ? M.active.goal : null), get active() { return M.active; }, render };
  document.addEventListener('DOMContentLoaded', init);
})();
