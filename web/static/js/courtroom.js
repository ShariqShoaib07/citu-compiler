/* Compiler Courtroom: REAL compiler error first, Citu's reaction second. */
(function () {
  const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const pick = Roasts.pick;

  const Courtroom = {
    el: null, onJump: null, index: 0, errors: [],

    init(el, onJump) { this.el = el; this.onJump = onJump; this.idle(); },

    shell(inner, mood) {
      this.el.innerHTML =
        `<div class="card-head"><div class="title"><span class="dot red"></span> Compiler Courtroom</div>` +
        `<div class="muted small">Pehle asli ghalti, phir mazaak</div></div><div class="court-body">${inner}</div>`;
      return mood;
    },

    idle() {
      this.shell(`<div class="court-empty"><div class="court-sprite">${Mascot.html('professor', [1, 0, 23, 15])}</div>` +
        `<div><b>Court abhi band hai.</b><div class="muted">Code chalao. Koi ghalti hui to yahan mukadma shuru hoga, line aur column ke saath.</div></div></div>`);
    },

    dismissed(ms) {
      this.shell(`<div class="court-empty good"><div class="court-sprite">${Mascot.html('champion', [1, 0, 23, 15])}</div>` +
        `<div><b>Case dismissed! Zero errors.</b><div class="muted">Compiler ke 10 ke 10 stages pass. ${ms ? 'Total ' + ms + ' ms.' : ''}</div></div></div>`);
    },

    show(errors) {
      this.errors = errors; this.index = 0; this.draw();
    },

    draw() {
      const errors = this.errors, e = errors[this.index];
      const info = Roasts.ERRORS[e.key] || Roasts.ERRORS.unknown;
      const where = Stages.STAGES.find(s => s.id === e.stage);
      const roast = info.roast[(this.index) % info.roast.length];
      const tabs = errors.length > 1
        ? `<div class="case-tabs">${errors.map((x, i) => `<button class="case-tab ${i === this.index ? 'on' : ''}" data-i="${i}">Case ${i + 1}${x.line ? ' · L' + x.line : ''}</button>`).join('')}</div>` : '';
      const loc = e.line ? `line ${e.line}, column ${e.col}` : 'run time';
      this.shell(
        `${tabs}<div class="case-meta"><span class="pill bad">${esc(e.phase)}</span> <span class="muted">${where ? where.icon + ' ' + where.loc : ''}</span> ` +
        `${e.line ? `<button class="btn small jump" data-line="${e.line}" data-col="${e.col}">→ Line ${e.line} par jao</button>` : ''}</div>` +
        `<div class="real-error"><div class="re-label">ASLI COMPILER ERROR · ${loc}</div><div class="re-text">${esc(e.text)}</div>` +
        (e.snippet ? `<pre class="snippet">${esc(e.snippet)}</pre>` : '') + `</div>` +
        `<div class="verdict"><div class="angry-sprite">${Mascot.html('angry', [1, 0, 23, 15])}</div>` +
        `<div class="speech"><div class="who">Judge Citu</div><div class="roast">${esc(roast)}</div></div></div>` +
        `<div class="explain"><div class="re-label">SAMAJH NAHI AAYA? · beginner explanation</div><p>${esc(info.explain)}</p></div>`);
      this.el.querySelectorAll('.case-tab').forEach(b => b.addEventListener('click', () => { this.index = +b.dataset.i; this.draw(); }));
      const jump = this.el.querySelector('.jump');
      if (jump) jump.addEventListener('click', () => this.onJump(+jump.dataset.line, +jump.dataset.col));
    }
  };
  window.Courtroom = Courtroom;
})();
