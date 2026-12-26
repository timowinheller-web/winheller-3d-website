"""Werbefilm „Dein Bild. Unser Werk." aus den Produktbildern und echten Auftragsfotos.
Jedes Bild bekommt eine geschätzte Tiefenkarte, damit die Kamerafahrt räumlich wirkt (Vordergrund bewegt sich stärker).
Aufruf: python film.py <tiefenmodell.onnx> <ton.wav> <ziel.mp4> [szene:bild ...]   (mit Zusatz: nur Prüfbilder <ziel>_<szene>_<bild>.png)
Tiefenmodell: depth_anything_v2_vitb.onnx aus github.com/fabio-sim/Depth-Anything-ONNX (Releases)."""
import sys,os,subprocess,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HIER=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(os.path.dirname(HIER));FO=ROOT+'/docs/werbevideo/fonts/'
W,H,FPS=1080,1920,25;B=20   # ein Schlag = 20 Bilder
FX,FY,FW,FH=40,170,1000,1334   # Bildfenster
Q=ROOT+'/docs/bilder-quellen/';K=ROOT+'/img/katalog/';E=ROOT+'/docs/bilder-quellen/echt/'
GO=(213,163,74);WE=(255,255,255);GR=(190,184,174)
F=lambda n,s:ImageFont.truetype(FO+n,s);HD=lambda s:F('BarlowCondensed-700-latin.ttf',s);BD=lambda s:F('Barlow-500-latin.ttf',s)
def BR(s):
    f=F('Montserrat-600-latin.ttf',s)
    try:f.set_variation_by_axes([600])
    except OSError:pass
    return f
# Szene: (Name, Bild, Schläge, Marke, Zeile 1, Zeile 2, Fahrt (Zoom von, bis, Schwenk x, y), Bildmitte x/y beim Zuschnitt)
SZ=[('geschenk',Q+'03-geburtstag.png',4,'PERSÖNLICH','Das Geschenk,','das es nur einmal gibt.',(1.02,1.12,.0,-.4),(.5,.5)),
    ('foto',ROOT+'/img/schritt-1.webp',3,'SCHRITT 1','Du schickst uns','dein Foto.',(1.04,1.10,.6,.0),(.5,.5)),
    ('modell',ROOT+'/img/schritt-2.webp',3,'SCHRITT 2','Wir bauen daraus','dein 3D-Modell.',(1.10,1.04,-.6,.0),(.5,.5)),
    ('figur',ROOT+'/img/schritt-3.webp',3,'SCHRITT 3','Und drucken deine Figur','in Farbe.',(1.03,1.12,.5,-.3),(.5,.5)),
    ('box',Q+'07-verpackung.png',3,'IN DER GESCHENKBOX','Kommt fertig','zum Verschenken.',(1.10,1.03,-.6,.2),(.5,.5)),
    ('hochzeit',Q+'02-hochzeit.png',3,'ANLASS','Zur','Hochzeit.',(1.03,1.11,.6,.0),(.5,.5)),
    ('familie',Q+'04-familie.png',3,'ANLASS','Für die','ganze Familie.',(1.11,1.04,-.6,.0),(.5,.5)),
    ('tier',Q+'09-tier.png',3,'ANLASS','Für alle,','die ihr Tier lieben.',(1.03,1.11,.6,-.2),(.5,.5)),
    ('echt',None,5,'AUS UNSERER WERKSTATT','Echte Aufträge.','Jedes Stück ein Unikat.',None,None),
    ('lampe',K+'fotolampe.jpg',2,'AUCH BEI UNS','Fotolampen','mit deinem Bild.',(1.03,1.09,.5,.0),(.5,.5)),
    ('anhaenger',K+'anhaenger.jpg',2,'AUCH BEI UNS','Anhänger','mit Namen.',(1.09,1.03,-.5,.0),(.5,.5)),
    ('firmen',K+'firmen.jpg',2,'AUCH BEI UNS','Werbemittel','für Firmen.',(1.03,1.09,.5,.0),(.5,.5)),
    ('ende',Q+'10-og.png',7,None,None,None,None,None)]
D={s[0]:s[2]*B for s in SZ};BL=9
eo=lambda t:1-(1-min(max(t,0),1))**3
sm=lambda t:(lambda x:x*x*(3-2*x))(min(max(t,0),1))
# ---------- Tiefe ----------
_net=None
def tiefe(im,modell,pfad):
    """geschätzte Nähe 0..1 (1 = vorn), geglättet"""
    global _net
    cache=f'{os.path.dirname(modell)}/tiefe_{os.path.basename(pfad)}_{im.size[0]}.npy'
    if os.path.exists(cache):return np.load(cache)
    import onnxruntime as ort
    _net=_net or ort.InferenceSession(modell)
    x=np.asarray(im.resize((518,518),Image.BICUBIC),np.float32)/255;x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32)
    d=_net.run(None,{_net.get_inputs()[0].name:x})[0][0];lo,hi=np.percentile(d,(2,98));d=np.clip((d-lo)/(hi-lo),0,1)
    d=cv2.GaussianBlur(cv2.resize(d,im.size,interpolation=cv2.INTER_CUBIC),(0,0),im.size[0]/90).astype(np.float32);np.save(cache,d);return d
class Fahrt:
    """Bild mit Tiefenkarte; gibt für t in 0..1 den Ausschnitt im Bildfenster zurück"""
    def __init__(s,pfad,fahrt,mitte,modell,w=FW,h=FH):
        im=Image.open(pfad).convert('RGB');iw,ih=im.size;k=max(w/iw,h/ih)*1.16;im=im.resize((round(iw*k),round(ih*k)),Image.LANCZOS)
        im=im.filter(ImageFilter.UnsharpMask(1.4,55,2));s.a=np.asarray(im);s.d=tiefe(im,modell,pfad);s.f=fahrt;s.w,s.h=w,h
        s.cx=mitte[0]*im.size[0];s.cy=mitte[1]*im.size[1];s.k=1.16
        s.X,s.Y=np.meshgrid(np.arange(w,dtype=np.float32)-w/2,np.arange(h,dtype=np.float32)-h/2)
    def bild(s,t):
        z0,z1,px,py=s.f;u=sm(t);z=(z0+(z1-z0)*u)/s.k*1.16;v=(u-.5)*2
        sx,sy=px*26*v,py*26*v   # Schwenk in Pixeln für die vorderste Ebene
        mx,my=s.X/z+s.cx,s.Y/z+s.cy;dd=cv2.remap(s.d,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        for _ in range(3):   # Vordergrund wird stärker verschoben und vergrößert als der Hintergrund
            g=1+.05*v*(dd-.5);qx=s.X/(z*g)+s.cx-sx*(dd-.5)-px*14*v;qy=s.Y/(z*g)+s.cy-sy*(dd-.5)-py*14*v
            dd=cv2.remap(s.d,qx,qy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        return cv2.remap(s.a,qx,qy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
# ---------- Rahmen und Schrift ----------
def logo(h,farbe=GO,a=255):
    """Bildmarke aus img/favicon.svg"""
    P=[[(0,0),(54,0),(109.5,84.1),(82.5,125)],[(105,0),(161,0),(242.6,123.6),(214.6,166.1)],[(136.2,68.5),(159.2,103.4),(113.8,172.3),(90.7,137.4)],[(301.3,0),(329,0),(251,118.2),(237.2,97.2)],[(223.3,0),(251.6,0),(212.3,59.5),(198.2,38.1)]]
    k=h/172.3*4;L=Image.new('RGBA',(int(329*k)+8,int(172.3*k)+8),(0,0,0,0));d=ImageDraw.Draw(L)
    for p in P:d.polygon([(x*k+4,y*k+4) for x,y in p],fill=(*farbe,a))
    return L.resize((L.size[0]//4,L.size[1]//4),Image.LANCZOS)
_z={}
def zeile(t,f,col,sp=0):
    k=(t,f.path,f.size,col,sp)
    if k not in _z:
        ws=[f.getlength(c)+sp for c in t];w=int(sum(ws));h=int(f.size*1.22);L=Image.new('RGBA',(w+40,h+40),(0,0,0,0));d=ImageDraw.Draw(L);x=20
        for c,cw in zip(t,ws):d.text((x,20),c,font=f,fill=(*col,255));x+=cw
        _z[k]=(L,w,h)
    return _z[k]
def setze(im,L,x,y,a):
    if a<=0:return
    if a<1:L=L.copy();L.putalpha(L.getchannel('A').point(lambda v:int(v*a)))
    im.alpha_composite(L,(int(x),int(y)))
def mitte(im,t,f,col,y,a,sp=0,dy=0):
    L,w,h=zeile(t,f,col,sp);setze(im,L,(W-w)//2-20+sp//2,y-20+dy,a);return h
def grund():
    """dunkler Markengrund mit großem, kaum sichtbarem W"""
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32);r=np.hypot((xx-W/2)/W,(yy-H*.42)/H)
    g=np.clip(30-r*34,9,30)[...,None]*np.array([1.,.97,.93],np.float32)
    im=Image.fromarray(g.astype('uint8')).convert('RGBA');im.alpha_composite(logo(560,(255,236,200),9),(5,1010));return im
def maske(w,h,r=34):
    m=Image.new('L',(w*2,h*2),0);ImageDraw.Draw(m).rounded_rectangle((0,0,w*2-1,h*2-1),r*2,fill=255);return m.resize((w,h),Image.LANCZOS)
def kopf(im,a=1):
    """kleine Marke über dem Bildfenster"""
    L=logo(40);T,w,h=zeile('WINHELLER 3D MANUFAKTUR',BR(25),WE,6);g=L.size[0]+18+w;x=(W-g)//2
    setze(im,L,x,70,a);setze(im,T,x+L.size[0]+18-20,70-20+4,a)
# ---------- Szenen ----------
class Szene:
    def __init__(s,eintrag,modell):
        s.n,pfad,_,s.marke,s.z1,s.z2,fahrt,mi=eintrag;s.dauer=D[s.n]
        if s.n=='echt':
            s.k=[Image.open(E+f'{x}.jpg').convert('RGB').resize((490,490),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2,50,2)).crop((0,28,490,462)) for x in ('paar-hund','pony','ziegen','zwei-hunde','jordan-oskar','stern-buehne')];s.km=maske(490,434,26)
        elif s.n=='ende': s.fa=Fahrt(pfad,(.875,.93,.4,.0),(.5,.5),modell,FW,526);s.m=maske(FW,526)
        else: s.fa=Fahrt(pfad,fahrt,mi,modell)
    def fenster(s,f):
        """Inhalt des Bildfensters als RGB"""
        if s.n!='echt':return Image.fromarray(s.fa.bild(f/(s.dauer-1)))
        im=Image.new('RGBA',(FW,FH),(0,0,0,0))
        for i,k in enumerate(s.k):   # sechs Karten, kommen nacheinander herein und wachsen ganz leicht
            e=eo((f-3-i*6)/15)
            if e<=0:continue
            z=1+.035*f/s.dauer;c=k.resize((round(490*z),round(434*z)),Image.BICUBIC);o=((c.size[0]-490)//2,(c.size[1]-434)//2);c=c.crop((o[0],o[1],o[0]+490,o[1]+434)).convert('RGBA')
            c.putalpha(s.km.point(lambda v:int(v*e)));im.alpha_composite(c,((0,510)[i%2],(i//2)*450+int((1-e)*46)))
        return im
    def bild(s,f,GRUND,FM):
        im=GRUND.copy()
        if s.n=='ende':
            a=eo((f-2)/14);L=logo(150);setze(im,L,(W-L.size[0])//2,250+(1-a)*20,a)
            mitte(im,'WINHELLER 3D MANUFAKTUR',BR(34),WE,438,eo((f-8)/14),8)
            mitte(im,'Dein Bild.',HD(150),WE,545,eo((f-14)/16),0,(1-eo((f-14)/16))*24);mitte(im,'Unser Werk.',HD(150),GO,705,eo((f-20)/16),0,(1-eo((f-20)/16))*24)
            a=eo((f-28)/16);fe=Image.fromarray(s.fa.bild(f/(s.dauer-1))).convert('RGBA');fe.putalpha(s.m.point(lambda v:int(v*a)));im.alpha_composite(fe,(FX,930+int((1-a)*24)))
            mitte(im,'Schick uns dein Foto.',HD(84),WE,1530,eo((f-40)/16));mitte(im,'Wir machen dir ein Angebot.',BD(42),GR,1640,eo((f-46)/16))
            a=eo((f-54)/16);L,w,h=zeile('winheller-3d.com',HD(74),(24,22,20),1);pw,ph=w+110,h+26;p=Image.new('RGBA',(pw,ph),(0,0,0,0));ImageDraw.Draw(p).rounded_rectangle((0,0,pw-1,ph-1),ph//2,fill=(*GO,255))
            setze(im,p,(W-pw)//2,1722,a);setze(im,L,(W-w)//2-20,1722+13-20-6,a)
            return im.convert('RGB')
        fe=s.fenster(f)
        if fe.mode!='RGBA':fe=fe.convert('RGBA');fe.putalpha(FM)
        im.alpha_composite(fe,(FX,FY));kopf(im)
        ein=lambda i:eo((f-3-i*4)/13)*min(1,max(0,(s.dauer-2-f)/7));y=1552
        if s.marke:
            a=ein(0);L,w,h=zeile(s.marke,BR(24),GO,7);setze(im,L,(W-w)//2-20+3,y-20,a);y+=50
        for i,(t,c) in enumerate(((s.z1,WE),(s.z2,GO))):
            y+=mitte(im,t,HD(112),c,y,ein(i+1),0,(1-eo((f-3-(i+1)*4)/13))*18)*.90
        return im.convert('RGB')
if __name__=='__main__':
    modell,ton,ziel=sys.argv[1:4];GRUND=grund();FM=maske(FW,FH);S={e[0]:e for e in SZ}
    if len(sys.argv)>4:
        for q in sys.argv[4:]:
            n,f=q.split(':');Szene(S[n],modell).bild(int(f),GRUND,FM).save(f'{ziel}_{n}_{f}.png')
        sys.exit()
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',ton,'-vf','noise=alls=2:allf=t','-c:v','libx264','-preset','slow','-crf','17','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',ziel],stdin=subprocess.PIPE)
    alt=None;nr=0;N=sum(D.values());schwarz=Image.new('RGB',(W,H))
    for e in SZ:
        s=Szene(e,modell)
        for f in range(s.dauer):
            im=s.bild(f,GRUND,FM);roh=im
            if alt is not None and f<BL: im=Image.blend(alt,im,sm((f+1)/(BL+1)))   # weiche Blende vom letzten Bild der Szene davor
            if nr<10: im=Image.blend(schwarz,im,(nr+1)/11)
            if nr>N-16: im=Image.blend(schwarz,im,max(0,(N-1-nr)/15))
            p.stdin.write(im.tobytes());nr+=1
        alt=roh;print(s.n,flush=True)
    p.stdin.close();sys.exit(p.wait())
