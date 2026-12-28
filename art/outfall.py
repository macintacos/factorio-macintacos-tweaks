"""Renders the offshore outfall. Units are tiles; +Y points into the water; camera matches Factorio's projection."""
import bpy, bmesh, math, sys, os
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
import argparse
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True); ap.add_argument("--dirs", default="north,east,south,west")
ap.add_argument("--frames", default="0"); ap.add_argument("--px", type=int, default=128)
ap.add_argument("--samples", type=int, default=48); ap.add_argument("--passes", default="main,shadow")
ap.add_argument("--border",default=""); ap.add_argument("--angle",type=float,default=None)
ap.add_argument("--threads", type=int, default=8); ap.add_argument("--icon", action="store_true")
A = ap.parse_args(argv)
NF = 32
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- materials
def srgb(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    return tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in c)+(1,)
def metal(name, base, base2, wear="#a39c8c", rust="#5a2f17", dirt="#14100c", metallic=.55, rough=.42, rust_amt=.5, wear_amt=.8, scale=5., fade_water=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links; N.clear()
    out=N.new("ShaderNodeOutputMaterial"); p=N.new("ShaderNodeBsdfPrincipled")
    tc=N.new("ShaderNodeTexCoord")
    def noise(s,d=6,r=.6,dist=0.,off=0.):
        n=N.new("ShaderNodeTexNoise"); mp=N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value=(off,off*.7,off*1.3)
        L.new(tc.outputs["Object"],mp.inputs[0]); L.new(mp.outputs[0],n.inputs["Vector"])
        n.inputs["Scale"].default_value=s; n.inputs["Detail"].default_value=d; n.inputs["Roughness"].default_value=r; n.inputs["Distortion"].default_value=dist
        return n.outputs["Fac"]
    def ramp(f,a,b,ca=(0,0,0,1),cb=(1,1,1,1)):
        r=N.new("ShaderNodeValToRGB"); L.new(f,r.inputs[0]); e=r.color_ramp.elements
        e[0].position=a; e[0].color=ca; e[1].position=b; e[1].color=cb; return r.outputs[0]
    def mix(f,a,b,mode="MIX"):
        x=N.new("ShaderNodeMix"); x.data_type="RGBA"; x.blend_type=mode
        if isinstance(f,(int,float)): x.inputs[0].default_value=f
        else: L.new(f,x.inputs[0])
        for i,v in ((6,a),(7,b)):
            if isinstance(v,tuple): x.inputs[i].default_value=v
            else: L.new(v,x.inputs[i])
        return x.outputs[2]
    def mth(op,a,b=0.):
        x=N.new("ShaderNodeMath"); x.operation=op; x.use_clamp=True
        for i,v in ((0,a),(1,b)):
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: L.new(v,x.inputs[i])
        return x.outputs[0]
    col=mix(ramp(noise(scale),.35,.65),srgb(base),srgb(base2))
    # rust blotches and streaks
    rm=mth("MULTIPLY",ramp(noise(scale*1.6,8,.7,.6,3.),.52,.66),rust_amt)
    col=mix(rm,col,srgb(rust))
    # worn edges: where the bevelled normal departs from the true normal
    bv=N.new("ShaderNodeBevel"); bv.samples=6; bv.inputs["Radius"].default_value=.022
    g=N.new("ShaderNodeNewGeometry"); d=N.new("ShaderNodeVectorMath"); d.operation="DOT_PRODUCT"
    L.new(bv.outputs[0],d.inputs[0]); L.new(g.outputs["Normal"],d.inputs[1])
    e=ramp(d.outputs["Value"],.80,.985,(1,1,1,1),(0,0,0,1))
    e=mth("MULTIPLY",e,mth("MULTIPLY",ramp(noise(scale*3,6,.7,0,7.),.38,.6),wear_amt))
    col=mix(e,col,srgb(wear))
    # grime in the crevices
    ao=N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value=.16; ao.samples=8
    col=mix(ramp(ao.outputs["AO"],.35,.85,(.92,.92,.92,1),(0,0,0,1)),col,srgb(dirt))
    L.new(col,p.inputs["Base Color"])
    p.inputs["Metallic"].default_value=metallic
    rr=N.new("ShaderNodeMapRange"); L.new(noise(scale*2,5,.6,0,11.),rr.inputs[0]); rr.inputs[3].default_value=rough-.12; rr.inputs[4].default_value=rough+.25
    L.new(rr.outputs[0],p.inputs["Roughness"])
    bp=N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value=.35; bp.inputs["Distance"].default_value=.02
    L.new(noise(scale*4,6,.65,0,5.),bp.inputs["Height"]); L.new(bp.outputs[0],p.inputs["Normal"])
    sh=p.outputs[0]
    if fade_water:
        sx=N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Position"],sx.inputs[0])
        mr=N.new("ShaderNodeMapRange"); L.new(sx.outputs[2],mr.inputs[0]); mr.inputs[1].default_value=-.34; mr.inputs[2].default_value=-.10
        t=N.new("ShaderNodeBsdfTransparent"); ms=N.new("ShaderNodeMixShader"); L.new(mr.outputs[0],ms.inputs[0]); L.new(t.outputs[0],ms.inputs[1]); L.new(sh,ms.inputs[2]); sh=ms.outputs[0]
    L.new(sh,out.inputs[0]); return m
def flat(name,c,rough=.8,metallic=0.,emit=0.):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=srgb(c); p.inputs["Roughness"].default_value=rough; p.inputs["Metallic"].default_value=metallic
    return m
M=dict(
 pipe =metal("pipe","#8d9484","#6f7566",rust="#6b3d1c",rust_amt=.75,metallic=.6,rough=.38),
 teal =metal("teal","#3f6a62","#2c4f4c",wear="#b3a68c",rust="#5e3319",rust_amt=1.,metallic=.3,rough=.4,wear_amt=1.,scale=6.),
 steel=metal("steel","#5a4d47","#413733",wear="#a4968a",rust="#5d3320",rust_amt=.6,metallic=.6,rough=.42),
 frame=metal("frame","#6a5a52","#4b3e38",wear="#a99a8d",rust="#6a3a22",rust_amt=.8,metallic=.5,rough=.5,fade_water=True),
 copper=metal("copper","#c0693f","#93482b",wear="#e7a77d",rust="#4d2415",rust_amt=.45,metallic=.65,rough=.36),
 brass=metal("brass","#a98a3c","#7d6328",wear="#dcc683",rust="#553c18",rust_amt=.5,metallic=.7,rough=.35),
 red  =metal("red","#9c3a22","#702818",wear="#c9a58c",rust="#3c1a10",rust_amt=.5,metallic=.3,rough=.4,wear_amt=1.),
 dark =flat("dark","#0b0a09",.95), glass=flat("glass","#0e1212",.12,.0),
)
# ---------------------------------------------------------------- geometry helpers
root=bpy.data.objects.new("root",None); sc.collection.objects.link(root)
wheel=bpy.data.objects.new("wheel",None); sc.collection.objects.link(wheel); wheel.parent=root
def add(me,mat,parent=None,bevel=.008,smooth=True):
    o=bpy.data.objects.new("o",me); sc.collection.objects.link(o); o.parent=parent or root; me.materials.append(M[mat])
    if smooth:
        for p in me.polygons: p.use_smooth=True
    if bevel:
        b=o.modifiers.new("b","BEVEL"); b.width=bevel; b.segments=2; b.limit_method="ANGLE"; b.angle_limit=math.radians(40); b.harden_normals=False
    e=o.modifiers.new("n","WEIGHTED_NORMAL"); e.keep_sharp=True
    return o
def lathe(profile,mat,axis="Y",at=(0,0,0),seg=48,parent=None,bevel=0,tilt=0.,closed=False):
    """profile: (position along axis, radius) pairs"""
    bm=bmesh.new(); rings=[]
    for t,r in profile:
        rings.append([bm.verts.new((r*math.cos(2*math.pi*i/seg),t,r*math.sin(2*math.pi*i/seg))) for i in range(seg)])
    for a,b in zip(rings,rings[1:]):
        for i in range(seg): bm.faces.new((a[i],a[(i+1)%seg],b[(i+1)%seg],b[i]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    R={"Y":Matrix(),"Z":Matrix.Rotation(math.pi/2,4,"X"),"X":Matrix.Rotation(-math.pi/2,4,"Z")}[axis]
    bm.transform(Matrix.Translation(at)@Matrix.Rotation(tilt,4,"X")@R)
    for e in bm.edges:
        if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(35): e.smooth=False
    me=bpy.data.meshes.new("l"); bm.to_mesh(me); return add(me,mat,parent,bevel)
def box(c,s,mat,rot=None,bevel=.012,parent=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bm.transform(Matrix.Diagonal((*s,1)))
    if rot: bm.transform(rot.to_4x4())
    bm.transform(Matrix.Translation(c)); me=bpy.data.meshes.new("b"); bm.to_mesh(me); return add(me,mat,parent,bevel,False)
def beam(a,b,w,h,mat,parent=None):
    a,b=Vector(a),Vector(b); d=b-a; q=d.to_track_quat("Y","Z"); return box((a+b)/2,(w,d.length,h),mat,q.to_matrix(),.008,parent)
def bolts(y,r,n,mat="steel",axis="Y",at=(0,0,0),size=.026,length=.03,parent=None,phase=0.):
    for i in range(n):
        t=2*math.pi*(i+phase)/n
        p=(at[0]+r*math.cos(t),at[1]+y,at[2]+r*math.sin(t)) if axis=="Y" else (at[0]+r*math.cos(t),at[1]+r*math.sin(t),at[2]+y)
        lathe([(-length/2,size),(length/2,size)],mat,axis,p,6,parent)
def torus(R,r,mat,at,parent=None,axis="Z",seg=40,s2=10):
    bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=r,major_segments=seg,minor_segments=s2)
    o=bpy.context.object; me=o.data; bpy.data.objects.remove(o)
    T=Matrix.Translation(at)@(Matrix.Rotation(math.pi/2,4,"X") if axis=="Y" else Matrix())
    me.transform(T); return add(me,mat,parent,0)

# ---------------------------------------------------------------- the machine
Z=.17                                # height of the discharge axis
# inlet neck: meets the vanilla pipe at ground level, rises into the housing
lathe([(-.50,.30),(-.43,.30),(-.43,.275),(-.2,.275)],"pipe",at=(0,0,.0))
lathe([(-.405,.36),(-.335,.36)],"pipe",bevel=.01); bolts(-.325,.318,12,"steel",at=(0,0,0))
# valve housing: squat cast drum
lathe([(-.28,.30),(-.24,.37),(.22,.385),(.30,.36),(.34,.30)],"teal","Z",(0,-.02,.06),56)
for a in range(8):                   # cast ribs
    t=2*math.pi*(a+.5)/8; box((.385*math.cos(t),-.02+.385*math.sin(t),.05),(.05,.045,.44),"teal",Matrix.Rotation(t,3,"Z"),.012)
lathe([(.36,.335),(.42,.335)],"steel","Z",(0,-.02,.03),48,bevel=.012); bolts(.465,.285,10,"brass","Z",(0,-.02,.0),.024,.035)
# bonnet, yoke and stem
lathe([(.42,.17),(.50,.15),(.58,.10),(.62,.10)],"steel","Z",(0,-.02,.03),32)
for s in (-1,1): beam((.12*s,-.02,.46),(.075*s,-.02,.74),.04,.05,"steel")
box((0,-.02,.74),(.2,.07,.045),"steel")
lathe([(.5,.028),(.93,.028)],"brass","Z",(0,-.02,.0),16)
# handwheel (spins)
wheel.location=(0,-.02,.83)
torus(.235,.034,"red",(0,0,0),wheel); lathe([(-.045,.062),(.05,.062)],"red","Z",(0,0,0),20,wheel,.01)
for i in range(5):
    t=2*math.pi*i/5; beam((.03*math.cos(t),.03*math.sin(t),0),(.225*math.cos(t),.225*math.sin(t),0),.042,.03,"red",wheel)
# actuator motor on the flank
lathe([(-.2,.10),(-.17,.125),(.1,.125),(.13,.10)],"steel","Y",(.40,-.05,.33),28)
for i in range(6): lathe([(-.008,.142),(.008,.142)],"steel","Y",(.40,-.18+i*.045,.33),28)
box((.30,-.02,.36),(.16,.14,.12),"steel")
# housing outlet flange
lathe([(.33,.345),(.40,.345)],"steel",at=(0,0,Z),bevel=.012); bolts(.41,.30,12,"brass",at=(0,0,Z))
# copper bellows
prof=[]
for i in range(49):
    f=i/48; prof.append((.40+.24*f,.268+.028*math.cos(2*math.pi*f*5)))
lathe(prof,"copper",at=(0,0,Z),seg=56)
lathe([(.63,.325),(.69,.325)],"steel",at=(0,0,Z),bevel=.012); bolts(.70,.288,12,"brass",at=(0,0,Z))
# sight-glass section
lathe([(.69,.262),(.935,.262)],"pipe",at=(0,0,Z))
box((0,.82,Z+.225),(.20,.20,.10),"steel",bevel=.018); box((0,.82,Z+.272),(.135,.145,.012),"glass",bevel=0)
for s in (-1,1): box((0,.82+s*.0,Z+.284),(.018,.15,.014),"steel",bevel=0)
# bell mouth
lathe([(.93,.27),(.95,.335),(1.0,.335),(1.01,.285),(1.10,.31),(1.19,.365),(1.25,.425),(1.31,.43),(1.31,.375),(1.26,.36),(1.16,.30),(1.05,.25),(.9,.24)],"teal",at=(0,0,Z),seg=64,closed=True)
torus(.405,.032,"teal",(0,1.30,Z),axis="Y",seg=56)
bolts(1.02,.31,12,"brass",at=(0,0,Z))
lathe([(.94,.25),(.99,.25)],"dark",at=(0,0,Z)); lathe([(.95,.236),(1.05,.246),(1.12,.272)],"dark",at=(0,0,Z),closed=True)
for a in range(8):
    t=2*math.pi*(a+.5)/8; R=Matrix.Rotation(-t,3,"Y"); c=Vector((.345*math.cos(t),1.12,Z+.345*math.sin(t))); box(c,(.075,.2,.028),"teal",R,.008)
# support frame: rails, saddles, legs standing in the water
for s in (-1,1):
    x=.40*s
    beam((x,-.36,-.12),(x,1.14,-.12),.075,.09,"frame")
    beam((x,.98,-.10),(x*1.16,1.06,-.42),.07,.07,"frame"); beam((x,.46,-.10),(x*1.16,.44,-.42),.07,.07,"frame")
    beam((x*1.12,.50,-.30),(x*1.12,.98,-.13),.035,.045,"frame")
    box((x*1.05,-.30,-.15),(.2,.17,.06),"frame"); lathe([(-.03,.03),(.03,.03)],"brass","Z",(x*1.22,-.30,-.10),6)
    for y in (.80,1.06): beam((x,y,-.12),(.24*s,y,Z-.17),.05,.05,"frame")
    for y in (-.1,.2,.6,.9): lathe([(-.012,.02),(.012,.02)],"steel","X",(x+.042*s,y,-.12),6)
for y in (.46,.80,1.06): beam((-.42,y,-.13),(.42,y,-.13),.055,.06,"frame")
# strap over the pipe
torus(.274,.02,"steel",(0,.735,Z),axis="Y"); torus(.274,.02,"steel",(0,.915,Z),axis="Y")

# ---------------------------------------------------------------- camera, light, render
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co
cam.type="ORTHO"; cam.sensor_fit="HORIZONTAL"; T=5; cam.ortho_scale=T; cam.clip_end=100
co.rotation_euler=(math.radians(45),0,0); co.location=(0,-20,20)
r=sc.render; r.engine="CYCLES"; r.resolution_x=r.resolution_y=T*A.px; r.pixel_aspect_x=math.sqrt(2); r.pixel_aspect_y=1
r.film_transparent=True; r.image_settings.file_format="PNG"; r.image_settings.color_mode="RGBA"; r.image_settings.color_depth="16"; r.threads_mode="FIXED"; r.threads=A.threads
c=sc.cycles; c.samples=A.samples; c.use_denoising=True; c.device="CPU"; c.max_bounces=5; c.transparent_max_bounces=8; r.filter_size=1.2
sc.view_settings.view_transform="Standard"; r.use_persistent_data=True
def sun(rot,e,ang,col=(1,1,1)):
    l=bpy.data.lights.new("s","SUN"); l.energy=e; l.angle=math.radians(ang); l.color=col; o=bpy.data.objects.new("s",l); sc.collection.objects.link(o)
    d=Vector(rot); o.rotation_euler=d.to_track_quat("-Z","Y").to_euler(); return o
key=sun((1.0,.12,-1.0),4.2,6,(1,.95,.87)); fill=sun((-.6,1.0,-.9),1.3,40,(.80,.88,1.)); top=sun((0,.35,-1),1.0,30)
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes["Background"]; bg.inputs[0].default_value=(.55,.60,.68,1); bg.inputs[1].default_value=.42
# something for the metal to reflect: gradient sky
nt=w.node_tree; g=nt.nodes.new("ShaderNodeTexGradient"); tc=nt.nodes.new("ShaderNodeTexCoord"); mp=nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value=(0,math.radians(90),0); rp=nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"],mp.inputs[0]); nt.links.new(mp.outputs[0],g.inputs[0]); nt.links.new(g.outputs[0],rp.inputs[0]); nt.links.new(rp.outputs[0],bg.inputs[0])
rp.color_ramp.elements[0].color=(.9,.93,1,1); rp.color_ramp.elements[1].color=(.10,.085,.07,1); rp.color_ramp.elements[0].position=.0; rp.color_ramp.elements[1].position=.75
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,-.16)); plane=bpy.context.object; plane.is_shadow_catcher=True
if A.border:   # tiles relative to the centre: left,top,right,bottom (screen space, y down)
    l,t,rr_,b=[float(v) for v in A.border.split(",")]; r.use_border=True; r.use_crop_to_border=False
    r.border_min_x=.5+l/T; r.border_max_x=.5+rr_/T; r.border_min_y=.5-b/T; r.border_max_y=.5-t/T
hold=bpy.data.materials.new("hold"); hold.use_nodes=True; hn=hold.node_tree; hn.nodes.clear(); ho=hn.nodes.new("ShaderNodeOutputMaterial"); hh=hn.nodes.new("ShaderNodeHoldout"); hn.links.new(hh.outputs[0],ho.inputs[0])
white=bpy.data.materials.new("white"); white.use_nodes=True; hn=white.node_tree; hn.nodes.clear(); ho=hn.nodes.new("ShaderNodeOutputMaterial"); hh=hn.nodes.new("ShaderNodeEmission"); hn.links.new(hh.outputs[0],ho.inputs[0])
ANG={"north":0,"west":90,"south":180,"east":270}
meshes=[o for o in bpy.data.objects if o.type=="MESH" and o is not plane]
fr=range(NF) if A.frames=="all" else [int(x) for x in A.frames.split(",")]
if "remnant" in A.passes or "rshadow" in A.passes:          # knock it apart
    bpy.context.view_layer.update()
    def mv(objs,M4):
        for o in objs: o.data.transform(M4)
    ctr=lambda o: sum((Vector(c) for c in o.bound_box),Vector())/8
    body=[o for o in meshes if o.parent is root]; bell=[o for o in body if ctr(o).y>.89 and ctr(o).z>-.05]; front=[o for o in body if o not in bell and .39<ctr(o).y and ctr(o).z>-.05]; upper=[o for o in body if o not in bell+front and ctr(o).z>.5]
    rest=[o for o in body if o not in bell+front+upper]
    X=lambda a,ax:Matrix.Rotation(math.radians(a),4,ax); P=lambda x,y,z:Matrix.Translation((x,y,z))
    mv(bell,P(.36,1.12,-.02)@X(-52,"Z")@X(24,"X")@P(0,-1.12,-Z)); mv(front,P(-.10,.62,-.05)@X(17,"Z")@X(-9,"X")@P(0,-.62,-Z)); mv(upper,P(-.46,-.28,.02)@X(78,"Y")@X(30,"Z")@P(0,.02,-.6)); mv(rest,P(0,0,-.10)@X(7,"Y")@X(-5,"X"))
    wheel.location=(.52,-.18,-.06); wheel.rotation_euler=(.25,.18,.4)
for d in A.dirs.split(","):
    root.rotation_euler=(0,0,math.radians(ANG[d]))
    for ps in A.passes.split(","):
        for o in meshes:
            o["m"]=o.get("m") or o.data.materials[0].name
            o.data.materials[0]=bpy.data.materials[o["m"]] if ps!="glass" else (white if o["m"]=="glass" else hold)
        if ps in("shadow","rshadow"):
            plane.hide_render=False; fill.hide_render=top.hide_render=True; bg.inputs[1].default_value=0
            for o in meshes: o.visible_camera=False
            fs=[0]
        else:
            plane.hide_render=True; fill.hide_render=top.hide_render=False; bg.inputs[1].default_value=.55
            for o in meshes: o.visible_camera=True
            fs=fr if ps=="wheel" else [0]
        for o in meshes: o.hide_render = ps=="body" and o.parent is wheel
        root.rotation_euler=(0,0,math.radians(A.angle if A.angle is not None else ANG[d]))
        for f in fs:
            if ps not in("remnant","rshadow"): wheel.rotation_euler=(0,0,-math.radians(72*2)*f/NF)
            r.filepath=os.path.join(A.out,f"{d}-{ps}-{f:02d}.png"); bpy.ops.render.render(write_still=True)
