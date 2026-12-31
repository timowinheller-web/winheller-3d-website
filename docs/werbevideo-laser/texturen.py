"""Erzeugt alle Bilder für den Laser-Film (Gravuren, Tassendruck, Puzzlefoto, Schnittlinien). Aufruf: python texturen.py <zielordner>"""
import sys,os,math,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import puzzle as PZ
HIER=os.path.dirname(os.path.abspath(__file__));DOCS=os.path.dirname(HIER);FO=DOCS+'/werbevideo/fonts/';Z=sys.argv[1];os.makedirs(Z,exist_ok=True)
F=lambda n,s:ImageFont.truetype(FO+n,s);HD=lambda s:F('BarlowCondensed-700-latin.ttf',s);BD=lambda s:F('Barlow-500-latin.ttf',s)
def BR(s):
    f=F('Montserrat-600-latin.ttf',s)
    try:f.set_variation_by_axes([600])
    except OSError:pass
    return f
def mitte(d,t,f,y,W,sp=0,fill=255):
    w=sum(d.textlength(c,font=f) for c in t)+sp*(len(t)-1);x=(W-w)/2
    for c in t: d.text((x,y),c,font=f,fill=fill);x+=d.textlength(c,font=f)+sp
def blatt(im,cx,cy,w,l,a):
    b=Image.new('L',(l*2,l*2),0);d=ImageDraw.Draw(b);d.ellipse((l-w/2,l*.1,l+w/2,l),fill=255);b=b.rotate(a,resample=Image.BICUBIC)
    im.paste(255,(int(cx-l),int(cy-l)),b)
def kranz(im,cx,cy,R,n=34,luecke=0):
    for i in range(n):
        a=i/n*360
        if luecke and abs((a-90+180)%360-180)<luecke: continue   # oben offen
        for s,dr in((1,22),(-1,-22)):
            x=cx+(R+dr*.3)*math.cos(math.radians(a));y=cy-(R+dr*.3)*math.sin(math.radians(a));blatt(im,x,y,26,62,a-90+s*38)
    d=ImageDraw.Draw(im);d.ellipse((cx-R,cy-R,cx+R,cy+R),outline=255,width=5)
# Schneidebrett: 1200 x 1300
im=Image.new('L',(1200,1300),0);kranz(im,600,640,500);d=ImageDraw.Draw(im)
mitte(d,'KÜCHE VON',BR(46),372,1200,10);mitte(d,'ANNA',HD(250),420,1200,8);mitte(d,'&',BD(96),650,1200);mitte(d,'TOM',HD(250),720,1200,8)
d.line((430,1004,770,1004),fill=255,width=4);mitte(d,'SEIT 2019',BR(44),1024,1200,10);im.save(Z+'/gravur.png')
# Logo rund 1024 (Untersetzer, Schiefer)
im=Image.new('L',(1024,1024),0);d=ImageDraw.Draw(im);d.ellipse((40,40,984,984),outline=255,width=14);d.ellipse((84,84,940,940),outline=255,width=5)
mitte(d,'DEIN',HD(250),250,1024,10);mitte(d,'LOGO',HD(250),470,1024,10);mitte(d,'MEISTERBETRIEB',BR(44),766,1024,8)
for x in(300,724): d.regular_polygon((x,224,20),5,rotation=0,fill=255)
d.regular_polygon((512,190,26),5,fill=255);im.save(Z+'/logo.png')
# Logo breit 1000 x 340 (Anhänger)
im=Image.new('L',(1000,340),0);d=ImageDraw.Draw(im);mitte(d,'DEIN LOGO',HD(230),20,1000,10);d.line((120,292,880,292),fill=255,width=6);im.save(Z+'/logo_breit.png')
# Tassendruck 1800 x 900
im=Image.new('L',(1800,900),0);d=ImageDraw.Draw(im);mitte(d,'LIEBLINGS',HD(300),90,1800,16);mitte(d,'MENSCH',HD(300),400,1800,16)
def herz(cx,cy,s):
    t=np.linspace(0,2*np.pi,80);d.polygon([(cx+s*16*math.sin(a)**3,cy-s*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))) for a in t],fill=255)
herz(900,800,4.2);d.line((330,800,790,800),fill=255,width=8);d.line((1010,800,1470,800),fill=255,width=8);im.save(Z+'/tasse.png')
im=Image.new('L',(1800,900),0);d=ImageDraw.Draw(im);d.ellipse((560,110,1240,790),outline=255,width=16);mitte(d,'DEIN',HD(210),230,1800,8);mitte(d,'LOGO',HD(210),420,1800,8);im.save(Z+'/tasse_logo.png')
# Puzzlefoto: echte Figuren aus der Werkstatt, Hochformat 3:4
f=Image.open(DOCS+'/bilder-quellen/echt/zwei-hunde.jpg').convert('RGB');w,h=f.size;f=f.crop((int(w*.26),int(h*.155),int(w*.78),int(h*.155)+int(w*.52*4/3)))
f.resize((1200,1600),Image.LANCZOS).save(Z+'/foto.jpg',quality=93)
# Schnittlinien
NX,NY=4,5;S=384;T,L=PZ.teile(NX,NY);im=Image.new('L',(NX*S,NY*S),0);d=ImageDraw.Draw(im)
for l in L: d.line([(x*S,(NY-y)*S) for x,y in l],fill=255,width=10,joint='curve')
im.filter(ImageFilter.GaussianBlur(.8)).save(Z+'/schnitt.png');print('ok')
