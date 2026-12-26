"""Erzeugt die Musik rechnerisch (keine fremden Samples): ruhiges Klavier mit Fläche, Schnitte liegen auf dem Schlag.
Aufruf: python ton.py <ziel.wav>"""
import numpy as np,sys,wave
from scipy.signal import butter,sosfilt,lfilter
SR=48000;FPS=25;B_=20;D=dict(geschenk=4,foto=3,modell=3,figur=3,box=3,hochzeit=3,familie=3,tier=3,echt=5,lampe=2,anhaenger=2,firmen=2,ende=7)
T0={};a=0
for k,v in D.items():T0[k]=a/FPS;a+=v*B_
L=a/FPS;n=int(L*SR);M=np.zeros((n,2));R=np.random.default_rng(3)
B=B_/FPS   # ein Schlag = 20 Bilder
def fil(x,f,t='low',o=2): return sosfilt(butter(o,f,t,fs=SR,output='sos'),x,axis=0)
def put(x,t,g=1,pan=0):
    i=int(t*SR)
    if i>=n or i<0:return
    x=x[:n-i];M[i:i+len(x),0]+=x*g*np.sqrt((1-pan)/2);M[i:i+len(x),1]+=x*g*np.sqrt((1+pan)/2)
hz=lambda m:440*2**((m-69)/12)
def klavier(m,d=4.5):
    """weicher Klavierton: wenige Obertöne, die schnell ausklingen"""
    t=np.arange(int(d*SR))/SR;f=hz(m);x=sum(np.sin(2*np.pi*f*k*t*(1+.00035*k*k))*np.exp(-t*(.9+.8*k))/k**1.9 for k in range(1,7))
    return fil(x*np.minimum(t/.012,1)*np.minimum((d-t)/.3,1),2600)
def flaeche(ms,d):
    t=np.arange(int(d*SR))/SR;x=sum(np.sin(2*np.pi*hz(m)*dt*t+p)+.22*np.sin(4*np.pi*hz(m)*dt*t+p) for m in ms for dt,p in((.9975,0),(1.0025,1.7)))
    return fil(x*np.minimum(t/1.3,1)*np.minimum((d-t)/1.4,1)/len(ms),1400)
def bass(m,d):
    t=np.arange(int(d*SR))/SR;return (np.sin(2*np.pi*hz(m)*t)+.35*np.sin(4*np.pi*hz(m)*t))*np.minimum(t/.06,1)*np.exp(-t*.55)*np.minimum((d-t)/.2,1)
# D – h – G – A, je vier Schläge; (Bass, Akkord, Melodie)
AK=[(38,(57,62,66,69),(78,81)),(35,(59,62,66,69),(78,74)),(43,(55,59,62,66),(74,71)),(45,(57,61,64,69),(73,76))]
t=0;i=0
while t<T0['ende']-.1:
    b,ch,mel=AK[i%4];d=4*B
    put(flaeche(ch[:3],d+1.6),t-.3 if t else 0,.050);put(bass(b,d+.4),t,.10 if i else .06)
    for q,o in enumerate((0,2,1,3,2,1,3,2)):
        if i==0 and q%2:continue   # erster Takt: nur jeder zweite Ton
        put(klavier(ch[o]),t+q*B/2+R.uniform(-.006,.006),.050+.014*(q%4==0)+R.uniform(0,.006),(-.3,.3)[q%2])
    if i>=1:
        for q,m in enumerate(mel):put(klavier(m,5),t+q*2*B,.075,.08)
    t+=d;i+=1
b,ch,_=AK[0];put(flaeche(ch[:3],L-t),t-.3,.055);put(bass(b,L-t),t,.10)   # Schlussakkord, langsam gebrochen
for q,m in enumerate((50,57,62,66,69,74,78)):put(klavier(m,6),t+q*.11,.07,(-.3,.3)[q%2])
for q,m in enumerate((86,90,93)):put(klavier(m,3),T0['ende']+.25+q*.09,.030,.2)   # das Logo erscheint
# Hall: vier Kammfilter je Seite, danach zwei Allpässe
def hall(x,ks):
    y=sum(lfilter([1],np.r_[1,np.zeros(k-1),-.80],x) for k in ks)/len(ks)
    for k in(241,83):y=lfilter(np.r_[-.6,np.zeros(k-1),1],np.r_[1,np.zeros(k-1),-.6],y)
    return fil(y,3600)
M+=np.stack([hall(M[:,0],(1687,1601,2053,2251)),hall(M[:,1],(1733,1637,2011,2293))],1)*.34
X=fil(M,35,'high');X*=np.minimum(1,np.arange(n)/(.6*SR))[:,None]*np.minimum(1,np.arange(n)[::-1]/(2.2*SR))[:,None]
X*=.72/np.abs(X).max()
with wave.open(sys.argv[1],'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((X*32767).astype('<i2').tobytes())
print(L,'s')
