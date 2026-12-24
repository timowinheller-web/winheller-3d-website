"""Bemalung und Fellrichtung der einzelnen Filmfiguren (siehe modelle.py)"""
from modelle import *
NAME=dict(hund='oskar',rotti='rocky',katze='katze',pferd='pony')
HINTEN=V(0,1,-.30);RUNTER=V(0,.35,-1)
def hund(q):
    v,f,a=aus_3mf(f'{q}/hund/0_0.npz');v=norm(v);A=np.stack([V(0,0,0),lin('F0DDBB'),lin('C07A34'),lin('1F6F78'),lin('1C1614')]);C=a@A
    fell_=a[:,1]+a[:,2];s=noise(v,(38,38,12))*.6+noise(v,(90,90,28))*.4
    tief=ss(-.0015,.004,((glatt(f,len(v))@v-v)*normalen(v,f)).sum(1))      # Furchen dunkler, Spitzen heller
    C=mischen(C,a[:,2]*(ss(.0,.7,s)*.45+tief*.35),lin('8A4A1C'));C=mischen(C,a[:,1]*(ss(.1,.8,s)*.35),lin('DDB67E'))
    sch=a[:,2]*ss(.80,.99,v[:,2]+.05*s)*(v[:,1]<.2);C=mischen(C,sch*.35,lin('7A3F18'))
    v,f,C=auge(v,f,C,-.0650,.8185,.0135);return auge(v,f,C,.0460,.8175,.0130)
def rotti(q):
    v,f,a=aus_3mf(f'{q}/rotti/0_0.npz',1);v=norm(v);band=np.clip(a[:,3]*3,0,1);W=glatt(f,len(v))
    for _ in range(8): band=np.maximum(band,W@band)*.96 if _<4 else W@band
    kopf=ss(.74,.80,v[:,2]-.25*v[:,1]);A=(1-np.clip(band*2,0,1))*(1-.72*kopf)*ss(.02,.09,v[:,2])
    flow=HINTEN*kopf[:,None]+RUNTER*(1-kopf)[:,None];w,vz,s,N=fell(v,f,flow,A,.0030,165);b=ausfransen(v,vz,a);b=np.where((a[:,3:4]>.3)|(band[:,None]>.35)|(kopf[:,None]>.6),a,b);b[(b[:,3]>.02)&(a[:,3]<.02)]=[0,1,0,0]
    C=b@np.stack([V(0,0,0),lin('19181A'),lin('A9581F'),lin('9E2B25')]);C=mischen(C,b[:,2]*ss(0,1.2,s)*.4,lin('C98142'));C=mischen(C,b[:,1]*ss(.2,1.2,s)*.35,lin('3A3230'));w,f,C=auge(w,f,C,-.0490,.9235,.0145,tief=.80);return auge(w,f,C,.0525,.9240,.0145,tief=.80)
def katze(q):
    v,f,C=aus_glb(f'{q}/katze/m.glb');v=norm(v);C=C**2.2;h=C.min(1);d=C.max(1)-C.min(1);weiss=ss(.30,.55,h)*(1-ss(.18,.32,d))
    kopf=ss(.68,.74,v[:,2]);A=weiss*(1-.55*kopf)*ss(.02,.08,v[:,2]);W=glatt(f,len(v))
    for _ in range(6): A=np.minimum(A,W@A)
    w,vz,s,N=fell(v,f,HINTEN*kopf[:,None]+RUNTER*(1-kopf)[:,None],A,.0034,150);x,y,z=vz.T;ax=np.abs(x)
    OR,DK,CR=lin('D08A45'),lin('8A4518'),lin('F4E8D6');F=np.tile(OR,(len(v),1))
    st=ss(.25,.6,np.sin(z*58+2.2*noise(vz,(5,5,8))+ax*7))*(y>-.12)*(z>.12)*(z<.70);F=mischen(F,st*.9,DK)
    ko=ss(.70,.74,z);F=mischen(F,ko*ss(.86,.88,z)*(y<.02)*ss(.0,.006,.0075-np.abs(ax-.020))*.9,DK);F=mischen(F,ko*ss(.86,.88,z)*(y<.02)*ss(.0,.006,.0070-np.abs(ax-.050))*.9,DK)
    F=mischen(F,ko*ss(.075,.085,ax)*(z<.83)*ss(.3,.6,np.sin(z*95+y*30))*.9,DK)
    F=mischen(F,ss(0,.02,.055-ax-.4*np.maximum(z-.72,0))*(y<-.05)*(z<.785)*(z>.16),CR);F=mischen(F,(z<.115)*(y<-.10)*1.,CR);F=mischen(F,ss(0,.012,.035-ax)*(y<-.14)*(z>.70)*(z<.80),CR)
    F=mischen(F,ss(.2,1.2,s)*.18,lin('F0C48A'));m=ss(.3,.7,weiss)[:,None];return w,f,F*m+C*(1-m)
def pferd(q):
    v,f,a=aus_3mf(f'{q}/pferd/0_0.npz');v=norm(v,1.20,90);s=noise(v,(14,40,40))*.5+noise(v,(60,60,25))*.5
    C=a@np.stack([V(0,0,0),lin('F3EEE4'),lin('8E4A22'),lin('1D1512'),lin('23405E')]);C=mischen(C,a[:,2]*ss(0,.8,s)*.30,lin('5E2B12'));return v,f,C
