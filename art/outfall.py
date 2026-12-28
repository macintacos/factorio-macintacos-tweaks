"""Models and renders the offshore outfall: a geared turbine basin that spills over the shore.
Units are tiles, +Y points into the water, +Z is up. The camera reproduces Factorio's projection."""
import bpy, bmesh, math, sys, os, argparse, random
import numpy as np
from mathutils import Vector, Matrix, noise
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
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.tc=s.n("ShaderNodeTexCoord"); s.coord=s.tc.outputs["Object"]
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
        s.link(s.coord,mp.inputs[0]); x=s.n("ShaderNodeTexNoise"); s.link(mp.outputs[0],x.inputs["Vector"])
        x.inputs["Scale"].default_value=scale; x.inputs["Detail"].default_value=detail; x.inputs["Roughness"].default_value=rough; x.inputs["Distortion"].default_value=dist
        return x.outputs["Fac"]
    def step(s,f,a,b):
        x=s.n("ShaderNodeMapRange",interpolation_type="SMOOTHSTEP"); s.put(x.inputs[0],f); x.inputs[1].default_value=min(a,b); x.inputs[2].default_value=max(a,b)
        if a>b: x.inputs[3].default_value,x.inputs[4].default_value=1,0
        return x.outputs[0]
    def math(s,op,a,b=0.,clamp=True):
        x=s.n("ShaderNodeMath",operation=op,use_clamp=clamp); s.put(x.inputs[0],a); s.put(x.inputs[1],b); return x.outputs[0]
    def grey(s,v):
        x=s.n("ShaderNodeCombineColor"); [s.put(k,v) for k in x.inputs]; return x.outputs[0]
    def mix(s,f,a,b,mode="MIX"):
        x=s.n("ShaderNodeMix",data_type="RGBA",blend_type=mode); s.put(x.inputs[0],f); s.put(x.inputs[6],a); s.put(x.inputs[7],b); return x.outputs[2]
    def fmix(s,f,a,b):
        x=s.n("ShaderNodeMix",data_type="FLOAT"); s.put(x.inputs[0],f); s.put(x.inputs[2],a); s.put(x.inputs[3],b); return x.outputs[0]
def worn(name,a,b,bare=("#8d8578","#5f584d"),rust=("#3f2215","#8a4a1f"),chip=.5,rust_amt=.6,streak=.7,grime=.55,dust=.35,rough=.62,metallic=.0,bare_metal=.75,edge=.7,bump=.35,bevel=.016,scale=1.,wet=False,sym=0,scratch=.35,runs_from=None):
    """Something that has stood outside for years: uneven paint or oxide, chipped where it gets knocked, with rust around
    the chips and running down from every seam, soot low down and dust on top."""
    g=Graph(name); out=g.n("ShaderNodeOutputMaterial"); p=g.n("ShaderNodeBsdfPrincipled"); geo=g.n("ShaderNodeNewGeometry")
    if sym:             # looks the same after a turn of 360/sym degrees, so that a spinning wheel loops without a jump
        xyz=g.n("ShaderNodeSeparateXYZ"); g.link(g.tc.outputs["Object"],xyz.inputs[0]); an=g.math("MULTIPLY",g.math("ARCTAN2",xyz.outputs[1],xyz.outputs[0],False),float(sym),False); rr=g.math("ADD",g.math("POWER",xyz.outputs[0],2.,False),g.math("POWER",xyz.outputs[1],2.,False),False); cmb=g.n("ShaderNodeCombineXYZ")
        g.link(g.math("MULTIPLY",g.math("COSINE",an,0.,False),.27,False),cmb.inputs[0]); g.link(g.math("MULTIPLY",g.math("SINE",an,0.,False),.27,False),cmb.inputs[1]); g.link(g.math("ADD",g.math("SQRT",rr,0.,False),xyz.outputs[2],False),cmb.inputs[2]); g.coord=cmb.outputs[0]
    bv=g.n("ShaderNodeBevel",samples=6); bv.inputs["Radius"].default_value=bevel
    dot=g.n("ShaderNodeVectorMath",operation="DOT_PRODUCT"); g.link(bv.outputs[0],dot.inputs[0]); g.link(geo.outputs["Normal"],dot.inputs[1])
    ao=g.n("ShaderNodeAmbientOcclusion",samples=8); ao.inputs["Distance"].default_value=.20
    cavity=g.step(ao.outputs["AO"],.74,.22); near=g.step(ao.outputs["AO"],.97,.50)
    nz=g.n("ShaderNodeSeparateXYZ"); g.link(geo.outputs["Normal"],nz.inputs[0]); top=g.step(nz.outputs[2],.45,.92); ps=g.n("ShaderNodeSeparateXYZ"); g.link(geo.outputs["Position"],ps.inputs[0]); low=g.step(ps.outputs[2],.30,-.30)
    broad=g.noise(1.5*scale,3,.55,2.); mid=g.noise(4.6*scale,6,.68,7.); fine=g.noise(13*scale,5,.7,4.); grain=g.noise(30*scale,3,.7,11.)
    run=g.noise(8.5*scale,4,.62,9.,(1.4,1.4,.13)); scr=g.noise(9*scale,3,.6,17.,(.35,3.2,1.6))
    knocked=g.step(dot.outputs["Value"],.992,.90)
    # paint: blotchy, scratched and bleached
    col=g.mix(g.step(broad,.32,.68),lin(a),lin(b)); tone=g.fmix(g.step(mid,.30,.70),.58,1.30); col=g.mix(1.,col,g.grey(g.math("MULTIPLY",tone,g.fmix(grain,.80,1.20),False)),"MULTIPLY")
    col=g.mix(g.math("MULTIPLY",g.step(scr,.56,.66),scratch),col,g.mix(.5,lin(bare[0]),lin(a)))
    # chips down to the metal
    where=g.math("ADD",g.math("ADD",mid,g.math("MULTIPLY",g.math("SUBTRACT",fine,.5,False),.16,False),False),g.math("MULTIPLY",knocked,.26*edge,False),False); lim=.80-.27*chip
    halo=g.step(where,lim-.050,lim-.005); chips=g.step(where,lim,lim+.02)
    # rust: blooms, halos around the chips, runs below the seams
    bloom=g.step(g.math("ADD",g.noise(3.*scale,6,.70,21.),g.math("MULTIPLY",near,.34,False),False),.66,.80); runs=g.math("MULTIPLY",g.step(run,.43,.60),g.step(near,.02,.42))
    rm=g.math("MAXIMUM",g.math("MULTIPLY",bloom,rust_amt),g.math("MAXIMUM",g.math("MULTIPLY",halo,min(1.,.35+rust_amt)),g.math("MULTIPLY",runs,streak)))
    if runs_from:
        cx,cy,r0,r1,ztop,zlen=runs_from; ob=g.n("ShaderNodeSeparateXYZ"); g.link(g.coord,ob.inputs[0]); dx=g.math("SUBTRACT",g.math("ABSOLUTE",ob.outputs[0],0.,False),cx,False) if cx else ob.outputs[0]; dy=g.math("SUBTRACT",ob.outputs[1],cy,False)
        rad=g.math("SQRT",g.math("ADD",g.math("MULTIPLY",dx,dx,False),g.math("MULTIPLY",dy,dy,False),False),0.,False); side=g.math("MULTIPLY",g.math("SIGN",ob.outputs[0],0.,False),5.,False) if cx else 0.
        def around(k,off):              # noise that only changes with the angle, plus a little wobble
            v=g.n("ShaderNodeCombineXYZ"); g.put(v.inputs[0],g.math("ADD",g.math("MULTIPLY",g.math("DIVIDE",dx,rad,False),k,False),side,False)); g.put(v.inputs[1],g.math("MULTIPLY",g.math("DIVIDE",dy,rad,False),k,False)); g.put(v.inputs[2],g.math("ADD",g.math("MULTIPLY",ob.outputs[2],.35,False),off,False))
            t=g.n("ShaderNodeTexNoise"); g.link(v.outputs[0],t.inputs["Vector"]); t.inputs["Scale"].default_value=1.; t.inputs["Detail"].default_value=4; t.inputs["Roughness"].default_value=.65; return t.outputs["Fac"]
        ragged=g.math("MULTIPLY",g.math("SUBTRACT",around(6.5,3.),.40,False),2.4,False)
        cap=g.step(g.math("ADD",g.math("DIVIDE",g.math("SUBTRACT",rad,r0,False),r1-r0,False),ragged,False),1.,.05); wall=g.math("MULTIPLY",g.step(g.math("ADD",g.math("DIVIDE",g.math("SUBTRACT",ztop,ob.outputs[2],False),zlen,False),g.math("MULTIPLY",g.math("SUBTRACT",around(10.,8.),.41,False),4.2,False),False),1.,.1),g.step(rad,r1,r1+.02))
        rm=g.math("MAXIMUM",rm,g.math("MULTIPLY",g.math("MAXIMUM",cap,wall),g.fmix(g.step(mid,.30,.62),.25,.92)))
    rcol=g.mix(g.step(g.math("ADD",g.math("MULTIPLY",fine,.5,False),g.math("MULTIPLY",mid,.5,False),False),.40,.60),lin(rust[0]),lin(rust[1])); metalc=g.mix(g.step(fine,.3,.7),lin(bare[1]),lin(bare[0]))
    col=g.mix(rm,col,rcol); col=g.mix(chips,col,metalc)
    rub=g.math("MULTIPLY",g.step(dot.outputs["Value"],.985,.86),g.fmix(g.step(fine,.30,.60),.30,.85)); col=g.mix(rub,col,g.mix(.45,lin(bare[0]),lin("#d8cdb4")))
    # grime in the creases and low down, dust on top
    film=g.math("MAXIMUM",g.math("MULTIPLY",g.step(g.noise(2.3*scale,5,.65,41.),.42,.72),grime*.75),g.math("MULTIPLY",low,g.fmix(mid,grime*.35,grime)))
    col=g.mix(film,col,g.mix(1.,col,lin("#54402c"),"MULTIPLY")); col=g.mix(g.math("MULTIPLY",cavity,.92),col,lin("#120d09"))
    col=g.mix(g.math("MULTIPLY",g.math("MULTIPLY",top,g.step(g.noise(3.6*scale,5,.7,51.),.40,.72)),dust),col,lin("#9a8c6e"))
    ro=g.fmix(mid,rough-.10,rough+.14); ro=g.fmix(g.math("MAXIMUM",chips,rub),ro,.36); ro=g.fmix(rm,ro,.88); ro=g.fmix(film,ro,.8); me=g.fmix(chips,float(metallic),bare_metal); me=g.fmix(rm,me,.05); me=g.fmix(cavity,me,0.)
    g.put(p.inputs["Base Color"],col); g.put(p.inputs["Metallic"],me); g.put(p.inputs["Roughness"],ro)
    hgt=g.math("SUBTRACT",g.math("ADD",g.math("MULTIPLY",mid,1.1,False),g.math("MULTIPLY",fine,.55,False),False),g.math("MULTIPLY",chips,.25,False),False)
    b1=g.n("ShaderNodeBump"); b1.inputs["Strength"].default_value=bump; b1.inputs["Distance"].default_value=.030; g.put(b1.inputs["Height"],hgt)
    b2=g.n("ShaderNodeBevel",samples=4); b2.inputs["Radius"].default_value=.010; g.link(b2.outputs[0],b1.inputs["Normal"]); g.link(b1.outputs[0],p.inputs["Normal"]); sh=p.outputs[0]
    if wet:
        f=g.step(ps.outputs[2],-.58,-.38); tr=g.n("ShaderNodeBsdfTransparent"); ms=g.n("ShaderNodeMixShader"); g.link(f,ms.inputs[0]); g.link(tr.outputs[0],ms.inputs[1]); g.link(sh,ms.inputs[2]); sh=ms.outputs[0]
    g.link(sh,out.inputs[0]); return g.m
def plain(name,c,rough=.5,metallic=0.):
    g=Graph(name); o=g.n("ShaderNodeOutputMaterial"); p=g.n("ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value=lin(c); p.inputs["Roughness"].default_value=rough; p.inputs["Metallic"].default_value=metallic
    g.link(p.outputs[0],o.inputs[0]); return g.m
def fluid_material():
    """Pale liquid whose streaks come from the mesh; the game tints it."""
    g=Graph("fluid"); o=g.n("ShaderNodeOutputMaterial"); p=g.n("ShaderNodeBsdfPrincipled"); at=g.n("ShaderNodeVertexColor",layer_name="c"); g.link(at.outputs[0],p.inputs["Base Color"]); p.inputs["Roughness"].default_value=.16; p.inputs["Metallic"].default_value=0.; g.link(p.outputs[0],o.inputs[0]); return g.m
_tank=((.70 if A.icon else .61)*LF,(-.62 if A.icon else -1.02 if _ns or A.angle is not None else -1.06)*FF); _basin=(.32 if _ns or A.angle is not None else .30)*FF
M=dict(
  pipe  =worn("pipe","#8f8a76","#6a6454",rust=("#4a2611","#94531c"),rust_amt=.6,chip=.35,metallic=.65,rough=.40,grime=.6,dust=.05),
  tank  =worn("tank","#aaae9c","#7d8376",rust=("#6a340f","#cc7d1c"),chip=.46,rust_amt=.7,streak=.9,grime=.55,dust=.08,scratch=.5,metallic=.40,rough=.42,runs_from=(*_tank,.13,.33,.56,.20)),
  newer =worn("newer","#5b6a58","#414d42",rust=("#5a2b0e","#b0661b"),chip=.40,rust_amt=.5,streak=.7,grime=.6,dust=.10,scratch=.3,metallic=.40,rough=.40,runs_from=(*_tank,.13,.24,.54,.10)),
  olive =worn("olive","#66705f","#485045",rust=("#4a2611","#b0661b"),chip=.46,rust_amt=.65,streak=.9,grime=.65,dust=.12,metallic=.40,rough=.44,runs_from=(0,_basin,.70,.80,.44,.16)),
  ochre =worn("ochre","#c08d25","#956a1c",bare=("#8f8d86","#55534d"),rust=("#3d2010","#7d4418"),chip=.66,rust_amt=.6,streak=.6,grime=.7,dust=.05,scratch=.0,metallic=.25,rough=.44,edge=1.3),
  copper=worn("copper","#8a5038","#5c3627",bare=("#c78e6a","#80503a"),rust=("#2a1710","#5b3a28"),chip=.42,rust_amt=.5,metallic=.75,rough=.38,grime=.65,dust=.05,streak=.6),
  brass =worn("brass","#7d6a45","#574930",bare=("#b39d6d","#75633f"),rust=("#33200f","#6a451d"),chip=.40,rust_amt=.5,metallic=.7,rough=.40,grime=.6,dust=.05,streak=.5),
  iron  =worn("iron",*(("#c9bfa9","#9c927f") if A.icon else ("#6c655b","#47423b")),bare=("#c2bbae","#8a8378"),rust=("#40241a","#8a4c22"),chip=.52,edge=1.35,rust_amt=.75,metallic=.70,rough=.38,grime=.6,dust=.0,streak=.3,sym=3),
  gear  =worn("gear","#6c655b","#47423b",bare=("#c2bbae","#8a8378"),rust=("#40241a","#8a4c22"),chip=.52,edge=1.35,rust_amt=.65,metallic=.70,rough=.38,grime=.6,dust=.0,streak=.3),
  steel =worn("steel","#75766e","#50524b",rust=("#4a2611","#a05f1f"),chip=.46,rust_amt=.75,metallic=.60,rough=.42,grime=.65,dust=.12),
  deck  =worn("deck","#5f6257","#45483f",rust=("#4a270f","#9c5a1c"),chip=.40,rust_amt=.85,metallic=.45,rough=.46,grime=.6,dust=.18,scratch=.45),
  dark  =worn("dark","#474741","#2e2f2b",bare=("#8f887b","#5b554a"),chip=.42,rust_amt=.65,metallic=.55,rough=.44,grime=.5,dust=.1),
  pile  =worn("pile","#4d4538","#332d25",chip=.3,rust_amt=.8,rough=.7,grime=.7,dust=.0,wet=True),
  red   =worn("red","#8a2f1f","#5f2218",chip=.60,rust_amt=.5,rough=.45,grime=.6,dust=.05,edge=1.2),
  basin =worn("basin","#4c473d","#332f28",rust=("#3b2015","#7d4320"),chip=.3,rust_amt=.8,metallic=.3,rough=.6,grime=.7,dust=.0),
  fluid=fluid_material(), gloss=plain("gloss","#000000",.13), black=worn("black","#33312d","#24221f",chip=.2,rust_amt=.12,rough=.6,grime=.4,dust=.15), void=plain("void","#050505",.9), dial=plain("dial","#8f8769",.5), led=plain("led","#24302a",.15), wire=plain("wire","#2f8f45",.4),
)
# ------------------------------------------------------------------------------------------------- geometry
root=bpy.data.objects.new("root",None); sc.collection.objects.link(root); 
CUR="inlet"; STRAIGHT={"fluid","inlet"}; dice=random.Random(11)
def part(n):
    global CUR; CUR=n
def holder(loc):
    o=bpy.data.objects.new("h",None); o["g"]=CUR; sc.collection.objects.link(o); o.parent=root; o.location=loc; return o
def add(bm,mat,parent=None,bevel=0.,sharp=35):
    if parent is None and CUR not in STRAIGHT:       # dented and settled; the same everywhere, so joints stay closed
        for v in bm.verts: v.co+=noise.noise_vector(v.co*1.7)*.011+noise.noise_vector(v.co*5.3+V((7,3,1)))*.005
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
        lost,tilt=dice.random()<.09,1. if parent else dice.uniform(.86,1.14)
        if lost and n>6 and parent is None: continue
        t=arc*(i+phase)/n; p=V(at)+(u*math.cos(t)+v*math.sin(t))*r
        lathe([(-.01,size*1.25),(.003,size*1.25)],"iron" if parent else "dark",p,axis,12,parent); lathe([(0,size*tilt),(h*.7,size*tilt),(h,size*.7)],"iron" if parent else {"brass":"steel"}.get(mat,mat),p,axis,6,parent)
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
# Two inlets rise into copper surge domes and feed an open basin. A toothed turbine wheel, driven by an electric pinion,
# pushes the fluid under a sluice gate and down an open chute.
lat,fwd,up=(1,0,0),(0,1,0),(0,0,1); NS=FF>1.2 or A.angle is not None
IC=A.icon; ZT=.14; HK=1.18; RW=.85; YB=.32 if NS else .30; YF=.92 if NS else 1.10; YG=YB+(RW+.135)/FF; YL=1.47 if NS else 1.68; HC=.50; HL=.66
YP=-1.5; Y0=-1.40; DX,DY,DR=.61,(-1.02 if NS else -1.06),.335; DH=.40; SC=-1 if A.dirs=="west" else 1      # SC: the side that faces the viewer, east and west
if IC: YL,HL,DX,DY,DR=1.42,.70,.70,-.62,.38
ZF=ZT+.27*HK; ZR=ZT+.40*HK; ZL=ZT+.12*HK
def loft(rings,mat,closed=False,bevel=0.,caps=True):
    bm=bmesh.new(); vs=[[bm.verts.new(p) for p in r] for r in rings]; n=len(vs[0])
    for p,q in list(zip(vs,vs[1:]))+([(vs[-1],vs[0])] if closed else []):
        for i in range(n): bm.faces.new((p[i],p[(i+1)%n],q[(i+1)%n],q[i]))
    if not closed and caps: bm.faces.new(vs[0][::-1]); bm.faces.new(vs[-1])
    return add(bm,mat,None,bevel)
def arc(profile,mat,at,a0,a1,seg=72,bevel=0.):
    """A ring about the vertical with a gap; profile is a closed loop of (height, radius)."""
    bm=bmesh.new(); R=[[bm.verts.new(V(at)+V((math.sin(a)*r,math.cos(a)*r,z))) for z,r in profile] for a in [a0+(a1-a0)*i/seg for i in range(seg+1)]]; n=len(profile)
    for p,q in zip(R,R[1:]):
        for i in range(n): bm.faces.new((p[i],p[(i+1)%n],q[(i+1)%n],q[i]))
    bm.faces.new(R[0]); bm.faces.new(R[-1][::-1]); return add(bm,mat,None,bevel)
def plate(outline,z0,z1,mat,parent=None,bevel=.01):
    bm=bmesh.new(); a=[bm.verts.new((x,y,z0)) for x,y in outline]; b=[bm.verts.new((x,y,z1)) for x,y in outline]; n=len(a)
    for i in range(n): bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    bm.faces.new(a[::-1]); bm.faces.new(b); return add(bm,mat,parent,bevel)
def leds(c,along,out,n=3,gap=.085):
    """A lamp strip: dark bezel with n lenses."""
    c,a,o=V(c),V(along).normalized(),V(out).normalized(); u=a.cross(o); R=Matrix((a,u,o)).transposed()
    box(c,(gap*n+.05,.10,.04),"dark",R,.012)
    for i in range(n): box(c+a*(i-(n-1)/2)*gap+o*.022,(.058,.050,.022),"led",R,.012)
def patch(c,n,w,h,mat="steel",turn=0.,t=.018):
    """A plate bolted over a hole, not quite level."""
    n=V(n).normalized(); u=V((1,0,0)) if abs(n.x)<.7 else V((0,1,0)); u=(u-n*u.dot(n)).normalized(); v=n.cross(u); a=math.radians(turn); u,v=u*math.cos(a)+v*math.sin(a),v*math.cos(a)-u*math.sin(a)
    box(V(c)+n*t*.5,(w,h,t),mat,Matrix((u,v,n)).transposed(),.006)
    for i in (-1,1):
        for j in (-1,1): bolt(V(c)+n*t+u*i*(w/2-.03)+v*j*(h/2-.03),n,"dark",.015,.014)
def weld(pts,r=.013,mat="dark"):
    """A lumpy bead."""
    k=dice.random()*9; sweep(pts,lambda s:r*(1+.45*noise.noise(V((s*46+k,k,0)))),mat,7)
def ring(c,r,z,a0=0.,a1=2*pi,n=48): return [V(c)+V((math.sin(a0+(a1-a0)*i/n)*r,math.cos(a0+(a1-a0)*i/n)*r,z)) for i in range(n+1)]
def hoses(pts,r,mat,k): sweep(pts,lambda s:r*(1+.13*abs(math.sin(pi*k*s))**.6),mat,20)
# deck: a chamfered plate-steel plinth
part("deck")
def octo(x,y0,y1,c,z): 
    X=x*LF; a,b=y0*FF,y1*FF; return [V(q) for q in ((-X+c,a,z),(X-c,a,z),(X,a+c,z),(X,b-c,z),(X-c,b,z),(-X+c,b,z),(-X,b-c,z),(-X,a+c,z))]
loft([octo(.985,Y0-.015,YF+.03,.20,-.29),octo(.985,Y0-.015,YF+.03,.20,-.22),octo(.965,Y0,YF+.01,.19,-.20),octo(.915,Y0+.04,YF-.03,.17,ZT-.06),octo(.915,Y0+.04,YF-.03,.17,ZT-.05)],"deck",bevel=.012)
loft([octo(.945,Y0+.02,YF-.008,.18,ZT-.055),octo(.945,Y0+.02,YF-.008,.18,ZT)],"dark",bevel=.014); loft([octo(.90,Y0+.05,YF-.04,.17,ZT-.01),octo(.90,Y0+.05,YF-.04,.17,ZT+.012)],"deck",bevel=.008)
O=octo(.945,Y0+.02,YF-.008,.18,ZT-.028); lo=octo(.972,Y0-.005,YF+.015,.19,-.20); hi=octo(.92,Y0+.036,YF-.026,.172,ZT-.065)
for i in range(8):
    a,b=O[i],O[(i+1)%8]; e=b-a; nrm=V((e.y,-e.x,0)).normalized(); k=max(2,int(e.length/.19))
    for j in range(k): bolt(a+e*((j+.5)/k)+nrm*.0,nrm,"brass",.020,.018)
    p,q,r_,s_=lo[i],lo[(i+1)%8],hi[(i+1)%8],hi[i]; w=(q-p).length; face=lambda u,v:(p*(1-u)+q*u)*(1-v)+(s_*(1-u)+r_*u)*v; fn=((q-p).cross(s_-p)).normalized()
    for u in ([0.,1.] if w<.5 else [0.,.27,.73,1.] if w<2.2 else [0.,.18,.36,.64,.82,1.]): beam(face(u,.02)+fn*.004,face(u,.98)+fn*.004,.045,.03,"deck",bevel=.008)
    if w>.5:
        m=face(.5,.52)+fn*.012; leds(m,q-p,fn)
        hw_=.085 if w<2.2 else .062
        for u in ((.135,.865) if w<2.2 else (.09,.91)):
            for v in (.28,.44,.60,.76): beam(face(u-hw_,v)+fn*.002,face(u+hw_,v)+fn*.002,.022,.035,"black",bevel=.004)
        for u in (() if w<2.2 else (.27,.73)):
            lathe([(0,.105),(.022,.105)],"dark",face(u,.52),fn,28,bevel=.008); lathe([(.015,.075),(.04,.075),(.05,.05)],"steel",face(u,.52),fn,24,bevel=.008); bolts(face(u,.52)+fn*.022,fn,.09,8,"brass",.012,.012)
# years of repairs: odd plates, a grating, cables and thin pipes that were added when they were needed
if not IC:
    for x,y,w_,h_,m,t in ((-.62,.98,.34,.26,"steel",4),(.70,-1.26,.30,.20,"olive",-3)) if NS else ((-.66,-.78,.34,.28,"steel",5),(.62,.86,.30,.24,"olive",-4),(-.80,.86,.22,.26,"steel",3)):
        c_=P(x,min(y,YF-.16),ZT+.012); patch(c_,up,w_,h_,m,t)
    for i,s_ in enumerate((-1,1)):
        u=.50 if NS else .43; a,b=(O[3+i*4],O[4+i*4]) if False else (None,None)
    for s_ in (-1,1):
        x=s_*.955; o_=x+s_*.050; pipe_=[P(x,Y0+.30,-.16),P(o_,Y0+.36,-.155),P(o_,.22,-.155),P(o_,.28,.0),P(o_,YF-.42,.0),P(x-s_*.02,YF-.36,.0)]; sweep(elbowed(pipe_,.05),.028,"copper" if s_<0 else "steel",12)        # passes under the lamps
        for y in (-.85,-.05,.42): box(P(o_,y,-.155 if y<.25 else .0),(.085,.05,.085),"dark",None,.01)
# pilings carry the part that hangs over the water
part("pile")
for x in (-.80,.80):
    c_=P(x,YF-.14,0); lathe([(-.95,.085),(-.27,.085)],"pile",c_,up,20); lathe([(-.36,.125),(-.28,.125)],"dark",c_,up,20,bevel=.012)
beam(P(-.80,YF-.14,-.40),P(.80,YF-.14,-.40),.05,.07,"pile"); 
# inlets, sized to the game's pipe
part("inlet")
for x in (-.5,.5):
    a_=P(x,YP,0)
    lathe([(0,.33),(.06,.33),(.06,.25),(0,.25)],"pipe",a_,fwd,closed=True,bevel=.012); lathe([(.01,.255),(.03,.255)],"void",a_,fwd); lathe([(.04,.262),(.42*FF,.262)],"pipe",a_,fwd); bolts(a_+V((0,.06,0)),fwd,.297,12,"dark",.018,.02)
    c_=P(x,Y0+.02,0); lathe([(-.02,.325),(.05,.325)],"steel",c_,fwd,bevel=.014); bolts(c_+V((0,-.02,0)),(0,-1,0),.295,12,"dark",.018,.018)
# surge domes
part("dome")
def dome(c,r,h,s_):
    """A pressure tank: rolled sheet with a weld seam, a bolted girth flange, a pressed lid and whatever was fitted since."""
    skin="tank" if s_<0 else "newer"; c=V(c); lathe([(0,r+.07),(.05,r+.07)],"dark",c,up,48,bevel=.012); bolts(c+V((0,0,.05)),up,r+.042,12,"steel",.019,.020)
    lid=[(h+.03+math.sin(t)*r*.62,math.cos(t)*(r-.01)) for t in [pi/2*i/12 for i in range(1,12)]]; lathe([(.04,r-.005),(h,r-.005),(h+.03,r-.01)]+lid+[(h+.03+r*.62,.03)],skin,c,up,56)
    lathe([(h-.045,r+.038),(h-.004,r+.038)],skin,c,up,48,bevel=.008); lathe([(h+.004,r+.038),(h+.040,r+.038)],"steel",c,up,48,bevel=.008); bolts(c+V((0,0,h+.040)),up,r+.012,18,"dark",.015,.016)
    weld(ring(c,r-.002,.13)); a=-.9*s_; weld([c+V((math.sin(a)*(r-.002),math.cos(a)*(r-.002),.05+.30*i/8)) for i in range(9)])
    for a0,a1,z0,z1,m in (((2.55,3.25,.17,.31,"steel"),) if s_<0 else ((3.35,3.95,.15,.33,"olive"),)):     # riveted patch on the side one sees
        for turn in ((0.,pi/2,pi,-pi/2) if not NS else (0.,pi)): arc([(z0,r-.01),(z0,r+.016),(z1,r+.016),(z1,r-.01)],m,c,a0+turn,a1+turn,10,.004); [bolt(c+V((math.sin(q)*(r+.016),math.cos(q)*(r+.016),z)),(math.sin(q),math.cos(q),0),"dark",.013,.012) for q in (a0+turn+.08,a1+turn-.08) for z in (z0+.03,z1-.03)]
    z=h+.03+r*.62; lathe([(z-.07,.155),(z-.005,.155),(z+.01,.135)],"steel",c,up,28,bevel=.010); bolts(c+V((0,0,z-.002)),up,.125,8,"dark",.016,.018); lathe([(z,.078),(z+.09,.078),(z+.105,.06)],"iron",c,up,18,bevel=.010)
    for q in (1.1,1.1+pi): b_=c+V((math.sin(q)*r*.70,math.cos(q)*r*.70,h+.03+r*.42)); box(b_,(.03,.075,.085),"steel",Matrix.Rotation(-q,3,"Z"),.008)      # lifting lugs
    return c+V((0,0,z+.10))
def bolts_ring(c,r,n):
    for i in range(n): a=2*pi*i/n; bolt(c+V((math.cos(a)*r,math.sin(a)*r,0)),(math.cos(a),math.sin(a),0),"dark",.015,.012)
tops=[dome(P(s_*DX,DY,ZT+.01),DR,DH,s_) for s_ in (-1,1)]
if not IC:                          # a relief pipe on one tank, a sight glass and a bypass on the other
    k=-1 if A.dirs!="south" else 1; a_=P(DX,DY,ZT+.01)+V((.13,.12*k,DH+.20)); sweep(elbowed([a_,a_+V((0,0,.20)),a_+V((.17,.05*k,.20)),a_+V((.17,.05*k,-.34))],.05),.034,"pipe",12); lathe([(-.02,.055),(.025,.055)],"dark",a_+V((0,0,.05)),up,16,bevel=.006)
    b_=P(-DX,DY,ZT+.01)+V((-.14,.10*k,DH+.18)); sweep(elbowed([b_,b_+V((0,0,.13)),b_+V((-.18,0,.13)),b_+V((-.18,0,-.45))],.045),.032,"pipe",12); lathe([(-.02,.05),(.02,.05)],"steel",b_+V((-.18,0,-.12)),up,14,bevel=.006); lathe([(-.02,.05),(.02,.05)],"steel",b_+V((-.18,0,-.36)),up,14,bevel=.006)
# walking beam: rocks over the domes and works a piston in each
part("beam")
zb=tops[0].z+.20; pv=V((0,tops[0].y,zb)); arm=DX*LF
if not IC:
    rock=holder(pv)
    o_=[(-arm-.10,.035),(-arm*.5,.075),(0,.105),(arm*.5,.075),(arm+.10,.035),(arm+.10,-.035),(arm*.5,-.075),(0,-.105),(-arm*.5,-.075),(-arm-.10,-.035)]
    for y_ in (-.048,.048):
        bm=bmesh.new(); a_=[bm.verts.new((x,y_-.030,z)) for x,z in o_]; b_=[bm.verts.new((x,y_+.030,z)) for x,z in o_]; n=len(o_)
        for i in range(n): bm.faces.new((a_[i],a_[(i+1)%n],b_[(i+1)%n],b_[i]))
        bm.faces.new(a_[::-1]); bm.faces.new(b_); add(bm,"ochre",rock,.008)
    for k in (-1,-.5,0,.5,1): lathe([(-.085,.030 if k else .055),(.085,.030 if k else .055)],"gear",(k*arm,0,0),fwd,20,rock,bevel=.008)
    for k in (-.75,-.5,-.25,.25,.5,.75): box((k*arm,0,.0),(.035,.10,.045),"gear",None,.006,rock)
    rods=[holder(V((s_*arm,pv.y,zb))) for s_ in (-1,1)]
    for r_ in rods: lathe([(-.40,.032),(.0,.032)],"steel",(0,0,0),up,14,r_); lathe([(-.12,.055),(-.06,.055)],"gear",(0,0,0),up,18,r_,bevel=.008)
    yc=P(0,(-1.10 if NS else -1.285),0).y
    for y_ in (-.115,.115): beam((0,yc if not NS else pv.y+y_,ZT+.40),(0,pv.y+y_,zb+.03),.075,.045,"pipe"); lathe([(-.03,.062),(.03,.062)],"steel",(0,pv.y+y_,zb),fwd,20,bevel=.008)
# feed pipes sweep from the domes into the side of the basin
part("feed")
cb=P(0,YB,0)
for s_ in (-1,1):
    a_=P(s_*DX,DY,ZT+.21); ang=math.radians(126 if NS else 128); hit=cb+V((s_*math.sin(ang)*(RW-.02),math.cos(ang)*(RW-.02),ZT+.21)); dirn=V((s_*math.sin(ang),math.cos(ang),0))
    pts=curve([a_+V((0,DR-.05,0)),a_+V((s_*.03,DR+.12,0)),hit+dirn*.17+V((0,-.08,0)),hit+dirn*.02],10) if NS else curve([a_+V((-s_*.04,DR-.05,0)),a_+V((-s_*.05,DR+.10,0)),hit+dirn*.16+V((0,-.06,0)),hit+dirn*.02],10)
    if s_<0: sweep(pts,.115,"pipe",24)
    else: hoses(pts,.112,"copper",9)
    for i in (4,len(pts)-4) if s_>0 else (5,len(pts)//2+1,len(pts)-4): d=pts[min(i+1,len(pts)-1)]-pts[i-1]; lathe([(-.034,.152),(-.004,.152)],"dark",pts[i],d,26,bevel=.007); lathe([(.004,.152),(.034,.152)],"steel",pts[i],d,26,bevel=.007)
# basin
part("basin")
gap=math.asin(HC/(RW-.05)); g2=2*pi-gap
lathe([(ZT,RW+.10),(ZT+HK*.05,RW+.10)],"dark",cb,up,80,bevel=.014); bolts(cb+V((0,0,ZT+HK*.05)),up,RW+.065,30,"brass",.018,.018)
arc([(ZT+HK*.04,RW-.10),(ZT+HK*.04,RW-.01),(ZT+HK*.10,RW+.035),(ZT+HK*.17,RW+.05),(ZT+HK*.25,RW+.035),(ZT+HK*.31,RW-.01),(ZT+HK*.31,RW-.10)],"olive",cb,gap,g2)
arc([(ZT+HK*.295,RW-.115),(ZT+HK*.295,RW+.035),(ZT+HK*.345,RW+.035),(ZT+HK*.345,RW-.115)],"ochre",cb,gap,g2,bevel=.012)
weld(ring(cb,RW+.020,ZT+HK*.285,gap+.05,g2-.05,70),.012)
for i,a in enumerate((.86,1.32,1.95,2.62,3.36,4.02,4.60,5.10,5.52)):           # seams, with a gusset at every other one
    q=lambda r,z:cb+V((math.sin(a)*r,math.cos(a)*r,z)); path=[q(RW+.012,ZT+HK*.07),q(RW+.042,ZT+HK*.11),q(RW+.056,ZT+HK*.17),q(RW+.042,ZT+HK*.24),q(RW+.010,ZT+HK*.29)]
    if i%2: weld(path)
    else: box(q(RW+.055,ZT+HK*.15),(.045,.10,HK*.23),"steel",Matrix.Rotation(-a,3,"Z"),.008)
for a0,a1,m in ((2.08,2.50,"steel"),(3.55,3.88,"ochre"),(1.45,1.80,"tank"),(4.70,5.00,"steel")):
    arc([(ZT+HK*.09,RW+.02),(ZT+HK*.11,RW+.062),(ZT+HK*.17,RW+.074),(ZT+HK*.23,RW+.062),(ZT+HK*.25,RW+.02)],m,cb,a0,a1,12,.004)
lathe([(ZT+HK*.01,RW-.09),(ZT+HK*.03,RW-.09)],"basin",cb,up,60)
# chute: floor, flared walls with rolled brass lips
part("chute")
def cp(t): y=(cb.y+math.cos(gap)*(RW-.10))*(1-t)+YL*FF*t; return y, HC+(HL*(1 if NS else 1.12)-HC)*t**1.5, ZT+HK*.10-.10*t**1.4
K=10
for s_ in (-1,1):
    rings=[]
    for i in range(K+1):
        y,hw,zb=cp(i/K); zt=ZT+HK*.345-.13*(i/K)**1.6; rings.append([V((s_*(hw+dx),y,z)) for dx,z in ((-.01,zb-.06),(.05,zb-.06),(.065,zt),(.005,zt))])
    loft(rings,"olive",bevel=.008); top=[V((s_*(cp(i/K)[1]+.035),cp(i/K)[0],ZT+HK*.355-.13*(i/K)**1.6)) for i in range(K+1)]; sweep(top,.034,"steel",10); lathe([(-.02,.045),(.03,.045)],"dark",top[-1],fwd,16,bevel=.01)
    for i in (4,7): y,hw,zb=cp(i/K); beam((s_*(hw+.07),y,zb-.07),(s_*(hw+.085),y,ZT+HK*.31-.13*(i/K)**1.6),.05,.045,"steel",bevel=.01)
loft([[V((-cp(i/K)[1],cp(i/K)[0],cp(i/K)[2]-.05)),V((cp(i/K)[1],cp(i/K)[0],cp(i/K)[2]-.05)),V((cp(i/K)[1],cp(i/K)[0],cp(i/K)[2])),V((-cp(i/K)[1],cp(i/K)[0],cp(i/K)[2]))] for i in range(K+1)],"basin",bevel=.006)
y,hw,zb=cp(1); beam((-hw-.05,y,zb+.045),(hw+.05,y,zb+.045),.06,.21,"ochre",bevel=.014)
for i in range(7): bolt((-hw+2*hw*(i+.5)/7,y+.03,zb-.035),fwd,"dark",.017,.014)
for s_ in (-1,1): beam(P(0,YF-.05,-.12)+V((s_*hw*.7,0,0)),V((s_*hw*.8,y-.10,zb-.08)),.07,.07,"dark")
# sluice gate
part("gate")
yg=YG*FF; pw=HC+.13; zc=ZT+HK*.60
for s_ in (-1,1):
    box((s_*pw,yg,(ZT+zc)/2-.02),(.11,.12,zc-ZT),"steel",bevel=.016); box((s_*pw,yg,ZT+HK*.03),(.19,.20,.06),"dark",bevel=.014); bolt((s_*pw,yg+.06,ZT+HK*.40),fwd,"brass",.022,.02); bolt((s_*pw,yg-.06,ZT+HK*.40),(0,-1,0),"brass",.022,.02)
box((0,yg,zc-.012),(2*pw+.15,.10,.105),"ochre",bevel=.010)
for s_ in (-1,1): box((0,yg+s_*.068,zc),(2*pw+.17,.034,.135),"ochre",bevel=.010)
for x in (-.44,-.27,.27,.44): lathe([(.030,.036),(.0425,.036)],"void",(x,yg,zc),up,16)
for s_ in (-1,1): box((s_*(pw+.03),yg,zc+.05),(.15,.12,.04),"steel",None,.008); box((0,yg,ZT+HK*.49),(2*HC+.10,.05,.13),"steel",bevel=.012)
for i in range(4): box(((i-1.5)*.21,yg,ZT+HK*.49),(.035,.075,.115),"dark",bevel=.008)
for s_ in (-1,1): leds((0,yg+s_*.085,zc),(1,0,0),(0,s_,0))
for s_ in (-1,1): lathe([(0,.045),(.035,.045)],"brass",(s_*pw*.86,yg,zc+.06),up,20,bevel=.008)
lathe([(.05,.060),(.11,.060)],"brass",(0,yg,zc),up,20,bevel=.010); lathe([(.10,.026),(.21,.026)],"steel",(0,yg,zc),up,12)
wz=zc+.165; sweep([V((math.cos(2*pi*i/40)*.145,yg+math.sin(2*pi*i/40)*.145,wz)) for i in range(41)],.030,"red",12,caps=False)
for i in range(3): a=pi*i/3+.4; beam((-math.cos(a)*.14,yg-math.sin(a)*.14,wz),(math.cos(a)*.14,yg+math.sin(a)*.14,wz),.034,.03,"red",bevel=.006)
lathe([(-.02,.050),(.035,.050)],"brass",(0,yg,wz),up,20,bevel=.008)
# turbine wheel: toothed ring, six swept blades, hub
part("wheel")
def cog(R_,n,h,z0,z1,ri,mat,parent,phase=0.):
    o=[]
    for i in range(n):
        for k,r_ in ((-.30,R_),(-.17,R_+h),(.17,R_+h),(.30,R_)): a=2*pi*(i+phase+k)/n; o.append((math.cos(a)*r_,math.sin(a)*r_))
    m=len(o); inn=[(math.cos(math.atan2(y,x))*ri,math.sin(math.atan2(y,x))*ri) for x,y in o]; bm=bmesh.new(); L=[[bm.verts.new((x,y,z)) for x,y in ps] for ps,z in ((o,z0),(o,z1),(inn,z1),(inn,z0))]
    for p,q in zip(L,L[1:]+L[:1]):
        for i in range(m): bm.faces.new((p[i],p[(i+1)%m],q[(i+1)%m],q[i]))
    return add(bm,mat,parent,.008,30)
wheel=holder(cb+V((0,0,ZR))); BL,BT=(5,2.1) if IC else (6,1.35); cog(RW-.015,*((14,.13,-.06,.06,RW-.20) if IC else (24,.085,-.042,.042,RW-.155)),"iron",wheel)
for i in range(24): a=2*pi*(i+.5)/24; bolt((math.cos(a)*(RW-.085),math.sin(a)*(RW-.085),.042),up,"dark",.019,.016,wheel)
for i in range(BL):
    a0=2*pi*i/BL; pts=[]
    for k in range(9): u=k/8; r_=.12+(RW-.24)*u; a=a0+.62*u**1.3; pts.append((V((math.cos(a)*r_,math.sin(a)*r_,0)),V((-math.sin(a-.3),math.cos(a-.3),0))))
    loft([[p+n*.020*BT+V((0,0,-.15)),p-n*.020*BT+V((0,0,-.15)),p-n*.026*BT+V((0,0,.020)),p+n*.026*BT+V((0,0,.020))] for p,n in pts],"iron",bevel=.006).parent=wheel
lathe([(-.16,.21),(.03,.21),(.075,.175),(.10,.13)],"iron",(0,0,0),up,40,wheel,bevel=.014); lathe([(.09,.075),(.17,.068),(.19,.04)],"iron",(0,0,0),up,6,wheel,bevel=.008); bolts((0,0,.066),up,.165,6,"dark",.015,.016,parent=wheel)
# electric pinion
part("motor")
RP=.28; ph=0.; pc=cb+V((-math.sin(ph)*(RW+RP+.02),-math.cos(ph)*(RW+RP+.02),0))
lathe([(ZT,.285),(ZT+HK*.045,.285)],"dark",pc,up,32,bevel=.012); lathe([(ZT+HK*.04,.205),(ZT+HK*.33,.205)],"steel",pc,up,36)
for i in range(16): a=2*pi*i/16; box(pc+V((math.cos(a)*.218,math.sin(a)*.218,ZT+HK*.175)),(.045,.022,.22),"dark",Matrix.Rotation(a,3,"Z"),.005)
for z in (ZT+HK*.065,ZT+HK*.305): lathe([(z-.03,.248),(z+.03,.248)],"steel",pc,up,36,bevel=.010)
pinion=holder(pc+V((0,0,ZR))); cog(RP-.055,8,.095,-.040,.048,.07,"gear",pinion,.5); lathe([(-.06,.11),(.065,.11),(.085,.08)],"gear",(0,0,0),up,24,pinion,bevel=.008); lathe([(.06,.032),(.10,.032)],"dark",(0,0,0),up,6,pinion,bevel=.004)
# small fittings: gauge, conduit, wire
part("trim")
def gauge(c,n):
    n=V(n).normalized(); lathe([(0,.082),(.05,.082)],"brass",c,n,28,bevel=.012); lathe([(.045,.062),(.054,.062)],"dial",c,n,24); u=n.cross(V((1,0,0)) if abs(n.x)<.7 else V((0,1,0))).normalized(); beam(V(c)+n*.058-u*.01,V(c)+n*.058+(u*.7+n.cross(u)*.7)*.05,.014,.008,"red",bevel=0)
if not NS:
    for s_ in (-1,1):                # transformer blocks beside the basin
        b_=P(s_*.845,.42,ZT); box(b_+V((0,0,.05)),(.25,.50,.10),"dark",bevel=.016)
        for i in range(6): box(b_+V((0,-.19+.076*i,.15)),(.22,.034,.14),"steel",bevel=.008)
        for k in (-1,1): sweep([b_+V((k*.06,-.23,.17)),b_+V((k*.06,.23,.17))],.028,"copper",12)
for s_ in (-1,1):
    g_=P(s_*.83,YF-.17,ZT) if NS else P(s_*.80,YF-.20,ZT); lathe([(0,.030),(.17,.030)],"brass",g_,up,12); gauge(g_+V((0,0,.20)),(0,-.55 if s_>0 else .55,.8) if NS else (s_*.55,0,.8))
if NS: hose=curve([pc+V((.20,-.02,ZT+.16)),pc+V((.34,.02,ZT+.12)),pc+V((.42,-.18,ZT+.10)),P(DX,DY,0)+V((-DR-.06,.10,ZT+.09))],8); sweep(hose,lambda s:.042+.010*math.cos(2*pi*s*8),"black",14)
# home of the circuit connector, which the game draws on top: a control cabinet between the domes when the machine runs up
# the screen, a bolted plate on the near side of the deck when it runs across
part("mount")
if NS and not IC:
    q=P(0,-1.10,0); f_=-1 if A.dirs=="north" else 1; box(q+V((0,0,ZT+.33)),(.51,.30,.66),"steel",bevel=.022); box(q+V((0,0,ZT+.03)),(.50,.36,.06),"dark",bevel=.014); box(q+V((0,0,ZT+.665)),(.55,.35,.05),"dark",bevel=.014)
    box(q+V((0,f_*.155,ZT+.34)),(.485,.03,.56),"dark",bevel=.012)
    for x in (-.218,.218):
        for z in (.09,.59): bolt(q+V((x,f_*.17,ZT+z)),(0,f_,0),"brass",.018,.014)
    for x in (-.12,.12): sweep(curve([q+V((x,-f_*.10,ZT+.64)),q+V((x*1.1,-f_*.17,ZT+.74)),q+V((x*1.3,-f_*.24,ZT+.40)),q+V((x*1.3,-f_*.26,ZT+.06))],6),.024,"black",10)
if not NS and not IC:
    for s_ in (-1,1):
        q=P(s_*.79,-.33,ZT); box(q+V((0,0,.02)),(.48,.66,.04),"dark",bevel=.012)
        for x in (-.20,.20):
            for y in (-.29,.29): bolt(q+V((x,y,.04)),up,"brass",.020,.018)
        if s_==SC:
            box(q+V((-s_*.10,0,.24)),(.14,.54,.44),"steel",bevel=.020); box(q+V((-s_*.02,0,.25)),(.04,.50,.39),"dark",bevel=.010)
            for y in (-.10,.10): sweep(curve([q+V((-s_*.12,y,.44)),q+V((-s_*.16,y*1.05,.54)),q+V((-s_*.27,y*1.15,.42)),q+V((-s_*.34,y*1.2,.16))],6),.024,"black",10)
        else: box(q+V((0,0,.055)),(.34,.42,.05),"steel",bevel=.014); lathe([(.07,.10),(.10,.10)],"brass",q,up,24,bevel=.010)
    box(P(0,-1.285,ZT+.21),(.34,.13,.42),"steel",bevel=.018)
# ------------------------------------------------------------------------------------------------- fluid surface
part("fluid"); rng=np.random.default_rng(4); NR,NA=54,224
rr=np.linspace(.10,RW-.085,NR); aa=np.arange(NA)*2*pi/NA; RR,AA=np.meshgrid(rr,aa,indexing="ij")
modes=[]
for i in range(110):
    r0=.14+.66*rng.random(); m=int(rng.integers(1,7)); w=(.75-.55*(r0-.14)/.66); n=max(1,round(m*w*(.8+.4*rng.random()))); modes.append((r0,.022+.05*rng.random(),m,n,rng.random()*2*pi,3.2+2.*rng.random(),1/(m**.3)))
def mesh(nv,faces):
    me=bpy.data.meshes.new("f"); me.from_pydata([(0,0,0)]*nv,[],faces); me.color_attributes.new("c","FLOAT_COLOR","POINT"); me.materials.append(M["fluid"]); o=bpy.data.objects.new("f",me); sc.collection.objects.link(o); o.parent=root; o["g"]="fluid"
    for p in me.polygons: p.use_smooth=True
    return o
pool=mesh(NR*NA,[(i*NA+j,(i+1)*NA+j,(i+1)*NA+(j+1)%NA,i*NA+(j+1)%NA) for i in range(NR-1) for j in range(NA)])
NX,NY=56,60; stream=mesh(NX*NY,[(i*NX+j,i*NX+j+1,(i+1)*NX+j+1,(i+1)*NX+j) for i in range(NY-1) for j in range(NX-1)])
sm=[(int(rng.integers(1,4)),rng.random()*2*pi,(rng.random()*2-1)*46,.4+.6*rng.random()) for _ in range(60)]
def put(o,xyz,c):
    me=o.data; me.vertices.foreach_set("co",xyz.astype("f4").ravel()); q=np.repeat(np.clip(c,0,1).ravel()[:,None],4,1); q[:,3]=1; me.color_attributes["c"].data.foreach_set("color",q.astype("f4").ravel()); me.update()
def shade(h,g):
    h=(h-h.mean())/h.std(); g=(g-g.mean())/g.std(); return .34+.09*h+.50*np.exp(-(g/.20)**2)*np.clip(.35+.55*h,0,1)+.16*np.clip(h-1.1,0,1)
def flow(f):
    t=f/NF; h=np.zeros_like(RR); g=np.zeros_like(RR)
    for i,(r0,w,m,n,ph_,k,a) in enumerate(modes):
        q=a*np.exp(-((RR-r0)/w)**2)*np.cos(m*AA+k*m*.35*np.log(RR)-2*pi*n*t+ph_); h+=q; g+=q*(1 if i%2 else -1)*(1.3 if i%3 else .4)
    put(pool,np.stack([cb.x+RR*np.cos(AA),cb.y+RR*np.sin(AA),ZF-.05*np.exp(-(RR/.27)**2)+.0035*h],-1),shade(h,g))
    s=np.linspace(0,1,NY)[:,None]; q=np.linspace(-1,1,NX)[None,:]; y0=cb.y+math.cos(gap)*(RW-.10)-.06; yy=y0+(YL*FF+.015-y0)*s; hw=HC+(HL*(1 if NS else 1.12)-HC)*s**1.5; h=np.zeros((NY,NX)); g=np.zeros((NY,NX))
    for i,(n,p_,kx,a) in enumerate(sm):
        w=a*np.cos(kx*q*.55+p_+.8*np.sin(2*q+p_))*np.cos(2*pi*n*((yy-y0)/1.7-t)+p_*3); h+=w; g+=w*(1 if i%2 else -1)
    zz=ZF-.02-(ZF-.02-ZL-.03)*s**1.3-.012*np.clip((s-.8)/.2,0,1)**2; put(stream,np.stack([q*hw,np.broadcast_to(yy,h.shape),zz+.0035*h*(1-.8*np.clip((s-.75)/.25,0,1))],-1),shade(h,g)*(1-.35*np.clip((s-.7)/.3,0,1))+.17*np.clip((s-.35)/.65,0,1)**1.5)

# ------------------------------------------------------------------------------------------------- camera, light
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
T=7; cam.type="ORTHO"; cam.sensor_fit="HORIZONTAL"; cam.ortho_scale=T; cam.clip_end=100; r=sc.render
if A.pitch is None: co.rotation_euler=(pi/4,0,0); co.location=(0,-20,20); r.pixel_aspect_x=1
else: q=math.radians(A.pitch); co.rotation_euler=(pi/2-q,0,0); co.location=V((0,-math.cos(q),math.sin(q)))*28+V((0,0,.2))
r.engine="CYCLES"; r.resolution_x=r.resolution_y=T*A.px; r.film_transparent=True; r.image_settings.color_mode="RGBA"; r.image_settings.color_depth="16"
r.threads_mode="FIXED"; r.threads=A.threads; r.use_persistent_data=True; r.filter_size=1.1
c=sc.cycles; c.samples=A.samples; c.use_denoising=True; c.max_bounces=5; c.transparent_max_bounces=6; c.use_adaptive_sampling=True; c.adaptive_threshold=.02
sc.view_settings.view_transform="Standard"
def sun(d,e,ang,col=(1,1,1)):
    l=bpy.data.lights.new("s","SUN"); l.energy=e; l.angle=math.radians(ang); l.color=col; o=bpy.data.objects.new("s",l); sc.collection.objects.link(o); o.rotation_euler=V(d).to_track_quat("-Z","Y").to_euler(); return o
key=sun((.55,-.02,-1.),6.6,6,(1,.96,.87)); rim=sun((-1.,.55,-.6),.8,25,(1.,.74,.5)); cast=sun((1.,.12,-1.),4,5); cast.hide_render=True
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
lobe((0,0,1),-1.,1.,(.50,.54,.55),.30); lobe((-.55,-.35,.85),.80,.93,(1,.95,.84),2.8); lobe((.75,.5,.55),.86,.97,(.75,.82,1.),.7); lobe((.5,-.8,-.25),.55,.95,(1,.55,.28),.5); lobe((-.9,.2,-.1),.7,.97,(1,.55,.25),.55)
wo=N("ShaderNodeOutputWorld"); nt.links.new(acc,wo.inputs[0]); black=N("ShaderNodeBackground"); black.inputs[1].default_value=0; amb=N("ShaderNodeBackground"); amb.inputs[1].default_value=1.
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.30)); plane=bpy.context.object; plane.is_shadow_catcher=True
flow(0)
meshes=[o for o in bpy.data.objects if o.type=="MESH" and o is not plane]; moving={o for o in meshes if o.parent in ([wheel,pinion] if IC else [wheel,pinion,rock,*rods])}; liquid={pool,stream}; lamps={o for o in meshes if o.data.materials[0].name=="led"}
def simple(name,kind):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); a=n.new("ShaderNodeOutputMaterial"); b=n.new(kind); m.node_tree.links.new(b.outputs[0],a.inputs[0]); return m
hold=simple("hold","ShaderNodeHoldout"); lamp=simple("lamp","ShaderNodeEmission"); hot=simple("hot","ShaderNodeEmission"); hot.node_tree.nodes["Emission"].inputs[1].default_value=5.
def border(l,t,rr,b): r.use_border=True; r.border_min_x=.5+l/T; r.border_max_x=.5+rr/T; r.border_min_y=.5-b/T; r.border_max_y=.5-t/T
ANG={"north":0,"west":90,"south":180,"east":270}
def pose(f):
    q=2*pi*f/NF; 
    wheel.rotation_euler=(0,0,q/3); pinion.rotation_euler=(0,0,-q); flow(f)
    if not IC:
        rock.rotation_euler=(0,-.17*math.sin(q),0)
        for r_,s_ in zip(rods,(-1,1)): r_.location.z=zb+s_*arm*math.sin(.17*math.sin(q))
for o in meshes:
    o["m"]=o.data.materials[0].name
hidden=set(A.hide.split(","))
RX=lambda a:Matrix.Rotation(math.radians(a),4,"X"); RY=lambda a:Matrix.Rotation(math.radians(a),4,"Y"); RZ=lambda a:Matrix.Rotation(math.radians(a),4,"Z")
def scatter(W):
    for o in list(bpy.data.objects):
        if o.get("g") in W and o.parent is root: c_,t_,R_=W[o["g"]]; o.matrix_basis=Matrix.Translation(V(c_)+V(t_))@R_@Matrix.Translation(-V(c_))@o.matrix_basis
if A.wreck:
    hidden|={"trim","fluid","pile"}
    scatter({"wheel":((0,.45,.6),(.40,.16,-.20),RZ(20)@RX(-34)@RY(22)),"dome":((0,-1.4,.4),(-.03,-.04,-.12),RZ(-10)@RY(13)@RX(-5)),"beam":((0,-1.44,1.1),(.16,.34,-.62),RZ(38)@RY(-15)),"gate":((0,1.43,.5),(-.26,-.10,-.36),RZ(-19)@RX(20)@RY(-17)),"motor":((0,-.7,.3),(-.08,-.06,-.16),RZ(20)@RX(18)),"feed":((0,-.6,.3),(.10,.02,-.10),RZ(13)),"mount":((0,-1.55,.3),(.06,-.05,-.16),RZ(-15)@RX(15)),"chute":((0,1.7,.2),(.08,-.05,-.24),RZ(9)@RX(-9)),"basin":((0,.45,.3),(.02,0,-.06),RZ(5)@RX(-3)),"deck":((0,-.3,0),(0,0,-.02),RZ(-1.5)),"inlet":((0,-2.,0),(-.03,-.03,-.03),RZ(-4))})
if A.icon: hidden|={"trim","pile","gate","motor","feed","beam","mount"}
for d_ in A.dirs.split(","):
    th=math.radians(A.angle if A.angle is not None else ANG[d_]); root.rotation_euler=(0,0,th); root.location=(0,0,0) if IC else Matrix.Rotation(th,3,'Z')@V((0,.5*FF,0)); bpy.context.view_layer.update()
    for ps in A.passes.split(","):
        shadow=ps in("shadow","contact"); plane.hide_render=not shadow; r.use_border=False
        key.hide_render=rim.hide_render=shadow; cast.hide_render=ps!="shadow"
        nt.links.new({"shadow":black.outputs[0],"contact":amb.outputs[0]}.get(ps,acc),wo.inputs[0])
        key.hide_render=rim.hide_render=shadow or ps in("led","lit")
        if ps in("led","lit"): nt.links.new(black.outputs[0],wo.inputs[0])
        for o in meshes:
            # fluid and wheel are sheets of their own; the wheel goes on top of the fluid
            gone=o["g"] in hidden or (o in moving and ps in("body","led","lit")) or (o in liquid and ps in("body","moving","led","shadow","contact")); under=o in moving and ps in("fluid","gloss")
            o.visible_camera=not shadow and not under and not(ps=="lit" and o in liquid); o.hide_render=gone; m=bpy.data.materials[o["m"]]
            if ps in("fluid","gloss") and o not in liquid and not under: m=hold
            if ps=="gloss" and o in liquid: m=M["gloss"]
            if ps=="moving" and o not in moving: m=hold
            if ps=="led": m=lamp if o in lamps else hold
            if ps=="lit" and o in liquid: m=hot
            o.data.materials[0]=m
        if ps in("moving","fluid","gloss"):            # only the part of the frame that changes
            Q=[]
            for o in (moving if ps=="moving" else liquid):
                for k in o.bound_box: q=o.matrix_world@V(k); Q.append((q.x,-(q.y+q.z)/RT))
            b=(min(p[0] for p in Q)-.05,min(p[1] for p in Q)-.06,max(p[0] for p in Q)+.05,max(p[1] for p in Q)+.06); border(*b); open(os.path.join(A.out,f"{d_}-{ps}.txt"),"w").write(" ".join(f"{v:.4f}" for v in b))
        elif A.border and not shadow: border(*[float(v) for v in A.border.split(",")])
        fs=[0] if ps not in("moving","fluid","gloss") else (range(NF) if A.frames=="all" else [int(v) for v in A.frames.split(",")])
        for f in fs:
            pose(f); r.filepath=os.path.join(A.out,f"{d_}-{ps}-{f:02d}.png"); bpy.ops.render.render(write_still=True)
