"""Modelliert die Tierfiguren rein per Code (weich verschmolzene Grundkörper -> Dreiecksnetz mit Farben).
Aufruf: python tiere.py <zielordner> [oskar jordan katze pony]"""
import numpy as np, sys
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes
V=lambda *a: np.array(a,np.float32)
rng=np.random.default_rng(7); LAT=rng.random((48,48,48)).astype(np.float32)*2-1
def noise(P,f):
    q=(P*np.asarray(f,np.float32)).T%48
    return map_coordinates(LAT,q,order=1,mode='grid-wrap')
def rot(rx=0,ry=0,rz=0):
    a,b,c=np.radians([rx,ry,rz]);X=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
    Y=np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]]);Z=np.array([[np.cos(c),-np.sin(c),0],[np.sin(c),np.cos(c),0],[0,0,1]])
    return (Z@Y@X).astype(np.float32)
class Tier:
    def __init__(s): s.p=[]; s.zones=[]; s.augen=[]
    def add(s,f,lo,hi,col,k,fur): s.p.append((f,np.array(lo),np.array(hi),col,k,fur))
    def ell(s,c,r,col,k=.04,fur=1,R=(0,0,0),sym=False):
        for sg in ((1,-1) if sym else (1,)):
            C=V(c[0]*sg,c[1],c[2]);M=rot(R[0],R[1]*sg,R[2]*sg);r_=V(*r)
            def f(P,C=C,M=M,r=r_):
                q=(P-C)@M; a=np.linalg.norm(q/r,axis=1);b=np.linalg.norm(q/(r*r),axis=1)
                return a*(a-1)/np.maximum(b,1e-6)
            m=max(r);s.add(f,C-m,C+m,col,k,fur)
    def cone(s,a,b,r1,r2,col,k=.04,fur=1,sym=False):
        for sg in ((1,-1) if sym else (1,)):
            A=V(a[0]*sg,a[1],a[2]);B=V(b[0]*sg,b[1],b[2])
            def f(P,A=A,B=B):
                d=B-A;t=np.clip((P-A)@d/(d@d),0,1);return np.linalg.norm(P-A-t[:,None]*d,axis=1)-(r1+(r2-r1)*t)
            m=max(r1,r2);s.add(f,np.minimum(A,B)-m,np.maximum(A,B)+m,col,k,fur)
    def chain(s,pts,rs,col,k=.03,fur=1,sym=False):
        for i in range(len(pts)-1): s.cone(pts[i],pts[i+1],rs[i],rs[i+1],col,k,fur,sym)
    def torus(s,c,R_,r,col,R=(0,0,0),h=1,k=.004):
        C=V(*c);M=rot(*R)
        def f(P):
            q=(P-C)@M;return np.hypot(np.hypot(q[:,0]/R_[0],q[:,1]/R_[1])*min(R_)-min(R_),q[:,2]/h)-r
        m=max(R_)+r*3;s.add(f,C-m,C+m,col,k,0)
    def zone(s,fn,col): s.zones.append((fn,col))   # Farbzone: fn(P)->bool
    def paw(s,c,col,claw,w=.055,rz=0,sym=True):
        x,y,z=c; s.ell((x,y,z),(w,w*1.35,w*.78),col,.025,.3,R=(0,0,rz),sym=sym)
        for i,o in enumerate((-.66,-.23,.23,.66)):
            dy=-w*(1.12 if i in(1,2) else .86); a=np.radians(rz);dx=o*w
            X=x+dx*np.cos(a)-dy*np.sin(a);Y=y+dx*np.sin(a)+dy*np.cos(a)
            s.ell((X,Y,z-w*.18),(w*.27,w*.42,w*.5),col,.006,0,R=(0,0,rz),sym=sym)
            if claw: s.ell((X-np.sin(a)*-w*.42,Y-np.cos(a)*w*.42,z-w*.36),(w*.09,w*.17,w*.12),claw,.003,0,sym=sym)
    def build(s,step,fur=((40,40,11),.0075),pad=.03):
        lo=np.min([p[1] for p in s.p],0)-pad;hi=np.max([p[2] for p in s.p],0)+pad;lo[2]=max(lo[2],-.02)
        n=np.ceil((hi-lo)/step).astype(int)+1;D=np.full(n,1.,np.float32)
        ax=[lo[i]+np.arange(n[i])*step for i in range(3)]
        for f,a,b,col,k,fu in s.p:
            m=k*1.5+.03;i0=np.maximum(((a-m-lo)/step).astype(int),0);i1=np.minimum(((b+m-lo)/step).astype(int)+2,n)
            sl=tuple(slice(x,y) for x,y in zip(i0,i1))
            P=np.stack(np.meshgrid(*[ax[i][sl[i]] for i in range(3)],indexing='ij'),-1).reshape(-1,3).astype(np.float32)
            d=f(P).reshape(D[sl].shape);o=D[sl];h=np.maximum(k-np.abs(o-d),0)/k;D[sl]=np.minimum(o,d)-h**3*k/6
        D=np.maximum(D,-(ax[2]-.0)[None,None,:].astype(np.float32))  # Standfläche
        e=.15*step;D=np.where(np.abs(D)<e,np.where(D<0,-e,e),D)  # keine Splitter-Dreiecke
        v,F,N,_=marching_cubes(D,0,spacing=(step,)*3,allow_degenerate=False);v=(v+lo).astype(np.float32);N=N
        best=np.full(len(v),9.,np.float32);C=np.zeros((len(v),3),np.float32);fm=np.zeros(len(v),np.float32)
        for f,a,b,col,k,fu in s.p:
            d=f(v);m=d<best;best[m]=d[m];C[m]=col;fm[m]=fu
        base=np.where(fm>0)[0]
        for fn,col in s.zones:
            m=fn(v)&(fm>.05);C[m]=col
        fr,am=fur;fr=np.array(fr);w=v+.03*np.stack([noise(v,6),noise(v+3,6),noise(v+7,6)],1)
        nn=noise(w,fr)*.65+noise(w+5,fr*2.1)*.35
        n_=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
        if np.mean(np.einsum('ij,ij->i',n_[::50],(v-v.mean(0))[::50]))<0:n_=-n_
        off=nn*am*fm*(v[:,2]>.012);v=v+n_*off[:,None]
        v[:,2]=np.maximum(v[:,2],0)
        return v,F,C
def hexc(h): # sRGB -> linear
    c=np.array([int(h[i:i+2],16)/255 for i in(0,2,4)]);return tuple(np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4))
def inell(c,r,sym=True):
    def g(P):
        x=np.abs(P[:,0]) if sym else P[:,0]
        return ((x-c[0])/r[0])**2+((P[:,1]-c[1])/r[1])**2+((P[:,2]-c[2])/r[2])**2<1+.25*noise(P,(30,30,30))
    return g
WH=hexc('F4EFE6');TAN=hexc('D9A56C');BR=hexc('7A3A1F');BK=hexc('17171A');RU=hexc('A34A1C');GR=hexc('8E9094');EYE=hexc('0C0A0A');SP=hexc('FFFFFF');GO=hexc('D5A34A');PK=hexc('D98C86')

def eyes(t,x,y,z,r,iris,look=(0,0),lid=None):
    if lid:
        t.ell((x,y+r*.55,z+r*.32),(r*1.42,r*1.15,r*1.25),lid,.010,.1,sym=True)
    t.ell((x,y,z),(r,r,r),iris,.002,0,sym=True)
    for sg in(1,-1): t.augen+=[(sg*x,y,z,r*1.04,*iris),(sg*x*1.01,y-r*.44,z,r*.69,*EYE),(sg*x+r*.28,y-r*.95,z+r*.36,r*.21,*SP)]
    t.ell((x*1.01,y-r*.42,z),(r*.66,r*.66,r*.66),EYE,.001,0,sym=True)

def hundekopf(t,o,col,nose,ear,s=1.,iris=hexc('4A2412'),jowl=0,earz=0,lip=BK):
    """Kopf mit Fang, Stirn, Augen, Hängeohren; o = Schädelmitte"""
    x0,y0,z0=o;e=lambda c,r,*a,**k:t.ell((c[0]*s+x0,c[1]*s+y0,c[2]*s+z0),tuple(q*s for q in r),*a,**k)
    e((0,0,0),(.128,.14,.112),col,.05,.7); e((0,-.07,.02),(.10,.09,.082),col,.05,.5)
    e((.07,-.06,-.045),(.06,.075,.06),col,.05,.6,sym=True)                    # Wangen
    c=lambda a,b,r1,r2,*q,**k:t.cone((a[0]*s+x0,a[1]*s+y0,a[2]*s+z0),(b[0]*s+x0,b[1]*s+y0,b[2]*s+z0),r1*s,r2*s,*q,**k)
    c((0,-.10,-.022),(0,-.205,-.036),.076,.058,col,.045,.35)                     # Nasenrücken
    c((.028,-.15,-.058),(.029,-.212,-.062),.050,.044,col,.020,.3,sym=True)       # Lefzen
    if jowl: e((.05,-.165,-.085),(.032,.06,.045),col,.03,.2,sym=True)
    c((0,-.10,-.095),(0,-.205,-.106),.045,.030,col,.012,.3)                      # Unterkiefer
    e((0,-.256,-.010),(.040,.024,.027),nose,.010,0)                              # Nase
    e((.018,-.2765,-.013),(.0085,.006,.0075),EYE,.001,0,sym=True)
    e((0,-.250,-.056),(.0035,.010,.026),lip,.002,0)
    e((.052,-.112,.052),(.036,.035,.024),col,.03,.3,R=(0,18,0),sym=True)         # Brauen
    eyes(t,.055*s,y0-.147*s,z0+.026*s,.0215*s,iris,lid=col)
    # Ohren: Ansatz nach außen, Lappen hängt
    e((.112,.012,.074+earz),(.05,.052,.026),ear,.03,.3,R=(0,28,0),sym=True)
    e((.150,-.006,.012+earz),(.021,.060,.082),ear,.024,.3,R=(-8,-13,-14),sym=True)
    e((.158,-.022,-.045+earz),(.016,.038,.045),ear,.024,.3,R=(-12,-4,-14),sym=True)

def oskar():
    t=Tier()
    t.ell((0,.23,.19),(.185,.20,.19),WH,.08); t.cone((0,.19,.27),(0,-.04,.56),.175,.150,WH,.10)
    t.ell((0,-.09,.47),(.145,.13,.19),WH,.08); t.ell((.09,-.03,.52),(.075,.11,.13),WH,.07,sym=True)
    t.cone((0,-.05,.60),(0,-.09,.78),.128,.108,WH,.08)
    hundekopf(t,(0,-.12,.90),WH,BR,TAN,1.12,hexc('5A2A14'),lip=BR)
    t.chain([(.105,-.07,.46),(.112,-.06,.28),(.112,-.125,.075)],[.075,.052,.041],WH,.05,.6,sym=True)
    t.paw((.112,-.16,.040),WH,None,.052)
    t.ell((.165,.13,.185),(.082,.175,.165),WH,.05,1,R=(-20,0,0),sym=True)
    t.chain([(.185,.16,.07),(.205,.0,.045)],[.055,.042],WH,.04,.5,sym=True); t.paw((.21,-.055,.040),WH,None,.050,rz=12)
    t.chain([(0,.38,.11),(-.12,.47,.06),(-.27,.43,.042),(-.36,.32,.034),(-.38,.22,.026)],[.06,.055,.050,.040,.018],TAN,.03,1.4)
    t.zone(lambda P:((P[:,1]-.27)/.235)**2+((P[:,2]-.52)/.27)**2+.10*noise(P,12)<1.,TAN)
    t.zone(lambda P:(P[:,2]>.955+.012*noise(P,20))&(P[:,1]>-.23)&(np.abs(P[:,0])>.035+.02*noise(P,15)),TAN)
    t.zone(lambda P:((P[:,1]-.05)/.14)**2+((P[:,2]-.88)/.21)**2+.12*noise(P,14)<1.,TAN)
    return t,.0036
def jordan():
    t=Tier()
    t.ell((0,.42,.17),(.175,.22,.165),BK,.08); t.cone((0,.38,.18),(0,-.02,.24),.160,.165,BK,.10)
    t.ell((0,-.07,.24),(.155,.13,.17),BK,.08); t.cone((0,-.06,.30),(0,-.12,.45),.135,.115,BK,.08)
    hundekopf(t,(0,-.17,.565),BK,EYE,BK,1.15,hexc('3A1C0E'),jowl=1)
    t.chain([(.125,-.05,.22),(.150,-.07,.09)],[.085,.06],BK,.05,.6,sym=True)
    t.chain([(.150,-.09,.066),(.125,-.33,.050)],[.056,.044],BK,.04,.5,sym=True); t.paw((.120,-.39,.042),RU,EYE,.055,rz=-6)
    t.ell((-.15,.40,.16),(.10,.18,.155),BK,.05); t.ell((.14,.42,.14),(.09,.17,.13),BK,.05)
    t.chain([(-.20,.42,.07),(-.30,.24,.052),(-.32,.14,.045)],[.06,.048,.042],BK,.04,.5); t.paw((-.325,.07,.040),RU,EYE,.050,rz=8,sym=False)
    t.chain([(.19,.42,.07),(.25,.27,.05),(.255,.18,.045)],[.055,.046,.04],BK,.04,.5); t.paw((.255,.12,.040),RU,EYE,.048,rz=-5,sym=False)
    t.chain([(0,.62,.12),(.05,.76,.05),(.13,.88,.034)],[.05,.036,.02],BK,.03,1)
    t.torus((0,-.105,.42),(.137,.137),.014,GR,R=(28,0,0),h=1.7); t.ell((0,-.248,.335),(.028,.014,.032),GO,.003,0)
    t.ell((0,-.42,.052),(.052,)*3,GR,.001,0)
    y=-.17;z=.565
    t.zone(lambda P:(P[:,1]<-.16)&(P[:,2]<.12),RU); t.zone(lambda P:(P[:,1]<.33)&(P[:,1]>.0)&(np.abs(P[:,0])>.215)&(P[:,2]<.115),RU)
    t.zone(inell((.082,-.19,.235),(.062,.07,.045)),RU)
    t.zone(inell((.060,y-.16,z+.079),(.0165,.05,.014)),RU)
    t.zone(inell((.082,y-.17,z-.074),(.052,.105,.040)),RU)
    t.zone(inell((.112,y-.09,z-.060),(.045,.055,.034)),RU)
    return t,.0036
def katze():
    OR=hexc('D9822F');DK=hexc('A34F14');CR=hexc('F6E9D3');t=Tier()
    t.ell((0,.17,.165),(.158,.18,.165),OR,.08); t.cone((0,.13,.24),(0,-.04,.45),.135,.098,OR,.10)
    t.ell((0,-.09,.37),(.092,.085,.14),OR,.07); t.cone((0,-.05,.48),(0,-.07,.58),.088,.082,OR,.06)
    o=(0,-.09,.665)
    t.ell(o,(.132,.118,.108),OR,.05,.7); t.ell((.066,-.15,.632),(.055,.05,.045),OR,.04,.5,sym=True)
    t.ell((.026,-.203,.622),(.034,.030,.026),CR,.018,.2,sym=True); t.ell((0,-.185,.597),(.030,.028,.022),CR,.012,.2)
    t.cone((0,-.17,.69),(0,-.212,.645),.034,.020,OR,.03,.2); t.ell((0,-.233,.643),(.0145,.009,.010),PK,.003,0)
    eyes(t,.051,-.186,.680,.027,hexc('7FA33A'),lid=OR)
    # Ohren: nach oben spitz zulaufend
    t.chain([(.070,-.065,.735),(.106,-.072,.845)],[.056,.009],OR,.02,.3,sym=True)
    t.ell((.086,-.097,.785),(.022,.011,.036),PK,.003,0,R=(-14,16,0),sym=True)
    t.chain([(.062,-.08,.36),(.060,-.10,.2),(.054,-.135,.05)],[.052,.040,.034],OR,.04,.6,sym=True); t.paw((.054,-.165,.032),CR,None,.041)
    t.ell((.125,.10,.14),(.068,.15,.13),OR,.05,1,sym=True); t.paw((.145,-.055,.032),CR,None,.041,rz=10)
    t.chain([(0,.33,.07),(.15,.33,.05),(.235,.20,.045),(.255,.03,.042),(.225,-.12,.040),(.14,-.235,.038),(.03,-.27,.034)],[.045,.044,.042,.041,.04,.038,.028],OR,.02,1.3)
    st=lambda P:np.sin(P[:,2]*62+2.2*noise(P,(5,5,9))+np.abs(P[:,0])*9)>.45
    t.zone(lambda P:st(P)&(P[:,1]>-.03)&(P[:,2]>.09),DK)
    t.zone(lambda P:(np.sin(np.arctan2(P[:,1]-.05,P[:,0])*17+noise(P,8))>.35)&(P[:,2]<.095)&(np.hypot(P[:,0],P[:,1]-.05)>.19),DK)
    t.zone(lambda P:(P[:,2]>.715)&(P[:,2]<.80)&(P[:,1]<-.05)&(np.abs(np.abs(P[:,0])-.022)<.0085),DK)
    t.zone(lambda P:(P[:,1]<-.09)&(np.abs(P[:,0])<.062+.02*noise(P,18))&(P[:,2]>.2)&(P[:,2]<.555),CR)
    t.zone(lambda P:(P[:,1]<-.17)&(P[:,2]<.612)&(P[:,2]>.55),CR)
    t.zone(lambda P:(P[:,2]<.105+.012*noise(P,25))&(P[:,1]<-.06)&(P[:,1]>-.215)&(np.abs(P[:,0])<.105),CR)
    t.zone(lambda P:(P[:,1]<-.225)&(P[:,2]<.09)&(P[:,0]<.085),CR)
    return t,.0032
def pony():
    B=hexc('7C4322');M=hexc('26150E');H=hexc('2A2422');W_=WH;t=Tier()   # Kopf nach -Y
    t.ell((0,.05,.60),(.168,.36,.178),B,.10); t.ell((0,.33,.63),(.165,.19,.175),B,.08); t.ell((0,-.22,.62),(.145,.17,.175),B,.08)
    t.cone((0,-.27,.70),(0,-.47,.99),.135,.086,B,.10,.7)
    t.ell((0,-.50,1.02),(.072,.105,.085),B,.05,.4,R=(35,0,0)); t.cone((0,-.52,1.0),(0,-.70,.835),.072,.050,B,.05,.3)
    t.ell((0,-.715,.822),(.052,.055,.050),B,.03,.2); t.ell((.030,-.752,.838),(.010,.008,.013),EYE,.002,0,sym=True)
    t.ell((0,-.742,.788),(.040,.014,.0045),EYE,.003,0,R=(35,0,0)); t.ell((.045,-.52,.965),(.032,.06,.055),B,.03,.2,R=(35,0,0),sym=True)
    t.ell((.052,-.572,1.012),(.026,.034,.027),B,.012,.1,sym=True); t.ell((.061,-.578,1.002),(.016,.021,.019),EYE,.002,0,sym=True)
    for sg in(1,-1): t.augen+=[(sg*.0755,-.590,1.009,.0048,*SP)]
    t.chain([(.045,-.455,1.075),(.056,-.46,1.125),(.058,-.475,1.172)],[.026,.024,.007],B,.02,.2,sym=True)
    # Beine
    for x,y in((.092,-.27),(.092,.0)):
        pass
    t.chain([(.090,-.26,.55),(.088,-.255,.33),(.086,-.25,.12)],[.082,.046,.034],B,.05,.5,sym=True)
    t.chain([(.098,.36,.58),(.100,.33,.42),(.096,.44,.30),(.094,.42,.12)],[.12,.075,.048,.035],B,.05,.5,sym=True)
    for y in(-.262,.408):
        x=.087 if y<0 else .094
        t.cone((x,y,.105),(x,y-.022,.065),.042,.047,W_,.02,.6,sym=True); t.cone((x,y-.026,.045),(x,y-.036,.012),.049,.057,H,.004,0,sym=True)
    # Mähne, Schopf, Schweif aus Strähnen
    r=np.random.default_rng(3)
    for i in range(17):
        f=i/16;yy=-.13-.36*f;zz=.86+.235*f
        for sg in (1,-1) if i%3 else (1,):
            L=.17+.07*r.random();sx=.07+.045*(1-f)+.012*r.random()
            t.chain([(0,yy,zz),(sg*sx*.9,yy+.012,zz-.045),(sg*(sx+.045*(1-f)),yy+.03*r.random(),zz-.045-L)],[.030,.027,.010],M,.010,1)
    for x in(-.022,0,.024): t.chain([(x*.5,-.455,1.115),(x,-.54,1.09),(x*1.5,-.60,1.0)],[.024,.022,.007],M,.008,1)
    for i in range(11):
        a=i/11*6.28;dx=.045*np.cos(a);dy=.035*np.sin(a);j=r.random()*.05
        t.chain([(dx*.3,.50,.70),(dx*.8,.585+dy,.60),(dx*1.4,.615+dy,.36),(dx*1.0,.59+dy,.13+j)],[.030,.034,.036,.010],M,.010,1)
    t.zone(lambda P:(P[:,1]<-.585)&(np.abs(P[:,0])<.022+.006*noise(P,20))&(P[:,2]>.86+.0*P[:,0])&(P[:,2]-.835>(-.70-P[:,1])*-.6),W_)
    return t,.0036
ALLE=dict(oskar=oskar,jordan=jordan,katze=katze,pony=pony)
if __name__=='__main__':
    ziel=sys.argv[1]
    for n in sys.argv[2:] or ALLE:
        t,st=ALLE[n]();fur=((9,34,34),.008) if n=='pony' else ((40,40,11),.0075)
        if n=='jordan':fur=((36,12,36),.006)
        v,F,C=t.build(st,fur);np.savez(f'{ziel}/{n}.npz',v=v,f=F,c=C,e=np.array(t.augen,'f'));print(n,len(v),v.min(0).round(2),v.max(0).round(2),flush=True)
