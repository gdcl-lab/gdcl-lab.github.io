/* ======================================================================
   Small helpers shared by every page. The menu and footer are built from
   data/site.yml (see build.py), so there is nothing to edit here.
   ====================================================================== */
(function(){
  const menu = document.getElementById('menu'); if(menu) menu.addEventListener('click', () => menu.classList.remove('open'));
})();

/* scroll reveal */
const io = new IntersectionObserver(es => es.forEach(e => { if(e.isIntersecting){ e.target.classList.add('in'); io.unobserve(e.target);} }), {threshold:.12});
document.querySelectorAll('.reveal').forEach(el => io.observe(el));

/* ---------- hero network animation ---------- */
(function(){
  const c = document.getElementById('gridnet'); if(!c) return;
  const ctx = c.getContext('2d'); let w,h,nodes=[];
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function resize(){
    w = c.width = c.offsetWidth; h = c.height = c.offsetHeight;
    const n = Math.max(18, Math.floor(w*h/22000));
    nodes = Array.from({length:n}, () => ({x:Math.random()*w, y:Math.random()*h, vx:(Math.random()-.5)*.25, vy:(Math.random()-.5)*.25}));
  }
  function draw(){
    ctx.clearRect(0,0,w,h);
    for(const a of nodes){
      if(!reduce){ a.x+=a.vx; a.y+=a.vy; if(a.x<0||a.x>w)a.vx*=-1; if(a.y<0||a.y>h)a.vy*=-1; }
    }
    for(let i=0;i<nodes.length;i++) for(let j=i+1;j<nodes.length;j++){
      const a=nodes[i], b=nodes[j], d=Math.hypot(a.x-b.x,a.y-b.y);
      if(d<150){ ctx.strokeStyle='rgba(10,135,200,'+(0.35*(1-d/150))+')'; ctx.lineWidth=1; ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); ctx.stroke(); }
    }
    for(const a of nodes){ ctx.fillStyle='rgba(21,165,115,.8)'; ctx.beginPath(); ctx.arc(a.x,a.y,2.4,0,6.283); ctx.fill(); }
    if(!reduce) requestAnimationFrame(draw);
  }
  resize(); draw(); window.addEventListener('resize', ()=>{resize(); if(reduce) draw();});
})();

/* ---------- swing equation demo ----------
   (2H/ws) d2δ/dt2 = Pm - Pmax sin δ - D dδ/dt   (δ in rad, time in s, ws = 2π·50 rad/s)
   Start at the pre-disturbance equilibrium (Pm = 0.5), then step to the chosen Pm at t = 0.5 s. */
(function(){
  const cv = document.getElementById('swing'); if(!cv) return;
  const ctx = cv.getContext('2d');
  const sH=document.getElementById('sH'), sD=document.getElementById('sD'), sP=document.getElementById('sP');
  const vH=document.getElementById('vH'), vD=document.getElementById('vD'), vP=document.getElementById('vP'), st=document.getElementById('status');
  const Pmax=1.5, ws=2*Math.PI*50, P0=0.5, T=8, dt=0.002;

  function simulate(H,D,Pm){
    let d=Math.asin(P0/Pmax), w=0, out=[], unstable=false;
    for(let t=0;t<=T;t+=dt){
      const P = t<0.5 ? P0 : Pm;
      const acc = (ws/(2*H))*(P - Pmax*Math.sin(d) - D*w);
      w += acc*dt; d += w*dt;
      out.push([t,d]);
      if(d>Math.PI){ unstable=true; }
      if(d>4*Math.PI) break;
    }
    return {out, unstable};
  }
  function render(){
    const H=+sH.value, D=+sD.value, Pm=+sP.value;
    vH.textContent=H.toFixed(1); vD.textContent=D.toFixed(1); vP.textContent=Pm.toFixed(2);
    const r=devicePixelRatio||1, W=cv.clientWidth, Hh=cv.clientHeight;
    cv.width=W*r; cv.height=Hh*r; ctx.setTransform(r,0,0,r,0,0);
    ctx.clearRect(0,0,W,Hh);
    const {out,unstable}=simulate(H,D,Pm);
    const ymin=0, ymax=Math.max(Math.PI*1.1, Math.max(...out.map(p=>p[1]))*1.05);
    const pad={l:42,r:12,t:14,b:28};
    const X=t=>pad.l+(t/T)*(W-pad.l-pad.r), Y=d=>Hh-pad.b-((d-ymin)/(ymax-ymin))*(Hh-pad.t-pad.b);
    // grid + axes
    ctx.strokeStyle='rgba(255,255,255,.12)'; ctx.fillStyle='#9fb6d1'; ctx.font='11px sans-serif'; ctx.lineWidth=1;
    for(let k=0;k<=4;k++){ const dd=ymin+(ymax-ymin)*k/4; ctx.beginPath(); ctx.moveTo(pad.l,Y(dd)); ctx.lineTo(W-pad.r,Y(dd)); ctx.stroke(); ctx.fillText((dd*180/Math.PI).toFixed(0)+'°',4,Y(dd)+4); }
    for(let t=0;t<=T;t+=2){ ctx.fillText(t+' s',X(t)-8,Hh-8); }
    // 180 deg line
    ctx.setLineDash([5,4]); ctx.strokeStyle='#B5651D'; ctx.beginPath(); ctx.moveTo(pad.l,Y(Math.PI)); ctx.lineTo(W-pad.r,Y(Math.PI)); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle='#B5651D'; ctx.fillText('180° limit',W-pad.r-60,Y(Math.PI)-5);
    // trace
    const g=ctx.createLinearGradient(pad.l,0,W,0); g.addColorStop(0,'#15A573'); g.addColorStop(1,'#0A87C8');
    ctx.strokeStyle=g; ctx.lineWidth=2.5; ctx.beginPath();
    out.forEach((p,i)=>{ const x=X(p[0]), y=Y(p[1]); i?ctx.lineTo(x,y):ctx.moveTo(x,y); }); ctx.stroke();
    if(Pm>=Pmax*0.999 || unstable){ st.textContent='Unstable: the rotor angle runs away (loss of synchronism).'; st.style.color='#ff9d6b'; }
    else { st.textContent='Stable: oscillations settle to a new equilibrium at '+(Math.asin(Pm/Pmax)*180/Math.PI).toFixed(1)+'°.'; st.style.color='#5be3b0'; }
  }
  [sH,sD,sP].forEach(s=>s.addEventListener('input',render));
  window.addEventListener('resize',render); render();
})();

/* ---------- publication filter ---------- */
(function(){
  const chips = document.querySelectorAll('#chips .chip');
  const pubs = document.querySelectorAll('.pub');
  chips.forEach(c => c.addEventListener('click', () => {
    chips.forEach(x => x.classList.remove('on')); c.classList.add('on');
    const f = c.dataset.f;
    pubs.forEach(p => p.classList.toggle('hide', f !== 'all' && p.dataset.type !== f));
  }));
})();

/* ---------- home: events slideshow ---------- */
(function(){
  const show = document.getElementById('show'); if(!show) return;
  const slides = show.querySelectorAll('.h-slide'), dots = show.querySelectorAll('.h-dots button');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let i = 0, timer = null;
  function go(n){
    slides[i].classList.remove('on'); dots[i].classList.remove('on');
    i = (n + slides.length) % slides.length;
    slides[i].classList.add('on'); dots[i].classList.add('on');
  }
  function start(){ if(!reduce){ stop(); timer = setInterval(() => go(i + 1), 5000); } }
  function stop(){ if(timer) clearInterval(timer); timer = null; }
  show.querySelector('.prev').addEventListener('click', () => { go(i - 1); start(); });
  show.querySelector('.next').addEventListener('click', () => { go(i + 1); start(); });
  dots.forEach((d, k) => d.addEventListener('click', () => { go(k); start(); }));
  show.addEventListener('mouseenter', stop); show.addEventListener('mouseleave', start);
  show.addEventListener('focusin', stop); show.addEventListener('focusout', start);
  let x0 = null;
  show.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; }, {passive:true});
  show.addEventListener('touchend', e => { if(x0 === null) return; const dx = e.changedTouches[0].clientX - x0; if(Math.abs(dx) > 40){ go(i + (dx < 0 ? 1 : -1)); start(); } x0 = null; });
  start();
})();

/* ---------- home: equations drifting on sine paths behind the hero ---------- */
(function(){
  const box = document.querySelector('.h-eqs'); if(!box) return;
  const eqs = [...box.querySelectorAll('.eq')];
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let W = 0, H = 0;
  const st = eqs.map(() => ({
    x: Math.random(), y: 0.08 + Math.random() * 0.62,        // haphazard start (fractions of the hero)
    vx: (Math.random() < .5 ? -1 : 1) * (0.008 + Math.random() * 0.012),  // drift speed, hero widths per second
    A: 10 + Math.random() * 26,                               // sine amplitude in px
    w: 0.35 + Math.random() * 0.6,                            // angular speed, rad/s
    ph: Math.random() * Math.PI * 2
  }));
  function size(){ W = box.clientWidth; H = box.clientHeight; }
  function place(t){
    eqs.forEach((el, i) => {
      const s = st[i], ew = el.offsetWidth;
      let fx = (s.x + s.vx * t) % 1; if(fx < 0) fx += 1;      // wrap around the edges
      const x = fx * (W + ew) - ew;
      const y = s.y * H + s.A * Math.sin(s.w * t + s.ph);
      el.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
    });
  }
  size(); window.addEventListener('resize', size);
  if(reduce){ place(0); return; }
  const t0 = performance.now();
  (function loop(now){ place((now - t0) / 1000); requestAnimationFrame(loop); })(t0);
})();

/* ---------- photo gallery: click a photo to enlarge it ---------- */
(function(){
  const links = [...document.querySelectorAll('[data-gal] a')]; if(!links.length || !window.HTMLDialogElement) return;
  const dlg = document.createElement('dialog'); dlg.className = 'lb'; dlg.setAttribute('aria-label', 'Photo viewer');
  dlg.innerHTML = '<button class="lb-x" type="button" aria-label="Close">&times;</button><button class="lb-p" type="button" aria-label="Previous photo">&lsaquo;</button><button class="lb-n" type="button" aria-label="Next photo">&rsaquo;</button><figure><img alt=""><figcaption></figcaption><p class="lb-desc"></p></figure>';
  document.body.appendChild(dlg);
  const img = dlg.querySelector('img'), cap = dlg.querySelector('figcaption'), desc = dlg.querySelector('.lb-desc'); let i = 0;
  function show(n){ i = (n + links.length) % links.length; img.src = links[i].href; img.alt = links[i].dataset.caption || ''; cap.textContent = links[i].dataset.caption || ''; desc.textContent = links[i].dataset.desc || ''; }
  links.forEach((a, k) => a.addEventListener('click', e => { e.preventDefault(); show(k); dlg.showModal(); }));
  dlg.querySelector('.lb-x').addEventListener('click', () => dlg.close());
  dlg.querySelector('.lb-p').addEventListener('click', () => show(i - 1));
  dlg.querySelector('.lb-n').addEventListener('click', () => show(i + 1));
  dlg.addEventListener('click', e => { if(e.target === dlg) dlg.close(); });
  dlg.addEventListener('keydown', e => { if(e.key === 'ArrowLeft') show(i - 1); if(e.key === 'ArrowRight') show(i + 1); });
})();

/* ---------- open-positions bar: hides expired items, rotates when there are several ---------- */
(function(){
  const bar = document.getElementById('vbar'); if(!bar) return;
  const today = new Date().toISOString().slice(0, 10);
  let items = [...bar.querySelectorAll('.vbar-item')].filter(a => { const ok = !a.dataset.until || a.dataset.until >= today; if(!ok) a.remove(); return ok; });
  if(!items.length){ bar.remove(); return; }
  let k = 0, paused = false;
  items.forEach((a, n) => a.classList.toggle('on', n === 0));
  if(items.length < 2 || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  bar.addEventListener('mouseenter', () => paused = true); bar.addEventListener('mouseleave', () => paused = false);
  bar.addEventListener('focusin', () => paused = true); bar.addEventListener('focusout', () => paused = false);
  setInterval(() => { if(paused) return; items[k].classList.remove('on'); k = (k + 1) % items.length; items[k].classList.add('on'); }, 5000);
})();
