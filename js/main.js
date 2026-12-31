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
  rabatt:0.10,   // jeder eingegebene Rabattcode zieht 10 % vom Richtpreis ab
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
    const voll=grundpreis(motiv,mm)+(name?PREISE.name:0)+items*PREISE.gegenstand;
    const code=$('calcCode').value.trim().toUpperCase();
    const preis=code?Math.round(voll*(1-PREISE.rabatt)*100)/100:voll;
    return {motiv, haus, mm, name, items, preis, voll, code, lief:LIEFERUNG[calc.elements.lieferung.value], groesse:haus?'bis 200 × 200 mm':mm+' mm'};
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
    $('calcRabatt').hidden=!s.code; $('calcOld').textContent=euro(s.voll);
    $('sumCodeRow').hidden=!s.code; $('sumCode').textContent=s.code+' (−10 %)';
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
      'Richtpreis laut Website: ab '+euro(s.preis)+' €'+(s.code?' (mit 10 % Rabatt, statt '+euro(s.voll)+' €)':''),
      'Rabattcode: '+(s.code||'–'),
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
  let pr=Math.min(matchMedia('(max-width:900px)').matches?1.25:1.35, window.devicePixelRatio||1);
  renderer.setPixelRatio(pr);
  renderer.setClearColor(0x000000,0);
  renderer.shadowMap.enabled=true; renderer.shadowMap.type=THREE.PCFSoftShadowMap;
  renderer.localClippingEnabled=true;
  renderer.outputEncoding=THREE.sRGBEncoding;
  // Die Zeichenfläche liegt hinter dem ganzen Auftakt: vorn die Figur, dahinter die Werkstatt
  const hero=stage.closest('.hero')||stage;
  renderer.domElement.className='hero__gl'; renderer.domElement.setAttribute('aria-hidden','true');
  hero.insertBefore(renderer.domElement, hero.querySelector('.hero__in'));
  const scene=new THREE.Scene();
  scene.fog=new THREE.Fog(0xF3F1ED,150,520);
  const cam=new THREE.PerspectiveCamera(30,1,.5,600); cam.position.set(0,9,42); cam.lookAt(0,8,0);

  scene.add(new THREE.HemisphereLight(0xfff4e0,0x8a8070,.8));
  const key=new THREE.DirectionalLight(0xffe2b0,1.1); key.position.set(-12,22,10); key.castShadow=true; key.shadow.mapSize.set(1024,1024);
  Object.assign(key.shadow.camera,{left:-18,right:18,top:22,bottom:-8,far:80}); key.shadow.bias=-.0005; key.shadow.radius=6; scene.add(key);
  const fill=new THREE.DirectionalLight(0xffffff,.55); fill.position.set(12,10,18); scene.add(fill);
  const rim=new THREE.PointLight(0xD5A34A,1.1,60); rim.position.set(8,14,-12); scene.add(rim);

  // Boden: nur der Schatten, die Fläche ist der Marmor der Seite
  const table=new THREE.Mesh(new THREE.CircleGeometry(30,64),new THREE.ShadowMaterial({opacity:.16}));
  table.rotation.x=-Math.PI/2; table.receiveShadow=true; scene.add(table);

  /* ---------- Werkstatt im Hintergrund ----------
     Maßstab 1 Einheit = 1 cm: vorn steht die 15-cm-Figur, dahinter echte Druckergrößen (38 cm breit).
     Wie bei geschlossenen Druckern bleibt der Druckkopf oben, das Druckbett fährt Schicht für Schicht nach unten. */
  const shop=new THREE.Group(); scene.add(shop);
  const printers=[];
  const klein=matchMedia('(max-width:900px)').matches;
  const softTex=(function(){ const c=document.createElement('canvas'); c.width=c.height=64; const x=c.getContext('2d'), g=x.createRadialGradient(32,32,0,32,32,32);
    g.addColorStop(0,'rgba(255,255,255,1)'); g.addColorStop(.35,'rgba(255,255,255,.55)'); g.addColorStop(1,'rgba(255,255,255,0)'); x.fillStyle=g; x.fillRect(0,0,64,64); return new THREE.CanvasTexture(c); })();
  // Spiegelungen für Metall und Glas: kleines Lichtstudio, einmal vorberechnet
  let env=null;
  if(!klein) try{ const pg=new THREE.PMREMGenerator(renderer), es=new THREE.Scene(), bm=c=>new THREE.MeshBasicMaterial({color:c,side:THREE.DoubleSide});
    es.add(new THREE.Mesh(new THREE.BoxGeometry(120,120,120),new THREE.MeshBasicMaterial({color:0x8f8a82,side:THREE.BackSide})));
    const l1=new THREE.Mesh(new THREE.PlaneGeometry(70,40),bm(0xffffff)); l1.position.set(0,55,0); l1.rotation.x=Math.PI/2; es.add(l1);
    const l2=new THREE.Mesh(new THREE.PlaneGeometry(40,70),bm(0xffe0a8)); l2.position.set(-58,10,0); l2.rotation.y=Math.PI/2; es.add(l2);
    const l3=new THREE.Mesh(new THREE.PlaneGeometry(30,50),bm(0xffffff)); l3.position.set(58,20,20); l3.rotation.y=-Math.PI/2; es.add(l3);
    env=pg.fromScene(es,.03).texture; pg.dispose(); }catch(e){}
  // Goldstaub, der langsam durch die Werkstatt steigt
  const DN=reduce?0:(klein?70:220), dPos=new Float32Array(DN*3), dSp=new Float32Array(DN);
  for(let i=0;i<DN;i++){ dPos[i*3]=-130+Math.random()*190; dPos[i*3+1]=Math.random()*52; dPos[i*3+2]=-150+Math.random()*170; dSp[i]=.35+Math.random()*.9; }
  const dGeo=new THREE.BufferGeometry(); dGeo.setAttribute('position',new THREE.BufferAttribute(dPos,3));
  const dust=new THREE.Points(dGeo,new THREE.PointsMaterial({size:1.1,map:softTex,color:0xD5A34A,transparent:true,opacity:.65,depthWrite:false}));
  dust.frustumCulled=false; scene.add(dust);

  const PW=38, BASE=7, KAMMER=36, NZ=BASE+KAMMER-7, PH=20;   // Breite, Sockel, Druckraum, Düsenhöhe, Druckhöhe
  (function(){
    const G=(w,h,d)=>new THREE.BoxGeometry(w,h,d), S=(o)=>new THREE.MeshStandardMaterial(Object.assign({envMap:env},o));
    const lack=S({color:0x242323,roughness:.42,metalness:.35,envMapIntensity:.9});
    const innen=S({color:0x343231,roughness:.8,envMapIntensity:.3});
    const stahl=S({color:0xb9b6b0,roughness:.22,metalness:.9,envMapIntensity:1.1});
    const gold=S({color:0xD5A34A,roughness:.28,metalness:.85,envMapIntensity:1.2});
    const pei=S({color:0x3a3938,roughness:.6,metalness:.3,envMapIntensity:.5});
    const glas=S({color:0xffffff,roughness:.04,metalness:0,transparent:true,opacity:.13,depthWrite:false,envMapIntensity:1.6});
    const flansch=S({color:0x2c2b2b,roughness:.35,transparent:true,opacity:.72,envMapIntensity:.8});
    const led=new THREE.MeshBasicMaterial({color:0xfff0cf});
    const schlauch=S({color:0xf4f2ee,roughness:.4});
    // Anzeige: dunkles Feld mit Fortschrittsbalken
    const scr=(function(){ const c=document.createElement('canvas'); c.width=160; c.height=96; const x=c.getContext('2d');
      x.fillStyle='#141313'; x.fillRect(0,0,160,96); x.fillStyle='#D5A34A'; x.fillRect(14,14,54,8); x.fillStyle='#6b6862'; x.fillRect(14,32,96,5); x.fillRect(14,44,70,5);
      x.fillStyle='#3a3938'; x.fillRect(14,70,132,8); x.fillStyle='#D5A34A'; x.fillRect(14,70,84,8); return new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(c)}); })();
    const schatten=new THREE.MeshBasicMaterial({map:softTex,color:0x1e1e1e,transparent:true,opacity:.34,depthWrite:false});
    const H=BASE+KAMMER, top=H+1.2, h2=PW/2-1.1;
    const gSockel=G(PW,BASE,PW), gPfosten=G(2.2,KAMMER,2.2), gDeckel=G(PW,2.4,PW), gRueck=G(PW-2.4,KAMMER,.8), gSeite=G(.4,KAMMER-1,PW-4), gTuer=G(PW-4,KAMMER-1,.4),
          gGriff=G(.9,9,1.2), gLed=G(PW-8,.7,1), gAnz=new THREE.PlaneGeometry(11,6.6), gKnopf=new THREE.CylinderGeometry(1.3,1.3,1,20), gFuss=new THREE.CylinderGeometry(1.6,1.9,1.2,14),
          gBett=G(27,.8,27), gTraeger=G(30,1.6,6), gSpindel=new THREE.CylinderGeometry(.55,.55,KAMMER-2,10), gSchiene=G(PW-5,1.5,1.5), gLaengs=G(1.5,1.5,PW-5),
          gKopf=G(5.5,5,5), gKopfGold=G(5.7,.8,5.2), gDuese=new THREE.ConeGeometry(.9,1.6,14), gSchatten=new THREE.PlaneGeometry(84,74),
          gFl=new THREE.CylinderGeometry(10,10,.7,40), gFil=new THREE.CylinderGeometry(8.4,8.4,6,40), gNabe=new THREE.CylinderGeometry(2.6,2.6,7.6,20), gArm=G(1.6,1.6,9),
          gPFuss=new THREE.CylinderGeometry(4.6,4.8,1.4,28), gPKoerper=new THREE.CylinderGeometry(2.6,3.4,10,20), gPKopf=new THREE.SphereGeometry(3.4,20,14);
    const farben=[0xD5A34A,0xF3F1ED,0xb8674a,0x4d6b8a,0x7d9a6a,0xe9e2d2];
    function drucker(x,z,ry,i){
      const g=new THREE.Group(); g.position.set(x,0,z); g.rotation.y=ry;
      const add=(geo,m,px,py,pz,par)=>{ const o=new THREE.Mesh(geo,m); o.position.set(px,py,pz); (par||g).add(o); return o; };
      const sh=add(gSchatten,schatten,2,.06,2); sh.rotation.x=-Math.PI/2;
      [[-15,-15],[15,-15],[-15,15],[15,15]].forEach(c=>add(gFuss,lack,c[0],.6,c[1]));
      add(gSockel,lack,0,1.2+BASE/2,0);
      const a=add(gAnz,scr,-9,1.2+BASE/2,PW/2+.06); a.scale.setScalar(.82);
      const kn=add(gKnopf,gold,6,1.2+BASE/2,PW/2+.4); kn.rotation.x=Math.PI/2;
      [[-h2,-h2],[h2,-h2],[-h2,h2],[h2,h2]].forEach(c=>add(gPfosten,lack,c[0],1.2+BASE+KAMMER/2,c[1]));
      add(gDeckel,lack,0,top+KAMMER-1+1.2-.0,0).position.y=1.2+H+1.2;
      add(gRueck,innen,0,1.2+BASE+KAMMER/2,-h2);
      add(gSeite,glas,-h2,1.2+BASE+KAMMER/2,0); add(gSeite,glas,h2,1.2+BASE+KAMMER/2,0); add(gTuer,glas,0,1.2+BASE+KAMMER/2,h2);
      add(gGriff,stahl,PW/2-5,1.2+BASE+KAMMER/2,h2+.7);
      add(gLed,led,0,1.2+H-.6,h2-2.4);
      add(gSpindel,stahl,-13,1.2+BASE+KAMMER/2,-14); add(gSpindel,stahl,13,1.2+BASE+KAMMER/2,-14);
      // Druckbett fährt nach unten, das Werkstück wächst an der festen Düsenhöhe
      const bett=new THREE.Group(); g.add(bett);
      add(gBett,pei,0,-.4,0,bett); add(gTraeger,lack,0,-1.6,-11,bett);
      const plane=new THREE.Plane(new THREE.Vector3(0,-1,0),NZ+1.2);
      const col=farben[i%farben.length];
      const pm=new THREE.MeshStandardMaterial({color:col,roughness:.5,emissive:col,emissiveIntensity:.16,clippingPlanes:[plane],side:THREE.DoubleSide});
      const stand=[add(gPFuss,pm,0,.7,0,bett),add(gPKoerper,pm,0,6.4,0,bett),add(gPKopf,pm,0,14,0,bett)];
      // Gestell mit Druckkopf
      const bruecke=new THREE.Group(); bruecke.position.y=1.2+NZ+5.2; g.add(bruecke);
      add(gLaengs,stahl,-h2+2.6,1.2+NZ+5.2,0); add(gLaengs,stahl,h2-2.6,1.2+NZ+5.2,0);
      add(gSchiene,stahl,0,0,0,bruecke);
      const head=new THREE.Group(); bruecke.add(head);
      add(gKopf,lack,0,-1.6,0,head); add(gKopfGold,gold,0,-.2,0,head);
      const dz=add(gDuese,gold,0,-4.6,0,head); dz.rotation.x=Math.PI;
      const glow=new THREE.Sprite(new THREE.SpriteMaterial({map:softTex,color:0xffa52e,transparent:true,opacity:.95,depthWrite:false})); glow.position.y=-5.3; head.add(glow);
      // Filamentrolle seitlich, Schlauch zum Druckkopf
      const rolle=new THREE.Group(); rolle.position.set(PW/2+5.6,1.2+BASE+24,-4); g.add(rolle);
      const fm=S({color:col,roughness:.55,envMapIntensity:.4});
      [[gFl,flansch,-3.4],[gFl,flansch,3.4],[gFil,fm,0],[gNabe,lack,0]].forEach(q=>{ const o=add(q[0],q[1],q[2],0,0,rolle); o.rotation.z=Math.PI/2; });
      add(gArm,lack,PW/2+1,1.2+BASE+24,-4).rotation.y=Math.PI/2;
      const kurve=new THREE.CatmullRomCurve3([new THREE.Vector3(PW/2+5.6,1.2+BASE+33,-4),new THREE.Vector3(PW/2+3,1.2+H+9,-3),new THREE.Vector3(6,1.2+H+10,0),new THREE.Vector3(0,1.2+H+2,0)]);
      add(new THREE.TubeGeometry(kurve,24,.42,6,false),schlauch,0,0,0);
      shop.add(g);
      printers.push({plane,bett,bruecke,head,glow,rolle,g,pm,stand,off:(i*.41+.12)%1,dur:16+i*2.6,sp:.9+i*.21});
    }
    [[-124,-150,.22],[-73,-158,.1],[-25,-150,.04],[32,-156,-.14]].forEach((q,i)=>drucker(q[0],q[1],q[2],i));
  })();
  // Sobald die echte Figur geladen ist, drucken die Drucker sie einfarbig nach
  function echteFiguren(model){
    (klein?[2,3]:[1,2,3]).forEach(i=>{ const P=printers[i]; if(!P) return;
      const c=model.clone(true); c.traverse(o=>{ if(o.isMesh){ o.material=P.pm; o.castShadow=o.receiveShadow=false; } });
      const w=new THREE.Group(); w.add(c); w.scale.setScalar(PH/15); w.rotation.y=-.9+i*.8;
      P.stand.forEach(o=>{o.visible=false}); P.bett.add(w); });
  }
  function werkstatt(t){
    for(const P of printers){
      const k=((t/1000/P.dur)+P.off)%1, grow=Math.min(1,k/.8), fertig=k>.8&&!reduce;
      const h=reduce?PH:Math.floor(grow*PH/.2)*.2;
      P.bett.position.y=1.2+NZ-h-(fertig?Math.min(1,(k-.8)/.06)*3:0);
      if(!reduce){ P.head.position.x=fertig?-11:Math.sin(t*.0023*P.sp+P.off*9)*7.5; P.bruecke.position.z=fertig?-12:Math.cos(t*.0017*P.sp+P.off*5)*6.5; P.rolle.rotation.x=fertig?P.rolle.rotation.x:-t*.0006*P.sp; }
      P.glow.visible=!fertig; P.glow.scale.setScalar(4.6+Math.sin(t*.012+P.off*20)*1.1);
    }
    for(let i=0;i<DN;i++){ let y=dPos[i*3+1]+dSp[i]*.02; if(y>52) y=0; dPos[i*3+1]=y; dPos[i*3]+=Math.sin(t*.0004+i)*.007; }
    if(DN) dGeo.attributes.position.needsUpdate=true;
  }

  const clip=new THREE.Plane(new THREE.Vector3(0,-1,0),100);
  const mats=[];
  function mat(color,opt){ const mm=new THREE.MeshStandardMaterial(Object.assign({color,roughness:.7,metalness:0,clippingPlanes:[clip],clipShadows:true,side:THREE.DoubleSide},opt||{})); mm.userData.orig={color:new THREE.Color(color),roughness:mm.roughness,metalness:mm.metalness}; mats.push(mm); return mm; }
  // Echte Druckmodelle (aus den 3MF-Dateien reduziert), Farben je Filament für Licht im Browser abgestimmt
  const C={base:mat(0x1E1E1E,{roughness:.45})};
  const MODELS={
    figur:{url:matchMedia('(max-width:900px)').matches?'models/handwerker-farbe-m.glb':'models/handwerker-farbe.glb',rot:-1.45,sockel:false,textured:true},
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
  let last=performance.now(), drawnY=NaN, redrawUntil=0, tick=0, fAvg=17, fPrev=last, fN=0, warm=last+2500;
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
    // Qualität passt sich an: wird ein Bild zu langsam, sinkt erst die Auflösung, dann fallen Schatten und Staub weg
    if(t>warm){ fAvg+=((t-fPrev)-fAvg)*.05; if(++fN>50 && fAvg>24){ fN=0; fAvg=17;
        if(pr>.76){ pr=Math.max(.75,pr-.25); renderer.setPixelRatio(pr); resize(); }
        else if(renderer.shadowMap.enabled){ renderer.shadowMap.enabled=false; key.castShadow=false; dust.visible=false; } } }
    fPrev=t;
    const faehrt=kamera();
    if(!faehrt && !printing && !dragging && t>redrawUntil && Math.abs(rotY-drawnY)<1e-4){ if(reduce) return; }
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
  requestAnimationFrame(()=>hero.classList.add('has-gl'));   // Werkstatt zeigt sich sofort, die Figur folgt
  return api;
}

/* three.js und Modell laden sofort mit (im Seitenkopf vorgeladen).
   Bei aktiviertem Datensparmodus erst, wenn die Bühne angetippt wird. */
(function(){
  const stage=$('stage'); if(!stage) return;
  let started=false;
  const add=src=>new Promise((res,rej)=>{ const sc=document.createElement('script'); sc.src=src; sc.onload=res; sc.onerror=rej; document.body.appendChild(sc); });
  const start=()=>{ if(started) return; started=true; add('js/three.min.js').then(()=>add('js/GLTFLoader.js')).then(initStudio).catch(()=>{}); };
  const idle=cb=>('requestIdleCallback' in window)?requestIdleCallback(cb,{timeout:2000}):setTimeout(cb,300);
  const saveData=navigator.connection && navigator.connection.saveData;
  const mobile=matchMedia('(max-width:900px)').matches;
  // Sofort starten: Werkstatt und Figur gehören zum ersten Eindruck. Nur im Datensparmodus wartet die Bühne auf einen Tipp.
  if(saveData){ stage.addEventListener('pointerdown',start,{once:true}); return; }
  // erst das erste Bild der Seite zeigen, dann die 3D-Szene aufbauen
  requestAnimationFrame(()=>setTimeout(start,0));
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
  document.querySelectorAll('.tile,.pcard,.lz-card').forEach(el=>{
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


/* ---------- Laser & Druck: der Laser graviert den eingegebenen Text Zeile für Zeile ---------- */
(function(){
  const $=id=>document.getElementById(id);
  const cv=$('laser'); if(!cv) return; const x=cv.getContext('2d'); if(!x) return;
  const still=matchMedia('(prefers-reduced-motion:reduce)').matches;
  const inp=$('laserText'), stat=$('laserState'), chips=document.querySelectorAll('[data-mat]');
  const MATS={holz:{name:'Holz',ink:'#4a2a10'}, schiefer:{name:'Schiefer',ink:'#d9dcde'}, leder:{name:'Leder',ink:'#2b1708'}}, FOLGE=['holz','schiefer','leder'];
  const DAUER=5200, HALT=2600;
  let mat='holz', W=0, H=0, d=1, bg, ink, mk, burn, md=null, P, by0=0, by1=0, t0=0, py=0, vis=false, fertig=false, auto=true, funken=[], raf=0;
  const neu=()=>{ const c=document.createElement('canvas'); c.width=W; c.height=H; return c; };
  const rr=(c,x0,y0,w,h,r)=>{ c.beginPath(); c.moveTo(x0+r,y0); c.arcTo(x0+w,y0,x0+w,y0+h,r); c.arcTo(x0+w,y0+h,x0,y0+h,r); c.arcTo(x0,y0+h,x0,y0,r); c.arcTo(x0,y0,x0+w,y0,r); c.closePath(); };
  let seed=7; const rnd=()=>{ seed=(seed*16807)%2147483647; return seed/2147483647; };
  function grund(){
    bg=neu(); const c=bg.getContext('2d'); seed=11+FOLGE.indexOf(mat)*97;
    P={x:W*.09,y:H*.24,w:W*.82,h:H*.56}; const r=(mat==='schiefer'?8:26)*d;
    c.save(); c.shadowColor='rgba(30,30,30,.35)'; c.shadowBlur=34*d; c.shadowOffsetY=18*d; rr(c,P.x,P.y,P.w,P.h,r); c.fillStyle='#000'; c.fill(); c.restore();
    c.save(); rr(c,P.x,P.y,P.w,P.h,r); c.clip();
    const g=c.createLinearGradient(P.x,P.y,P.x+P.w,P.y+P.h);
    if(mat==='holz'){ g.addColorStop(0,'#e3c193'); g.addColorStop(.55,'#d0a872'); g.addColorStop(1,'#bf935b'); c.fillStyle=g; c.fillRect(P.x,P.y,P.w,P.h);
      for(let i=0;i<70;i++){ const y0=P.y+rnd()*P.h, a=(2+rnd()*7)*d, f=.004+rnd()*.006, ph=rnd()*6; c.beginPath();
        for(let px=P.x;px<=P.x+P.w;px+=8*d){ const yy=y0+Math.sin(px*f/d+ph)*a; px===P.x?c.moveTo(px,yy):c.lineTo(px,yy); }
        c.strokeStyle='rgba(120,78,36,'+(.06+rnd()*.16).toFixed(3)+')'; c.lineWidth=(.6+rnd()*1.4)*d; c.stroke(); }
    } else if(mat==='schiefer'){ g.addColorStop(0,'#4a4e52'); g.addColorStop(.5,'#34373a'); g.addColorStop(1,'#25272a'); c.fillStyle=g; c.fillRect(P.x,P.y,P.w,P.h);
      for(let i=0;i<2600;i++){ c.fillStyle=rnd()<.5?'rgba(255,255,255,.05)':'rgba(0,0,0,.16)'; c.fillRect(P.x+rnd()*P.w,P.y+rnd()*P.h,(1+rnd()*2)*d,(1+rnd()*2)*d); }
      for(let i=0;i<9;i++){ c.beginPath(); const y0=P.y+rnd()*P.h; c.moveTo(P.x,y0); c.bezierCurveTo(P.x+P.w*.3,y0+(rnd()-.5)*60*d,P.x+P.w*.7,y0+(rnd()-.5)*60*d,P.x+P.w,y0+(rnd()-.5)*40*d); c.strokeStyle='rgba(255,255,255,.05)'; c.lineWidth=(1+rnd()*3)*d; c.stroke(); }
    } else { g.addColorStop(0,'#a36b40'); g.addColorStop(.6,'#8a5733'); g.addColorStop(1,'#744627'); c.fillStyle=g; c.fillRect(P.x,P.y,P.w,P.h);
      for(let i=0;i<3200;i++){ c.fillStyle=rnd()<.5?'rgba(255,230,200,.05)':'rgba(40,20,8,.12)'; c.fillRect(P.x+rnd()*P.w,P.y+rnd()*P.h,(1+rnd()*1.6)*d,(1+rnd()*1.6)*d); }
      c.setLineDash([9*d,7*d]); c.lineWidth=2*d; c.strokeStyle='rgba(245,226,196,.75)'; rr(c,P.x+14*d,P.y+14*d,P.w-28*d,P.h-28*d,16*d); c.stroke(); c.setLineDash([]); }
    const hl=c.createLinearGradient(0,P.y,0,P.y+P.h); hl.addColorStop(0,'rgba(255,255,255,.22)'); hl.addColorStop(.12,'rgba(255,255,255,0)'); hl.addColorStop(.9,'rgba(0,0,0,0)'); hl.addColorStop(1,'rgba(0,0,0,.18)'); c.fillStyle=hl; c.fillRect(P.x,P.y,P.w,P.h);
    c.restore();
  }
  function motiv(){
    mk=neu(); const c=mk.getContext('2d'), txt=(inp.value.trim()||'Dein Name').toUpperCase(), cx=P.x+P.w/2, cy=P.y+P.h/2;
    let fs=P.h*.4; c.textAlign='center'; c.textBaseline='alphabetic'; c.fillStyle='#000';
    const font=s=>'700 '+s+'px "Barlow Condensed","Arial Narrow",sans-serif';
    c.font=font(fs); const bw=c.measureText(txt).width, max=P.w*.76; if(bw>max){ fs*=max/bw; c.font=font(fs); }
    const base=cy+fs*.3; c.fillText(txt,cx,base);
    const lw=Math.min(P.w*.6,Math.max(P.w*.3,c.measureText(txt).width)), yo=base-fs*.86-10*d, yu=base+18*d;
    c.fillRect(cx-lw/2,yo,lw*.42,2*d); c.fillRect(cx+lw*.08,yo,lw*.42,2*d); c.save(); c.translate(cx,yo+d); c.rotate(Math.PI/4); c.fillRect(-4.5*d,-4.5*d,9*d,9*d); c.restore();
    c.fillRect(cx-lw/2,yu,lw,2*d);
    const s2=Math.max(11*d,P.h*.075); c.font='600 '+s2+'px "Barlow Condensed","Arial Narrow",sans-serif'; try{ c.letterSpacing=(s2*.28)+'px'; }catch(e){}
    c.fillText('GRAVIERT IN REICHSHOF',cx,yu+s2*1.45);
    by0=Math.floor(yo-6*d); by1=Math.ceil(yu+s2*1.8);
    ink=neu(); const k=ink.getContext('2d'); k.drawImage(mk,0,0); k.globalCompositeOperation='source-in'; k.fillStyle=MATS[mat].ink; k.fillRect(0,0,W,H);
    try{ md=c.getImageData(0,0,W,H).data; }catch(e){ md=null; }
  }
  function start(){
    grund(); motiv(); burn=neu(); funken=[]; fertig=false; py=by0; t0=performance.now();
    stat.textContent='Laser graviert auf '+MATS[mat].name;
    if(still){ burn.getContext('2d').drawImage(ink,0,0); fertig=true; stat.textContent='Graviert auf '+MATS[mat].name; bild(t0); return; }
    if(vis && !raf) raf=requestAnimationFrame(step);
  }
  function bild(t){
    x.setTransform(1,0,0,1,0,0); x.clearRect(0,0,W,H); x.drawImage(bg,0,0); x.globalAlpha=.92; x.drawImage(burn,0,0); x.globalAlpha=1;
    // Schiene mit Laserkopf
    const ry=H*.1; x.fillStyle='#2a2928'; rr(x,W*.04,ry-7*d,W*.92,14*d,7*d); x.fill(); x.fillStyle='#D5A34A'; x.fillRect(W*.04+8*d,ry-1*d,W*.92-16*d,2*d);
    let hx=P.x+P.w/2, hy=py;
    if(!fertig){ const tri=Math.abs(((t-t0)/190)%2-1); hx=P.x+P.w*.1+P.w*.8*tri;
      x.fillStyle='rgba(255,140,50,.16)'; x.fillRect(P.x,hy-1*d,P.w,2*d);
      const bg2=x.createLinearGradient(0,ry,0,hy); bg2.addColorStop(0,'rgba(255,90,30,.15)'); bg2.addColorStop(1,'rgba(255,170,80,.9)'); x.strokeStyle=bg2; x.lineWidth=2*d; x.beginPath(); x.moveTo(hx,ry+18*d); x.lineTo(hx,hy); x.stroke();
      x.globalCompositeOperation='lighter'; const g=x.createRadialGradient(hx,hy,0,hx,hy,30*d); g.addColorStop(0,'rgba(255,244,214,1)'); g.addColorStop(.2,'rgba(255,170,70,.75)'); g.addColorStop(1,'rgba(255,110,20,0)'); x.fillStyle=g; x.fillRect(hx-30*d,hy-30*d,60*d,60*d);
      for(const f of funken){ x.fillStyle='rgba(255,'+(150+Math.round(90*f.l))+',60,'+f.l.toFixed(2)+')'; x.fillRect(f.x,f.y,2.2*d,2.2*d); }
      x.globalCompositeOperation='source-over';
      if(md){ const i=(Math.round(hy)*W+Math.round(hx))*4+3; if(md[i]>40) for(let n=0;n<3;n++) funken.push({x:hx,y:hy,vx:(Math.random()-.5)*5*d,vy:-(1+Math.random()*4)*d,l:1}); }
    }
    for(const f of funken){ f.x+=f.vx; f.y+=f.vy; f.vy+=.22*d; f.l-=.045; } funken=funken.filter(f=>f.l>0);
    x.fillStyle='#1e1e1e'; rr(x,hx-17*d,ry-15*d,34*d,34*d,7*d); x.fill(); x.fillStyle='#D5A34A'; x.fillRect(hx-17*d,ry-3*d,34*d,3*d);
    x.fillStyle=fertig?'#6b6862':'#ff8a2a'; x.beginPath(); x.arc(hx,ry+10*d,3.4*d,0,7); x.fill();
  }
  function step(t){
    raf=0; if(!vis) return;
    if(!fertig){ const p=Math.min(1,(t-t0)/DAUER), ny=by0+(by1-by0)*p, a=Math.floor(py), b=Math.ceil(ny);
      if(b>a) burn.getContext('2d').drawImage(ink,0,a,W,b-a,0,a,W,b-a); py=ny;
      if(p>=1){ fertig=true; t0=t; stat.textContent='Fertig graviert auf '+MATS[mat].name; } }
    else if(auto && t-t0>HALT){ setMat(FOLGE[(FOLGE.indexOf(mat)+1)%FOLGE.length]); return; }
    bild(t);
    if(!fertig || auto || funken.length) raf=requestAnimationFrame(step);
  }
  function setMat(m){ mat=m; chips.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mat===m))); start(); }
  function size(){ const r=cv.getBoundingClientRect(); if(!r.width) return; d=Math.min(2,devicePixelRatio||1); const w=Math.round(r.width*d), h=Math.round(r.height*d); if(w===W&&h===H) return; W=cv.width=w; H=cv.height=h; start(); }
  chips.forEach(b=>b.addEventListener('click',()=>{ auto=false; setMat(b.dataset.mat); }));
  let warte=0; inp.addEventListener('input',()=>{ auto=false; clearTimeout(warte); warte=setTimeout(start,350); });
  new IntersectionObserver(e=>{ vis=e[0].isIntersecting; if(vis && !raf && !still) raf=requestAnimationFrame(step); }).observe(cv);
  const los=()=>{ new ResizeObserver(size).observe(cv); size(); };
  if(document.fonts && document.fonts.load) document.fonts.load('700 40px "Barlow Condensed"').then(los,los); else los();
})();
