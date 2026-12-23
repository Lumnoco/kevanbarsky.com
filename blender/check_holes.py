"""Finds places where the site would show through a model (KEV-553): the site draws only the front of each face,
so an open or inside-out part leaves a gap. Lists the source line, material, count, and a sample point (mm).
  Blender -b -P blender/check_holes.py -- drone     (a name from blender/models; run from the repo root)"""
import sys,os,math,random,collections,traceback
sys.path.insert(0,os.path.abspath("blender/models")); import kit
from mathutils import Vector
from mathutils.bvhtree import BVHTree
name=sys.argv[-1]; src=os.path.abspath(f"blender/models/{name}.py"); orig=kit._obj
def rec(*a,**k):
    o=orig(*a,**k); l=[f.lineno for f in traceback.extract_stack() if f.filename==src]; o["line"]=l[0] if l else 0; return o
kit._obj=rec
def fin(*a,**k):
    V,F,own=[],[],[]
    for o in kit.PARTS:
        b=len(V); V+=[v.co.copy() for v in o.data.vertices]
        for p in o.data.polygons: F.append([b+i for i in p.vertices]); own.append((o["line"],o.data.materials[0].name))
    T=BVHTree.FromPolygons(V,F); r=random.Random(3); lo=[min(v[i] for v in V) for i in range(3)]; hi=[max(v[i] for v in V) for i in range(3)]; R=(Vector(hi)-Vector(lo)).length
    c=collections.Counter(); at={}; hits=0
    for _ in range(1500000):
        d=Vector([r.gauss(0,1) for _ in range(3)]).normalized(); h=T.ray_cast(Vector([r.uniform(lo[i],hi[i]) for i in range(3)])-d*R*1.2,d)
        if h[0] is None: continue
        hits+=1
        if h[1].dot(d)>0.05: c[own[h[2]]]+=1; at[own[h[2]]]=[round(x) for x in h[0]]
    print("MODEL",name,"hits",hits,"see-through",sum(c.values()))
    for k,n in c.most_common(14): print("MODEL  ",name,k,n,at[k])
kit.finish=fin; sys.argv[sys.argv.index("--")+1:]=["--out","/dev/null"]
exec(compile(open(src).read(),src,"exec"),{"__name__":"m","__file__":src})
