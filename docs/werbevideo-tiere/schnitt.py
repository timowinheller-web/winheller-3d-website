"""Legt Texte über die gerenderten Bilder und schneidet den Film. Aufruf: python schnitt.py <bilderordner> <ton.wav> <ziel.mp4> [prüfbild ...]"""
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
HIER=os.path.dirname(os.path.abspath(__file__));FO=os.path.dirname(HIER)+'/werbevideo/fonts/'
W,H,FPS=1080,1920,25;D=dict(scan=80,makro=75,druck=115,name=80,gruppe=100,fotos=75,ende=100);BL=7
F=lambda n,s:ImageFont.truetype(FO+n,s);HD=lambda s:F('BarlowCondensed-700-latin.ttf',s);BD=lambda s:F('Barlow-500-latin.ttf',s)
def BR(s):
    f=F('Montserrat-600-latin.ttf',s)
    try:f.set_variation_by_axes([600])
    except OSError:pass
    return f
GO=(222,174,88);WE=(255,255,255);ST=(222,216,206)
eo=lambda t:1-(1-min(max(t,0),1))**3
# Szene: (Start-, Endbild, y, Zeilen[(Text, Schrift, Farbe)])
TX=dict(scan=[(6,76,190,[('Aus deinem Foto',HD(128),WE),('wird ein 3D-Modell.',HD(128),GO)])],
 druck=[(6,62,110,[('Schicht für Schicht',HD(128),WE),('gedruckt.',HD(128),GO)])],
 name=[(10,78,140,[('Mit Namen',HD(128),WE),('auf dem Sockel.',HD(128),GO)])],
 gruppe=[(6,97,150,[('Hund, Katze, Pferd.',HD(136),WE),('In den echten Farben.',BD(54),ST)])],
 fotos=[(8,73,130,[('Echte Figuren',HD(128),WE),('aus unserer Werkstatt.',BD(56),GO)])],
 ende=[(14,999,496,[('Dein Tier als Figur.',HD(140),WE)]),(24,999,664,[('Foto schicken, Vorschau bekommen.',BD(48),ST)]),(34,999,744,[('winheller-3d.com',HD(92),GO)])])
def zeile(im,t,f,col,y,k,aus):
    """Zeile schiebt sich hinter einer Kante hoch"""
    b=f.getbbox(t);w=b[2]-b[0];h=int(f.size*1.22);L=Image.new('RGBA',(w+40,h+20),(0,0,0,0));d=ImageDraw.Draw(L)
    dy=int((1-eo(k))*h);d.text((20-b[0]+2,dy+4),t,font=f,fill=(0,0,0,110));d.text((20-b[0],dy),t,font=f,fill=(*col,255))
    if aus<1:L.putalpha(L.getchannel('A').point(lambda v:int(v*aus)))
    im.alpha_composite(L,((W-w)//2-20,int(y)));return h
yy=np.linspace(0,1,H)[:,None]
VER=np.clip(1-yy/.36,0,1)**1.3
def bild(ordner,s,f):
    im=Image.open(f'{ordner}/{s}_{f:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS)
    a=np.asarray(im,np.float32)
    staerke=dict(scan=.25,makro=0,druck=.72,name=.35,gruppe=.35,fotos=.35,ende=.25)[s]
    if s in TX and s!='ende':
        A,E=TX[s][0][:2];staerke*=min(eo((f-A+6)/14),max(0,min(1,(E+4-f)/8)))
    a=a*(1-staerke*VER[...,None]);r=np.hypot((np.arange(W)/W-.5)[None,:]*1.0,yy-.5);a=a*(1-.30*np.clip(r-.35,0,1)[...,None]*1.6)
    im=Image.fromarray(np.clip(a,0,255).astype('uint8')).convert('RGBA')
    for A,E,y,Z in TX.get(s,[]):
        if f<A or f>E:continue
        for i,(t,fo,c) in enumerate(Z): y+=zeile(im,t,fo,c,y,(f-A-i*5)/14,min(1,(E-f)/7))*(.90 if fo.size>100 else 1)
    if s=='ende':
        k=eo((f-10)/16)
        if k>0:zeile(im,'WINHELLER 3D MANUFAKTUR',BR(40),WE,436,k,k)
    return im.convert('RGB')
if __name__=='__main__':
    o,ton,ziel=sys.argv[1:4]
    if len(sys.argv)>4:
        for q in sys.argv[4:]:
            s,f=q.split(':');bild(o,s,int(f)).save(f'{ziel}_{s}_{f}.png')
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
