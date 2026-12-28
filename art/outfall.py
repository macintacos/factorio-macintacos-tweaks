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
SIZE = 1.22            # everything but the pipe end is this much larger than drawn below
NF = 32; V = Vector; pi = math.pi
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
        xyz=g.n("ShaderNodeSeparateXYZ"); g.link(geo.outputs["Position"],xyz.inputs[0]); f=g.step(xyz.outputs[2],-.50,-.27)
        tr=g.n("ShaderNodeBsdfTransparent"); ms=g.n("ShaderNodeMixShader"); g.link(f,ms.inputs[0]); g.link(tr.outputs[0],ms.inputs[1]); g.link(sh,ms.inputs[2]); sh=ms.outputs[0]
    g.link(sh,out.inputs[0]); return g.m
def plain(name,c,rough=.5,metallic=0.):
    g=Graph(name); o=g.n("ShaderNodeOutputMaterial"); p=g.n("ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value=lin(c); p.inputs["Roughness"].default_value=rough; p.inputs["Metallic"].default_value=metallic
    g.link(p.outputs[0],o.inputs[0]); return g.m
M=dict(
  pipe  =metal("pipe","#a9a68c","#86836b",edge="#d8cfae",rust="#7a4315",rough=.34,rust_amt=.75,metallic=.85,edge_amt=.6),
  steel =metal("steel","#827c7d","#5b5557",edge="#c3b5a6",rust="#5c2f18",rough=.34,rust_amt=.45),
  dark  =metal("dark","#575256","#3a3538",edge="#a5978a",rust="#4e2815",rough=.38,rust_amt=.5),
  frame =metal("frame","#7c6b62","#544842",edge="#bba894",rust="#7a3b18",rough=.42,rust_amt=.95,wet=True),
  cast  =metal("cast","#6d625a","#4b423d",paint="#47807b",paint2="#2f5f60",edge="#d3c5a6",rough=.36,chips=1.15,rust_amt=.55,edge_amt=1.,scale=5.5),
  copper=metal("copper","#c98a68","#a4623f",edge="#ffd3a8",rust="#5b2a14",rough=.30,rust_amt=.25,grime=1.,scale=7),
  brass =metal("brass","#b99b56","#8c7138",edge="#f0dca0",rust="#5b3d16",rough=.30,rust_amt=.35),
  red   =metal("red","#6d625a","#4b423d",paint="#a5341d",paint2="#7c2415",edge="#d6b7a0",chips=.5,rust_amt=.3,scale=9),
  black =plain("black","#17130f",.45), yellow=plain("yellow","#b58a14",.45), void=plain("void","#050404",.9),
  white =plain("white","#d9d2bd",.4), glass=plain("glass","#0b0f10",.08),
)
# ------------------------------------------------------------------------------------------------- geometry
root=bpy.data.objects.new("root",None); sc.collection.objects.link(root); root.scale=(SIZE,)*3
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
CY,CZ=.03,.22                       # shaft
OZ=CZ+.265                          # discharge axis
# inlet: matches the vanilla pipe, then a cast suction chest
lathe([(-.50,.335),(-.445,.335),(-.445,.25),(-.50,.25)],"pipe",bevel=.01,closed=True); lathe([(-.49,.255),(-.47,.255)],"void"); lathe([(-.46,.27),(-.20,.27)],"pipe")
bolts((0,-.445,0),(0,1,0),.302,18,"steel",.013,.016)
lathe([(-.30,.31),(-.25,.31)],"steel",bevel=.01); bolts((0,-.30,0),(0,-1,0),.288,16,"steel",.013,.014)
part("volute")
box((0,-.10,-.02),(.46,.34,.30),"cast",bevel=.06); box((0,-.10,-.15),(.54,.40,.05),"dark",bevel=.012)
part("volute")
# volute: a tube that widens as it winds round and leaves forwards from the top
t0,t1=math.radians(425),math.radians(90); pts=[]; n=72
for i in range(n+1):
    f=i/n; a=t0+(t1-t0)*f; rho=.165+.10*f; pts.append((0,CY+rho*math.cos(a),CZ+rho*math.sin(a)))
nv=len(pts); pts+=[(0,CY+.28*k/6,OZ) for k in range(1,7)]
Lv=[0.]
for a,b in zip(pts,pts[1:]): Lv.append(Lv[-1]+(V(b)-V(a)).length)
sweep(pts,lambda s:.075+.115*min(1,s*1.12)**.9,"cast",36)
for x in (-1,1):                    # cheek plates, ribs, hub
    lathe([(.10,.265),(.165,.255),(.185,.225)],"cast",(0,CY,CZ),(x,0,0),64,bevel=.01); bolts((x*.176,CY,CZ),(x,0,0),.236,10,"steel",.017,.018)
    for i in range(7):
        a=2*pi*(i+.3)/7; beam((x*.186,CY+.09*math.cos(a),CZ+.09*math.sin(a)),(x*.186,CY+.205*math.cos(a),CZ+.205*math.sin(a)),.022,.03,"cast",bevel=.006)
    lathe([(.17,.105),(.225,.098),(.24,.08)],"steel",(0,CY,CZ),(x,0,0),32,bevel=.008)
for a in (200,250,305):             # split-line lugs on the casing
    q=math.radians(a); f=(t0-q)/(t0-t1); r=.165+.1*f+.075+.115*f; box((0,CY+math.cos(q)*r,CZ+math.sin(q)*r),(.09,.05,.05),"cast",Matrix.Rotation(q,3,"X"),.01)
part("motor")
# electric motor on the left
mx=(-1,0,0); mc=(0,CY,CZ)
lathe([(.235,.19),(.275,.19)],"steel",mc,mx,48,bevel=.008); bolts((-.275,CY,CZ),mx,.17,8,"steel",.014,.016)
lathe([(.27,.15),(.40,.15)],"dark",mc,mx,48)
for i in range(22):
    a=2*pi*i/22; box((-.34,CY+.168*math.cos(a),CZ+.168*math.sin(a)),(.12,.05,.018),"steel",Matrix.Rotation(a,3,"X"),.003)
lathe([(.395,.192),(.42,.196),(.495,.19),(.515,.172),(.515,.155),(.42,.16)],"steel",mc,mx,56,closed=True)
lathe([(.41,.15),(.43,.15)],"void",mc,mx,40)
fan=holder((-.47,CY,CZ))
for i in range(6):
    a=2*pi*i/6; box((0,.082*math.cos(a),.082*math.sin(a)),(.012,.12,.062),"brass",(Matrix.Rotation(a,3,"X")@Matrix.Rotation(.6,3,"Y")),.003,fan)
lathe([(-.02,.036),(.025,.03)],"steel",(0,0,0),mx,20,fan,bevel=.005)
for i in range(3):                  # fan guard
    a=pi*i/3; beam((-.515,CY-.16*math.cos(a),CZ-.16*math.sin(a)),(-.515,CY+.16*math.cos(a),CZ+.16*math.sin(a)),.016,.014,"steel",bevel=.003)
for r in (.095,): sweep([(-.517,CY+r*math.cos(2*pi*i/40),CZ+r*math.sin(2*pi*i/40)) for i in range(41)],.008,"steel",6)
box((-.34,CY,CZ-.21),(.14,.26,.10),"dark",bevel=.012)
box((-.34,CY-.02,CZ+.215),(.15,.16,.085),"steel",bevel=.014); box((-.34,CY-.02,CZ+.265),(.17,.18,.018),"dark",bevel=.006)   # terminal box
for sx in (-1,1):
    for sy in (-1,1): bolt((-.34+.065*sx,CY-.02+.07*sy,CZ+.273),(0,0,1),"brass",.012,.012)
sweep([(-.385,CY+.05*math.cos(t),CZ+.205+.05*math.sin(t)) for t in [pi*i/10 for i in range(11)]],.013,"steel",10)
part("gear")
# reduction gears on the right
box((.27,CY+.06,CZ-.17),(.10,.40,.20),"dark",bevel=.014)
gears=holder((0,CY,CZ)); gear(.315,.215,16,.055,(0,0,0),"dark",gears,4,.06)
pin=holder((0,CY+.235,CZ-.155)); gear(.315,.088,8,.055,(0,0,0),"steel",pin,4,.03)
sweep([(.315,CY+.245*math.cos(a),CZ+.245*math.sin(a)) for a in [math.radians(75+i*5) for i in range(26)]],.013,"steel",8)  # guard rail
for a in (78,197): beam((.24,CY+.245*math.cos(math.radians(a)),CZ+.245*math.sin(math.radians(a))),(.325,CY+.245*math.cos(math.radians(a)),CZ+.245*math.sin(math.radians(a))),.02,.02,"steel")
part("discharge")
# discharge: flange, caged sight glass, flange
o=(0,0,OZ); Y=(0,1,0)
flange(.30,.250,.048,"steel",o,Y,9)
lathe([(.34,.212),(.40,.212)],"dark",o,Y,48,bevel=.006); lathe([(.56,.212),(.615,.212)],"dark",o,Y,48,bevel=.006)
lathe([(.39,.150),(.57,.150)],"void",o,Y,40); lathe([(.39,.186),(.57,.186)],"glass",o,Y,64)
for c,w in ((-30,20),(30,20),(-100,56),(100,56),(180,120)):     # bars between the windows, angles from straight up
    a0,a1=math.radians(c-w/2),math.radians(c+w/2); k=max(3,int(w/6)); bm=bmesh.new(); g=[]
    for y in (.385,.575):
        for r in (.188,.212): g.append([bm.verts.new((math.sin(a0+(a1-a0)*i/k)*r,y,OZ+math.cos(a0+(a1-a0)*i/k)*r)) for i in range(k+1)])
    for i in range(k):
        for p,q in ((0,1),(1,3),(3,2),(2,0)): bm.faces.new((g[p][i],g[p][i+1],g[q][i+1],g[q][i]))
    for i in (0,k): bm.faces.new((g[0][i],g[1][i],g[3][i],g[2][i]))
    add(bm,"steel",None,.004)
    if w<100:
        for y in (.41,.55):
            m=math.radians(c); bolt((math.sin(m)*.211,y,OZ+math.cos(m)*.211),(math.sin(m),0,math.cos(m)),"brass",.011,.01)
flange(.61,.250,.048,"steel",o,Y,9)
part("nozzle")
# copper bellows elbow
B=math.radians(44); Rb=.28; ys=.655; pe=[]
for i in range(121):
    a=B*i/120; pe.append((0,ys+Rb*math.sin(a),OZ-Rb*(1-math.cos(a))))
sweep(pe,lambda s:.188+(.024 if A.icon else .021)*math.cos(2*pi*s*(4 if A.icon else 6)+pi),"copper",56)
e=V(pe[-1]); d=V((0,math.cos(B),-math.sin(B)))
# cast nozzle
lathe([(-.02,.232),(.035,.232)],"steel",e,d,56,bevel=.009); bolts(e+d*.035,d,.207,9,"steel",.018,.018); bolts(e-d*.02,-d,.207,9,"steel",.018,.018)
lathe([(.03,.195),(.08,.20),(.14,.222),(.20,.252),(.205,.272),(.255,.278),(.265,.262),(.265,.222),(.20,.205),(.10,.175),(.03,.17)],"cast",e,d,72,closed=True)
lathe([(.03,.172),(.05,.172)],"void",e,d,40); lathe([(.045,.171),(.11,.176),(.17,.193)],"void",e,d,48,closed=True)
for i in range(7):
    a=2*pi*(i+.5)/7; _,u,v=basis(d); q=u*math.cos(a)+v*math.sin(a); beam(e+d*.05+q*.20,e+d*.205+q*.258,.028,.045,"cast",bevel=.008)
part("skid")
# skid, saddle and legs
for s in (-1,1):
    x=.275*s
    beam((x,-.36,-.155),(x,.88,-.155),.09,.09,"frame",channel=True)
    box((x*1.12,-.33,-.185),(.17,.15,.03),"frame",bevel=.006); bolt((x*1.32,-.33,-.17),(0,0,1),"brass",.02,.03); bolt((x*.88,-.33,-.17),(0,0,1),"brass",.02,.03)
    beam((x*.95,.635,-.12),(.20*s,.635,OZ-.12),.06,.07,"frame"); beam((x,.38,-.12),(.215*s,.61,OZ-.20),.04,.045,"frame")
    beam((x,.82,-.12),(x*1.2,.86,-.45),.07,.07,"frame"); beam((x*1.03,.80,-.12),(x*1.03,.55,-.40),.04,.045,"frame"); beam((x,.52,-.13),(x*1.12,.52,-.45),.06,.06,"frame")
    for y in (.15,.45,.74): bolt((x+.044*s,y,-.155),(s,0,0),"steel",.014,.014)
for y in (.40,.635,.84): beam((-.30,y,-.155),(.30,y,-.155),.06,.06,"frame")
sweep([(.252*math.sin(a),.635,OZ+.252*math.cos(a)) for a in [math.radians(-125+i*10) for i in range(26)]],.019,"dark",8)
part("skid")
lathe([(.27,.02),(.275,.07),(.295,.11),(.33,.128),(.54,.128),(.575,.11),(.595,.07),(.60,.02)],"copper",(0,0,.035),(0,1,0),40)
for y in (.345,.525): lathe([(y-.02,.138),(y+.02,.138)],"steel",(0,0,.035),(0,1,0),40,bevel=.005); box((0,y,-.085),(.20,.035,.07),"frame",bevel=.006)
for s in (-1,1): bolts((.139*s,.525,.035),(s,0,0),.0,1,"brass",.013,.014)
sweep(elbowed([(.05,.40,.14),(.05,.40,.24),(.05,.50,.24),(.05,.50,OZ-.17)],.04),.02,"brass",12); sweep(elbowed([(-.10,.40,.09),(-.21,.40,.09),(-.21,.24,.02),(-.21,.20,-.10)],.05),.017,"steel",12); sweep(elbowed([(.10,.52,.09),(.225,.52,.09),(.225,.38,.09),(.225,.30,-.02)],.05),.017,"steel",12)
part("trim")
# plumbing, wiring, gauge
sweep(elbowed([(.10,CY-.16,CZ+.33),(.10,CY-.16,CZ+.44),(.10,CY-.30,CZ+.44),(.10,CY-.30,.02)],.05),.025,"copper",12)
sweep(elbowed([(.19,CY+.14,CZ+.13),(.275,CY+.14,CZ+.13),(.28,.34,OZ-.05),(.28,.68,OZ-.05),(.215,.80,OZ-.07)],.05),.024,"copper",12)
for y in (.42,.56): box((.265,y,OZ-.05),(.055,.03,.055),"steel",bevel=.006)
part("wires")
sweep(curve([(-.36,CY-.10,CZ+.21),(-.34,CY-.20,CZ+.20),(-.26,CY-.28,CZ+.02),(-.24,CY-.30,-.10),(-.28,CY-.18,-.12)]),.0165,"black",10)
sweep(curve([(-.39,CY-.10,CZ+.21),(-.40,CY-.23,CZ+.17),(-.33,CY-.31,CZ-.02),(-.29,CY-.31,-.12)]),.0145,"black",10)
sweep(curve([(-.33,CY+.02,CZ+.22),(-.24,CY+.04,CZ+.36),(-.12,CY-.02,CZ+.42),(-.04,CY-.05,CZ+.45)]),.017,"yellow",10)
lathe([(0,.022),(.09,.022)],"brass",(-.02,CY-.06,CZ+.42),(0,0,1),14); lathe([(.085,.072),(.12,.072)],"brass",(-.02,CY-.06,CZ+.42),(0,-.25,1),28,bevel=.006); lathe([(.12,.058),(.1225,.058)],"white",(-.02,CY-.06,CZ+.42),(0,-.25,1),24)
beam(V((-.02,CY-.095,CZ+.542)),V((.012,CY-.065,CZ+.548)),.008,.004,"red",bevel=0)
sweep([(.10+.055*math.cos(2*pi*i/24),CY-.30+.055*math.sin(2*pi*i/24),.235) for i in range(25)],.011,"red",8)     # drain cock
for i in range(3): a=2*pi*i/3; beam((.10,CY-.30,.235),(.10+.055*math.cos(a),CY-.30+.055*math.sin(a),.235),.012,.01,"red",bevel=.002)
lathe([(-.03,.012),(.02,.018)],"brass",(.10,CY-.30,.225),(0,0,1),10); lathe([(-.03,.032),(.03,.032)],"brass",(.10,CY-.30,.17),(0,0,1),14,bevel=.006)

# ------------------------------------------------------------------------------------------------- camera, light
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
T=5; cam.type="ORTHO"; cam.sensor_fit="HORIZONTAL"; cam.ortho_scale=T; cam.clip_end=100; r=sc.render
if A.pitch is None: co.rotation_euler=(pi/4,0,0); co.location=(0,-20,20); r.pixel_aspect_x=math.sqrt(2)
else: q=math.radians(A.pitch); co.rotation_euler=(pi/2-q,0,0); co.location=V((0,-math.cos(q),math.sin(q)))*28+V((0,0,.2))
r.engine="CYCLES"; r.resolution_x=r.resolution_y=T*A.px; r.film_transparent=True; r.image_settings.color_mode="RGBA"; r.image_settings.color_depth="16"
r.threads_mode="FIXED"; r.threads=A.threads; r.use_persistent_data=True; r.filter_size=1.1
c=sc.cycles; c.samples=A.samples; c.use_denoising=True; c.max_bounces=5; c.transparent_max_bounces=6; c.use_adaptive_sampling=True; c.adaptive_threshold=.02
sc.view_settings.view_transform="Standard"
def sun(d,e,ang,col=(1,1,1)):
    l=bpy.data.lights.new("s","SUN"); l.energy=e; l.angle=math.radians(ang); l.color=col; o=bpy.data.objects.new("s",l); sc.collection.objects.link(o); o.rotation_euler=V(d).to_track_quat("-Z","Y").to_euler(); return o
key=sun((.62,.30,-1.),3.6,9,(1,.93,.80)); rim=sun((-1.,-.35,-.55),1.1,14,(1.,.72,.45)); cast=sun((1.,.12,-1.),4,5); cast.hide_render=True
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
lobe((0,0,1),-1.,1.,(.54,.52,.53),.46); lobe((-.55,-.35,.85),.80,.93,(1,.95,.84),3.4); lobe((.75,.5,.55),.86,.97,(.75,.82,1.),1.3); lobe((.5,-.8,-.25),.55,.95,(1,.50,.20),.75); lobe((-.9,.2,-.1),.7,.97,(1,.55,.25),.55)
wo=N("ShaderNodeOutputWorld"); nt.links.new(acc,wo.inputs[0]); black=N("ShaderNodeBackground"); black.inputs[1].default_value=0; amb=N("ShaderNodeBackground"); amb.inputs[1].default_value=1.
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.245)); plane=bpy.context.object; plane.is_shadow_catcher=True
meshes=[o for o in bpy.data.objects if o.type=="MESH" and o is not plane]; moving={o for o in meshes if o.parent in (fan,gears,pin)}
def simple(name,kind):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); a=n.new("ShaderNodeOutputMaterial"); b=n.new(kind); m.node_tree.links.new(b.outputs[0],a.inputs[0]); return m
hold=simple("hold","ShaderNodeHoldout"); glow=plain("glow","#8c8c8c",.12)
def border(l,t,rr,b): r.use_border=True; r.border_min_x=.5+l/T; r.border_max_x=.5+rr/T; r.border_min_y=.5-b/T; r.border_max_y=.5-t/T
ANG={"north":0,"west":90,"south":180,"east":270}
def pose(f):
    q=2*pi*f/NF; 
    if A.wreck: return
    gears.rotation_euler=(-q/2,0,0); pin.rotation_euler=(q+.18,0,0); fan.rotation_euler=(q*2/3*1.5,0,0)
for o in meshes:
    o["m"]=o.data.materials[0].name
    if o["g"]=="inlet": o.matrix_basis=o.matrix_basis@Matrix.Scale(1/SIZE,4)
hidden=set(A.hide.split(","))
if A.wreck:
    hidden|={"trim","wires"}; RX=lambda a:Matrix.Rotation(math.radians(a),4,"X"); RY=lambda a:Matrix.Rotation(math.radians(a),4,"Y"); RZ=lambda a:Matrix.Rotation(math.radians(a),4,"Z")
    W={"inlet":((0,-.3,0),(0,0,-.04),RZ(5)@RX(-6)),"volute":((0,CY,CZ),(.03,-.02,-.12),RZ(-10)@RY(28)),"motor":((-.4,CY,CZ),(-.17,.20,-.20),RZ(38)@RY(-12)),"gear":((.3,CY,CZ),(.30,-.16,-.33),RZ(20)@RY(78)),
       "discharge":((0,.46,OZ),(-.04,.10,-.40),RZ(-14)@RX(-9)@RY(40)),"nozzle":((0,.86,.35),(.40,-.28,-.36),RZ(-62)@RX(30)),"skid":((0,.4,-.15),(0,0,-.05),RZ(4)@RY(5))}
    for o in list(bpy.data.objects):
        if o.get("g") in W and o.parent is root: c_,t_,R_=W[o["g"]]; o.matrix_basis=Matrix.Translation(V(c_)+V(t_))@R_@Matrix.Translation(-V(c_))@o.matrix_basis
if A.icon:                          # a stockier pose that still reads at 16 pixels
    hidden|={"trim","skid"}; Tr=Matrix.Translation; Sc=lambda x,y,z:Matrix.Diagonal((x,y,z,1))
    I={"inlet":Tr((0,.05,.03))@Sc(1.08,.8,1.08),"discharge":Tr((0,.30,OZ))@Sc(1.12,.75,1.12)@Tr((0,-.30,-OZ)),"nozzle":Tr((0,-.09,0))@Tr((0,.655,OZ))@Sc(1.18,1.12,1.18)@Tr((0,-.655,-OZ)),"gear":Tr((0,CY,CZ))@Sc(1.05,1.2,1.2)@Tr((0,-CY,-CZ))}
    for o in list(bpy.data.objects):
        if o.get("g") in I and o.parent is root: o.matrix_basis=I[o["g"]]@o.matrix_basis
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
            P=[]
            for o in moving:
                for k in o.bound_box: q=o.matrix_world@V(k); P.append((q.x,-q.y-q.z))
            b=(min(p[0] for p in P)-.05,min(p[1] for p in P)-.06,max(p[0] for p in P)+.05,max(p[1] for p in P)+.06); border(*b); open(os.path.join(A.out,f"{d_}-moving.txt"),"w").write(" ".join(f"{v:.4f}" for v in b))
        elif A.border and not shadow: border(*[float(v) for v in A.border.split(",")])
        fs=[0] if ps!="moving" else (range(NF) if A.frames=="all" else [int(v) for v in A.frames.split(",")])
        for f in fs:
            pose(f); r.filepath=os.path.join(A.out,f"{d_}-{ps}-{f:02d}.png"); bpy.ops.render.render(write_still=True)
