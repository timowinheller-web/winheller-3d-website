"""Legt Texte über die gerenderten Bilder und schneidet den Film. Aufruf: python schnitt.py <bilderordner> <ton.wav> <ziel.mp4> [prüfbild szene:bild ...]"""
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HIER=os.path.dirname(os.path.abspath(__file__));FO=os.path.dirname(HIER)+'/werbevideo/fonts/'
W,H,FPS=1080,1920,25;D=dict(zahl=65,gravur=95,puzzle=105,licht=70,tasse=60,geschenke=75,serie=70,ende=85);BL=3
F=lambda n,s:ImageFont.truetype(FO+n,s);HD=lambda s:F('BarlowCondensed-700-latin.ttf',s);BD=lambda s:F('Barlow-500-latin.ttf',s)
def BR(s):
    f=F('Montserrat-600-latin.ttf',s)
    try:f.set_variation_by_axes([600])
    except OSError:pass
    return f
GO=(222,174,88);WE=(255,255,255);ST=(226,220,210);AN=(34,33,34)
eo=lambda t:1-(1-min(max(t,0),1))**4
KI=lambda t:(t,BR(30),GO,9)          # Dachzeile: gesperrte Versalien
LI=('_',None,GO,0)                   # goldene Linie
# Szene: (Start-, Endbild, y, Zeilen[(Text, Schrift, Farbe, Sperrung)])
TX=dict(zahl=[(3,61,130,[('#',HD(260),GO,0),('Drucke für euch.',HD(118),WE,0)]),(36,61,560,[LI,('Und ihr wolltet mehr.',BD(56),ST,0)])],
 gravur=[(4,90,120,[KI('ALSO RÜSTEN WIR AUF'),('Lasergravur.',HD(178),GO,0),LI,('Auf Holz und Schiefer.',BD(54),ST,0)])],
 puzzle=[(5,100,120,[KI('SCHNEIDEN + BEDRUCKEN'),('Dein Foto als Puzzle.',HD(132),WE,0),LI,('Bedruckt und zugeschnitten.',BD(54),ST,0)])],
 licht=[(4,66,120,[KI('NEU: LEUCHTSCHILDER'),('Dein Name in Licht.',HD(140),WE,0),LI,('Kinderzimmer, Gaming-Ecke, Werkstatt.',BD(50),ST,0)])],
 tasse=[(4,56,120,[KI('BEDRUCKEN + GRAVIEREN'),('Tassen & Flaschen.',HD(140),WE,0),LI,('Mit Namen, Spruch oder Logo.',BD(54),ST,0)])],
 geschenke=[(4,71,92,[KI('FÜR ALLE, DIE DU MAGST'),('Geschenke, die es',HD(132),WE,0),('nur einmal gibt.',HD(132),GO,0),LI,('Für Kinder, Hundefans, Vereine, Zuhause.',BD(48),ST,0)])],
 serie=[(4,66,92,[KI('FÜR HANDWERK & FIRMEN'),('Kleinserien',HD(150),WE,0),('mit deinem Logo.',HD(150),GO,0),LI,('Werbegeschenke, Schilder, Zollstöcke.',BD(50),ST,0)])],
 ende=[(10,999,436,[('WINHELLER 3D MANUFAKTUR',BR(38),WE,5)]),(14,999,500,[('Drucken. Gravieren. Schneiden.',HD(86),WE,0)]),(24,999,618,[('>Jetzt anfragen',HD(60),AN,0)]),(32,999,738,[('winheller-3d.com',BD(46),GO,2)])])
def breite(t,f,sp): return sum(f.getlength(c)+sp for c in t)-sp if sp else f.getbbox(t)[2]-f.getbbox(t)[0]
def zeile(im,t,f,col,sp,y,k,aus):
    """Zeile schiebt sich hinter einer Kante hoch; '_' = Linie, die aus der Mitte wächst; '>' = Schaltfläche"""
    if t=='_':
        w=int(150*eo(k));d=ImageDraw.Draw(im)
        if w>2:d.rectangle(((W-w)//2,y+22,(W+w)//2,y+25),fill=(*col,int(255*aus)))
        return 52
    knopf=t[0]=='>';t=t.lstrip('>');w=int(breite(t,f,sp));h=int(f.size*1.22);px=54 if knopf else 20
    L=Image.new('RGBA',(w+2*px,h+(40 if knopf else 20)),(0,0,0,0));d=ImageDraw.Draw(L);dy=int((1-eo(k))*h)
    if knopf:
        d.rounded_rectangle((0,dy+4,w+2*px-1,dy+h+26),radius=(h+22)//2,fill=(*GO,255));dy+=13
    x=px-(0 if sp else f.getbbox(t)[0])
    for c in (t if sp else [t]):
        if not knopf:d.text((x+2,dy+4),c,font=f,fill=(0,0,0,120))
        d.text((x,dy),c,font=f,fill=(*col,255));x+=f.getlength(c)+sp
    if aus<1:L.putalpha(L.getchannel('A').point(lambda v:int(v*aus)))
    im.alpha_composite(L,((W-w)//2-px,int(y)));return h+(50 if knopf else 0)
yy=np.linspace(0,1,H)[:,None]
VER=np.clip(1-yy/.40,0,1)**1.2
STK=dict(zahl=.60,gravur=.72,puzzle=.55,licht=.30,tasse=.45,geschenke=.50,serie=.50,ende=.30)
RAD=np.hypot((np.arange(W)/W-.5)[None,:],yy-.5)
def bild(ordner,s,f):
    im=Image.open(f'{ordner}/{s}_{f:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6,35,2))
    a=np.asarray(im,np.float32)
    if s in('gravur','puzzle','licht','ende'):   # Glühen um Brennpunkt und Leuchtschilder
        g=np.clip((a.min(2)-232)/20,0,1) if s!='licht' else np.clip((a.max(2)-215)/30,0,1)*.8
        if g.max()>0:
            gl=Image.fromarray((a*g[...,None]).astype('uint8')).resize((W//4,H//4),Image.BILINEAR).filter(ImageFilter.GaussianBlur(9)).resize((W,H),Image.BILINEAR)
            a=a+np.asarray(gl,np.float32)*(np.array([1.5,1.05,.6]) if s!='licht' else 1.1)
    a=np.clip(a,0,255)/255;a=a+.10*(a*a*(3-2*a)-a)*2.2;m=a.mean(2,keepdims=True);a=(m+(a-m)*1.07)*np.array([1.015,1.0,.975])*255   # Kontrastkurve, etwas wärmer
    st=STK[s]
    if s!='ende':
        A,E=TX[s][0][:2];st*=min(eo((f-A+6)/12),max(0,min(1,(E+4-f)/8)))
    a=a*(1-st*VER[...,None]);a=a*(1-.34*np.clip(RAD-.34,0,1)[...,None]*1.6)
    im=Image.fromarray(np.clip(a,0,255).astype('uint8')).convert('RGBA')
    for A,E,y,Z in TX.get(s,[]):
        if f<A or f>E:continue
        for i,(t,fo,c,sp) in enumerate(Z):
            if t=='#': t=f'{int(round(500*eo((f-A)/28)))}+' if f-A<28 else '500+'   # Zähler läuft hoch
            h=zeile(im,t,fo,c,sp,y,(f-A-i*3)/11,min(1,(E-f)/5));y+=h*(1 if t=='_' else .90 if fo.size>100 else 1.5 if sp and fo.size<34 else 1.08)
    return im.convert('RGB')
if __name__=='__main__':
    o,ton,ziel=sys.argv[1:4]
    if len(sys.argv)>4:
        for q in sys.argv[4:]:
            s,f=q.split(':');bild(o,s,int(f)).save(f'{ziel}_{s}_{f}.jpg',quality=90)
        sys.exit()
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',ton,'-vf','noise=alls=3:allf=t','-c:v','libx264','-preset','slow','-crf','19','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-af','volume=-2dB','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',ziel],stdin=subprocess.PIPE)
    alt=None
    for s,n in D.items():
        for f in range(n):
            im=bild(o,s,f)
            if alt is not None and f<BL: im=Image.blend(alt,im,(f+1)/(BL+1))   # weiche Blende auf das letzte Bild
            p.stdin.write(im.tobytes())
        alt=im
    p.stdin.close();sys.exit(p.wait())
