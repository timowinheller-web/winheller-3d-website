"""Liest bemalte 3MF-Druckdateien (Orca/Bambu) in npz-Netze: python -I les3mf.py <quellordner> <name...>  (entpackt in <name>/x)"""
import re,sys,glob,json,numpy as np,collections
def farbe(s):
    # Bambu/Orca-Bemalung: Ziffern rückwärts, geteilte Dreiecke -> häufigste Blattfarbe
    d=[int(c,16) for c in reversed(s)];i=0;cnt=collections.Counter()
    def rec(w):
        nonlocal i
        x=d[i];i+=1;sp=x&3
        if sp:
            for _ in range(sp+1): rec(w/(sp+1))
        else:
            st=x>>2
            if st==3: st=d[i]+3;i+=1
            cnt[st]+=w
    try: rec(1.)
    except IndexError: pass
    return cnt.most_common(1)[0][0] if cnt else 0
for n in sys.argv[2:]:
    P=f'{sys.argv[1]}/{n}/x/';cf=json.load(open(P+'Metadata/project_settings.config'));print(n,cf['filament_colour'])
    print(re.findall(r'extruder" value="(\d+)',open(P+'Metadata/model_settings.config').read()))
    fs=glob.glob(P+'3D/Objects/*.model')
    for k,q in enumerate(fs):
        for m,ob in enumerate(open(q).read().split('<object ')[1:]):
            v=np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',ob),float)
            t=re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"([^>]*)',ob)
            if not t: continue
            f=np.array([x[:3] for x in t],int);ca={};c=np.zeros(len(t),int)
            for i,x in enumerate(t):
                a=re.search(r'paint_color="([^"]+)"',x[3])
                if a: c[i]=ca.setdefault(a[1],None) if ca.get(a[1]) is not None else ca.__setitem__(a[1],farbe(a[1])) or ca[a[1]]
            print(q[-40:],m,len(v),len(f),v.min(0).round(1),v.max(0).round(1),collections.Counter(c.tolist()))
            np.savez(f'{sys.argv[1]}/{n}/{k}_{m}.npz',v=v,f=f,c=c)
