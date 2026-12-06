/* A tiny event bus so separate parts (courtroom, fight club, debugger, game layer)
   can talk without knowing about each other. */
(function () {
  const subs = {};
  window.CituBus = {
    on(ev, fn) { (subs[ev] = subs[ev] || []).push(fn); },
    emit(ev, data) { (subs[ev] || []).forEach(fn => { try { fn(data); } catch (e) { console.error(e); } }); }
  };
})();
