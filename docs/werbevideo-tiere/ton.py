"""Erzeugt Musik und Geräusche komplett rechnerisch (keine fremden Samples). Aufruf: python ton.py <ziel.wav>"""
import numpy as np,sys,wave
from scipy.signal import butter,sosfilt
SR=48000;FPS=25;D=dict(scan=80,makro=75,druck=115,name=80,gruppe=100,fotos=75,ende=100)
T0={};a=0
for k,v in D.items():T0[k]=a/FPS;a+=v
L=a/FPS;n=int(L*SR);M=np.zeros((n,2));R=np.random.default_rng(1);FXB=np.zeros((n,2))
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
B=60/96;AK=[(50,57,62,66,69),(47,54,59,62,66),(43,55,59,62,67),(45,52,57,61,64)] # D h G A
t=0;i=0
while t<L-.1:
    ch=AK[i%4];d=4*B;letzt=t>=T0['ende']-.01
    if t+d>L-1.0: ch=AK[0];d=L-t
    put(pad(ch[1:4],min(d+.6,L-t)),t,.085);bt=np.arange(int(min(d,L-t)*SR))/SR
    if t>=T0['makro']-B: put(np.sin(2*np.pi*hz(ch[0]-12)*bt)*np.minimum(bt/.02,1)*np.exp(-bt*.8),t,.17)
    ar=[1,3,2,4,3,2,4,3]
    for q in range(8):
        tt=t+q*B/2
        if tt<L-1.6: put(pluck(ch[ar[q]]+12),tt,.085+.02*(q%4==0),(-.35,.35)[q%2])
    if t>=T0['druck']-1:
        for q in range(4):
            if t+q*B<L-2: 
                if q%2==0:put(kick(),t+q*B,.24)
                x=rausch(.06)*np.exp(-np.arange(int(.06*SR))/SR*70);put(fil(x,6000,'high'),t+(q+.5)*B,.05,.2)
    t+=d;i+=1
# Echo/Hall
for dl,g in((.234,.22),(.351,.16),(.503,.11),(.71,.07)):
    k=int(dl*SR);M[k:]+=fil(M[:-k,::-1],3200)*g
# Geräusche
def whoosh(t,d=.55,g=.12):
    x=rausch(d);e=np.sin(np.linspace(0,np.pi,len(x)))**2;put(fil(fil(x,2600),350,'high')*e,t-d/2,g,B=FXB)
def tick(t,f=1900,g=.12):
    u=np.arange(int(.12*SR))/SR;put((np.sin(2*np.pi*f*u)+.5*np.sin(2*np.pi*f*2.41*u))*np.exp(-u*55),t,g,B=FXB)
def ton(t,ms,g=.07):
    for j,m in enumerate(ms):put(pluck(m,2.2,1.1),t+j*.07,g,(-.3,.3,0)[j%3],B=FXB)
for k in list(T0)[1:]: whoosh(T0[k])
u=np.arange(int(2.0*SR))/SR;put(np.sin(2*np.pi*(180*u+120*u*u))*np.sin(np.pi*u/2)**2,T0['scan']+.75,.035,B=FXB);ton(T0['scan']+2.75,(74,78,81))
for s in('makro','druck'): # Schrittmotoren: wechselnde Tonhöhen
    d=D[s]/FPS*(1 if s=='makro' else .86);y=[];tt=0
    while tt<d:
        z=R.uniform(.09,.26);f=R.choice([220,262,294,330,392,440]);v=np.arange(int(z*SR))/SR;y.append((np.sign(np.sin(2*np.pi*f*v))*.4+np.sin(2*np.pi*f*2*v)*.5)*np.sin(np.pi*v/z)**.4);tt+=z
    y=fil(np.concatenate(y)[:int(d*SR)],1500);e=np.minimum(1,np.minimum(np.arange(len(y)),np.arange(len(y))[::-1])/(.15*SR));put(y*e,T0[s],.022,.1,B=FXB);put(fil(rausch(d),700)[:len(e)]*e[:int(d*SR)],T0[s],.03,B=FXB)
ton(T0['druck']+.88*D['druck']/FPS,(69,74,78,81),.08)
for q in range(5): tick(T0['name']+(8+q*5+7)/FPS,1250+q*130,.16)
for q in range(3): tick(T0['fotos']+(2+q*7+11)/FPS,900,.14)
ton(T0['ende']+.45,(74,78,81,86),.09)
X=M+FXB;X=fil(X,32,'high');X*=np.minimum(1,np.arange(n)/(.25*SR))[:,None]*np.minimum(1,np.arange(n)[::-1]/(1.1*SR))[:,None]
X=np.tanh(X/np.abs(X).max()*1.5)*.80
with wave.open(sys.argv[1],'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((X*32767).astype('<i2').tobytes())
print(L,'s')
