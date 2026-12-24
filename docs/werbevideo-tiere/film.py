"""Rendert den Tierfiguren-Werbefilm mit Blender (Python-Modul bpy, Cycles).
Aufruf: python film.py <meshordner> <zielordner> <szene> [bild ...]   szene: scan makro druck name gruppe fotos ende
Umgebung: SKALA=100 (Prozent von 1080x1920), SPP=40. Vorhandene Bilder werden übersprungen."""
import bpy,sys,os,math,numpy as np
from mathutils import Vector,Matrix
from mathutils.geometry import tessellate_polygon
HIER=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(os.path.dirname(HIER))
MESH,ZIEL,SZENE=sys.argv[1:4];FPS=25
DAUER=dict(scan=80,makro=75,druck=115,name=80,gruppe=100,fotos=75,ende=100)
LH=.0125
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
def lin(h): return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/3295 for i in(0,2,4))
GOLD=lin('D5A34A');ANTH=lin('2B2B2D');MARM=lin('F3F1ED')
ease=lambda t:(lambda t:t*t*(3-2*t))(min(max(t,0),1))
eout=lambda t:1-(1-min(max(t,0),1))**3
def back(t):
    t=min(max(t,0),1)-1;return 1+2.2*t**3+1.2*t**2
# ---------- Materialien
def mat(name,col=(.5,.5,.5),rough=.5,metal=0,emit=0,ecol=None,spec=None):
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
    def z(s,space='Object'):
        c=s.new('ShaderNodeTexCoord');x=s.new('ShaderNodeSeparateXYZ');s.link(c.outputs[space],x.inputs[0]);return x.outputs
def figmat(name,lines=.13,rough=.46,scan=False,heat=False,cap=False,lh=.0075):
    m=mat(name,rough=rough);n=N(m);a=n.new('ShaderNodeVertexColor',layer_name='Col');n.link(a.outputs[0],n.b.inputs['Base Color'])
    xyz=n.z()
    if cap: # oberste Schicht: Bahnen im 45°-Winkel
        w=n.math('SINE',n.math('MULTIPLY',n.math('ADD',xyz[0],xyz[1]),2*math.pi/.022))
        st=.9
    else: w=n.math('SINE',n.math('MULTIPLY',xyz[2],2*math.pi/lh));st=lines
    bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=st;bp.inputs['Distance'].default_value=.003
    n.link(w,bp.inputs['Height']);n.link(bp.outputs[0],n.b.inputs['Normal'])
    if heat:
        h=n.new('ShaderNodeAttribute',attribute_name='heat');n.b.inputs['Emission Color'].default_value=(1,.22,.03,1)
        n.link(n.math('MULTIPLY',h.outputs['Fac'],1.6),n.b.inputs['Emission Strength'])
    if scan:
        v=n.new('ShaderNodeValue');v.name='H';d=n.math('SUBTRACT',v.outputs[0],xyz[2])
        glow=n.math('MULTIPLY',n.math('POWER',n.math('MAXIMUM',n.math('SUBTRACT',1,n.math('MULTIPLY',n.math('ABSOLUTE',d),22)),0),3),9)
        n.b.inputs['Emission Color'].default_value=(1,.55,.16,1);n.link(glow,n.b.inputs['Emission Strength'])
        tr=n.new('ShaderNodeBsdfTransparent');mx=n.new('ShaderNodeMixShader');n.link(n.math('GREATER_THAN',d,0),mx.inputs[0])
        n.link(tr.outputs[0],mx.inputs[1]);n.link(n.b.outputs[0],mx.inputs[2]);n.link(mx.outputs[0],n.out.inputs[0])
    return m
def marmor():
    m=mat('marmor',MARM,.16);n=N(m);c=n.new('ShaderNodeTexCoord')
    n1=n.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=.55;n1.inputs['Detail'].default_value=9;n1.inputs['Distortion'].default_value=1.1;n.link(c.outputs['Object'],n1.inputs['Vector'])
    v=n.math('ABSOLUTE',n.math('SUBTRACT',n1.outputs[0],.5));r=n.new('ShaderNodeValToRGB');n.link(v,r.inputs[0])
    e=r.color_ramp.elements;e[0].position=0;e[0].color=(.30,.285,.27,1);e[1].position=.05;e[1].color=(.78,.755,.72,1)
    x=r.color_ramp.elements.new(.012);x.color=(.52,.49,.45,1)
    n.link(r.outputs[0],n.b.inputs['Base Color']);return m
def pei():
    m=mat('pei',(.030,.028,.027),.42,.35);n=N(m);t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=160
    c=n.new('ShaderNodeTexCoord');n.link(c.outputs['Object'],t.inputs['Vector']);b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.35;b.inputs['Distance'].default_value=.004
    n.link(t.outputs[0],b.inputs['Height']);n.link(b.outputs[0],n.b.inputs['Normal']);return m
# ---------- Objekte
def obj(n,d,loc=(0,0,0),par=None,m=None):
    o=bpy.data.objects.new(n,d);sc.collection.objects.link(o);o.location=loc
    if par:o.parent=par
    if m:d.materials.append(m)
    return o
def meshdata(v,f,c=None,m=None,extra=None,smooth=True):
    me=bpy.data.meshes.new('m');nf=len(f);me.vertices.add(len(v));me.vertices.foreach_set('co',np.asarray(v,'f').ravel())
    f=np.asarray(f,'i');k=f.shape[1];me.loops.add(nf*k);me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(nf);me.polygons.foreach_set('loop_start',np.arange(nf,dtype='i')*k)
    me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.full(nf,smooth))
    if c is not None:
        a=me.color_attributes.new('Col','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.c_[c,np.ones(len(c))].astype('f').ravel())
    if extra is not None:
        a=me.attributes.new('heat','FLOAT','POINT');a.data.foreach_set('value',np.asarray(extra,'f'))
    if m:me.materials.append(m)
    return me
def laden(n,augen=True):
    d=np.load(f'{MESH}/{n}.npz');v,f,c=d['v'],d['f'],d['c']
    if augen: # runde Augen als feine Kugeln
        a,b=np.meshgrid(np.linspace(0,2*np.pi,28,endpoint=False),np.linspace(.02,np.pi-.02,16),indexing='ij');u=np.stack([np.sin(b)*np.cos(a),np.sin(b)*np.sin(a),np.cos(b)],-1).reshape(-1,3)
        i,j=np.meshgrid(np.arange(28),np.arange(15),indexing='ij');A=(i*16+j).ravel();B=((i+1)%28*16+j).ravel();q=np.r_[np.c_[A,A+1,B],np.c_[B,A+1,B+1]]
        for e in d['e']: f=np.r_[f,q+len(v)];v=np.r_[v,u*e[3]+e[:3]];c=np.r_[c,np.tile(e[4:],(len(u),1))]
    return v,f,c
_mc={}
def tier(n,m,loc=(0,0,0),par=None,s=1,rz=0):
    if n not in _mc:_mc[n]=meshdata(*laden(n),m)
    o=obj(n,_mc[n],loc,par);o.scale=(s,)*3;o.rotation_euler[2]=math.radians(rz);return o
def box(sz,loc,m,par=None,bev=.012,seg=3):
    x,y,z=[a/2 for a in sz];v=[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=obj('box',meshdata(v,f,None,m),loc,par)
    if bev:
        b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=seg;w=o.modifiers.new('w','WEIGHTED_NORMAL')
    return o
def dreh(prof,m,loc=(0,0,0),par=None,n=64,rot=None,smooth=True):
    """Drehkörper aus Profil [(r,z)...]"""
    p=np.array(prof);a=np.linspace(0,2*np.pi,n,endpoint=False);k=len(p)
    v=np.concatenate([np.c_[r*np.cos(a),r*np.sin(a),np.full(n,z)] for r,z in p]);f=[]
    for i in range(k-1):
        for j in range(n): f.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    o=obj('dreh',meshdata(v,f,None,m,smooth=smooth),loc,par)
    if rot:o.rotation_euler=[math.radians(q) for q in rot]
    if smooth:
        e=o.modifiers.new('e','EDGE_SPLIT');e.split_angle=.6
    return o
def rohr(P,r,m,par=None):
    c=bpy.data.curves.new('r','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=4;s=c.splines.new('BEZIER');s.bezier_points.add(len(P)-1)
    for b,p in zip(s.bezier_points,P): b.co=p;b.handle_left_type=b.handle_right_type='AUTO'
    return obj('rohr',c,par=par,m=m)
def text(t,sz,ex,m,loc=(0,0,0),par=None,font='BarlowCondensed-700-latin.ttf'):
    c=bpy.data.curves.new('t','FONT');c.body=t;c.size=sz;c.extrude=ex;c.bevel_depth=.0008;c.bevel_resolution=1;c.align_x='CENTER';c.align_y='CENTER'
    c.font=bpy.data.fonts.load(ROOT+'/docs/werbevideo/fonts/'+font,check_existing=True);return obj('t',c,loc,par,m)
def platte(w,d,h,r,m,loc=(0,0,0),par=None):
    q=[]
    for cx,cy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for a in np.radians(np.linspace(a0,a0+90,9)): q.append((cx*(w/2-r)+r*math.cos(a),cy*(d/2-r)+r*math.sin(a)))
    c=bpy.data.curves.new('p','CURVE');c.dimensions='2D';c.fill_mode='BOTH';s=c.splines.new('POLY');s.points.add(len(q)-1)
    for p,(x,y) in zip(s.points,q): p.co=(x,y,0,1)
    s.use_cyclic_u=True;c.extrude=h/2-.004;c.bevel_depth=.004;c.bevel_resolution=2
    return obj('p',c,(loc[0],loc[1],loc[2]+h/2),par,m)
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
    r=np.random.default_rng(seed);m=mat('bk',(1,.6,.25),emit=st,ecol=(1,.58,.24))
    for i in range(n):
        o=dreh([(.05*math.sin(a*math.pi/12),.05*math.cos(a*math.pi/12)) for a in range(13)],m,(r.uniform(-xr,xr),y+r.uniform(-1,2),r.uniform(*zr)),n=28);o.scale=(r.uniform(1.2,2.8),)*3
def studio(wand='39342F'):
    box((14,9,.2),(0,1.5,-.1),marmor(),bev=.03)
    w=mat('wand',lin(wand),.9);box((30,.2,16),(0,8.5,5),w,bev=0)
    licht((-3.2,-3.4,4.2),(0,0,.5),270,2.2,(1,.93,.84));licht((3.6,2.4,2.8),(0,0,.6),210,1.4,(1,.72,.42));licht((2.6,-4,1.6),(0,0,.5),38,2.5,(.85,.92,1))
    licht((0,5.5,.4),(0,8.5,2.6),150,3,(1,.68,.36));welt((.20,.185,.17),.42);bokeh()
def sockel(n,name,pm,tm,w,d,loc=(0,0,0),rz=0,m=None,oy=.1,ts=.17):
    e=obj('grp',None,loc);e.rotation_euler[2]=math.radians(rz);platte(w,d,.06,.07,pm,(0,0,0),e)
    t=tier(n,m,(0,oy,.06),e);b=[text(ch,ts,.009,tm,par=e) for ch in name];bpy.context.view_layer.update()
    ws=[max(o.dimensions[0],.02) for o in b];gap=ts*.13;x=-(sum(ws)+gap*(len(ws)-1))/2
    for o,wi in zip(b,ws): o.location=(x+wi/2,-d/2+.06+ts*.38,.069);x+=wi+gap
    return e,t,b
# ---------- Schnitt des Modells in Höhe h (für den Schichtaufbau)
def schnitt(v,f,c,h):
    z=v[:,2]-h;z=np.where(np.abs(z)<1e-6,1e-6,z);u=z<0;k=u[f].sum(1);F=[f[k==3]];Vn=[v];Cn=[c];E={};nv=len(v);ne=[];nc=[];seg=[]
    def cut(a,b):
        key=(a,b) if a<b else (b,a)
        if key not in E:
            t=z[a]/(z[a]-z[b]);E[key]=nv+len(ne);ne.append(v[a]+(v[b]-v[a])*t);nc.append(c[a])
        return E[key]
    neu=[]
    for t in f[(k==1)|(k==2)].tolist():
        q=[];
        for i in range(3):
            a,b=t[i],t[(i+1)%3]
            if u[a]:q.append(a)
            if u[a]!=u[b]:q.append(cut(a,b) if u[a] else cut(b,a))
        neu+=[(q[0],q[i],q[i+1]) for i in range(1,len(q)-1)]
        s=[x for x in q if x>=nv];seg.append(s)
    if not ne: return v,f[k==3],c,[]
    v2=np.concatenate([v,np.array(ne)]);c2=np.concatenate([c,np.array(nc)])
    nb={}
    for a,b in seg: nb.setdefault(a,[]).append(b);nb.setdefault(b,[]).append(a)
    loops=[];seen=set()
    for s in nb:
        if s in seen:continue
        L=[s];seen.add(s)
        while True:
            w=[x for x in nb[L[-1]] if x not in seen]
            if not w:break
            L.append(w[0]);seen.add(w[0])
        if len(L)>8:loops.append(L)
    loops.sort(key=len,reverse=True)
    return v2,np.concatenate([F[0],np.array(neu)]),c2,[(v2[L],c2[L]) for L in loops]
def kappe(loops,h):
    """Deckfläche je Insel; innenliegende Schleifen werden zu Löchern"""
    def innen(p,L):
        x,y=L[:,0],L[:,1];x2,y2=np.roll(x,-1),np.roll(y,-1);k=(y>p[1])!=(y2>p[1])
        return (k&(p[0]<(x2-x)*(p[1]-y)/np.where(y2==y,1e-12,y2-y)+x)).sum()%2==1
    Ls=[L for L,_ in loops];drin=[[j for j in range(len(Ls)) if j!=i and innen(L[0],Ls[j])] for i,L in enumerate(Ls)];V=[];F=[];C=[];n=0
    for i,L in enumerate(Ls):
        if len(drin[i])%2: continue
        t=[i]+[j for j in range(len(Ls)) if i in drin[j] and len(drin[j])==len(drin[i])+1]
        f=np.array(tessellate_polygon([[Vector((p[0],p[1],0)) for p in Ls[q]] for q in t]))
        if not len(f):continue
        P=np.concatenate([Ls[q] for q in t])*[1,1,0]+[0,0,h];a,b,c=P[f[:,0]],P[f[:,1]],P[f[:,2]]
        um=np.cross(b-a,c-a)[:,2]<0;f[um]=f[um][:,::-1];V.append(P);F.append(f+n);C.append(np.concatenate([loops[q][1] for q in t]));n+=len(P)
    return np.concatenate(V),np.concatenate(F),np.concatenate(C)
def gleich(L,c,n):
    P=np.r_[L,L[:1]];d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];s=np.linspace(0,d[-1],n,endpoint=False)
    Q=np.stack([np.interp(s,d,P[:,i]) for i in range(3)],1);k=np.ones(9)/9
    Q=np.stack([np.convolve(np.r_[Q[-4:,i],Q[:,i],Q[:4,i]],k,'valid') for i in range(3)],1)
    ci=np.clip(np.searchsorted(d,s),0,len(c)-1);return Q,c[ci],d[-1]
def raupe(Q,C,r,heiss):
    """Frisch gelegte Kunststoffbahn als Schlauch mit Hitze-Attribut"""
    T=np.gradient(Q,axis=0);T[:,2]=0;T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9;S_=np.c_[-T[:,1],T[:,0],T[:,2]*0]
    a=np.linspace(0,2*np.pi,10,endpoint=False);n=len(Q);v=(Q[:,None]+S_[:,None]*(np.cos(a)*r*1.25)[None,:,None]+np.array([0,0,1])*(np.sin(a)*r*.8)[None,:,None]).reshape(-1,3)
    i=np.arange(n-1)[:,None]*10;j=np.arange(10);f=np.stack([i+j,i+(j+1)%10,i+10+(j+1)%10,i+10+j],-1).reshape(-1,4)
    f=np.r_[f,[(0,1,2,3)]];return v,f,np.repeat(C,10,0),np.repeat(np.exp(-heiss/.07),10)
# ---------- Drucker
class Drucker:
    def __init__(s):
        A=mat('gehaeuse',lin('313134'),.38);D=mat('dunkel',lin('151516'),.5);ST=mat('stahl',(.55,.55,.56),.24,1);G=mat('goldteil',GOLD,.25,1);ME=mat('messing',(.80,.52,.20),.20,1);W=mat('hell',lin('E9E5DE'),.35)
        box((2.5,2.4,.34),(0,.1,-.30),A,bev=.05);box((2.0,1.9,.05),(0,0,-.085),D,bev=.015);platte(1.86,1.76,.022,.06,pei(),(0,0,-.022))
        box((.5,.02,.012),(0,-1.106,-.25),G,bev=.004);box((.42,.03,.16),(.85,-1.10,-.30),D,bev=.01)
        for x in(-1.36,1.36): box((.17,.24,2.7),(x,.42,.86),A,bev=.03);box((.03,.03,2.6),(x*.93,.27,.86),ST,bev=.008)
        box((2.9,.26,.17),(0,.42,2.25),A,bev=.03);box((.62,.006,.012),(0,.286,2.25),G,bev=.002)
        s.z=obj('achse',None);box((2.62,.13,.15),(0,.42,.30),D,s.z,bev=.02);box((2.6,.03,.03),(0,.345,.335),ST,s.z,bev=.006);box((2.6,.03,.03),(0,.345,.265),ST,s.z,bev=.006)
        for x in(-1.36,1.36): box((.24,.30,.26),(x,.40,.30),W,s.z,bev=.04)
        s.k=obj('kopf',None);H=s.k
        s.arm=box((.10,1,.09),(0,.5,.33),D,H,bev=.02)
        box((.32,.25,.36),(0,.0,.37),W,H,bev=.045,seg=5);box((.33,.18,.05),(0,0,.185),D,H,bev=.012)
        dreh([(.0,.0),(.112,.0),(.112,.012),(.098,.014),(.094,.002),(0,.002)],D,(0,-.127,.40),H,rot=(90,0,0))
        dreh([(0,.01),(.03,.01),(.03,.02),(0,.022)],G,(0,-.127,.40),H,rot=(90,0,0))
        for i in range(9):
            b=box((.030,.004,.072),(.056*math.cos(i*.698),-.131,.40+.056*math.sin(i*.698)),A,H,bev=0);b.rotation_euler=(0,-i*.698+math.pi/2+.5,0)
        for x in(-.125,.125):
            for z in(.24,.51): dreh([(0,.012),(.011,.012),(.013,.006),(.013,0)],ST,(x,-.124,z),H,n=20,rot=(90,0,0))
        box((.10,.10,.055),(0,0,.118),mat('heiz',(.42,.36,.30),.35,1),H,bev=.008)
        dreh([(0,0),(.0075,0),(.034,.040),(.036,.044)],ME,(0,0,0),H,n=48);dreh([(.044,.044),(.044,.078),(.026,.082),(.026,.095)],ME,(0,0,0),H,n=6,smooth=False)
        for sx in(-1,1):
            q=box((.035,.07,.12),(sx*.095,0,.125),D,H,bev=.012);q.rotation_euler=(0,sx*.45,0)
        dreh([(.012,0),(.012,.05)],G,(0,0,.55),H)
        s.glut=bpy.data.lights.new('g','POINT');s.glut.energy=.10;s.glut.color=(1,.35,.08);s.glut.shadow_soft_size=.012;obj('g',s.glut,(0,-.03,.012),H)
        s.schl=None;s.TU=mat('schlauch',(.75,.75,.73),.2)
    def setze(s,p):
        s.k.location=p;s.z.location=(0,0,p[2]);L=.36-p[1];s.arm.scale=(1,max(L,.08),1);s.arm.location=(0,L/2+.02,.33)
        if s.schl:bpy.data.objects.remove(s.schl)
        s.schl=rohr([(p[0],p[1],p[2]+.58),(p[0]*.8,p[1]+.15,p[2]+.95),(.3,.8,max(p[2]+1.0,1.9)),(.6,1.6,1.7)],.013,s.TU)
def spulen(y=2.3):
    sw=mat('sp',lin('1C1C1E'),.35)
    for i,h in enumerate(('F4EFE6','D9A56C','7A3A1F','17171A','B4541F')):
        x=-1.7+i*.85;m=mat('fil',lin(h),.33);n=N(m);x_=n.z()[2];b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.5;b.inputs['Distance'].default_value=.01;n.link(n.math('SINE',n.math('MULTIPLY',x_,300)),b.inputs['Height']);n.link(b.outputs[0],n.b.inputs['Normal'])
        for lv in(0,1):
            z=.32+lv*1.05
            dreh([(.12,-.13),(.31,-.13),(.31,.13),(.12,.13)],m,(x,y,z),rot=(90,0,70 if (i+lv)%2 else 62));
            for q in(-.15,.15):
                g=dreh([(.09,-.012),(.37,-.012),(.37,.012),(.09,.012)],sw,(x,y,z),rot=(90,0,70 if (i+lv)%2 else 62));g.location=Vector((x,y,z))+g.rotation_euler.to_matrix()@Vector((0,0,q))
    hz=mat('holz',lin('8A5E38'),.5)
    for z in(-.09,.96,2.01): box((6,.7,.05),(0,y,z),hz,bev=.01)
def werkstatt():
    spulen();w=mat('wand',lin('4A4038'),.9);box((30,.2,16),(0,4.6,4),w,bev=0);box((12,6,.2),(0,1,-.57),mat('tisch',lin('6E4A2D'),.45),bev=.03)
    licht((-3,-3,3.6),(0,0,.4),230,1.8,(1,.94,.86));licht((2.8,1.4,2.6),(0,0,.5),120,1.0,(1,.70,.38));licht((2.6,-3.2,1.2),(0,0,.5),28,2.2,(.82,.9,1));licht((0,1.6,3.4),(0,2.6,.8),70,2.5,(1,.75,.48))
    welt((.2,.185,.17),.35);bokeh(4,9,4.0,(2.2,3.6),2.6,2)
# ---------- Szenen: liefern update(f)
def s_scan():
    v,f,c=laden('oskar');m=figmat('scan',scan=True);o=obj('o',meshdata(v,f,c,m))
    wm=mat('draht',GOLD,emit=.95,ecol=(1,.50,.14));n=N(wm);hv=n.new('ShaderNodeValue');hv.name='H';z=n.z()[2];tr=n.new('ShaderNodeBsdfTransparent');mx=n.new('ShaderNodeMixShader')
    n.link(n.math('GREATER_THAN',z,hv.outputs[0]),mx.inputs[0]);n.link(tr.outputs[0],mx.inputs[1]);n.link(n.b.outputs[0],mx.inputs[2]);n.link(mx.outputs[0],n.out.inputs[0])
    w=obj('w',meshdata(v,f,None,wm));d=w.modifiers.new('d','DECIMATE');d.ratio=.0095;wf=w.modifiers.new('w','WIREFRAME');wf.thickness=.0034;wf.use_even_offset=False
    bo=mat('boden',lin('1B1B1D'),.22);box((30,30,.1),(0,0,-.05),bo,bev=0)
    rg=mat('ring',GOLD,emit=5,ecol=(1,.56,.18))
    for r in(.62,.70): dreh([(r,.0),(r+.006,.0),(r+.006,.004),(r,.004),(r,0)],rg,n=160)
    for i in range(48):
        a=i/48*2*math.pi;b=box((.035 if i%4 else .06,.004,.003),(.76*math.cos(a),.76*math.sin(a),.002),rg,bev=0);b.rotation_euler[2]=a
    sr=dreh([(.60,-.002),(.608,-.002),(.608,.002),(.60,.002),(.60,-.002)],rg,n=160)
    licht((-2.4,-2.6,3.2),(0,0,.5),130,1.6,(1,.93,.84));licht((2.4,1.8,2.2),(0,0,.6),150,1.0,(1,.70,.38));licht((2.2,-3,1),(0,0,.5),22,2,(.8,.9,1));welt((.03,.03,.034),1)
    def up(f):
        t=f/79;h=-.02+1.09*ease((t-.24)/.62);m.node_tree.nodes['H'].outputs[0].default_value=h;wm.node_tree.nodes['H'].outputs[0].default_value=h
        sr.location[2]=max(h,.004);sr.hide_render=not(.24<t<.88)
        kamera(kreis((0,0),3.6-.35*t,-62+88*ease(t*.94+.03),1.25-.25*t),(0,0,.60),31,2.2,(0,-.1,.6))
    return up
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
def s_makro():
    v,f,c=laden('oskar',False);P=Drucker();werkstatt();m=druckteile(True);ST=dict(o=[]);h0=round(.42/LH)
    def up(f_):
        t=f_/74;u=.10+t*1.85;k=int(u);h=(h0+k)*LH;p=druckbild(ST,v,f,c,h,m,u-k,True);P.setze((p[0],p[1],h+LH*1.0))
        a=-34+26*ease(t);z=h
        kamera(kreis((0,.05),1.52-.22*t,a,z+.42-.10*t),(p[0]*.38,.02+p[1]*.2,z+.06),29,1.6,(p[0]*.5,p[1]*.6-.05,h))
    return up
def s_druck():
    roh=laden('oskar',False);voll=laden('oskar');P=Drucker();werkstatt();m=druckteile(False);ST=dict(o=[])
    def up(f_):
        t=f_/114;w=ease(min(t/.86,1))*.35+min(t/.86,1)*.65;h=max(round(w*1.06/LH),2)*LH;fertig=t>.86
        p=druckbild(ST,*(voll if h>.97 else roh),min(h,1.045),m,(f_*.083)%1)
        if p is not None:ST['p']=p
        p=ST.get('p',(0,0,0));e=ease((t-.86)/.12);H=min(h,1.045)+LH*.3
        P.setze((p[0]*(1-e)+.75*e,p[1]*(1-e)+.1*e,H+.32*e))
        kamera(kreis((0,.05),4.9-.9*ease(t),-36+58*t,1.25+.25*t),(0,.05,.56+.12*t),33,1.6,(0,-.15,.5))
    return up
BRAUN=lambda:mat('braun',lin('6B2E1A'),.45);SCHW=lambda:mat('schw',lin('1A1A1C'),.42)
def s_name():
    studio();m=figmat('fig');e,t,b=sockel('oskar','OSKAR',BRAUN(),mat('weiss',lin('F4EFE6'),.4),1.02,1.40,m=m,oy=.15,ts=.27)
    z0=[o.location[2] for o in b]
    def up(f):
        q=f/79
        for i,o in enumerate(b):
            k=(f-8-i*5)/13;o.location[2]=z0[i]+max(1-back(k),0)*.55;o.hide_render=k<=0;o.rotation_euler=((1-eout(k))*1.6,0,0)
        kamera(kreis((0,-.05),3.7-.75*ease(q),-30+44*ease(q),1.42-.10*q),(0,-.10,.60+.07*ease(q)),39,2.0,(0,-.35,.5))
    return up
def gruppe(m):
    H=mat('creme',lin('EFE7D8'),.45);T=mat('txr',lin('A34A1C'),.4);W=mat('txw',lin('F4EFE6'),.4);G=mat('txg',GOLD,.3,.6);N_=mat('grau',lin('3A3939'),.45)
    return dict(jordan=sockel('jordan','JORDAN',SCHW(),T,1.02,1.62,m=m,oy=.10,ts=.25),katze=sockel('katze','MINKA',N_,G,.80,1.06,m=m,oy=.12,ts=.21),
        pony=sockel('pony','LUNA',mat('gruen',lin('4B5A3C'),.5),W,.80,1.90,m=m,oy=.14,ts=.24),oskar=sockel('oskar','OSKAR',BRAUN(),W,1.02,1.40,m=m,oy=.16,ts=.27))
def s_gruppe():
    studio();g=gruppe(figmat('fig'))
    for k,(x,y,r) in dict(jordan=(-2.45,.1,-7),katze=(-.80,-.05,-9),pony=(.92,.30,-20),oskar=(2.45,.05,-6)).items():
        e=g[k][0];e.location=(x,y,0);e.rotation_euler[2]=math.radians(r)
    X=[-2.45,-.80,.80,2.45]
    def up(f):
        t=f/99*3;i=min(int(t),2);q=t-i;x=X[i]+(X[i+1]-X[i])*(ease(q)*.75+q*.25);hz=[.36,.44,.60,.50];z=hz[i]+(hz[i+1]-hz[i])*ease(q)
        kamera((x-.42+.30*f/99,-3.6,1.45+.25*z),(x,-.12,z+.12),33,1.8,(x,-.30,z))
    return up
def s_fotos():
    studio();r=mat('rahmen',lin('232325'),.3);g=mat('gk',GOLD,.22,1);A=[]
    box((4,.12,5),(0,.62,2.4),mat('tafel',lin('2A2A2C'),.6),bev=.02);zz=2.74
    for i,(d,cr) in enumerate((('zwei-hunde',(.12,.325,.88,.715)),('jordan',(.24,.24,.82,.80)),('jordan-oskar',(.13,.30,.81,.865)))):
        im=bpy.data.images.load(f'{ROOT}/docs/bilder-quellen/echt/{d}.jpg');iw,ih=im.size;x0,y0,x1,y1=cr;W=1.08;HH=W*((y1-y0)*ih)/((x1-x0)*iw)
        zz-=HH+.175;e=obj('f',None,(0,.50,zz));box((W+.12,.05,HH+.12),(0,.03,HH/2+.06),r,e,bev=.012);box((W+.03,.012,HH+.03),(0,.0,HH/2+.06),g,e,bev=.003)
        me=meshdata([(-W/2,-.008,.06),(W/2,-.008,.06),(W/2,-.008,.06+HH),(-W/2,-.008,.06+HH)],[(0,1,2,3)],smooth=False);uv=me.uv_layers.new(name='u')
        for l,co in zip(uv.data,((x0,1-y1),(x1,1-y1),(x1,1-y0),(x0,1-y0))):l.uv=co
        pm=mat('foto',rough=.35);n=N(pm);t=n.new('ShaderNodeTexImage');t.image=im;n.link(t.outputs[0],n.b.inputs['Base Color']);n.link(t.outputs[0],n.b.inputs['Emission Color']);n.b.inputs['Emission Strength'].default_value=.38
        obj('foto',me,par=e,m=pm);A.append((e,zz,i))
    def up(f):
        t=f/74
        for e,z,i in A:
            k=(f-2-i*7)/20;q=back(k);e.location=(0,.50-1.6*(1-eout(k)),z);e.rotation_euler=(0,0,(1-q)*(1.3 if i%2 else -1.3));e.scale=(max(eout(k),.001),)*3
        kamera((-.75+1.35*ease(t),-5.9+.6*t,1.9),(0,.4,1.66),33,4,(0,.45,1.3))
    return up
def s_ende():
    studio();g=gruppe(figmat('fig'))
    for k,(x,y,r,s) in dict(pony=(.62,1.45,-24,.95),oskar=(-.52,1.55,8,.95),jordan=(.54,-.92,-8,.84),katze=(-.66,-.98,8,.86)).items():
        e=g[k][0];e.location=(x,y,0);e.rotation_euler[2]=math.radians(r);e.scale=(s,)*3
    G=mat('logo',GOLD,.24,1);lo=obj('logo',None,(0,1.6,2.62))
    for p in ([(0,0),(54,0),(109.5,84.1),(82.5,125.0)],[(105,0),(161,0),(242.6,123.6),(214.6,166.1)],[(136.2,68.5),(159.2,103.4),(113.8,172.3),(90.7,137.4)],[(301.3,0),(329,0),(251.0,118.2),(237.2,97.2)],[(223.3,0),(251.6,0),(212.3,59.5),(198.2,38.1)]):
        c=bpy.data.curves.new('l','CURVE');c.dimensions='2D';c.fill_mode='BOTH';s=c.splines.new('POLY');s.points.add(len(p)-1)
        for q,(a,b) in zip(s.points,p): q.co=((a-164.5)*.0030,(83-b)*.0030,0,1)
        s.use_cyclic_u=True;c.extrude=.045;c.bevel_depth=.006;o=obj('l',c,par=lo,m=G);o.rotation_euler=(math.pi/2,0,0)
    licht((-1.5,-2.5,4.4),(0,1.6,3),60,1.2,(1,.9,.75));licht((1.8,-1,3.0),(0,1.6,3),30,.8,(1,.85,.6))
    def up(f):
        t=f/99;k=eout((f-2)/24);lo.rotation_euler=(0,0,(1-k)*2.6+.16*math.sin(t*2.2-.6));lo.scale=(max(k,.001),)*3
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
