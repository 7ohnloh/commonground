// CommonGround app logic, ported from the team's artifact.
// The markup lives in markup.html, the data in ./data/*.json, photos in /public/photos.
// initArtifact() runs once after the markup is on the page.
import cgData from './data/cg.json'
import ctxData from './data/context.json'
import awardsData from './data/awards.json'
import erasData from './data/eras.json'
import photosData from './data/photos.json'
import quotesData from './data/quotes.json'
import './value-shapes.js' // Value shapes tab: adds its own nav link, section and #value-shapes route

let started = false

export function initArtifact() {
  if (started) return
  started = true
  
  const CG = cgData;
  const DIMS = CG.dims, THIN = 30, NS = 'http://www.w3.org/2000/svg';
  const DCOL = ['#94745A','#F59419','#F76685','#D98DB7','#B92150','#42A9BC','#6C9C60','#084A22','#005F89','#8F71A5'];
  const WHAT = ["Appearance, beauty, facade, form, proportions, materials, visual identity","Accessibility, circulation, spatial layout, convenience, usability, adaptability","Place identity, sense of place, familiarity, belonging, emotional wellbeing, fulfilment","Social interaction, inclusivity, community engagement, sense of belonging, public gathering spaces","Heritage, historical significance, cultural identity, symbolism, collective memory, architectural traditions","Greenery, natural ventilation, energy efficiency, sustainability, climate responsiveness","Property value, commercial activity, tourism, maintenance costs, economic contribution, long-term financial viability","Structural integrity, construction quality, craftsmanship, material durability, design detailing, technical innovation","Physical health, mental wellbeing, psychological restoration, stress reduction, safety, thermal and acoustic comfort, quality of life","Integration with surroundings, urban connectivity, relationship with neighbouring buildings, site responsiveness, neighbourhood character, contribution to the urban landscape"];
  const C = { blue:'#C99A1E', neu:'#F05628', ora:'#A33C5A', ink:'#191817', paper:'#ECE8E0', blueP:'#F5C64F', oraP:'#D45A7A', cov:'#F05628' };
  const RES = ['#FDF5DE','#FAE1A0',C.blueP,'#E0A714',C.blue];
  const CENTRAL = new Set(['DOWNTOWN CORE','MARINA EAST','MARINA SOUTH','MUSEUM','NEWTON','ORCHARD','OUTRAM','RIVER VALLEY','ROCHOR','SINGAPORE RIVER','STRAITS VIEW']);
  const rgb = h => [1,3,5].map(i => parseInt(h.slice(i,i+2),16));
  const hex = a => '#'+a.map(v=>Math.round(v).toString(16).padStart(2,'0')).join('');
  const mix = (a,b,t) => { const A=rgb(a),B=rgb(b); return hex(A.map((v,i)=>v+(B[i]-v)*t)); };
  const ramp = (s,t) => { t=Math.max(0,Math.min(1,t)); const n=s.length-1, i=Math.min(n-1,Math.floor(t*n)); return mix(s[i],s[i+1],t*n-i); };
  const title = s => s.toLowerCase().replace(/(^|[\s-])\w/g, m => m.toUpperCase());
  const fmt = n => n.toLocaleString('en-SG');
  const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const FULL = d => d==='Technical' ? 'Technical & Architectural Quality' : d;
  CG.areas.forEach(a => a.n = CG.buildings.filter(b => b.area === a.id).length);
  const rich = CG.areas.filter(a => a.P >= THIN);
  const mP = rich.reduce((s,a)=>s+a.P,0)/rich.length, mE = rich.reduce((s,a)=>s+a.E,0)/rich.length;
  const mBP = CG.buildings.reduce((s,b)=>s+b.P,0)/CG.buildings.length, mBE = CG.buildings.reduce((s,b)=>s+b.E,0)/CG.buildings.length;
  // Gap blobs: only buildings with real numbers on both sides (pubReal from build_public_map_data.py, expReal from build_map_data.py)
  const bothReal = b => b.pubReal && b.expReal, realBs = CG.buildings.filter(bothReal);
  const mRP = realBs.reduce((s,b)=>s+b.P,0)/Math.max(1,realBs.length), mRE = realBs.reduce((s,b)=>s+b.E,0)/Math.max(1,realBs.length);
  const gap = (P,E,p0,e0) => { const p=P/p0, e=E/e0; return (p+e) ? (p-e)/(p+e) : 0; };
  // Public-only "everyday places": malls, food centres, parks and attractions. Experts rarely write about them, so they have no expert
  // numbers (cg.json, 9 Dec) and stay out of Gap. Their public comments still count in Value dimensions and Map limits.
  const PUBLIC_ONLY = new Set(['gsm','tphub','wwp','srp','prp','lgl','zoo','sbp','nex','flyr','merl','sunt','ion','ngac','fcp','cgdn','dxp','krp','demp','tek','ccx','npc','amkh','bedr','admp','wcc','wrl','wayp','pwp','newt','maxw','btnr','sbwr','hpv','bbc','labp','mfp','hort','jun8','tmal','clem']);
  const gapP = a => a.P - CG.buildings.reduce((s,b) => s + (b.area===a.id && PUBLIC_ONLY.has(b.id) ? b.P : 0), 0);
  const gapN = a => CG.buildings.filter(b => b.area===a.id && PUBLIC_ONLY.has(b.id)).length;
  const gRich = CG.areas.filter(a => gapP(a) >= THIN);
  const mGP = gRich.reduce((s,a)=>s+gapP(a),0)/Math.max(1,gRich.length), mGE = gRich.reduce((s,a)=>s+a.E,0)/Math.max(1,gRich.length);
  const maxEv = Math.max(...CG.areas.map(a => Math.log(1+a.P+a.E*8)));
  const maxPop = Math.max(...CG.areas.map(a => a.pop));
  const dimMax = DIMS.map((d,i) => Math.max(...CG.areas.map(a => a.pub[i]+a.exp[i])));
  const dimMean = DIMS.map((d,i) => { const r = CG.areas.filter(a=>a.P>=THIN); return r.reduce((s,a)=>s+(a.pub[i]+a.exp[i])/(a.P+a.E),0)/r.length; });
  const pct = (b,i) => ({ p: b.P ? Math.round(b.pub[i]/b.P*100) : 0, e: b.E ? Math.round(b.exp[i]/b.E*100) : 0 });
  
  const MODES = [
    { id:'gap', num:'A', label:'Gap', q:'Where do experts and the public differ?', drawn:'Yellow = experts write more about a place. Pink = the public does. Darker = bigger gap; orange = balanced.', does:'Find buildings where expert and public views differ.', ramp:'linear-gradient(90deg,#C99A1E,#F5C64F 17%,#F5C64F 33%,#F05628 50%,#D45A7A 67%,#D45A7A 83%,#A33C5A)', lo:'Experts more', mid:'Balanced', hi:'Public more', hatch:true },
    { id:'value', num:'B', label:'Value dimensions', q:'Which places carry these values?', drawn:'Each value has its own colour. An area takes the colour of the value mentioned most, relative to the city average. Blended colours = values that co-occur. Stronger colour = more voices.', does:'Find precedents for a brief. See which values co-occur.', hatch:true },
    { id:'silence', num:'', label:'Map limits', q:'Where we haven’t found evidence yet', drawn:'This view shows the limits of our search so far, not of the places. Darker orange = more public comments and award texts found. Pale or hatched = we haven’t found evidence here yet.', does:'See where our data runs out before drawing conclusions.', ramp:'linear-gradient(90deg,#EFE9DD,#F05628)', lo:'Not found yet', mid:'', hi:'Most found', hatch:true },
    { id:'recog', num:'C', label:'Recognition', q:'Do design awards go where people live?', drawn:'Yellow = where people live; darker = more residents. Black circles = design awards won in each area.', does:'Check whether design awards reach where people live.', ramp:`linear-gradient(90deg,${RES.join(',')})`, lo:'Few residents', mid:'', hi:'Many residents', hatch:false }
  ];
  const S = { mode:'gap', dims:[], hover:null, open:null, pinned:false };
  const $ = id => document.getElementById(id);
  const el = (tag, attrs, parent) => { const e=document.createElementNS(NS,tag); for (const k in attrs) e.setAttribute(k,attrs[k]); parent && parent.appendChild(e); return e; };
  
  function areaFill(a) {
    const m = S.mode;
    if (m==='silence') { const t=Math.log(1+a.P+a.E*8)/maxEv; return mix(C.paper,C.cov,.04+.86*t*t); }
    if (m==='recog') return a.pop ? ramp(RES, .15+.85*Math.sqrt(a.pop/maxPop)) : C.paper;
    if (m==='value') {
      if (!S.dims.length || a.P < THIN) return C.paper;
      let w=0, acc=[0,0,0], vol=0;
      S.dims.forEach(i => { const idx = ((a.pub[i]+a.exp[i])/(a.P+a.E)) / dimMean[i]; const wt = Math.pow(idx,5); const c=rgb(DCOL[i]); acc=acc.map((v,k)=>v+c[k]*wt); w+=wt; vol+=(a.pub[i]+a.exp[i])/dimMax[i]; });
      return mix(C.paper, hex(acc.map(v=>v/w)), .3+.65*Math.min(1, Math.sqrt(vol/S.dims.length)));
    }
    const gp = gapP(a);   // Gap leaves out public-only everyday places
    if (gp < THIN) return C.paper;
    return ramp([C.blue,C.blueP,C.blueP,C.neu,C.oraP,C.oraP,C.ora],(gap(gp,a.E,mGP,mGE)*1.15+1)/2);
  }
  
  // Build static layers
  const areaEls = CG.areas.map(a => {
    const p = el('path',{d:a.d,class:'area'},$('gAreas'));
    p.addEventListener('mouseenter',()=>hover('a',a));
    p.addEventListener('mousemove',e=>moveTip(e));
    return p;
  });
  const hatchEls = CG.areas.map(a => a.P < THIN ? el('path',{d:a.d,fill:'url(#hatch)',stroke:'#FBF9F4','stroke-width':.9,'vector-effect':'non-scaling-stroke',opacity:.85},$('gHatch')) : null);
  const awardEls = CG.areas.filter(a=>a.awards>0).map(a => {
    const g = el('g',{},$('gAwards'));
    const c = el('circle',{cx:a.cx,cy:a.cy,fill:'#D9A51E',stroke:'#fff','stroke-width':1.5,'vector-effect':'non-scaling-stroke'},g);
    const t = el('text',{x:a.cx,'text-anchor':'middle'},g); t.textContent = a.awards;
    return {a,c,t};
  });
  const dotParts = [];
  
  const ringEls = CG.buildings.map(b => {
    const g = el('g',{class:'dot',tabindex:0,role:'button','aria-label':b.name+', open profile'},$('gDots'));
    const hit = el('circle',{cx:b.x,cy:b.y,fill:'transparent'},g);
    const ring = el('circle',{cx:b.x,cy:b.y,fill:'none',stroke:'#17161A','stroke-width':1.2,'vector-effect':'non-scaling-stroke',opacity:0},g);
    const dot = el('circle',{cx:b.x,cy:b.y,fill:'#17161A',stroke:'#FBF9F4','stroke-width':1.4,'vector-effect':'non-scaling-stroke'},g);
    dotParts.push([hit,ring,dot]);
    g.addEventListener('mouseenter',()=>{ hover('b',b); if (!S.pinned) showPop(b); });
    g.addEventListener('mouseleave',()=>{ if (!S.pinned) schedHide(); });
    g.addEventListener('focus',()=>{ hover('b',b); showPop(b); });
    g.addEventListener('click',e=>{ if (dragMoved) return; e.stopPropagation(); openBuilding(b,false); });
    g.addEventListener('keydown',e=>{ if(e.key==='Enter'||e.key===' '){ e.preventDefault(); openBuilding(b,false); } });
    return ring;
  });
  
  function drawBlobs() {
    const G = $('gBlobs'); G.innerHTML = ''; G.style.mixBlendMode = S.mode==='value' ? 'normal' : 'multiply';
    const k = vb[2]/VB0[2];
    CG.buildings.forEach(b => {
      if (!showB(b)) return;
      const base = 10 + Math.sqrt(b.P+b.E*8)*.95;
      if (S.mode==='value') {
        const n = S.dims.length;
        S.dims.forEach((i,j) => {
          const v = b.pub[i]+b.exp[i], ang = j/n*Math.PI*2 - Math.PI/2, off = n>1 ? 7 : 0;
          el('circle',{cx:b.x+Math.cos(ang)*off,cy:b.y+Math.sin(ang)*off,r:6+Math.sqrt(v)*2.2,fill:DCOL[i],filter:'url(#glow)',opacity:.5},G);
        });
        return;
      }
      if (S.mode==='recog' || S.mode==='silence' || !bothReal(b)) return;
      const fill = S.mode==='gap' ? ramp([C.blue,C.neu,C.ora],(gap(b.P,b.E,mRP,mRE)*1.4+1)/2) : '#5E5A52';
      el('circle',{cx:b.x,cy:b.y,r:base*.85,fill,filter:'url(#glow)',opacity:.4},G);
    });
  }
  
  // ---- Pan & zoom ----
  const VB0 = [14,0,980,642], R = VB0[3]/VB0[2];
  const HOME = [-216,-131,1320,1320*R];  // padded so the search bar clears the island
  const MAXW = 1700; let vb = HOME.slice(), anim = null;
  const MINW = 90;
  function clampVB(v) {
    let [x,y,w,h] = v; w = Math.max(MINW, Math.min(MAXW, w)); h = w*R;
    const cx = Math.max(VB0[0], Math.min(VB0[0]+VB0[2], x+w/2)), cy = Math.max(VB0[1], Math.min(VB0[1]+VB0[3], y+h/2));
    return [cx-w/2, cy-h/2, w, h];
  }
  function applyVB() {
    $('map').setAttribute('viewBox', vb.join(' '));
    const k = vb[2]/VB0[2];
    dotParts.forEach(([h,r,d])=>{ h.setAttribute('r',12*k); r.setAttribute('r',9*k); d.setAttribute('r',3.6*Math.max(k,.35)); });
    $('lbl').style.fontSize = (20*k)+'px'; $('lbl').style.strokeWidth = (4*k)+'px';
    awardEls.forEach(({a,c,t}) => { const s = Math.max(k,.3); c.setAttribute('r',(7+Math.sqrt(a.awards)*3.6)*s); t.setAttribute('y',a.cy+3.8*s); t.style.fontSize=(Math.min(13,9+a.awards*.3)*s)+'px'; });
    $('hatch').setAttribute('patternTransform','rotate(45) scale('+k+')');
    $('glow').firstElementChild.setAttribute('stdDeviation', 9*k);
    $('scale').style.display = k < .98 ? 'none' : '';
    placePop();
  }
  function zoomTo(target, ms=750) {
    cancelAnimationFrame(anim); target = clampVB(target); const from = vb.slice(), t0 = performance.now();
    const ease = x => x<.5 ? 4*x*x*x : 1-Math.pow(-2*x+2,3)/2;
    const step = now => { const t = Math.min(1,(now-t0)/ms), e = ease(t); vb = from.map((v,i)=>v+(target[i]-v)*e); applyVB(); if (t<1) anim = requestAnimationFrame(step); };
    anim = requestAnimationFrame(step);
  }
  function svgPoint(cx, cy) { const pt = $('map').createSVGPoint(); pt.x = cx; pt.y = cy; return pt.matrixTransform($('map').getScreenCTM().inverse()); }
  function zoomAt(cx, cy, factor) {
    cancelAnimationFrame(anim);
    const p = svgPoint(cx, cy); const w = Math.max(MINW, Math.min(MAXW, vb[2]*factor)); const f = w/vb[2];
    vb = clampVB([p.x-(p.x-vb[0])*f, p.y-(p.y-vb[1])*f, w, w*R]); applyVB();
  }
  $('map').addEventListener('wheel', e => { if (!e.ctrlKey) return; e.preventDefault(); zoomAt(e.clientX, e.clientY, Math.exp(e.deltaY*0.01)); }, { passive:false });
  $('map').addEventListener('dblclick', e => { e.preventDefault(); zoomAt(e.clientX, e.clientY, .5); });
  let drag = null, dragMoved = false; const pointers = new Map();
  $('map').addEventListener('pointerdown', e => {
    pointers.set(e.pointerId, {x:e.clientX, y:e.clientY});
    if (pointers.size===1) { drag = { x:e.clientX, y:e.clientY, vb:vb.slice() }; dragMoved = false; }
  });
  window.addEventListener('pointermove', e => {
    if (!pointers.has(e.pointerId)) return;
    const prev = pointers.get(e.pointerId); pointers.set(e.pointerId, {x:e.clientX, y:e.clientY});
    if (pointers.size===2) {
      const [a,b] = [...pointers.values()]; const others = [...pointers.entries()].find(([id])=>id!==e.pointerId)[1];
      const d0 = Math.hypot(prev.x-others.x, prev.y-others.y), d1 = Math.hypot(a.x-b.x, a.y-b.y);
      if (d0 > 0) zoomAt((a.x+b.x)/2, (a.y+b.y)/2, d0/d1); dragMoved = true; return;
    }
    if (!drag) return;
    const dx = e.clientX-drag.x, dy = e.clientY-drag.y;
    if (!dragMoved && Math.hypot(dx,dy) < 4) return;
    if (!dragMoved) { dragMoved = true; $('map').classList.add('drag'); try { $('map').setPointerCapture(e.pointerId); } catch(_){} }
    const r = $('map').getBoundingClientRect(), s = Math.max(drag.vb[2]/r.width, drag.vb[3]/r.height);
    cancelAnimationFrame(anim); vb = clampVB([drag.vb[0]-dx*s, drag.vb[1]-dy*s, drag.vb[2], drag.vb[3]]); applyVB();
  });
  const endPtr = e => { pointers.delete(e.pointerId); if (!pointers.size) { drag = null; $('map').classList.remove('drag'); setTimeout(()=>dragMoved=false, 0); } };
  window.addEventListener('pointerup', endPtr); window.addEventListener('pointercancel', endPtr);
  $('map').addEventListener('mouseleave',()=>{ hover(null); if (!S.pinned) schedHide(); });
  $('map').addEventListener('click', e => { if (!dragMoved && !e.target.closest('.dot')) closePop(); });
  const zoomBy = f => { const w = Math.max(MINW, Math.min(MAXW, vb[2]*f)), cx = vb[0]+vb[2]/2, cy = vb[1]+vb[3]/2; zoomTo([cx-w/2, cy-w*R/2, w, w*R], 420); };
  $('zIn').onclick = () => zoomBy(.7);
  $('zOut').onclick = () => zoomBy(1/.7);
  const mapBox = $('mapBox'), expandButton = $('mapExpand');
  const mapExpanded = () => document.fullscreenElement === mapBox || mapBox.classList.contains('map-expanded');
  function syncMapExpand() {
    const expanded = mapExpanded();
    const label = expanded ? 'Exit full screen' : 'Full screen';
    expandButton.toggleAttribute('data-expanded', expanded);
    expandButton.setAttribute('aria-label', label);
    $('mapExpandText').textContent = label;
    requestAnimationFrame(applyVB);
  }
  expandButton.onclick = async () => {
    if (document.fullscreenElement === mapBox) {
      await document.exitFullscreen();
    } else if (mapBox.classList.contains('map-expanded')) {
      mapBox.classList.remove('map-expanded');
    } else {
      try {
        await mapBox.requestFullscreen();
      } catch {
        mapBox.classList.add('map-expanded');
      }
    }
    syncMapExpand();
  };
  document.addEventListener('fullscreenchange', syncMapExpand);
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && !e.defaultPrevented && mapBox.classList.contains('map-expanded')) {
      mapBox.classList.remove('map-expanded');
      syncMapExpand();
      expandButton.focus({preventScroll:true});
    }
  });
  requestAnimationFrame(applyVB);  // apply the starting view once the 870px map box has its size
  
  // ---- Controls ----
  MODES.forEach(m => {
    const b = document.createElement('button'); b.type='button'; b.className='mode'; b.dataset.id=m.id;
    b.innerHTML = `<span class="t"><b>${m.label}</b><i>${m.num}</i></span><span class="q">${m.q}</span>`;
    b.onclick = () => { if (m.id==='value' && S.mode!=='value') S.dims=[]; S.mode=m.id; update(); };
    if (m.id==='silence') { b.classList.add('lim'); b.innerHTML = `<span class="t"><b>${m.label}</b></span><span class="q">${m.q}</span>`; $('modes').after(b); } else $('modes').appendChild(b);
  });
  DIMS.forEach((d,i) => {
    const b = document.createElement('button'); b.type='button'; b.className='chip'; b.textContent=d; b.style.setProperty('--c', DCOL[i]);
    b.onclick = () => { S.dims = S.dims.includes(i) ? S.dims.filter(x=>x!==i) : [...S.dims, i]; update(); }; $('chips').appendChild(b);
  });
  
  function hover(k, x) { S.hover = k ? {k,x} : null; readout(); }
  let lastMouse = null;
  function moveTip(e) { lastMouse = {x:e.clientX, y:e.clientY}; placeTip(); }
  function placeTip() {
    const tip = $('tip'); if (tip.hidden || !lastMouse) return;
    const card = tip.parentElement.getBoundingClientRect();
    let x = lastMouse.x - card.left + 16, y = lastMouse.y - card.top + 16;
    if (x + tip.offsetWidth > card.width - 10) x = lastMouse.x - card.left - tip.offsetWidth - 16;
    if (y + tip.offsetHeight > card.height - 10) y = lastMouse.y - card.top - tip.offsetHeight - 16;
    tip.style.left = x+'px'; tip.style.top = y+'px';
  }
  function readout() {
    const M = MODES.find(m=>m.id===S.mode), h = S.hover;
    $('hl').setAttribute('d', h && h.k==='a' ? h.x.d : '');
    ringEls.forEach((e,i)=>e.setAttribute('opacity', (h && h.k==='b' && h.x===CG.buildings[i]) || S.open===CG.buildings[i] ? 1 : 0));
    if (!(h && h.k==='a') || dragging()) { $('tip').hidden = true; return; }
    const a = h.x, thin = a.P < THIN, none = a.P === 0; let l1 = '', l2 = '';
    if (S.mode==='gap') { const gp=gapP(a), po=gapN(a), g=gap(gp,a.E,mGP,mGE); l1 = none ? 'No buildings tracked here yet' : gp < THIN ? 'Not enough evidence yet' : (Math.abs(g)<.15 ? 'Balanced attention' : (g>0?'Public-led':'Expert-led')); l2 = none ? '' : fmt(gp)+' public · '+fmt(a.E)+' expert across '+(a.n-po)+' building'+(a.n-po===1?'':'s')+(po ? ' (not counting '+po+' public-only place'+(po===1?'':'s')+')' : ''); }
    if (S.mode==='silence') { l1 = none ? 'We haven’t found evidence here yet' : thin ? 'Little found here so far' : 'Enough found to compare'; l2 = none ? '' : 'Found so far: '+fmt(a.P)+' public · '+fmt(a.E)+' expert'; }
    if (S.mode==='value') {
      if (thin) { l1 = none ? 'No buildings tracked here yet' : 'Not enough evidence yet'; l2 = none ? '' : fmt(a.P)+' public · '+fmt(a.E)+' expert (needs '+THIN+' public)'; }
      else if (!S.dims.length) l1 = 'Pick values to compare';
      else { const r = S.dims.map(i=>[i, ((a.pub[i]+a.exp[i])/(a.P+a.E))/dimMean[i]]).sort((x,y)=>y[1]-x[1]); l1 = 'Most vocal about '+DIMS[r[0][0]]; l2 = r.map(([i,v])=>DIMS[i]+' '+(v>=1?'+':'')+Math.round((v-1)*100)+'%').join(' · ')+' vs city average'; }
    }
    if (S.mode==='recog') { l1 = (a.pop ? '~'+a.pop+'k residents' : 'Almost no residents'); l2 = a.awards+' design award'+(a.awards===1?'':'s'); }
    $('tip').innerHTML = `<div class="k">${esc(M.label)}</div><div class="t">${esc(title(a.id))}</div><div class="l">${esc(l1)}</div>${l2?`<div class="l">${esc(l2)}</div>`:''}`;
    $('tip').hidden = false; placeTip();
  }
  const dragging = () => $('map').classList.contains('drag');
  
  function update() {
    const M = MODES.find(m=>m.id===S.mode);
    document.querySelectorAll('.mode').forEach(b=>b.setAttribute('aria-pressed', b.dataset.id===S.mode));
    document.querySelectorAll('.chip').forEach((b,i)=>b.setAttribute('aria-pressed', S.dims.includes(i)));
    $('dimWrap').hidden = S.mode!=='value';
    $('drawn').textContent=M.drawn;
    $('rampWrap').hidden = !M.ramp;
    if (M.ramp) { $('ramp').style.background=M.ramp; $('lo').textContent=M.lo; $('mid').textContent=M.mid; $('hi').textContent=M.hi; }
    $('hatchKey').style.display = M.hatch ? 'flex' : 'none';
    $('awardKey').style.display = S.mode==='recog' ? 'flex' : 'none';
    $('bldKey').style.display = S.mode==='recog' ? 'none' : 'flex';
    areaEls.forEach((p,i)=>p.style.fill=areaFill(CG.areas[i]));
    hatchEls.forEach(h=>h && (h.style.display = M.hatch ? '' : 'none'));
    $('gAwards').style.display = S.mode==='recog' ? '' : 'none';
    drawBlobs(); readout(); if (typeof renderSoWhat==='function') renderSoWhat();
    placeDims();
  }
  // Value buttons sit inside "What's on the map?" until a value is picked, then move above the Legend
  function placeDims() {
    if (S.mode === 'value' && S.dims.length) $('legend').before($('dimWrap'));
    else $('swGrid').after($('dimWrap'));
  }
  
  // ---- Popup ----
  let hideT = null;
  function schedHide(){ clearTimeout(hideT); hideT = setTimeout(()=>{ if (!S.pinned) closePop(); }, 220); }
  $('pop').addEventListener('mouseenter',()=>clearTimeout(hideT));
  $('pop').addEventListener('mouseleave',()=>{ if (!S.pinned) schedHide(); });
  function showPop(b) {
    clearTimeout(hideT);
    if (S.open === b && !$('pop').hidden) return;
    S.open = b;
    const both=[], pubM=[], expM=[];
    DIMS.forEach((d,i)=>{ const s=pct(b,i), c=classify(b,i);
      if (c==='shared') both.push([d,s.p+s.e]); else if (c==='pub') pubM.push([d,s.p-s.e]); else if (c==='exp') expM.push([d,s.e-s.p]); });
    const top = a => a.sort((x,y)=>y[1]-x[1]).slice(0,3).map(x=>x[0]);
    const yr = b.year ? (/Park|Zoo|Gardens/.test(b.type+b.name) ? 'Opened ' : 'Completed ') + b.year : '';
    const meta = [title(b.area), b.type, yr].filter(Boolean).join(' · ');
    // Pop-up layout: photo (if any) → name/meta/award → "Both value" featured → public/expert side by side, smaller → source line → button
    const ph = photosData[b.id];
    const side = (label, c, bg, fg, arr) => `<div class="pv-side" style="--c:${c}"><div class="h">${label}</div><div class="v">${arr.length ? top(arr).map(d=>`<span style="--c:${DCOL[DIMS.indexOf(d)]}">${esc(d)}</span>`).join('') : '<em>Nothing stands out</em>'}</div></div>`;
    $('pop').innerHTML = `${ph && ph.src ? `<div class="pop-ph"><img src="${esc(ph.src)}" alt="${esc(b.name)}">${ph.credit ? `<span class="cr">${esc(ph.credit)}</span>` : ''}</div>` : ''}
      <h3 id="popT">${esc(b.name)}</h3>
      <div class="meta">${esc(meta)}</div>
      ${b.award ? `<span class="award">${esc(b.award)}</span>` : ''}
      ${PUBLIC_ONLY.has(b.id) || !b.E ? `<div class="pv-both pv-only"><div class="h">Public mentions most</div><div class="v">${DIMS.map((d,i)=>[d,b.pub[i]]).filter(x=>x[1]>0).sort((x,y)=>y[1]-x[1]).slice(0,3).map(([d])=>`<span style="--c:${DCOL[DIMS.indexOf(d)]}">${esc(d)}</span>`).join('') || '<em>Nothing stands out</em>'}</div><p class="po-note">${PUBLIC_ONLY.has(b.id) ? 'Everyday place: public comments only. Experts rarely write about places like this, so there is no expert comparison.' : 'No expert write-up collected for this building yet, so there is no expert comparison.'}</p></div>` : `<div class="pv-both"><div class="h">Both value</div><div class="v">${both.length ? top(both).map(d=>`<span style="--c:${DCOL[DIMS.indexOf(d)]}">${esc(d)}</span>`).join('') : '<em>No shared value stands out</em>'}</div></div>
      <div class="pv-split">
        ${side('Public values more','#D45A7A','#FBE8ED','#8A2E4A',pubM)}
        ${side('Experts value more','#E0A714','#FDF5DE','#7A5A08',expM)}
      </div>`}
      <div class="meta src">Based on ${fmt(b.P)} public comment${b.P===1?'':'s'}${b.pubReal||!b.P?'':' (sample)'} ${PUBLIC_ONLY.has(b.id) || !b.E ? '' : ` · ${fmt(b.E)} expert source${b.E===1?'':'s'}${b.expReal||!b.E?'':' (sample)'}`}</div>
      <a class="explore" href="#sentiment-${b.id}">Explore sentiment analysis <span aria-hidden="true">→</span></a>`;
    $('pop').hidden = false; placePop(); readout();
  }
  function openBuilding(b, zoom) {
    S.pinned = true; S.open = null; showPop(b);
    if (zoom) { const w = 330; zoomTo([b.x-w*.42, b.y-w*VB0[3]/VB0[2]*.5, w, w*VB0[3]/VB0[2]]); }
  }
  function closePop(){ S.open = null; S.pinned = false; $('pop').hidden = true; readout(); }
  function placePop() {
    const b = S.open; if (!b || $('pop').hidden) return;
    const card = $('pop').parentElement.getBoundingClientRect(), pt = $('map').createSVGPoint();
    pt.x = b.x; pt.y = b.y; const sp = pt.matrixTransform($('map').getScreenCTM());
    const x = sp.x - card.left, y = sp.y - card.top, pw = $('pop').offsetWidth, ph = $('pop').offsetHeight;
    let left = x + 18; if (left + pw > card.width - 12) left = x - pw - 18; left = Math.max(12, left);
    let top = Math.min(Math.max(76, y - ph/2), card.height - ph - 12);
    $('pop').style.left = left+'px'; $('pop').style.top = Math.max(12,top)+'px';
  }
  window.addEventListener('resize', placePop);
  document.addEventListener('keydown', e => { if (e.key==='Escape') closePop(); });
  
  // ---- Search ----
  let hits = [], act = -1;
  function renderList() {
    const L = $('qlist');
    L.innerHTML = hits.map((b,i)=>`<li role="option" id="opt${i}" aria-selected="${i===act}" data-i="${i}"><b>${esc(b.name)}</b><span>${esc(title(b.area))} · ${esc(b.type)} · ${esc(b.year)}</span></li>`).join('') || '<li aria-disabled="true"><span>No building found in this sample</span></li>';
    L.hidden = false; $('q').setAttribute('aria-expanded','true');
    $('q').setAttribute('aria-activedescendant', act>=0 ? 'opt'+act : '');
  }
  function closeList(){ $('qlist').hidden = true; $('q').setAttribute('aria-expanded','false'); }
  function choose(b){ $('q').value = b.name; closeList(); $('q').blur(); openBuilding(b, true); }
  $('q').addEventListener('input', () => {
    const q = $('q').value.trim().toLowerCase();
    hits = CG.buildings.filter(b => !q || (b.name+' '+b.area+' '+b.type+' '+b.arch).toLowerCase().includes(q)).slice(0,8); act = hits.length ? 0 : -1; renderList();
  });
  $('q').addEventListener('focus', () => $('q').dispatchEvent(new Event('input')));
  $('q').addEventListener('keydown', e => {
    if (e.key==='ArrowDown'){ e.preventDefault(); act = Math.min(hits.length-1, act+1); renderList(); }
    else if (e.key==='ArrowUp'){ e.preventDefault(); act = Math.max(0, act-1); renderList(); }
    else if (e.key==='Enter' && hits[act]){ e.preventDefault(); choose(hits[act]); }
    else if (e.key==='Escape'){ closeList(); }
  });
  $('qlist').addEventListener('mousedown', e => { const li = e.target.closest('li[data-i]'); if (li){ e.preventDefault(); choose(hits[+li.dataset.i]); } });
  $('q').addEventListener('blur', () => setTimeout(()=>{ closeList(); if (!$('q').value.trim()) collapseSearch(); }, 150));
  function expandSearch(){ const sb = document.querySelector('.searchbar'); sb.classList.add('open'); $('sbtn').setAttribute('aria-expanded','true'); $('q').tabIndex = 0; setTimeout(()=>$('q').focus(), 180); }
  function collapseSearch(){ const sb = document.querySelector('.searchbar'); sb.classList.remove('open'); $('sbtn').setAttribute('aria-expanded','false'); $('q').tabIndex = -1; }
  $('sbtn').onclick = () => document.querySelector('.searchbar').classList.contains('open') ? ($('q').value ? $('q').focus() : collapseSearch()) : expandSearch();
  $('q').addEventListener('keydown', e => { if (e.key==='Escape' && !$('q').value) { collapseSearch(); $('sbtn').focus(); } });
  
  // Nav: "Heat map" scrolls to the map section, also from Award Trends or a building page
  const goMap = () => requestAnimationFrame(() => $('mapSec').scrollIntoView({behavior:'smooth', block:'start'}));
  window.addEventListener('hashchange', () => { if (location.hash === '#mapSec') goMap(); });
  $('navMap').addEventListener('click', e => { e.preventDefault(); if (location.hash !== '#mapSec') location.hash = 'mapSec'; else goMap(); });
  const goFramework = () => requestAnimationFrame(() => $('framework').scrollIntoView({block:'start'}));
  window.addEventListener('hashchange', () => { if (location.hash === '#framework') goFramework(); });
  if (location.hash === '#framework') goFramework();
  
  // ---- Building of the day ----
  (() => {
    const q = document.querySelector('.bod blockquote');
    q.innerHTML = q.textContent.split(' ').map((w,i)=>`<span class="w" style="animation-delay:${.35+i*.06}s">${esc(w)}</span>`).join(' ');
  })();
  $('bodGo').onclick = () => { const b = CG.buildings.find(x=>x.id==='jung'); $('mapSec').scrollIntoView({behavior:'smooth', block:'start'}); setTimeout(()=>openBuilding(b,true), 350); };
  
  // ---- Dimensions grid ----
  const DVAL = [
   ['How form, proportion, materials and façade give a building a clear and memorable identity.','Shapes the character of streets and skylines, and how a place is recognised.'],
   ['How well layout, circulation and access serve the people using it, and adapt as needs change.','Buildings that work and adapt stay useful for decades, keeping neighbourhoods liveable and reducing waste.'],
   ['How a place fosters belonging, identity and emotional wellbeing.','Places people care for help a city feel like home.'],
   ['Spaces that invite people to meet, gather and feel they belong, across ages and abilities.','Builds community ties and social cohesion across estates and the wider city.'],
   ['How a building carries heritage, symbolism and local traditions forward.','Keeps collective memory and identity visible as the city changes.'],
   ['Greenery, natural ventilation and energy efficiency that respond to the tropical climate.','Contributes to cooler neighbourhoods, biodiversity and national climate goals.'],
   ['Long-term value through durability, sensible upkeep and the activity it attracts.','Supports local businesses, tourism and the value of the surrounding area.'],
   ['The quality of structure, construction, craftsmanship and detailing.','Raises industry standards and pushes construction innovation forward.'],
   ['Comfort, safety, daylight and spaces that let people rest and recover.','Adds up to better public health and quality of life across the population.'],
   ['How a building responds to its site, its neighbours and its surroundings.','Knits individual places into a connected, coherent urban fabric.']
  ];
  function splash(seed, color){
    let s = seed*97+13; const r = () => (s = (s*9301+49297)%233280)/233280;
    const n = 14, pts = [], rot = r()*6;
    for (let k=0;k<n;k++){ const a = rot + k/n*Math.PI*2, rad = (k%2 ? 9 + r()*2.5 : 12.5 + r()*5.5); pts.push([20+Math.cos(a)*rad, 20+Math.sin(a)*rad]); }
    let d = '';
    pts.forEach((p,k)=>{ const q = pts[(k+1)%n], m = [(p[0]+q[0])/2,(p[1]+q[1])/2]; d += (k? '' : 'M'+((pts[n-1][0]+p[0])/2).toFixed(1)+','+((pts[n-1][1]+p[1])/2).toFixed(1)) + 'Q'+p[0].toFixed(1)+','+p[1].toFixed(1)+' '+m[0].toFixed(1)+','+m[1].toFixed(1); });
    const drops = [0,1,2,3].map(()=>{ const a = r()*Math.PI*2, dist = 16.5 + r()*2.5; return `<circle cx="${(20+Math.cos(a)*dist).toFixed(1)}" cy="${(20+Math.sin(a)*dist).toFixed(1)}" r="${(1+r()*1.6).toFixed(1)}"/>`; }).join('');
    return `<svg class="splash" viewBox="0 0 40 40" aria-hidden="true" fill="${color}"><path d="${d}Z"/>${drops}</svg>`;
  }
  $('dgrid').innerHTML = DIMS.map((d,i)=>`<li style="--c:${DCOL[i]}">
    <div class="nm"><h3>${splash(i+3, DCOL[i])}${esc(FULL(d))}</h3><p class="kw">${WHAT[i].split(/,\s*/).slice(0,4).map(esc).join(', ').toLowerCase()}</p></div>
    <p class="lv"><span class="lab">At the building</span>${esc(DVAL[i][0])}</p>
    <p class="lv"><span class="lab">Across the city</span>${esc(DVAL[i][1])}</p></li>`).join('');
  
  
  // Building details come from data/context.json (see the renderSentiment override below). The old illustrative
  // details were removed on 9 Dec; INFO stays empty so older code that reads it still works.
  const INFO = {};


  // Real public quote for value i (quotes.json "values", from tagged comments), or null.
  // Source name, linked to the original post when there is a link.
  const srcLink = q => /^https?:\/\//.test(q.url||'') ? `<a class="rq-src" href="${esc(q.url)}" target="_blank" rel="noopener noreferrer">${esc(q.source)} <span aria-hidden="true">↗</span></a>` : esc(q.source);
  const realQ = (b, i, n=0) => { const v = (((quotesData && quotesData.buildings) || {})[b.id] || {}).values; const q = v && v[DIMS[i]]; return q && q.length ? q[n % q.length] : null; };
  
  // ---- Shared classification ----
  const CAT = {
    shared:{tag:'Shared value', c:'#191817', tc:'#191817', note:'Raised by both groups. Strongest evidence.', tip:'Public and experts both raise this. Safe to cite.'},
    pub:{tag:'Public only', c:'#E0482E', tc:'#C23A22', note:'Raised often by the public, rarely by experts.', tip:'The public raise this far more than experts. The profession may not be documenting this value.'},
    exp:{tag:'Expert only', c:'#2B3FE0', tc:'#2B3FE0', note:'Raised often by experts, rarely by the public.', tip:'Experts raise this, but the public rarely does. It may need explaining to users.'},
    thin:{tag:'Thin evidence', c:'#8A8375', tc:'#5F5A50', note:'Fewer than 10 public voices. Inconclusive.', tip:'Too few public voices to draw a conclusion.'},
    quiet:{tag:'Quiet', c:'#7A766C', tc:'#CFC8B8', note:'', tip:'Low mention from both groups. No signal either way.'}
  };
  function classify(b,i){ const s=pct(b,i); if (b.pub[i]<10) return 'thin'; if (s.p>=30&&s.e>=30) return 'shared'; if (s.p-s.e>=15) return 'pub'; if (s.e-s.p>=15) return 'exp'; return 'quiet'; }
  const GROUP = t => /Park|Zoo|Garden/.test(t) ? 'green' : /housing|Residential/i.test(t) ? 'home' : /Education/.test(t) ? 'edu' : /Museum|Library|Arts/.test(t) ? 'culture' : /Community|Civic|Market/.test(t) ? 'community' : 'other';
  function peersOf(b){
    const d = x => Math.hypot(x.x-b.x, x.y-b.y);
    let same = CG.buildings.filter(x=>x!==b && GROUP(x.type)===GROUP(b.type)).sort((p,q)=>d(p)-d(q));
    if (same.length < 3) same = same.concat(CG.buildings.filter(x=>x!==b && !same.includes(x)).sort((p,q)=>d(p)-d(q))).slice(0,3);
    return same.slice(0,3);
  }
  
  // ---- Sentiment page ----
  const RD = { pub:true, exp:true, peer:false, b:null };
  const STORY = { bamk:'A concrete canal turned back into a meandering river, with the park doubling as its floodplain.' };
  function renderSentiment(b){
    RD.b = b;
    $('svName').textContent = b.name;
    const yr = b.year ? (/Park|Zoo|Gardens/.test(b.type+b.name) ? 'Opened ' : 'Completed ')+b.year : '';
    $('svSub').textContent = [title(b.area), b.type, yr, fmt(b.P)+' public comments · '+fmt(b.E)+' expert sources'].filter(Boolean).join(' · ');
    const I = INFO[b.id] || ['—','—','—','—','—','—','—'];
    $('svStory').textContent = I[6] || ''; $('svPhoto').innerHTML = photoHTML(b); $('svAwards').innerHTML = awardsHTML(b);
    const ph = s => `<span class="ph">[${s}]</span>`;
    const age = b.year ? (2026 - +b.year)+' years' : '—';
    const col = (h, rows) => `<div><div class="mono" style="color:var(--ink)">${h}</div><dl>${rows.map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl></div>`;
    $('svCtx').innerHTML =
      col('Where', [['Area', esc(title(b.area))], ['MRT', esc(I[0])+' · '+esc(I[1])+(I[1]==='Linked'?'':' walk')], ['Bus', 'Stop within 3 min walk'], ['Catchment', '~'+(8+(b.P%9))+'k residents in 10 min']]) +
      col('What', [['Type', esc(b.type)], ['Programme', esc(I[2])], ['Size', esc(I[3])]]) +
      col('Who it serves', [['Client', esc(I[4])], ['Designers', b.arch ? esc(b.arch) : 'Public agency in-house team'], ['Access', esc(I[5])]]) +
      col('When', [['Year', b.year ? esc(yr) : '—'], ['Age', age], ['Awards', [...new Set((b.real||[]).map(o=>o.level+' '+o.y))].slice(0,3).concat(b.award ? [b.award] : []).map(esc).join(' · ') || 'None recorded']]);
    RD.cmp = null; $('rdCmp').hidden = true;
    $('svPeers').innerHTML = peersOf(b).map(x=>`<button type="button" data-id="${x.id}" aria-pressed="false">${esc(x.name)}</button>`).join('');
    $('svPeers').querySelectorAll('button').forEach(btn=>btn.onclick=()=>{
      const x = CG.buildings.find(y=>y.id===btn.dataset.id);
      RD.cmp = RD.cmp===x ? null : x;
      $('svPeers').querySelectorAll('button').forEach(o=>o.setAttribute('aria-pressed', RD.cmp && o.dataset.id===RD.cmp.id));
      $('rdCmp').hidden = !RD.cmp;
      if (RD.cmp) $('rdCmp').innerHTML = `<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:#3FA37A"></span>Comparing with ${esc(x.name)} · <a href="#sentiment-${x.id}">open its page</a>`;
      drawRadar();
      if (RD.cmp) document.querySelector('.radar').scrollIntoView({behavior:'smooth', block:'nearest'});
    });
    // summary
    const groups = {shared:[],pub:[],exp:[],thin:[]}; let best={d:0,i:0};
    DIMS.forEach((d,i)=>{ const c=classify(b,i); if (groups[c]) groups[c].push(d); const s=pct(b,i); if (c!=='thin' && Math.abs(s.p-s.e)>Math.abs(best.d)) best={d:s.p-s.e,i}; });
    const list = a => a.length ? a.join(', ')+'.' : 'None yet.';
    $('svSum').innerHTML = `<div><div class="k">Summary</div></div>` +
      ['shared','pub','exp','thin'].map(k=>`<div class="grp"><span class="tag" style="--c:${CAT[k].c};--tc:${CAT[k].tc}">${CAT[k].tag}</span><div class="txt"><b>${esc(list(groups[k]))}</b> ${CAT[k].note}</div></div>`).join('') +
      `<div class="gap"><div class="k">Biggest gap</div><div class="big"><span>${esc(DIMS[best.i])}</span><span>${Math.abs(best.d)} points more from ${best.d>0?'the public':'experts'}</span></div>
       <div class="ex"><i style="background:var(--pub,#E0482E);border-radius:50%"></i><span>${(q => q ? '“'+esc(q.text)+'”<br><span style="color:#8C877D;font-size:12px">'+srcLink(q)+'</span>' : !b.P ? 'No public comments'+(b.private ? ' (private home).' : ' yet.')+'<br><span style="color:#8C877D;font-size:12px">Public side not collected</span>' : b.pubTagged ? 'No public quote for this value yet.<br><span style="color:#8C877D;font-size:12px">Across '+b.P+' public comments</span>' : 'No public quote for this value yet.<br><span style="color:#8C877D;font-size:12px">Across '+b.P+' public comments</span>')(realQ(b,best.i))}</span></div>
       <div class="ex"><i style="background:var(--exp,#2B3FE0);transform:rotate(45deg)"></i><span>${!b.E ? 'No expert write-up collected yet.' : b.exp[best.i] ? 'Mentioned in '+b.exp[best.i]+' of '+b.E+' expert source'+(b.E===1?'':'s')+'.' : 'Not mentioned in expert write-ups.'}<br><span style="color:#8C877D;font-size:12px">${!b.E ? 'Expert side not collected' : 'Citation text is in the award record'}</span></span></div></div>`;
    drawRadar(); renderResources('all');
  }
  const CTX = ctxData;
  const _renderSentiment = renderSentiment;
  renderSentiment = function(b){
    _renderSentiment(b);
    const c = CTX[b.id] || {}, I = INFO[b.id] || [];
    const dash = v => v ? esc(v) : '<span style="color:var(--muted)">—</span>';
    if (c.story) $('svStory').textContent = c.story;
    $('svStory').style.fontSize = $('svStory').textContent.length > 130 ? '18px' : '';
    const oldAw = ([...$('svCtx').querySelectorAll('dd')].pop()||{}).textContent || '';
    const yr = c.completed || b.year;
    const open = /Park|Zoo|Gardens/.test(b.type+b.name) ? 'Opened ' : 'Completed ';
    const age = yr && +yr ? (2026 - +yr)+' years' : null;
    const prev = (document.querySelector('#svAwards')||{}).textContent || '';
    const extra = (c.awards||[]).filter(a=>!/SIA|President|PDA/i.test(a));
    const aw = (oldAw && oldAw!=='None recorded' ? oldAw.split(' · ') : []).concat(extra).filter(Boolean);
    const col = (h, rows) => `<div><div class="mono" style="color:var(--ink)">${h}</div><dl>${rows.map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl></div>`;
    const mrt = c.mrt ? esc(c.mrt.name)+(c.mrt.code?' ('+esc(c.mrt.code)+')':'')+' · '+c.mrt.m+' m, ~'+c.mrt.min+' min walk' : null;
    const bus = c.bus ? esc(c.bus.name)+' · '+c.bus.m+' m, ~'+c.bus.min+' min walk' : null;
    const near = c.near ? c.near.mrt+' MRT/LRT '+(c.near.mrt===1?'station':'stations')+' within 800 m; '+c.near.bus+' bus '+(c.near.bus===1?'stop':'stops')+' within 400 m' : null;
    $('svCtx').innerHTML =
      col('Where', [['Area', esc(title(b.area))+' <span style="color:var(--muted)">(URA)</span>'], ['MRT', mrt||dash()], ['Bus', bus||dash()], ['Catchment', near||dash()]]) +
      col('What', [['Type', esc(b.type)], ['Programme', dash(c.programme)], ['Size', dash(c.size)]]) +
      col('Who it serves', [['Client', dash(c.client)], ['Designers', dash(c.designers || b.arch)], ['Access', dash(c.access)]]) +
      col('When', [['Year', yr ? open+esc(yr) : dash()], ['Age', age ? age : dash()], ['Awards', aw.length ? esc(aw.join(' · ')) : 'None recorded']]);
    let src = $('svSrc'); if (!src) { src = document.createElement('p'); src.id = 'svSrc'; src.style.cssText = 'font-size:11px;color:var(--muted);margin:12px 0 0;line-height:1.5'; $('svCtx').after(src); }
    const hosts = (c.sources||[]).map(u=>{ try { return `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(new URL(u).hostname.replace(/^www\./,''))}</a>`; } catch(e){ return ''; } }).filter((x,i,a)=>x && a.indexOf(x)===i);
    src.innerHTML = (c.approx ? 'Location approximate. ' : '') + 'Sources: ' + (hosts.length ? hosts.join(', ') : 'none found for this building') + '. Planning area from URA boundaries. MRT and bus distances are straight-line from OpenStreetMap station and stop positions (walk time = distance × 1.3 ÷ 80 m/min).';
  };
  
  function drawRadar(){
    const b = RD.b, svg = $('rd'); svg.innerHTML = '';
    const R = 190, n = DIMS.length, MX = b.mbsCase ? 100 : 70; // MBS case study: edge = 100% so no share is cut off; other buildings keep 70%
    const ang = i => -Math.PI/2 + i*2*Math.PI/n;
    const P = (i,v) => [Math.cos(ang(i))*R*Math.min(1,v/MX), Math.sin(ang(i))*R*Math.min(1,v/MX)];
    [.25,.5,.75,1].forEach(f=>el('circle',{r:R*f,fill:'none',stroke:'#BDB3A0','stroke-dasharray':'3 5','stroke-width':1},svg));
    DIMS.forEach((d,i)=>{ const [x,y]=P(i,MX); el('line',{x1:0,y1:0,x2:x,y2:y,stroke:'#BDB3A0','stroke-dasharray':'3 5'},svg);
      const lx=Math.cos(ang(i))*(R+26), ly=Math.sin(ang(i))*(R+20);
      const tx=el('text',{x:lx,y:ly,'text-anchor':Math.abs(lx)<10?'middle':(lx>0?'start':'end'),'dominant-baseline':'middle',fill:'#33302B','font-size':13,'font-family':'Inter Tight, sans-serif'},svg); tx.textContent=d; });
    const peers = peersOf(b);
    const series = {
      // MBS case study: the third line is the building's combined score (public and expert shares averaged, equal weight), not peers.
      peer: b.mbsCase ? DIMS.map((d,i)=>(pct(b,i).p+pct(b,i).e)/2) : DIMS.map((d,i)=>peers.reduce((s,x)=>s+(pct(x,i).p+pct(x,i).e)/2,0)/peers.length),
      exp: DIMS.map((d,i)=>pct(b,i).e),
      pub: DIMS.map((d,i)=>pct(b,i).p),
      cmp: RD.cmp ? DIMS.map((d,i)=>(pct(RD.cmp,i).p+pct(RD.cmp,i).e)/2) : null
    };
    RD.series = series;
    const cv = (n, d) => getComputedStyle(svg).getPropertyValue(n).trim() || d, cP = cv('--pub','#E0482E'), cE = cv('--exp','#2B3FE0');
    const style = { peer:b.mbsCase ? ['#F05628','rgba(240,86,40,.14)'] : ['#8A8375','rgba(138,131,117,.15)'], exp:[cE,cE+'29'], pub:[cP,cP+'33'], cmp:['#3FA37A','rgba(63,163,122,.12)'] };
    const on = k => k==='cmp' ? !!RD.cmp : RD[k];
    ['cmp','peer','exp','pub'].forEach(k=>{ if (!on(k)) return;
      const pts = series[k].map((v,i)=>P(i,v));
      el('polygon',{points:pts.map(p=>p.join(',')).join(' '),fill:style[k][1],stroke:style[k][0],'stroke-width':2,'stroke-linejoin':'round','stroke-dasharray':(k==='peer'&&!b.mbsCase)||k==='cmp'?'5 4':'none'},svg);
    });
    ['cmp','peer','exp','pub'].forEach(k=>{ if (!on(k)) return;
      series[k].forEach((v,i)=>{ const [x,y]=P(i,v);
        const c = el('circle',{cx:x,cy:y,r:6,fill:style[k][0],stroke:'#F8F4EB','stroke-width':2,class:'pt',tabindex:0},svg);
        const show = () => radarTip(i, c, series);
        c.addEventListener('mouseenter',show); c.addEventListener('focus',show);
        c.addEventListener('mouseleave',()=>$('rtip').hidden=true); c.addEventListener('blur',()=>$('rtip').hidden=true);
      });
    });
  }
  const THEMES = WHAT.map(w => w.split(/,\s*/).map(s=>s.replace(/^and\s+/,'')));
  function themesFor(b, i, side){
    const th = THEMES[i]; let s = [...(b.id+side+i)].reduce((a,c)=>a*31+c.charCodeAt(0),7);
    const pick = []; while (pick.length < 2) { s = (s*9301+49297)%233280; const v = th[s % th.length]; if (!pick.includes(v)) pick.push(v); }
    return pick;
  }
  function radarTip(i, node, series){
    const b = RD.b, k = classify(b,i), s = pct(b,i), C = CAT[k], d = FULL(DIMS[i]);
    const tp = themesFor(b,i,'pub'), te = themesFor(b,i,'exp');
    const side = (c, who, n, tot, th) => `<div style="--c:${c}"><div class="h">${who}: ${n} of ${tot} mention it</div>
      ${n ? (who==='Public' && b.pubTagged ? (q => q ? `<div class="qt">“${esc(q.text)}”</div><div class="th">${srcLink(q)}</div>` : `<div class="th">No quote to show yet</div>`)(realQ(b,i)) : `<div class="th">No quote to show yet</div>`) : `<div class="th">Not mentioned yet</div>`}</div>`;
    const cmp = RD.cmp ? `<p>${esc(RD.cmp.name)}: ${Math.round(series.cmp[i])}% average mention.</p>` : '';
    $('rtip').innerHTML = `<div class="d">${esc(d)}</div>
      <span class="cat" style="--c:${k==='shared'||k==='quiet'||k==='thin'?'#5E5A52':C.c}">${C.tag}</span>
      <div class="say">${side('var(--pub,#E0482E)','Public', b.pub[i], b.P, tp)}${side('var(--exp,#2B3FE0)','Expert', b.exp[i], b.E, te)}</div>${cmp}`;
    const tip = $('rtip'); tip.hidden = false;
    const card = tip.parentElement.getBoundingClientRect(), r = node.getBoundingClientRect();
    let x = r.left - card.left + 16, y = r.top - card.top - tip.offsetHeight/2;
    if (x + tip.offsetWidth > card.width - 10) x = r.left - card.left - tip.offsetWidth - 10;
    tip.style.left = Math.max(10,x)+'px'; tip.style.top = Math.max(10, Math.min(y, card.height - tip.offsetHeight - 10))+'px';
  }
  document.querySelectorAll('#rdToggles button').forEach(btn=>btn.addEventListener('click',()=>{ const k=btn.dataset.k; RD[k]=!RD[k]; btn.setAttribute('aria-pressed',RD[k]); drawRadar(); }));
  
  // No real quotes yet for this building: say so (the invented sample sources were removed on 9 Dec).
  function renderResources(f){
    $('resF').innerHTML = '';
    $('resL').innerHTML = `<li class="rq-note"><p class="note">No public or expert excerpts collected for this building yet.</p></li>`;
  }
  // Real quotes with working source links, from pipeline/export_quotes.py (data/quotes.json).
  // Buildings with no real quotes yet show the empty note above.
  const QUOTES = (quotesData && quotesData.buildings) || {};
  const _renderResources = renderResources;
  renderResources = function(f){
    const q = QUOTES[RD.b && RD.b.id];
    const sampleNote = document.querySelector('#sentimentView .res > .note');
    if (sampleNote) sampleNote.hidden = true;
    if (!q || !q.items || !q.items.length) {
      _renderResources(f);
      return;
    }
    const all = q.items, n = s => all.filter(r=>r.side===s).length;
    const opts = [['all','All '+all.length],['pub','Public '+n('pub')],['exp','Expert '+n('exp')]];
    $('resF').innerHTML = opts.map(([k,l])=>`<button type="button" data-f="${k}" aria-pressed="${k===f}">${l}</button>`).join('');
    $('resF').querySelectorAll('button').forEach(x=>x.onclick=()=>renderResources(x.dataset.f));
    const link = u => /^https?:\/\//.test(u||'') ? `<a class="open rq-link" href="${esc(u)}" target="_blank" rel="noopener noreferrer">Source link <span aria-hidden="true">↗</span></a>` : '';
    const rows = all.filter(r=>f==='all'||r.side===f).map(r=>`<li>
      <div class="who" style="--c:${r.side==='pub'?'var(--pub,var(--ora))':'var(--exp,var(--blue))'}">${r.side==='pub'?'Public':'Expert'}${r.date ? ' · '+esc(String(r.date).slice(0,4)) : ''}</div>
      <div><div class="src">${srcLink({source: r.source||'', url: r.url})}</div><div class="q">“${esc(r.text)}”</div></div>
      ${link(r.url)}</li>`).join('');
    const empty = f==='exp' ? 'No expert writing found for this building.' : f==='pub' ? 'No public comments collected for this building.' : '';
    $('resL').innerHTML = (rows || `<li class="rq-note"><p class="note">${empty}</p></li>`) +
      `<li class="rq-note"><p class="note">Real excerpts: showing ${all.length} of ${q.public_total} public comments and ${q.expert_total} expert texts collected. Reviewer names are never stored; names inside comments are blanked. Quotes are not yet tagged by value.</p></li>`;
  };
  
  // ---- Sentiment page: MBS case study (visual panel + building explorer) ----
  // Only buildings listed in VIS get the visual panel (#svVis) and the building explorer (#mx).
  // All case-study content (comments, tags, features, counts, findings) comes from data/<id>-case-study/*.json,
  // written by pipeline/mbs_export_sheet.py (MBS) or pipeline/case_export_sheet.py (other buildings). It is loaded
  // only when that building's page opens; MBS.data holds the data of the case-study page showing now.
  // Photos tab: the building's entry in data/photos.json, its main photo first, then any { src, credit, cap } in "gallery".
  // Case studies are found by folder: every data/<building id>-case-study/ with a meta.json gets this page, so a new
  // one made by pipeline/run_case.py needs no code change. Files load only when that building's page opens.
  const CASE_GLOB = import.meta.glob('./data/*-case-study/*.json');
  const caseFile = (id, f) => CASE_GLOB[`./data/${id}-case-study/${f}.json`];
  const VIS = {};
  Object.keys(CASE_GLOB).forEach(k=>{ const m = k.match(/^\.\/data\/(.+)-case-study\/meta\.json$/); if (m) VIS[m[1]] = {}; });
  const MBS = { data:null, load:null };
  const CASE_FILES = {};
  Object.keys(VIS).forEach(id=>{ CASE_FILES[id] = () => Promise.all(
    ['tags','features','comments','meta','findings','keyfindings','explorer','tier','picks'].map(f=>caseFile(id, f) ? caseFile(id, f)() : null)); });
  MBS.cache = {};
  const mbsData = (id = 'mbs') => (MBS.cache[id] || (MBS.cache[id] = CASE_FILES[id]().then(([t,f,c,m,x,kf,xp,tr,pk]) =>
    ({ tags:t.default, features:f.default, comments:c.default, meta:m.default, findings:x.default, keyfindings:kf.default,
       explorer:xp ? xp.default : null, tier:tr ? tr.default : null, picks:pk ? pk.default : null })).then(D=>{
      // The sheet's "Not enough data" (fewer than 3 public comments and no expert text) reads as "Rarely mentioned".
      ['values','features','parts'].forEach(k=>(D.findings[k]||[]).forEach(f=>{ if (f.category==='not_enough_data') f.label = 'Rarely mentioned'; }));
      return D; }))); // explorer.json: drawing made from the 3D model by pipeline/case_draw_explorer.py (not MBS)
  // "Sources behind this" on a case-study page lists every comment in the sheet (data/<id>-case-study/comments.json),
  // not only the few excerpts in quotes.json. Other buildings keep the quotes.json list.
  const _renderQuotes = renderResources;
  renderResources = function(f){
    const b = RD.b; _renderQuotes(f);
    if (!b || !VIS[b.id]) return;
    mbsData(b.id).then(d=>{ if (!RD.b || RD.b.id !== b.id) return;
      const items = (d.comments || []).filter(c=>c.text).map(c=>({ id:c.id, side:c.side==='Expert'?'exp':'pub', source:c.source||'', date:c.date, text:c.text, url:c.link }));
      if (!items.length) return;
      const np = items.filter(r=>r.side==='pub').length, ne = items.length - np, keep = QUOTES[b.id];
      QUOTES[b.id] = { items, public_total:np, expert_total:ne };
      _renderQuotes(f); QUOTES[b.id] = keep;
      // Feature and value tags of each comment (tags.json); a value tagged both + and - shows ±.
      const tagsOf = id => { const ft = [], vs = {};
        (d.tags || []).filter(t=>t.comment_id===id).forEach(t=>{ if (t.feature && !ft.includes(t.feature)) ft.push(t.feature);
          Object.entries(t.values || {}).forEach(([v,s])=>{ vs[v] = vs[v] && vs[v] !== s ? '±' : s; }); });
        return { ft, vs }; };
      const lis = [...$('resL').querySelectorAll('li:not(.rq-note)')];
      items.filter(r=>f==='all'||r.side===f).forEach((r,i)=>{ const li = lis[i], { ft, vs } = tagsOf(r.id); if (!li || (!ft.length && !Object.keys(vs).length)) return;
        const box = document.createElement('div'); box.className = 'rq-tags';
        box.innerHTML = ft.map(x=>`<span class="rq-ft">${esc(x)}</span>`).join('') +
          DIMS.filter(v=>vs[v]).map(v=>`<span class="rq-val" style="--c:${DCOL[DIMS.indexOf(v)]}" data-s="${vs[v]==='+'?'pos':vs[v]==='-'?'neg':'mix'}">${esc(FULL(v))} ${vs[v]==='-'?'−':vs[v]}</span>`).join('');
        (li.children[1] || li).appendChild(box); });
      const note = $('resL').querySelector('li.rq-note:last-child .note');
      if (note) note.textContent = `All ${items.length} comments from the case-study sheet: ${np} public, ${ne} expert. Reviewer names are never stored; names inside comments are blanked.`;
    }, ()=>{});
  };
  // "Sources behind this" in pages of 10 (case studies list every comment, 100+). Any re-render of the list (new
  // building, filter, the case-study list arriving) starts again at page 1; the closing note always shows.
  const RP = { per:10, page:0 };
  function resPaginate(){
    const ul = $('resL'); if (!ul) return;
    const rows = [...ul.children].filter(li=>!li.classList.contains('rq-note')), pages = Math.ceil(rows.length/RP.per);
    let bar = $('resPg'); if (!bar) { bar = document.createElement('nav'); bar.id = 'resPg'; bar.setAttribute('aria-label','Source pages'); ul.after(bar); }
    RP.page = Math.max(0, Math.min(RP.page, pages-1));
    rows.forEach((li,i)=>{ li.hidden = Math.floor(i/RP.per) !== RP.page; });
    if (pages <= 1) { bar.hidden = true; bar.innerHTML = ''; return; }
    const p = RP.page, nums = [...new Set([0, p-1, p, p+1, pages-1])].filter(n=>n>=0 && n<pages).sort((x,y)=>x-y);
    const bt = (n, lab, cls = '', aria = '') => `<button type="button" data-p="${n}" class="${cls}"${cls.includes('cur') ? ' aria-current="page"' : ''}${cls.includes('off') ? ' disabled' : ''} aria-label="${aria || 'Page ' + lab}">${lab}</button>`;
    let btns = bt(p-1, '‹ Prev', p===0 ? 'nav off' : 'nav', 'Previous page'), last = -1;
    nums.forEach(n=>{ if (n - last > 1) btns += '<span class="gap">…</span>'; btns += bt(n, n+1, n===p ? 'cur' : ''); last = n; });
    btns += bt(p+1, 'Next ›', p===pages-1 ? 'nav off' : 'nav', 'Next page');
    bar.hidden = false;
    bar.innerHTML = `<span class="cnt">Showing ${p*RP.per+1}–${Math.min(rows.length, (p+1)*RP.per)} of ${rows.length}</span><div class="pgs">${btns}</div>`;
    bar.querySelectorAll('button:not([disabled])').forEach(b=>b.onclick=()=>{ RP.page = +b.dataset.p; resPaginate();
      const h = document.querySelector('#sentimentView .res'); if (h && h.getBoundingClientRect().top < 0) h.scrollIntoView({ block:'start', behavior:'smooth' }); });
  }
  if ($('resL')) new MutationObserver(()=>{ RP.page = 0; resPaginate(); }).observe($('resL'), { childList:true });
  // Each part of the explorer drawing is one of the features the case-study sheet's Key findings highlight
  // (findings.json "features"); "site" is the whole complex, shown on the reassembled drawing.
  // The drawing itself is made by pipeline/mbs_draw_explorer.py.
  const MXF = { skypark:'SkyPark', towers:'Hotel towers', casino:'Casino', shoppes:'The Shoppes (mall)', access:'Location & access', site:'Whole complex (general)' };
  const mbsFinding = id => { if (MBS.data.explorer) return (MBS.data.findings.parts || []).find(o=>o.part===id);
    const n = MXF[id], f = n && MBS.data.findings.features.find(o=>o.feature===n);
    return f && Object.assign({}, f, { part:id, features:[{ feature:n, category:f.category }] }); };
  const MBSCAT = { common_ground:'Common ground', contrasting:'Contrasting', public_mainly:'Mainly public', expert_mainly:'Mainly experts', thin:'Thin evidence', none:'No tagged comments',
    // Current categories from pipeline/mbs_export_sheet.py (the sheet's Key findings rules); the ones above are kept as fallbacks.
    mostly_public:'Mostly public', mostly_expert:'Mostly expert', public_only:'Public only', expert_only:'Expert only', agree_negative:'Agree (negative)', shared:'Shared', not_enough_data:'Rarely mentioned' };
  // Value findings from the sheet: labels, gaps and thin flags from findings.json "values", in the order and with the
  // hand-written "What the data shows" text of keyfindings.json. Used by the Key findings box, the Summary and the chart tips.
  const MBSVG = [
    { k:'shared', tag:'Shared', cats:['shared'], c:'var(--mid)', tc:'#B8411C', note:'Both groups raise it, with no big gap between them.' },
    { k:'pub', tag:'Mostly public', cats:['mostly_public','public_only'], c:'var(--pub)', tc:'var(--pub-d)', note:'The public raise it far more than experts (40+ points), or only the public do.' },
    { k:'exp', tag:'Mostly expert', cats:['mostly_expert','expert_only'], c:'var(--exp)', tc:'var(--exp-d)', note:'Experts raise it far more than the public (40+ points), or only experts do.' },
    { k:'contrast', tag:'Contrasting', cats:['contrasting'], c:'#141414', tc:'#141414', note:'Both raise it, but one side is positive overall and the other negative.' },
    { k:'neg', tag:'Agree (negative)', cats:['agree_negative'], c:'#141414', tc:'#141414', note:'Both raise it, and both are negative overall.' },
    { k:'none', tag:'Rarely mentioned', cats:['not_enough_data'], c:'#8A8375', tc:'#5F5A50', note:'In fewer than 3 comments.' }
  ];
  function mbsValues(){
    const F = MBS.data.findings.values, kf = (MBS.data.keyfindings && MBS.data.keyfindings.values) || [];
    const order = kf.map(o=>o.value).concat(F.map(o=>o.value)).filter((v,i,a)=>a.indexOf(v)===i);
    return order.map(v=>{ const f = F.find(o=>o.value===v), t = kf.find(o=>o.value===v); return f && Object.assign({}, f, { text:t ? t.text : '' }); }).filter(Boolean);
  }
  const mbsGroup = f => MBSVG.find(g=>g.cats.includes(f.category)) || MBSVG[MBSVG.length-1];
  // A value's name as listed in the Key findings columns. The sheet's thin flag (under 20 comments on a value) is not shown:
  // tiers already keep places with too few comments off the deep dive. The chart tip still gives the exact label.
  const mbsValName = f => f.value;
  // Biggest gap = the widest "mostly public / mostly expert" value, preferring ones that are not thin.
  const mbsGap = vals => { const m = vals.filter(f=>f.category==='mostly_public' || f.category==='mostly_expert');
    return (m.filter(f=>!f.thin).length ? m.filter(f=>!f.thin) : m).sort((a,b)=>b.gap-a.gap)[0] || null; };
  // "Where they agree" / "Where they differ" for a finding: the public and expert share of each value as two bars,
  // why a value differs, and under each list one tagged quote per side (looked up in tags.json, with comment ID and source).
  function mbsAD(f){
    if (!f) return '';
    const names = (f.features||[]).map(x=>x.feature), ids = { Public:(f.public && f.public.ids) || [], Expert:(f.expert && f.expert.ids) || [] };
    const bar = (cls, v) => `<span class="b ${cls}"><span class="tr"><i style="width:${Math.min(100, v)}%"></i></span><b>${v}%</b></span>`;
    const quote = (rows, side) => { for (const o of rows){ const t = MBS.data.tags.find(x=>x.side===side && ids[side].includes(x.comment_id) && names.includes(x.feature) && x.values[o.value] && x.quote);
      if (t) return `<li class="${side==='Public'?'p':'e'}">“${esc(t.quote)}”<span>${esc(t.comment_id)} · ${esc(mbsSrc(t.comment_id))} · ${esc(o.value)} ${esc(t.values[o.value])}</span></li>`; } return ''; };
    const list = (h, rows, why) => `<div class="mx-adl"><h5>${h}</h5>${rows.length ? `<div class="mx-adk"><span></span><span>Public</span><span>Expert</span></div>` +
      rows.map(o=>`<div class="mx-adr"><span class="v">${esc(o.value)}${why ? `<em>${esc(o.reason)}</em>` : ''}</span>${bar('p', o.public_share)}${bar('e', o.expert_share)}</div>`).join('') +
      `<ul class="mx-adq">${quote(rows,'Public')}${quote(rows,'Expert')}</ul>` : `<p class="mx-adn">${why ? 'No value where the two groups clearly differ.' : 'No value both groups raise the same way.'}</p>`}</div>`;
    const pn = f.public ? f.public.comments : 0, en = f.expert ? f.expert.comments : 0;
    if (!f.agree_values.length && !f.differ_values.length && (pn < 3 || en < 1))
      return `<div class="mx-ad"><p class="mx-adn">Where they agree or differ needs both groups (${esc(MBS.data.findings.rules.common_ground.split(',')[0])}). This part has ${pn} public and ${en} expert.</p></div>`;
    return `<div class="mx-ad">${list('Where they agree', f.agree_values, false)}${list('Where they differ', f.differ_values, true)}</div>`;
  }
  const mbsSrc = id => { const c = MBS.data.comments.find(x=>x.id===id); return c ? String(c.source||'').replace(/\s*\(.*$/,'') : ''; };
  // Counts and shares come from the finding's side profile (fs); quotes come from the part's tags.
  function mbsSide(tags, side, fs){
    const ts = tags.filter(t=>t.side===side), V = MBS.data.meta.values, vals = (fs && fs.values) || {};
    const per = V.map(v=>{ const o = vals[v]; return { v, n:o ? o.comments : 0, pos:o ? o.positive : 0, neg:o ? o.negative : 0 }; });
    const seen = new Set(), quotes = ts.filter(t=>t.quote && !seen.has(t.comment_id) && seen.add(t.comment_id)).map(t=>[t.quote, mbsSrc(t.comment_id)]);
    return { n: fs ? fs.comments : 0, per, share: V.map(v=>vals[v] ? vals[v].share : 0), quotes, ranked: per.filter(o=>o.n).sort((a,b)=>b.n-a.n) };
  }
  const MXP = {};
  function mxPart(id){
    if (MXP[id]) return MXP[id];
    const D = MBS.data, f = mbsFinding(id) || { part:id, category:'none', thin:false, public:null, expert:null, agree_values:[], differ_values:[], features:[] };
    const names = f.features.map(x=>x.feature);
    const tags = D.tags.filter(t=>names.includes(t.feature));
    const feats = names.map(n=>D.features.find(x=>x.name===n)).filter(Boolean);
    const pub = mbsSide(tags,'Public',f.public), exp = mbsSide(tags,'Expert',f.expert);
    return (MXP[id] = { f, tags, feats, pub, exp, p:f.public ? f.public.share_of_all : 0, e:f.expert ? f.expert.share_of_all : 0 });
  }
  const mbsTop = (s, k=2) => s.ranked.slice(0,k).map(o=>o.v);
  const mbsSay = (s, who) => { const u = who==='expert' ? ['text','texts'] : ['comment','comments']; return !s.n ? `No ${who} ${u[1]} are about this part.` :
    `${s.n} ${who} ${u[s.n===1?0:1]}, most often about ${mbsTop(s,2).join(' and ')}` + (s.ranked[0] ? ` (${s.ranked[0].pos} positive, ${s.ranked[0].neg} negative on ${s.ranked[0].v}).` : '.'); };
  const clip = (s, n) => s.length > n ? s.slice(0, s.lastIndexOf(' ', n-1)).replace(/[,;:(\s]+$/,'')+'…' : s;
  const firstSentence = s => { const m = String(s||'').match(/^.*?[.;](\s|$)/); return (m ? m[0] : String(s||'')).replace(/[;.]\s*$/,'.').trim(); };

  // Value fingerprint: on these pages the radar and its hover tips use the case-study counts (meta.json by_value)
  // and tagged quotes instead of the building's cg.json figures. RD.b becomes a copy with the case-study counts.
  function mbsFingerprint(b){
    const M = MBS.data.meta, bv = d => M.by_value[d] || { public:{comments:0}, expert:{comments:0} };
    RD.b = Object.assign({}, b, { P:M.counts.public_comments, E:M.counts.expert_texts, pub:DIMS.map(d=>bv(d).public.comments), exp:DIMS.map(d=>bv(d).expert.comments), mbsCase:true });
    // The line under the name uses the same case-study counts, so it matches the fingerprint and findings.
    const P = RD.b.P, E = RD.b.E;
    $('svSub').textContent = $('svSub').textContent.replace(/[\d,]+ public comments · [\d,]+ expert sources( \(thin evidence\))?/,
      fmt(P)+' public comments · '+fmt(E)+' expert texts');
    const pb = document.querySelector('#rdToggles [data-k=peer]'); pb.textContent = 'Combined'; pb.style.setProperty('--c', '#F05628');
    drawRadar(); mbsSummary(RD.b);
  }
  // Panel beside the fingerprint, all from the MBS sheet (findings.json values for labels and counts, keyfindings.json
  // for the hand-written "What the data shows"). Two views:
  //  - Overview (MBS.sel empty): what was collected, then every value ranked by how often it is mentioned, public vs expert.
  //    Each row opens that value's detail.
  //  - Detail (MBS.sel = a value): label, gap, counts, the sheet's text and one tagged quote per side; "All values" goes back.
  // Clicking a value on the chart (point or name) also opens its detail. The groups live in Key findings.
  // The value's splash from Our Framework (same seed and colour as the framework list), beside its name.
  const mbsSplash = v => { const i = DIMS.indexOf(v); return i < 0 ? '' : splash(i+3, DCOL[i]); };
  function mbsOverview(b){
    const vals = mbsValues(), avg = f => (f.public.share + f.expert.share) / 2;
    const ranked = vals.slice().sort((x,y)=>avg(y)-avg(x) || y.public.share-x.public.share);
    const bar = (share, c) => `<span class="br" style="--c:${c}"><span class="tr"><i style="width:${share}%"></i></span></span>`;
    $('svSum').innerHTML = `<div class="k">Value overview</div>
      <div class="mvo-tot"><div style="--c:var(--pub)"><b>${b.P}</b><span>public comments</span></div><div style="--c:var(--exp)"><b>${b.E}</b><span>expert texts</span></div></div>
      <p class="mvo-intro">Ranked by combined share: the average of the public % and expert % for each value.</p>
      <ol class="mvo-list">${ranked.map((f,n)=>{ const g = mbsGroup(f);
        return `<li><button type="button" class="mvo-row" data-v="${esc(f.value)}" aria-label="${esc(f.value)}: combined ${Math.round(avg(f))}%, public ${f.public.share}%, expert ${f.expert.share}%, ${esc(f.label)}. Open details">
          ${mbsSplash(f.value)}<span class="nm">${esc(f.value)}<em style="--c:${g.c}">${esc(f.label)}</em></span>
          <span class="bs">${bar(f.public.share,'var(--pub)')}${bar(f.expert.share,'var(--exp)')}</span><span class="cb" title="Combined share: (public ${f.public.share}% + expert ${f.expert.share}%) ÷ 2">${Math.round(avg(f))}%</span><span class="go" aria-hidden="true">›</span></button></li>`; }).join('')}</ol>
      <p class="mvd-foot">Click a value here or on the chart for its detail. Only ${b.E} expert texts, so one text moves an expert share by about ${Math.round(100/(b.E||1))} points.</p>`;
    $('svSum').querySelectorAll('.mvo-row').forEach(btn=>btn.addEventListener('click',()=>{ MBS.sel = btn.dataset.v; mbsSummary(b); }));
    mbsMarkSel();
  }
  function mbsSummary(b){
    const vals = mbsValues(), gap = mbsGap(vals);
    if (!MBS.sel || !vals.some(f=>f.value===MBS.sel)){ MBS.sel = null; return mbsOverview(b); }
    const f = vals.find(o=>o.value===MBS.sel);
    const v = f.value, g = mbsGroup(f), small = t => `<br><span class="src">${esc(t)}</span>`;
    // Up to 5 quotes per side, clickable with ‹ ›. One quote per comment; quotes matching the side's overall lean first;
    // then taken in turn from different features (most-mentioned feature first), so the five cover different parts.
    const QMAX = 5;
    const qlist = (who, side) => { const lean = side.net < 0 ? '-' : '+', byC = new Map();
      MBS.data.tags.filter(x=>x.side===who && x.values[v] && x.quote).forEach(x=>{ const o = byC.get(x.comment_id);
        if (!o || (o.values[v]!==lean && x.values[v]===lean)) byC.set(x.comment_id, x); });
      const spread = ts => { const g = new Map(); ts.forEach(x=>{ const k = x.feature||''; if (!g.has(k)) g.set(k, []); g.get(k).push(x); });
        const lists = [...g.values()].sort((a,b)=>b.length-a.length), out = [];
        for (let i = 0; out.length < ts.length; i++) lists.forEach(l=>{ if (l[i]) out.push(l[i]); });
        return out; };
      const ts = [...byC.values()];
      return spread(ts.filter(x=>x.values[v]===lean)).concat(spread(ts.filter(x=>x.values[v]!==lean))).slice(0, QMAX); };
    const Q = { Public: qlist('Public', f.public), Expert: qlist('Expert', f.expert) }, qi = { Public:0, Expert:0 };
    const quote = who => { const L = Q[who], t = L[qi[who]];
      if (!t) return `No ${who==='Public'?'public comment':'expert text'} mentions ${esc(v)}.`;
      // Arrows sit above the quote so they stay put when the next quote is longer or shorter.
      return (L.length > 1 ? `<span class="qnav">
        <button type="button" data-w="${who}" data-d="-1" aria-label="Previous ${who.toLowerCase()} quote">‹</button><span>${qi[who]+1} of ${L.length}</span>
        <button type="button" data-w="${who}" data-d="1" aria-label="Next ${who.toLowerCase()} quote">›</button></span>` : '') + '“'+esc(t.quote)+'”'+small(t.comment_id+' · '+mbsSrc(t.comment_id)); };
    const row = (who, side, tot, unit, c) => `<div class="mvd-row" style="--c:${c}"><span class="w">${who}</span><span class="tr"><i style="width:${side.share}%"></i></span>
      <b>${side.share}%</b><span class="n">${side.comments} of ${tot} ${unit} · +${side.positive} / −${side.negative}</span></div>`;
    const gapLine = f.category==='mostly_public' || f.category==='mostly_expert' ? `${f.gap} points more from ${f.category==='mostly_public'?'the public':'experts'}`
      : f.public.comments && f.expert.comments ? `${f.gap}-point gap` : '';
    $('svSum').innerHTML = `<button type="button" class="mvd-back"><span aria-hidden="true">←</span> All values</button>
      <div class="mvd-head">${mbsSplash(v)}<span class="nm">${esc(v)}</span><span class="tag" style="--c:${g.c};--tc:var(--ink)">${esc(f.label)}</span></div>
      ${gapLine ? `<p class="mvd-gap">${esc(gapLine)}${v===(gap&&gap.value) ? ' · the biggest gap on this building' : ''}</p>` : ''}
      <div class="mvd-rows">${row('Public', f.public, b.P, 'comments', 'var(--pub)')}${row('Expert', f.expert, b.E, 'texts', 'var(--exp)')}</div>
      ${f.text ? `<div class="mvd-sec"><div class="k">What the data shows</div><p>${esc(f.text)}</p></div>` : ''}
      <div class="mvd-sec"><div class="k">In their words</div>
        <div class="ex"><i style="background:var(--pub);border-radius:50%"></i><span data-q="Public" aria-live="polite">${quote('Public')}</span></div>
        <div class="ex"><i style="background:var(--exp);transform:rotate(45deg)"></i><span data-q="Expert" aria-live="polite">${quote('Expert')}</span></div></div>
      <p class="mvd-foot">Click any value on the chart to see it here. Only ${b.E} expert texts, so one text moves an expert share by about ${Math.round(100/(b.E||1))} points.</p>`;
    $('svSum').querySelector('.mvd-back').addEventListener('click',()=>{ MBS.sel = null; mbsSummary(b); });
    $('svSum').querySelectorAll('[data-q]').forEach(el=>el.addEventListener('click', ev=>{ const bt = ev.target.closest('.qnav button'); if (!bt) return;
      const w = bt.dataset.w, n = Q[w].length; qi[w] = (qi[w] + Number(bt.dataset.d) + n) % n;
      el.innerHTML = quote(w); el.querySelector(`.qnav button[data-d="${bt.dataset.d}"]`).focus(); }));
    mbsMarkSel();
  }
  // Selected value: its name on the chart is bold and orange (re-applied after every redraw).
  function mbsMarkSel(){
    document.querySelectorAll('#rd text').forEach(t=>t.classList.toggle('mvd-on', !!(RD.b && RD.b.mbsCase) && t.textContent===MBS.sel));
  }
  const _drawRadar = drawRadar;
  const RHINT = document.querySelector('#sentimentView .rhint'), RHINT0 = RHINT ? RHINT.textContent : '';
  drawRadar = function(){ _drawRadar(); const m = !!(RD.b && RD.b.mbsCase); if (m) mbsMarkSel();
    if (RHINT) RHINT.textContent = m ? 'Hover a point for the shares; click a value for the detail beside the chart' : RHINT0; };
  // Clicking a point (circles are drawn 10 per line, in DIMS order) or a value's name on the chart selects that value.
  { const svg = $('rd');
    if (!svg.dataset.mvd){ svg.dataset.mvd = '1';
      svg.addEventListener('click', ev=>{ if (!RD.b || !RD.b.mbsCase || !MBS.data) return;
        const t = ev.target, pts = [...svg.querySelectorAll('circle.pt')];
        const i = t.matches('circle.pt') ? pts.indexOf(t) % DIMS.length : t.tagName==='text' ? DIMS.indexOf(t.textContent) : -1;
        if (i < 0) return; MBS.sel = DIMS[i]; mbsSummary(RD.b); });
      svg.addEventListener('keydown', ev=>{ if ((ev.key==='Enter' || ev.key===' ') && ev.target.matches('circle.pt')){ ev.preventDefault(); ev.target.dispatchEvent(new MouseEvent('click',{bubbles:true})); } });
      // Hover (as on the Award trends spiderchart): the value's name turns orange and semibold, and its spoke turns solid orange.
      // Spokes (line) and names (text) are drawn one per value in DIMS order.
      const hi = i => { const m = !!(RD.b && RD.b.mbsCase);
        svg.querySelectorAll('line').forEach((x,k)=>x.classList.toggle('mv-on', m && k===i));
        svg.querySelectorAll('text').forEach(x=>x.classList.toggle('mv-on', m && DIMS.indexOf(x.textContent)===i)); };
      const idx = t => { const pts = [...svg.querySelectorAll('circle.pt')];
        return t.matches && t.matches('circle.pt') ? pts.indexOf(t) % DIMS.length : t.tagName==='text' ? DIMS.indexOf(t.textContent) : -1; };
      svg.addEventListener('mouseover', ev=>hi(idx(ev.target)));
      svg.addEventListener('mouseleave', ()=>hi(-1));
      svg.addEventListener('focusin', ev=>hi(idx(ev.target)));
      svg.addEventListener('focusout', ()=>hi(-1));
    } }
  const _radarTip = radarTip;
  radarTip = function(i, node, series){
    _radarTip(i, node, series);
    const b = RD.b; if (!b || !b.mbsCase) return;
    // Short tip: the two shares only; counts, the sheet's text and quotes are in the Value detail panel (click).
    const v = DIMS[i], M = MBS.data.meta, o = M.by_value[v];
    const side = (key, who, c, tot, unit) => { const n = o ? o[key].comments : 0;
      return `<div style="--c:${c}"><div class="h">${who}</div><div class="mv-big">${tot ? Math.round(n/tot*100) : 0}%</div><div class="th">${n} of ${tot} ${unit}</div></div>`; };
    const say = $('rtip').querySelector('.say');
    if (say) say.innerHTML = side('public','Public','var(--pub)', M.counts.public_comments, 'comments') + side('expert','Expert','var(--exp)', M.counts.expert_texts, 'texts');
    const s = pct(b,i), oldC = $('rtip').querySelector('.comb'); if (oldC) oldC.remove();
    if (say) say.insertAdjacentHTML('afterend', `<div class="comb mv-comb"><span class="h">Combined</span><span class="mv-big">${Math.round((s.p+s.e)/2)}%</span><span class="th">public and expert averaged</span></div><p class="comb" style="margin:8px 0 0;font-size:12px;color:#8C877D">Click for the full detail beside the chart.</p>`);
    // Category label = the sheet's finding for this value (findings.json values), e.g. "Mostly expert".
    const fv = MBS.data.findings.values.find(o=>o.value===v), cat = $('rtip').querySelector('.cat');
    if (cat && fv){ const g = mbsGroup(fv); cat.textContent = fv.label; cat.style.setProperty('--c', g.c); } // dot in the Key findings card's colour, text stays dark
    const tip = $('rtip'), card = tip.parentElement.getBoundingClientRect(), r = node.getBoundingClientRect();
    let x = r.left - card.left + 16, y = r.top - card.top - tip.offsetHeight/2;
    if (x + tip.offsetWidth > card.width - 10) x = r.left - card.left - tip.offsetWidth - 10;
    tip.style.left = Math.max(10,x)+'px'; tip.style.top = Math.max(10, Math.min(y, card.height - tip.offsetHeight - 10))+'px';
  };

  // Closest and furthest match: below the spiderchart, the building whose value shape is most like this one's and the one
  // least like it. Same measure as the Value shapes page (value-shapes.js, "Both" view): each building's public shares and
  // expert shares as one 20-number vector, compared by cosine similarity ("% shape match"); only buildings with both sides.
  // Like that page it reads cg.json, so for MBS it uses cg.json's numbers, not the case-study sheet (to be aligned later).
  // Returns { similar, different }, each { id, name, match (0–100), sample, shape: combined share per value, 0–100 }.
  // A place with no expert texts (e.g. Fort Canning) is matched on its public shares alone, against places with 15+
  // public comments (enough for a deep dive), so the box always has a real comparison.
  function mbsTwins(b){
    const one = !b.E;
    const share = (x, k) => x[k].map(v => x[k==='pub'?'P':'E'] ? v / x[k==='pub'?'P':'E'] : 0);
    const unit = v => { const n = Math.hypot(...v) || 1; return v.map(x => x / n); };
    const vec = x => unit(one ? share(x,'pub') : [...share(x,'pub'), ...share(x,'exp')]);
    const L = CG.buildings.filter(x => one ? x.P >= 15 : x.P > 0 && x.E > 0), me = L.find(x => x.id === b.id);
    if (!me || L.length < 3) return null;
    const u = vec(me), ranked = L.filter(x => x !== me).map(x => { const w = vec(x); return [x, u.reduce((s,v,i)=>s+v*w[i],0)]; }).sort((a,c)=>c[1]-a[1]);
    const out = ([x, sim]) => ({ id:x.id, name:x.name, match:Math.round(sim*100), sample:(x.P && !x.pubReal) || (x.E && !x.expReal),
      shape: DIMS.map((_,i)=>one ? (x.P?x.pub[i]/x.P*100:0) : ((x.P?x.pub[i]/x.P:0)+(x.E?x.exp[i]/x.E:0))/2*100) });
    return { similar: out(ranked[0]), different: out(ranked[ranked.length-1]), basis: me, one };
  }
  function mbsTwinsDraw(){
    const b = RD.b, m = !!(b && b.mbsCase), sec = document.querySelector('#sentimentView section.radar');
    let box = $('rdTwin');
    if (!m || !mbsTwins(b)){ if (box) box.hidden = true; return; } // no match to show: no box, not a placeholder
    if (!box){ box = document.createElement('div'); box.id = 'rdTwin'; box.className = 'twin'; sec.querySelector('.rtip').before(box); }
    box.hidden = false;
    const tw = mbsTwins(b) || {}, fit = v => { const mx = Math.max(...v, .0001); return v.map(x => x/mx*100); }; // each shape scaled to its own largest value, as on Value shapes
    const own = fit(DIMS.map((_,i)=>{ const s = pct(b,i); return (s.p+s.e)/2; }));
    const poly = (vals, R) => vals.map((v,i)=>{ const a = -Math.PI/2 + i*2*Math.PI/DIMS.length, r = R*Math.min(v,100)/100;
      return (r*Math.cos(a)).toFixed(1)+','+(r*Math.sin(a)).toFixed(1); }).join(' ');
    const ring = R => poly(DIMS.map(()=>100), R);
    const card = (k, title, sub, t) => `<div class="tw-card" data-k="${k}">
      <svg viewBox="-60 -60 120 120" aria-hidden="true"><polygon class="g" points="${ring(50)}"/><polygon class="g" points="${ring(25)}"/>
        <polygon class="own" points="${poly(own,50)}"/>${t && t.shape ? `<polygon class="oth" points="${poly(fit(t.shape),50)}"/>` : ''}</svg>
      <div class="tx"><span class="k">${title}</span><span class="nm">${t && t.name ? `<a href="#sentiment-${esc(t.id)}">${esc(t.name)}</a>` : 'Coming soon'}</span><span class="sub">${t && t.name ? `${t.match}% shape match${t.sample ? ' (sample)' : ''}` : sub}</span></div></div>`;
    box.innerHTML = `<div class="tw-hd"><span class="k">Closest and furthest match</span>${mbsTwins(b) ? '' : '<span class="ph">Placeholder</span>'}</div>
      <div class="tw-row">${card('sim','Most similar', 'Closest spiderchart shape', tw.similar)}${card('dif','Most different', 'Furthest spiderchart shape', tw.different)}</div>
      <p class="tw-note"><span class="tw-sw"></span>${esc(b.name || 'This building')} (${tw.one ? 'public comments' : 'combined public and expert'})${tw.one && tw.basis ? ` <span class="tw-sw tw-b"></span>The other building. No expert texts were found for this place, so it is matched on public comments only, against places with 15+ public comments.` : tw.basis ? ` <span class="tw-sw tw-b"></span>The other building. Matched as on the <a href="#value-shapes">Value shapes</a> page, which still uses ${esc(b.name)}'s earlier numbers (${tw.basis.P} public, ${tw.basis.E} expert).` : '. The comparison will come from the building comparison page, still in progress.'}</p>`;
  }
  { const _dr = drawRadar; drawRadar = function(){ _dr(); mbsTwinsDraw(); }; }

  // Visual panel: photos only (the drawing is in the building explorer below).
  (function(){
    const vpEmpty = $('vpGrid').innerHTML; // placeholder slots, shown when a building has no photos yet

    // ---- Top section (layout "C", chosen from the earlier A-E trials): small photo left; name, intro, Key findings and
    // "More details" right. The CSS keys off #sentimentView[data-top=C], which is set for every building with a visual panel.
    const sv = $('sentimentView');
    sv.querySelectorAll('.top-opt,.top-keys,.top-more,.top-find,.top-ctx,.top-intro').forEach(e=>e.remove()); // init can run twice in dev
    try { localStorage.removeItem('cgTopLayout'); } catch(e){} // left over from the layout trials
    const moreBtn = document.createElement('button'); moreBtn.type = 'button'; moreBtn.className = 'top-more';
    $('svStory').after(moreBtn);
    const findBox = document.createElement('div'); findBox.className = 'top-find'; findBox.setAttribute('aria-label','Findings');
    document.querySelector('#sentimentView .sv-head').after(findBox);
    // Key findings from the same case-study counts as the fingerprint below (RD.b is the case-study copy once loaded).
    // Key findings sentence for one side: its top values by share, which ones are almost all positive, which is most mixed.
    // few = the number of expert texts when there are some, but only 1-2: too few to compare shares with.
    function mbsOneLead(vals, side, and, few){
      const u = side==='public' ? 'comments' : 'texts', who = side==='public' ? 'The public' : 'Experts';
      const rows = vals.map(f=>({ v:f.value, cat:f.category, ...f[side] })).filter(o=>o.comments && (few || o.cat!=='not_enough_data'));
      if (!rows.length) return `Each value is raised in fewer than 3 ${side} ${u}.`;
      const top = rows.slice().sort((a,b)=>b.share-a.share).slice(0,3);
      const pos = rows.filter(o=>o.comments>=5 && o.negative/o.comments<=.1).sort((a,b)=>b.comments-a.comments).slice(0,2).map(o=>o.v);
      const mix = rows.filter(o=>o.comments>=5 && o.negative/o.comments>=.3).sort((a,b)=>b.negative/b.comments-a.negative/a.comments)[0];
      const tone = [pos.length ? `${esc(and(pos))} ${pos.length>1?'are':'is'} almost all positive` : '',
        mix ? `${esc(mix.v)} is the most mixed (${mix.negative} of ${mix.comments} negative)` : ''].filter(Boolean).join('; ');
      return `${who} mostly raise <b>${esc(and(top.map(o=>o.v)))}</b> (in ${and(top.map(o=>o.share+'%'))} of ${u}).` +
        (tone ? ` ${tone.charAt(0).toUpperCase()+tone.slice(1)}.` : '') +
        (few ? (() => { const ex = vals.filter(f=>f.expert && f.expert.comments).sort((a,b)=>b.expert.comments-a.expert.comments).slice(0,2).map(f=>f.value);
          return ` ${few===1 ? 'One expert text was' : few+' expert texts were'} found, so shares are not compared with the public` +
            (ex.length ? `; ${few===1 ? 'it raises' : 'they mostly raise'} <b>${esc(and(ex))}</b>.` : '.'); })() :
        ` No ${side==='public' ? 'expert texts' : 'public comments'} were found for this place, so this shows ${side==='public' ? 'the public’s' : 'experts’'} view only.`);
    }
    function topFind(){
      const b = RD.b;
      if (!b || !b.mbsCase){ findBox.innerHTML = '<div class="k">Key findings</div><p class="lead">Loading the comparison…</p>'; return; }
      // Groups, order and gap come from the MBS sheet (findings.json values, keyfindings.json order).
      const vals = mbsValues(), inG = k => vals.filter(f=>mbsGroup(f).k===k), gap = mbsGap(vals);
      const and = a => a.length < 2 ? a.join('') : a.slice(0,-1).join(', ')+' and '+a[a.length-1];
      const both = inG('shared').map(f=>f.value);
      // One side only (e.g. Fortune Centre: public comments, no expert texts): nothing to compare, so the sentence
      // describes what that side raises and how, and the columns that need both sides (Shared, the other side's) drop out.
      // Any deep dive with 1-2 expert texts (tier 2, and the manual Bishan-AMK): one text moves an expert share by 50-100 points,
      // so shares are not compared (no "biggest gap"); the sentence reads as the public's view and says what those texts raise.
      const C = MBS.data.meta.counts, T2 = !!(MBS.data.tier && MBS.data.tier.tier === 2);
      const few = C.public_comments && C.expert_texts && C.expert_texts < 3 ? C.expert_texts : 0;
      const one = (!C.expert_texts || few) && C.public_comments ? 'public' : !C.public_comments && C.expert_texts ? 'expert' : null;
      const lead = !C.public_comments && !C.expert_texts ? 'No comments have been tagged for this place.' : one ? mbsOneLead(vals, one, and, few) :
        (both.length ? `Experts and the public both raise <b>${esc(and(both))}</b>.` : 'Experts and the public do not single out the same values.') +
        (gap ? ` The biggest gap is <b>${esc(gap.value)}</b>: ${gap.gap} points more from ${gap.category==='mostly_public'?'the public':'experts'}.` : '');
      const col = g => `<div class="fc" style="--c:${g.c};--tc:${g.k==='exp'?'var(--exp-t)':g.c}"><span>${g.tag}</span><b>${inG(g.k).length ? esc(inG(g.k).map(mbsValName).join(', ')) : 'None'}</b></div>`;
      const keep = one ? [one==='public' ? 'pub' : 'exp'] : ['shared','pub','exp'];
      // With few expert texts the sheet's groups lean on them, so the one column lists what the public raise (3+ comments).
      const fewCol = () => { const v = vals.filter(f=>f.public && f.public.comments >= 3).sort((a,b)=>b.public.share-a.public.share).map(f=>f.value);
        return `<div class="fc" style="--c:var(--pub);--tc:var(--pub)"><span>Raised by the public</span><b>${v.length ? esc(v.join(', ')) : 'None'}</b></div>`; };
      // Tier 2: no "Rarely mentioned" column; with 15-29 comments several values fall under 3 by chance (they stay in the value list).
      const extra = g => g.k!=='shared' && g.k!=='pub' && g.k!=='exp' && inG(g.k).length && !(T2 && g.k==='none') && !few;
      findBox.innerHTML = `<div class="k">Key findings</div><p class="lead">${lead}</p>
        <div class="fcols">${few ? fewCol() : MBSVG.filter(g=>keep.includes(g.k) || extra(g)).map(col).join('')}</div>`;
    }
    // "More details" as five columns (Why, What, Who, Where, When) from the case-study fact sheet; Where and the
    // card's awards are read back from the fact sheet the page has just rendered. Buildings without one keep the old sheet.
    const ctxBox = document.createElement('div'); ctxBox.className = 'grid top-ctx'; ctxBox.setAttribute('aria-label','Building details');
    $('svCtx').after(ctxBox);
    const intro = document.createElement('p'); intro.className = 'story top-intro'; $('svStory').after(intro); // plain two-line intro in place of the story
    // Each case study's about.json (MBS: by hand; others: pipeline/case_build_about.py)
    const ABOUT = {}; Object.keys(VIS).forEach(id=>{ if (caseFile(id, 'about')) ABOUT[id] = caseFile(id, 'about'); });
    function topCtx(b){
      ctxBox.innerHTML = ''; intro.textContent = ''; sv.classList.remove('has-ctx5');
      if (!ABOUT[b.id]) return;
      const m = {}; document.querySelectorAll('#svCtx dt').forEach(dt=>{ m[dt.textContent.trim()] = dt.nextElementSibling ? dt.nextElementSibling.innerHTML : ''; });
      ABOUT[b.id]().then(({default:A})=>{
        if (!RD.b || RD.b.id !== b.id) return;
        const rows = r => r.map(([k,v])=>[esc(k), esc(v)]);
        // Awards from the building's real award record (cg.json "real"), not the full sheet's row, which reads the sample AWARDS list
        const aw = (b.real||[]).map(o=>esc(String(o.level||'').split(' · ')[0] + ' ' + o.y)).concat(A.awards.map(esc));
        const col = (h, r) => `<div><div class="mono" style="color:var(--ink)">${h}</div><dl>${r.map(([k,v])=>`<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl></div>`;
        const fromB = r => r.map(([k,v])=>[k, ['Size','Client','Designers'].includes(k) && m[k] ? m[k] : v]); // these rows use the full fact sheet's wording
        ctxBox.innerHTML = col('Why', fromB(rows(A.why))) + col('What', fromB(rows(A.what))) + col('Who', rows(A.who)) +
          col('Where', ['Area','MRT','Bus','Catchment'].filter(k=>m[k]).map(k=>[k, m[k]])) + // same rows as the full fact sheet
          col('When', rows(A.when).concat([['Awards', aw.join(' · ')]])) +
          `<p class="top-ctx-src">Sources: ${esc(A.sources)}.</p>`;
        intro.textContent = A.intro || $('svStory').textContent;
        sv.classList.add('has-ctx5');
      });
    }
    function setTop(){
      sv.dataset.top = 'C'; delete sv.dataset.topv;
      sv.classList.remove('top-open'); moreBtn.textContent = moreLabel(false); moreBtn.setAttribute('aria-expanded','false');
      dispatchEvent(new Event('resize'));
    }
    // The button names the building (short name where one is common, e.g. MBS)
    const SHORT = { mbs:'MBS' };
    function moreLabel(open){ const b = RD.b; return open ? 'Fewer details' : (b ? 'More details about '+(SHORT[b.id] || b.name) : 'More details'); }
    moreBtn.onclick = ()=>{ const o = sv.classList.toggle('top-open'); moreBtn.textContent = moreLabel(o); moreBtn.setAttribute('aria-expanded', o); };
    // A breadcrumb that remembers where the reader came from (page and scroll position, per building page, for the
    // session), and a header that slides away on scroll down and back on scroll up or when the cursor reaches the top edge.
    // Listeners are added once (init can run twice in dev); they only act while a building page with a visual panel is showing.
    sv.querySelectorAll('.top-crumb').forEach(e=>e.remove());
    const crumb = document.createElement('nav'); crumb.className = 'top-crumb'; crumb.setAttribute('aria-label','Breadcrumb');
    sv.querySelector('.crumb').after(crumb);
    const NAV = window.__cgNav || (window.__cgNav = { o: (()=>{ try { return JSON.parse(sessionStorage.getItem('cgOrigins')) || {}; } catch(e){ return {}; } })(), back: null });
    const placeName = hash => { // called before the view switches, so the old page and its scroll position are still showing
      const h = hash.replace(/^#/,''), m = h.match(/^sentiment-([\w-]+)$/);
      if (m){ const x = CG.buildings.find(z=>z.id===m[1]); return x ? x.name : 'Building'; }
      if (h === 'awards') return 'Award trends';
      const r = $('mapSec').getBoundingClientRect();
      if (h === 'mapSec' || (!$('homeView').hidden && r.top < innerHeight/2 && r.bottom > innerHeight/2)) return 'Heat map';
      return 'Home';
    };
    if (!NAV.on){ NAV.on = true;
      addEventListener('hashchange', e=>{
        const to = location.hash, from = new URL(e.oldURL).hash;
        if (NAV.back){ const y = NAV.back.y; NAV.back = null; setTimeout(()=>requestAnimationFrame(()=>scrollTo(0, y)), 0); return; }
        if (/^#sentiment-/.test(to) && to !== from){ NAV.o[to] = { hash: from, y: scrollY, label: placeName(from) }; try { sessionStorage.setItem('cgOrigins', JSON.stringify(NAV.o)); } catch(e){} }
      });
      const hdr = document.querySelector('header.mast'); let lastY = scrollY;
      const live = () => { const v = $('sentimentView'); return (!v.hidden && v.classList.contains('has-vis') && v.dataset.top === 'C') || !$('homeView').hidden || !$('awardsView').hidden; }; // landing page and Award trends hide the header on scroll too
      const show = on => document.body.classList.toggle('cg-hdr-hide', !on);
      // While the building explorer is pinned, keep the header tucked away: scrolling back a part (or the explorer's snap) should not bring it down.
      const inMx = () => { const t = document.querySelector('#mx:not([hidden]) .mx-track'); if (!t) return false; const r = t.getBoundingClientRect(); return r.top <= 1 && r.bottom >= innerHeight - 1; };
      addEventListener('scroll', ()=>{ const y = scrollY, d = y - lastY; lastY = y; if (!live()) return;
        const c = document.querySelector('#sentimentView .top-crumb'); if (c) c.classList.toggle('stuck', y > hdr.offsetHeight + 40);
        if (y < hdr.offsetHeight) show(true); else if (inMx() || d > 4) show(false); else if (d < -4) show(true); }, { passive:true });
      addEventListener('mousemove', e=>{ if (e.clientY < 24 && live()) show(true); }, { passive:true });
      new ResizeObserver(()=>document.documentElement.style.setProperty('--mastH', hdr.offsetHeight+'px')).observe(hdr);
    }
    function topCrumb(b){
      const o = NAV.o[location.hash];
      crumb.innerHTML = `<a href="${o ? esc(o.hash || '#') : '#mapSec'}"><span aria-hidden="true">←</span> ${esc(o ? o.label : 'Heat map')}</a><span class="sep" aria-hidden="true">/</span><span aria-current="page">${esc(b.name)}</span>`;
      if (o) crumb.querySelector('a').onclick = e=>{ e.preventDefault(); NAV.back = o; location.hash = o.hash || '#'; };
      document.body.classList.remove('cg-hdr-hide'); crumb.classList.remove('stuck');
    }
    // One large photo; with two or more, a row of thumbnails below it with previous / next arrows (wrapping round).
    function vpGallery(photos, b){
      const g = $('vpGrid'), alt = p => esc(p.cap || b.name), many = photos.length > 1;
      g.innerHTML = `<div class="vp-gal">
        <div class="ph-img vp-main"><img src="${esc(photos[0].src)}" alt="${alt(photos[0])}"><span class="cr"></span></div>
        ${many ? `<div class="vp-strip" role="group" aria-label="More photos">
          <button type="button" class="vp-arr" data-d="-1" aria-label="Previous photo">‹</button>
          <div class="vp-thumbs">${photos.map((p,i)=>`<button type="button" class="vp-th" data-i="${i}" aria-label="Photo ${i+1} of ${photos.length}"><img src="${esc(p.src)}" alt="" loading="lazy"></button>`).join('')}</div>
          <button type="button" class="vp-arr" data-d="1" aria-label="Next photo">›</button>
        </div>` : ''}</div>`;
      const img = g.querySelector('.vp-main img'), cr = g.querySelector('.vp-main .cr'), th = [...g.querySelectorAll('.vp-th')];
      let at = 0;
      const show = i => {
        at = (i + photos.length) % photos.length; const p = photos[at];
        img.src = p.src; img.alt = p.cap || b.name; cr.textContent = p.credit || '';
        th.forEach((t,k)=>{ if (k===at) t.setAttribute('aria-current','true'); else t.removeAttribute('aria-current'); });
        const row = th[at] && th[at].parentNode; // keep the current thumbnail in view without scrolling the page
        if (row) row.scrollTo({ left: th[at].offsetLeft - (row.clientWidth - th[at].offsetWidth)/2, top: th[at].offsetTop - (row.clientHeight - th[at].offsetHeight)/2, behavior:'smooth' });
      };
      g.querySelectorAll('.vp-arr').forEach(a=> a.onclick = ()=>show(at + +a.dataset.d));
      th.forEach(t=> t.onclick = ()=>show(+t.dataset.i));
      const strip = g.querySelector('.vp-strip');
      if (strip) strip.onkeydown = e=>{ const d = /^Arrow(Right|Down)$/.test(e.key)?1:/^Arrow(Left|Up)$/.test(e.key)?-1:0; if (d){ e.preventDefault(); show(at+d); } };
      cr.textContent = photos[0].credit || ''; if (th[0]) th[0].setAttribute('aria-current','true');
    }
    const base = renderSentiment;
    // Deep-dive tiers (pipeline/run_case.py): 30+ public comments get the explorer, 15-29 a deep dive without it
    // (a line says why), fewer than 15 keep the general page with a note under the name.
    const TIER2 = 15, OWN_DEEP_DIVE = []; // ids with a deep dive of their own instead of a tier-3 page: none now
    const note = (id, cls, place) => { let e = $(id); if (!e){ e = document.createElement('p'); e.id = id; e.className = cls; e.hidden = true; place(e); } return e; };
    const tierNote = note('svTierNote', 'sv-tier-note', e=>$('svSub').after(e));
    const mxNone = note('mxNone', 'mx-none', e=>$('mx').before(e));
    renderSentiment = function(b){
      const v = VIS[b.id];
      $('sentimentView').classList.toggle('has-vis', !!v);
      const pb = document.querySelector('#rdToggles [data-k=peer]'); pb.textContent = 'Peer average'; pb.style.setProperty('--c', '#8C877D'); // MBS relabels it "Combined" once its data loads
      base(b);
      $('svVis').hidden = !v;
      $('mx').hidden = true; mxNone.hidden = true;
      if ($('rdSrc')) $('rdSrc').hidden = true;
      const t3 = !v && b.P < TIER2 && !OWN_DEEP_DIVE.includes(b.id);
      tierNote.hidden = !t3;
      if (t3) tierNote.textContent = `${fmt(b.P)} public comment${b.P === 1 ? '' : 's'}: too few for a deep dive (needs ${TIER2}+).`;
      if (!v) return;
      const ph = photosData[b.id], photos = ph && ph.src ? [ph, ...(ph.gallery||[])].filter(p=>p && p.src) : [];
      if (photos.length) vpGallery(photos, b); else $('vpGrid').innerHTML = vpEmpty;
      topFind(); topCtx(b); topCrumb(b); setTop();
      // The building explorer: MBS's hand-drawn axonometric, or the drawing made from the building's 3D model (explorer.json).
      mbsData(b.id).then(d=>{ if (!RD.b || RD.b.id !== b.id) return; MBS.data = d; mbsFingerprint(b); topFind(); if (b.id !== 'mbs' && !d.explorer){ const t = d.tier;
        if (t && t.tier === 2){ mxNone.textContent = t.reason === 'no_model' ? 'No part-by-part view: a drawing of the building could not be made from OpenStreetMap.' : t.reason === 'parts' ? `No part-by-part view: the comments single out ${t.parts} ${t.parts===1?'part':'parts'} with ${t.part_min}+ comments each (needs ${t.parts_min}).` : `No part-by-part view: that needs ${t.tier1_min}+ public comments and ${t.parts_min || 5}+ parts with ${t.part_min || 3}+ comments each; this place has ${fmt(t.public)} public comments.`; mxNone.hidden = false; }
        return; } mxInit(b.id); $('mx').hidden = false; requestAnimationFrame(()=>mxApi.refresh()); }, err=>console.error(b.id+' case-study data failed to load', err));
    };
  })();

  // Building explorer: callouts per part, then hover, click card + leader, scroll explode.
  const mxApi = { refresh(){} };
  function mxInit(bid){
    if (mxInit.done === bid) return; mxInit.done = bid;
    const root = $('mx'), XP = MBS.data.explorer;
    // Rebuilt when another case study opens: fresh drawing (MBS's from the markup, kept on first run), no old callouts or listeners
    if (!mxInit.mbsSvg) mxInit.mbsSvg = $('mxSvg').outerHTML;
    if (mxInit.ac) mxInit.ac.abort();
    const ac = mxInit.ac = new AbortController();
    root.querySelectorAll('.mx-foot, .mx-colines, .mx-cofoot, .mx-co').forEach(e=>e.remove());
    root.querySelector('.mx-tip').hidden = true; $('mxCard').hidden = true;
    for (const k in MXP) delete MXP[k];
    { const t = document.createElement('div');
      t.innerHTML = XP ? `<svg class="mxd" id="mxSvg" viewBox="${XP.viewBox}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="${esc(XP.aria)}">${XP.svg}</svg>` : mxInit.mbsSvg;
      $('mxSvg').replaceWith(t.firstElementChild); }
    const svg = $('mxSvg'), stage = root.querySelector('.mx-stage'), track = root.querySelector('.mx-track');
    const card = $('mxCard'), tip = root.querySelector('.mx-tip'), lines = root.querySelector('.mx-lines');
    const lpath = lines.querySelector('path'), ldot = lines.querySelector('circle'), stepEl = root.querySelector('.mx-step');
    const ORDER = ["skypark", "towers", "casino", "shoppes", "access"], BOX = {"skypark": [3.7, -198.1, 321.2, -145.9], "towers": [58.5, -166.3, 308.2, 9.7], "casino": [127.4, -7.1, 240.5, 65.0], "shoppes": [25.6, -5.3, 473.2, 96.5], "access": [-87.8, -62.2, 477.5, 140.1]}, OFF = {"skypark": -110, "towers": -35, "casino": 15, "shoppes": 85, "access": 160}, COL = {"skypark": "#2F8FB0", "towers": "#D98E1E", "casino": "#D9667F", "shoppes": "#3E9B6E", "access": "#8C9A2B"}, ANCH = {"skypark": [152.2, -169.2], "towers": [95.6, -102.7], "casino": [191.6, 31.5], "shoppes": [400.7, 38.9], "access": [4.2, 120.1]};
    // Part names follow the drawing's labels; everything else on the cards is read from the case-study data.
    const NAME = { skypark:['The SkyPark','SkyPark'], towers:['The three hotel towers','Hotel towers'], casino:['The casino','Casino'],
      shoppes:['The Shoppes','The Shoppes'], access:['Location & access','Location & access'], site:['The whole complex','Whole complex'] };
    // Other case studies: parts, boxes, offsets, colours, anchors and names from explorer.json (the line above stays MBS's,
    // as pipeline/mbs_draw_explorer.py rewrites it).
    const swap = (o, n) => { for (const k in o) delete o[k]; Object.assign(o, n); };
    if (XP){ ORDER.splice(0, ORDER.length, ...XP.order); swap(BOX, XP.box); swap(OFF, XP.off); swap(COL, XP.col); swap(ANCH, XP.anch); swap(NAME, XP.names); }
    // Scroll steps: first the whole complex (feature "Whole complex (general)", the one most comments are about) on the
    // assembled drawing, then the five drawn parts, pulled apart.
    const STEPS = ['site', ...ORDER];
    const D = {};
    STEPS.forEach(id=>{ const x = mxPart(id), main = x.feats[0];
      D[id] = { name:NAME[id][0], short:NAME[id][1], x,
        kick:`${x.pub.n} public ${x.pub.n===1?'comment':'comments'} · ${x.exp.n} expert ${x.exp.n===1?'text':'texts'}`,
        ctx: main ? main.description : id === 'access' ? 'The paths, roads and open ground around the place, where people arrive.' : 'Part of the place as drawn.',
        fn: x.feats.map(f=>f.name),
        hp: x.pub.n ? `${x.pub.n} ${x.pub.n===1?'comment':'comments'} · mostly ${mbsTop(x.pub,2).join(', ')}` : 'No public comments about this part',
        he: x.exp.n ? `${x.exp.n} ${x.exp.n===1?'text':'texts'} · mostly ${mbsTop(x.exp,2).join(', ')}` : 'No expert texts about this part',
        pub:[mbsSay(x.pub,'public'), x.pub.quotes.slice(0,3)],
        exp:[mbsSay(x.exp,'expert'), x.exp.quotes.slice(0,3)] };
    });
    const G = {}; svg.querySelectorAll('.part').forEach(g=>{ const id=g.dataset.p; G[id]=g; g.style.setProperty('--pc', COL[id]); g.setAttribute('tabindex','0'); g.setAttribute('role','button'); g.setAttribute('aria-label', D[id].name); });
    const gnd = svg.querySelectorAll('.gnd, .k-ctx'); // water and the context buildings fade as the parts come apart
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const clamp=(v,a,b)=>Math.max(a,Math.min(b,v)), ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
    const ALL = Object.values(BOX).reduce((a,b)=>[Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[2],b[2]),Math.max(a[3],b[3])]);
    const N = STEPS.length;
    let target=0, cur=0, raf=0, step=-1, selected=null, hover=null, cardId=null;
    let intro=0, introGoal=0;
    const HOLD=.5, SOFF={skypark:0, towers:0, casino:0, shoppes:0, access:0}, narrow=()=>matchMedia('(max-width:980px)').matches;
    ORDER.forEach(id=>{ SOFF[id] = SOFF[id] || 0; });
    const expl=()=>ease(clamp(cur-1,0,1)); // together for the whole complex (step 1), apart for the parts
    const off=id=>{ const e=expl(); return SOFF[id]*intro*(1-e) + OFF[id]*e; };

    const pbox = (id,e)=>{ const b=BOX[id], o=OFF[id]*e; return [b[0],b[1]+o,b[2],b[3]+o]; };
    function fit(b, padf, minW, minH){
      let [x0,y0,x1,y1]=b, w=x1-x0, h=y1-y0; const cx=(x0+x1)/2, cy=(y0+y1)/2;
      w=Math.max(w*(1+padf),minW); h=Math.max(h*(1+padf),minH); return [cx-w/2,cy-h/2,cx+w/2,cy+h/2];
    }
    const splitBox = s => ORDER.map(id=>{ const b=BOX[id], o=SOFF[id]*s; return [b[0],b[1]+o,b[2],b[3]+o]; }).reduce((a,b)=>[Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[2],b[2]),Math.max(a[3],b[3])]);
    const boxFor = k => {
      if (k>0 && STEPS[k-1]==='site'){ if (narrow()) return fit(ALL,.04,0,0); const b = fit(ALL,.06,0,0), w = b[2]-b[0]; return [b[0]-w*.05, b[1], b[2]+w*.95, b[3]]; } // whole complex: leave room for the card
      if (k<=0 && !narrow()){
        const u = splitBox(intro), cx=(u[0]+u[2])/2, cy=(u[1]+u[3])/2 + (u[3]-u[1])*.04, w=(u[2]-u[0])*(1.05+1*intro), h=(u[3]-u[1])*1.22; // extra room below for the bottom labels
        return [cx-w/2, cy-h/2, cx+w/2, cy+h/2];
      }
      if (k>0 && !narrow()){ const b = fit(pbox(STEPS[k-1],1),.25,240,200), w = b[2]-b[0]; return [b[0]-w*.05, b[1], b[2]+w*.95, b[3]]; }
      return k<=0 ? fit(ALL,.04,0,0) : fit(pbox(STEPS[k-1],1),.25,240,200);
    };
    function progress(){ const r=track.getBoundingClientRect(), span=track.offsetHeight-innerHeight, H=HOLD; return span>0 ? Math.max(0, clamp(-r.top/span,0,1)*(N+H) - H) : 0; }

    function frame(){
      raf=0;
      if (intro !== introGoal){ intro = reduce ? introGoal : intro + (introGoal-intro)*.09; if (Math.abs(introGoal-intro) < .003) intro = introGoal; }
      cur = reduce ? target : cur + (target-cur)*.16;
      if (Math.abs(target-cur) < .002) cur = target;
      const e = expl();
      for (const id of ORDER) G[id].firstChild.setAttribute('transform', `translate(0 ${off(id).toFixed(1)})`);
      gnd.forEach(g=>g.style.opacity = (1 - e*.9).toFixed(2));
      const i = Math.min(Math.floor(cur), N-1), t = ease(cur-i);
      const a = boxFor(i), b = boxFor(Math.min(i+1,N));
      const vb = a.map((v,k)=>v+(b[k]-v)*t);
      svg.setAttribute('viewBox', `${vb[0].toFixed(1)} ${vb[1].toFixed(1)} ${(vb[2]-vb[0]).toFixed(1)} ${(vb[3]-vb[1]).toFixed(1)}`);
      const s = Math.round(cur);
      if (s !== step) applyStep(s);
      leader(); callouts();
      if (cur !== target || intro !== introGoal) raf = requestAnimationFrame(frame);
    }
    const kick = ()=>{ if(!raf) raf = requestAnimationFrame(frame); };

    function applyStep(s){
      step = s; root.dataset.step = s;
      const focus = s>0 ? STEPS[s-1] : selected, all = focus==='site';
      for (const id of ORDER){ G[id].classList.toggle('dim', s>0 && !all && id!==focus); G[id].classList.toggle('on', id===focus || all); }
      root.dataset.site = all ? '1' : '';
      stepEl.innerHTML = s>0 ? `<b>${String(s).padStart(2,'0')}</b> / ${String(N).padStart(2,'0')} · ${esc(D[STEPS[s-1]].short)}` : '';
      showCard(focus, s>0);
    }

    const NOTE = `From the ${XP ? esc(XP.building) : 'MBS'} case-study sheet (exported ${esc(MBS.data.meta.exported)}): comments tagged to this part by feature. One comment can touch several parts and values.`;
    const pill = id => { const t = T[id], TY = TYPES[t.t]; return `<span class="mxb-type${TY.split ? ' split' : ''}${t.thin || t.t==='thin' ? ' thin' : ''}" style="--tc:${TY.c}">${esc(t.label || TY.label)} <small>${t.p}% of public comments · ${t.e}% of expert texts</small></span>`; };
    const kk = id => `Part ${String(STEPS.indexOf(id)+1).padStart(2,'0')} of ${String(STEPS.length).padStart(2,'0')}`;
    const qli = (q, src) => `<li>“${esc(q)}”${src ? `<span>${esc(src)}</span>` : ''}</li>`;
    function showCard(id, stepMode){
      if (!id){ card.hidden = true; cardId = null; return; }
      if (cardId === id && card.dataset.mode === String(stepMode)) return;
      cardId = id; card.dataset.mode = String(stepMode);
      cardB(id, stepMode);
    }

    // A hotspot (data-f) on the drawing can name several features (space-separated); light each one under the pointer.
    function feat(id, f, on){
      (f||'').split(' ').filter(Boolean).forEach(h=>{
        (G[id] || svg).querySelectorAll(`[data-f="${h}"]`).forEach(el=>el.classList.toggle('fh', on));
      });
    }

    function leader(){
      if (card.hidden || !cardId || !ANCH[cardId] || matchMedia('(max-width:980px)').matches){ lines.classList.add('off'); return; }
      const sr = stage.getBoundingClientRect(), cr = card.getBoundingClientRect();
      const a = ANCH[cardId];
      const pt = svg.createSVGPoint(); pt.x = a[0]; pt.y = a[1] + off(cardId);
      const m = svg.getScreenCTM(); if (!m){ lines.classList.add('off'); return; }
      const p = pt.matrixTransform(m), dr = svg.getBoundingClientRect();
      if (p.x < dr.left || p.x > dr.right || p.y < dr.top-20 || p.y > dr.bottom+20){ lines.classList.add('off'); return; }
      const ax = p.x - sr.left, ay = p.y - sr.top, cx = cr.left - sr.left, cy = cr.top - sr.top + 44;
      lpath.setAttribute('d', `M${ax.toFixed(1)} ${ay.toFixed(1)} L${(cx-26).toFixed(1)} ${cy.toFixed(1)} L${cx.toFixed(1)} ${cy.toFixed(1)}`);
      ldot.setAttribute('cx', ax.toFixed(1)); ldot.setAttribute('cy', ay.toFixed(1)); lines.style.setProperty('--lc', COL[cardId]);
      lines.classList.remove('off');
    }

    function jump(k){
      const H = HOLD, span = track.offsetHeight - innerHeight, top = track.getBoundingClientRect().top + scrollY + span * ((k ? k+H : 0)/(N+H)) + (k? 2 : 0);
      scrollTo({ top, behavior: reduce ? 'auto' : 'smooth' });
    }

    // hover + click on parts
    function tipFor(id){
      const d = D[id];
      tip.style.setProperty('--pc', COL[id]);
      tip.innerHTML = `<div class="k"><i></i>${esc(d.kick)}</div><div class="t">${esc(d.name)}</div>
        <div class="r" style="--c:var(--pub)"><b>Public</b><span>${esc(d.hp)}</span></div>
        <div class="r" style="--c:var(--exp)"><b>Expert</b><span>${esc(d.he)}</span></div>
        <div class="go">Click for detail</div>`;
    }
    function placeTip(ev){
      const sr = stage.getBoundingClientRect(); let x = ev.clientX - sr.left + 16, y = ev.clientY - sr.top + 16;
      if (x + 270 > sr.width) x = ev.clientX - sr.left - 276;
      if (y + tip.offsetHeight > sr.height) y = sr.height - tip.offsetHeight - 8;
      tip.style.left = x + 'px'; tip.style.top = y + 'px';
    }
    const clearFeat = () => svg.querySelectorAll('[data-f].fh').forEach(el=>el.classList.remove('fh'));
    svg.addEventListener('pointerover', ev=>{
      const g = ev.target.closest('.part'); if (!g) return;
      const id = g.dataset.p;
      if (hover !== id){ if (hover) G[hover].classList.remove('hov'); hover = id; g.classList.add('hov'); tipFor(id); tip.hidden = false; }
      const fe = ev.target.closest('[data-f]');
      clearFeat();
      if (fe && cardId === id) feat(id, fe.dataset.f, true);
    });
    svg.addEventListener('pointermove', ev=>{ if (hover) placeTip(ev); });
    svg.addEventListener('pointerout', ev=>{
      const to = ev.relatedTarget && ev.relatedTarget.closest ? ev.relatedTarget.closest('.part') : null;
      if (hover && (!to || to.dataset.p !== hover)){ G[hover].classList.remove('hov'); hover = null; tip.hidden = true; clearFeat(); }
    });
    function pick(id){
      if (step > 0){ jump(STEPS.indexOf(id)+1); return; }
      selected = selected === id ? null : id; applyStep(0);
    }
    svg.addEventListener('click', ev=>{
      const g = ev.target.closest('.part');
      if (g) pick(g.dataset.p); else if (step === 0 && selected){ selected = null; applyStep(0); }
    });
    svg.addEventListener('keydown', ev=>{ const g = ev.target.closest('.part'); if (g && (ev.key==='Enter'||ev.key===' ')){ ev.preventDefault(); pick(g.dataset.p); } });

    addEventListener('scroll', ()=>{ if (root.hidden) return; target = progress(); kick(); }, { passive:true, signal:ac.signal });
    addEventListener('resize', ()=>{ if (!root.hidden){ target = progress(); kick(); } }, { signal:ac.signal });
    mxApi.refresh = ()=>{ intro=0; introGoal=0; target = progress(); cur = target; step = -1; cardId = null; kick(); checkIntro(); };

    const foot = document.createElement('p'); foot.className = 'mx-foot';
    foot.textContent = MBS.data.findings.rules.caveat;
    root.appendChild(foot);

    // ---- Version B: lands slightly pulled apart with a callout per part, then the same scroll explorer ----
    const SVGNS = 'http://www.w3.org/2000/svg', draw = root.querySelector('.mx-draw');
    const coSvg = document.createElementNS(SVGNS,'svg'); coSvg.setAttribute('class','mx-colines'); coSvg.setAttribute('aria-hidden','true'); draw.appendChild(coSvg);
    const coFoot = document.createElement('div'); coFoot.className = 'mx-cofoot'; coFoot.textContent = XP ? XP.foot : 'MBS case-study data · drawing traced from photos, sizes approximate.'; draw.appendChild(coFoot);
    const SIDE = {skypark:'r', towers:'l', casino:'l', shoppes:'r', access:'l'};
    if (XP) swap(SIDE, XP.side);
    // Callout types = the part's category in findings.json (rules in findings.rules / pipeline/mbs_export_sheet.py).
    // c = border / line colour, t = label text colour. Contrasting draws a pink and yellow striped border.
    const TYPES = {
      common:{label:MBSCAT.common_ground, c:'var(--mid)', t:'var(--mid)'},
      public:{label:MBSCAT.public_mainly, c:'var(--pub)', t:'var(--pub-t)'},
      experts:{label:MBSCAT.expert_mainly, c:'var(--exp)', t:'var(--exp-t)'},
      contrast:{label:MBSCAT.contrasting, c:'var(--pub)', t:'#141414', split:true, line:'#141414'},
      thin:{label:MBSCAT.thin, c:'#9A948A', t:'#5F5A50', dash:true},
      none:{label:MBSCAT.none, c:'#A39D92', t:'#5F5A50', dash:true},
      negative:{label:MBSCAT.agree_negative, c:'#141414', t:'#141414'}
    };
    const CATT = { common_ground:'common', contrasting:'contrast', public_mainly:'public', expert_mainly:'experts', thin:'thin', none:'none',
      shared:'common', mostly_public:'public', public_only:'public', mostly_expert:'experts', expert_only:'experts', agree_negative:'negative', not_enough_data:'thin' };
    // MBS card picks (part review, 10 Dec): a tighter takeaway, the label shown to visitors, the values that matter most
    // and hand-picked quotes (comment id + the start of its tagged quote in tags.json, so the words stay exact).
    // Other case studies (XP) have none and fall back to keyfindings.json, the top values and the first quotes found.
    const MBSPICK = XP ? {} : {
      site:{ take:'Both sides call it a national icon (Cultural: public +17, expert +5, no negatives). Experts are more critical of how it fits the city (Contextual +5/−2; public +13/−0).',
        keys:['Cultural','Aesthetic','Contextual'], q:[['P-42','Marina Bay Sands is truly'],['P-61','it truly stands out'],['E-08','has become a spectacle']] },
      skypark:{ show:'Experts talk about it far more', v2:true, lens:'pub', about:'A roof deck bridging all three towers. It holds a public observatory, gardens and the infinity pool, and is meant to celebrate the Garden City idea.', arch:'About 200 m above ground · about 1.2 ha · cantilevers 65 m beyond the last tower', take:'8 of 11 expert texts discuss it, more than any other drawn part; only 5 public comments do.',
        keys:['Contextual','Aesthetic','Wellbeing'], q:[['P-01','The SkyPark and panoramic'],['E-11','the Tropical Island shape']] },
      towers:{ take:'Both like how the towers look (Aesthetic: public +13/−3, expert +2/−1), but they judge different things: experts the three-tower form, most of the public their rooms and views (Wellbeing +11). Some forum comments mock the shape (‘3 incense sticks’).',
        keys:['Aesthetic','Wellbeing','Contextual'], q:[['P-54','three towers with spaceship'],['P-22','Why I feel like'],['E-01','Sited prominently']] },
      casino:{ show:'Both negative', take:'The only part both sides see negatively. The public object to gambling itself (Social −9: losses, crime, money laundering); the two expert texts question its cultural fit and placement.',
        keys:['Social','Economic','Cultural'], q:[['P-36','Only the gamblers'],['P-108','With casinos will come'],['E-08','Though it is tempting']] },
      shoppes:{ take:'No expert writes about the mall itself. The public is split: luxury and daylight praised (Economic +23, Aesthetic +18), but crowds, prices and nowhere to sit (Wellbeing −5, Economic −5).',
        keys:['Economic','Aesthetic','Wellbeing'], q:[['P-92','The architecture is futuristic'],['P-96','there is a shortage']] },
      access:{ show:'Contrasting · rests on 1 expert text', take:'The public find it well connected (Contextual +14, Functional +13), though a few mention traffic jams and parking costs. The only expert text, about the wider district, expects crowding as people converge on it.',
        keys:['Contextual','Functional','Economic'], q:[['P-03','Located near Gardens'],['P-38','Its located in town'],['E-07','the intensive developments']] }
    };
    // Artifact draft: every MBS part uses the SkyPark card layout, with a one-line description each.
    const MBSABOUT = {
      site:'Marina Bay Sands as a whole: hotel towers, SkyPark, mall, casino, convention centre and museum on the bay. These comments are about the complex in general, not one part.',
      towers:'Three 55-storey hotel towers, each made of two splayed slabs that meet at level 23. Three towers instead of one keep views open between downtown and the harbour.',
      casino:'The casino in the podium: about 15,000 m² of gaming space around a four-storey central atrium.',
      shoppes:'The Shoppes, a 74,000 m² retail arcade in the podium with 270+ stores and food outlets, part of the Grand Arcade spine.',
      access:'Getting there: Bayfront MRT, buses, and walking links to Gardens by the Bay and the waterfront.'
    };
    // Other case studies use the same card. Their picks come from picks.json (pipeline/case_picks.py); a part with no
    // picks keeps the sheet's feature description, the sheet's label, its most mentioned values and the first quotes.
    if (XP) STEPS.forEach(id=>{ MBSPICK[id] = Object.assign({ about: D[id].ctx }, ((MBS.data.picks || {}).parts || {})[id] || {}); });
    Object.keys(MBSPICK).forEach(k=>{ const o = MBSPICK[k]; o.v2 = true; o.lens = o.lens || 'pub'; if (!o.about) o.about = MBSABOUT[k]; });
    // p / e = share of all public comments / expert texts on the building that are about this part
    const T = {};
    STEPS.forEach(id=>{ const x = D[id].x, tp = mbsTop(x.pub,3), te = mbsTop(x.exp,3), t = CATT[x.f.category] || 'none';
      T[id] = { t, label:(MBSPICK[id] && MBSPICK[id].show) || x.f.label || MBSCAT[x.f.category], thin:!!x.f.thin, p:x.p, e:x.e, pub:tp, exp:te, agree:x.f.agree_values.map(o=>o.value), differ:x.f.differ_values.map(o=>o.value),
        vals: t==='experts' ? te : t==='common' ? x.f.agree_values.map(o=>o.value).slice(0,3) : tp };
    });
    const V = MBS.data.meta.values, vcol = v => DCOL[DIMS.indexOf(v)] || '#999';
    function cardB(id, stepMode){
      const d = D[id], x = d.x, k = STEPS.indexOf(id)+1, t = T[id], TY = TYPES[t.t];
      const top2 = s => mbsTop(s,2).join(' & ') || 'no one value';
      const lensOne = w => {
        const pub = w==='pub', s = pub ? x.pub : x.exp, col = pub ? 'var(--pub)' : 'var(--exp)', colT = pub ? 'var(--pub-t)' : 'var(--exp-t)';
        const ranked = s.ranked.slice(0,5);
        if (!s.n) return `<div class="mxb-one" style="--bc:${col}"><p class="mxb-sum">${esc(d[w][0])}</p></div>`;
        return `<div class="mxb-one" style="--bc:${col}">
          <div class="mxb-n" style="--c:${colT}"><b>${s.n}</b>${pub ? (s.n===1 ? 'public comment' : 'public comments') : (s.n===1 ? 'expert text' : 'expert texts')} about this part</div>
          <p class="mxb-sum">${esc(d[w][0])}</p>
          <h5>What they value most</h5>
          <div class="mxb-rank">${ranked.map(o=>`<div class="r"><span class="v" style="--c:${vcol(o.v)}">${esc(o.v)}</span><span class="tr"><i style="width:${Math.round(o.n/s.n*100)}%"></i></span><b>${o.n}</b><em>${Math.round(o.n/s.n*100)}%</em></div>`).join('')}</div>
          <h5>Tone</h5>
          <ul class="mxb-pts">${ranked.slice(0,3).map(o=>`<li>${esc(o.v)}: ${o.pos} positive, ${o.neg} negative</li>`).join('')}</ul>
          <h5>In their words</h5>
          <ul class="mxb-q" style="--c:${col}">${s.quotes.slice(0,4).map(q=>qli(q[0], q[1])).join('')}</ul>
        </div>`;
      };
      const lensV2 = w => {
        const pub = w==='pub', s = pub ? x.pub : x.exp, col = pub ? 'var(--pub)' : 'var(--exp)', colT = pub ? 'var(--pub-t)' : 'var(--exp-t)';
        const unit = pub ? (s.n===1 ? 'public comment' : 'public comments') : (s.n===1 ? 'expert text' : 'expert texts');
        if (!s.n) return `<div class="mxb-one mxb-v2" style="--bc:${col}"><p class="mxb-sum">No ${pub ? 'public comments' : 'expert texts'} about this part.</p></div>`;
        const ranked = s.ranked.slice(0,5);
        return `<div class="mxb-one mxb-v2" style="--bc:${col}">
          <p class="mxb-lead2">${s.n===1 ? `The values the 1 ${unit} mentions.` : `How many of the ${s.n} ${unit} mention each value. One can mention several.`}</p>
          <p class="mxb-sum">Most often about ${mbsTop(s,2).map(v=>`<b>${esc(v)}</b>`).join(' and ') || 'no one value'}.</p>
          <div class="mxb-vt">${ranked.map(o=>{ const neu = Math.max(0, o.n - o.pos - o.neg), w = k => (k/s.n*100).toFixed(1);
            return `<div class="r"><span class="v" style="--c:${vcol(o.v)}">${esc(o.v)}</span><span class="tr"><i class="ps" style="width:${w(o.pos)}%"></i><i class="ng" style="width:${w(o.neg)}%"></i><i class="nu" style="width:${w(neu)}%"></i></span><b>${o.n} of ${s.n}</b><em>${o.pos} positive · ${o.neg} negative${neu ? ` · ${neu} neutral` : ''}</em></div>`; }).join('')}</div>
          <div class="mxb-key"><span class="ps">positive</span><span class="ng">negative</span></div>
          <p class="mxb-qt">In their words</p>
          <div class="mxb-qbox"><ul class="mxb-q" style="--c:${col}">${s.quotes.slice(0,4).map(q=>qli(q[0], q[1])).join('')}</ul></div>
        </div>`;
      };
      const ins = {
        common:`Both groups raise this part and see it the same way${t.agree.length ? ', agreeing on '+esc(t.agree.slice(0,3).join(', ')) : ''}.`,
        public:`The public carry the conversation here, mostly about ${esc(top2(x.pub))}; experts say ${x.exp.n ? 'comparatively little' : 'nothing about it in the texts collected'}.`,
        experts:`Experts carry the conversation here, mostly about ${esc(top2(x.exp))}; the public mention it ${x.pub.n ? 'far less' : 'nowhere in the comments collected'}.`,
        contrast:`Both groups raise it but differ on ${esc(x.f.differ_values.slice(0,2).map(o=>o.value+' ('+o.reason+')').join(' and '))}.`,
        thin:`Only ${x.pub.n} public ${x.pub.n===1?'comment mentions':'comments mention'} this part.`,
        none:'No comment is about this part on its own: it is drawn to show the setting.',
        negative:`Both groups raise this part and both lean negative overall${t.agree.length ? ', on '+esc(t.agree.slice(0,3).join(', ')) : ''}.`
      }[t.t];
      const rows = V.map((v,i)=>({v, i, p:x.pub.per[i].n, e:x.exp.per[i].n})).filter(o=>o.p+o.e>0).sort((a,b)=>(x.pub.share[b.i]+x.exp.share[b.i])-(x.pub.share[a.i]+x.exp.share[a.i]));
      const bar = (share, n, c) => `<span class="c" style="--c:${c}"><span class="tr"><i style="width:${Math.min(100, share)}%"></i></span><b>${n}</b></span>`;
      const counts = `<div class="mxb-tot"><div style="--c:var(--pub)"><b>${x.pub.n}</b><span>public comments about this part</span></div><div style="--c:var(--exp)"><b>${x.exp.n}</b><span>expert texts about this part</span></div></div>
        ${rows.length ? `<div class="mxb-tbl"><div class="h"><span>Value</span><span>Public</span><span>Expert</span></div>${rows.map(o=>`<div class="r"><span class="v" style="--c:${vcol(o.v)}">${esc(o.v)}</span>${bar(x.pub.share[o.i], o.p, 'var(--pub)')}${bar(x.exp.share[o.i], o.e, 'var(--exp)')}</div>`).join('')}</div>
        <p class="mxb-cap2">Number of comments tagged with each value. One comment can carry more than one value, so the rows add up to more than the totals.</p>` : ''}`;
      const kf = ((MBS.data.keyfindings && MBS.data.keyfindings.features) || []).find(o=>o.feature===(XP ? (x.f.features[0]||{}).feature : MXF[id]));
      const lens = w => (MBSPICK[id] || {}).v2 ? lensV2(w) : w==='both' ? `<p class="mxb-ins">${kf && kf.text ? esc(kf.text) : ins}</p>${mbsAD(x.f)}${counts}<p class="mxb-cap2">Switch to the Public or Expert lens to see what each group says and values in depth.</p>` : lensOne(w);
      // Card order (part review): takeaway, quotes that show it, the values that matter most, then the description and each group's detail.
      const PK = MBSPICK[id] || {};
      const take = PK.take ? esc(PK.take) : (kf && kf.text ? esc(kf.text) : ins);
      const srcS = c => mbsSrc(c).split(/,\s|:\s*['‘"]|\s['‘"]/)[0];
      const picked = (PK.q || []).map(([c, s])=>x.tags.find(o=>o.comment_id===c && o.quote && o.quote.startsWith(s))).filter(Boolean);
      const shown = picked.length ? picked : ['Public','Expert'].map(sd=>x.tags.find(o=>o.side===sd && o.quote)).filter(Boolean);
      const pickQ = `<ul class="mxb-q mxb-pick">${shown.map(o=>`<li style="--c:${o.side==='Public' ? 'var(--pub)' : 'var(--exp)'}">“${esc(o.quote)}”<span>${esc(o.comment_id)} · ${esc(srcS(o.comment_id))}</span></li>`).join('')}</ul>${x.exp.n ? '' : '<p class="mxb-cap2">No expert text is about this part.</p>'}`;
      const pickQ2 = `<ul class="mxb-q mxb-pick">${shown.map(o=>`<li style="--c:${o.side==='Public' ? 'var(--pub)' : 'var(--exp)'}">“${esc(o.quote)}”<span><b class="mxb-who" style="--c:${o.side==='Public' ? 'var(--pub-t)' : 'var(--exp-t)'}">${o.side==='Public' ? 'Public' : 'Expert'}</b> · ${esc(srcS(o.comment_id))}</span></li>`).join('')}</ul>`;
      const keys = PK.keys || V.map((v,i)=>[v, x.pub.per[i].n + x.exp.per[i].n]).filter(o=>o[1]).sort((a,b)=>b[1]-a[1]).slice(0,3).map(o=>o[0]);
      const pm = (s, v, c) => { const o = s.per[V.indexOf(v)]; if (!o || !o.n) return `<span class="mxb-pm none"><span class="tr"></span><b>none</b></span>`;
        const w = n => s.n ? Math.round(n/s.n*100) : 0;
        return `<span class="mxb-pm"><span class="tr"><i style="width:${w(o.pos)}%;background:${c}"></i><i class="ng" style="width:${w(o.neg)}%"></i></span><b>+${o.pos} / −${o.neg}</b></span>`; };
      const keyRows = keys.length ? `<div class="mxb-keys"><span class="h">Value</span><span class="h">Public</span><span class="h">Expert</span>${keys.map(v=>`<span class="v" style="--c:${vcol(v)}">${esc(v)}</span>${pm(x.pub, v, 'var(--pub)')}${pm(x.exp, v, 'var(--exp)')}`).join('')}</div>
        <p class="mxb-cap2">Comments with a positive / negative mention of each value. Bar length is the share of that group’s comments on this part.</p>` : '<p>No values tagged yet.</p>';
      card.style.setProperty('--pc', COL[id] || '#141414'); card.classList.toggle('mx-v2', !!(MBSPICK[id] || {}).v2);
      card.innerHTML = `${stepMode?'':'<button class="mx-x" type="button" aria-label="Close">×</button>'}
        <div class="mx-kk"><i></i>${kk(id)}</div>
        <h3>${esc(d.name)}</h3>${PK.v2 ? '' : `<div class="mx-kick">${esc(d.kick)}</div>`}
        ${PK.v2 ? '' : pill(id)}
        ${PK.v2 ? `<p class="mxb-about">${esc(PK.about)}</p>
        <div class="mxb-sec mxb-top"><div class="mxb-flag${TYPES[T[id].t].split ? ' split' : ''}" style="--tc:${TYPES[T[id].t].c}"><b>${esc(T[id].label)}</b><span>${esc(d.kick)}</span></div>${pickQ2}</div>
        <div class="mxb-sec"><h4 class="mxb-hq">Most talked-about values <button type="button" class="mxb-qm" aria-expanded="false" aria-label="How to read this table"><i>?</i>How to read</button></h4><p class="mxb-how mxb-howpop" hidden>Each row is a value. <b>+4 / −1</b> under Expert means 4 expert texts speak well of this part on that value and 1 speaks badly. The coloured part of the bar is positive, the dark part negative; a longer bar means more of that group raised it.</p>${keyRows.replace('<span class="h">Public</span><span class="h">Expert</span>', `<span class="h">Public (${x.pub.n})</span><span class="h">Expert (${x.exp.n})</span>`).replace(/<p class="mxb-cap2">[^<]*<\/p>/, '')}</div>
        <div class="mxb-sec mxb-grp"><h4>Each group in detail</h4><div class="mxb-tabs mxb-tabs2 mxb-ul" role="tablist" aria-label="View"><button type="button" role="tab" aria-selected="true" data-w="pub" style="--c:var(--pub)">Public (${x.pub.n})</button><button type="button" role="tab" aria-selected="false" data-w="exp" style="--c:var(--exp)">Expert (${x.exp.n})</button></div><div class="mxb-lens">${lens(PK.lens)}</div></div>` : `
        <div class="mxb-sec"><h4>What the data shows</h4><p class="mxb-ins">${take}</p></div>
        <div class="mxb-sec"><h4>In their words</h4>${pickQ}</div>
        <div class="mxb-sec"><h4>Most talked-about values</h4>${keyRows}</div>
        <div class="mxb-sec"><h4>About this part</h4><p>${esc(d.ctx)}</p><div class="mx-fn">${d.fn.map(v=>`<span>${esc(v)}</span>`).join('')}</div></div>
        <div class="mxb-sec"><h4>Each group in detail</h4><div class="mxb-tabs mxb-tabs2" role="tablist" aria-label="View"><button type="button" role="tab" aria-selected="true" data-w="pub">Public (${x.pub.n})</button><button type="button" role="tab" aria-selected="false" data-w="exp">Expert (${x.exp.n})</button></div><div class="mxb-lens">${lens('pub')}</div></div>`}
        ${stepMode || PK.v2 ?'':'<button type="button" class="mx-dive">Explore this part ↓</button>'}
        <p class="mx-note">${NOTE}</p>`;
      card.hidden = false; card.scrollTop = 0;
      card.style.animation = 'none'; card.offsetHeight; card.style.animation = '';
      const xb = card.querySelector('.mx-x'); if (xb) xb.onclick = ()=>{ selected=null; applyStep(step); };
      const dv = card.querySelector('.mx-dive'); if (dv) dv.onclick = ()=> jump(k);
      const qm = card.querySelector('.mxb-qm'); if (qm) qm.onclick = () => { const h = card.querySelector('.mxb-howpop'), open = h.hidden; h.hidden = !open; qm.setAttribute('aria-expanded', open); };
      const tb = [...card.querySelectorAll('.mxb-tabs button')], lensEl = card.querySelector('.mxb-lens');
      const setLens = (w, go) => {
        tb.forEach(o=>o.setAttribute('aria-selected', o.dataset.w===w));
        lensEl.innerHTML = lens(w);
        if (go) card.scrollTo({ top: Math.max(0, lensEl.parentNode.offsetTop - 12), behavior: reduce ? 'auto' : 'smooth' });
      };
      tb.forEach(b=> b.onclick = ()=>setLens(b.dataset.w));
      setLens(PK.lens || 'pub');
    }
    const CO = {};
    ORDER.forEach(id=>{
      const d = D[id], el = document.createElement('button'), k = STEPS.indexOf(id);
      el.type = 'button'; el.className = 'mx-co ' + SIDE[id]; el.style.setProperty('--pc', COL[id]); el.style.visibility = 'hidden';
      el.innerHTML = `<span class="n"><i>${String(k+1).padStart(2,'0')}</i> ${esc(d.name)}</span><span class="kk">${esc(clip(firstSentence(d.ctx), 90))}</span>`;
      el.onclick = ()=>jump(k+1);
      el.onmouseenter = el.onfocus = ()=>G[id].classList.add('hov');
      el.onmouseleave = el.onblur = ()=>G[id].classList.remove('hov');
      draw.appendChild(el);
      const p = document.createElementNS(SVGNS,'path'), c = document.createElementNS(SVGNS,'circle');
      const lc = COL[id];
      p.style.stroke = lc; c.setAttribute('r','2.6'); c.style.fill = lc; c.style.stroke = 'none';
      coSvg.append(p, c);
      CO[id] = {el, p, c};
    });
    // The whole complex has no single piece to point at: its callout sits above the drawing, without a leader,
    // and hovering it lights every part.
    const coAll = document.createElement('button'), dAll = D.site;
    coAll.type = 'button'; coAll.className = 'mx-co mx-co-all'; coAll.style.visibility = 'hidden';
    coAll.innerHTML = `<span class="n"><i>01</i> ${esc(dAll.name)}</span><span class="kk">${esc(dAll.kick)}. ${XP ? esc(XP.site_note) : 'Most comments are about Marina Bay Sands as a whole, not one part.'}</span>`;
    coAll.onclick = ()=>jump(1);
    coAll.onmouseenter = coAll.onfocus = ()=>ORDER.forEach(id=>G[id].classList.add('hov'));
    coAll.onmouseleave = coAll.onblur = ()=>ORDER.forEach(id=>G[id].classList.remove('hov'));
    draw.appendChild(coAll);
    function callouts(){
      const op = !narrow() ? intro * (1 - clamp(cur/.35,0,1)) : 0;
      root.style.setProperty('--coop', op.toFixed(3));
      const vis = op > .01;
      coSvg.style.display = vis ? '' : 'none';
      coAll.style.visibility = vis ? '' : 'hidden';
      for (const id of ORDER) CO[id].el.style.visibility = vis ? '' : 'hidden';
      if (!vis) return;
      const m = svg.getScreenCTM(); if (!m) return;
      const dr = draw.getBoundingClientRect(), pt = svg.createSVGPoint(), cols = {l:[], r:[]};
      for (const id of ORDER){ const a = ANCH[id]; pt.x = a[0]; pt.y = a[1] + off(id); const q = pt.matrixTransform(m); cols[SIDE[id]].push({id, x:q.x-dr.left, y:q.y-dr.top}); }
      // labels sit a short gap from the building's outline, not at the edges of the drawing area
      const GAP = 28, ex = x => { pt.x = x; pt.y = 0; return pt.matrixTransform(m).x - dr.left; }, bL = ex(ALL[0]), bR = ex(ALL[2]);
      for (const s of ['l','r']){
        const list = cols[s].sort((a,b)=>a.y-b.y), dh = dr.height - 36;
        let last = -Infinity;
        for (const o of list){ const el = CO[o.id].el; o.h = el.offsetHeight || 100; o.bxo = el.querySelector('.n').offsetTop + 9; o.top = Math.max(4, o.y - o.bxo, last + 10); last = o.top + o.h; }
        let lim = dh;
        for (let i = list.length-1; i >= 0; i--){ const o = list[i]; o.top = Math.max(4, Math.min(o.top, lim - o.h)); lim = o.top - 10; }
        for (const o of list){
          const el = CO[o.id].el, bxo = o.bxo, top = o.top;
          el.style.top = top.toFixed(1) + 'px';
          const w = el.offsetWidth; el.style.right = 'auto';
          el.style.left = (s==='l' ? Math.max(0, bL - GAP - w) : Math.min(dr.width - w, bR + GAP)).toFixed(1) + 'px';
          const bx = s==='l' ? el.offsetLeft + el.offsetWidth : el.offsetLeft, by = top + bxo;
          CO[o.id].p.setAttribute('d', `M${bx.toFixed(1)} ${by.toFixed(1)} L${o.x.toFixed(1)} ${by.toFixed(1)} L${o.x.toFixed(1)} ${o.y.toFixed(1)}`);
          CO[o.id].c.setAttribute('cx', o.x.toFixed(1)); CO[o.id].c.setAttribute('cy', o.y.toFixed(1));
        }
      }
    }
    function checkIntro(){
      if (root.hidden) return;
      if (introGoal !== 1){ introGoal = 1; kick(); }
    }
    addEventListener('scroll', checkIntro, { passive:true, signal:ac.signal });
    // soft snap: when scrolling stops between two parts, glide to the nearest one
    let snapT = 0;
    addEventListener('scroll', ()=>{
      if (root.hidden) return;
      clearTimeout(snapT);
      snapT = setTimeout(()=>{
        const r = track.getBoundingClientRect();
        if (r.top > 0 || r.bottom < innerHeight) return;
        const p = progress(), k = Math.round(p);
        if (p > 0 && Math.abs(p - k) > .04) jump(k);
      }, 160);
    }, { passive:true, signal:ac.signal });
  }

  // ---- Award trends ----
  const YEARS = Array.from({length:21},(_,i)=>2006+i);
  const ACATS = DIMS; // the line chart follows the ten dimensions
  const ACOL = DCOL;
  // theme of a winner = the theme its jury citation leans on most (from its top expert dimension)
  const DIM2THEME = [5,4,4,2,3,1,5,0,4,5];
  const THEMEOF = b => DIM2THEME[DIMS.map((d,k)=>[k,b.exp[k]]).sort((p,q)=>q[1]-p[1])[0][0]];
  const SRCS = [{id:'all', label:'All awards'},{id:'sia', label:'SIA', full:'SIA Architectural Design Awards (2021–2026)'},{id:'pda', label:'PDA', full:'President’s Design Award (2006–2025)'}];
  // Real winners from data/awards.json (pipeline/scrape_expert.py). `values` lists the codebook
  // values each write-up or jury citation mentions (keyword matched), in the same order as DIMS.
  const DKEYS = ['aesthetic','functional','place_attachment','social','cultural','environmental','economic','technical','wellbeing','contextual'];
  const WIN = awardsData.map(o => { const dims = (o.values||[]).map(v=>DKEYS.indexOf(v)).filter(k=>k>=0);
    return {...o, dims, themes:dims}; });
  const WINS = (y, src) => WIN.filter(o=>o.y===y && (src==='all' || o.src===src));
  // winners per theme per year, per award: [sia, pda]. A winner counts under every theme its text mentions.
  const CSRC = ['sia','pda'].map(s => ACATS.map((_,c) => YEARS.map(y => WINS(y,s).filter(o=>o.themes.includes(c)).length)));
  const COUNTS = ACATS.map((_,c)=>YEARS.map((_,i)=>CSRC[0][c][i]+CSRC[1][c][i]));
  const SER = src => src==='all' ? COUNTS : CSRC[src==='sia'?0:1];
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  // Eras: names and one-line readings live in data/eras.json (written from the citation text, edit freely).
  const ERAS = erasData.map(e => ({ ...e, years: `${e.a}–${e.b}` })), eraIx = y => ERAS.findIndex(e => y>=e.a && y<=e.b);
  const AW = { on: new Set(ACATS.map((_,i)=>i)), year: 2025, era: ERAS.length-1, wf: null, src:'all', focus:null, hov:null, sel:null, built:false, cur:null, tw:null };
  const YMAX = Math.max(8, ...COUNTS.flat());
  const CH = {L:44, R:976, T:38, B:340};
  const YMX = src => Math.max(4, ...SER(src).flat());
  const cxi = i => CH.L+(CH.R-CH.L)*i/(YEARS.length-1), cyv = v => CH.B-(CH.B-CH.T)*v/(AW.ymax||YMAX), CWD = (CH.R-CH.L)/(YEARS.length-1);
  // Smooth monotone curve through the points (no overshoot below 0 or above a peak), so the lines read as trends.
  const pathOf = arr => { const p = arr.map((v,i)=>[cxi(i),cyv(v)]), n = p.length; if (n<2) return '';
    const dx = [], m = [], t = []; for (let i=0;i<n-1;i++) { dx[i] = p[i+1][0]-p[i][0]; m[i] = (p[i+1][1]-p[i][1])/dx[i]; }
    t[0] = m[0]; t[n-1] = m[n-2]; for (let i=1;i<n-1;i++) t[i] = m[i-1]*m[i] <= 0 ? 0 : (m[i-1]+m[i])/2;
    for (let i=0;i<n-1;i++) { if (m[i]===0) { t[i] = t[i+1] = 0; continue; } const a = t[i]/m[i], b = t[i+1]/m[i], s = a*a+b*b; if (s>9) { const k = 3/Math.sqrt(s); t[i] = k*a*m[i]; t[i+1] = k*b*m[i]; } }
    let d = 'M'+p[0][0].toFixed(1)+','+p[0][1].toFixed(1);
    for (let i=0;i<n-1;i++) d += 'C'+(p[i][0]+dx[i]/3).toFixed(1)+','+(p[i][1]+t[i]*dx[i]/3).toFixed(1)+' '+(p[i+1][0]-dx[i]/3).toFixed(1)+','+(p[i+1][1]-t[i+1]*dx[i]/3).toFixed(1)+' '+p[i+1][0].toFixed(1)+','+p[i+1][1].toFixed(1);
    return d; };
  const areaOf = arr => pathOf(arr)+`L${cxi(arr.length-1).toFixed(1)},${CH.B}L${cxi(0).toFixed(1)},${CH.B}Z`;
  
  function buildChart(){
    const svg = $('lc'); svg.innerHTML = ''; svg.setAttribute('tabindex','0');
    const defs = el('defs',{},svg);
    ACATS.forEach((c,k)=>{ const g = el('linearGradient',{id:'ag'+k,x1:0,y1:0,x2:0,y2:1},defs); el('stop',{offset:0,'stop-color':ACOL[k],'stop-opacity':.30},g); el('stop',{offset:1,'stop-color':ACOL[k],'stop-opacity':0},g); });
    AW.eband = el('rect',{class:'eband',y:CH.T-6,height:CH.B-CH.T+6,rx:10,fill:'#F7F4EC'},svg);
    AW.ymax = YMX(AW.src); AW.grid = el('g',{},svg); drawGrid();
    AW.ylabs = YEARS.map((y,i)=>{ const t = el('text',{x:cxi(i),y:CH.B+24,'text-anchor':'middle','font-size':12,class:'yl','font-family':'Inter Tight, sans-serif'},svg); t.textContent = y; return t; });
    el('text',{x:0,y:12,'font-size':11,fill:'#A9A396','font-family':'Inter Tight, sans-serif'},svg).textContent = 'Winners per year';
    AW.cross = el('line',{class:'cross',x1:0,x2:0,y1:CH.T-6,y2:CH.B,stroke:'#17161A','stroke-dasharray':'3 4'},svg);
    const S0 = SER(AW.src); AW.cur = S0.map(r=>r.slice());
    AW.th = ACATS.map((c,k)=>{
      const g = el('g',{class:'th',style:`--c:${ACOL[k]}`},svg);
      const area = el('path',{class:'ar',d:areaOf(S0[k]),fill:`url(#ag${k})`},g);
      const ln = el('path',{class:'ln',d:pathOf(S0[k]),stroke:ACOL[k]},g);
      const dots = S0[k].map((v,i)=>el('circle',{class:'dt',cx:cxi(i),cy:cyv(v),r:5,fill:'#fff',stroke:ACOL[k],'stroke-width':2},g));
      return {g, area, ln, dots};
    });
    AW.vals = el('g',{class:'vals','pointer-events':'none'},svg);
    // Key under the chart: one chip per dimension (hover or click to highlight it) and a one-line reading of the highlighted one.
    if (AW.leg) AW.leg.remove();   // buildChart reruns when the card resizes (fitChart)
    AW.leg = document.createElement('div'); AW.leg.id = 'awLegend';
    AW.leg.innerHTML = '<span class="awlab">Follow a value</span><div class="chips" role="group" aria-label="Choose a dimension to highlight"></div>';
    svg.before(AW.leg); AW.cap = null;
    AW.chips = ACATS.map((c,k)=>{ const b = document.createElement('button'); b.type = 'button'; b.style.setProperty('--c', ACOL[k]); b.innerHTML = '<i>'+splash(k+3, ACOL[k])+'</i>'+esc(c);
      b.addEventListener('mouseenter',()=>focusTheme(k)); b.addEventListener('mouseleave',()=>focusTheme(null));
      b.addEventListener('click',()=>{ AW.sel = AW.sel===k ? null : k; focusTheme(null); });
      AW.leg.querySelector('.chips').appendChild(b); return b; });
    AW.pulse = el('circle',{class:'pulse',r:5,fill:'none',stroke:'#17161A','stroke-width':1.5,opacity:0},svg);
    const ov =el('rect',{x:CH.L-CWD/2,y:CH.T-6,width:CH.R-CH.L+CWD,height:CH.B-CH.T+40,fill:'transparent',style:'cursor:default'},svg);
    ov.addEventListener('pointermove',onChartMove); ov.addEventListener('pointerleave',onChartLeave);
    if (!AW.tip) { AW.tip = document.createElement('div'); AW.tip.className = 'ltip'; AW.tip.hidden = true; $('lc').parentElement.appendChild(AW.tip); }
    AW.built = true; applyVisibility(); updateYear(true); if (AW.onBuilt) AW.onBuilt();
    AW.eband.style.transition = 'none'; placeEraBand(); AW.eband.getBoundingClientRect(); AW.eband.style.transition = '';
  }
  function placeEraBand(){
    if (!AW.eband) return; const e = ERAS[AW.era], i0 = YEARS.indexOf(e.a), i1 = YEARS.indexOf(e.b);
    const x0 = Math.max(CH.L-14, cxi(i0)-CWD/2), x1 = Math.min(CH.R+14, cxi(i1)+CWD/2);
    AW.eband.setAttribute('x', x0); AW.eband.setAttribute('width', x1-x0); focusTheme();
  }
  // Spider chart: for each of the 10 dimensions, how many of an era's winners have it in their expert write-up.
  // Computed from awards.json `values`, so it needs no extra pipeline output. Other eras can be overlaid to compare.
  const ERC = ['#F05628','#D45A7A','#16735A','#C9971C'];   // one fixed colour per era
  AW.cmp = new Set();
  const eraStat = (e, ix, color) => { const ws = WIN.filter(o=>o.y>=e.a && o.y<=e.b && (AW.src==='all' || o.src===AW.src));
    const has = DKEYS.map(k => ws.filter(o=>(o.values||[]).includes(k)));
    return { ix, e, ws, n: ws.length, color: color || ERC[ix % ERC.length], has, v: has.map(h => ws.length ? Math.round(100*h.length/ws.length) : 0) }; };
  const RG = { W:460, H:420, cx:230, cy:210, R:140, n:DKEYS.length };
  const rpt = (i, v) => { const a = -Math.PI/2 + 2*Math.PI*i/RG.n, r = RG.R*v/100; return [RG.cx + r*Math.cos(a), RG.cy + r*Math.sin(a)]; };
  const BLUE = '#F5C64F', ORA = '#8F887A';
  AW.cmpE = []; AW.cmpY = [];
  const CMC = [ORA, '#C9971C', '#16735A', '#7A4FA0', '#D45A7A', '#8A6D3B', '#4A5568', '#B83280'];   // colours for compared periods (the main one stays orange)
  const yStat = (y, color) => eraStat({a:y, b:y, years:String(y)}, -1, color);
  const trunc = (t, n) => t.length > n ? t.slice(0, n).replace(/\s+\S*$/, '') + '…' : t;
  // Insights about one dimension, computed from the winner pool (eras, co-mentions, award level).
  const isTop = o => /^Design of the Year/.test(o.level || '');
  function dimInsights(cur, foc){
    const name = DIMS[foc], l = cur.has[foc], out = [];
    // 1. trend across eras
    const yrMode = AW.mode==='year';
    const share = st => st.n ? Math.round(100*st.has[foc].length/st.n) : null;
    // one point per era (era view) or per year with winners (year view)
    const tr = (yrMode ? YEARS.map(y => { const st = yStat(y); return { key:y, label:String(y), on:y===AW.year, p:share(st) }; })
                       : ERAS.map((e,i) => ({ key:i, label:e.years, on:i===cur.ix, p:share(eraStat(e, i)) }))).filter(t => t.p !== null);
    if (tr.length > 1) { const a = tr[0], b = tr[tr.length-1], d = b.p - a.p;
      const vc = Math.abs(d) < 6 ? 0 : d > 0 ? 1 : -1; cur.tv = vc; const verdict = vc===0 ? 'Mentioned about as often as before' : vc>0 ? 'Mentioned more over time' : 'Mentioned less over time';
      const W = 440, X0 = 40, X1 = W-40, YB = 84, YT = 30, ym = Math.max(...tr.map(t=>t.p), 10)*1.15;
      const k0 = tr[0].key, k1 = tr[tr.length-1].key, few = tr.length <= 8;   // zoom to the years that have winners (e.g. SIA starts in 2021)
      const xOf = (t,j) => yrMode ? X0 + (X1-X0)*(t.key-k0)/(k1-k0) : X0 + (X1-X0)*j/(tr.length-1);
      const pts = tr.map((t,j) => ({ ...t, x: xOf(t,j), y: YB - (YB-YT)*t.p/ym })),
        line = pts.map((q,j)=>(j?'L':'M')+q.x.toFixed(1)+','+q.y.toFixed(1)).join(''),
        area = line+`L${pts[pts.length-1].x.toFixed(1)},${YB}L${pts[0].x.toFixed(1)},${YB}Z`;
      // year view has many points: label the ends, every 5th year and the selected one, and keep labels from colliding with it
      const cx = (pts.find(q=>q.on)||{}).x, far = q => cx === undefined || Math.abs(q.x - cx) > 30;
      const showX = (q,j) => !yrMode || few || q.on || (far(q) && (q.key%5===1 || j===0 || j===pts.length-1)), showP = (q,j) => !yrMode ? true : (few || q.on || (far(q) && (j===0 || j===pts.length-1)));
      out.push(`<div class="ins"><div class="it">How it has changed</div>
        <svg class="trendsvg" viewBox="0 0 ${W} 118" data-pts="${esc(JSON.stringify(pts.map(q=>[+q.x.toFixed(1),+q.y.toFixed(1),q.label,q.p])))}" role="img" aria-label="${esc(name)}: share of winners by ${yrMode?'year':'era'}, ${tr.map(t=>t.label+' '+t.p+'%').join(', ')}">
          <defs><linearGradient id="trG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F5C64F" stop-opacity=".28"/><stop offset="1" stop-color="#F5C64F" stop-opacity="0"/></linearGradient></defs>
          <line x1="${X0-14}" x2="${X1+14}" y1="${YB}" y2="${YB}" stroke="#E4DFD3"/>
          <path d="${area}" fill="url(#trG)"/>
          <path d="${line}" fill="none" stroke="#C99A1E" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round"/>
          ${pts.map((q,j) => { const on = q.on; return `<circle cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="${on?5:(yrMode&&!few?2.5:3.5)}" fill="${on?'#F5C64F':'#fff'}" stroke="#C99A1E" stroke-width="${yrMode&&!on?1.5:2}"/>
            ${showP(q,j) ? `<text x="${q.x.toFixed(1)}" y="${(q.y-11).toFixed(1)}" text-anchor="middle" font-size="12" font-weight="${on?700:500}" fill="${on?'#191817':'#5F5A50'}" font-family="Inter Tight, sans-serif">${q.p}%</text>` : ''}
            ${showX(q,j) ? `<text x="${q.x.toFixed(1)}" y="106" text-anchor="middle" font-size="10.5" fill="${on?'#191817':'#8C877D'}" font-weight="${on?600:400}" font-family="Inter Tight, sans-serif">${esc(q.label)}</text>` : ''}`; }).join('')}
          ${yrMode ? `<g class="thov" pointer-events="none" opacity="0"><line y1="22" y2="${YB}" stroke="#C99A1E" stroke-opacity=".35" stroke-dasharray="3 3"/><circle r="5" fill="#F5C64F" stroke="#fff" stroke-width="2"/><rect rx="7" height="22" fill="#191817"/><text font-size="11.5" font-weight="600" fill="#fff" text-anchor="middle" font-family="Inter Tight, sans-serif"></text></g>
          <rect class="tov" x="0" y="0" width="${W}" height="118" fill="transparent"/>` : ''}
        </svg></div>`); }
    // 2. what it goes with: values that turn up alongside this one more (or less) often than they do in the other winners
    const oth = cur.ws.filter(o=>!(o.values||[]).includes(DKEYS[foc]));
    if (l.length >= 3 && oth.length >= 3) {
      const sh = (list,k) => list.filter(o=>(o.values||[]).includes(k)).length/list.length;
      const rows = DKEYS.map((k,j) => ({ j, a: Math.round(100*sh(l,k)), b: Math.round(100*sh(oth,k)) })).filter(x=>x.j!==foc).map(x=>({ ...x, d: x.a-x.b })).sort((p,q)=>q.d-p.d);
      const ups = rows.filter(x=>x.d>=8).slice(0,2);
      const row = x => `<li>${splash(x.j+3, DCOL[x.j])}<div><b>${esc(DIMS[x.j])}</b></div></li>`;
      out.push(`<div class="ins"><div class="it">Often paired with</div>` + (ups.length
        ? `<ul class="tw">${ups.map(row).join('')}</ul></div>`
        : `<p>No pairing stands out.</p></div>`)); }
    return out.join('');
  }
  // Insights about a comparison: which dimensions are mentioned more or less in one period than the other.
  function compareInsights(cur, cmp){
    const d = DIMS.map((_,k) => ({ k, a: cur.v[k], b: cmp.v[k], d: cur.v[k]-cmp.v[k] })), TH = 8;
    const up = d.filter(x=>x.d>=TH).sort((p,q)=>q.d-p.d), dn = d.filter(x=>x.d<=-TH).sort((p,q)=>p.d-q.d), same = d.filter(x=>Math.abs(x.d)<TH);
    // One compact table: a column per period (earlier on the left, this period in orange), the value on each row with a thin bar under its number.
    const cols = [[cur,'n'], [cmp,'o']].sort((p,q) => p[0].e.a - q[0].e.a);
    const cell = (st, c, k) => `<div class="cl4 ${c}"><b>${st.v[k]}%</b><span><i style="width:${st.v[k]}%"></i></span></div>`;
    const row = x => `<div class="rw4"><div class="cn">${splash(x.k+3, DCOL[x.k])}<b>${esc(DIMS[x.k])}</b></div>${cols.map(([st,c]) => cell(st, c, x.k)).join('')}</div>`;
    const head4 = `<div class="hd4"><span></span>${cols.map(([st,c]) => `<span class="${c}"><i></i>${esc(st.e.years)}</span>`).join('')}</div>`;
    let capd = false;   // the "what is a %" note shows once, under the first group heading
    const blk = (t, list) => list.length ? `<div class="ins"><div class="it">${t}</div>${capd ? '' : (capd = true, `<p class="cap ckey">Share of winners whose write-up mentions each value.</p>`)}<div class="tb4">${head4}${list.map(row).join('')}</div></div>` : '';
    const big = [...up, ...dn].sort((p,q)=>Math.abs(q.d)-Math.abs(p.d))[0];
    const head = big ? `Biggest change: <b>${esc(DIMS[big.k])}</b> is mentioned in ${big.a}% of ${esc(cur.e.years)} winners, ${big.d>0?'up from':'down from'} ${big.b}% in ${esc(cmp.e.years)}.` : `The two periods look alike: no value changed much.`;
    return (big ? `<div class="chero hx"><span class="eb">Biggest change</span><div class="hn">${splash(big.k+3, DCOL[big.k])}<b>${esc(DIMS[big.k])}</b><em class="hs ${big.d>0?'up':'dn'}">${big.d>0?'▲':'▼'} ${big.b}% → ${big.a}%</em></div><p class="fl">Covers ${esc(WHAT[big.k].split(', ').slice(0,3).join(', ').toLowerCase())}.</p></div>` : `<p class="fl">${head}</p>`)
      + blk('More common in '+esc(cur.e.years), up) + blk('Less common in '+esc(cur.e.years), dn)
      + (same.length ? `<div class="ins"><div class="it">About the same</div><div class="csame">${same.map(x=>`<span>${splash(x.k+3, DCOL[x.k])}${esc(DIMS[x.k])}<em>${x.a}%</em></span>`).join('')}</div></div>` : '')
      + `<small class="cap">Compared across ${cmp.n} winner${cmp.n===1?'':'s'} in ${esc(cmp.e.years)} and ${cur.n} in ${esc(cur.e.years)}.</small>`;
  }
  function radarHTML(e){
    const yr = AW.mode==='year';
    const cur = yr ? yStat(AW.year, BLUE) : eraStat(e, AW.era, BLUE);
    // Any number of other eras (or years) can be overlaid: each has its own fixed colour, and the chips below the title switch them on and off.
    const cmc = i => CMC[i % CMC.length];
    const items = yr ? YEARS.filter(y=>y!==AW.year && WINS(y, AW.src).length).map(y=>[y, String(y), cmc(y-YEARS[0])]) : ERAS.map((x,i)=>[i, x.years, cmc(i)]).filter(([i])=>i!==AW.era);
    const picked = (yr ? AW.cmpY : AW.cmpE) || [];
    const cmps = items.filter(([v])=>picked.includes(v)).map(([v]) => yr ? yStat(v, ORA) : eraStat(ERAS[v], v, ORA)).filter(s=>s.n), cmp = cmps[0];
    AW.rd = { cur, others: cmps };
    const {W,H,cx,cy,R,n} = RG;
    const poly = arr => arr.map((v,i)=>rpt(i,v).map(x=>x.toFixed(1)).join(',')).join(' ');
    const rings = [25,50,75,100].map(v => `<circle cx="${cx}" cy="${cy}" r="${R*v/100}" class="rg"/>`).join('');
    const srt = cur.v.map((v,i)=>[i,v]).sort((p,q)=>q[1]-p[1]), top = srt[0], low = srt[srt.length-1];
    const foc = AW.pin != null ? AW.pin : top[0], cmpOn = cmps.length > 0;
    const pc = i => (!cmpOn && foc===i) ? ' pin' : '';
    const spokes = DKEYS.map((_,i) => { const [x,y] = rpt(i,100); return `<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" class="sp${pc(i)}" data-i="${i}"/>`; }).join('');
    const labs = DIMS.map((d,i) => { const [x,y] = rpt(i,100), a = -Math.PI/2 + 2*Math.PI*i/n, c = Math.cos(a), s = Math.sin(a);
      const anc = Math.abs(c) < .2 ? 'middle' : c > 0 ? 'start' : 'end';
      return `<text x="${(x + c*14).toFixed(1)}" y="${(y + s*14 + 4).toFixed(1)}" text-anchor="${anc}" class="al${pc(i)}" data-i="${i}">${d.includes(' ') ? d.split(' ').map((w,j)=>`<tspan x="${(x + c*14).toFixed(1)}" dy="${j ? 14 : -7}">${esc(w)}</tspan>`).join('') : esc(d)}</text>`; }).join('');
    const layer = (st, top) => `<polygon points="${poly(st.v)}" class="pm" style="--c:${st.color};fill-opacity:${top?.16:cmps.length>3?.04:.08}"/>`
      + (top || cmps.length < 4 ? st.v : []).map((v,i) => { const [x,y] = rpt(i,v); return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${top?5.5:4.5}" class="dm" style="--c:${st.color}"/>`; }).join('');
    const read = cur.n && cmps.length ? '' : cur.n ? `Strongest: <b>${esc(DIMS[top[0]])}</b>. Weakest: <b>${esc(DIMS[low[0]])}</b>.` : `No ${AW.src==='all' ? '' : AW.src.toUpperCase()+' '}winners in ${esc(cur.e.years)}.`;
    // compare picker: one other era or year in the same dropdown. Nothing picked = just this period.
    const pv = picked[0];
    const pick = `<label class="cmp"><select aria-label="Compare with ${yr ? 'a year' : 'an era'}"><option value="">None</option>${items.map(([v,l])=>`<option value="${v}" ${v===pv?'selected':''}>${esc(l)}</option>`).join('')}</select></label>`;
    const sel = `<div class="cmpx"><span class="cl">Compare with</span>${pick}</div>`
     ;
    const key = cmp ? `<div class="rlg2"><span><i class="a"></i>${esc(cur.e.years)}</span><span><i class="b"></i>${esc(cmp.e.years)}</span></div>` : '';
    // below the chart: what the juries said about one dimension (the pinned axis, else the strongest)
    let note = '';
    if (cur.n && cmp && cmp.n) note = compareInsights(cur, cmp);
    else if (cur.n) {
      const l = cur.has[foc], rank = srt.findIndex(x=>x[0]===foc) + 1;
      const di = dimInsights(cur, foc), ord = ['','1st','2nd','3rd'][rank] || rank+'th';
      const tv = cur.tv===1 ? '<b class="up">▲ Rising</b>' : cur.tv===-1 ? '<b class="dn">▼ Fading</b>' : cur.tv===0 ? '<b class="eq">● Steady</b>' : '';
      note = `<div class="k">About ${esc(DIMS[foc])}${AW.pin == null ? '<em class="dtag">Strongest value</em>' : ''}</div><div class="facts"><div><small>Winners</small><b>${l.length} of ${cur.n}</b></div><div><small>Rank</small><b>${ord} of 10</b></div>${tv ? `<div><small>Over time</small>${tv}</div>` : ''}</div>
        <p class="def">Covers ${esc(WHAT[foc].split(', ').slice(0,3).join(', ').toLowerCase())}.</p>`
        + di;
    }
    return `<div class="eradar"><div class="k">Dimension profile</div>${cur.n ? `<p class="rsub">Share of the ${cur.n} winner${cur.n===1?'':'s'} ${yr ? `of ${esc(cur.e.years)}` : `from ${esc(cur.e.years)}`} that mention each value.</p>` : ''}
      ${sel}
      <div class="rwrap"><svg viewBox="0 20 ${W} ${H-40}" role="img" aria-label="Spider chart of ten dimensions for ${esc(cur.e.years)}. ${cur.n ? `Strongest ${DIMS[top[0]]}, weakest ${DIMS[low[0]]}.` : 'No winners.'} Hover an axis for details, click to read more.">
        ${rings}${spokes}${cmps.map(c => layer(c,false)).join('')}${layer(cur,true)}${labs}</svg>
        <div class="rtip" hidden></div></div>
      ${key}
      ${read ? `<p class="rd">${read}${cur.n && !cmps.length ? ' <span>Click any value on the chart to switch.</span>' : ''}</p>` : ''}<div class="rpin">${note}</div></div>`;
  }
  const radarHi = i => document.querySelectorAll('#eraSum .sp,#eraSum .al').forEach(x => x.classList.toggle('on', +x.dataset.i === i));
  // Custom dropdown menus (native <select> menus cannot be styled). The real <select> stays in the page, hidden, as the source of truth.
  function enhanceSelect(sel){
    if (!sel || sel.dataset.cdd) return; sel.dataset.cdd = '1';
    const wrap = document.createElement('span'); wrap.className = 'cdd';
    const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'cdd-btn'; btn.setAttribute('aria-haspopup', 'listbox'); btn.setAttribute('aria-expanded', 'false');
    if (sel.getAttribute('aria-label')) btn.setAttribute('aria-label', sel.getAttribute('aria-label'));
    const lab = document.createElement('span'); lab.className = 'cdd-lab';
    btn.append(lab, Object.assign(document.createElement('i'), { className: 'cdd-chev', innerHTML: '<svg width="12" height="8" viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>' }));
    const menu = document.createElement('div'); menu.className = 'cdd-menu'; menu.setAttribute('role', 'listbox'); menu.hidden = true;
    wrap.append(btn, menu); sel.before(wrap); sel.style.display = 'none';
    const close = () => { menu.hidden = true; wrap.classList.remove('open'); btn.setAttribute('aria-expanded', 'false'); };
    const sync = () => { const o = sel.options[sel.selectedIndex]; lab.textContent = o ? o.textContent : '';
      menu.querySelectorAll('[role=option]').forEach(b => b.setAttribute('aria-selected', b.dataset.v === sel.value)); };
    const build = () => { menu.innerHTML = [...sel.options].map(o => `<button type="button" role="option" data-v="${esc(o.value)}" aria-selected="false"><span>${esc(o.textContent)}</span><svg class="cdd-ck" width="16" height="12" viewBox="0 0 16 12" aria-hidden="true"><path d="M1.5 6.5l4 4 9-9" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>`).join('');
      menu.querySelectorAll('[role=option]').forEach(b => b.addEventListener('click', () => { const v = b.dataset.v; if (sel.value !== v) { sel.value = v; sel.dispatchEvent(new Event('change', { bubbles: true })); } sync(); close(); btn.focus(); })); sync(); };
    // keep the label in step when code sets sel.value
    const vd = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value');
    Object.defineProperty(sel, 'value', { get(){ return vd.get.call(this); }, set(v){ vd.set.call(this, v); sync(); } });
    btn.addEventListener('click', e => { e.stopPropagation(); const open = menu.hidden;
      document.querySelectorAll('.cdd.open').forEach(w => { if (w !== wrap) w.querySelector('.cdd-btn').click(); });
      if (open) { build(); menu.hidden = false; wrap.classList.add('open'); btn.setAttribute('aria-expanded', 'true'); const cur = menu.querySelector('[aria-selected=true]'); if (cur) cur.scrollIntoView({ block: 'nearest' }); } else close(); });
    btn.addEventListener('keydown', e => { if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && menu.hidden) { e.preventDefault(); btn.click(); } });
    menu.addEventListener('keydown', e => { const items = [...menu.querySelectorAll('[role=option]')], i = items.indexOf(document.activeElement);
      if (e.key === 'ArrowDown') { e.preventDefault(); (items[i+1] || items[0]).focus(); } else if (e.key === 'ArrowUp') { e.preventDefault(); (items[i-1] || items[items.length-1]).focus(); } else if (e.key === 'Escape') { close(); btn.focus(); } });
    document.addEventListener('click', e => { if (!wrap.contains(e.target)) close(); });
    build(); sync();
  }
  function bindRadar(){
    const root = document.querySelector('#eraSum .eradar'); if (!root) return;
    const redo = () => { root.outerHTML = radarHTML(ERAS[AW.era]); bindRadar(); if (AW.onBuilt) AW.onBuilt(); dirSync(); };
    const ck = AW.mode==='year' ? 'cmpY' : 'cmpE';
    root.querySelectorAll('.cmp select').forEach(enhanceSelect);
    const ps = root.querySelector('.cmp select'); if (ps) ps.addEventListener('change', e => { AW[ck] = e.target.value === '' ? [] : [+e.target.value]; redo(); });
    root.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => { AW[ck] = b.dataset.v === '' ? [] : [+b.dataset.v]; redo(); }));
    const svg = root.querySelector('.rwrap svg'), tip = root.querySelector('.rtip'), wrap = root.querySelector('.rwrap');
    const axisAt = e => { const p = svg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; const q = p.matrixTransform(svg.getScreenCTM().inverse());
      const dx = q.x-RG.cx, dy = q.y-RG.cy; if (Math.hypot(dx,dy) < 12) return -1;
      let ang = Math.atan2(dy,dx) + Math.PI/2; if (ang < 0) ang += 2*Math.PI;
      return Math.round(ang / (2*Math.PI/RG.n)) % RG.n; };
    // hovering an axis only highlights it on the chart (no popup)
    const show = i => radarHi(i);
    // hover readout on the "Over time" line graph: exact share for the nearest era / year
    root.querySelectorAll('.trendsvg').forEach(tsvg => {
      let pts = []; try { pts = JSON.parse(tsvg.dataset.pts || '[]'); } catch (e) {}
      const g = tsvg.querySelector('.thov'), ov = tsvg.querySelector('.tov'); if (!g || !ov || !pts.length) return;
      const ln = g.querySelector('line'), dot = g.querySelector('circle'), bg = g.querySelector('rect'), tx = g.querySelector('text');
      ov.addEventListener('pointermove', e => { const p = tsvg.createSVGPoint(); p.x = e.clientX; p.y = e.clientY; const q = p.matrixTransform(tsvg.getScreenCTM().inverse());
        const n = pts.reduce((b,t) => Math.abs(t[0]-q.x) < Math.abs(b[0]-q.x) ? t : b, pts[0]);
        tx.textContent = `${n[2]} · ${n[3]}%`; const w = tx.getComputedTextLength() + 16, x = Math.max(w/2, Math.min(440 - w/2, n[0])), y = Math.max(2, n[1] - 36);
        ln.setAttribute('x1', n[0]); ln.setAttribute('x2', n[0]); ln.setAttribute('y1', n[1]);
        dot.setAttribute('cx', n[0]); dot.setAttribute('cy', n[1]);
        bg.setAttribute('x', x - w/2); bg.setAttribute('y', y); bg.setAttribute('width', w);
        tx.setAttribute('x', x); tx.setAttribute('y', y + 15); g.setAttribute('opacity', 1); });
      ov.addEventListener('pointerleave', () => g.setAttribute('opacity', 0));
    });
    const hide = () => { tip.hidden = true; radarHi(-1); };
    svg.addEventListener('pointermove', e => { const i = axisAt(e); i < 0 ? hide() : show(i); });
    svg.addEventListener('pointerleave', hide);
    svg.addEventListener('click', e => { const i = axisAt(e); if (i < 0) return; AW.pin = AW.pin===i ? null : i; redo(); });
  }
  // Era tabs live inside the chart card. In the era view they pick the era; in the year view they jump to that era's latest year.
  function renderEraTabs(){
    const sel = AW.mode==='year' ? eraIx(AW.year) : AW.era;
    $('eraTabs').innerHTML = ERAS.map((e,i)=>`<button type="button" role="tab" aria-selected="${i===sel}" data-e="${i}"><span class="yr"><span>From ${e.a}</span>${i===ERAS.length-1 ? '<span class="now">Now</span>' : ''}</span><span class="nm">${esc(e.name)}</span></button>`).join('');
    $('eraTabs').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{ const i = +b.dataset.e;
      if (AW.mode==='year') { const e = ERAS[i]; let y = e.b; while (y>e.a && !WINS(y, AW.src).length) y--; pickYear(y); } else setEra(i, true); }));
  }
  // Winner count with the SIA / PDA split drawn as a bar, so it reads the same for any era or year.
  function winStat(n, ns, np){
    const seg = (c, v) => v ? `<i class="${c}" style="flex:${v}"></i>` : '', key = (c, v, l, t) => v ? `<span title="${t}"><i class="${c}"></i>${v} ${l}</span>` : '';
    return `<div class="wst"><div class="wn"><b>${n}</b><span>winner${n===1?'':'s'}</span></div><div class="wbar" aria-hidden="true">${seg('s', ns)}${seg('p', np)}</div>`
      + `<div class="wlg">${key('s', ns, 'SIA', 'SIA Architectural Design Awards')}${key('p', np, 'PDA', 'President’s Design Award')}</div></div>`;
  }
  function renderEras(){
    renderEraTabs();
    const e = ERAS[AW.era], ws = WIN.filter(o=>o.y>=e.a && o.y<=e.b && (AW.src==='all' || o.src===AW.src)), ns = ws.filter(o=>o.src==='sia').length, np = ws.length-ns;
    $('eraSum').innerHTML = `<div class="tx"><div class="k">${esc(e.years)}</div>
      <h3>${esc(e.name)}</h3><p class="ln">${esc(e.line)}</p>
      ${winStat(ws.length, ns, np)}</div>
      ${radarHTML(e)}
      `;
    const oth = e===ERAS[ERAS.length-1] ? `${ERAS[0].a}–${e.a-1}` : e===ERAS[0] ? `${e.b+1}–${ERAS[ERAS.length-1].b}` : 'Other eras';
    // Plain-language version: "1 in 4", and a row of 20 squares per period (each square = 5% of winners) instead of percentages.
    const inN = p => p>=78 ? '4 in 5' : p>=60 ? '2 in 3' : `1 in ${Math.max(2, Math.round(100/Math.max(p,1)))}`, sq = p => Math.max(Math.round(p/5), p>0 ? 1 : 0);
    const prevT = s => s.other < 5 ? `Before that it was rare: just ${s.on} ${s.on===1?'winner':'winners'} in ${esc(oth)}.` : s.pct===s.other ? `About the same in ${esc(oth)}.` : `In ${esc(oth)} it was about ${inN(s.other)}.`;
    // Purpose of this block: explain WHY the era has the name it has. A heading names the era, each card is one piece of evidence:
    // the claim in plain words, how this era compares with the others (two simple bars), what it means, and buildings that show it.
    const mx = s => Math.max(s.pct, s.other) * 1.15;
    const bar = (cls, yrs, p) => `<div class="r ${cls}"><em>${esc(yrs)}</em><span class="tr"><i style="width:${(p/mx_)*100}%"></i></span><b>${inN(p)}</b></div>`;
    let mx_ = 1;
    // Two circles whose AREA matches how common the thing is: the earlier years (grey) and this era (orange), plus a plain "N times as common" line.
    // Split a stat label into WHO it counts ("winners" or "write-ups") and WHAT they do, so the big number always reads "1 in 4 winners ...".
    const parse = l => { const m = l.match(/^of\s+(winners|citations|write-ups)\s+(.*)$/i); return m ? [m[1].toLowerCase()==='winners' ? 'winners' : 'write-ups', m[2]] : ['write-ups', l]; };
    const circles = (s, e, oth) => { const top = Math.max(s.pct, s.other, 1), D = 92, d = p => Math.max(14, Math.round(D*Math.sqrt(p/top))), r = s.other > 0 ? s.pct/s.other : 0, o = oth==='Other eras' ? 'other eras' : oth;
      const dir = s.other <= 0 ? `<b class="up">▲ New</b>, not seen in ${esc(o)}` : r >= 1.15 ? `<b class="up">▲ Up</b> from ${inN(s.other)} (${esc(o)})` : r <= 0.87 ? `<b class="dn">▼ Down</b> from ${inN(s.other)} (${esc(o)})` : `<b class="eq">● Steady</b> at ${inN(s.other)} (${esc(o)})`;
      return `<div class="cmpb cir" role="img" aria-label="${s.n} of ${s.of} in ${esc(e.years)}, ${s.on} of ${s.oof} in ${esc(oth)}"><p>${dir}</p></div>`; };
    $('eraStats').innerHTML = `<div class="why"><h2>What makes this the ${esc(e.name)} era</h2><div class="sub">Two trends among the winners that give this era its name.</div></div>
      <div class="sts">${e.stats.map((s,n)=>{ mx_ = mx(s); const p = parse(s.label); return `<div class="st sx"><div class="hd"><i>${n+1}</i><b>${inN(s.pct)}</b><em class="unit">${p[0]}</em><small class="ct">(${s.n} of ${s.of})</small><span>${esc(p[1])}</span></div>
        ${circles(s, e, oth)}
        <p class="nt"><em>What it means</em>${esc(s.note)}</p>
        <div class="eg"><em>See it in</em>${s.eg.map(n=>`<span>${esc(n)}</span>`).join('')}</div></div>`; }).join('')}</div>
`;
    bindRadar(); placeEraBand(); if (AW.onBuilt) AW.onBuilt(); dirSync();
  }
  // Choosing an era tab also opens a year inside it (its latest year with winners).
  function setEra(i, jump){
    AW.era = i; renderEras();
    if (jump && eraIx(AW.year)!==i) { const e = ERAS[i]; let y = e.b; while (y>e.a && !WINS(y, AW.src).length) y--; pickYear(y); }
  }
  function drawGrid(){
    const g = AW.grid; g.innerHTML = ''; const top = Math.round(AW.ymax), step = top <= 4 ? 1 : top <= 10 ? 2 : 5;
    for (let v=0; v<=top; v+=step) { el('line',{x1:CH.L,x2:CH.R,y1:cyv(v),y2:cyv(v),stroke:'#ECE7DE'},g);
      const t = el('text',{x:CH.L-12,y:cyv(v)+4,'text-anchor':'end','font-size':11,fill:'#A9A396','font-family':'Inter Tight, sans-serif'},g); t.textContent = v; }
  }
  function chartAt(e){ const svg = $('lc'), pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; const p = pt.matrixTransform(svg.getScreenCTM().inverse());
    return { i: Math.max(0, Math.min(YEARS.length-1, Math.round((p.x-CH.L)/CWD))), y: p.y }; }
  function onChartMove(e){
    const {i, y} = chartAt(e);
    AW.cross.setAttribute('x1', cxi(i)); AW.cross.setAttribute('x2', cxi(i)); AW.cross.classList.add('on');
    let best = null, bd = Infinity;
    AW.on.forEach(k=>{ const d = Math.abs(cyv(AW.cur[k][i]) - y); if (d < bd) { bd = d; best = k; } });
    showTip(i, best);   // lines are only highlighted from the legend, so the chart just reads out the nearest line
  }
  function onChartLeave(){ AW.cross.classList.remove('on'); focusTheme(null); if (AW.tip) AW.tip.hidden = true; }
  // Extra context for the tooltip: where this value ranks among the themes that year, and how the year compares with its long-run average.
  function ins(y, k, pct){
    const wy = WINS(y, AW.src), cnt = c => wy.filter(o=>o.dims.includes(c)).length, rank = 1 + ACATS.filter((_,c)=>cnt(c)>cnt(k)).length;
    const all = WIN.filter(o=>AW.src==='all' || o.src===AW.src), avg = all.length ? Math.round(100*all.filter(o=>o.dims.includes(k)).length/all.length) : 0, d = pct-avg;
    const nth = n => n + (['th','st','nd','rd'][(n%100>10 && n%100<14) ? 0 : (n%10<4 ? n%10 : 0)]);
    const top = rank===1 ? '<b>Most-mentioned</b> theme that year' : `Ranks <b>${nth(rank)}</b> of ${ACATS.length} themes that year`;
    const vs = Math.abs(d)<3 ? `in line with its ${avg}% average` : d>0 ? `above its ${avg}% average` : `below its ${avg}% average`;
    return `<div class="ft ins">${top}, ${vs}</div>`;
  }
  function showTip(i, near){
    // Short on purpose: the year, the value you are following, and how many of that year's winners mention it.
    const y = YEARS[i], total = WINS(y, AW.src).length, k = AW.lead != null ? AW.lead : (near != null ? near : 0);
    let body;
    if (!total) body = `<div class="ft">${AW.src==='sia' ? 'SIA project pages start in 2021' : 'No award held this year'}</div>`;
    else { // the chart already shows the count, so the tooltip adds what it can't: the share of that year's winners, and the change from the year before
      const share = ws => ws.length ? Math.round(100*ws.filter(o=>o.dims.includes(k)).length/ws.length) : 0, pct = share(WINS(y, AW.src));
      let pi = i-1; while (pi>=0 && !WINS(YEARS[pi], AW.src).length) pi--;
      let chg = ''; if (pi>=0) { const pp = share(WINS(YEARS[pi], AW.src)), d = pct-pp, py = YEARS[pi];
        chg = d>=3 ? `<div class="ft up">▲ up from ${pp}% in ${py}</div>` : d<=-3 ? `<div class="ft dn">▼ down from ${pp}% in ${py}</div>` : `<div class="ft">Steady (${pp}% in ${py})</div>`; }
      body = `<div class="v" style="--c:${ACOL[k]}"><i></i>${esc(ACATS[k])}</div><div class="n"><b>${pct}%</b> of that year’s ${total} winner${total===1?'':'s'} mention${total===1?'s':''} it</div>` + chg + ins(y, k, pct); }
    AW.tip.innerHTML = `<div class="y">${y}</div>` + body;
    AW.tip.hidden = false;
    const svg = $('lc'), sr = svg.getBoundingClientRect(), pr = svg.parentElement.getBoundingClientRect(), sc = sr.width/1000;
    let x = sr.left - pr.left + cxi(i)*sc + 18; if (x + AW.tip.offsetWidth > pr.width - 8) x = sr.left - pr.left + cxi(i)*sc - AW.tip.offsetWidth - 18;
    AW.tip.style.left = x + 'px'; AW.tip.style.top = (sr.top - pr.top + 24*sc) + 'px';
  }
  function focusTheme(h){
    if (h !== undefined) AW.hov = h;
    const k = AW.hov != null ? AW.hov : (AW.sel != null ? AW.sel : null);
    AW.focus = k;
    // Nothing is highlighted by default: only the legend value you hover over (or click) stands out.
    const lead = k !== null ? k : null; AW.lead = lead;
    (AW.th||[]).forEach((t,i)=>{ t.g.classList.toggle('dim', lead!==null && lead!==i); t.g.classList.toggle('hi', lead===i); });
    drawVals(); drawLegend();
  }
  function eraTop(){ const e = ERAS[AW.era] || ERAS[ERAS.length-1], S = SER(AW.src); let best = 0, bv = -1;
    ACATS.forEach((_,c)=>{ const s = YEARS.reduce((a,y,i)=>a+(y>=e.a && y<=e.b ? S[c][i] : 0), 0); if (s > bv) { bv = s; best = c; } }); return best; }
  // The count for every year on the highlighted line, as pills in the same style as the bar chart (the highest one filled).
  function drawVals(){ if (!AW.vals || !AW.cur) return; if (AW.lead == null) { AW.vals.innerHTML = ''; return; } const g = AW.vals, k = AW.lead, a = AW.cur[k]; g.innerHTML = '';
    const top = a.indexOf(Math.max(...a)), hasTop = Math.max(...a) > 0;
    a.forEach((v,i)=>{ const r = Math.round(v), x = cxi(i), y = cyv(v), pw = 14+String(r).length*8, isTop = hasTop && i===top;
      el('rect',{x:x-pw/2,y:y-32,width:pw,height:22,rx:11,fill:isTop?ACOL[k]:'#fff',stroke:ACOL[k],'stroke-width':1.5},g);
      const t = el('text',{x:x,y:y-16.5,'text-anchor':'middle','font-size':13,'font-weight':600,fill:isTop?'#fff':'#191817','font-family':'Inter Tight, sans-serif'},g); t.textContent = r; }); }
  function drawLegend(){ if (!AW.leg) return; if (AW.lead == null) { AW.chips.forEach((c,i)=>{ c.classList.remove('on'); c.setAttribute('aria-pressed', AW.sel===i); }); return; } const k = AW.lead, a = SER(AW.src)[k], sum = a.reduce((p,v)=>p+v,0), pk = Math.max(...a), total = WIN.filter(o=>AW.src==='all' || o.src===AW.src).length;
    AW.chips.forEach((c,i)=>{ c.classList.toggle('on', i===k); c.setAttribute('aria-pressed', AW.sel===i); }); }
  function applyVisibility(){
    focusTheme();
  }
  function updateYear(){}
  function placeDots(){ AW.th.forEach((t,k)=>{ t.ln.setAttribute('d', pathOf(AW.cur[k])); t.area.setAttribute('d', areaOf(AW.cur[k])); t.dots.forEach((d,i)=>d.setAttribute('cy', cyv(AW.cur[k][i]))); }); drawVals(); drawLegend(); }
  function morphTo(src){
    const from = AW.cur.map(r=>r.slice()), to = SER(src), m0 = AW.ymax, m1 = YMX(src);
    cancelAnimationFrame(AW.tw);
    if (RM) { AW.cur = to.map(r=>r.slice()); AW.ymax = m1; drawGrid(); placeDots(); return; }
    const t0 = performance.now(), D = 700, ease = t => t<.5 ? 4*t*t*t : 1-Math.pow(-2*t+2,3)/2;
    const step = now => { const t = Math.min(1,(now-t0)/D), e = ease(t);
      AW.cur = from.map((r,k)=>r.map((v,i)=>v + (to[k][i]-v)*e)); AW.ymax = m0 + (m1-m0)*e; drawGrid(); placeDots();
      if (t<1) AW.tw = requestAnimationFrame(step); };
    AW.tw = requestAnimationFrame(step);
  }
  function animateIn(){
    if (RM) return;
    // Intro: the lines simply draw in. No stagger, fills or dot fades.
    AW.th.forEach(t=>{
      const len = Math.ceil(t.ln.getTotalLength());
      t.ln.style.strokeDasharray = len;
      t.ln.animate([{strokeDashoffset:len},{strokeDashoffset:0}],{duration:900,easing:'ease-out'}).onfinish = () => t.ln.style.strokeDasharray = '';
    });
  }
  function drawLines(){ if (!AW.built) buildChart(); else updateYear(true); animateIn(); }
  function setSource(src){
    if (src===AW.src) return; AW.src = src;
    $('srcSel').value = src;
    if (AW.built) morphTo(src);
    pickYear(AW.year);
    if (AW.mode==='era') renderEras();
  }
  function pulseYear(){}
  // Short names keep the dropdown the same width for every choice (the full names are in the title attribute).
  $('srcSel').innerHTML = SRCS.map(x=>`<option value="${x.id}" title="${esc(x.full || x.label)}">${esc(x.id==='all' ? x.label : x.label+' awards')}</option>`).join('');
  $('srcSel').value = AW.src;
  $('srcSel').addEventListener('change',()=>setSource($('srcSel').value));
  // ---- By era / By year ----
  AW.mode = 'era'; AW.pin = null;
  function barTip(){ let t = document.getElementById('barTip'); if (!t) { t = document.createElement('div'); t.id = 'barTip'; t.hidden = true; document.body.appendChild(t); } return t; }
  let BCB = 340;   // bottom of the bar chart's plot area; grows to fit the card (see fitChart)
  function renderBars(){ barTip().hidden = true;
    const svg = $('bc'), y = AW.year, ws = WINS(y, AW.src), cnt = DIMS.map((_,k)=>ws.filter(o=>o.dims.includes(k)).length);
    const max = YMX(AW.src), L = 44, R = 976, T = 36, B = BCB, slot = (R-L)/DIMS.length, bw = slot*.6, step = max <= 4 ? 1 : max <= 10 ? 2 : 5;
    svg.innerHTML = '';   // max is the same for every year, so bars can be compared across years
    for (let v=0; v<=max; v+=step) { const yy = B-(B-T)*v/max; el('line',{x1:L,x2:R,y1:yy,y2:yy,stroke:'#ECE7DE'},svg);
      const t = el('text',{x:L-12,y:yy+5,'text-anchor':'end','font-size':16,fill:'#A9A396','font-family':'Inter Tight, sans-serif'},svg); t.textContent = v; }
    // Square bars outlined in each dimension's colour with a tinted fill; the leading dimension has a stronger tint and a bold count.
    const lead = cnt.indexOf(Math.max(...cnt)), hasLead = Math.max(...cnt) > 0;
    svg.classList.toggle('hasLead', hasLead);
    DIMS.forEach((d,i) => {
      const x = L + slot*i + (slot-bw)/2, h = (B-T)*cnt[i]/max, g = el('g',{class:'bar'+(hasLead && i===lead ? ' top' : ''),tabindex:0},svg);
      el('rect',{class:'trk',x:L+slot*i+2, y:T, width:slot-4, height:B-T, fill:'transparent'},g);
      const r = el('rect',{x:x+.75, y:B-h+.75, width:bw-1.5, height:Math.max(h-1.5,0), fill:DCOL[i], 'fill-opacity':hasLead && i===lead ? .5 : .22, stroke:DCOL[i], 'stroke-width':1.5, rx:Math.min(4,h/2)},g);   // outline with a tinted fill, slightly rounded
      const hit = el('rect',{x:L+slot*i, y:T, width:slot, height:B-T, fill:'transparent'},g);
      const isTop = hasLead && i===lead;
      const v = el('text',{x:x+bw/2,y:B-h-9,'text-anchor':'middle','font-size':19,'font-weight':isTop?700:500,fill:'#191817','font-family':'Inter Tight, sans-serif'},g); v.textContent = cnt[i];
      const lb = el('text',{x:x+bw/2,y:B+24,'text-anchor':'middle','font-size':14.5,fill:'#5F5A50','font-family':'Inter Tight, sans-serif'},svg);
      if (d.includes(' ')) d.split(' ').forEach((w,j)=>{ const ts = el('tspan',{x:x+bw/2,dy:j?17:0},lb); ts.textContent = w; }); else lb.textContent = d;
      const tipHTML = () => { const mine = ws.filter(o=>o.dims.includes(i)), pct = ws.length ? Math.round(100*mine.length/ws.length) : 0;
        if (!ws.length) return `<div class="tt-h"><i style="background:${DCOL[i]}"></i>${esc(d)}</div><div class="tt-n">No winners this year</div>`;
        // extra context the bars do not show: rank among the values that year, and the change from the previous year with winners
        const rank = 1 + cnt.filter(c => c > cnt[i]).length, yi = YEARS.indexOf(y); let pi = yi-1; while (pi>=0 && !WINS(YEARS[pi], AW.src).length) pi--;
        let chg = ''; if (pi>=0) { const pw = WINS(YEARS[pi], AW.src), pp = Math.round(100*pw.filter(o=>o.dims.includes(i)).length/pw.length), dd = pct-pp;
          chg = dd>=3 ? `<div class="tt-c up">▲ up from ${pp}% in ${YEARS[pi]}</div>` : dd<=-3 ? `<div class="tt-c dn">▼ down from ${pp}% in ${YEARS[pi]}</div>` : `<div class="tt-c">Steady (${pp}% in ${YEARS[pi]})</div>`; }
        return `<div class="tt-h"><i style="background:${DCOL[i]}"></i>${esc(d)}</div><div class="tt-n"><b>${pct}%</b> of that year’s ${ws.length} winner${ws.length===1?'':'s'} mention${ws.length===1?'s':''} it</div>${chg}<div class="tt-c">${rank===1 ? 'Most mentioned value that year' : `Ranked #${rank} of ${DIMS.length} values that year`}</div>`; };
      const tip = barTip();
      g.addEventListener('mouseenter',e=>{ radarHi(i); tip.innerHTML = tipHTML(); tip.hidden = false; });
      g.addEventListener('mousemove',e=>{ const w = tip.offsetWidth; tip.style.left = Math.min(e.clientX+16, innerWidth-w-8)+'px'; tip.style.top = (e.clientY+16)+'px'; });
      g.addEventListener('mouseleave',()=>{ radarHi(-1); tip.hidden = true; });
    });
    el('line',{x1:L,x2:R,y1:B,y2:B,stroke:'#191817','stroke-width':1},svg);   // baseline
    if (!ws.length) { const t = el('text',{x:(L+R)/2,y:180,'text-anchor':'middle','font-size':15,fill:'#8C877D','font-family':'Inter Tight, sans-serif'},svg);
      t.textContent = AW.src==='sia' && y<2021 ? 'SIA project pages start in 2021' : 'No winners for this year'; }
  }
  // Year buttons for the chosen era (replaces the Year dropdown in the By year view).
  function renderYearChips(){
    let box = document.getElementById('yearChips');
    if (!box) { box = document.createElement('div'); box.id = 'yearChips'; box.setAttribute('role','group'); box.setAttribute('aria-label','Year'); $('eraTabs').after(box); }
    const e = ERAS[Math.max(0, eraIx(AW.year))], ys = YEARS.filter(y => y>=e.a && y<=e.b);
    box.innerHTML = '<span class="awlab">Year</span>' + ys.map(y => { const n = WINS(y, AW.src).length;
      return `<button type="button" data-y="${y}" aria-pressed="${y===AW.year}" class="${n ? '' : 'none'}" title="${n ? n+' winner'+(n===1?'':'s') : 'No winners this year'}"><i></i><b>${y}</b><small>${n ? n+' winner'+(n===1?'':'s') : 'No winners'}</small></button>`; }).join('');
    box.querySelectorAll('button').forEach(b => b.addEventListener('click', () => pickYear(+b.dataset.y)));
    box.style.setProperty('--n', ys.length); box.hidden = false;
  }
  function renderYear(){
    const y = AW.year, ws = WINS(y, AW.src), ei = eraIx(y), e = ERAS[ei>=0?ei:0], ns = ws.filter(o=>o.src==='sia').length, np = ws.length-ns;
    renderEraTabs(); $('yearSel').value = y; renderYearChips();
    $('mH').textContent = `What was valued in ${y}`;
    $('mSub').textContent = 'Each bar is one value: how many award winners that year mention it.';
    $('eraSum').innerHTML = `<div class="tx"><div class="k">${esc(e.name)}</div><h3>${y}</h3>
      ${winStat(ws.length, ns, np)}</div>${radarHTML(e)}`;
    bindRadar(); renderBars(); if (AW.onBuilt) AW.onBuilt();
    // year view: the values ranking sits under the bar chart (it no longer repeats at the bottom of the page)
    // Year insights: a few plain-language takeaways that explain the bar chart (who leads, what moved, what is missing).
    let pi = YEARS.indexOf(y)-1; while (pi>=0 && !WINS(YEARS[pi], AW.src).length) pi--;
    const pw = pi>=0 ? WINS(YEARS[pi], AW.src) : [], n = ws.length, shr = (l,k) => l.length ? l.filter(o=>o.dims.includes(k)).length/l.length : 0;
    const cols = DIMS.map((d,k)=>({k, c: ws.filter(o=>o.dims.includes(k)).length, ch: pw.length ? shr(ws,k)-shr(pw,k) : 0}));
    const names = a => a.map(c=>esc(DIMS[c.k])).join(' · '), pc = v => Math.round(v*100);
    const top = Math.max(...cols.map(c=>c.c)), low = Math.min(...cols.map(c=>c.c));
    const lead = cols.filter(c=>c.c===top), least = cols.filter(c=>c.c===low);
    const up = cols.slice().sort((a,b)=>b.ch-a.ch)[0], dn = cols.slice().sort((a,b)=>a.ch-b.ch)[0];
    // Plain words instead of percentages: "most winners", "some winners". Each card shows one dot per winner (filled = mentions the value).
    const say = s => s>=.9 ? 'nearly every winner' : s>=.65 ? 'most winners' : s>=.45 ? 'about half the winners' : s>=.2 ? 'some winners' : s>0 ? 'only a few winners' : 'no winners';
    const cap1 = t => t.charAt(0).toUpperCase() + t.slice(1);
    const dots = k => { const m = ws.filter(o=>o.dims.includes(k)).length, tot = Math.min(n, 30), on = n>30 ? Math.round(m/n*30) : m;
      return `<div class="dots" aria-hidden="true">${Array.from({length:tot},(_,i)=>`<i${i<on?' class="f"':''}></i>`).join('')}</div><div class="cap">${m} of the ${n} winner${n===1?'':'s'} mention${m===1?'s':''} it</div>`; };
    const seen = k => { const w = ws.filter(o=>o.dims.includes(k)).sort((a,b)=>b.dims.length-a.dims.length).slice(0,3); return w.length ? `<div class="eg"><em>Seen in</em>${w.map(o=>`<span>${esc(o.name)}</span>`).join('')}</div>` : ''; };
    const what = k => WHAT[k].split(', ').slice(0,3).join(', ').toLowerCase();
    const eg = k => ws.filter(o=>o.dims.includes(k)).sort((a,b)=>b.dims.length-a.dims.length).slice(0,2).map(o=>esc(o.name)).join(', ');
    // "In context": how this year compares with the other years on record (computed, not guessed).
    const ys = YEARS.filter(yy => yy < y && WINS(yy, AW.src).length), cnt = (yy,k) => WINS(yy, AW.src).filter(o=>o.dims.includes(k)).length;
    const edge = (yy, k, hi) => { const v = DIMS.map((_,j)=>cnt(yy,j)), t = hi ? Math.max(...v) : Math.min(...v); return v[k]===t; };
    const run = (k, hi) => { let r = 0; for (let i = ys.length-1; i>=0 && edge(ys[i], k, hi); i--) r++; return r; };
    const lastEdge = (k, hi) => { for (let i = ys.length-1; i>=0; i--) if (edge(ys[i], k, hi)) return ys[i]; return null; };
    const since = (k, hi) => { const s0 = shr(ws,k); for (let i = ys.length-1; i>=0; i--) { const s1 = shr(WINS(ys[i], AW.src), k); if (hi ? s1>=s0 : s1<=s0) return ys[i]; } return null; };
    const ctx = (label, k) => {
      if (!ys.length) return 'No earlier year to compare with.';
      if (/Talked/.test(label) || /Hardly/.test(label)) { const hi = /Talked/.test(label), r = run(k, hi), l = lastEdge(k, hi), top = hi ? 'Top value' : 'Least mentioned', on = hi ? 'on top' : 'at the bottom';
        return r>=2 ? `${top} for ${r+1} years running.` : r===1 ? `Also ${hi ? 'top' : 'least mentioned'} in ${ys[ys.length-1]}.` : l ? `Last ${on} in ${l}.` : `First time ${on}.`; }
      const hi = /Gaining/.test(label), sy = since(k, hi);
      return sy ? `${hi ? 'Highest' : 'Lowest'} share since ${sy}.` : `${hi ? 'Highest' : 'Lowest'} share of any year on record.`; };
    const egs = k => ws.filter(o=>o.dims.includes(k)).sort((a,b)=>b.dims.length-a.dims.length).slice(0,3).map(o=>`<span>${esc(o.name)}</span>`).join('');
    // What each value is about, in plain words, and the specific things year write-ups say under it (matched on the same word stems the tagger uses).
    const DEF = ['how a building looks and is recognised','how well a building works for the people using it','belonging and a sense of place','bringing people together','heritage and local identity','greenery and climate response','long-term value and local activity','construction and craft','comfort, health and safety','how a building relates to its site and neighbours'];
    const SPEC = [
      [['form and facade',/(facade|façade|form|massing|composition|proportion|sculpt)/],['beauty and elegance',/(beaut|elegan|refined|poetic|handsome|delight)/],['striking, iconic looks',/(striking|iconic|visual|expression|minimalis)/]],
      [['layout and circulation',/(layout|circulation|planning|wayfinding)/],['accessibility',/(accessib|barrier-free|usab)/],['flexibility',/(flexib|adaptab)/],['efficiency',/(efficien|practical|functional)/]],
      [['identity and character',/(identity|character|sense of place)/],['memory and nostalgia',/(memor|nostalg|beloved|cherish|legacy)/],['belonging and warmth',/(belong|familiar|homely|intimate|emotional|soul)/]],
      [['community',/(communit|communal|kampung)/],['gathering and interaction',/(gather|interact|shared|togetherness|bonding)/],['public space',/(public space|public realm|civic)/],['residents and neighbours',/(resident|neighbo|multi-generation|inclusiv)/]],
      [['heritage and history',/(heritage|histor|colonial|the past|monument)/],['conservation and restoration',/(conserv|restor|adaptive re)/],['tradition and culture',/(cultur|tradition|vernacular|shophouse)/]],
      [['greenery and landscape',/(green|landscap|garden|planting|nature|biophil|biodivers)/],['sustainability and energy',/(sustainab|energy|carbon|solar|rainwater|environmental)/],['ventilation and climate',/(ventilat|passive|climat|tropical)/]],
      [['cost and affordability',/(cost|budget|afford)/],['commercial and retail activity',/(commercial|retail|business|market)/],['tourism and investment',/(touris|investment|revenue|viab|economic|productivity|maintenance)/]],
      [['craft and detailing',/(craft|detail|precision|rigo)/],['construction and structure',/(construction|structur|engineer|modular|fabricat)/],['innovation',/(innovat|inventive|technolog|execut)/]],
      [['comfort and wellbeing',/(comfort|well-?being|wellness|health)/],['daylight and calm',/(daylight|natural light|calm|seren|tranquil|peaceful)/],['privacy and retreat',/(privacy|respite|sanctuary|retreat|restorative|healing|safe)/]],
      [['surroundings and neighbourhood',/(surrounding|neighbourhood|adjacent|precinct|streetscape|urban fabric)/],['site and setting',/(context|site|setting|terrain|topograph)/],['blending in with the city',/(integrat|blends|respectful|sensitiv|skyline|respon)/]]
    ];
    const often = (k, c) => { const w = ws.filter(o=>o.dims.includes(k)), r = SPEC[k].map(([l,rx])=>[l, w.filter(o=>rx.test((o.cite||'').toLowerCase())).length]).filter(x=>x[1]>0).sort((p,q)=>q[1]-p[1]).slice(0,c||2).map(x=>x[0]);
      return r.length ? r.join(' and ') : SPEC[k][0][0]; };
    const lst = a => a.length>1 ? a.slice(0,-1).join(', ') + ' and ' + a[a.length-1] : a[0];
    const why = (label, k, m, ks) => { const py = pw.length ? YEARS[pi] : null, p = DEF[k];
      if (ks.length>3) return /Talked/.test(label) ? `${ks.length} ideas came up equally often in ${y}, so none clearly led.` : `${m ? 'Few' : 'No'} write-ups were about any of these ${ks.length} ideas, so juries rarely drew on them in ${y}.`;
      if (ks.length>1) { const ps = lst(ks.map(j=>DEF[j])), more = '';
        return /Talked/.test(label) ? `These ideas came up equally often in ${y}: ${ps}${more}. None clearly led.`
          : `${m ? 'Few' : 'No'} write-ups were about these ideas: ${ps}${more}. Juries rarely drew on any of them in ${y}.`; }
      return /Talked/.test(label) ? `Juries wrote about ${p} more than anything else, so it was the idea that came up most in ${y}.`
        : /Gaining/.test(label) ? `More ${y} write-ups than ${py} ones were about ${p}, so this idea is gaining ground.`
        : /Losing/.test(label) ? `Fewer ${y} write-ups than ${py} ones were about ${p}, so this idea is fading from the conversation.`
        : `${m ? 'Few' : 'No'} write-ups were about ${p}, so juries rarely drew on this idea in ${y}.`; };
    // Same second line on every card: how the share moved since the previous year with winners.
    const trend = k => { if (!pw.length) return 'No earlier year to compare'; const a = shr(ws,k), b = shr(pw,k), d = a-b;
      return d>.05 ? `<b class="up">▲ Up</b> from ${pc(b)}% in ${YEARS[pi]}` : d<-.05 ? `<b class="dn">▼ Down</b> from ${pc(b)}% in ${YEARS[pi]}` : `<b class="eq">● Steady</b> at ${pc(b)}% in ${YEARS[pi]}`; };
    const card = (label, ks, head) => { const k = ks[0], multi = ks.length>1, hi = /Talked/.test(label), m = ws.filter(o=>o.dims.includes(k)).length;
      const cnt = `${m} of ${n} winner${n===1?'':'s'}${multi ? ' each' : ''}`, tr = multi ? `Tied for ${hi ? 'the top spot' : 'the bottom spot'}` : trend(k),
        cv = multi ? `${ks.length} values share the ${hi ? 'top' : 'bottom'} spot.` : ctx(label,k), qx = often(k);
      return `<div class="ins${multi ? ' mc' : ''}"${multi ? ` data-vs="${encodeURIComponent(JSON.stringify(ks.map(j=>({n:DIMS[j], c:DCOL[j], sp:splash(j+3, DCOL[j]), q:often(j)}))))}"` : ''} style="--c:${DCOL[k]};--c1:${DCOL[ks[1]??k]};--c2:${DCOL[ks[2]??ks[1]??k]}"><small>${label}</small><strong>${multi ? `<span class="mv">${splash(k+3, DCOL[k])}<span>${esc(DIMS[k])}</span></span>` : `${splash(k+3, DCOL[k])}<span>${head}</span>`}</strong><div class="mt"><span class="ct">${cnt}</span><span class="chg">${tr}</span></div><p class="cv">${cv}</p><div class="ac"><span class="qx"><i>Most often about</i> ${esc(qx)}</span><em>What it suggests</em>${why(label,k,m,ks)}</div>${multi ? `<div class="vsw" role="group" aria-label="Tied values">${ks.map((j,i)=>`<button type="button" data-i="${i}" class="${i ? '' : 'on'}" title="${esc(DIMS[j])}" aria-label="Show ${esc(DIMS[j])}"><i style="background:${DCOL[j]}"></i></button>`).join('')}</div>` : ''}</div>`; };
        const chg = (k, w) => `<b class="${w==='More'?'up':'dn'}">${w==='More'?'▲ Up':'▼ Down'}</b> from ${pc(shr(pw,k))}% in ${YEARS[pi]}`;
    const tie = a => names(a.slice(0,3)) + (a.length>3 ? ` +${a.length-3}` : '');
    const cardList = n ? [
      card('Talked about most', lead.map(c=>c.k), tie(lead)),
      pw.length && up.ch>.1 ? card('Gaining attention', [up.k], esc(DIMS[up.k])) : '',
      pw.length && dn.ch<-.1 ? card('Losing attention', [dn.k], esc(DIMS[dn.k])) : '',
      card('Hardly mentioned', least.map(c=>c.k), tie(least))
    ].filter(Boolean) : [], cards = cardList.join('');
    // a year with no winners loaded has nothing to say, so the section is left out
    $('eraStats').innerHTML = !n ? '' : `<div class="rkblock"><h2>${esc($('tH').textContent)}</h2><div class="sub">${esc($('tSub').textContent)}</div>${cards ? `<div class="insg" style="--cols:${cardList.length}">${cards}</div>` : ''}</div>`;
    // A card covering several tied values shows one at a time; clicking it moves to the next, and the splashes in its header jump straight to one.
    $('eraStats').querySelectorAll('.ins.mc').forEach(c => { const vs = JSON.parse(decodeURIComponent(c.dataset.vs)); let i = 0;
      const show = n => { i = n; const v = vs[i]; c.style.setProperty('--c', v.c); c.querySelector('strong').innerHTML = `<span class="mv">${v.sp}<span>${esc(v.n)}</span></span>`;
        c.querySelectorAll('.vsw button').forEach((d,j) => d.classList.toggle('on', j===i)); c.querySelector('.qx').lastChild.textContent = ' ' + v.q; };
      c.addEventListener('click', e => { const d = e.target.closest('.vsw button'); show(d ? +d.dataset.i : (i+1) % vs.length); }); });
  }
  function setMode(mode){
    AW.mode = mode; const yr = mode === 'year';
    $('viewSeg').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed', b.dataset.m===mode));
    $('yearFsel').hidden = !yr; const yc = document.getElementById('yearChips'); if (yc) yc.hidden = !yr;
    $('lc').style.display = yr ? 'none' : ''; $('bc').style.display = yr ? '' : 'none';
    AW.pin = null;
    if (yr) renderYear();
    else { $('mH').textContent = 'Which values juries reward, over time'; $('mSub').textContent = 'Each line is one value, tracking how many award winners mention it each year.';
      AW.era = Math.max(0, eraIx(AW.year)); renderEras(); if (AW.built) updateYear(true); }
    dirSync();
  }
  function pickYear(y){
    AW.year = y; AW.wf = null; const i = YEARS.indexOf(y), ws = WINS(y, AW.src), n = ws.length;
    if (AW.mode!=='year' && eraIx(y)!==AW.era && eraIx(y)>=0) setEra(eraIx(y));
    if (AW.built) { updateYear(); pulseYear(); }
    // compare with the last year that had winners (PDA skips years; SIA pages start in 2021)
    let pi = i-1; while (pi>=0 && !WINS(YEARS[pi], AW.src).length) pi--;
    const pw = pi>=0 ? WINS(YEARS[pi], AW.src) : [];
    const share = (list,k) => list.length ? list.filter(o=>o.dims.includes(k)).length/list.length : 0;
    const rows = DIMS.map((d,k)=>({k, c: ws.filter(o=>o.dims.includes(k)).length, ch: pw.length ? share(ws,k)-share(pw,k) : 0})).sort((a,b)=>b.c-a.c);
    $('tH').textContent = `What stood out in ${y}`;
    $('tSub').textContent = n ? `What the ${n} winner${n===1?'':'s'} of ${y} wrote about most${pw.length ? `, and how that differs from ${YEARS[pi]}` : ''}.` : 'No winners loaded for this year.';
    $('rk').innerHTML = rows.map((r,m)=>`<li><span class="n">${String(m+1).padStart(2,'0')}</span><span class="nm"><span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${DCOL[r.k]};margin-right:8px"></span>${esc(DIMS[r.k])} <small style="color:var(--muted)">${r.c} of ${n}</small></span><span class="ch" style="color:${r.ch>.1?'#1E7A46':r.ch<-.1?'#B33A22':'#55524C'}">${!pw.length?'':r.ch>.1?'▲ rising':r.ch<-.1?'▼ falling':'– steady'}</span></li>`).join('');
    dirSync();
    if (AW.mode==='year') renderYear();
  }
  const REAL = awardsData;
  // ---- Winner directory: filter by dimension, era and year. It starts out matching the chart and keeps following it
  // until the user changes one of its own filters ("Reset to match chart" re-syncs).
  const D = { dims:[], years:[], synced:true, page:0, per:10, q:'', both:false };
  // Projects that appear under more than one award (SIA, PDA, or any added later), matched on project name
  // (ignoring case, punctuation and a few filler words). GROUPS maps each winner entry to all the entries of its project, newest first.
  const nameKey = n => n.toLowerCase().replace(/&/g,' and ').replace(/[^a-z0-9 ]/g,' ').split(/\s+/).filter(w => w && !['the','of','at','and','world'].includes(w)).sort().join(' ');
  const GROUPS = (() => { const g = {}; WIN.forEach(o => { (g[nameKey(o.name)] = g[nameKey(o.name)] || []).push(o); });
    const map = new Map(); Object.values(g).forEach(list => { if (new Set(list.map(o=>o.src)).size < 2) return;
      const sorted = [...list].sort((p,q) => q.y - p.y || p.src.localeCompare(q.src)); list.forEach(o => map.set(o, sorted)); }); return map; })();
  const dirChart = () => AW.mode==='year' ? { dims:[], years:[AW.year] }
    : { dims:(AW.pin!=null && !(AW.cmpE && AW.cmpE.length)) ? [AW.pin] : [], years:[] };
  function dirInit(){
    // Dimension is a multi-select: tick as many values as you like; a winner must mention ALL the ticked values
    const md = $('dDim');
    md.innerHTML = `<button type="button" class="cdd-btn" aria-haspopup="listbox" aria-expanded="false"><span class="cdd-lab"></span><i class="cdd-chev"><svg width="12" height="8" viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></i></button>`
      + `<div class="cdd-menu mdd-menu" role="listbox" aria-multiselectable="true" hidden>${DIMS.map((d,k)=>`<button type="button" role="option" data-k="${k}" aria-selected="false"><span class="mck" aria-hidden="true"></span><i class="mdot" style="background:${DCOL[k]}"></i><span>${esc(d)}</span></button>`).join('')}<div class="mfoot"><span>Shows winners that mention all ticked values.</span><button type="button" class="mclr">Clear</button></div></div>`;
    const mbtn = md.querySelector('.cdd-btn'), mmenu = md.querySelector('.mdd-menu');
    const mclose = () => { md.classList.remove('open'); mmenu.hidden = true; mbtn.setAttribute('aria-expanded', 'false'); };
    mbtn.addEventListener('click', e => { e.stopPropagation(); const open = mmenu.hidden; document.querySelectorAll('.cdd.open').forEach(w => { if (w !== md) w.querySelector('.cdd-btn').click(); });
      md.classList.toggle('open', open); mmenu.hidden = !open; mbtn.setAttribute('aria-expanded', open); });
    mmenu.addEventListener('click', e => { e.stopPropagation(); const o = e.target.closest('[role=option]'), c = e.target.closest('.mclr');
      if (o) { const k = +o.dataset.k; D.dims = D.dims.includes(k) ? D.dims.filter(x => x !== k) : [...D.dims, k].sort((p,q) => p-q); dirUser(); }
      else if (c) { D.dims = []; dirUser(); } });
    document.addEventListener('click', e => { if (!md.contains(e.target)) mclose(); }); document.addEventListener('keydown', e => { if (e.key === 'Escape') mclose(); });
    // Year is a multi-select too: tick as many years as you like; a winner from ANY ticked year is shown.
    // (No Era filter: eras have a start but no hard stop.)
    const yd = $('dYear');
    yd.innerHTML = `<button type="button" class="cdd-btn" aria-haspopup="listbox" aria-expanded="false"><span class="cdd-lab"></span><i class="cdd-chev"><svg width="12" height="8" viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></i></button>`
      + `<div class="cdd-menu mdd-menu" role="listbox" aria-multiselectable="true" hidden><div class="yopts"></div><div class="mfoot"><span>Shows winners from any ticked year.</span><button type="button" class="mclr">Clear</button></div></div>`;
    const ybtn = yd.querySelector('.cdd-btn'), ymenu = yd.querySelector('.mdd-menu');
    const yclose = () => { yd.classList.remove('open'); ymenu.hidden = true; ybtn.setAttribute('aria-expanded', 'false'); };
    ybtn.addEventListener('click', e => { e.stopPropagation(); const open = ymenu.hidden; document.querySelectorAll('.cdd.open').forEach(w => { if (w !== yd) w.querySelector('.cdd-btn').click(); });
      yd.classList.toggle('open', open); ymenu.hidden = !open; ybtn.setAttribute('aria-expanded', open); });
    ymenu.addEventListener('click', e => { e.stopPropagation(); const o = e.target.closest('[role=option]'), c = e.target.closest('.mclr');
      if (o) { const y = +o.dataset.y; D.years = D.years.includes(y) ? D.years.filter(x => x !== y) : [...D.years, y].sort((p,q) => q-p); dirUser(); }
      else if (c) { D.years = []; dirUser(); } });
    document.addEventListener('click', e => { if (!yd.contains(e.target)) yclose(); }); document.addEventListener('keydown', e => { if (e.key === 'Escape') yclose(); });
    $('dReset').addEventListener('click', () => { D.synced = true; D.both = false; dirSync(); });
    $('dBoth').addEventListener('click', () => { D.both = !D.both; D.page = 0; dirApply(); });
    $('dSearch').addEventListener('input', () => { D.q = $('dSearch').value; D.page = 0; dirRender(); });
    $('wl').addEventListener('click', e => { if (e.target.closest('#dAll')) { D.years = []; D.dims = []; D.synced = false; dirApply(); } });
    // pagination: previous / next and numbered pages; a new page scrolls back to the top of the list
    $('dPager').addEventListener('click', e => { const b = e.target.closest('button[data-p]'); if (!b || b.disabled) return; D.page = +b.dataset.p; dirRender(); $('dir').scrollIntoView({ block:'start', behavior:'smooth' }); });
    // award-source menus: click the button to open, click anywhere else (or press Escape) to close
    const closeLk = except => document.querySelectorAll('#wl .lkdd.open').forEach(d => { if (d === except) return; d.classList.remove('open'); d.querySelector('.lkm').hidden = true; d.querySelector('.lkb').setAttribute('aria-expanded', 'false'); d.closest('li').classList.remove('lk-open'); });
    $('wl').addEventListener('click', e => { const b = e.target.closest('.lkb'); if (!b) return; e.stopPropagation(); const d = b.closest('.lkdd'), open = !d.classList.contains('open'); closeLk(d);
      d.classList.toggle('open', open); d.querySelector('.lkm').hidden = !open; b.setAttribute('aria-expanded', open); d.closest('li').classList.toggle('lk-open', open); });
    document.addEventListener('click', () => closeLk()); document.addEventListener('keydown', e => { if (e.key === 'Escape') closeLk(); });
  }
  function dirUser(){ D.synced = false; D.page = 0; dirApply(); }
  function dirSync(){ if (!$('dDim')) return; if (D.synced) { Object.assign(D, dirChart()); D.page = 0; } dirApply(); }
  function dirApply(){
    // the Year list only offers years that have winners for the current source. It is rebuilt only when that set
    // changes, so the open menu keeps its scroll position while years are being ticked.
    { const have = [...YEARS].reverse().filter(y => WINS(y, AW.src).length), box = $('dYear').querySelector('.yopts');
      D.years = D.years.filter(y => have.includes(y));
      if (box.dataset.years !== have.join()) { box.dataset.years = have.join();
        box.innerHTML = have.map(y => `<button type="button" role="option" data-y="${y}" aria-selected="false"><span class="mck" aria-hidden="true"></span><span>${y}</span></button>`).join(''); }
      box.querySelectorAll('[role=option]').forEach(o => o.setAttribute('aria-selected', D.years.includes(+o.dataset.y)));
      const n = D.years.length; $('dYear').querySelector('.cdd-lab').textContent = n === 0 ? 'All years' : n === 1 ? D.years[0] : n + ' years'; $('dYear').title = n > 1 ? D.years.join(', ') : ''; }
    { const n = D.dims.length, lb = $('dDim').querySelector('.cdd-lab'); lb.textContent = n === 0 ? 'All dimensions' : n === 1 ? DIMS[D.dims[0]] : n + ' dimensions'; $('dDim').title = n ? D.dims.map(k => DIMS[k]).join(' + ') : '';
      $('dDim').querySelectorAll('[role=option]').forEach(o => o.setAttribute('aria-selected', D.dims.includes(+o.dataset.k))); }
    $('dReset').hidden = D.synced && !D.both; $('dBoth').setAttribute('aria-pressed', D.both); dirRender();
  }
  function dirRender(){
    const toks = D.q.toLowerCase().split(/\s+/).filter(Boolean), hay = o => [o.name, o.firm, o.level, o.cite].join(' ').toLowerCase();
    const hl = t => { const h = esc(t); return toks.length ? h.replace(new RegExp('(' + toks.map(k => esc(k).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'gi'), '<mark>$1</mark>') : h; };
    let recs = WIN.filter(o => (AW.src==='all' || o.src===AW.src) && D.dims.every(k => o.dims.includes(k))
        && (!D.years.length || D.years.includes(o.y)) && toks.every(k => hay(o).includes(k)) && (!D.both || GROUPS.has(o)))
      .sort((p,q) => q.y - p.y || p.name.localeCompare(q.name));
    // "Multiple awards": show each project once, with a timeline of all its awards (instead of one row per award)
    if (D.both) { const seen = new Set();
      recs = recs.reduce((acc, o) => { if (seen.has(o)) return acc; const grp = GROUPS.get(o); grp.forEach(x => seen.add(x));
        acc.push({ ...grp[0], _group: grp }); return acc; }, [])
        .sort((p,q) => q.y - p.y || p.name.localeCompare(q.name)); }
    const part = [D.both ? 'Won more than one award' : null, toks.length ? '“' + D.q.trim() + '”' : null, D.dims.length ? D.dims.map(k => DIMS[k]).join(' + ') : null, D.years.length ? D.years.join(', ') : null, AW.src==='all' ? null : AW.src.toUpperCase()].filter(Boolean);
    $('dCount').innerHTML = `<b>${recs.length}</b> ${D.both ? 'project' : 'winner'}${recs.length===1?'':'s'}${part.length ? ' · ' + esc(part.join(' · ')) : ''}`;
    const narrowed = D.dims.length > 0 || D.years.length > 0;
    const none = `<li class="none">No winners match${toks.length ? ' “' + esc(D.q.trim()) + '”' : ' these filters'}${narrowed ? ' with the current filters' : ''}.${AW.src==='sia' ? ' SIA project pages start in 2021.' : ''}${narrowed && toks.length ? ' <button type="button" class="dirlink" id="dAll">Search all years and dimensions</button>' : ''}</li>`;
    const link = (x, lab = 'Source') => `<a href="${esc(x.url)}" target="_blank" rel="noopener">${lab} ↗</a>`;
    const sentLink = grp => { const bb = grp.map(x => x.bid && CG.buildings.find(z=>z.id===x.bid)).find(Boolean); return bb ? `<a href="#sentiment-${bb.id}">Sentiment analysis →</a>` : ''; };
    // One destination = a plain "Source" button. More than one (several awards, and/or the sentiment analysis page) = ONE button that opens a small menu to pick where to go.
    const lkMenu = (grp, multi) => { const sent = sentLink(grp), n = grp.length + (sent ? 1 : 0);
      if (n === 1) return link(grp[0]);
      const items = grp.map(x => link(x, multi ? x.src.toUpperCase() + ' ' + x.y + ' award' : x.src.toUpperCase() + ' source')).concat(sent || []);
      return `<div class="lkdd"><button type="button" class="lkb" aria-haspopup="menu" aria-expanded="false">Source<svg width="11" height="7" viewBox="0 0 12 8" aria-hidden="true"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></button><div class="lkm" role="menu" hidden>${items.map(h => h.replace('<a ', '<a role="menuitem" ')).join('')}</div></div>`; };
    D.page = Math.max(0, Math.min(D.page, Math.ceil(recs.length / D.per) - 1));
    $('wl').innerHTML = recs.length ? recs.slice(D.page * D.per, (D.page + 1) * D.per).map(o=>{
      const grp = o._group || [o], multi = !!o._group, others = !multi && GROUPS.has(o) ? GROUPS.get(o).filter(x => x !== o) : [];
      // left column: one dot + year per award; a project with several awards gets a vertical timeline joining them
      const years = `<ol class="yrs${multi ? ' multi' : ''}" aria-label="${multi ? 'Award years' : 'Award year'}">${grp.map(x => `<li>${x.y}</li>`).join('')}</ol>`;
      const line = (x, first) => `<div class="mt"><span class="awsrc ${x.src}">${x.src.toUpperCase()}</span><span class="lv">${esc(x.level || '')}</span>${first && o.firm ? `<span class="fm">${hl(o.firm)}</span>` : ''}</div>`;
      // one block per award: its own line, citation and dimension tags (a single award is just one block)
      const block = (x, first) => `<div class="aw">${line(x, first)}${x.cite ? `<div class="ct" style="color:var(--body)">“${hl(trunc(x.cite, 260))}”</div>` : ''}${x.dims.length ? `<div class="tags">${x.dims.map(k=>`<span class="${D.dims.includes(k)?'on':''}" style="--c:${DCOL[k]}">${esc(DIMS[k])}</span>`).join('')}</div>` : ''}</div>`;
      return `<li><div class="yr">${years}</div><div class="bd"><div class="nm">${hl(o.name)}${!multi && others.length ? `<span class="also">Also won ${others.map(z => z.src.toUpperCase() + ' ' + z.y).join(', ')}</span>` : ''}</div>${grp.map((x,i) => block(x, i === 0)).join('')}</div>
        <div class="lks">${lkMenu(grp, multi)}</div></li>`; }).join('') : none;
    // line each year in a multi-award timeline up with its award's line
    const alignYears = () => $('wl').querySelectorAll('li').forEach(li => { const ys = [...li.querySelectorAll('.yrs.multi li')]; if (ys.length < 2) return;
      const mts = [...li.querySelectorAll('.bd .mt')], top = ys[0].getBoundingClientRect().top;
      ys.slice(1).forEach((y, i) => { const mt = mts[i + 1]; if (!mt) return; const r = mt.getBoundingClientRect(), prev = ys[i].getBoundingClientRect();
        y.style.marginTop = Math.max(8, Math.round((r.top + r.height/2) - (prev.bottom + y.offsetHeight/2))) + 'px'; }); });
    // centre each award's Source button on its own block, all the same width
    const alignLinks = () => $('wl').querySelectorAll('li').forEach(li => { const lk = li.querySelector('.lks'); if (!lk) return;
      const blocks = [...li.querySelectorAll('.bd .aw')], as = [...lk.children], base = lk.getBoundingClientRect().top;
      as.forEach((a, i) => { const b = blocks[i]; if (!b) return; const r = (b.querySelector('.mt') || b).getBoundingClientRect(); a.style.top = Math.round(r.top + r.height/2 - base - a.offsetHeight/2) + 'px'; }); });
    const alignAll = () => { alignYears(); alignLinks(); };
    alignAll(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(alignAll);
    if (!window._dirResize) { window._dirResize = true; addEventListener('resize', () => { clearTimeout(window._dirRT); window._dirRT = setTimeout(() => { if ($('wl')) dirRender(); }, 150); }); }
    // pager: Prev, 1 2 3 … last, Next, plus a "Showing a-b of n" note
    const pages = Math.ceil(recs.length / D.per), cur = D.page, pg = $('dPager'); pg.hidden = pages <= 1;
    if (pages > 1) { const nums = [...new Set([0, cur - 1, cur, cur + 1, pages - 1].filter(n => n >= 0 && n < pages))].sort((p, q) => p - q);
      const bt = (n, lab, extra = '', aria = '') => `<button type="button" data-p="${n}" class="${extra}"${extra.includes('cur') ? ' aria-current="page"' : ''}${extra.includes('off') ? ' disabled' : ''} aria-label="${aria || 'Page ' + lab}">${lab}</button>`;
      pg.innerHTML = `<span class="pgnote">Showing ${cur * D.per + 1}–${Math.min(recs.length, (cur + 1) * D.per)} of ${recs.length}</span><div class="pgbtns">`
        + bt(cur - 1, '‹', cur === 0 ? 'off' : '', 'Previous page')
        + nums.map((n, i) => (i && n - nums[i - 1] > 1 ? '<span class="pgdots">…</span>' : '') + bt(n, n + 1, n === cur ? 'cur' : '')).join('')
        + bt(cur + 1, '›', cur === pages - 1 ? 'off' : '', 'Next page') + '</div>'; }
  }
  // Make the line chart as tall as it needs to be so the chart card matches the radar panel beside it (no empty space).
  let fitBusy = false;
  function fitChart(){
    const yr = AW.mode==='year'; if (fitBusy || (!yr && (AW.mode!=='era' || !AW.built))) return;
    const svg = yr ? $('bc') : $('lc'); if (!svg.clientWidth) return;
    fitBusy = true;
    const row = document.querySelector('.awrow'), macro = row.querySelector('.macro'), aside = $('eraSum'), prev = row.style.alignItems;
    row.style.alignItems = 'flex-start';
    const side = Math.abs(macro.offsetTop - aside.offsetTop) < 4, mN = macro.offsetHeight, aN = aside.offsetHeight;
    row.style.alignItems = prev;
    const scale = svg.clientWidth/1000, H0 = (yr ? BCB : CH.B) + 40, MIN = 380;
    const H = yr ? 460 : 620;   // fixed heights so the chart looks the same for every era (or year); the era line chart is tall enough to sit level with the side panel
    if (Math.abs(H - H0) >= 6) { svg.setAttribute('viewBox', '0 0 1000 ' + H); if (yr) { BCB = H - 40; renderBars(); } else { CH.B = H - 40; buildChart(); } }
    fitBusy = false;
  }
  let fitT = 0; const fitSoon = () => { clearTimeout(fitT); fitT = setTimeout(fitChart, 60); };
  AW.onBuilt = fitSoon;
  if (window.ResizeObserver) { const ro = new ResizeObserver(fitSoon); ro.observe($('eraSum')); ro.observe(document.querySelector('.awrow')); }
  dirInit();
  renderEras(); pickYear(AW.year); fitSoon();
  $('viewSeg').innerHTML = [['era','By era'],['year','By year']].map(([id,l])=>`<button type="button" data-m="${id}" aria-pressed="${id===AW.mode}">${l}</button>`).join('');
  $('viewSeg').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>setMode(b.dataset.m)));
  $('yearSel').innerHTML = [...YEARS].reverse().map(y=>`<option value="${y}">${y}</option>`).join('');
  $('yearSel').value = AW.year;
  $('yearSel').addEventListener('change',()=>pickYear(+$('yearSel').value));
  enhanceSelect($('srcSel')); enhanceSelect($('yearSel'));
  document.addEventListener('keydown', e => { if (AW.mode!=='year' || $('awardsView').hidden || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    if (e.key==='ArrowLeft') { pickYear(Math.max(2006, AW.year-1)); e.preventDefault(); } else if (e.key==='ArrowRight') { pickYear(Math.min(2026, AW.year+1)); e.preventDefault(); } });
  
  // ---- Three ways previews ----
  (() => {
    const mk = (tag, a, parent) => el(tag, a, parent);
    // mini heat map: floods with gap colours on hover, staggered
    const s1 = mk('svg',{viewBox:'14 0 980 642'}, $('pvMap'));
    const ps = CG.areas.map((a,i) => { const pth = mk('path',{d:a.d,class:'pv-area'}, s1); pth.style.transitionDelay = (a.cx/980*0.5).toFixed(2)+'s'; return [pth,a]; });
    const card1 = $('pvMap').closest('.tcard');
    const paint = on => ps.forEach(([pth,a]) => pth.style.fill = on ? (gapP(a) < THIN ? '#ECE8E0' : ramp([C.blue,C.blueP,C.blueP,C.neu,C.oraP,C.oraP,C.ora],(gap(gapP(a),a.E,mGP,mGE)*1.15+1)/2)) : '');   // same Gap as the map: public-only places left out
    card1.addEventListener('mouseenter',()=>paint(true)); card1.addEventListener('mouseleave',()=>paint(false));
    if (matchMedia('(hover: none)').matches) paint(true);
    // mini radar of the example building
    const s2 = mk('svg',{viewBox:'-120 -80 240 160'}, $('pvRadar'));
    const b = CG.buildings.find(x=>x.id==='mbs'), n = DIMS.length, R = 62;
    const P = (i,v) => { const a = -Math.PI/2 + i*2*Math.PI/n, r = R*Math.min(1,v/70); return [Math.cos(a)*r, Math.sin(a)*r]; };
    [.5,1].forEach(f=>mk('circle',{r:R*f,fill:'none',stroke:'#D8D3CA','stroke-dasharray':'2 3'},s2));
    DIMS.forEach((d,i)=>{ const [x,y]=P(i,70); mk('line',{x1:0,y1:0,x2:x,y2:y,stroke:'#E4E0D8'},s2); });
    [['e','#F5C64F','rgba(245,198,79,.15)'],['p','#D45A7A','rgba(212,90,122,.18)']].forEach(([k,c,f],j)=>{
      const pts = DIMS.map((d,i)=>P(i, k==='p'?pct(b,i).p:pct(b,i).e).map(v=>v.toFixed(1)).join(',')).join(' ');
      const g = mk('polygon',{points:pts,fill:f,stroke:c,'stroke-width':1.6,'stroke-linejoin':'round',class:'pv-poly'},s2); g.style.transitionDelay = (j*.12)+'s';
    });
    // mini trend lines
    const s3 = mk('svg',{viewBox:'0 0 300 160'}, $('pvLines'));
    const X = i => 16 + 268*i/(YEARS.length-1), Y = v => 140 - 120*v/YMAX;
    [0,1,2,4].forEach(k=>mk('path',{d:COUNTS[k].map((v,i)=>(i?'L':'M')+X(i).toFixed(1)+','+Y(v).toFixed(1)).join(''),stroke:'#DDD8CF',fill:'none','stroke-width':1.6},s3));
    [0,1,2,4].forEach((k,j)=>{ const pth = mk('path',{d:COUNTS[k].map((v,i)=>(i?'L':'M')+X(i).toFixed(1)+','+Y(v).toFixed(1)).join(''),stroke:ACOL[k],class:'pv-line'},s3);
      const len = pth.getTotalLength ? Math.ceil(pth.getTotalLength()) : 600; pth.style.setProperty('--len', len); pth.style.transitionDelay = (j*.12)+'s'; });
  })();
  
  
  // ---- Headline reveal ----
  (() => {
    const h = $('heroH'); let n = 0;
    const wrap = node => { [...node.childNodes].forEach(c => {
      if (c.nodeType === 3) { const frag = document.createDocumentFragment();
        c.textContent.split(/(\s+)/).forEach(w => { if (!w) return; if (/^\s+$/.test(w)) { frag.appendChild(document.createTextNode(' ')); return; }
          const m = document.createElement('span'); m.className='wm'; const i = document.createElement('span'); i.className='wi'; i.textContent=w; i.style.animationDelay = (.15 + n++*.07)+'s'; m.appendChild(i); frag.appendChild(m); });
        node.replaceChild(frag, c);
      } else wrap(c); }); };
    h.setAttribute('aria-label', h.textContent); wrap(h);
    h.querySelectorAll('em .wi').forEach((w,k)=>w.style.animationDelay = (.15 + (n-h.querySelectorAll('em .wi').length+k)*.07 + .25)+'s');
  })();
  
  // ---- So what: takeaways per mode ----
  const CENTRAL_AREAS = new Set(['DOWNTOWN CORE','MARINA EAST','MARINA SOUTH','MUSEUM','NEWTON','ORCHARD','OUTRAM','RIVER VALLEY','ROCHOR','SINGAPORE RIVER','STRAITS VIEW']);
  const nameList = arr => arr.length===1 ? arr[0] : arr.slice(0,-1).join(', ')+' and '+arr[arr.length-1];
  function bChips(bs){ return `<div class="bl">${bs.map(b=>`<button type="button" data-b="${b.id}">${esc(b.name)}</button>`).join('')}</div>`; }
  function card(k, h, p, act, extra=''){ return `<div class="sw"><span class="k">${k}</span><h3>${h}</h3>${p?`<p>${p}</p>`:''}${extra}<p class="act">${act}</p></div>`; }
  function renderSoWhat(){
    const rich = CG.areas.filter(a=>a.P>=THIN), m = S.mode; let html = '', sub = '';
    if (m==='gap') {
      const g = gRich.map(a=>[a, gap(gapP(a),a.E,mGP,mGE)]);   // same Gap as the map: public-only places left out
      const ex = g.filter(x=>x[1]<-.15).sort((a,b)=>a[1]-b[1]).slice(0,3).map(x=>title(x[0].id));
      const pu = g.filter(x=>x[1]>.15).sort((a,b)=>b[1]-a[1]).slice(0,3).map(x=>title(x[0].id));
      const bg = realBs.map(b=>[b, gap(b.P,b.E,mRP,mRE)]).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])).slice(0,3).map(x=>x[0]);
      sub = 'Gap view';
      html = card('<i class="swdot exp"></i>Expert-led areas', `Experts write most about <b>${nameList(ex)}</b>.`, 'Expert writing is concentrated in central areas.', 'Ask whether the people who use these places notice what experts praise.')
           + card('<i class="swdot pub"></i>Public-led areas', `The public talk most about <b>${nameList(pu)}</b>.`, 'Everyday places get more public attention than expert attention.', 'People value something here that architects have not written about yet.')
           + card('Largest gaps', `Buildings where expert and public attention differ most, among the ${realBs.length} buildings with data on both sides.`, '', 'Good starting points for a case study or a talk.', bChips(bg));
    }
    if (m==='silence') {
      const none = CG.areas.filter(a=>a.P+a.E===0).length;
      const quiet = CG.areas.filter(a=>a.P<THIN && a.pop>=40).sort((a,b)=>b.pop-a.pop).slice(0,3);
      const deep = ['mbs','bamk','fortune-centre'].map(id=>CG.buildings.find(b=>b.id===id)).filter(Boolean);
      sub = 'Map limits';
      html = card('<i class="swdot none"></i>Not found yet', `No evidence found yet in <b>${none} of 55</b> planning areas.`, 'A limit of our search, not of these places.', 'Hold off on conclusions here.')
           + card('<i class="swdot thin"></i>Where to look next', quiet.length ? `<b>${nameList(quiet.map(a=>title(a.id)))}</b> have many residents but little found.` : 'Most populous areas already have something found.', quiet.length ? `About ${nameList(quiet.map(a=>a.pop+'k'))} residents.` : '', 'Collect comments here first.')
           + card('<i class="swdot deep"></i>Deepest case studies', 'The buildings with the most data, each with a full case study.', '', 'Start here for the fullest picture.', bChips(deep));
    }
    if (m==='value') {
      if (!S.dims.length) { $('swGrid').innerHTML = card('No value selected', 'Pick a value below to see where it comes up.', '', ''); $('swSub').textContent=''; return; }
      const ds = S.dims, many = ds.length > 1;
      const idx = (a,i) => ((a.pub[i]+a.exp[i])/(a.P+a.E))/dimMean[i];
      const score = a => ds.reduce((s,i)=>s+idx(a,i),0)/ds.length;
      const lc = i => DIMS[i].toLowerCase();
      const names = nameList(ds.map(lc));
      const top = rich.map(a=>[a, score(a)]).sort((a,b)=>b[1]-a[1]).slice(0,3);
      const prec = CG.buildings.filter(b=>b.P>=THIN).map(b=>[b, ds.reduce((s,i)=>s+pct(b,i).p+pct(b,i).e,0)]).sort((a,b)=>b[1]-a[1]).slice(0,3).map(x=>x[0]);
      const ratio = i => { const tp = CG.areas.reduce((s,a)=>s+a.pub[i],0)/CG.areas.reduce((s,a)=>s+a.P,0), te = CG.areas.reduce((s,a)=>s+a.exp[i],0)/Math.max(1,CG.areas.reduce((s,a)=>s+a.E,0)); return tp/te; };
      const R = ds.map(i=>[i, ratio(i)]);
      sub = 'Value view: ' + ds.map(i=>DIMS[i]).join(' + ');
      let c1, c2, c3;
      if (!many) {
        const d = ds[0], D = DIMS[d], r = R[0][1];
        const who = r>=1.15 ? `The public raises ${lc(d)} <b>${r.toFixed(1)}×</b> as often as experts.` : r<=0.87 ? `Experts raise ${lc(d)} <b>${(1/r).toFixed(1)}×</b> as often as the public.` : `Public and experts raise ${lc(d)} about <b>equally</b>.`;
        c1 = card('Where it is mentioned', `${D} comes up most in <b>${nameList(top.map(x=>title(x[0].id)))}</b>.`, 'Relative to the city average.', 'Use these places as references for this value.');
        c2 = card('Who raises it', who, '', r>=1.15 ? 'The public already raise this value. Include it when describing the work.' : r<=0.87 ? 'Experts raise this value more than the public. It may need explaining.' : 'Both groups raise it. Good basis for discussion.');
        c3 = card('Precedents', `Strongest examples of ${lc(d)} value.`, '', 'Use as references in a brief.', bChips(prec));
      } else {
        const cap = t => t.charAt(0).toUpperCase()+t.slice(1);
        c1 = card('Where they are mentioned', `Taken together, ${names} come up most in <b>${nameList(top.map(x=>title(x[0].id)))}</b>.`, 'Each value is compared with the city average, then averaged.', 'Use these places as references for this mix of values.');
        const pubL = R.filter(x=>x[1]>=1.15), expL = R.filter(x=>x[1]<=0.87), even = R.filter(x=>x[1]>0.87 && x[1]<1.15);
        const parts = [];
        if (pubL.length) parts.push(`the public leads on <b>${nameList(pubL.map(([i,r])=>`${lc(i)} (${r.toFixed(1)}×)`))}</b>`);
        if (expL.length) parts.push(`experts lead on <b>${nameList(expL.map(([i,r])=>`${lc(i)} (${(1/r).toFixed(1)}×)`))}</b>`);
        if (even.length) parts.push(`both raise <b>${nameList(even.map(([i])=>lc(i)))}</b> about equally`);
        const act2 = pubL.length && expL.length ? 'Lead with the values the public raise. Explain the values only experts raise.' : expL.length ? 'Experts raise these values more than the public. They may need explaining.' : pubL.length ? 'The public already raise these values. Include them when describing the work.' : 'Both groups raise these. Good basis for discussion.';
        c2 = card('Who raises them', cap(parts.join('; ')) + '.', '', act2);
        const strong = (a,i) => idx(a,i) > 1.1;
        const all = rich.filter(a=>ds.every(i=>strong(a,i))).sort((a,b)=>score(b)-score(a)).slice(0,3).map(a=>title(a.id));
        const span = ds.length===2 ? `both ${names}` : `all of ${names}`;
        if (all.length) {
          c3 = card('Values that co-occur', `<b>${nameList(all)}</b> are strong in ${span}.`, 'Buildings with the most mentions:', 'Compare these to see how the values interact.', bChips(prec));
        } else {
          let best = null;
          for (let x=0; x<ds.length; x++) for (let y=x+1; y<ds.length; y++) {
            const hit = rich.filter(a=>strong(a,ds[x]) && strong(a,ds[y]));
            if (hit.length && (!best || hit.length > best.hit.length)) best = { p:[ds[x],ds[y]], hit };
          }
          c3 = best && ds.length > 2
            ? card('Values that co-occur', `No area is strong in all ${ds.length} at once. Closest pair: <b>${DIMS[best.p[0]]} + ${lc(best.p[1])}</b>, in <b>${nameList(best.hit.slice(0,3).map(a=>title(a.id)))}</b>.`, '', 'Try fewer values, or start with the pair that co-occurs.')
            : card('Values that co-occur', `No area stands out for ${span} yet.`, '', 'These values may be addressed separately in practice.');
        }
      }
      html = c1 + c2 + c3;
    }
    if (m==='recog') {
      const totA = CG.buildings.reduce((s,b)=>s+b.aw,0), totP = CG.areas.reduce((s,a)=>s+a.pop,0);
      const cA = CG.buildings.filter(b=>CENTRAL_AREAS.has(b.area)).reduce((s,b)=>s+b.aw,0), cP = CG.areas.filter(a=>CENTRAL_AREAS.has(a.id)).reduce((s,a)=>s+a.pop,0);
      const ca = Math.round(cA/totA*100), cp = Math.max(1,Math.round(cP/totP*100));
      const missing = CG.areas.filter(a=>a.awards===0 && a.pop>=100).sort((a,b)=>b.pop-a.pop).slice(0,3);
      const most = [...CG.buildings].sort((a,b)=>b.aw-a.aw).slice(0,3);
      const bars = `<div class="bars"><div class="br"><span>Awards</span><i style="width:${ca}%;background:#D9A51E"></i><b>${ca}%</b></div><div class="br"><span>Residents</span><i style="width:${cp}%;background:#6B7684"></i><b>${cp}%</b></div></div>`;
      sub = 'Recognition view';
      html = card('<i class="swdot aw"></i>Where awards go', `The city centre holds <b>${ca}%</b> of awards but <b>${cp}%</b> of residents.`, '', 'Most awards go to the centre, where few people live.', bars)
           + card('<i class="swdot res"></i>Many residents, no awards', missing.length ? `<b>${nameList(missing.map(a=>title(a.id)))}</b> have no awarded projects.` : 'Every populous area has at least one award.', missing.length ? `About ${nameList(missing.map(a=>a.pop+'k'))} residents.` : '', 'Heartland projects here are worth entering for awards, or studying.')
           + card('<i class="swdot aw"></i>Most awarded', 'Buildings with the most awards.', '', 'Check what the public say before citing them as proof of value.', bChips(most));
    }
    $('swSub').textContent = sub;
    $('swGrid').innerHTML = html;
    $('swGrid').querySelectorAll('[data-b]').forEach(btn=>btn.onclick=()=>{ const b = CG.buildings.find(x=>x.id===btn.dataset.b); $('mapSec').scrollIntoView({behavior:'smooth', block:'start'}); setTimeout(()=>openBuilding(b,true),300); });
  }
  
  // ---- Views ----
  function route() {
    const h = location.hash.slice(1), m = h.match(/^sentiment-([\w-]+)$/), b = m && CG.buildings.find(x=>x.id===m[1]), aw = h==='awards';
    $('homeView').hidden = !!b || aw; $('sentimentView').hidden = !b; $('awardsView').hidden = !aw;
    $('navMap').toggleAttribute('aria-current', !aw); $('navAw').toggleAttribute('aria-current', aw);
    if (aw) $('navAw').setAttribute('aria-current','page'); else $('navMap').setAttribute('aria-current','page');
    if (b) { renderSentiment(b); window.scrollTo(0,0); }
    else if (aw) { window.scrollTo(0,0); drawLines(); }
    else requestAnimationFrame(applyVB);
  }
  window.addEventListener('hashchange', route);
  
  // ---- additions: register, tiers, photos, case studies, coverage ----
  // Photos: add { id: { src, credit } } here. Use a licensed image URL or a data URI.
  const PHOTOS = photosData;
  
  const awardsHTML = b => {
    const rows = (b.real||[]).map(o=>`<li><b>${o.y} \u00b7 ${esc(o.level)}</b> ${esc(o.name)}${o.firm ? ' \u2014 '+esc(o.firm) : ''}${o.cite ? `<q>\u201c${esc(o.cite)}\u201d</q>` : ''} <a href="${esc(o.url)}" target="_blank" rel="noopener">Source \u2197</a></li>`).join('');
    const waf = b.award ? `<li><b>${esc(b.award)}</b> (international)</li>` : '';
    return `<div class="awrec"><div class="mono">Award record \u00b7 from the SIA and PDA sites</div>${rows || waf ? `<ul>${rows}${waf}</ul>` : '<p>No SIA (2021\u20132026) or PDA (2006\u20132025) award found in the pages scraped so far.</p>'}</div>`;
  };
  const photoHTML = b => { const p = PHOTOS[b.id]; return p && p.src
    ? `<div class="ph-img"><img src="${esc(p.src)}" alt="${esc(b.name)}" loading="lazy"><span class="cr">${esc(p.credit||'')}</span></div>`
    : `<div class="ph-img empty" role="img" aria-label="Photo of ${esc(b.name)} to be added"><span class="cap">Photo to add \u00b7 ${esc(b.name)}</span></div>`; };
  // ---- Architecture of the day: hero photo + hover cross-dissolve ----
  // HERO_ID is the day's building. HERO_EXTRAS lists extra photos per building, shown in order
  // while the mouse is over the hero. A building with no extras just shows its main photo.
  const HERO_ID = 'jung';
  const HERO_EXTRAS = {
    jung: ['images/hero/jungle-2.jpg', 'images/hero/jungle-3.jpg']
  };
  (() => {
    const DELAY = 1000, FADE = 1000, HOLD = 1600;   // ms: wait before first fade, fade length, time each photo stays
    const hero = document.getElementById('hero3'), main = PHOTOS[HERO_ID] && PHOTOS[HERO_ID].src;
    if (main) hero.style.backgroundImage = `url(${main})`;
    const extras = HERO_EXTRAS[HERO_ID] || [];
    if (!main || !extras.length) return;
    const srcs = [main, ...extras];
    const box = document.createElement('div'); box.className = 'h3ph'; box.setAttribute('aria-hidden', 'true');
    box.style.setProperty('--h3fade', FADE + 'ms');
    const layers = srcs.map(src => { const d = document.createElement('div'); d.style.backgroundImage = `url(${src})`; box.appendChild(d); return d; });
    hero.prepend(box);
    const ready = srcs.map(() => null);   // per photo: a promise that resolves once it has loaded
    const load = i => ready[i] || (ready[i] = new Promise(res => { const im = new Image(); im.onload = im.onerror = () => res(); im.src = srcs[i]; }));
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
    let cur = -1, z = 0, timer = null, run = 0;   // cur = layer on show (-1 = plain background), run cancels stale steps
    const show = i => {
      const prev = cur; cur = i;
      const L = layers[i]; L.style.zIndex = ++z; L.classList.add('on');
      if (prev >= 0 && prev !== i) setTimeout(() => { if (cur === i) layers[prev].classList.remove('on'); }, FADE);
    };
    const step = (i, r) => load(i).then(() => {
      if (r !== run) return;
      show(i);
      const next = (i + 1) % srcs.length; load(next);
      timer = setTimeout(() => step(next, r), FADE + HOLD);
    });
    hero.addEventListener('pointerenter', e => {
      if (e.pointerType !== 'mouse' || reduce.matches) return;
      const r = ++run; clearTimeout(timer);
      extras.forEach((_, k) => load(k + 1));
      timer = setTimeout(() => step(cur >= 0 ? (cur + 1) % srcs.length : 1, r), DELAY);
    });
    hero.addEventListener('pointerleave', e => {
      if (e.pointerType !== 'mouse') return;
      run++; clearTimeout(timer);
      layers.forEach(L => L.classList.remove('on'));   // whatever is showing fades back to the plain background (the main photo)
      cur = -1;
    });
  })();
  const TIERS = [['all','All'],['icon','Landmarks'],['known','Well known'],['everyday','Everyday']];
  S.tier = 'all';
  function showB(b){ return S.tier==='all' || b.tier===S.tier; }
  function applyTier(){
    dotParts.forEach(([h],i)=>{ h.parentNode.style.display = showB(CG.buildings[i]) ? '' : 'none'; });
    document.querySelectorAll('#tierBtns button').forEach(x=>x.setAttribute('aria-pressed', x.dataset.t===S.tier));
    drawBlobs();
  }
  $('tierBtns').innerHTML = TIERS.map(([k,l])=>`<button type="button" data-t="${k}" aria-pressed="${k==='all'}">${l}</button>`).join('');
  $('tierBtns').querySelectorAll('button').forEach(x=>x.onclick=()=>{ S.tier = x.dataset.t; applyTier(); });
  
  const bById = id => CG.buildings.find(x=>x.id===id);
  const sumP = CG.buildings.reduce((s,b)=>s+b.P,0), sumE = CG.buildings.reduce((s,b)=>s+b.E,0);
  const realP = CG.buildings.reduce((s,b)=>s+(b.pubReal?b.P:0),0), realE = CG.buildings.reduce((s,b)=>s+(b.expReal?b.E:0),0);
  const nWith = CG.areas.filter(a=>a.n>0).length, nSolid = CG.areas.filter(a=>CG.buildings.reduce((s,b)=>s+(b.area===a.id&&b.pubReal?b.P:0),0)>=THIN).length;
  const nTier = k => CG.buildings.filter(b=>b.tier===k).length;
  
  function caseCard(id){
    const b = bById(id); if (!b) return '';
    const g = {shared:[], pub:[], exp:[]};
    DIMS.forEach((d,i)=>{ const c = classify(b,i), s = pct(b,i); if (g[c]) g[c].push([d, c==='shared' ? s.p+s.e : c==='pub' ? s.p-s.e : s.e-s.p]); });
    const top = k => g[k].sort((x,y)=>y[1]-x[1]).slice(0,2).map(x=>x[0]).join(', ');
    const n = k => g[k].length;
    const tag = {icon:'Landmark',known:'Well known',everyday:'Everyday place'}[b.tier], cls = 'sh';
    const lines = [['shared','Both raise'],['pub','Public more'],['exp','Experts more']].filter(([k])=>n(k)).map(([k,l])=>`<li><b>${l}:</b> ${esc(top(k))}</li>`).join('') || '<li>No value stands out yet.</li>';
    return `<a class="cs" href="#sentiment-${b.id}">${photoHTML(b)}<div class="body"><span class="tagp ${cls}">${tag}</span><h3>${esc(b.name)}</h3><div class="meta">${esc([title(b.area), b.type, b.year].filter(Boolean).join(' \u00b7 '))} \u00b7 ${b.P} public \u00b7 ${b.E} expert</div><ul>${lines}</ul><span class="go">Open profile \u2192</span></div></a>`;
  }
  
  const TYPEG = t => /Park|Nature|Zoo|Playground/.test(t) ? 'Parks and nature' : /Hawker|Market/.test(t) ? 'Food and markets' : /Museum|Mosque|Temple|Arts|Performing|Monument|Heritage/.test(t) ? 'Culture and heritage' : /housing|Civic|Community|Library/i.test(t) ? 'Housing, civic, community' : /Education|Research|Hospital/.test(t) ? 'Education, research, health' : /Hotel|Residential/.test(t) ? 'Hotels and residential' : /Retail|Mixed|Airport|Observation|Integrated|Sports|Bridge|Infrastructure/.test(t) ? 'Retail, mixed-use, transport' : 'Other';
  const cvRow = (label, n, max) => `<div class="cvr"><span>${esc(label)}</span><i style="width:${Math.max(4,n/max*100)}%"></i><b>${n}</b></div>`;
  $('cvStats').innerHTML = [[CG.buildings.length,'','buildings'],[fmt(realP),'','public comments'+(sumP>realP ? ' (+'+fmt(sumP-realP)+' sample)' : '')],[fmt(realE),'','expert write-ups'+(sumE>realE ? ' (+'+fmt(sumE-realE)+' sample)' : '')],[nWith,' / 55','planning areas with a building'],[nSolid,' / 55','areas with 30+ public comments']].map(([a,o,b])=>`<div><b>${a}${o ? `<small>${o}</small>` : ''}</b><span>${b}</span></div>`).join('');
  const tl = {icon:'Landmarks',known:'Well known',everyday:'Everyday places'};
  const td = {icon:'The best-known buildings in the city', known:'Familiar, but not citywide icons', everyday:'Neighbourhood places with little public profile'};
  const tN = CG.buildings.length, tPc = k => Math.round(nTier(k)/tN*100);
  $('cvTier').innerHTML = `<div class="cvstack">${['icon','known','everyday'].map(k=>`<i class="t-${k}" style="flex:${nTier(k)}" title="${tl[k]}: ${nTier(k)}"></i>`).join('')}</div>`
    + ['icon','known','everyday'].map(k=>`<div class="cvtier t-${k}"><span class="cvsw"></span><div><b>${tl[k]}</b><span>${td[k]}</span></div><em>${nTier(k)}<small>${tPc(k)}%</small></em></div>`).join('');
  const tc = {}; CG.buildings.forEach(b=>{ const g = TYPEG(b.type); tc[g] = (tc[g]||0)+1; });
  const tcs = Object.entries(tc).sort((a,b)=>b[1]-a[1]);
  $('cvType').innerHTML = tcs.map(([k,n])=>cvRow(k,n,tcs[0][1])).join('');
  $('cvNote').textContent = 'Public comments cover '+CG.buildings.filter(b=>b.pubReal).length+' of '+CG.buildings.length+' buildings and award texts cover '+CG.buildings.filter(b=>b.expReal).length+'. Award records come from the SIA and PDA sites. Map positions are approximate. The aim is 100+ buildings, at least a third of them everyday places.';
  
  applyVB(); update(); route();
}
