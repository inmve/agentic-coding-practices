// the scheme on a practice page: it plays in a loop as soon as the page opens; a click stops it, another plays it again.
// The same step model as the main page's player (data-on, data-hot, data-good, data-t on the SVG parts).
// Escape and a click outside the window go back to the tier list.
document.querySelectorAll('.mfig[data-durations]').forEach(pop => {
  const durations = pop.dataset.durations.split(' ').map(Number);
  const poster = Number(pop.dataset.poster || durations.length - 1);
  const total = durations.reduce((a, b) => a + b, 0);
  const svg = pop.querySelector('svg');
  const parts = [...svg.querySelectorAll('[data-on]')], movers = [...svg.querySelectorAll('[data-t]')];
  const toned = [...svg.querySelectorAll('[data-hot],[data-good]')];
  svg.querySelectorAll('.draw').forEach(p => p.style.setProperty('--len', Math.ceil(p.getTotalLength())));
  const moves = movers.map(el => el.dataset.t.split(';').map(s => { const k = s.indexOf(':'); return [Number(s.slice(0, k)), s.slice(k + 1)]; }));
  const badge = document.createElement('span');
  badge.className = 'badge'; badge.textContent = '0:' + String(Math.round(total / 1000)).padStart(2, '0');
  pop.appendChild(badge);
  const bar = document.createElement('span'); bar.className = 'progress'; pop.appendChild(bar);
  const fills = durations.map(() => { const s = document.createElement('span'), b = document.createElement('b'), i = document.createElement('i'); b.appendChild(i); s.appendChild(b); bar.appendChild(s); return i; });
  const has = (el, name, i) => (el.dataset[name] || '').split(' ').includes(String(i));
  let elapsed = 0, last = null, step = -1, playing = false;
  function show(i) {
    step = i;
    parts.forEach(p => p.classList.toggle('on', has(p, 'on', i)));
    toned.forEach(el => { el.classList.toggle('hot', has(el, 'hot', i)); el.classList.toggle('good', has(el, 'good', i)); });
    movers.forEach((el, n) => { let value = moves[n][0][1]; for (const [from, v] of moves[n]) if (from <= i) value = v; el.style.transform = value; });
  }
  function stepAt(ms) { let t = 0; for (let i = 0; i < durations.length; i++) { t += durations[i]; if (ms < t) return i; } return durations.length - 1; }
  function frame(now) {
    if (!playing) return;
    if (last !== null) elapsed = (elapsed + now - last) % total;
    last = now;
    const i = stepAt(elapsed);
    if (i !== step) show(i);
    let start = 0;
    fills.forEach((f, k) => { f.style.transform = `scaleX(${Math.min(1, Math.max(0, (elapsed - start) / durations[k]))})`; start += durations[k]; });
    requestAnimationFrame(frame);
  }
  function still() { playing = false; pop.classList.remove('playing'); show(poster); }
  function play() { playing = true; elapsed = 0; last = null; step = -1; pop.classList.add('playing'); requestAnimationFrame(frame); }
  still();
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) { badge.remove(); return; }
  pop.style.cursor = 'pointer';
  pop.addEventListener('click', () => (playing ? still() : play()));
  // the page is opened to see the practice, so its scheme starts at once; a click still stops it
  play();
});
addEventListener('keydown', e => { if (e.key === 'Escape') location.href = document.querySelector('.close').href; });
