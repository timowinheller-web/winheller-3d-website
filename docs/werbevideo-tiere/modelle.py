"""Macht aus den eigenen Druckmodellen (GLB bzw. aus 3MF gelesene Netze) die Filmfiguren:
ausrichten, Sockel abschneiden, verfeinern, neu bemalen, Fellsträhnen aufprägen.
Aufruf: python modelle.py <quellordner> <zielordner> [hund rotti katze pferd]
Die Quellmodelle sind Kundenarbeiten und liegen bewusst nicht im Repo."""
import sys,os,numpy as np
from scipy.ndimage import map_coordinates
from scipy.sparse import coo_matrix,diags
V=lambda *a:np.array(a,np.float32)
LAT=np.random.default_rng(7).random((96,96,96)).astype('f')*2-1
def noise(P,f,o=1): return map_coordinates(LAT,((P*np.asarray(f,'f')).T)%96,order=o,mode='grid-wrap')
def lin(h): c=np.array([int(h[i:i+2],16)/255 for i in(0,2,4)]);return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4).astype('f')
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def lade_glb(p):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=p);bpy.context.view_layer.update()
    o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0];me=o.data;me.calc_loop_triangles();M=np.array(o.matrix_world)
    v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    n=len(me.loop_triangles);t=np.empty(n*3,'i');me.loop_triangles.foreach_get('vertices',t);l=np.empty(n*3,'i');me.loop_triangles.foreach_get('loops',l)
    uv=np.empty(len(me.loops)*2,'f');me.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2)[l].reshape(-1,3,2)
    nt=me.materials[0].node_tree;q=[k for k in nt.nodes if k.type=='BSDF_PRINCIPLED'][0].inputs['Base Color'].links[0].from_node
    while q.type!='TEX_IMAGE': q=[i for i in q.inputs if i.links][0].links[0].from_node
    im=q.image;W,H=im.size;px=np.empty(W*H*4,'f');im.pixels.foreach_get(px);px=px.reshape(H,W,4)[...,:3]
    return v.astype('f'),t.reshape(-1,3),uv,px
def schweissen(v,f):
    k=np.round((v-v.min(0))/np.ptp(v,axis=0).max()*2e5).astype(np.int64);_,i,j=np.unique(k@np.array([1,1<<20,1<<40]),return_index=True,return_inverse=True);j=j.ravel();f=j[f]
    ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]);return v[i],f,ok
def feiner(v,f,a):
    """jede Kante halbieren; a = Eigenschaften je Ecke (wird gemittelt)"""
    e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);k=e[:,0].astype(np.int64)*len(v)+e[:,1];u,i=np.unique(k,return_inverse=True);m=len(f);j=i.ravel()+len(v)
    A,B=u//len(v),u%len(v);v=np.r_[v,(v[A]+v[B])/2];a=np.r_[a,(a[A]+a[B])/2];x,y,z=j[:m],j[m:2*m],j[2*m:]
    return v,np.concatenate([np.c_[f[:,0],x,z],np.c_[x,f[:,1],y],np.c_[z,y,f[:,2]],np.c_[x,y,z]]),a
def glatt(f,n):
    e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);A=coo_matrix((np.ones(len(e)*2,'f'),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr();A.data[:]=1
    return diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
def normalen(v,f):
    a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];N=np.cross(b-a,c-a);o=np.zeros_like(v)
    for i in range(3):
        for j in range(3): o[:,j]+=np.bincount(f[:,i],N[:,j],len(v))
    return o/(np.linalg.norm(o,axis=1,keepdims=True)+1e-12)
def fell(v,f,flow,A,amp,fr=150,wirbel=.55):
    N=normalen(v,f);W=glatt(f,len(v))
    for _ in range(6): N=W@N
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    T=flow+np.stack([noise(v+q,9) for q in(0,3,7)],1)*wirbel;T-=N*np.einsum('ij,ij->i',T,N)[:,None];T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-6
    def lic(k,L,m): x=sum(noise(v+T*t,k)*w for t,w in zip(np.linspace(-L,L,m),np.hanning(m+2)[1:-1]));return x/x.std()
    s1=lic(fr,.034,17);s2=lic(fr*.5,.055,15);s=np.tanh(s2*.8)*.55+(1-2*np.abs(np.tanh(s1*.8)))*.45
    vz=v+T*(np.tanh(s1)*.012+np.tanh(s2)*.012)[:,None]            # Farbgrenzen fransen mit den Strähnen aus
    return v+N*(s*amp*A)[:,None],vz,s,N
def aus_glb(p,teil=1,sockel=None):
    v,f,uv,px=lade_glb(p);w,g,ok=schweissen(v,f);H,W=px.shape[:2]
    a=np.zeros((len(w),2),'f');q=(np.clip(uv[...,1]%1,0,.9999)*H).astype(int),(np.clip(uv[...,0]%1,0,.9999)*W).astype(int);cc=px[q]
    # Farbe erst nach dem Verfeinern abtasten: UV je Dreiecksecke mitführen
    g,uv=g[ok],uv[ok];s=1/np.ptp(w,axis=0).max()
    def unterteile(w,g,uv):
        n=len(g);w2,g2,_=feiner(w,g,np.zeros((len(w),1),'f'));a,b,c=uv[:,0],uv[:,1],uv[:,2];x,y,z=(a+b)/2,(b+c)/2,(c+a)/2
        return w2,g2,np.concatenate([np.stack(t,1) for t in((a,x,z),(x,b,y),(z,y,c),(x,y,z))])
    for _ in range(teil): w,g,uv=unterteile(w,g,uv)
    x=np.clip(uv[...,0]%1,0,.9999)*W;y=np.clip(uv[...,1]%1,0,.9999)*H;cc=np.stack([map_coordinates(px[...,i],[y.ravel()-.5,x.ravel()-.5],order=1,mode='nearest') for i in range(3)],1)
    C=np.zeros((len(w),3),'f');gi=g.ravel();n=np.maximum(np.bincount(gi,minlength=len(w)),1)
    for i in range(3): C[:,i]=np.bincount(gi,cc[:,i],len(w))/n
    return w,g,C
def aus_3mf(p,teil=0):
    d=np.load(p);v,f,ok=schweissen(d['v'].astype('f'),d['f']);f,c=f[ok],d['c'][ok];n=c.max()+1;a=np.zeros((len(v),n),'f')
    for i in range(3):
        for j in range(1,n): a[:,j]+=np.bincount(f[:,i],c==j,len(v))
    a/=a.sum(1,keepdims=True)+1e-9;W=glatt(f,len(v))
    for _ in range(teil): v,f,a=feiner(v,f,a)
    return v,f,a
def norm(v,h=1.,rz=0,boden=None):
    if rz: a=np.radians(rz);v=v@V([np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1])
    lo,hi=v.min(0),v.max(0);z0=lo[2] if boden is None else boden;s=h/(hi[2]-z0);return ((v-V((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,z0))*s).astype('f')
def mischen(C,m,col): return C+(col-C)*np.clip(m,0,1)[:,None]
def aufraeumen(v,f,*a):
    u=np.unique(f);i=np.full(len(v),-1);i[u]=np.arange(len(u));return (v[u],i[f],*[x[u] for x in a])
def abschneiden(v,f,C,z):
    k=(v[f][:,:,2]>z).all(1);return aufraeumen(v,f[k],C)
def ausfransen(v,vz,C):
    from scipy.spatial import cKDTree
    return C[cKDTree(v).query(vz,workers=-1)[1]]
def auge(v,f,C,x,z,r,blick=(0,-1,.02),iris='6B3A16',tief=.62,suche=.004):
    """glänzendes Auge auf die Oberfläche setzen: dunkler Rand, Iris, Pupille, Lichtpunkt"""
    k=(np.hypot(v[:,0]-x,v[:,2]-z)<suche);y=v[k][:,1].min();d=V(*blick);d/=np.linalg.norm(d);M=V(x,y,z)-d*r*tief
    a,b=np.meshgrid(np.linspace(0,2*np.pi,96,endpoint=False),np.linspace(.001,np.pi-.001,72),indexing='ij');u=np.stack([np.sin(b)*np.cos(a),np.sin(b)*np.sin(a),np.cos(b)],-1).reshape(-1,3).astype('f')
    i,j=np.meshgrid(np.arange(96),np.arange(71),indexing='ij');A=(i*72+j).ravel();B=((i+1)%96*72+j).ravel();q=np.r_[np.c_[A,A+1,B],np.c_[B,A+1,B+1]]
    w=np.arccos(np.clip(u@d,-1,1));c=np.tile(lin('120A07'),(len(u),1));I=lin(iris);c=mischen(c,ss(.80,.70,w),I*.55);c=mischen(c,ss(.70,.45,w)*(u[:,2]<.1),I*1.5);c=mischen(c,ss(.40,.34,w),lin('050303'))
    g=V(-.30,0,.38)+d;g/=np.linalg.norm(g);c=mischen(c,ss(.20,.13,np.arccos(np.clip(u@g,-1,1))),V(1,1,1))
    return np.r_[v,M+u*r],np.r_[f,q+len(v)],np.r_[C,c]
if __name__=='__main__':
    import modelle_farben as F
    for n in sys.argv[3:]:
        v,f,c=getattr(F,n)(sys.argv[1]);np.savez(f'{sys.argv[2]}/{F.NAME[n]}.npz',v=v.astype('f'),f=f.astype('i'),c=np.clip(c,0,1).astype('f'),e=np.zeros((0,7),'f'))
        print(n,len(v),len(f),v.min(0).round(2),v.max(0).round(2),flush=True)
