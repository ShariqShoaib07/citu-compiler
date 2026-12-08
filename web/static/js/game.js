/* CITU Arcade - game layer: XP, levels, badges, toasts. Only reacts to REAL compiler results
   (events from app.js / fight.js / vmdebug.js). Progress lives in this browser's localStorage. */
(function () {
  const KEY = 'citu.game';
  const LEVELS = ['Newbie Coder', 'Semicolon Seekhta', 'Bug Shikari', 'Loop Larakoo', 'Syntax Samurai',
    'Optimizer Ustaad', 'Compiler Don', 'Desi Dev Legend', 'Citu Badshah'];
  const BADGES = [
    { id: 'first', icon: '🚀', name: 'Pehla Program', desc: 'Pehla successful program chalaya.' },
    { id: 'semicolon', icon: '😮‍💨', name: 'Semicolon Survivor', desc: '5 ghalatiyon ke baad program chalaya.' },
    { id: 'samurai', icon: '🥷', name: 'Syntax Samurai', desc: '3 baar error theek karke success paya.' },
    { id: 'loop', icon: '🔁', name: 'Loop Ka Badshah', desc: 'Ek successful program mein 2+ jabtak loops.' },
    { id: 'optim', icon: '🧹', name: 'Optimization Ustaad', desc: 'Fight Club mein 50%+ code udaya.' },
    { id: 'streak', icon: '🔥', name: 'Zero Error Legend', desc: 'Lagataar 5 successful runs.' },
    { id: 'inf', icon: '♾️', name: 'Infinite Loop Victim', desc: 'Apna loop khud hi infinite bana diya.' },
    { id: 'maths', icon: '➗', name: 'Maths Ne Resign', desc: 'Zero se divide karwa diya.' },
    { id: 'detective', icon: '🕵️', name: 'Debugger Detective', desc: 'VM debugger program ke end tak chalaya.' },
    { id: 'daily', icon: '📅', name: 'Rozana Ka Hero', desc: 'Aaj ka challenge complete kiya.' },
    { id: 'boss', icon: '🏆', name: 'Boss Slayer', desc: 'Koi boss haraya.' },
    { id: 'chaos', icon: '🌪️', name: 'Chaos Survivor', desc: '3 Chaos programs theek kiye.' }
  ];
  const xpFor = (n) => 25 * n * (n - 1);               // cumulative XP needed to reach level n
  const fresh = () => ({ xp: 0, okHashes: {}, errKeys: {}, errsRow: 0, fixes: 0, streak: 0, badges: {},
    fightHashes: {}, vmHashes: {}, bosses: {}, daily: {}, chaos: 0, runs: 0 });

  let S = fresh();
  try { S = Object.assign(fresh(), JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) { /* ignore */ }
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* ignore */ } };
  const hash = (s) => { let h = 5381; s = s.trim(); for (let i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; return String(h); };
  const level = () => { let n = 1; while (S.xp >= xpFor(n + 1)) n++; return n; };

  /* ---------- toasts + HUD */
  function toast(html, kind) {
    let box = document.getElementById('toasts');
    if (!box) { box = document.createElement('div'); box.id = 'toasts'; box.setAttribute('aria-live', 'polite'); document.body.appendChild(box); }
    const t = document.createElement('div'); t.className = 'toast ' + (kind || ''); t.innerHTML = html; box.appendChild(t);
    setTimeout(() => t.classList.add('out'), 3600); setTimeout(() => t.remove(), 4100);
  }
  function hud() {
    const el = document.getElementById('hud'); if (!el) return;
    const n = level(), lo = xpFor(n), hi = xpFor(n + 1), pct = Math.min(100, Math.round((S.xp - lo) / (hi - lo) * 100));
    el.innerHTML = `<span class="hud-lv">LV ${n}</span><span class="hud-bar" title="${S.xp} XP"><i style="width:${pct}%"></i></span><span class="hud-xp">${S.xp} XP</span>`;
    el.title = `${LEVELS[Math.min(n - 1, LEVELS.length - 1)]} - agle level ke liye ${hi - S.xp} XP`;
  }
  function addXp(n, why) {
    if (!n) return;
    const before = level(); S.xp += n; save(); hud();
    toast(`<b>+${n} XP</b> <span>${why}</span>`, 'xp');
    const after = level();
    if (after > before) toast(`<b>LEVEL UP! LV ${after}</b> <span>${LEVELS[Math.min(after - 1, LEVELS.length - 1)]}</span>`, 'lvl');
    CituBus.emit('game:change', {});
  }
  function badge(id) {
    if (S.badges[id]) return;
    const b = BADGES.find(x => x.id === id); if (!b) return;
    S.badges[id] = Date.now(); save();
    toast(`<b>${b.icon} Badge: ${b.name}</b> <span>${b.desc}</span>`, 'badge');
    CituBus.emit('game:change', {});
  }

  /* ---------- reacting to real events */
  CituBus.on('run', (d) => {
    const res = d.res, src = d.source, h = hash(src); S.runs++;
    if (res.ok) {
      const isNew = !S.okHashes[h]; S.okHashes[h] = 1;
      addXp(isNew ? 10 : 1, isNew ? 'naya program chala!' : 'dobara chala');
      badge('first');
      if (S.errsRow >= 5) badge('semicolon');
      if (S.errsRow > 0) { S.fixes++; if (S.fixes >= 3) badge('samurai'); }
      S.errsRow = 0; S.streak++; if (S.streak >= 5) badge('streak');
      const loops = res.stages[0].data.tokens.filter(t => t.x === 'jabtak').length;
      if (loops >= 2) badge('loop');
    } else {
      const e = res.errors[0] || {}, k = e.key || 'unknown', isNew = !S.errKeys[k]; S.errKeys[k] = 1;
      addXp(isNew ? 5 : 1, isNew ? 'naya error milaa - seekhna jaari!' : 'error');
      S.errsRow++; S.streak = 0;
      if (res.run && res.run.kind === 'rt_steps' || k === 'rt_steps') badge('inf');
      if (/div0/.test(k) || (res.run && /div0/.test(res.run.kind || ''))) badge('maths');
    }
    save();
    if (d.goal_result) CituBus.emit('goal', { goal: d.goal, result: d.goal_result, res });
  });
  CituBus.on('fight', (f) => {
    const src = window.CituApp ? CituApp.editor.value : '', h = hash(src);
    if (f.reduction >= 25 && !S.fightHashes[h]) { S.fightHashes[h] = 1; addXp(20, 'optimizer ko KO kiya!'); }
    if (f.reduction >= 50) badge('optim');
  });
  CituBus.on('vm:end', (v) => {
    if (v.truncated) return;
    const h = hash(window.CituApp ? CituApp.editor.value : '');
    if (!S.vmHashes[h]) { S.vmHashes[h] = 1; addXp(5, 'debugger end tak chalaya'); }
    badge('detective');
  });

  window.Game = {
    BADGES, LEVELS, level, xpFor, hash, toast, addXp, badge,
    get state() { return S; },
    activeGoal() { return window.Missions ? Missions.goal() : null; },
    reset() { S = fresh(); save(); hud(); CituBus.emit('game:change', {}); },
    save, hud
  };
  document.addEventListener('DOMContentLoaded', hud);
  hud();
})();
