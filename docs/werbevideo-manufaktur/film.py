"""Rendert den Werbefilm „Winheller 3D Manufaktur“ mit Blender (Cycles). Baut auf den Helfern aus ../werbevideo-tiere/film.py auf.
Aufruf: python film.py <meshordner> <zielordner> <szene> [bild ...]   szene: makro druck figur galerie licht ende
Umgebung: SKALA=100 (Prozent von 1080x1920), SPP=40. Vorhandene Bilder werden übersprungen."""
import sys,os
exec(open(os.path.dirname(os.path.abspath(__file__))+'/../werbevideo-tiere/film.py').read().split('# ---------- Szenen')[0])
DAUER=dict(makro=184,druck=230,figur=92,galerie=115,licht=92,ende=161)   # Schnitte liegen auf dem Takt (23 Bilder je Schlag)
FIG=lambda:laden('figur',False);DRA=lambda:laden('drache',False)
WEISS=lambda:mat('weiss',lin('F4EFE6'),.4);DUNKEL=lambda:mat('anth',lin('2B2B2D'),.42);GOLDM=lambda:mat('gold',GOLD,.26,1)
def netz(n,m,loc=(0,0,0),par=None,s=1,rz=0):
    o=obj(n,meshdata(*laden(n,False),m),loc,par);o.scale=(s,)*3;o.rotation_euler[2]=math.radians(rz);return o
def rundsockel(r,h,m,loc=(0,0,0),par=None): return dreh([(0,0),(r,0),(r+.012,.012),(r+.012,h-.012),(r,h),(0,h)],m,loc,par,n=96)
def figur_auf_sockel(loc=(0,0,0),rz=0,s=1):
    e=obj('grp',None,loc);e.rotation_euler[2]=math.radians(rz);e.scale=(s,)*3;rundsockel(.36,.07,DUNKEL(),par=e)
    dreh([(.335,.0705),(.345,.0705),(.345,.074),(.335,.074)],GOLDM(),par=e,n=96);netz('figur',figmat('fig'),(0,0,.07),e);return e
class Lampe:
    def __init__(s,loc=(0,0,0),sk=1):
        s.e=obj('grp',None,loc);s.e.scale=(sk,)*3;hz=mat('holz',lin('8A5E38'),.45);dreh([(0,0),(.25,0),(.26,.01),(.26,.07),(.25,.08),(0,.08)],hz,par=s.e,n=72)
        m=mat('schirm',lin('F4EFE6'),.5);n=N(m);c=n.new('ShaderNodeTexCoord');x=n.new('ShaderNodeSeparateXYZ');n.link(c.outputs['Object'],x.inputs[0])
        ang=n.math('ARCTAN2',x.outputs[1],x.outputs[0]);w=n.math('SINE',n.math('ADD',n.math('MULTIPLY',ang,14),n.math('MULTIPLY',x.outputs[2],22)))
        w2=n.math('SINE',n.math('SUBTRACT',n.math('MULTIPLY',ang,14),n.math('MULTIPLY',x.outputs[2],22)));p=n.math('MAXIMUM',w,w2)
        bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.012;n.link(p,bp.inputs['Height']);n.link(bp.outputs[0],n.b.inputs['Normal'])
        v=n.new('ShaderNodeValue');v.name='E';n.b.inputs['Emission Color'].default_value=(1,.50,.17,1)
        n.link(n.math('MULTIPLY',v.outputs[0],n.math('ADD',n.math('MULTIPLY',n.math('SUBTRACT',1,p),1.5),.35)),n.b.inputs['Emission Strength']);s.v=v.outputs[0]
        dreh([(.0,.08),(.17,.08),(.215,.22),(.225,.42),(.20,.62),(.14,.76),(.06,.82),(0,.83)],m,par=s.e,n=96)
        s.l=bpy.data.lights.new('lp','POINT');s.l.color=(1,.55,.22);s.l.shadow_soft_size=.25;obj('lp',s.l,(0,0,.45),s.e);s.an(1)
    def an(s,k): s.v.default_value=3.2*k;s.l.energy=60*k
def logo(loc):
    G=mat('logo',GOLD,.24,1);lo=obj('logo',None,loc)
    for p in ([(0,0),(54,0),(109.5,84.1),(82.5,125.0)],[(105,0),(161,0),(242.6,123.6),(214.6,166.1)],[(136.2,68.5),(159.2,103.4),(113.8,172.3),(90.7,137.4)],[(301.3,0),(329,0),(251.0,118.2),(237.2,97.2)],[(223.3,0),(251.6,0),(212.3,59.5),(198.2,38.1)]):
        c=bpy.data.curves.new('l','CURVE');c.dimensions='2D';c.fill_mode='BOTH';s=c.splines.new('POLY');s.points.add(len(p)-1)
        for q,(a,b) in zip(s.points,p): q.co=((a-164.5)*.0030,(83-b)*.0030,0,1)
        s.use_cyclic_u=True;c.extrude=.045;c.bevel_depth=.006;o=obj('l',c,par=lo,m=G);o.rotation_euler=(math.pi/2,0,0)
    return lo
def druckteile(heat):
    return figmat('druck',lines=.42,lh=LH),figmat('kappe',cap=True),figmat('raupe',lines=0,heat=True,rough=.25)
def druckbild(ST,v,f,c,h,m,anteil=None,bead=False):
    for o in ST['o']:
        d=o.data;bpy.data.objects.remove(o);bpy.data.meshes.remove(d)
    ST['o']=[]
    v2,f2,c2,L=schnitt(v,f,c,h);ST['o'].append(obj('teil',meshdata(v2,f2,c2,m[0])))
    if L:
        kv,kf,kc=kappe(L,h);ST['o'].append(obj('kappe',meshdata(kv,kf,kc,m[1],smooth=False)))
        if (anteil is not None):
            ls=[gleich(p,cc,max(60,int(len(p)*1.0))) for p,cc in L if len(p)>25];tot=sum(l[2] for l in ls);s=anteil*tot;p=None
            for Q,C,le in ls:
                k=min(1,s/le);n=int(k*len(Q))
                if k<1 or Q is ls[-1][0]: p=Q[min(n,len(Q)-1)] if p is None else p
                if bead and n>4:
                    q=Q[:n].copy();q[:,2]=h+LH*.45;d=np.r_[np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1)[::-1])[::-1],0]+(0 if k<1 else (s-le))
                    ST['o'].append(obj('raupe',meshdata(*raupe(q,C[:n],LH*.55,d)[:3],m[2],raupe(q,C[:n],LH*.55,d)[3])))
                s-=le
                if s<=0:break
            return p
# ---------- Szenen: liefern update(f). Kamera fährt gleichmäßig durch, ohne Anhalten am Schnitt
def s_makro():
    v,f,c=FIG();P=Drucker();werkstatt();m=druckteile(True);ST=dict(o=[]);h0=round(.60/LH)
    def up(f_):
        t=f_/182;u=.10+t*1.85;k=int(u);h=(h0+k)*LH;p=druckbild(ST,v,f,c,h,m,u-k,True);P.setze((p[0],p[1],h+LH*1.0))
        kamera(kreis((0,.05),1.50-.20*t,-32+22*t,h+.42-.10*t),(p[0]*.38,.02+p[1]*.2,h+.06),29,1.6,(p[0]*.5,p[1]*.6-.05,h))
    return up
def s_druck():
    roh=FIG();P=Drucker();werkstatt();m=druckteile(False);ST=dict(o=[])
    def up(f_):
        t=f_/228;w=ease(min(t/.86,1))*.35+min(t/.86,1)*.65;h=max(round(w*1.06/LH),2)*LH
        p=druckbild(ST,*roh,min(h,1.045),m,(f_*.0415)%1)
        if p is not None:ST['p']=p
        p=ST.get('p',(0,0,0));e=ease((t-.86)/.12);H=min(h,1.045)+LH*.3
        P.setze((p[0]*(1-e)+.75*e,p[1]*(1-e)+.1*e,H+.32*e))
        kamera(kreis((0,.05),4.7-.7*t,-30+46*t,1.25+.25*t),(0,.05,.56+.12*t),33,1.6,(0,-.15,.5))
    return up
def s_figur():
    studio();e=figur_auf_sockel()
    def up(f):
        q=f/91;e.rotation_euler[2]=math.radians(-20+32*q)
        kamera(kreis((0,0),3.55-.55*q,-9+15*q,1.28-.10*q),(0,0,.62+.06*q),37,2.0,(0,-.2,.7))
    return up
def s_galerie():
    """Echte Auftragsfotos gerahmt an der Wand, die Kamera gleitet daran entlang"""
    box((14,.2,14),(0,.72,3),mat('wand',lin('2A2A2C'),.75),bev=0);r=mat('rahmen',lin('17171A'),.3);g=mat('gk',GOLD,.22,1);W=.84;HH=W*4/3
    for i,d in enumerate(('paar-hund','pony','stern-buehne','ziegen','zwei-hunde','trophaee')):
        im=bpy.data.images.load(f'{ROOT}/docs/bilder-quellen/echt/{d}.jpg');e=obj('f',None,((-.49,.49)[i%2],.56,3.72-(i//2)*1.33-(i%2)*.29))
        box((W+.13,.06,HH+.13),(0,.03,0),r,e,bev=.012);box((W+.035,.012,HH+.035),(0,-.004,0),g,e,bev=.003)
        me=meshdata([(-W/2,-.012,-HH/2),(W/2,-.012,-HH/2),(W/2,-.012,HH/2),(-W/2,-.012,HH/2)],[(0,1,2,3)],smooth=False);uv=me.uv_layers.new(name='u')
        for l,co in zip(uv.data,((0,0),(1,0),(1,1),(0,1))):l.uv=co
        pm=mat('foto',rough=.4);n=N(pm);t=n.new('ShaderNodeTexImage');t.image=im;n.link(t.outputs[0],n.b.inputs['Base Color']);n.link(t.outputs[0],n.b.inputs['Emission Color']);n.b.inputs['Emission Strength'].default_value=.42
        obj('foto',me,par=e,m=pm)
    licht((-3,-4.5,5.5),(0,.6,2.4),520,3.5,(1,.93,.84));licht((3.2,-3,.6),(0,.6,1.6),200,3,(1,.72,.45));welt((.2,.185,.17),.3)
    def up(f):
        q=f/114;z=3.85-2.35*q
        kamera((-.95+.50*q,-4.75,z+.15),(.0,.56,z),37,3.2,(0,.56,z))
    return up
def dunkel():
    box((14,9,.2),(0,1.5,-.1),marmor(),bev=.03);box((30,.2,16),(0,8.5,5),mat('wand',lin('241F1B'),.9),bev=0)
    A=licht((-3.2,-3.4,4.2),(0,0,.5),270,2.2,(1,.93,.84));B=licht((3.6,2.4,2.8),(0,0,.6),160,1.4,(1,.72,.42));C=licht((2.6,-4,1.6),(0,0,.5),30,2.5,(.7,.82,1))
    welt((.10,.11,.14),.35);bokeh(3,14);return [(x.data,x.data.energy) for x in (A,B,C)]
def s_licht():
    L=dunkel();la=Lampe((.40,.20,0),1.15);d=netz('drache',figmat('fig',lh=.0095),(-.36,-.30,0),s=.95,rz=24)
    def up(f):
        q=f/91;k=ease((f-20)/36)
        for l,e in L:l.energy=e*(.60-.38*k)
        la.an(.02+.98*k)
        kamera(kreis((0,-.05),4.4-.5*q,11-18*q,1.15-.08*q),(.02,-.05,.46),37,2.4,(0,-.2,.5))
    return up
def s_ende():
    studio();figur_auf_sockel((0,.55,0),-8,1.25);netz('drache',figmat('fig',lh=.0095),(-.60,-.55,0),s=1.0,rz=22);la=Lampe((.68,-.45,0),1.05);la.an(.75)
    lo=logo((0,1.6,2.72));licht((-1.5,-2.5,4.4),(0,1.6,3),60,1.2,(1,.9,.75));licht((1.8,-1,3.0),(0,1.6,3),30,.8,(1,.85,.6))
    def up(f):
        t=f/160;k=eout((f-4)/40);lo.rotation_euler=(0,0,(1-k)*.7+.10*math.sin(t*2.4-.6));lo.scale=(max(.6+.4*k,.001),)*3;lo.hide_render=f<4
        kamera((-.45+.45*t,-7.9+.35*t,3.5),(0,.3,1.30),30,3.6,(0,0,.5))
    return up
up=globals()['s_'+SZENE]()
r=sc.render;r.engine='CYCLES';r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=int(os.environ.get('SKALA',100));r.use_persistent_data=True
cy=sc.cycles;cy.samples=int(os.environ.get('SPP',40));cy.use_adaptive_sampling=True;cy.adaptive_threshold=.04;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE'
cy.max_bounces=3;cy.diffuse_bounces=2;cy.glossy_bounces=2;cy.transparent_max_bounces=12;cy.sample_clamp_indirect=4;cy.caustics_reflective=False;cy.caustics_refractive=False
sc.view_settings.view_transform='AgX'
for lk in('AgX - Medium High Contrast','Medium High Contrast'):
    try: sc.view_settings.look=lk;break
    except TypeError: pass
sc.view_settings.exposure=float(os.environ.get('EV',.35))
r.image_settings.file_format='PNG';r.image_settings.compression=30;os.makedirs(ZIEL,exist_ok=True)
for f in ([int(x) for x in sys.argv[4:]] or range(DAUER[SZENE])):
    p=f'{ZIEL}/{SZENE}_{f:04d}.png'
    if os.path.exists(p):continue
    up(f);r.filepath=p[:-4]+'.tmp.png';bpy.ops.render.render(write_still=True);os.replace(p[:-4]+'.tmp.png',p)
