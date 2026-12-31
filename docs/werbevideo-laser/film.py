"""Rendert den Werbefilm "Laser, Schnitt und Druck" mit Blender (Python-Modul bpy, Cycles).
Aufruf: python3 film.py -- <texturordner> <zielordner> <szene> [bild ...]   szene: zahl gravur puzzle tasse serie ende
Umgebung: SKALA=100 (Prozent von 1080x1920), SPP=24. Vorhandene Bilder werden übersprungen."""
import bpy,sys,os,math,numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon,delaunay_2d_cdt
HIER=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HIER);import puzzle as PZ
ARG=sys.argv[sys.argv.index('--')+1:];TEX,ZIEL,SZENE=ARG[:3];FPS=25
DAUER=dict(zahl=65,gravur=95,puzzle=105,tasse=65,serie=75,ende=90)
FONTS=os.path.dirname(HIER)+'/werbevideo/fonts/'
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def lin(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/3295 for i in(0,2,4))
GOLD=lin('D5A34A');ANTH=lin('2B2B2D');MARM=lin('F3F1ED')
ease=lambda t:(lambda t:t*t*(3-2*t))(min(max(t,0),1))
eout=lambda t:1-(1-min(max(t,0),1))**3
def back(t):
    t=min(max(t,0),1)-1;return 1+2.2*t**3+1.2*t**2
# ---------- Materialien
def mat(name,col=(.5,.5,.5),rough=.5,metal=0,emit=0,ecol=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if emit:b.inputs['Emission Color'].default_value=(*(ecol or col),1);b.inputs['Emission Strength'].default_value=emit
    return m
class N:
    """kleiner Helfer für Shader-Knoten"""
    def __init__(s,m): s.t=m.node_tree;s.b=s.t.nodes['Principled BSDF'];s.out=s.t.nodes['Material Output']
    def new(s,k,**kw):
        n=s.t.nodes.new(k)
        for a,v in kw.items(): setattr(n,a,v)
        return n
    def link(s,a,b): s.t.links.new(a,b)
    def math(s,op,a,b=None):
        n=s.new('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: s.link(v,n.inputs[i])
        return n.outputs[0]
    def bump(s,h,st,di):
        b=s.new('ShaderNodeBump');b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=di;s.link(h,b.inputs['Height']);s.link(b.outputs[0],s.b.inputs['Normal'])
    def koord(s,skala,space='Object'):
        c=s.new('ShaderNodeTexCoord');m=s.new('ShaderNodeMapping');m.inputs['Scale'].default_value=skala;s.link(c.outputs[space],m.inputs[0]);return m.outputs[0]
def rampe(n,fac,farben):
    r=n.new('ShaderNodeValToRGB');e=r.color_ramp.elements;n.link(fac,r.inputs[0])
    for i,(p,c) in enumerate(farben):
        x=e[i] if i<2 else e.new(p);x.position=p;x.color=(*c,1)
    return r.outputs[0]
def marmor():
    m=mat('marmor',MARM,.16);n=N(m);n1=n.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=.55;n1.inputs['Detail'].default_value=9;n1.inputs['Distortion'].default_value=1.1
    n.link(n.koord((1,1,1)),n1.inputs['Vector']);v=n.math('ABSOLUTE',n.math('SUBTRACT',n1.outputs[0],.5))
    n.link(rampe(n,v,[(0,(.30,.285,.27)),(.05,(.78,.755,.72)),(.012,(.52,.49,.45))]),n.b.inputs['Base Color']);return m
_holz={}
def holz(hell='DDB47C',dunkel='B8874C',laengs='y'):
    k=hell+laengs
    if k in _holz:return _holz[k]
    m=mat('holz',lin(hell),.5);n=N(m);t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=2.4;t.inputs['Detail'].default_value=5;t.inputs['Distortion'].default_value=.35
    n.link(n.koord((7,.22,7) if laengs=='y' else (.22,7,7)),t.inputs['Vector'])
    w=n.math('ABSOLUTE',n.math('SINE',n.math('MULTIPLY',t.outputs[0],9)))
    fa=n.new('ShaderNodeTexNoise');fa.inputs['Scale'].default_value=30;fa.inputs['Detail'].default_value=3;n.link(n.koord((9,.12,9) if laengs=='y' else (.12,9,9)),fa.inputs['Vector'])
    w=n.math('ADD',n.math('MULTIPLY',n.math('POWER',w,.6),.62),n.math('MULTIPLY',fa.outputs[0],.55))
    hl,dl=lin(hell),lin(dunkel);mi=tuple(.55*a+.45*b for a,b in zip(dl,hl))
    n.link(rampe(n,w,[(.15,mi),(.85,hl)]),n.b.inputs['Base Color']);n.bump(fa.outputs[0],.10,.002);_holz[k]=m;return m
def schiefer():
    m=mat('schiefer',lin('2A2C2F'),.72);n=N(m);t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=14;t.inputs['Detail'].default_value=8
    n.link(n.koord((1,1,6)),t.inputs['Vector']);n.bump(t.outputs[0],.5,.01);return m
def druckmat(farbe,rough=.42):
    """3D-Druck: feine Schichtlinien"""
    m=mat('druck',lin(farbe),rough);n=N(m);c=n.new('ShaderNodeTexCoord');x=n.new('ShaderNodeSeparateXYZ');n.link(c.outputs['Object'],x.inputs[0])
    n.bump(n.math('SINE',n.math('MULTIPLY',x.outputs[2],2*math.pi/.014)),.28,.003);return m
def bild(n,farbe=False):
    im=bpy.data.images.load(f'{TEX}/{n}',check_existing=True)
    if not farbe: im.colorspace_settings.name='Non-Color'
    return im
def gravmat(datei,farbe,rough=.75,metal=0,glut=(1,.45,.10)):
    """Aufdruck/Gravur: nur wo die Maske weiß ist; V blendet entlang der Achse ein (ACHSE 1 = von unten nach oben, 0 = von links nach rechts)"""
    m=mat('grav',farbe,rough,metal);n=N(m);t=n.new('ShaderNodeTexImage');t.image=bild(datei);t.extension='CLIP'
    uv=n.new('ShaderNodeUVMap');sep=n.new('ShaderNodeSeparateXYZ');n.link(uv.outputs[0],sep.inputs[0]);n.link(uv.outputs[0],t.inputs[0])
    V=n.new('ShaderNodeValue');V.name='V';V.outputs[0].default_value=2;A=n.new('ShaderNodeValue');A.name='ACHSE';A.outputs[0].default_value=1
    k=n.math('ADD',n.math('MULTIPLY',sep.outputs[1],A.outputs[0]),n.math('MULTIPLY',sep.outputs[0],n.math('SUBTRACT',1,A.outputs[0])))
    sicht=n.math('MULTIPLY',t.outputs[0],n.math('LESS_THAN',k,V.outputs[0]))
    heiss=n.math('MULTIPLY',sicht,n.math('GREATER_THAN',k,n.math('SUBTRACT',V.outputs[0],.03)))
    n.b.inputs['Emission Color'].default_value=(*glut,1);n.link(n.math('MULTIPLY',heiss,7),n.b.inputs['Emission Strength'])
    tr=n.new('ShaderNodeBsdfTransparent');mx=n.new('ShaderNodeMixShader');n.link(sicht,mx.inputs[0]);n.link(tr.outputs[0],mx.inputs[1]);n.link(n.b.outputs[0],mx.inputs[2]);n.link(mx.outputs[0],n.out.inputs[0])
    return m
def setV(m,v,achse=1): m.node_tree.nodes['V'].outputs[0].default_value=v;m.node_tree.nodes['ACHSE'].outputs[0].default_value=achse
BRAND=lin('3B2210')
# ---------- Objekte
def obj(n,d,loc=(0,0,0),par=None,m=None):
    o=bpy.data.objects.new(n,d);sc.collection.objects.link(o);o.location=loc
    if par:o.parent=par
    if m:d.materials.append(m)
    return o
def meshdata(v,f,m=None,smooth=True,uv=None):
    me=bpy.data.meshes.new('m');nf=len(f);me.vertices.add(len(v));me.vertices.foreach_set('co',np.asarray(v,'f').ravel())
    f=np.asarray(f,'i');k=f.shape[1];me.loops.add(nf*k);me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(nf);me.polygons.foreach_set('loop_start',np.arange(nf,dtype='i')*k)
    me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.full(nf,smooth))
    if uv is not None:   # uv je Eckpunkt
        u=me.uv_layers.new(name='UVMap');u.data.foreach_set('uv',np.asarray(uv,'f')[f.ravel()].ravel())
    if m:me.materials.append(m)
    return me
def box(sz,loc,m,par=None,bev=.012,seg=3):
    x,y,z=[a/2 for a in sz];v=[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=obj('box',meshdata(v,f,m),loc,par)
    if bev:
        b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=seg;o.modifiers.new('w','WEIGHTED_NORMAL')
    return o
def dreh(prof,m,loc=(0,0,0),par=None,n=64,rot=None,smooth=True):
    """Drehkörper aus Profil [(r,z)...]"""
    p=np.array(prof);a=np.linspace(0,2*np.pi,n,endpoint=False);k=len(p)
    v=np.concatenate([np.c_[r*np.cos(a),r*np.sin(a),np.full(n,z)] for r,z in p]);f=[]
    for i in range(k-1):
        for j in range(n): f.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    o=obj('dreh',meshdata(v,f,m,smooth=smooth),loc,par)
    if rot:o.rotation_euler=[math.radians(q) for q in rot]
    if smooth:
        e=o.modifiers.new('e','EDGE_SPLIT');e.split_angle=.6
    return o
def rohr(P,r,m,par=None,loc=(0,0,0)):
    c=bpy.data.curves.new('r','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=5;c.use_fill_caps=True;s=c.splines.new('BEZIER');s.bezier_points.add(len(P)-1)
    for b,p in zip(s.bezier_points,P): b.co=p;b.handle_left_type=b.handle_right_type='AUTO'
    return obj('rohr',c,loc,par,m)
def text(t,sz,ex,m,loc=(0,0,0),par=None,font='BarlowCondensed-700-latin.ttf'):
    c=bpy.data.curves.new('t','FONT');c.body=t;c.size=sz;c.extrude=ex;c.bevel_depth=.0008;c.bevel_resolution=1;c.align_x='CENTER';c.align_y='CENTER'
    c.font=bpy.data.fonts.load(FONTS+font,check_existing=True);return obj('t',c,loc,par,m)
def flaeche(umrisse,h,m,loc=(0,0,0),par=None,bev=.004):
    """gefüllte Form aus 2D-Umrissen (weitere Umrisse = Löcher), h dick, steht auf z=loc.z"""
    c=bpy.data.curves.new('p','CURVE');c.dimensions='2D';c.fill_mode='BOTH'
    for q in umrisse:
        s=c.splines.new('POLY');s.points.add(len(q)-1)
        for p,(x,y) in zip(s.points,q): p.co=(x,y,0,1)
        s.use_cyclic_u=True
    c.extrude=h/2-bev;c.bevel_depth=bev;c.bevel_resolution=2
    return obj('p',c,(loc[0],loc[1],loc[2]+h/2),par,m)
def rund(w,d,r,n=9):
    return [(cx*(w/2-r)+r*math.cos(a),cy*(d/2-r)+r*math.sin(a)) for cx,cy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for a in np.radians(np.linspace(a0,a0+90,n))]
def kreis2(r,x=0,y=0,n=40): return [(x+r*math.cos(a),y+r*math.sin(a)) for a in np.linspace(0,2*np.pi,n,endpoint=False)]
def platte(w,d,h,r,m,loc=(0,0,0),par=None,loch=None): return flaeche([rund(w,d,r)]+([kreis2(*loch)] if loch else []),h,m,loc,par)
def decal(m,w,h,loc=(0,0,0),par=None):
    me=meshdata([(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[(0,1,2,3)],m,False,[(0,0),(1,0),(1,1),(0,1)]);return obj('decal',me,loc,par)
def zyl_decal(m,r,z0,z1,a0,a1,par=None,n=48):
    """Aufdruck auf einem Zylinder; Winkel 0 zeigt nach vorn (-y)"""
    a=np.radians(np.linspace(a0,a1,n+1));v=[(r*math.sin(x),-r*math.cos(x),z) for x in a for z in(z0,z1)]
    return obj('zd',meshdata(v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)],m,True,[(i/n,j) for i in range(n+1) for j in(0,1)]),par=par)
def licht(loc,ziel,e,g,col=(1,1,1),sy=None):
    l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=g;l.color=col
    if sy:l.shape='RECTANGLE';l.size_y=sy
    o=obj('l',l,loc);o.rotation_euler=(Vector(ziel)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
def welt(c,s=1):
    w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;b=w.node_tree.nodes.get('Background')
    if b is None:
        b=w.node_tree.nodes.new('ShaderNodeBackground');o=w.node_tree.nodes.new('ShaderNodeOutputWorld');w.node_tree.links.new(b.outputs[0],o.inputs[0])
    b.inputs[0].default_value=(*c,1);b.inputs[1].default_value=s
cd=bpy.data.cameras.new('c');cam=obj('cam',cd);sc.camera=cam;cd.sensor_fit='VERTICAL';cd.clip_end=200;cd.clip_start=.01
def kamera(loc,ziel,fov,blende=0,fokus=None):
    cam.location=loc;cam.rotation_euler=(Vector(ziel)-Vector(loc)).to_track_quat('-Z','Y').to_euler();cd.angle=math.radians(fov)
    cd.dof.use_dof=blende>0
    if blende: cd.dof.aperture_fstop=blende;cd.dof.focus_distance=(Vector(fokus or ziel)-Vector(loc)).length
def kreis(z,r,a,h): a=math.radians(a);return (z[0]+r*math.sin(a),z[1]-r*math.cos(a),h)
def bokeh(seed=1,n=16,y=7,zr=(.4,5),xr=3.6,st=1.6):
    r=np.random.default_rng(seed);m=mat('bk',(1,.6,.25),emit=st,ecol=(1,.58,.24));q=N(m);lw=q.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.5
    fc=q.math('POWER',q.math('SUBTRACT',1,lw.outputs['Facing']),1.6);em=q.new('ShaderNodeEmission');em.inputs[0].default_value=(1,.60,.26,1);q.link(q.math('MULTIPLY',fc,st),em.inputs[1])
    tr=q.new('ShaderNodeBsdfTransparent');mx=q.new('ShaderNodeMixShader');q.link(fc,mx.inputs[0]);q.link(tr.outputs[0],mx.inputs[1]);q.link(em.outputs[0],mx.inputs[2]);q.link(mx.outputs[0],q.out.inputs[0])
    for i in range(n):
        o=dreh([(.05*math.sin(a*math.pi/12),.05*math.cos(a*math.pi/12)) for a in range(13)],m,(r.uniform(-xr,xr),y+r.uniform(-1,2),r.uniform(*zr)),n=28);o.scale=(r.uniform(1.2,2.8),)*3
def studio(wand='39342F'):
    box((14,9,.2),(0,1.5,-.1),marmor(),bev=.03)
    box((30,.2,16),(0,8.5,5),mat('wand',lin(wand),.9),bev=0)
    licht((-3.2,-3.4,4.2),(0,0,.5),270,2.2,(1,.93,.84));licht((3.6,2.4,2.8),(0,0,.6),210,1.4,(1,.72,.42));licht((2.6,-4,1.6),(0,0,.5),38,2.5,(.85,.92,1))
    licht((0,5.5,.4),(0,8.5,2.6),150,3,(1,.68,.36));welt((.20,.185,.17),.42);bokeh()
def laserraum():
    """dunkle Arbeitsfläche mit Wabenmuster, dahinter Werkstattlicht"""
    m=mat('bett',(.030,.030,.034),.50,.6);n=N(m);c=n.new('ShaderNodeTexCoord');x=n.new('ShaderNodeSeparateXYZ');n.link(c.outputs['Object'],x.inputs[0])
    n.bump(n.math('POWER',n.math('ABSOLUTE',n.math('SINE',n.math('MULTIPLY',x.outputs[1],26))),.25),.9,.03)
    box((14,12,.2),(0,2,-.1),m,bev=.03);box((30,.2,16),(0,8.5,5),mat('wand',lin('33302C'),.9),bev=0)
    licht((-3.0,-3.2,4.4),(0,0,.3),300,2.2,(1,.94,.86));licht((3.4,2.6,3.0),(0,0,.4),240,1.4,(1,.72,.42));licht((2.8,-4,1.8),(0,0,.3),45,2.5,(.82,.9,1))
    licht((0,5.5,.4),(0,8.5,2.6),150,3,(1,.68,.36));welt((.17,.16,.15),.4);bokeh(3,14,6.5,(.8,4.5),3.4,1.9)
class Laser:
    """Portal mit Laserkopf; setze() stellt den Brennpunkt ein"""
    def __init__(s,breite=3.3,h=.82):
        AL=mat('alu',(.66,.66,.68),.30,1);D=mat('lk',lin('2B2B2D'),.35,.3);G=mat('lg',GOLD,.25,1);s.h=h
        for sx in(-1,1): box((.11,9,.11),(sx*breite/2,1.5,h),AL,bev=.012)
        s.bar=obj('bar',None);box((breite+.25,.11,.13),(0,0,h+.02),AL,s.bar,bev=.012)
        s.k=obj('kopf',None,par=s.bar);box((.30,.24,.44),(0,-.175,h+.08),D,s.k,bev=.03);box((.312,.252,.04),(0,-.175,h+.17),G,s.k,bev=.004)
        box((.16,.02,.10),(0,-.297,h-.02),mat('glas',(.55,.25,.05),.1,.4),s.k,bev=.004)
        dreh([(0,0),(.028,0),(.055,.06),(.055,.14)],mat('duese',(.06,.06,.065),.28,.9),(0,-.175,h-.28),s.k,n=32);s.zd=h-.28
        s.sp=dreh([(.016*math.sin(a*math.pi/10),.016*math.cos(a*math.pi/10)) for a in range(11)],mat('spot',(1,1,1),emit=90,ecol=(1,.72,.38)),n=20)
        s.st=dreh([(.0018,0),(.0018,1)],mat('strahl',(1,1,1),emit=5,ecol=(1,.6,.3)),n=10)
        s.l=bpy.data.lights.new('sl','POINT');s.l.energy=9;s.l.color=(1,.50,.16);s.l.shadow_soft_size=.02;s.lo=obj('sl',s.l)
        fm=mat('funke',(1,1,1),emit=40,ecol=(1,.62,.25));s.fu=[dreh([(.006*math.sin(a*math.pi/6),.006*math.cos(a*math.pi/6)) for a in range(7)],fm,n=8) for _ in range(12)]
    def funken(s,f,x,y,z,an):
        for i,o in enumerate(s.fu):
            T=f+i*.77;k=int(T//7);a=(T%7)/7;q=np.random.default_rng(k*31+i);w=q.uniform(0,2*np.pi);v=q.uniform(.10,.30)
            o.hide_render=not an;o.location=(x+math.cos(w)*v*a,y+math.sin(w)*v*a,z+.006+max(0,q.uniform(.25,.6)*a-.9*a*a));o.scale=((1-a)**.7*q.uniform(.5,1.2),)*3
    def setze(s,x,y,z,an=True,f=None):
        if f is not None: s.funken(f,x,y,z,an)
        s.bar.location=(0,y+.175,0);s.k.location=(x,0,0);s.sp.location=(x,y,z+.004);s.lo.location=(x,y,z+.05);s.st.location=(x,y,z);s.st.scale=(1,1,s.zd-z)
        for o in(s.sp,s.lo,s.st): o.hide_render=not an
# ---------- Produkte (liegen lokal auf z=0)
def brett(loc=(0,0,0),par=None):
    e=obj('brett',None,loc,par);platte(1.5,2.1,.06,.17,holz(),par=e,loch=(.075,0,.86));gm=gravmat('gravur.png',BRAND)
    decal(gm,1.2,1.3,(0,-.16,.0612),e);return e,gm
BRETT=(-.16,1.3)   # Mitte y und Höhe der Gravur
def tasse(loc=(0,0,0),farbe='F6F3EC',druck='tasse.png',dfarbe=ANTH,par=None,metal=0):
    e=obj('tasse',None,loc,par);k=mat('keramik',lin(farbe),.12)
    dreh([(0,0),(.37,0),(.41,.02),(.42,.06),(.42,.93),(.412,.95),(.40,.95),(.392,.93),(.392,.10),(.36,.07),(0,.07)],k,par=e,n=96)
    dreh([(0,.80),(.392,.80)],mat('kaffee',lin('2A1407'),.08),par=e,n=48)
    rohr([(.40,0,.76),(.66,0,.75),(.72,0,.48),(.64,0,.22),(.40,0,.18)],.048,k,e)
    gm=gravmat(druck,dfarbe,.3,metal,glut=(1,.62,.22));zyl_decal(gm,.4215,.16,.86,-80,80,e);return e,gm
def untersetzer(loc=(0,0,0),par=None,rz=0):
    e=obj('unt',None,loc,par);e.rotation_euler[2]=math.radians(rz);r,h=.42,.05
    dreh([(0,0),(r-.012,0),(r,.010),(r,h-.010),(r-.012,h),(0,h)],holz('E2BE8A','C39A60','x'),par=e,n=72);decal(gravmat('logo.png',BRAND),r*1.72,r*1.72,(0,0,h+.0012),e);return e
def schild(loc=(0,0,0),par=None):
    e=obj('schild',None,loc,par);box((.86,.86,.05),(0,0,.025),schiefer(),e,bev=.006);decal(gravmat('logo.png',lin('C9C5BC'),.6),.74,.74,(0,0,.0512),e);return e
def anhaenger(loc=(0,0,0),par=None,rz=0):
    e=obj('anh',None,loc,par);e.rotation_euler[2]=math.radians(rz);platte(1.0,.36,.03,.09,holz('E2BE8A','C39A60','x'),par=e,loch=(.035,-.41,0))
    decal(gravmat('logo_breit.png',BRAND),.66,.224,(.06,0,.0312),e)
    a=np.linspace(0,2*np.pi,17);dreh([(.10+.011*math.cos(t),.011*math.sin(t)) for t in a],mat('ring',(.8,.8,.82),.2,1),(-.50,0,.035),e,n=40,rot=(0,14,0));return e
def fotomat():
    m=mat('foto',rough=.42);n=N(m);t=n.new('ShaderNodeTexImage');t.image=bild('foto.jpg',True);n.link(t.outputs[0],n.b.inputs['Base Color']);return m
PW,PH,PD,NX,NY=1.8,2.4,.04,4,5
def puzzle(loc=(0,0,0),par=None,s=1):
    """Puzzle aus einzelnen Teilen: liefert [(objekt, heimat-xy, zelle)]"""
    e=obj('puzzle',None,loc,par);e.scale=(s,)*3;fm=fotomat();rm=mat('kante',lin('4A2E15'),.75);T,_=PZ.teile(NX,NY);out=[];sx,sy=PW/NX,PH/NY
    for p in T:
        P=p['poly'];c=p['mitte'];v2=[Vector(((x-c[0])*sx,(y-c[1])*sy)) for x,y in P]
        vv,_,ff,_,_,_=delaunay_2d_cdt(v2,[],[list(range(len(v2)))],2,1e-6);tri=[]
        for q in ff:
            a,b,d=q
            if (vv[b]-vv[a]).cross(vv[d]-vv[a])<0: b,d=d,b
            tri.append((a,b,d))
        uv=[((x/sx+c[0])/NX,(y/sy+c[1])/NY) for x,y in vv]
        me=meshdata([(x,y,0) for x,y in vv],tri,fm,False,uv);me.materials.append(rm)
        hx,hy=(c[0]-NX/2)*sx,(c[1]-NY/2)*sy;o=obj('teil',me,(hx,hy,PD),e);so=o.modifiers.new('s','SOLIDIFY');so.thickness=PD;so.offset=-1;so.material_offset=1;so.material_offset_rim=1
        o.scale=(.988,.988,1);out.append((o,(hx,hy),(p['i'],p['j'])))
    return e,out
def logo3d(loc):
    G=mat('logo',GOLD,.24,1);lo=obj('logo',None,loc)
    for p in ([(0,0),(54,0),(109.5,84.1),(82.5,125.0)],[(105,0),(161,0),(242.6,123.6),(214.6,166.1)],[(136.2,68.5),(159.2,103.4),(113.8,172.3),(90.7,137.4)],[(301.3,0),(329,0),(251.0,118.2),(237.2,97.2)],[(223.3,0),(251.6,0),(212.3,59.5),(198.2,38.1)]):
        c=bpy.data.curves.new('l','CURVE');c.dimensions='2D';c.fill_mode='BOTH';s=c.splines.new('POLY');s.points.add(len(p)-1)
        for q,(a,b) in zip(s.points,p): q.co=((a-164.5)*.0030,(83-b)*.0030,0,1)
        s.use_cyclic_u=True;c.extrude=.045;c.bevel_depth=.006;o=obj('l',c,par=lo,m=G);o.rotation_euler=(math.pi/2,0,0)
    return lo
# ---------- Szenen: liefern update(f)
def s_zahl():
    """Rückblick: ein Tisch voller gedruckter Teile"""
    studio();r=np.random.default_rng(5);F=['D5A34A','2B2B2D','F4EFE6','A34A1C','5E86A8','4B5A3C','E9C9A0','6B2E1A'];M=[druckmat(c) for c in F];W=druckmat('F4EFE6');Gd=druckmat('D5A34A')
    stern=[((.30 if i%2==0 else .13)*math.cos(i*math.pi/5+math.pi/2),(.30 if i%2==0 else .13)*math.sin(i*math.pi/5+math.pi/2)) for i in range(10)]
    herz=[(.017*16*math.sin(a)**3,.017*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))) for a in np.linspace(0,2*np.pi,48,endpoint=False)]
    zahn=[((.27 if (i%4)<2 else .20)*math.cos(i*math.pi/16),(.27 if (i%4)<2 else .20)*math.sin(i*math.pi/16)) for i in range(32)]
    vasen=[[(0,0),(.13,0),(.20,.12),(.21,.30),(.12,.52),(.10,.62),(.14,.70),(.125,.70),(.085,.62),(.105,.52),(0,.50)],[(0,0),(.16,0),(.19,.10),(.10,.34),(.09,.44),(.17,.60),(.155,.60),(.075,.44),(0,.42)],[(0,0),(.18,0),(.24,.26),(.22,.40),(.205,.40),(.225,.26),(0,.04)]]
    namen=['MIA','BEN','LUNA','PAUL','EMMA','OSKAR','LEA','MAX','IDA','FINN']
    for j in range(11):
        for i in range(7):
            x=(i-3)*.74+r.uniform(-.10,.10)+(.37 if j%2 else 0);y=-1.9+j*.72+r.uniform(-.08,.08);k=r.integers(0,6);m=M[r.integers(0,len(M))];rz=r.uniform(-25,25)
            if k==0: o=dreh(vasen[r.integers(0,3)],m,(x,y,0),n=40 if r.random()<.5 else 7,smooth=False) if r.random()<.5 else dreh(vasen[r.integers(0,3)],m,(x,y,0),n=48)
            elif k==1:
                t=namen[r.integers(0,len(namen))];e=obj('n',None,(x,y,0));e.rotation_euler[2]=math.radians(rz);platte(.20+.12*len(t),.30,.05,.10,m,par=e);text(t,.20,.012,Gd if m is not M[0] else W,(0,-.005,.052),e)
            elif k==2: o=flaeche([herz],.10,m,(x,y,0));o.rotation_euler[2]=math.radians(rz)
            elif k==3: o=flaeche([stern],.09,m,(x,y,0));o.rotation_euler[2]=math.radians(rz*3)
            elif k==4: o=flaeche([zahn,kreis2(.07)],.12,m,(x,y,0));o.rotation_euler[2]=math.radians(rz)
            else: o=box((.34,.34,.34),(x,y,.17),m,bev=.03);o.rotation_euler[2]=math.radians(rz*2)
    def up(f):
        t=f/64;kamera((-.9+1.2*ease(t),-6.3+1.5*t,1.25+.85*ease(t)),(0,1.6-.3*t,1.05-.1*t),36,2.0,(0,-1.6+1.2*t,.2))
    return up
def s_gravur():
    laserraum();e,gm=brett();L=Laser();y0=BRETT[0]-BRETT[1]/2
    def up(f):
        V=min(max((f-6)/72,0),1);an=6<=f<78;setV(gm,V if f<78 else 2);y=y0+V*BRETT[1]+ease((f-78)/15)*1.25
        x=.56*math.sin(f*.62) if an else .56*math.sin(78*.62);L.setze(x,y,.06,an,f)
        if f<36: kamera((-1.72+.10*f/36,y-.46,.36),(.15,y+.03,.13),31,1.5,(x*.5,y,.06))
        else:
            t=(f-36)/58;kamera(kreis((0,-.1),4.6-.7*ease(t),-22+30*ease(t),3.7+.6*ease(t)),(0,.85-.35*ease(t),.0),33,2.6,(0,-.2,.06))
    return up
def s_puzzle():
    laserraum();licht((-1.5,-2.5,5),(0,0,0),260,3,(1,.96,.9));B=obj('roh',None);box((PW,PH,PD-.002),(0,0,(PD-.002)/2),mat('kante',lin('4A2E15'),.75),B,bev=0)
    me=meshdata([(-PW/2,-PH/2,PD),(PW/2,-PH/2,PD),(PW/2,PH/2,PD),(-PW/2,PH/2,PD)],[(0,1,2,3)],fotomat(),False,[(0,0),(1,0),(1,1),(0,1)]);obj('bildflaeche',me,par=B)
    km=gravmat('schnitt.png',lin('1E1208'));decal(km,PW,PH,(0,0,PD+.0012),B);e,T=puzzle();L=Laser();r=np.random.default_rng(3)
    Z=[(o,h,r.uniform(-1,1,3),math.hypot(*h)) for o,h,_ in T];letzt=min(range(len(T)),key=lambda i:abs(T[i][2][0]-2)+abs(T[i][2][1]-2))
    def up(f):
        U=min(max((f-4)/28,0),1);an=4<=f<32;setV(km,U,0);L.setze(-PW/2+U*PW,.95*math.sin(f*.55) if an else 0,PD,an,f);L.bar.location[1]+=ease((f-32)/9)*3.9
        teile=f>=38
        for o in B.children: o.hide_render=teile
        for i,(o,h,z,d) in enumerate(Z):
            o.hide_render=not teile;a=ease((f-38-d*5)/16)*(1-ease((f-68-d*4)/18))
            if i==letzt: a=ease((f-38)/16)*(1-eout((f-90)/9))*1.7
            o.location=(h[0]*(1+.32*a),h[1]*(1+.32*a),PD+a*(.26+.10*z[0])+.03*a*math.sin(f*.21+i));o.rotation_euler=(z[1]*.25*a,z[2]*.25*a,z[0]*.28*a)
        if f<38:
            xk=-PW/2+U*PW;kamera((-.5+.7*U,-3.5,2.3),(-.3+.5*U,.75,0),34,2.0,(xk,0,PD))
        else:
            t=(f-38)/66;kamera(kreis((0,0),3.2-.3*ease(t),10-20*ease(t),7.4-.5*ease(t)),(0,.95-.1*ease(t),.0),35,3.2,(0,0,.1))
    return up
def s_tasse():
    studio();e,gm=tasse((0,-.2,0));e2,_=tasse((1.15,1.25,0),'2B2B2D','tasse_logo.png',GOLD,metal=1);e2.rotation_euler[2]=math.radians(-18)
    for i in range(4): untersetzer((-1.2,1.2,i*.052),rz=i*37)
    u=untersetzer((-1.02,.52,.375));u.rotation_euler=(math.radians(62),0,math.radians(-14))
    def up(f):
        t=f/64;setV(gm,(f-6)/34 if f<40 else 2,0);e.rotation_euler[2]=math.radians(38-52*ease(t))
        kamera(kreis((0,-.2),4.7-.9*ease(t),-8+16*ease(t),1.75-.25*ease(t)),(0,-.1,.92-.12*ease(t)),33,2.2,(0,-.6,.5))
    return up
def s_serie():
    """Kleinserie: viele gleiche Teile mit Logo, in die Tiefe gestaffelt"""
    studio()
    for k,x in enumerate((-.95,0,.95)):
        q=schild((x,1.95,.47));q.rotation_euler=(math.radians(78),0,math.radians(5-k*5))
        for y in(1.72,2.06): box((.5,.12,.06),(x,y,.03),holz(laengs='x'),bev=.01)
    for k,(x,n) in enumerate(((-.82,6),(.12,4),(.98,5))):
        for i in range(n): untersetzer((x,.62+.10*math.cos(k*2),i*.052),rz=i*41+k*20)
    u=untersetzer((-.36,.06,.388));u.rotation_euler=(math.radians(66),0,math.radians(-10))
    for j in range(3):
        for i,x in enumerate((-.47,.53)): anhaenger((x+.03*math.sin(j*2+i),-.80-j*.40,0),rz=4*math.sin(j*1.7+i*2)).scale=(.8,)*3
    def up(f):
        t=f/74;kamera((-.95+1.7*ease(t),-6.7+.8*ease(t),3.6-.45*ease(t)),(0,.60,.50),33,2.8,(0,.2,.3))
    return up
def s_ende():
    studio();st=obj('st',None,(-.52,1.62,0));e,_=brett(par=st);e.location=(0,-.30,.95);e.rotation_euler=(math.radians(62),0,0);st.rotation_euler[2]=math.radians(7);st.scale=(.66,)*3
    box((1.0,.5,.9),(0,.42,.45),holz(laengs='x'),st,bev=.02)
    t1,_=tasse((.52,1.40,0));t1.rotation_euler[2]=math.radians(24);t2,_=tasse((1.02,2.15,0),'2B2B2D','tasse_logo.png',GOLD,metal=1);t2.rotation_euler[2]=math.radians(-30)
    p,T=puzzle((-.44,-.74,0),s=.52);p.rotation_euler[2]=math.radians(8);o=T[3][0];o.location=(o.location[0]+.50,o.location[1]-.30,PD);o.rotation_euler[2]=.5
    for i in range(4): untersetzer((.55,-.50,i*.052*.8),rz=i*37).scale=(.8,)*3
    anhaenger((.44,-1.40,0),rz=8).scale=(.72,)*3;anhaenger((.50,-1.10,0),rz=-5).scale=(.72,)*3
    lo=logo3d((0,1.6,2.62));licht((-1.5,-2.5,4.4),(0,1.6,3),60,1.2,(1,.9,.75));licht((1.8,-1,3.0),(0,1.6,3),30,.8,(1,.85,.6))
    def up(f):
        t=f/89;k=eout((f-2)/24);lo.rotation_euler=(0,0,(1-k)*2.6+.16*math.sin(t*2.2-.6));lo.scale=(max(k,.001),)*3
        kamera((-.55+.55*ease(t),-7.9+.4*ease(t),3.5),(0,.3,1.30),30,3.6,(0,0,.5))
    return up
up=globals()['s_'+SZENE]()
r=sc.render;r.engine='CYCLES';r.resolution_x=1080;r.resolution_y=1920;r.resolution_percentage=int(os.environ.get('SKALA',100));r.use_persistent_data=True
cy=sc.cycles;cy.samples=int(os.environ.get('SPP',24));cy.use_adaptive_sampling=True;cy.adaptive_threshold=.05;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE'
cy.max_bounces=3;cy.diffuse_bounces=2;cy.glossy_bounces=2;cy.transparent_max_bounces=12;cy.sample_clamp_indirect=4;cy.sample_clamp_direct=30;cy.caustics_reflective=False;cy.caustics_refractive=False
sc.view_settings.view_transform='AgX'
for lk in('AgX - Medium High Contrast','Medium High Contrast'):
    try: sc.view_settings.look=lk;break
    except TypeError: pass
sc.view_settings.exposure=float(os.environ.get('EV',.35))
r.image_settings.file_format='PNG';r.image_settings.compression=30;os.makedirs(ZIEL,exist_ok=True)
for f in ([int(x) for x in ARG[3:]] or range(DAUER[SZENE])):
    p=f'{ZIEL}/{SZENE}_{f:04d}.png'
    if os.path.exists(p):continue
    up(f);r.filepath=p[:-4]+'.tmp.png';bpy.ops.render.render(write_still=True);os.replace(p[:-4]+'.tmp.png',p)
