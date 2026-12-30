/* Winheller 3D Manufaktur – Seitenlogik */
(function(){
"use strict";
const $ = id => document.getElementById(id);
const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
$('year').textContent = new Date().getFullYear();

/* Alte Sprungmarken der früheren Einzelseite führen auf die neuen Unterseiten */
(function(){
  const alt={'#rechner':'preisrechner.html','#anfrage':'kontakt.html','#fragen':'kontakt.html#fragen','#sortiment':'sortiment.html','#s-figuren':'figuren.html','#s-licht':'sortiment.html','#s-namen':'namen.html','#s-holz-stein':'holz-stein.html','#s-anlaesse':'feiern-firmen.html','#werkstatt':'werkstatt.html','#team':'ueber-uns.html','#referenzen':'ueber-uns.html#referenzen'};
  if($('stage') && alt[location.hash]) location.replace(alt[location.hash]);
  const sub={'sortiment.html#namen':'namen.html','sortiment.html#holz-stein':'holz-stein.html','sortiment.html#anlaesse':'feiern-firmen.html','sortiment.html#ideen':'ideen.html','figuren.html#tier':'tierfiguren.html','figuren.html#haus':'hausmodelle.html','figuren.html#figur':'figur-nach-foto.html','figuren.html#ablauf':'figur-nach-foto.html#ablauf'};
  const hier=location.pathname.split('/').pop()+location.hash;
  if(sub[hier]) location.replace(sub[hier]);
})();

/* Navigation: Linie erst nach dem Scrollen */
const nav = $('nav');
const onScroll = () => nav.classList.toggle('is-scrolled', scrollY > 8);
addEventListener('scroll', onScroll, {passive:true}); onScroll();

/* Handy-Menü: nach Klick auf einen Link schließen */
const menu=$('menu'); if(menu){ menu.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>menu.removeAttribute('open'))); addEventListener('click',e=>{ if(menu.open && !menu.contains(e.target)) menu.removeAttribute('open'); }); }

/* Abschnitte: Überschrift, Text, Inhalt treten nacheinander ein */
if(!reduce && 'IntersectionObserver' in window){
  window.__rv=true;
  const io=new IntersectionObserver(es=>es.forEach(e=>{ if(e.isIntersecting || e.boundingClientRect.top<0){ e.target.classList.add('in'); io.unobserve(e.target); } }),{rootMargin:'0px 0px -12% 0px'});
  // Schnell vorbeigescrollte Teile (Sprung per Anker, Wischen) ohne Zwischenschritt einblenden
  let rvPend=false; const rvSweep=()=>{ rvPend=false; document.querySelectorAll('.rv:not(.in)').forEach(el=>{ if(el.getBoundingClientRect().top<innerHeight){ el.classList.add('in'); io.unobserve(el); } }); };
  addEventListener('scroll',()=>{ if(!rvPend){ rvPend=true; requestAnimationFrame(rvSweep); } },{passive:true});
  document.querySelectorAll('.band').forEach(sec=>{
    sec.querySelectorAll('.head h2, .head .lede, .film__media, .film__copy, .proof__copy, .pcard, .shot, .team__media, .team__text, .flow__step, .stat, .mats, .item, .idea, .mail, .faq > div:first-child, .faq__list, .tile, .teaser__copy, .teaser__prices li, .split__media, .split__copy, .steps li, .closer__in > *, .ref, .calc, .paybar').forEach((el,i)=>{ el.classList.add('rv'); el.style.setProperty('--i',i); io.observe(el); });
  });
} else document.documentElement.classList.remove('js');

/* Glas: Lichtreflex folgt dem Zeiger (nur mit Maus) */
if(matchMedia('(hover:hover) and (pointer:fine)').matches){
  document.querySelectorAll('.glass').forEach(el=>{
    let pend=false, px=0, py=0;
    el.addEventListener('pointermove',e=>{ px=e.clientX; py=e.clientY; if(pend) return; pend=true;
      requestAnimationFrame(()=>{ pend=false; const r=el.getBoundingClientRect(); el.style.setProperty('--mx',(px-r.left)+'px'); el.style.setProperty('--my',(py-r.top)+'px'); }); },{passive:true});
  });
}

/* Anfrage: Adresse kopieren */
const copyAddr=$('copyAddr'); if(copyAddr) copyAddr.addEventListener('click',e=>{
  const btn=e.currentTarget, addr=btn.dataset.copy, label=btn.textContent;
  const done=()=>{btn.textContent='Kopiert';setTimeout(()=>btn.textContent=label,1600)};
  const fallback=()=>{$('status').textContent='Bitte markiere die Adresse oben und kopiere sie mit Strg+C oder ⌘+C.'};
  try{ navigator.clipboard.writeText(addr).then(done,fallback); }catch(_){ fallback(); }
});

/* ---------- Preisrechner für Figuren ----------
   Preise hier ändern. basis = Richtpreis in Euro bei der Bezugshöhe (120 mm, mit Sockel, ohne Name).
   Andere Höhen: basis × (Höhe / bezug) hoch exponent, auf ganze Euro gerundet, dann minus "krumm" (50 → 49,90).
   haus = Festpreis bis 200 × 200 mm mit Sockel und Acryl-Glaskasten. */
const PREISE={
  basis:{mensch:50, paar:75, mensch_tier:70, tier:40},
  bezug:120, exponent:1.5, krumm:0.10,
  haus:80,
  name:5, gegenstand:7.5, maxGegenstaende:6,
  // Haushaltsartikel: Grundpreis plus Preis je Gramm, auf ganze Euro gerundet, minus "krumm".
  // Das Gewicht steht je Artikel in src/pages/haushalt.html als data-gramm.
  gramm:{basis:4, jeGramm:0.07}
};
const MOTIVE={mensch:'Mensch', paar:'Paar', mensch_tier:'Mensch + Tier', tier:'Tier', haus:'Haus'};
const FOTOS={
  figur:'Häng bitte so viele Fotos wie möglich an die E-Mail an, am besten hochauflösend. Je mehr wir sehen, desto detailgetreuer wird das Gesicht. Gern auch von der Seite und von hinten.',
  haus:'Häng sie bitte an die E-Mail an: dein Haus von allen vier Seiten, dazu gern das Dach und besondere Details.'
};
const LIEFERUNG={abholung:'Abholung in Reichshof', versand:'Versand (Kosten im Angebot)'};
const euro=n=>n.toFixed(2).replace('.',',');
// Grundpreis ohne Extras: Haus als Festpreis, sonst nach Höhe
const grundpreis=(motiv,mm)=>(motiv==='haus'?PREISE.haus:Math.round(PREISE.basis[motiv]*Math.pow(mm/PREISE.bezug,PREISE.exponent)))-PREISE.krumm;
// Preisangaben auf allen Seiten kommen aus PREISE: „ab“-Preise (kleinste Höhe) und die Tabelle auf der Figuren-Seite
document.querySelectorAll('[data-gramm]').forEach(el=>{ el.textContent=euro(Math.round(PREISE.gramm.basis+PREISE.gramm.jeGramm*Number(el.dataset.gramm))-PREISE.krumm); });
document.querySelectorAll('[data-preis]').forEach(el=>{ el.textContent=euro(grundpreis(el.dataset.preis,100)); });
document.querySelectorAll('[data-preistabelle] tbody').forEach(tb=>{
  tb.innerHTML=Object.keys(PREISE.basis).map(m=>'<tr><th scope="row">'+MOTIVE[m]+'</th>'+[100,120,150,200].map(mm=>'<td data-label="'+mm+' mm">'+euro(grundpreis(m,mm))+' €</td>').join('')+'</tr>').join('');
});
const calc=$('calc');
if(calc){
  const h=$('calcH'), nameBox=$('calcName'), text=$('calcText');
  let items=0;
  const state=()=>{
    const motiv=calc.elements.motiv.value, haus=motiv==='haus', mm=+h.value, name=nameBox.checked;
    const preis=grundpreis(motiv,mm)+(name?PREISE.name:0)+items*PREISE.gegenstand;
    return {motiv, haus, mm, name, items, preis, lief:LIEFERUNG[calc.elements.lieferung.value], groesse:haus?'bis 200 × 200 mm':mm+' mm'};
  };
  const render=()=>{
    const s=state();
    $('calcPrice').textContent=euro(s.preis);
    if($('calcBarPrice')) $('calcBarPrice').textContent=euro(s.preis);
    $('calcHOut').textContent=s.mm+' mm';
    $('calcSizeSet').hidden=s.haus; $('calcHausSet').hidden=!s.haus;
    $('sumMotiv').textContent=MOTIVE[s.motiv];
    $('sumH').textContent=s.groesse;
    $('sumSockel').textContent=s.name?(text.value.trim()?'„'+text.value.trim()+'“':'mit Name'):'ohne';
    $('sumItems').textContent=s.items||'keine';
    $('sumLief').textContent=s.lief;
    $('calcItems').textContent=s.items;
    $('calcItemMinus').disabled=s.items<=0; $('calcItemPlus').disabled=s.items>=PREISE.maxGegenstaende;
    $('calcTextWrap').hidden=!s.name;
    $('calcPhotoHint').textContent=s.haus?FOTOS.haus:FOTOS.figur;
  };
  const mailText=()=>{
    const s=state(), v=id=>$(id).value.trim();
    return ['Hallo Winheller 3D Manufaktur,','',
      'ich möchte Folgendes anfragen:','',
      'Motiv: '+MOTIVE[s.motiv],
      'Größe: '+s.groesse+(s.haus?' (mit Sockel und Acryl-Glaskasten)':' (mit Sockel)'),
      'Name personalisiert: '+(s.name?'ja'+(v('calcText')?', „'+v('calcText')+'“':''):'nein'),
      'Gegenstände dazu: '+(s.items||'keine'),
      'Lieferung: '+s.lief,
      'Richtpreis laut Website: ab '+euro(s.preis)+' €',
      'Wunschtermin: '+(v('calcDate')||'–'),
      'Wünsche und Details: '+(v('calcNote')||'–'),'',
      'Die Fotos hänge ich an diese E-Mail an.','',
      'Viele Grüße',v('calcWho')].join('\n');
  };
  $('calcNamePrice').textContent='(+ '+euro(PREISE.name)+' €)';
  $('calcItemPrice').textContent='(je + '+euro(PREISE.gegenstand)+' €)';
  $('calcItemMinus').addEventListener('click',()=>{ items=Math.max(0,items-1); render(); });
  $('calcItemPlus').addEventListener('click',()=>{ items=Math.min(PREISE.maxGegenstaende,items+1); render(); });
  calc.addEventListener('input',render);
  calc.addEventListener('submit',e=>{
    e.preventDefault();
    const s=state();
    location.href='mailto:info@winheller-3d.com?subject='+encodeURIComponent('Anfrage '+MOTIVE[s.motiv]+', '+s.groesse)+'&body='+encodeURIComponent(mailText());
    $('calcStatus').textContent='Dein Mailprogramm öffnet sich. Bitte häng noch deine Fotos an.';
  });
  $('calcCopy').addEventListener('click',()=>{
    const ok=()=>{$('calcStatus').textContent='Text kopiert. Füge ihn in eine E-Mail an info@winheller-3d.com ein und häng deine Fotos an.'};
    const no=()=>{$('calcStatus').textContent='Kopieren hat nicht geklappt. Schreib uns bitte direkt an info@winheller-3d.com.'};
    try{ navigator.clipboard.writeText(mailText()).then(ok,no); }catch(_){ no(); }
  });
  // Links wie preisrechner.html?motiv=tier wählen das Motiv vor
  const vorwahl=new URLSearchParams(location.search).get('motiv'); if(vorwahl && MOTIVE[vorwahl]) calc.elements.motiv.value=vorwahl;
  render();
}

/* ---------- 3D-Druckplatte im Hero ----------
   three.js und das Modell (1,4 MB) kommen erst, wenn die Seite fertig geladen ist.
   Bis dahin steht das Standbild (img/hero.webp) in der Bühne. */
function initStudio(){
  const stage=$('stage');
  const api={setSize(){}};
  if(!window.THREE) return api;
  let renderer;
  try{ renderer=new THREE.WebGLRenderer({antialias:true,alpha:true}); }catch(e){ return api; }
  if(!renderer.getContext()) return api;
  const stage$=stage;
  renderer.setPixelRatio(Math.min(matchMedia('(max-width:900px)').matches?1.25:1.5, window.devicePixelRatio||1));
  renderer.setClearColor(0x000000,0);
  renderer.shadowMap.enabled=true; renderer.shadowMap.type=THREE.PCFSoftShadowMap;
  renderer.localClippingEnabled=true;
  renderer.outputEncoding=THREE.sRGBEncoding;
  // Die Zeichenfläche liegt hinter dem ganzen Auftakt: vorn die Figur, dahinter die Werkstatt
  const hero=stage.closest('.hero')||stage;
  renderer.domElement.className='hero__gl'; renderer.domElement.setAttribute('aria-hidden','true');
  hero.insertBefore(renderer.domElement, hero.querySelector('.hero__in'));
  const scene=new THREE.Scene();
  scene.fog=new THREE.Fog(0xF3F1ED,50,112);
  const cam=new THREE.PerspectiveCamera(30,1,.1,200); cam.position.set(0,9,42); cam.lookAt(0,8,0);

  scene.add(new THREE.HemisphereLight(0xfff4e0,0x8a8070,.8));
  const key=new THREE.DirectionalLight(0xffe2b0,1.1); key.position.set(-12,22,10); key.castShadow=true; key.shadow.mapSize.set(1024,1024);
  Object.assign(key.shadow.camera,{left:-18,right:18,top:22,bottom:-8,far:80}); key.shadow.bias=-.0005; key.shadow.radius=6; scene.add(key);
  const fill=new THREE.DirectionalLight(0xffffff,.55); fill.position.set(12,10,18); scene.add(fill);
  const rim=new THREE.PointLight(0xD5A34A,1.1,60); rim.position.set(8,14,-12); scene.add(rim);

  // Boden: nur der Schatten, die Fläche ist der Marmor der Seite
  const table=new THREE.Mesh(new THREE.CircleGeometry(30,64),new THREE.ShadowMaterial({opacity:.16}));
  table.rotation.x=-Math.PI/2; table.receiveShadow=true; scene.add(table);

  /* ---------- Werkstatt im Hintergrund: Drucker, die Schicht für Schicht Figuren aufbauen ---------- */
  const shop=new THREE.Group(); scene.add(shop);
  const printers=[];
  const klein=matchMedia('(max-width:900px)').matches;
  // weicher Lichtpunkt für Düsenglühen und Staub
  const softTex=(function(){ const c=document.createElement('canvas'); c.width=c.height=64; const x=c.getContext('2d'), g=x.createRadialGradient(32,32,0,32,32,32);
    g.addColorStop(0,'rgba(255,255,255,1)'); g.addColorStop(.35,'rgba(255,255,255,.55)'); g.addColorStop(1,'rgba(255,255,255,0)'); x.fillStyle=g; x.fillRect(0,0,64,64); return new THREE.CanvasTexture(c); })();
  // Goldstaub, der langsam durch die Werkstatt steigt
  const DN=reduce?0:(klein?80:240), dPos=new Float32Array(DN*3), dSp=new Float32Array(DN);
  for(let i=0;i<DN;i++){ dPos[i*3]=-62+Math.random()*96; dPos[i*3+1]=Math.random()*28; dPos[i*3+2]=-48+Math.random()*66; dSp[i]=.35+Math.random()*.9; }
  const dGeo=new THREE.BufferGeometry(); dGeo.setAttribute('position',new THREE.BufferAttribute(dPos,3));
  const dust=new THREE.Points(dGeo,new THREE.PointsMaterial({size:.6,map:softTex,color:0xD5A34A,transparent:true,opacity:.7,depthWrite:false}));
  dust.frustumCulled=false; scene.add(dust);
  // Sobald die echte Figur geladen ist, drucken die vorderen Drucker sie einfarbig nach
  function echteFiguren(model){
    (klein?[2,3]:[0,1,2,3]).forEach(i=>{ const P=printers[i]; if(!P) return;
      const c=model.clone(true); c.traverse(o=>{ if(o.isMesh){ o.material=P.pm; o.castShadow=o.receiveShadow=false; } });
      const w=new THREE.Group(); w.add(c); w.scale.setScalar(PH/15); w.position.y=BED; w.rotation.y=-1.2+i*.9;
      P.stand.forEach(o=>{o.visible=false}); P.g.add(w); });
  }
  (function(){
    const G=(w,h,d)=>new THREE.BoxGeometry(w,h,d);
    const dark=new THREE.MeshStandardMaterial({color:0x2b2a2a,roughness:.6,metalness:.2});
    const steel=new THREE.MeshStandardMaterial({color:0x8d8a85,roughness:.4,metalness:.5});
    const gold=new THREE.MeshStandardMaterial({color:0xD5A34A,roughness:.35,metalness:.7});
    const wood=new THREE.MeshStandardMaterial({color:0xcbb89c,roughness:.8});
    const soft=new THREE.MeshBasicMaterial({color:0x1e1e1e,transparent:true,opacity:.1,depthWrite:false});
    const gPost=G(.45,11,.45), gBar=G(9.4,.45,.45), gSide=G(.45,.45,9.4), gBase=G(9.8,.7,9.8), gBed=G(7.6,.25,7.6), gRail=G(8.6,.35,.35), gHead=G(1.3,1.2,1.3);
    const gBody=new THREE.CylinderGeometry(1.15,1.5,3.6,20), gHeadB=new THREE.SphereGeometry(1.25,20,14), gFoot=new THREE.CylinderGeometry(2.3,2.4,.5,28), gShadow=new THREE.CircleGeometry(7.4,32), gNoz=new THREE.ConeGeometry(.28,.6,10);
    const farben=[0xD5A34A,0xF3F1ED,0xb8674a,0x4d6b8a,0x3A3939,0x7d9a6a,0xe9e2d2];
    function drucker(x,z,i){
      const g=new THREE.Group(); g.position.set(x,0,z); g.rotation.y=(i%2?-.12:.1);
      const add=(geo,m,px,py,pz)=>{ const o=new THREE.Mesh(geo,m); o.position.set(px,py,pz); g.add(o); return o; };
      const sh=add(gShadow,soft,0,.03,0); sh.rotation.x=-Math.PI/2;
      add(gBase,dark,0,.35,0);
      [[-4.5,-4.5],[4.5,-4.5],[-4.5,4.5],[4.5,4.5]].forEach(c=>add(gPost,dark,c[0],6.2,c[1]));
      add(gBar,dark,0,11.7,-4.5); add(gBar,dark,0,11.7,4.5); add(gSide,dark,-4.5,11.7,0); add(gSide,dark,4.5,11.7,0);
      add(gBed,steel,0,.85,0);
      const plane=new THREE.Plane(new THREE.Vector3(0,-1,0),0);
      const pm=new THREE.MeshStandardMaterial({color:farben[i%farben.length],roughness:.55,clippingPlanes:[plane],side:THREE.DoubleSide});
      const stand=[add(gFoot,pm,0,1.25,0),add(gBody,pm,0,3.3,0),add(gHeadB,pm,0,6.1,0)];
      const gantry=new THREE.Group(); g.add(gantry);
      const rail=new THREE.Mesh(gRail,steel); gantry.add(rail);
      const head=new THREE.Group(); gantry.add(head);
      const hb=new THREE.Mesh(gHead,dark); hb.position.y=.2; head.add(hb);
      const nzl=new THREE.Mesh(gNoz,gold); nzl.rotation.x=Math.PI; nzl.position.y=-.65; head.add(nzl);
      const glow=new THREE.Sprite(new THREE.SpriteMaterial({map:softTex,color:0xffa52e,transparent:true,opacity:.95,depthWrite:false})); glow.position.y=-1; glow.scale.setScalar(2.4); head.add(glow);
      shop.add(g);
      printers.push({plane,gantry,head,glow,g,pm,stand,off:i*.37%1,dur:13+i*1.7,sp:.9+i*.23});
    }
    // vordere Reihe links und rechts der Figur, hintere Reihe versetzt
    [[-46,-16],[-31,-18],[-16,-16],[17,-18],[-54,-40],[-37,-42],[-21,-40],[-4,-42],[13,-40],[30,-42]].forEach((q,i)=>drucker(q[0],q[1],i));
    // Regal mit Filamentrollen ganz hinten
    const brett=new THREE.Mesh(G(110,.6,5),wood); brett.position.set(-12,17,-58); shop.add(brett);
    const gSpule=new THREE.CylinderGeometry(3,3,1.8,28), gKern=new THREE.CylinderGeometry(1,1,1.9,16);
    for(let i=0;i<11;i++){
      const s=new THREE.Mesh(gSpule,new THREE.MeshStandardMaterial({color:farben[(i*3)%farben.length],roughness:.6}));
      s.rotation.x=Math.PI/2; s.position.set(-62+i*10,20.3,-58); shop.add(s);
      const k=new THREE.Mesh(gKern,dark); k.rotation.x=Math.PI/2; k.position.copy(s.position); shop.add(k);
    }
  })();
  const BED=.98, PH=6.5;
  function werkstatt(t){
    for(const P of printers){
      const k=((t/1000/P.dur)+P.off)%1, grow=Math.min(1,k/.82);
      const h=reduce?PH:grow*PH, y=BED+Math.floor(h/.14)*.14;
      P.plane.constant=y;
      P.gantry.position.y=y+1+(k>.82&&!reduce?(k-.82)*9:0);
      P.head.position.x=reduce?0:Math.sin(t*.0021*P.sp+P.off*9)*2.9;
      P.glow.visible=k<.82; P.glow.scale.setScalar(2+Math.sin(t*.012+P.off*20)*.5);
    }
    for(let i=0;i<DN;i++){ let y=dPos[i*3+1]+dSp[i]*.012; if(y>28) y=0; dPos[i*3+1]=y; dPos[i*3]+=Math.sin(t*.0004+i)*.004; }
    if(DN) dGeo.attributes.position.needsUpdate=true;
  }

  const clip=new THREE.Plane(new THREE.Vector3(0,-1,0),100);
  const mats=[];
  function mat(color,opt){ const mm=new THREE.MeshStandardMaterial(Object.assign({color,roughness:.7,metalness:0,clippingPlanes:[clip],clipShadows:true,side:THREE.DoubleSide},opt||{})); mm.userData.orig={color:new THREE.Color(color),roughness:mm.roughness,metalness:mm.metalness}; mats.push(mm); return mm; }
  // Echte Druckmodelle (aus den 3MF-Dateien reduziert), Farben je Filament für Licht im Browser abgestimmt
  const C={base:mat(0x1E1E1E,{roughness:.45})};
  const MODELS={
    figur:{url:'models/handwerker-farbe.glb',rot:-1.45,sockel:false,textured:true},
    drache:{url:'models/drache.glb',rot:Math.PI-1.45,sockel:false,textured:true}
  };

  const fig=new THREE.Group(); scene.add(fig);
  const box=(w,h,d)=>new THREE.BoxGeometry(w,h,d);
  // Runder schwarzer Sockel wie bei den gedruckten Figuren (der Drache bringt seinen eigenen mit)
  const sockel=new THREE.Mesh(new THREE.CylinderGeometry(5,5.15,.8,96),C.base); sockel.position.y=.4; sockel.castShadow=sockel.receiveShadow=true; fig.add(sockel);

  const loader=new THREE.GLTFLoader(), cache={};
  let current=null, ready=false, onReady=()=>{};
  function load(key,cb){
    if(cache[key]) return cb(cache[key]);
    const M=MODELS[key];
    loader.load(M.url,gltf=>{
      const model=gltf.scene;
      model.traverse(o=>{
        if(!o.isMesh) return;
        if(M.textured){
          // Textur-Modell (z. B. aus Tripo): Farbbild behalten, Schnittebene für die Druck-Animation dazu
          const tm=mat(0xffffff,{roughness:.75}); tm.map=o.material.map; tm.userData.map=tm.map; o.material=tm;
          if(!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
        } else {
          const k=parseInt((o.name.match(/(\d)$/)||[,1])[1],10)-1;
          o.geometry.computeVertexNormals();
          o.material=M.fil[k]||M.fil[1];
        }
        o.castShadow=true; o.receiveShadow=true;
      });
      // auf 15 cm Figurenhöhe bringen
      const b0=new THREE.Box3().setFromObject(model); model.scale.multiplyScalar(15/(b0.max.y-b0.min.y));
      // auf dem Sockel bzw. Boden mittig ausrichten
      const bb=new THREE.Box3().setFromObject(model), c=bb.getCenter(new THREE.Vector3());
      model.position.set(-c.x,(M.sockel?.8:0)-bb.min.y,-c.z);
      M.h=(M.sockel?.8:0)+(bb.max.y-bb.min.y);
      cache[key]=model; if(key==='figur'){ try{ echteFiguren(model); }catch(e){} } cb(model);
    },undefined,()=>{ stage.classList.add('is-error'); });
  }
  function show(key,print){
    load(key,model=>{ redrawUntil=performance.now()+1500;
      if(current) fig.remove(current);
      current=model; fig.add(model);
      const M=MODELS[key]; sockel.visible=M.sockel;
      const fin=document.querySelector('[data-finish][aria-pressed="true"]'); if(fin) mats.forEach(finishes[fin.dataset.finish]); FIG_H=M.h; rotY=M.rot; vel=0;
      document.querySelectorAll('[data-model]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.model===key)));
      if(!ready){ ready=true; onReady(); } else if(print) startPrint();
    });
  }
  document.querySelectorAll('[data-model]').forEach(b=>b.addEventListener('click',()=>show(b.dataset.model,true)));
  show('figur');

  // Druckdüse / Lage-Ring
  const ring=new THREE.Mesh(new THREE.TorusGeometry(5.8,.06,8,96),new THREE.MeshBasicMaterial({color:0xD5A34A}));
  ring.rotation.x=Math.PI/2; ring.visible=false; scene.add(ring);
  const nozzle=new THREE.Group(); nozzle.visible=false; scene.add(nozzle);
  const nz=new THREE.Mesh(new THREE.ConeGeometry(.35,.9,16),new THREE.MeshStandardMaterial({color:0xD5A34A,metalness:.8,roughness:.3})); nz.rotation.x=Math.PI; nozzle.add(nz);
  const nzb=new THREE.Mesh(box(1.4,1,1.4),new THREE.MeshStandardMaterial({color:0x3A3939,roughness:.5})); nzb.position.y=.9; nozzle.add(nzb);

  let FIG_H=15.8; let sizeCm=15, printing=false, pStart=0; const P_DUR=reduce?1:5200;
  function setHud(h){
    const k=Math.max(0,Math.min(1,h/FIG_H));
    $('hVal').textContent=(k*sizeCm).toFixed(1).replace('.',',');
    $('hOf').textContent='von '+sizeCm+' cm';
    $('hBar').style.setProperty('--p',(k*100).toFixed(1)+'%');
  }
  api.setSize=cm=>{sizeCm=cm; if(!printing) setHud(FIG_H);};

  const finishes={
    farbe:mm=>{mm.color.copy(mm.userData.orig.color);mm.roughness=mm.userData.orig.roughness;mm.metalness=mm.userData.orig.metalness;if(mm.userData.map){mm.map=mm.userData.map;mm.needsUpdate=true}},
    gold:mm=>{ if(mm===C.base){finishes.farbe(mm);return} if(mm.map){mm.map=null;mm.needsUpdate=true} mm.color.set(0xD5A34A);mm.roughness=.32;mm.metalness=.85},
    weiss:mm=>{ if(mm===C.base){finishes.farbe(mm);return} if(mm.map){mm.map=null;mm.needsUpdate=true} mm.color.set(0xF3F1ED);mm.roughness=.55;mm.metalness=0}
  };
  document.querySelectorAll('[data-finish]').forEach(b=>b.addEventListener('click',()=>{
    document.querySelectorAll('[data-finish]').forEach(x=>x.setAttribute('aria-pressed',x===b));
    mats.forEach(finishes[b.dataset.finish]);
  }));

  let rotY=Math.PI-.45, vel=0, dragging=false, lastX=0, idle=0;
  fig.rotation.y=rotY;
  stage.addEventListener('pointerdown',e=>{dragging=true;lastX=e.clientX;stage.setPointerCapture(e.pointerId)});
  stage.addEventListener('pointermove',e=>{ if(!dragging) return; const dx=e.clientX-lastX; lastX=e.clientX; vel=dx*.008; rotY+=vel; idle=0; $('hint').hidden=true; });
  const end=()=>{dragging=false}; stage.addEventListener('pointerup',end); stage.addEventListener('pointercancel',end);
  stage.addEventListener('keydown',e=>{ if(e.key==='ArrowLeft'||e.key==='ArrowRight'){ e.preventDefault(); vel=0; rotY+=e.key==='ArrowLeft'?-.25:.25; idle=0; } });
  let spinning=!reduce; const spinBtn=$('spinBtn');
  const setSpin=v=>{ spinning=v; spinBtn.setAttribute('aria-pressed',String(!v)); spinBtn.textContent=v?'Drehung anhalten':'Drehung starten'; };
  setSpin(spinning); spinBtn.onclick=()=>setSpin(!spinning);

  function startPrint(){ printing=true; pStart=performance.now(); ring.visible=nozzle.visible=true; $('printBtn').disabled=true; }
  $('printBtn').onclick=startPrint;
  clip.constant=0; setHud(0);  // bis das Modell geladen ist
  // Figur ist sofort ganz zu sehen. Ist die Bühne beim Laden schon im Bild, druckt sie sich einmal auf.
  const inView=()=>{ const r=stage.getBoundingClientRect(); return r.top<innerHeight*0.8 && r.bottom>innerHeight*0.2; };
  onReady=()=>{
    clip.constant=100; setHud(FIG_H);
    ['hint','readout','dock'].forEach(id=>$(id).hidden=false);
    stage$.classList.add('is-ready');
    setTimeout(()=>{ const f=$('fallback'); if(f) f.remove(); if(inView() && !reduce) startPrint(); }, 450);
  };

  // Die Kamera bleibt auf die Bühne ausgerichtet; gezeichnet wird der ganze Auftakt drumherum
  function resize(){
    const s=stage.getBoundingClientRect(), hr=hero.getBoundingClientRect(); if(!s.width||!s.height) return;
    renderer.setSize(hr.width,hr.height,false);
    cam.fov = s.width/s.height<.9 ? 36 : 30;
    cam.setViewOffset(s.width,s.height,hr.left-s.left,hr.top-s.top,hr.width,hr.height);
  }
  new ResizeObserver(resize).observe(stage); new ResizeObserver(resize).observe(hero); resize();

  let visible=true; new IntersectionObserver(es=>{visible=es[0].isIntersecting}).observe(hero);
  let last=performance.now(), drawnY=NaN, redrawUntil=0, tick=0;
  // Kamerafahrt: beim Scrollen schwenkt die Kamera in die Werkstatt, der Mauszeiger verschiebt den Blick leicht
  let sp=0, pmx=0, pmy=0, cs=0, cmx=0, cmy=0, heroH=hero.offsetHeight||1;
  if(!reduce){
    new ResizeObserver(()=>{ heroH=hero.offsetHeight||1; }).observe(hero);
    addEventListener('scroll',()=>{ sp=Math.min(1,Math.max(0,scrollY/heroH)); },{passive:true});
    if(matchMedia('(hover:hover) and (pointer:fine)').matches) hero.addEventListener('pointermove',e=>{ pmx=e.clientX/innerWidth-.5; pmy=e.clientY/innerHeight-.5; },{passive:true});
  }
  function kamera(){
    const d=Math.abs(sp-cs)+Math.abs(pmx-cmx)+Math.abs(pmy-cmy);
    cs+=(sp-cs)*.09; cmx+=(pmx-cmx)*.06; cmy+=(pmy-cmy)*.06;
    const a=cs*.5+cmx*.12, R=42-cs*10;
    cam.position.set(Math.sin(a)*R, 9+cs*8-cmy*1.6, Math.cos(a)*R); cam.lookAt(0,8-cs*1.5,0);
    return d>.0006;
  }
  const wake=()=>{ redrawUntil=performance.now()+1500; };
  stage.addEventListener('pointerdown',wake); $('dock').addEventListener('click',wake); new ResizeObserver(wake).observe(stage); wake();
  function loop(t){
    requestAnimationFrame(loop);
    const dt=Math.min(.05,(t-last)/1000); last=t;
    if(!visible || document.hidden) return;
    if(!dragging){ vel*=.93; rotY+=vel; idle+=dt; if(spinning && idle>.6) rotY+=dt*.3; }
    // Steht die Figur still, läuft nur die Werkstatt: dann reicht jedes zweite Bild
    const faehrt=kamera();
    if(!faehrt && !printing && !dragging && t>redrawUntil && Math.abs(rotY-drawnY)<1e-4){ if(reduce || (++tick&1)) return; }
    werkstatt(t);
    drawnY=rotY;
    fig.rotation.y=rotY;
    if(printing){
      const k=Math.min(1,(t-pStart)/P_DUR), e=k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;
      const layered=Math.floor((.02+e*(FIG_H+.4))/.12)*.12; clip.constant=layered;
      ring.position.y=layered; nozzle.position.y=layered+.45;
      nozzle.position.x=Math.sin(t*.012)*3.2; nozzle.position.z=Math.cos(t*.017)*2.4;
      setHud(layered);
      if(k>=1){ printing=false; clip.constant=100; ring.visible=nozzle.visible=false; $('printBtn').disabled=false; setHud(FIG_H); }
    }
    renderer.render(scene,cam);
  }
  requestAnimationFrame(loop);
  return api;
}

/* Nachladen: Desktop nach dem Laden im Leerlauf; Handy nach der ersten Berührung oder spätestens nach 4 s.
   Bei aktiviertem Datensparmodus erst, wenn die Bühne angetippt wird. */
(function(){
  const stage=$('stage'); if(!stage) return;
  let started=false;
  const add=src=>new Promise((res,rej)=>{ const sc=document.createElement('script'); sc.src=src; sc.onload=res; sc.onerror=rej; document.body.appendChild(sc); });
  const start=()=>{ if(started) return; started=true; add('js/three.min.js').then(()=>add('js/GLTFLoader.js')).then(initStudio).catch(()=>{}); };
  const idle=cb=>('requestIdleCallback' in window)?requestIdleCallback(cb,{timeout:2000}):setTimeout(cb,300);
  const saveData=navigator.connection && navigator.connection.saveData;
  const mobile=matchMedia('(max-width:900px)').matches;
  const onLoad=()=>{
    if(saveData){ stage.addEventListener('pointerdown',start,{once:true}); return; }
    if(mobile){ ['pointerdown','touchstart','scroll','keydown'].forEach(ev=>addEventListener(ev,()=>idle(start),{once:true,passive:true})); setTimeout(()=>idle(start),4000); }
    else idle(start);
  };
  if(document.readyState==='complete') onLoad(); else addEventListener('load',onLoad,{once:true});
})();

})();

// Rondell mit Produktbeispielen: Pfeile, sanftes Weiterlaufen, Pause bei Berührung
document.querySelectorAll('[data-rondell]').forEach(r=>{
  const reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const track=r.querySelector('.rondell__track'), nav=r.querySelector('.rondell__nav'); if(!track||!nav) return;
  const btns=[...nav.querySelectorAll('button')], max=()=>track.scrollWidth-track.clientWidth;
  const step=()=>{ const c=track.firstElementChild; return c ? c.getBoundingClientRect().width+parseFloat(getComputedStyle(track).columnGap||0) : track.clientWidth; };
  const go=d=>track.scrollBy({left:d*step()*Math.max(1,Math.floor(track.clientWidth/step())),behavior:reduce?'auto':'smooth'});
  const sync=()=>{ btns[0].disabled=track.scrollLeft<=2; btns[1].disabled=track.scrollLeft>=max()-2; nav.hidden=max()<=2; };
  btns.forEach(b=>b.addEventListener('click',()=>{ stop(); go(+b.dataset.dir); }));
  track.addEventListener('scroll',sync,{passive:true}); addEventListener('resize',sync); sync();
  let timer=0, seen=false; const stop=()=>{ clearInterval(timer); timer=0; };
  const start=()=>{ if(reduce||timer||!seen) return; timer=setInterval(()=>{ if(track.scrollLeft>=max()-2) track.scrollTo({left:0,behavior:'smooth'}); else track.scrollBy({left:step(),behavior:'smooth'}); },3800); };
  ['pointerenter','pointerdown','focusin','touchstart'].forEach(ev=>r.addEventListener(ev,stop,{passive:true}));
  r.addEventListener('pointerleave',e=>{ if(e.pointerType==='mouse') start(); });
  if('IntersectionObserver' in window) new IntersectionObserver(es=>es.forEach(e=>{ seen=e.isIntersecting; seen?start():stop(); }),{threshold:.4}).observe(r);
});

// Preisleiste am unteren Rand (Handy): sichtbar, solange die Zusammenfassung nicht im Bild ist
(function(){ const bar=document.getElementById('calcBar'), sum=document.getElementById('calcSum'); if(!bar||!sum||!('IntersectionObserver' in window)) return;
  bar.hidden=false;
  new IntersectionObserver(es=>es.forEach(e=>bar.classList.toggle('is-off',e.isIntersecting)),{threshold:.15}).observe(sum);
})();

/* Startseite: Versprechen füllt sich beim Scrollen Wort für Wort */
(function(){ const el=document.querySelector('[data-fill]'); if(!el) return; const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const words=el.textContent.trim().split(/\s+/); el.setAttribute('aria-label',words.join(' '));
  el.innerHTML=words.map(w=>'<span class="w" aria-hidden="true">'+w+'</span>').join(' ');
  const ws=[...el.children], n=ws.length; let pend=false;
  const paint=()=>{ pend=false; const r=el.getBoundingClientRect(), vh=innerHeight; if(r.bottom<-vh||r.top>vh*2) return;
    const p=Math.min(1,Math.max(0,(vh*.82-r.top)/(r.height+vh*.32))), k=p*(n+3);
    ws.forEach((w,i)=>{ w.classList.toggle('on',reduce||i<k-3); w.classList.toggle('edge',!reduce&&i>=k-3&&i<k); }); };
  addEventListener('scroll',()=>{ if(!pend){ pend=true; requestAnimationFrame(paint); } },{passive:true}); addEventListener('resize',paint); paint();
})();

/* Startseite: Zahl zählt hoch, sobald die Karte zu sehen ist */
(function(){ if(matchMedia('(prefers-reduced-motion: reduce)').matches||!('IntersectionObserver' in window)) return;
  document.querySelectorAll('[data-count]').forEach(el=>{ const to=Number(el.dataset.count);
    new IntersectionObserver((es,io)=>{ if(!es[0].isIntersecting) return; io.disconnect(); const t0=performance.now();
      const step=t=>{ const p=Math.min(1,(t-t0)/1200); el.textContent=Math.round(to*(1-Math.pow(1-p,3))); if(p<1) requestAnimationFrame(step); }; requestAnimationFrame(step);
    },{threshold:.6}).observe(el); });
})();


/* ---------- Laufband: zieht durch, Scrollen schiebt es an ---------- */
document.querySelectorAll('[data-lauf]').forEach(el=>{
  if(matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  el.innerHTML+=el.innerHTML;
  let w=0, x=0, last=0, vis=false, ly=scrollY, schub=0;
  const mess=()=>{ w=el.scrollWidth/2; }; mess(); addEventListener('resize',mess); if(document.fonts&&document.fonts.ready) document.fonts.ready.then(mess);
  function step(t){ if(!vis) return; const dt=last?Math.min(50,t-last):16; last=t;
    const dy=scrollY-ly; ly=scrollY; schub+=(dy*.8-schub)*.18;
    x+=dt*.055+schub; if(w){ x%=w; if(x<0) x+=w; }
    el.style.transform='translate3d('+(-x).toFixed(1)+'px,0,0) skewX('+Math.max(-8,Math.min(8,-schub*.35)).toFixed(2)+'deg)';
    requestAnimationFrame(step); }
  new IntersectionObserver(e=>{ const v=e[0].isIntersecting; if(v&&!vis){ vis=true; last=0; ly=scrollY; requestAnimationFrame(step); } vis=v; }).observe(el.parentNode);
});

/* ---------- Kacheln: neigen sich zum Zeiger, Lichtreflex wandert mit ---------- */
if(matchMedia('(hover:hover) and (pointer:fine)').matches && !matchMedia('(prefers-reduced-motion:reduce)').matches){
  document.querySelectorAll('.tile,.pcard').forEach(el=>{
    let pend=false, ex=0, ey=0;
    el.addEventListener('pointermove',e=>{ ex=e.clientX; ey=e.clientY; if(pend) return; pend=true;
      requestAnimationFrame(()=>{ pend=false; const r=el.getBoundingClientRect(), fx=(ex-r.left)/r.width, fy=(ey-r.top)/r.height;
        el.style.transform='perspective(1100px) rotateX('+((.5-fy)*7).toFixed(2)+'deg) rotateY('+((fx-.5)*7).toFixed(2)+'deg) translateZ(0)';
        el.style.setProperty('--gx',(fx*100).toFixed(1)+'%'); el.style.setProperty('--gy',(fy*100).toFixed(1)+'%'); el.classList.add('is-tilt'); }); },{passive:true});
    el.addEventListener('pointerleave',()=>{ el.style.transform=''; el.classList.remove('is-tilt'); });
  });
}

/* ---------- Schlussbalken: goldene Filamentbahnen fließen durchs Bild ---------- */
document.querySelectorAll('canvas[data-fliess]').forEach(cv=>{
  const still=matchMedia('(prefers-reduced-motion:reduce)').matches, x=cv.getContext('2d'); if(!x) return;
  let W=0, H=0, vis=false, n=0; const dpr=Math.min(1.5,devicePixelRatio||1);
  const size=()=>{ const r=cv.getBoundingClientRect(); W=r.width; H=r.height; cv.width=Math.round(W*dpr); cv.height=Math.round(H*dpr); x.setTransform(dpr,0,0,dpr,0,0); if(still) draw(0); };
  function draw(t){
    x.clearRect(0,0,W,H); const N=W<700?16:30;
    for(let i=0;i<N;i++){
      const f=i/(N-1), base=H*(.08+f*.84), amp=H*.09;
      const y=px=>base+Math.sin(px*.0042+t*.00045+i*.55)*amp+Math.sin(px*.011-t*.0007+i*1.3)*amp*.35;
      x.beginPath(); for(let px=-20;px<=W+20;px+=22){ const yy=y(px); px<0?x.moveTo(px,yy):x.lineTo(px,yy); }
      x.strokeStyle='rgba(213,163,74,'+(.07+.2*Math.abs(Math.sin(i*1.7))).toFixed(3)+')'; x.lineWidth=1.1; x.stroke();
      if(i%3===0){ const hx=((t*.05*(1+f)+i*173)%(W+200))-100, hy=y(hx), g=x.createRadialGradient(hx,hy,0,hx,hy,26);
        g.addColorStop(0,'rgba(255,214,140,.9)'); g.addColorStop(.25,'rgba(213,163,74,.35)'); g.addColorStop(1,'rgba(213,163,74,0)'); x.fillStyle=g; x.fillRect(hx-26,hy-26,52,52); }
    }
  }
  function step(t){ if(!vis) return; if((n++&1)===0) draw(t); requestAnimationFrame(step); }
  new ResizeObserver(size).observe(cv); size();
  if(!still) new IntersectionObserver(e=>{ const v=e[0].isIntersecting; if(v&&!vis){ vis=true; requestAnimationFrame(step); } vis=v; }).observe(cv);
});
