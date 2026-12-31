"""Erzeugt Musik und Geräusche komplett rechnerisch (keine fremden Samples). Aufruf: python ton.py <ziel.wav>"""
import numpy as np,sys,wave
from scipy.signal import butter,sosfilt
SR=48000;FPS=25;D=dict(zahl=65,gravur=95,puzzle=105,licht=70,tasse=60,geschenke=75,serie=70,ende=85)
T0={};a=0
for k,v in D.items():T0[k]=a/FPS;a+=v
L=a/FPS;n=int(L*SR);M=np.zeros((n,2));R=np.random.default_rng(2);FXB=np.zeros((n,2))
def fil(x,f,t='low',o=2): return sosfilt(butter(o,f,t,fs=SR,output='sos'),x,axis=0)
def put(x,t,g=1,pan=0,B=None):
    B=M if B is None else B;i=int(t*SR)
    if i>=n or i<0:return
    x=x[:n-i];B[i:i+len(x),0]+=x*g*np.sqrt((1-pan)/2);B[i:i+len(x),1]+=x*g*np.sqrt((1+pan)/2)
hz=lambda m:440*2**((m-69)/12)
def pluck(m,d=1.6,b=1):
    t=np.arange(int(d*SR))/SR;f=hz(m);return sum(np.sin(2*np.pi*f*k*t*(1+.0004*k*k))*np.exp(-t*(2.4+1.7*k))/k**1.35*b**(k-1) for k in range(1,8))*np.minimum(t/.004,1)
def pad(ms,d):
    t=np.arange(int(d*SR))/SR;x=sum(np.sin(2*np.pi*hz(m)*dt*t+p)+.35*np.sin(4*np.pi*hz(m)*dt*t+p) for m in ms for dt,p in((.997,0),(1.003,1.7)));return x*np.minimum(t/.7,1)*np.minimum((d-t)/.7,1)/len(ms)
def kick(): t=np.arange(int(.35*SR))/SR;return np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*28))))*np.exp(-t*9)
def rausch(d): return R.standard_normal(int(d*SR))
B=60/104;AK=[(43,55,59,62,67),(50,57,62,66,69),(40,52,55,59,64),(48,55,60,64,67)] # G D e C
t=0;i=0
while t<L-.1:
    ch=AK[i%4];d=4*B
    if t+d>L-1.0: ch=AK[0];d=L-t
    put(pad(ch[1:4],min(d+.6,L-t)),t,.085);bt=np.arange(int(min(d,L-t)*SR))/SR
    if t>=T0['gravur']-B: put(np.sin(2*np.pi*hz(ch[0]-12)*bt)*np.minimum(bt/.02,1)*np.exp(-bt*.8),t,.17)
    ar=[1,3,2,4,3,2,4,3]
    for q in range(8):
        tt=t+q*B/2
        if tt<L-1.6: put(pluck(ch[ar[q]]+12),tt,.085+.02*(q%4==0),(-.35,.35)[q%2])
    if t>=T0['gravur']-.5:
        for q in range(4):
            if t+q*B<L-2:
                if q%2==0:put(kick(),t+q*B,.24)
                x=rausch(.06)*np.exp(-np.arange(int(.06*SR))/SR*70);put(fil(x,6000,'high'),t+(q+.5)*B,.05,.2)
    t+=d;i+=1
for dl,g in((.234,.22),(.351,.16),(.503,.11),(.71,.07)):   # Echo/Hall
    k=int(dl*SR);M[k:]+=fil(M[:-k,::-1],3200)*g
# Geräusche
def whoosh(t,d=.55,g=.12):
    x=rausch(d);e=np.sin(np.linspace(0,np.pi,len(x)))**2;put(fil(fil(x,2600),350,'high')*e,t-d/2,g,B=FXB)
def tick(t,f=1900,g=.12):
    u=np.arange(int(.12*SR))/SR;put((np.sin(2*np.pi*f*u)+.5*np.sin(2*np.pi*f*2.41*u))*np.exp(-u*55),t,g,B=FXB)
def ton(t,ms,g=.07):
    for j,m in enumerate(ms):put(pluck(m,2.2,1.1),t+j*.07,g,(-.3,.3,0)[j%3],B=FXB)
def laser(t,d,g=.03,tempo=.83*FPS):
    """Brennen: Zischen plus Summen, schwankt mit der Bewegung des Kopfes"""
    u=np.arange(int(d*SR))/SR;e=np.minimum(1,np.minimum(u,d-u)/.08);sw=.75+.25*np.sin(tempo*u)
    x=fil(fil(rausch(d),7500),2200,'high')*sw+.35*np.sign(np.sin(2*np.pi*118*u))*fil(rausch(d),900)*.0+.22*np.sin(2*np.pi*236*u+2*np.sin(2*np.pi*7*u))
    put(x*e,t,g,.1,B=FXB)
for k in list(T0)[1:]: whoosh(T0[k])
for q in range(9): tick(T0['zahl']+(4+q*3.4)/FPS,1100+q*90,.10)       # Zähler
ton(T0['zahl']+34/FPS,(67,71,74),.07)
laser(T0['gravur']+6/FPS,72/FPS,.03,.62*FPS);ton(T0['gravur']+80/FPS,(74,79,83),.08)
laser(T0['puzzle']+4/FPS,28/FPS,.034,.55*FPS);whoosh(T0['puzzle']+46/FPS,.8,.10);whoosh(T0['puzzle']+76/FPS,.7,.07)
tick(T0['puzzle']+98/FPS,700,.30);tick(T0['puzzle']+98/FPS,1400,.12);ton(T0['puzzle']+99/FPS,(79,83),.06)
u=np.arange(int(1.4*SR))/SR;put(np.sin(2*np.pi*(300*u+90*u*u))*np.sin(np.pi*u/1.4)**2,T0['tasse']+6/FPS,.03,B=FXB);ton(T0['tasse']+41/FPS,(71,74,79),.08)
for q in range(6): tick(T0['serie']+(10+q*8)/FPS,880+q%3*110,.10)
for f0,ms in((8,(72,79)),(20,(76,83)),(32,(79,86))):   # Leuchtschilder gehen an
    tick(T0['licht']+f0/FPS,3200,.06);u=np.arange(int(1.2*SR))/SR;put(np.sin(2*np.pi*100*u)*np.exp(-u*3)*np.minimum(u/.02,1),T0['licht']+f0/FPS,.05,B=FXB);ton(T0['licht']+(f0+1)/FPS,ms,.06)
for q in range(4): tick(T0['geschenke']+(18+q*5)/FPS,520+q*70,.16)   # Buchstaben fallen aufs Brett
ton(T0['ende']+.45,(74,79,83,86),.09)
X=M+FXB;X=fil(X,32,'high');X*=np.minimum(1,np.arange(n)/(.25*SR))[:,None]*np.minimum(1,np.arange(n)[::-1]/(1.1*SR))[:,None]
X=np.tanh(X/np.abs(X).max()*1.5)*.80
with wave.open(sys.argv[1],'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((X*32767).astype('<i2').tobytes())
print(L,'s')
