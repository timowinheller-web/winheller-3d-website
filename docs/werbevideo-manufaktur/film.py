"""Rendert den Werbefilm „Winheller 3D Manufaktur“ mit Blender (Cycles). Baut auf den Helfern aus ../werbevideo-tiere/film.py auf.
Aufruf: python film.py <meshordner> <zielordner> <szene> [bild ...]   szene: makro druck figur namen licht ende
Umgebung: SKALA=100 (Prozent von 1080x1920), SPP=40. Vorhandene Bilder werden übersprungen."""
import sys,os
exec(open(os.path.dirname(os.path.abspath(__file__))+'/../werbevideo-tiere/film.py').read().split('# ---------- Szenen')[0])
DAUER=dict(makro=70,druck=100,figur=75,namen=75,licht=80,ende=110)
FIG=lambda:laden('figur',False);DRA=lambda:laden('drache',False)
WEISS=lambda:mat('weiss',lin('F4EFE6'),.4);DUNKEL=lambda:mat('anth',lin('2B2B2D'),.42);GOLDM=lambda:mat('gold',GOLD,.26,1)
def netz(n,m,loc=(0,0,0),par=None,s=1,rz=0):
    o=obj(n,meshdata(*laden(n,False),m),loc,par);o.scale=(s,)*3;o.rotation_euler[2]=math.radians(rz);return o
def rundsockel(r,h,m,loc=(0,0,0),par=None): return dreh([(0,0),(r,0),(r+.012,.012),(r+.012,h-.012),(r,h),(0,h)],m,loc,par,n=96)
def figur_auf_sockel(loc=(0,0,0),rz=0,s=1):
    e=obj('grp',None,loc);e.rotation_euler[2]=math.radians(rz);e.scale=(s,)*3;rundsockel(.36,.07,DUNKEL(),par=e)
    dreh([(.335,.0705),(.345,.0705),(.345,.074),(.335,.074)],GOLDM(),par=e,n=96);netz('figur',figmat('fig'),(0,0,.07),e);return e
def schild(name,loc=(0,0,0),rz=0,s=1,tm=None):
    """Namensschild: stehende Buchstaben auf einer Leiste"""
    e=obj('grp',None,loc);e.rotation_euler[2]=math.radians(rz);e.scale=(s,)*3;b=[text(ch,.52,.045,tm or WEISS(),par=e) for ch in name]
    for o in b:o.rotation_euler[0]=math.pi/2
    bpy.context.view_layer.update();ws=[max(o.dimensions[0],.05) for o in b];gap=.035;W=sum(ws)+gap*(len(ws)-1);x=-W/2
    for o,wi in zip(b,ws):o.location=(x+wi/2,0,.07+.185);x+=wi+gap
    platte(W+.22,.30,.07,.05,GOLDM() if tm else DUNKEL(),par=e);return e,b
def anhaenger(name,pm,tm,loc,rz):
    e=obj('grp',None,loc);e.rotation_euler[2]=math.radians(rz);w=.16*len(name)+.34;platte(w,.30,.035,.14,pm,par=e)
    text(name,.19,.008,tm,(.07,0,.038),e);ST=mat('stahl',(.6,.6,.61),.2,1)
    t=bpy.data.meshes.new('t');o=obj('ring',t,(-w/2-.07,0,.022),e);import bmesh;bm=bmesh.new();bmesh.ops.create_cone(bm,segments=4,radius1=.01,radius2=.01,depth=.01);bm.free()
    for r_,x_,ry in((.11,-w/2-.06,0),(.05,-w/2+.07,0)):
        a=np.linspace(0,2*np.pi,48,endpoint=False);c=np.linspace(0,2*np.pi,10,endpoint=False);A,C=np.meshgrid(a,c,indexing='ij');q=.009
        v=np.stack([(r_+q*np.cos(C))*np.cos(A),(r_+q*np.cos(C))*np.sin(A),q*np.sin(C)],-1).reshape(-1,3);i,j=np.meshgrid(np.arange(48),np.arange(10),indexing='ij')
        f=np.stack([i*10+j,(i+1)%48*10+j,(i+1)%48*10+(j+1)%10,i*10+(j+1)%10],-1).reshape(-1,4);obj('ring',meshdata(v,f,None,ST),(x_,0,.02 if r_>.06 else .028),e)
    bpy.data.objects.remove(o);return e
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
# ---------- Szenen: liefern update(f)
def s_makro():
    v,f,c=FIG();P=Drucker();werkstatt();m=druckteile(True);ST=dict(o=[]);h0=round(.60/LH)
    def up(f_):
        t=f_/69;u=.10+t*1.85;k=int(u);h=(h0+k)*LH;p=druckbild(ST,v,f,c,h,m,u-k,True);P.setze((p[0],p[1],h+LH*1.0))
        kamera(kreis((0,.05),1.50-.22*t,-34+26*ease(t),h+.42-.10*t),(p[0]*.38,.02+p[1]*.2,h+.06),29,1.6,(p[0]*.5,p[1]*.6-.05,h))
    return up
def s_druck():
    roh=FIG();P=Drucker();werkstatt();m=druckteile(False);ST=dict(o=[])
    def up(f_):
        t=f_/99;w=ease(min(t/.86,1))*.35+min(t/.86,1)*.65;h=max(round(w*1.06/LH),2)*LH
        p=druckbild(ST,*roh,min(h,1.045),m,(f_*.083)%1)
        if p is not None:ST['p']=p
        p=ST.get('p',(0,0,0));e=ease((t-.86)/.12);H=min(h,1.045)+LH*.3
        P.setze((p[0]*(1-e)+.75*e,p[1]*(1-e)+.1*e,H+.32*e))
        kamera(kreis((0,.05),4.9-.9*ease(t),-36+58*t,1.25+.25*t),(0,.05,.56+.12*t),33,1.6,(0,-.15,.5))
    return up
def s_figur():
    studio();e=figur_auf_sockel()
    def up(f):
        q=f/74;e.rotation_euler[2]=math.radians(-28+50*ease(q))
        kamera(kreis((0,0),3.75-.85*ease(q),-12+20*q,1.30-.12*q),(0,0,.60+.10*ease(q)),37,2.0,(0,-.2,.7))
    return up
def s_namen():
    studio();e,b=schild('EMMA',(0,.25,0),tm=DUNKEL());z0=[o.location[2] for o in b];A=[]
    for i,(n,pm,tm,loc,rz) in enumerate((('PAUL',mat('blau',lin('3F6E8C'),.4),WEISS(),(-.02,-.52,0),10),('MIA',GOLDM(),WEISS(),(.30,-.90,0),-9),('BEN',WEISS(),mat('rot',lin('A34A1C'),.4),(.06,-1.28,0),5))):
        A.append((anhaenger(n,pm,tm,loc,rz),loc,rz,i))
    def up(f):
        q=f/74
        for i,o in enumerate(b):
            k=(f-4-i*5)/13;o.location[2]=z0[i]+max(1-back(k),0)*.7;o.hide_render=k<=0
        for a,loc,rz,i in A:
            k=(f-26-i*7)/16;sx=(-1,1,0)[i];a.location=(loc[0]+sx*2.2*(1-eout(k)),loc[1]-(1.6 if i==2 else 0)*(1-eout(k)),0);a.rotation_euler[2]=math.radians(rz)+(1-eout(k))*2.2*(sx or 1)
        kamera(kreis((0,-.3),3.75-.45*ease(q),-20+34*ease(q),2.5-.2*q),(0,-.30,.42),37,2.8,(0,-.3,.2))
    return up
def dunkel():
    box((14,9,.2),(0,1.5,-.1),marmor(),bev=.03);box((30,.2,16),(0,8.5,5),mat('wand',lin('241F1B'),.9),bev=0)
    A=licht((-3.2,-3.4,4.2),(0,0,.5),270,2.2,(1,.93,.84));B=licht((3.6,2.4,2.8),(0,0,.6),160,1.4,(1,.72,.42));C=licht((2.6,-4,1.6),(0,0,.5),30,2.5,(.7,.82,1))
    welt((.10,.11,.14),.35);bokeh(3,14);return [(x.data,x.data.energy) for x in (A,B,C)]
def s_licht():
    L=dunkel();la=Lampe((.40,.20,0),1.15);d=netz('drache',figmat('fig',lh=.0095),(-.36,-.30,0),s=.95,rz=24)
    def up(f):
        q=f/79;k=ease((f-14)/22)
        for l,e in L:l.energy=e*(.60-.38*k)
        la.an(.02+.98*k*(1+.04*math.sin(f*.9)))
        kamera(kreis((0,-.05),4.5-.7*ease(q),14-26*ease(q),1.15-.10*q),(.02,-.05,.46),37,2.4,(0,-.2,.5))
    return up
def s_ende():
    studio();figur_auf_sockel((0,.75,0),-8,1.22);netz('drache',figmat('fig',lh=.0095),(-.80,-.30,0),s=1.0,rz=22);la=Lampe((.80,-.15,0),1.05);la.an(.75)
    schild('EMMA',(0,-1.35,0),0,.95,DUNKEL());lo=logo((0,1.6,2.72))
    licht((-1.5,-2.5,4.4),(0,1.6,3),60,1.2,(1,.9,.75));licht((1.8,-1,3.0),(0,1.6,3),30,.8,(1,.85,.6))
    def up(f):
        t=f/109;k=eout((f-2)/24);lo.rotation_euler=(0,0,(1-k)*2.6+.16*math.sin(t*2.2-.6));lo.scale=(max(k,.001),)*3
        kamera((-.55+.55*ease(t),-7.9+.4*ease(t),3.5),(0,.3,1.30),30,3.6,(0,0,.5))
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
