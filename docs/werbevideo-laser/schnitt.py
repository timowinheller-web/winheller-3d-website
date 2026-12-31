"""Legt Texte über die gerenderten Bilder und schneidet den Film. Aufruf: python schnitt.py <bilderordner> <ton.wav> <ziel.mp4> [prüfbild szene:bild ...]"""
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HIER=os.path.dirname(os.path.abspath(__file__));FO=os.path.dirname(HIER)+'/werbevideo/fonts/'
W,H,FPS=1080,1920,25;D=dict(zahl=65,gravur=95,puzzle=105,tasse=65,serie=75,ende=90);BL=7
F=lambda n,s:ImageFont.truetype(FO+n,s);HD=lambda s:F('BarlowCondensed-700-latin.ttf',s);BD=lambda s:F('Barlow-500-latin.ttf',s)
def BR(s):
    f=F('Montserrat-600-latin.ttf',s)
    try:f.set_variation_by_axes([600])
    except OSError:pass
    return f
GO=(222,174,88);WE=(255,255,255);ST=(222,216,206)
eo=lambda t:1-(1-min(max(t,0),1))**3
# Szene: (Start-, Endbild, y, Zeilen[(Text, Schrift, Farbe)])
TX=dict(zahl=[(3,61,120,[('#',HD(250),GO),('Drucke für euch.',HD(124),WE)]),(36,61,560,[('Und ihr wolltet mehr.',BD(58),ST)])],
 gravur=[(5,90,120,[('Also rüsten wir auf:',BD(58),ST),('Lasergravur.',HD(168),GO)])],
 puzzle=[(6,100,130,[('Dein Foto als Puzzle.',HD(132),WE),('Bedruckt und zugeschnitten.',BD(56),GO)])],
 tasse=[(5,61,130,[('Tassen bedruckt.',HD(140),WE),('Mit Namen, Spruch oder Logo.',BD(56),GO)])],
 serie=[(5,71,120,[('Kleinserien',HD(140),WE),('fürs Handwerk.',HD(140),GO),('Werbegeschenke mit deinem Logo.',BD(52),ST)])],
 ende=[(14,999,496,[('Drucken. Gravieren. Schneiden.',HD(86),WE)]),(24,999,620,[('Alles aus einer Werkstatt.',BD(50),ST)]),(34,999,700,[('winheller-3d.com',HD(92),GO)])])
def zeile(im,t,f,col,y,k,aus):
    """Zeile schiebt sich hinter einer Kante hoch"""
    b=f.getbbox(t);w=b[2]-b[0];h=int(f.size*1.22);L=Image.new('RGBA',(w+40,h+20),(0,0,0,0));d=ImageDraw.Draw(L)
    dy=int((1-eo(k))*h);d.text((20-b[0]+2,dy+4),t,font=f,fill=(0,0,0,110));d.text((20-b[0],dy),t,font=f,fill=(*col,255))
    if aus<1:L.putalpha(L.getchannel('A').point(lambda v:int(v*aus)))
    im.alpha_composite(L,((W-w)//2-20,int(y)));return h
yy=np.linspace(0,1,H)[:,None]
VER=np.clip(1-yy/.36,0,1)**1.3
STK=dict(zahl=.55,gravur=.55,puzzle=.45,tasse=.35,serie=.40,ende=.25)
def bild(ordner,s,f):
    im=Image.open(f'{ordner}/{s}_{f:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(2.2,45,2))
    a=np.asarray(im,np.float32)
    if s in('gravur','puzzle'):   # Glühen um den Brennpunkt
        g=np.clip((a.min(2)-232)/20,0,1)
        if g.max()>0:
            gl=Image.fromarray((a*g[...,None]).astype('uint8')).resize((W//4,H//4),Image.BILINEAR).filter(ImageFilter.GaussianBlur(9)).resize((W,H),Image.BILINEAR)
            a=a+np.asarray(gl,np.float32)*np.array([1.5,1.05,.6])
    st=STK[s]
    if s!='ende':
        A,E=TX[s][0][:2];st*=min(eo((f-A+6)/14),max(0,min(1,(E+4-f)/8)))
    a=a*(1-st*VER[...,None]);r=np.hypot((np.arange(W)/W-.5)[None,:]*1.0,yy-.5);a=a*(1-.30*np.clip(r-.35,0,1)[...,None]*1.6)
    im=Image.fromarray(np.clip(a,0,255).astype('uint8')).convert('RGBA')
    for A,E,y,Z in TX.get(s,[]):
        if f<A or f>E:continue
        for i,(t,fo,c) in enumerate(Z):
            if t=='#': t=f'{int(round(500*eo((f-A)/30)))}+' if f-A<30 else '500+'   # Zähler läuft hoch
            y+=zeile(im,t,fo,c,y,(f-A-i*5)/14,min(1,(E-f)/7))*(.90 if fo.size>100 else 1.05)
    if s=='ende':
        k=eo((f-10)/16)
        if k>0:zeile(im,'WINHELLER 3D MANUFAKTUR',BR(40),WE,436,k,k)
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
