"""Models and renders the offshore outfall: an electric volute pump that pours over the shore.
Units are tiles, +Y points into the water, +Z is up. The camera reproduces Factorio's projection."""
import bpy, bmesh, math, sys, os, argparse
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True); ap.add_argument("--dirs", default="north,east,south,west")
ap.add_argument("--frames", default="0"); ap.add_argument("--px", type=int, default=128)
ap.add_argument("--samples", type=int, default=32); ap.add_argument("--passes", default="main,shadow,contact,glass")
ap.add_argument("--threads", type=int, default=3); ap.add_argument("--angle", type=float, default=None)
ap.add_argument("--border", default=""); ap.add_argument("--pitch", type=float, default=None); ap.add_argument("--wreck", action="store_true"); ap.add_argument("--icon", action="store_true"); ap.add_argument("--hide", default="")
A = ap.parse_args(argv)
NF = 32; V = Vector; RT=math.sqrt(2); pi = math.pi
_ns=A.dirs in ("north","south") and A.angle is None; FF,LF=(RT,1.) if _ns else (1.,RT)
if A.angle is not None: FF=LF=1.12
def P(x,y,z): return V((x*LF,y*FF,z))       # tiles to model space
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ------------------------------------------------------------------------------------------------- materials
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    return tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in c)+(1,)
class Graph:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.tc=s.n("ShaderNodeTexCoord")
    def n(s,k,**kw):
        x=s.t.nodes.new(k)
        for a,b in kw.items(): setattr(x,a,b)
        return x
    def link(s,a,b): s.t.links.new(a,b)
    def put(s,sock,v):
        if isinstance(v,(int,float,tuple)): sock.default_value=v
        else: s.link(v,sock)
    def noise(s,scale,detail=5,rough=.6,off=0.,stretch=(1,1,1),dist=0.):
        mp=s.n("ShaderNodeMapping"); mp.inputs["Location"].default_value=(off,off*.7+3,off*1.3); mp.inputs["Scale"].default_value=stretch
        s.link(s.tc.outputs["Object"],mp.inputs[0]); x=s.n("ShaderNodeTexNoise"); s.link(mp.outputs[0],x.inputs["Vector"])
        x.inputs["Scale"].default_value=scale; x.inputs["Detail"].default_value=detail; x.inputs["Roughness"].default_value=rough; x.inputs["Distortion"].default_value=dist
        return x.outputs["Fac"]
    def step(s,f,a,b):
        x=s.n("ShaderNodeMapRange",interpolation_type="SMOOTHSTEP"); s.put(x.inputs[0],f); x.inputs[1].default_value=min(a,b); x.inputs[2].default_value=max(a,b)
        if a>b: x.inputs[3].default_value,x.inputs[4].default_value=1,0
        return x.outputs[0]
    def math(s,op,a,b=0.,clamp=True):
        x=s.n("ShaderNodeMath",operation=op,use_clamp=clamp); s.put(x.inputs[0],a); s.put(x.inputs[1],b); return x.outputs[0]
    def mix(s,f,a,b,mode="MIX"):
        x=s.n("ShaderNodeMix",data_type="RGBA",blend_type=mode); s.put(x.inputs[0],f); s.put(x.inputs[6],a); s.put(x.inputs[7],b); return x.outputs[2]
    def fmix(s,f,a,b):
        x=s.n("ShaderNodeMix",data_type="FLOAT"); s.put(x.inputs[0],f); s.put(x.inputs[2],a); s.put(x.inputs[3],b); return x.outputs[0]
def metal(name,a,b,edge="#b9a88e",rust="#6b3413",rough=.36,metallic=.9,paint=None,paint2=None,chips=.5,rust_amt=.5,edge_amt=.8,scale=5.,grime=.9,bump=.5,wet=False,bevel=.016):
    """Bare metal, optionally painted, with worn edges, rust that gathers in corners, drips and grime."""
    g=Graph(name); out=g.n("ShaderNodeOutputMaterial"); p=g.n("ShaderNodeBsdfPrincipled")
    geo=g.n("ShaderNodeNewGeometry"); bv=g.n("ShaderNodeBevel",samples=6); bv.inputs["Radius"].default_value=bevel
    dot=g.n("ShaderNodeVectorMath",operation="DOT_PRODUCT"); g.link(bv.outputs[0],dot.inputs[0]); g.link(geo.outputs["Normal"],dot.inputs[1])
    ao=g.n("ShaderNodeAmbientOcclusion",samples=8); ao.inputs["Distance"].default_value=.14
    cavity=g.step(ao.outputs["AO"],.82,.28)
    patch=g.noise(scale,6,.65); fine=g.noise(scale*5,6,.7,4.); drip=g.noise(scale*2.4,5,.6,9.,(1.6,1.6,.35))
    edge_m=g.math("MULTIPLY",g.step(dot.outputs["Value"],.985,.86),g.math("MULTIPLY",g.step(fine,.36,.58),edge_amt))
    col=g.mix(g.step(patch,.32,.68),lin(a),lin(b)); col=g.mix(g.math("MULTIPLY",g.step(fine,.45,.75),.35),col,lin(edge)); ro=g.fmix(fine,rough-.10,rough+.16); me=metallic
    if paint:
        chip=g.math("ADD",g.math("MULTIPLY",g.step(g.noise(scale*2.6,9,.75,13.,dist=.6),.70-.13*chips,.73-.13*chips),g.step(patch,.42,.56)),edge_m)
        pc=g.mix(g.step(g.noise(scale*.8,5,.6,2.),.3,.7),lin(paint),lin(paint2 or paint)); pc=g.mix(g.math("MULTIPLY",g.step(drip,.5,.75),.45),pc,(.045,.03,.02,1))
        col=g.mix(chip,pc,col); ro=g.fmix(chip,.40,ro); me=g.fmix(chip,.15,metallic)
    rm=g.math("MULTIPLY",g.step(g.math("ADD",g.noise(scale*1.3,8,.7,21.,dist=.5),g.math("MULTIPLY",cavity,.16)),.54,.68),rust_amt)
    col=g.mix(rm,col,g.mix(fine,lin(rust),lin("#a4561f"))); ro=g.fmix(rm,ro,.72); me=g.fmix(rm,me,.25)
    col=g.mix(edge_m,col,lin(edge)); ro=g.fmix(edge_m,ro,.28)
    col=g.mix(g.math("MULTIPLY",cavity,grime),col,(.008,.006,.005,1)); ro=g.fmix(cavity,ro,.8)
    g.put(p.inputs["Base Color"],col); g.put(p.inputs["Metallic"],me); g.put(p.inputs["Roughness"],ro)
    b1=g.n("ShaderNodeBump"); b1.inputs["Strength"].default_value=bump; b1.inputs["Distance"].default_value=.012
    g.put(b1.inputs["Height"],g.math("ADD",g.math("MULTIPLY",fine,.6,False),g.math("MULTIPLY",patch,.8,False),False)); b2=g.n("ShaderNodeBevel",samples=4); b2.inputs["Radius"].default_value=.007
    g.link(b2.outputs[0],b1.inputs["Normal"]); g.link(b1.outputs[0],p.inputs["Normal"]); sh=p.outputs[0]
    if wet:     # legs vanish into the water
        xyz=g.n("ShaderNodeSeparateXYZ"); g.link(geo.outputs["Position"],xyz.inputs[0]); f=g.step(xyz.outputs[2],-.56,-.36)
        tr=g.n("ShaderNodeBsdfTransparent"); ms=g.n("ShaderNodeMixShader"); g.link(f,ms.inputs[0]); g.link(tr.outputs[0],ms.inputs[1]); g.link(sh,ms.inputs[2]); sh=ms.outputs[0]
    g.link(sh,out.inputs[0]); return g.m
def plain(name,c,rough=.5,metallic=0.):
    g=Graph(name); o=g.n("ShaderNodeOutputMaterial"); p=g.n("ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value=lin(c); p.inputs["Roughness"].default_value=rough; p.inputs["Metallic"].default_value=metallic
    g.link(p.outputs[0],o.inputs[0]); return g.m
M=dict(
  pipe  =metal("pipe","#8f8a70","#5c5744",edge="#d6caa6",rust="#6e3710",rough=.42,rust_amt=.85,metallic=.75,edge_amt=.5,scale=4,grime=1.),
  drum  =metal("drum","#7d7462","#463f33",edge="#cfc2a2",rust="#63330f",rough=.43,rust_amt=.95,metallic=.75,edge_amt=.55,scale=2.6,grime=1.,bump=.8),
  steel =metal("steel","#6a5f5c","#3c3433",edge="#bcab9b",rust="#532a14",rough=.42,rust_amt=.6,metallic=.75,edge_amt=.6,scale=4,grime=1.),
  dark  =metal("dark","#4c4341","#292423",edge="#9c8d80",rust="#472716",rough=.42,rust_amt=.55,metallic=.6,edge_amt=.55,scale=4,grime=1.),
  frame =metal("frame","#654f41","#382b24",edge="#a99580",rust="#7f4018",rough=.58,rust_amt=1.,metallic=.45,edge_amt=.6,scale=4,wet=True,grime=1.),
  paint =metal("paint","#6b5f55","#453b35",paint="#50776b",paint2="#2a443e",edge="#c2b596",rust="#63351a",rough=.44,chips=.75,rust_amt=.5,edge_amt=1.,scale=3.2,grime=1.,bump=.8),
  copper=metal("copper","#a8714f","#6b3d27",edge="#f0b88a",rust="#38200f",rough=.46,rust_amt=.6,metallic=.8,grime=1.4,scale=5),
  brass =metal("brass","#a58a50","#77602f",edge="#d8c48c",rust="#5b3d16",rough=.45,rust_amt=.4,metallic=.6),
  red=plain("red","#8c2f1c",.5), black=plain("black","#1a1513",.55), yellow=plain("yellow","#9c7a1c",.5), void=plain("void","#060505",.9), white=plain("white","#b9b19c",.5), glass=plain("glass","#0d1110",.2),
)
# ------------------------------------------------------------------------------------------------- geometry
root=bpy.data.objects.new("root",None); sc.collection.objects.link(root); 
CUR="inlet"
def part(n):
    global CUR; CUR=n
def holder(loc):
    o=bpy.data.objects.new("h",None); o["g"]=CUR; sc.collection.objects.link(o); o.parent=root; o.location=loc; return o
def add(bm,mat,parent=None,bevel=0.,sharp=35):
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    for f in bm.faces: f.smooth=True
    for e in bm.edges:
        if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(sharp): e.smooth=False
    me=bpy.data.meshes.new("m"); bm.to_mesh(me); bm.free(); me.materials.append(M[mat])
    o=bpy.data.objects.new("o",me); sc.collection.objects.link(o); o.parent=parent or root; o["g"]=CUR
    if bevel:
        b=o.modifiers.new("b","BEVEL"); b.width=bevel; b.segments=3; b.limit_method="ANGLE"; b.angle_limit=math.radians(sharp)
        w=o.modifiers.new("w","WEIGHTED_NORMAL"); w.keep_sharp=False
    return o
def basis(d):
    d=V(d).normalized(); u=V((1,0,0)) if abs(d.x)<.9 else V((0,1,0)); u=(u-d*u.dot(d)).normalized(); return d,u,d.cross(u)
def lathe(profile,mat,at=(0,0,0),axis=(0,1,0),seg=56,parent=None,bevel=0.,closed=False):
    """Revolves (distance along axis, radius) pairs."""
    d,u,v=basis(axis); at=V(at); bm=bmesh.new(); rings=[]
    for t,r in profile: rings.append([bm.verts.new(at+d*t+(u*math.cos(2*pi*i/seg)+v*math.sin(2*pi*i/seg))*r) for i in range(seg)])
    pairs=list(zip(rings,rings[1:]))+([(rings[-1],rings[0])] if closed else [])
    for a,b in pairs:
        for i in range(seg): bm.faces.new((a[i],a[(i+1)%seg],b[(i+1)%seg],b[i]))
    if not closed: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return add(bm,mat,parent,bevel)
def sweep(points,radius,mat,seg=20,parent=None,caps=True,squash=1.):
    """A tube along points; radius is a number or a function of 0..1."""
    pts=[V(p) for p in points]; L=[0.]
    for a,b in zip(pts,pts[1:]): L.append(L[-1]+(b-a).length)
    bm=bmesh.new(); rings=[]; _,u,_=basis(pts[1]-pts[0])
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); u=(u-d*u.dot(d)).normalized(); w=d.cross(u); r=radius(L[i]/L[-1]) if callable(radius) else radius
        rings.append([bm.verts.new(p+u*math.cos(2*pi*k/seg)*r*squash+w*math.sin(2*pi*k/seg)*r) for k in range(seg)])
    for a,b in zip(rings,rings[1:]):
        for k in range(seg): bm.faces.new((a[k],a[(k+1)%seg],b[(k+1)%seg],b[k]))
    if caps: bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return add(bm,mat,parent)
def curve(ctrl,n=14):
    """Catmull-Rom through control points, for cables and thin pipes."""
    P=[V(c) for c in ctrl]; P=[P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; o=[]
    for a,b,c,d in zip(P,P[1:],P[2:],P[3:]):
        for i in range(n):
            t=i/n; o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[P[-2]]
def elbowed(ctrl,r,n=8):
    """Straight runs joined by tight bends of radius r."""
    P=[V(c) for c in ctrl]; o=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        i=b+(a-b).normalized()*r; j=b+(c-b).normalized()*r
        for k in range(n+1): t=k/n; o.append(i*(1-t)**2+b*2*t*(1-t)+j*t*t)
    return o+[P[-1]]
def box(c,s,mat,rot=None,bevel=.012,parent=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bm.transform(Matrix.Diagonal((*s,1)))
    if rot: bm.transform(rot.to_4x4())
    bm.transform(Matrix.Translation(c)); return add(bm,mat,parent,bevel)
def beam(a,b,w,h,mat,parent=None,bevel=.008,channel=False):
    a,b=V(a),V(b); d=b-a; R=d.to_track_quat("Y","Z").to_matrix(); m=(a+b)/2
    if not channel: return box(m,(w,d.length,h),mat,R,bevel,parent)
    t=h*.24                                                     # I-section
    box(m+R@V((0,0,h/2-t/2)),(w,d.length,t),mat,R,.005,parent); box(m-R@V((0,0,h/2-t/2)),(w,d.length,t),mat,R,.005,parent); return box(m,(w*.34,d.length,h-t),mat,R,.003,parent)
def bolts(at,axis,r,n,mat="steel",size=.02,h=.022,phase=0.,parent=None,arc=2*pi):
    d,u,v=basis(axis)
    for i in range(n):
        t=arc*(i+phase)/n; p=V(at)+(u*math.cos(t)+v*math.sin(t))*r
        lathe([(-.01,size*1.25),(.003,size*1.25)],"dark",p,axis,12,parent); lathe([(0,size),(h*.7,size),(h,size*.7)],mat,p,axis,6,parent)
def bolt(p,axis,mat="steel",size=.018,h=.022,parent=None): bolts(p,axis,0,1,mat,size,h,parent=parent)
def flange(y,r,w,mat,at,axis,n,parent=None,bmat="steel",inset=.035):
    lathe([(y,r),(y+w,r)],mat,at,axis,64,parent,bevel=.009); d=V(axis).normalized()
    bolts(V(at)+d*(y+w),axis,r-inset,n,bmat,parent=parent,phase=.5); bolts(V(at)+d*y,-d,r-inset,n,bmat,parent=parent,phase=.5)
def gear(x,r,teeth,w,at,mat,parent,spokes=5,hub=.05):
    bm=bmesh.new(); o=[]; k=teeth*4; h=.15*r+.012
    for i in range(k):
        a=2*pi*i/k; rr=r if i%4 in(1,2) else r-h; a+=(-.12 if i%4==1 else .12 if i%4==2 else 0)*2*pi/k*2; o.append((math.cos(a)*rr,math.sin(a)*rr))
    ri=r-h-.045; f=[]
    for s in (-1,1): f.append(([bm.verts.new((x+s*w/2,c,z)) for c,z in o],[bm.verts.new((x+s*w/2,ri*math.cos(2*pi*i/k),ri*math.sin(2*pi*i/k))) for i in range(k)]))
    for i in range(k):
        j=(i+1)%k
        for oo,ii in f: bm.faces.new((oo[i],oo[j],ii[j],ii[i]))
        bm.faces.new((f[0][0][i],f[0][0][j],f[1][0][j],f[1][0][i])); bm.faces.new((f[0][1][i],f[0][1][j],f[1][1][j],f[1][1][i]))
    bm.transform(Matrix.Translation(at)); add(bm,mat,parent,.004)
    for i in range(spokes):
        a=2*pi*i/spokes; beam(V(at)+V((x,0,0)),V(at)+V((x,math.cos(a)*(ri+.01),math.sin(a)*(ri+.01))),.045 if r>.15 else .03,w*.6,mat,parent,.005)
    lathe([(x-w*.9,hub),(x+w*.9,hub)],mat,at,(1,0,0),24,parent,bevel=.006); lathe([(x,hub*.5),(x+w*1.5,hub*.5)],"brass",at,(1,0,0),16,parent,bevel=.004)

# ------------------------------------------------------------------------------------------------- the machine
# Two inlets at the back feed a riveted drum; a broad cast spout at the front pours over the shore.
YD,ZD,RD=.12,.38,.43
lat,fwd,up=(1,0,0),(0,1,0),(0,0,1)
def loft(rings,mat,closed=False,bevel=0.):
    bm=bmesh.new(); vs=[[bm.verts.new(p) for p in r] for r in rings]; n=len(vs[0])
    for p,q in list(zip(vs,vs[1:]))+([(vs[-1],vs[0])] if closed else []):
        for i in range(n): bm.faces.new((p[i],p[(i+1)%n],q[(i+1)%n],q[i]))
    if not closed: bm.faces.new(vs[0][::-1]); bm.faces.new(vs[-1])
    return add(bm,mat,None,bevel)
# inlets, matching the vanilla pipe
part("inlet")
for x in (-.5,.5):
    a_=P(x,-.5,0)
    lathe([(0,.33),(.055,.33),(.055,.25),(0,.25)],"pipe",a_,fwd,closed=True,bevel=.012); lathe([(.01,.255),(.03,.255)],"void",a_,fwd)
    lathe([(.04,.262),((.5+YD)*FF,.262)],"pipe",a_,fwd); bolts(a_+V((0,.055,0)),fwd,.297,12,"dark",.018,.02)
part("drum")
for x in (-.5,.5):
    c_=P(x,-.17,0); lathe([(-.035,.315),(.03,.315)],"steel",c_,fwd,bevel=.014); bolts(c_+V((0,-.035,0)),(0,-1,0),.287,10,"dark",.019,.018)
    loft([[P(x,-.13,0)+V((math.cos(t)*.30,0,math.sin(t)*.30)) for t in [2*pi*i/40 for i in range(40)]],[P(x,YD-.02,.12)+V((math.cos(t)*.36,0,math.sin(t)*.36)) for t in [2*pi*i/40 for i in range(40)]]],"drum")
H=.80*LF; c0=P(0,YD,ZD)
lathe([(-H-.15,.03),(-H-.145,.15),(-H-.115,.27),(-H-.06,.365),(-H,RD-.02),(H,RD-.02),(H+.06,.365),(H+.115,.27),(H+.145,.15),(H+.15,.03)],"drum",c0,lat,72)
for x in (-.79,-.27,.27,.79):
    w=.045; lathe([(-w,RD+.012),(w,RD+.012)],"steel" if abs(x)>.5 else "drum",c0+V((x*LF,0,0)),lat,72,bevel=.012)
    for i in range(18):
        t=2*pi*(i+.5)/18; bolt(c0+V((x*LF,math.cos(t)*(RD+.012),math.sin(t)*(RD+.012))),(0,math.cos(t),math.sin(t)),"steel",.021,.017)
for s_ in (-1,1):                   # manholes in the domed ends
    e_=c0+V((s_*(H+.12),0,0)); lathe([(-.02,.20),(.035,.20)],"steel",e_,(s_,0,0),36,bevel=.012); bolts(e_+V((s_*.035,0,0)),(s_,0,0),.165,8,"dark",.022,.02); lathe([(.03,.09),(.07,.075)],"dark",e_,(s_,0,0),20,bevel=.012)
# spout
part("spout")
ST=[(.24,.40,.52,.235),(.42,.45,.535,.235),(.57,.455,.555,.23),(.71,.41,.585,.22),(.83,.325,.62,.21),(.92,.22,.65,.205)]
def station(t):
    i=min(int(t*(len(ST)-1)),len(ST)-2); u=t*(len(ST)-1)-i; g=[ST[max(i-1,0)],ST[i],ST[i+1],ST[min(i+2,len(ST)-1)]]
    return [.5*((2*q)+(r_-p)*u+(2*p-5*q+4*r_-s_)*u*u+(3*q-p-3*r_+s_)*u**3) for p,q,r_,s_ in zip(*g)]
def section(t,grow=0.,out=0.,n=56):
    y,z,hw,hh=station(t); y1,z1,*_=station(min(t+.02,1)); y0,z0,*_=station(max(t-.02,0)); d=(P(0,y1,z1)-P(0,y0,z0)).normalized(); nrm=V((1,0,0)).cross(d); c=P(0,y,z)+d*out; o=[]
    for i in range(n):
        a=2*pi*i/n; q=lambda v:math.copysign(abs(v)**.5,v); o.append(c+V(((hw*LF+grow)*q(math.cos(a)),0,0))+nrm*((hh+grow)*q(math.sin(a))))
    return o
K=22
loft([section(i/K) for i in range(K+1)]+[section(1,.035,.0),section(1,.05,.03),section(1,.05,.075),section(1,.03,.095),section(1,-.02,.09)]+[section(1-i/K*.5,-.045) for i in range(12)],"paint",closed=False)
loft([section(.55,-.06),section(.60,-.06)],"void")
loft([section(.10,.045),section(.17,.045)],"steel",bevel=.01)
for i in range(9):                  # bolts and ribs across the top and sides of the spout
    a=pi*(.04+.92*i/8); q=lambda v:math.copysign(abs(v)**.5,v); y,z,hw,hh=station(.17); d=(P(0,*station(.19)[:2])-P(0,*station(.15)[:2])).normalized(); nrm=V((1,0,0)).cross(d); bolt(P(0,y,z)+V(((hw*LF+.02)*q(math.cos(a)),0,0))+nrm*((hh+.02)*q(math.sin(a))),d,"dark",.02,.022)
for x in (-.62,-.21,.21,.62):
    pts=[]
    for i in range(12):
        t=.2+.78*i/11; y,z,hw,hh=station(t); d=(P(0,*station(min(t+.02,1))[:2])-P(0,*station(t-.02)[:2])).normalized(); nrm=V((1,0,0)).cross(d); pts.append(P(0,y,z)+V((x*hw*LF,0,0))+nrm*(hh+.005))
    sweep(pts,.026,"paint",10)
# motor on top, geared down to a wheel that sits in the drum
part("motor")
mc=P(-.80,YD-.03,ZD+RD+.15); mx=(1,0,0); L_=.40+.12*(LF-1)
lathe([(.0,.165),(.03,.175),(.09,.175),(.10,.15),(L_,.15),(L_+.01,.175),(L_+.07,.175),(L_+.09,.12)],"dark",mc,mx,40,bevel=.008); lathe([(-.012,.13),(.01,.13)],"void",mc,mx,30)
for i in range(14):
    a=2*pi*i/14; box(mc+V((.10+(L_-.10)/2,.165*math.cos(a),.165*math.sin(a))),(L_-.11,.05,.024),"dark",Matrix.Rotation(a,3,"X"),.005)
box(mc+V((L_*.55,0,-.17)),(L_*.8,.30,.12),"steel",bevel=.015); box(mc+V((L_*.5,-.02,.185)),(.17,.17,.07),"steel",bevel=.016)
fan=holder(mc+V((-.02,0,0)))
for i in range(5): a=2*pi*i/5; box((0,.075*math.cos(a),.075*math.sin(a)),(.014,.11,.055),"steel",(Matrix.Rotation(a,3,"X")@Matrix.Rotation(.6,3,"Y")),.004,fan)
for i in range(2): a=pi*i/2+.5; beam(mc+V((-.03,-.14*math.cos(a),-.14*math.sin(a))),mc+V((-.03,.14*math.cos(a),.14*math.sin(a))),.02,.018,"steel",bevel=.004)
lathe([(L_+.05,.045),(.80*LF+.02,.045)],"steel",mc,mx,16)
gc=P(0,YD-.03,ZD+RD+.02)
for s_ in (-1,1): box(gc+V((s_*.115,0,.02)),(.05,.30,.22),"steel",bevel=.018)
gears=holder(gc); gear(0,.27,14,.10,(0,0,0),"dark",gears,4,.08); pin=holder(gc+V((0,0,0)))
# sight glass, flush with the drum so it shows from every side
part("drum")
wx,wl,wa=.50*LF,.135*LF,math.radians(27)
def curved(x0,x1,a0,a1,r0,r1,mat,parent=None,bevel=0.,n=14):
    bm=bmesh.new(); g=[[bm.verts.new(c0+V((x,math.sin(a0+(a1-a0)*i/n)*r,math.cos(a0+(a1-a0)*i/n)*r))) for i in range(n+1)] for x in (x0,x1) for r in (r0,r1)]
    for i in range(n):
        for p,q in ((0,1),(1,3),(3,2),(2,0)): bm.faces.new((g[p][i],g[p][i+1],g[q][i+1],g[q][i]))
    for i in (0,n): bm.faces.new((g[0][i],g[1][i],g[3][i],g[2][i]))
    return add(bm,mat,parent,bevel)
curved(wx-wl-.075,wx+wl+.075,-wa-.17,wa+.17,RD-.03,RD+.035,"steel",bevel=.012); curved(wx-wl-.018,wx+wl+.018,-wa-.045,wa+.045,RD+.02,RD+.0375,"void")
curved(wx-wl,wx+wl,-wa,wa,RD+.02,RD+.0395,"glass")
for x in (wx-wl-.047,wx+wl+.047):
    for a in (-wa-.02,0,wa+.02): bolt(c0+V((x,math.sin(a)*(RD+.035),math.cos(a)*(RD+.035))),(0,math.sin(a),math.cos(a)),"steel",.019,.016)
# ribbed hoses from drum to spout, a family trait of the vanilla pumps
part("hose")
for x,k in ((.76,1.),(-.76,1.)):
    pt=curve([P(x,YD-.14,ZD+.30),P(x,YD-.06,ZD+.56),P(x*.97,YD+.20,ZD+.60),P(x*.90,YD+.40,ZD+.36),P(x*.82,YD+.50,ZD+.16)],12)
    sweep(pt,lambda s:.100+.019*math.cos(2*pi*s*11),"copper",26); lathe([(-.03,.125),(.05,.125)],"dark",pt[0],V(pt[2])-V(pt[0]),24,bevel=.012); lathe([(-.05,.125),(.03,.125)],"dark",pt[-1],V(pt[-1])-V(pt[-3]),24,bevel=.012)
# cradle and legs
part("frame")
for x in (-.60,.60):
    box(P(x,YD,-.10)+V((0,0,-.03)),(.13,.66,.20),"frame",bevel=.012); beam(P(x,-.34,-.25),P(x,.70,-.25),.13,.09,"frame",channel=True)
for x in (-.93,.93):
    beam(P(x*.92,YD+.05,.05),P(x*.98,.74,-.18),.10,.085,"frame",channel=True); beam(P(x*.98,.70,-.12),P(x*1.03,.80,-.62),.095,.095,"frame",channel=True); box(P(x*.97,.70,-.13),(.15,.15,.14),"frame",bevel=.014); bolt(P(x*.97,.70,-.06),up,"steel",.028,.025)
    beam(P(x*.80,-.16,-.30),P(x*.76,YD-.04,.10),.10,.10,"frame",channel=True); box(P(x*.80,-.17,-.28),(.22,.22,.045),"frame",bevel=.01); bolt(P(x*.80+.05*(1 if x>0 else -1),-.20,-.26),up,"steel",.028,.03)
beam(P(-.93,.68,-.16),P(.93,.68,-.16),.07,.07,"frame",channel=True)
# loose plumbing and wiring
part("trim")
sweep(elbowed([P(.05,-.32,-.22),P(.05,-.32,.05),P(-.25,-.32,.05),P(-.25,-.10,.05)],.07),.036,"steel",12)
sweep(curve([mc+V((L_*.5,.06,.20)),mc+V((L_*.5+.04,.20,.12)),P(-.42,YD+.20,ZD+.44),P(-.34,YD+.33,ZD+.20)]),.021,"black",10)
sweep(curve([mc+V((L_*.5-.05,.06,.20)),mc+V((L_*.5-.03,.23,.10)),P(-.50,YD+.24,ZD+.40),P(-.42,YD+.35,ZD+.18)]),.019,"black",10)

# ------------------------------------------------------------------------------------------------- camera, light
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
T=5; cam.type="ORTHO"; cam.sensor_fit="HORIZONTAL"; cam.ortho_scale=T; cam.clip_end=100; r=sc.render
if A.pitch is None: co.rotation_euler=(pi/4,0,0); co.location=(0,-20,20); r.pixel_aspect_x=1
else: q=math.radians(A.pitch); co.rotation_euler=(pi/2-q,0,0); co.location=V((0,-math.cos(q),math.sin(q)))*28+V((0,0,.2))
r.engine="CYCLES"; r.resolution_x=r.resolution_y=T*A.px; r.film_transparent=True; r.image_settings.color_mode="RGBA"; r.image_settings.color_depth="16"
r.threads_mode="FIXED"; r.threads=A.threads; r.use_persistent_data=True; r.filter_size=1.1
c=sc.cycles; c.samples=A.samples; c.use_denoising=True; c.max_bounces=5; c.transparent_max_bounces=6; c.use_adaptive_sampling=True; c.adaptive_threshold=.02
sc.view_settings.view_transform="Standard"
def sun(d,e,ang,col=(1,1,1)):
    l=bpy.data.lights.new("s","SUN"); l.energy=e; l.angle=math.radians(ang); l.color=col; o=bpy.data.objects.new("s",l); sc.collection.objects.link(o); o.rotation_euler=V(d).to_track_quat("-Z","Y").to_euler(); return o
key=sun((.55,-.02,-1.),5.2,9,(1,.93,.80)); rim=sun((-1.,.55,-.6),.8,25,(1.,.74,.5)); cast=sun((1.,.12,-1.),4,5); cast.hide_render=True
# studio: dark warm room with a big softbox up left and a rusty glow from below, so metal has something to reflect
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear()
def N(k,**kw):
    x=nt.nodes.new(k)
    for a,b in kw.items(): setattr(x,a,b)
    return x
tc=N("ShaderNodeTexCoord"); acc=None
def lobe(direction,a,b,col,strength):
    global acc
    d=N("ShaderNodeVectorMath",operation="DOT_PRODUCT"); nt.links.new(tc.outputs["Generated"],d.inputs[0]); d.inputs[1].default_value=V(direction).normalized()
    m=N("ShaderNodeMapRange",interpolation_type="SMOOTHSTEP"); nt.links.new(d.outputs["Value"],m.inputs[0]); m.inputs[1].default_value=a; m.inputs[2].default_value=b; m.inputs[4].default_value=strength
    e=N("ShaderNodeBackground"); e.inputs[0].default_value=(*col,1); nt.links.new(m.outputs[0],e.inputs[1])
    if acc: s=N("ShaderNodeAddShader"); nt.links.new(acc,s.inputs[0]); nt.links.new(e.outputs[0],s.inputs[1]); acc=s.outputs[0]
    else: acc=e.outputs[0]
lobe((0,0,1),-1.,1.,(.54,.51,.50),.30); lobe((-.55,-.35,.85),.80,.93,(1,.95,.84),2.8); lobe((.75,.5,.55),.86,.97,(.75,.82,1.),.7); lobe((.5,-.8,-.25),.55,.95,(1,.55,.28),.5); lobe((-.9,.2,-.1),.7,.97,(1,.55,.25),.55)
wo=N("ShaderNodeOutputWorld"); nt.links.new(acc,wo.inputs[0]); black=N("ShaderNodeBackground"); black.inputs[1].default_value=0; amb=N("ShaderNodeBackground"); amb.inputs[1].default_value=1.
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.30)); plane=bpy.context.object; plane.is_shadow_catcher=True
meshes=[o for o in bpy.data.objects if o.type=="MESH" and o is not plane]; moving={o for o in meshes if o.parent in (fan,gears,pin)}
def simple(name,kind):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); a=n.new("ShaderNodeOutputMaterial"); b=n.new(kind); m.node_tree.links.new(b.outputs[0],a.inputs[0]); return m
hold=simple("hold","ShaderNodeHoldout"); glow=plain("glow","#8c8c8c",.12)
def border(l,t,rr,b): r.use_border=True; r.border_min_x=.5+l/T; r.border_max_x=.5+rr/T; r.border_min_y=.5-b/T; r.border_max_y=.5-t/T
ANG={"north":0,"west":90,"south":180,"east":270}
def pose(f):
    q=2*pi*f/NF; 
    gears.rotation_euler=(-q/2,0,0); fan.rotation_euler=(q,0,0)
for o in meshes:
    o["m"]=o.data.materials[0].name
hidden=set(A.hide.split(","))
RX=lambda a:Matrix.Rotation(math.radians(a),4,"X"); RY=lambda a:Matrix.Rotation(math.radians(a),4,"Y"); RZ=lambda a:Matrix.Rotation(math.radians(a),4,"Z")
def scatter(W):
    for o in list(bpy.data.objects):
        if o.get("g") in W and o.parent is root: c_,t_,R_=W[o["g"]]; o.matrix_basis=Matrix.Translation(V(c_)+V(t_))@R_@Matrix.Translation(-V(c_))@o.matrix_basis
if A.wreck:
    hidden|={"trim"}
    scatter({"inlet":((0,-.4,0),(.02,-.02,-.05),RZ(3)),"drum":((0,.17,.38),(.05,-.02,-.22),RZ(7)@RY(-5)@RX(24)),"spout":((0,.8,.4),(.34,.16,-.36),RZ(-24)@RX(22)@RY(12)),"motor":((-.55,.1,.96),(-.30,-.34,-.78),RZ(34)@RY(16)),"hose":((0,.3,.8),(-.10,.06,-.30),RZ(12)@RX(-14)),"frame":((0,.2,-.2),(0,0,-.03),RZ(-3))})
if A.icon:
    hidden|={"trim"}
for d_ in A.dirs.split(","):
    root.rotation_euler=(0,0,math.radians(A.angle if A.angle is not None else ANG[d_])); bpy.context.view_layer.update()
    for ps in A.passes.split(","):
        shadow=ps in("shadow","contact"); plane.hide_render=not shadow; r.use_border=False
        key.hide_render=rim.hide_render=shadow; cast.hide_render=ps!="shadow"
        nt.links.new({"shadow":black.outputs[0],"contact":amb.outputs[0]}.get(ps,acc),wo.inputs[0])
        for o in meshes:
            o.visible_camera=not shadow; o.hide_render=(ps=="body" and o in moving) or o["g"] in hidden
            o.data.materials[0]=bpy.data.materials[o["m"]] if ps!="glass" else (glow if o["m"]=="glass" else hold)
        if ps=="moving":            # only the part of the frame where something turns
            Q=[]
            for o in moving:
                for k in o.bound_box: q=o.matrix_world@V(k); Q.append((q.x,-(q.y+q.z)/RT))
            b=(min(p[0] for p in Q)-.05,min(p[1] for p in Q)-.06,max(p[0] for p in Q)+.05,max(p[1] for p in Q)+.06); border(*b); open(os.path.join(A.out,f"{d_}-moving.txt"),"w").write(" ".join(f"{v:.4f}" for v in b))
        elif A.border and not shadow: border(*[float(v) for v in A.border.split(",")])
        fs=[0] if ps!="moving" else (range(NF) if A.frames=="all" else [int(v) for v in A.frames.split(",")])
        for f in fs:
            pose(f); r.filepath=os.path.join(A.out,f"{d_}-{ps}-{f:02d}.png"); bpy.ops.render.render(write_still=True)
