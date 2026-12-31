"""Puzzleteile: Umrisse für nx x ny Teile in Zellen-Einheiten (wird vom Film und von den Texturen benutzt)."""
import numpy as np
def kante(vz,r):
    """Linie von (0,0) nach (1,0) mit einer Nase nach vz*y"""
    m=.5+r.uniform(-.06,.06);R=.105;h=.165
    a=np.radians(np.linspace(232,-52,22));kopf=np.c_[m+R*np.cos(a),h+R*np.sin(a)]
    p=np.r_[[(0,0),(m-.14,0),(m-.105,.006),(m-.088,.03)],kopf,[(m+.088,.03),(m+.105,.006),(m+.14,0),(1,0)]]
    p[:,1]*=vz;return p
def teile(nx,ny,seed=7):
    r=np.random.default_rng(seed);gerade=np.array([(0,0),(1,0)],float)
    Hk=[[kante(r.choice([-1,1]),r) if 0<j<ny else gerade for i in range(nx)] for j in range(ny+1)]
    Vk=[[kante(r.choice([-1,1]),r) if 0<i<nx else gerade for i in range(nx+1)] for j in range(ny)]
    hz=lambda i,j:np.c_[i+Hk[j][i][:,0],j+Hk[j][i][:,1]]
    vt=lambda i,j:np.c_[i-Vk[j][i][:,1],j+Vk[j][i][:,0]]
    T=[]
    for j in range(ny):
        for i in range(nx):
            P=np.r_[hz(i,j)[:-1],vt(i+1,j)[:-1],hz(i,j+1)[::-1][:-1],vt(i,j)[::-1][:-1]]
            T.append(dict(i=i,j=j,mitte=(i+.5,j+.5),poly=P))
    L=[hz(i,j) for j in range(1,ny) for i in range(nx)]+[vt(i,j) for j in range(ny) for i in range(1,nx)]
    return T,L
