"""Legt Texte über die gerenderten Bilder und schneidet den Film. Aufruf: python schnitt.py <bilderordner> <ton.wav> <ziel.mp4> [prüfbild szene:bild ...]"""
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HIER=os.path.dirname(os.path.abspath(__file__));FO=os.path.dirname(HIER)+'/werbevideo/fonts/'
W,H,FPS=1080,1920,25;D=dict(makro=184,druck=230,figur=92,galerie=115,licht=92,ende=161);BL=11
F=lambda n,s:ImageFont.truetype(FO+n,s);HD=lambda s:F('BarlowCondensed-700-latin.ttf',s);BD=lambda s:F('Barlow-500-latin.ttf',s)
def BR(s):
    f=F('Montserrat-600-latin.ttf',s)
    try:f.set_variation_by_axes([600])
    except OSError:pass
    return f
GO=(222,174,88);WE=(255,255,255);ST=(226,220,210)
eo=lambda t:1-(1-min(max(t,0),1))**3
# Szene: (Start-, Endbild, y, Zeilen[(Text, Schrift, Farbe, Sperrung)], Goldstrich)
TX=dict(makro=[(30,170,1590,[('WINHELLER 3D MANUFAKTUR',BR(38),WE,7)],True)],
 druck=[(16,214,150,[('Schicht für Schicht',HD(104),WE,0),('in unserer Werkstatt.',HD(104),GO,0)],True)],
 figur=[(10,82,150,[('Figuren',HD(104),WE,0),('nach deinem Foto.',HD(104),GO,0)],True)],
 galerie=[(10,104,150,[('Echte Aufträge.',HD(104),WE,0),('Jedes Stück ein Unikat.',HD(104),GO,0)],True)],
 licht=[(10,82,150,[('Lampen, Deko,',HD(104),WE,0),('Einzelstücke.',HD(104),GO,0)],True)],
 ende=[(22,999,404,[('WINHELLER 3D MANUFAKTUR',BR(36),WE,7)],False),(34,999,486,[('Dein Bild. Unser Werk.',HD(116),WE,0)],False),
       (48,999,640,[('Schreib uns, wir machen dir ein Angebot.',BD(44),ST,0)],False),(60,999,722,[('winheller-3d.com',HD(80),GO,1)],False)])
ABD=dict(makro=.55,druck=.62,figur=.30,galerie=.62,licht=.30,ende=.22)   # Abdunklung hinter dem Text
_z={}
def zeile(t,f,col,sp):
    """Textzeile mit weichem Schatten, einmal gezeichnet und dann wiederverwendet"""
    k=(t,f.path,f.size,col,sp)
    if k not in _z:
        ws=[f.getlength(c)+sp for c in t];w=int(sum(ws));h=int(f.size*1.25);L=Image.new('RGBA',(w+120,h+80),(0,0,0,0));d=ImageDraw.Draw(L);x=60
        for c,cw in zip(t,ws):d.text((x,40),c,font=f,fill=(*col,255));x+=cw
        s=Image.new('RGBA',L.size,(0,0,0,0));s.putalpha(L.getchannel('A').filter(ImageFilter.GaussianBlur(9)).point(lambda v:int(v*.62)));_z[k]=(Image.alpha_composite(s,L),w,h)
    return _z[k]
def setze(im,L,x,y,a):
    if a<=0:return
    if a<1:L=L.copy();L.putalpha(L.getchannel('A').point(lambda v:int(v*a)))
    im.alpha_composite(L,(int(x),int(y)))
yy=np.linspace(0,1,H)[:,None];OBEN=np.clip(1-yy/.34,0,1)**1.3;UNTEN=np.clip((yy-.70)/.30,0,1)**1.3
RAND=np.clip(np.hypot((np.arange(W)/W-.5)[None,:],yy-.5)-.38,0,1)*.42
def alpha(f,A,E,i=0): return eo((f-A-i*5)/16)*min(1,max(0,(E-f)/12))
def bild(ordner,s,f):
    im=Image.open(f'{ordner}/{s}_{f:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2,45,2))
    a=np.asarray(im,np.float32)
    k=np.asarray(im.resize((W//6,H//6),Image.BILINEAR),np.float32);k=k*np.clip((k.max(2,keepdims=True)-205)/50,0,1)   # Lichter leicht überstrahlen
    a+=np.asarray(Image.fromarray(k.astype('uint8')).filter(ImageFilter.GaussianBlur(7)).resize((W,H),Image.BILINEAR),np.float32)*.20
    A,E=TX[s][0][:2];st=ABD[s]*(alpha(f,A-6,E+6) if s!='ende' else eo((f-14)/20))
    a=a*(1-st*(UNTEN if s=='makro' else OBEN)[...,None])*(1-RAND[...,None])
    im=Image.fromarray(np.clip(a,0,255).astype('uint8')).convert('RGBA')
    for A,E,y,Z,strich in TX[s]:
        if f<A or f>E:continue
        if strich:
            g=Image.new('RGBA',(84,5),(*GO,255));setze(im,g,(W-84)//2,y-6+(1-eo((f-A)/16))*14,alpha(f,A,E))
        for i,(t,fo,c,sp) in enumerate(Z):
            L,w,h=zeile(t,fo,c,sp);setze(im,L,(W-w)//2-60+sp//2,y-40+(1-eo((f-A-i*5)/16))*22,alpha(f,A,E,i));y+=h*.92
    return im.convert('RGB')
if __name__=='__main__':
    o,ton,ziel=sys.argv[1:4]
    if len(sys.argv)>4:
        for q in sys.argv[4:]:
            s,f=q.split(':');bild(o,s,int(f)).save(f'{ziel}_{s}_{f}.png')
        sys.exit()
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',ton,'-vf','noise=alls=2:allf=t','-c:v','libx264','-preset','slow','-crf','18','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',ziel],stdin=subprocess.PIPE)
    alt=None;nr=0;N=sum(D.values());schwarz=Image.new('RGB',(W,H))
    for s,n in D.items():
        for f in range(n):
            im=bild(o,s,f);roh=im
            if alt is not None and f<BL: im=Image.blend(alt,im,(f+1)/(BL+1))   # weiche Blende auf das letzte Bild
            if nr<12: im=Image.blend(schwarz,im,(nr+1)/13)
            if nr>N-14: im=Image.blend(schwarz,im,max(0,(N-1-nr)/13))
            p.stdin.write(im.tobytes());nr+=1
        alt=roh
    p.stdin.close();sys.exit(p.wait())
