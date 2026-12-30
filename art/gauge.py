"""Models and renders the gauge: a display of 5 by 20 square lights in a rack, a slider that rides along it and a warning lamp on top.
See studio.py for units, camera and materials. +Y is the full end. Facing east the rack lies on its side."""
from studio import *

M.update(
  shell=worn("shell","#7d7f66","#565a48",rust=("#4a2611","#a05f1f"),chip=.44,rust_amt=.55,streak=.7,grime=.6,dust=.08,scratch=.4,metallic=.35,rough=.44),
  hose=worn("hose","#8a6a32","#5f4520",bare=("#b08d4c","#7a5c2c"),rust=("#33200f","#5a3a18"),chip=.2,rust_amt=.3,rough=.6,grime=.7,dust=.0,streak=.2),
  board=plain("board","#030303",.60), pixel=plain("pixel","#181b1e",.40), bulb=plain("bulb","#4a514b",.08), ivory=plain("ivory","#d9d2bd",.35), tag=plain("tag","#e8e8e8",.45),
  ceramic=plain("ceramic","#cfcdc4",.25), redtip=plain("redtip","#c4201a",.3), greentip=plain("greentip","#1f9a3a",.3), redwire=plain("redwire","#a81d17",.4),
)
for k,q in (("board",0.),("pixel",.25)): next(n for n in M[k].node_tree.nodes if n.type=="BSDF_PRINCIPLED").inputs["Specular IOR Level"].default_value=q   # or the board would mirror the sky and look grey
STRAIGHT.update({"panel","pixel","slider","tag","bulb"})
IC=A.icon; Z0,ZR=-.27,.06                        # ground, top of the rails
ROWS,COLS,MARKS=(6,3,6) if IC else (20,5,10)     # the icon shows a short gauge with large lights
CUT=.635 if IC else 0.; LO,HI=-1.25+CUT,1.25-CUT  # bottom and top of the scale
YS,YN=-1.80+CUT,1.93-CUT                          # south and north ends
PITCH=(HI-LO)/ROWS; RAIL=.375                     # a light every eight pixels of the finished sprite, so all of them come out equally sharp
def F(x,y,z): return P(x,y+CUT,z)                 # places on the foot and on the head
def H(x,y,z): return P(x,y-CUT,z)

def slab(x0,y0,x1,y1,c): return lambda z:[P(x,y,z) for x,y in ((x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),(x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c))]
def block(x,y0,y1,z0,z1,lean,mat,c=.05,bevel=.012):
    """A housing whose sides lean in, like the game's combinators."""
    a,b=slab(-x,y0,x,y1,c),slab(-x+lean,y0+lean*1.1,x-lean,y1-lean*.6,c); loft([a(z0),b(z1)],mat,bevel=bevel)

# sled and housings
part("frame")
loft([slab(-.465,YS-.02,.465,YN,.07)(Z0),slab(-.465,YS-.02,.465,YN,.07)(Z0+.07),slab(-.44,YS+.01,.44,YN-.02,.07)(Z0+.10)],"dark",bevel=.010)
block(.44,YS+.01,LO-.035,Z0+.09,ZR+.045,.05,"shell"); block(.44,HI-.01,YN-.02,Z0+.09,ZR+.03,.04,"shell")
box(P(0,(LO+HI)/2,Z0+.13),(.80*LF,(HI-LO+.10)*FF,.10),"void",bevel=0.)
for s in (-1,1):
    box(P(s*RAIL,(LO+HI)/2-.02,(Z0+.09+ZR)/2),(.115*LF,(HI-LO+.06)*FF,ZR-Z0-.09),"steel",bevel=.010)
    for y in (LO+.02,(2*LO+HI)/3,(LO+2*HI)/3,HI-.02): bolt(P(s*(RAIL+.052),y,-.06),(s,0,0),"dark",.022,.016)
    for y in (YS+.20,(LO*3+HI)/4,(LO+HI)/2,(LO+HI*3)/4,YN-.31): box(P(s*.462,y,Z0+.05),(.05*LF,.13*FF,.09),"dark",bevel=.010); bolt(P(s*.475,y,Z0+.095),up,"steel",.018,.014)
# the scale on the left rail and a toothed rack for the slider on the right one
for i in range(MARKS+1):
    long=i%5==0; box(P(-RAIL+(.0 if long else .018),LO+.012+(HI-LO-.024)*i/MARKS,ZR+.008),((.095 if long else .055)*LF,.018*FF,.036),"ivory",bevel=0.)   # high enough to stay clear of the dents in the rail
for i in range(40): box(P(RAIL+.012,LO+.03+(HI-LO-.06)*i/39,ZR+.010),(.060*LF,.030*FF,.024),"gear",bevel=.004)

# the display: a black board with square lights; their tops lie two sprite pixels above the ground plane
part("panel"); ZL=2/64*RT; board=box(P(0,(LO+HI)/2,ZL-.050),(.633*LF,(HI-LO+.05)*FF,.080),"board",bevel=.004)
part("pixel"); rows=[]; half=PITCH*.375
for i in range(ROWS):
    y=LO+PITCH*(i+.5); rows.append([])
    for j in range(COLS):
        cx_=(j-(COLS-1)/2)*PITCH; sq=slab(cx_-half,y-half,cx_+half,y+half,half*.36); rows[-1].append(loft([sq(ZL-.03),sq(ZL)],"pixel"))
pixels=[o for q in rows for o in q]

# foot: louvres on the sloping front, a plate for the label, a relief valve and a ribbed hose
part("frame")
zf=ZR+.045
box(F(-.02,-1.50,zf+.006),(.37*LF,.30*FF,.02),"dark",bevel=.010); box(F(-.02,-1.50,zf+.014),(.29*LF,.225*FF,.018),"black",bevel=.004)
for x in (-.17,.13):
    for y in (-1.625,-1.375): bolt(F(x-.0,y,zf+.016),up,"steel",.016,.012)
if FF>LF or A.angle is not None:
    for i in range(6): beam(F(-.22+.075*i,-1.788,Z0+.15),F(-.22+.075*i,-1.760,ZR-.02),.030,.03,"black",bevel=.004)
    box(F(-.033,-1.796,Z0+.135),(.50*LF,.02,.022),"steel",bevel=.004); box(F(-.033,-1.760,ZR+.002),(.50*LF,.02,.022),"steel",bevel=.004)
else:
    for i in range(5): beam(F(-.425,-1.68+.085*i,Z0+.15),F(-.402,-1.68+.085*i,ZR-.02),.035,.03,"black",bevel=.004)
# head: warning lamp in a cage, connector studs behind it
part("frame"); yl=1.555; zh=ZR+.03
lathe([(0,.245),(.045,.245)],"dark",H(0,yl,zh),up,40,bevel=.008); bolts(H(0,yl,zh+.045),up,.215,8,"steel",.017,.014); lathe([(.04,.185),(.085,.185),(.10,.165)],"brass",H(0,yl,zh),up,36,bevel=.006)
part("bulb"); bulb=lathe([(.08,.155),(.13,.155)]+[(.13+math.sin(t)*.135,math.cos(t)*.155) for t in [pi/2*i/9 for i in range(1,9)]]+[(.265,.012)],"bulb",H(0,yl,zh),up,32)
part("frame")
if not IC:
    for t in (pi/4,-pi/4): sweep([H(0,yl,zh+.09)+V((math.cos(q)*math.cos(t)*.180,math.cos(q)*math.sin(t)*.180,math.sin(q)*.195)) for q in [pi*i/16 for i in range(17)]],.011,"steel",8)
# wire terminals and the relief valve sit at opposite ends: upright, the terminals are at the foot; lying down, at the head
def valve(v):
    lathe([(0,.055),(.05,.055)],"brass",v,up,16,bevel=.006); lathe([(.05,.032),(.12,.032),(.13,.045),(.155,.045)],"brass",v,up,14,bevel=.004)
def terminals(side,cable,entry,bar):
    """Red and green insulators on one bracket, each with a cable that runs into the housing."""
    for s,tip,wire in ((-1,"redtip","redwire"),(1,"greentip","wire")):
        c=side(s); k=-s if UP else s; lathe([(-.02,.045),(.06,.045)],"dark",c,up,16,bevel=.006); mirror=lambda q: V((k*q[0],q[1],q[2]))
        lathe([(.10,.036),(.12,.054),(.145,.054),(.158,.036),(.166,.036),(.18,.054),(.205,.054),(.215,.036)],"ceramic",c,up,18); lathe([(.215,.058),(.25,.058),(.262,.044)],tip,c,up,18); lathe([(.262,.034),(.288,.038),(.312,.022)],"ceramic",c,up,14)
        sweep(curve([c+mirror(q) for q in cable],8),.020,wire,10); e=c+mirror(entry[0])
        lathe([(0,.046),(.030,.046),(.042,.030)],"dark",e,entry[1],16,bevel=.005); lathe([(.050,.056),(.115,.056)],"dark",c,up,18,bevel=.008)
    a,b=side(-1),side(1); beam(a+V((0,0,bar)),b+V((0,0,bar)),.050,.042,"steel",bevel=.008)
    for t in (.25,.75): bolt(a.lerp(b,t)+V((0,0,bar+.019)),up,"dark",.020,.014)
UP=FF>LF
if UP:                             # red is on the right here
    terminals(lambda s: F(-s*.345,-1.715,ZR+.02),[(0,-.03,.045),(.03,-.10,.05),(.055,-.13,-.03),(.05,-.10,-.12)],((.05,-.085,-.12),(0,-1,0)),.075)
    v=H(.330,1.785,zh); valve(v); hoses(curve([v+V((-.02,.03,.03)),v+V((-.10,.12,.10)),H(.0,1.90,zh+.12),H(-.24,1.875,zh+.10),H(-.375,1.78,zh+.05),H(-.43,1.66,zh-.05),H(-.455,1.60,Z0+.12)],14),.040,"hose",19)
else:
    terminals(lambda s: H(s*.345,1.80,ZR),[(0,-.03,.045),(.02,-.13,.07),(-.01,-.24,.03),(-.05,-.30,-.02)],((-.05,-.30,-.045),up),.085)
    v=F(.315,-1.40,zf); valve(v); hoses(curve([F(.31,-1.52,zf-.02),F(.315,-1.56,zf+.09),F(.33,-1.66,zf+.10),F(.38,-1.75,zf-.02),F(.44,-1.76,Z0+.12)],40),.044,"hose",13)

# slider: a carriage on the two rails with a needle across the display; drawn at the middle of the scale
part("slider"); MIDY=(LO+HI)/2
for s in (-1,1):
    box(P(s*RAIL,MIDY,ZR+.045),(.145*LF,.185*FF,.060),"ochre",bevel=.012); box(P(s*(RAIL+.055),MIDY,ZR-.01),(.035*LF,.13*FF,.10),"ochre",bevel=.008); bolt(P(s*RAIL,MIDY,ZR+.075),up,"steel",.030,.016)
    loft([[P(s*(RAIL-.06),MIDY-.045,z),P(s*(RAIL-.06),MIDY+.045,z),P(s*(RAIL-.105),MIDY,z)] for z in (ZR+.045,ZR+.075)],"ochre",bevel=.004)
box(P(0,MIDY,ZR+.062),(.56*LF,.030*FF,.028),"ivory",bevel=.006)
# threshold tag: enamel, tinted by the game; also drawn at the middle of the scale
part("tag")
loft([[P(x,y+MIDY,z) for x,y in ((-RAIL-.095,-.040),(-RAIL+.012,-.040),(-RAIL+.062,0),(-RAIL+.012,.040),(-RAIL-.095,.040))] for z in (ZR+.012,ZR+.036)],"tag",bevel=.006)

# ------------------------------------------------------------------------------------------------- passes
meshes=[o for o in bpy.data.objects if o.type=="MESH" and o is not plane]
g=Graph("hot"); hot=g.m; em=g.n("ShaderNodeEmission"); face=g.n("ShaderNodeLayerWeight"); face.inputs[0].default_value=.5
g.put(em.inputs[1],g.math("ADD",g.math("MULTIPLY",g.math("POWER",g.math("SUBTRACT",1.,face.outputs[1]),1.6),.95,False),.16,False)); g.link(em.outputs[0],g.n("ShaderNodeOutputMaterial").inputs[0])
root.location=(0,0,0)
ANG={"north":0,"east":270}; MID=ROWS//2
for o in meshes: o["m"]=o.data.materials[0].name
if A.wreck:
    B=lambda o:sum((o.matrix_world@V(k) for k in o.bound_box),V())/8
    bpy.context.view_layer.update(); luck=random.Random(4)
    for o in meshes:
        if o["g"]=="tag" or (o["g"]=="pixel" and luck.random()<.38) or o is bulb: o["gone"]=1
        elif o["g"]=="slider": o.matrix_basis=Matrix.Translation(P(.10,-.55,-.10))@Matrix.Rotation(.5,4,"Z")@o.matrix_basis
        elif o["g"] in ("panel","pixel"):          # the board has come loose, and the lights that are left sit askew
            if o["g"]=="pixel": c_=B(o); o.matrix_basis=Matrix.Translation(c_+V((luck.uniform(-.01,.01),luck.uniform(-.01,.01),0)))@Matrix.Rotation(luck.uniform(-.3,.3),4,"Z")@Matrix.Translation(-c_)@o.matrix_basis
            o.matrix_basis=Matrix.Translation(P(.05,-.03,.02))@Matrix.Rotation(-.055,4,"Z")@Matrix.Rotation(.10,4,"Y")@o.matrix_basis
        elif B(o).y>HI*FF: c_=P(0,1.6,0); o.matrix_basis=Matrix.Translation(c_+P(.06,.02,-.06))@Matrix.Rotation(-.20,4,"Z")@Matrix.Rotation(.12,4,"Y")@Matrix.Translation(-c_)@o.matrix_basis
for d in A.dirs.split(","):
    root.rotation_euler=(0,0,math.radians(A.angle if A.angle is not None else ANG[d])); bpy.context.view_layer.update()
    for ps in A.passes.split(","):
        shade=ps in ("shadow","contact"); lit=ps in ("rowlit","bulblit"); only={"slider":"slider","tag":"tag"}.get(ps); plane.hide_render=not shade
        key.hide_render=rim.hide_render=shade or lit; cast.hide_render=ps!="shadow"
        nt.links.new((black if ps=="shadow" or lit else amb if ps=="contact" else None) and {"shadow":black,"contact":amb}.get(ps,black).outputs[0] or acc,wo.inputs[0])
        for o in meshes:
            loose=o["g"] in ("slider","tag"); o.hide_render=bool(o.get("gone")) or (o["g"]!=only if only else loose and not (A.icon or A.wreck and o["g"]=="slider"))
            o.visible_camera=not shade; o.data.materials[0]=hot if (ps=="rowlit" and o in rows[MID]) or (ps=="bulblit" and o is bulb) or (ps=="iconlit" and (o is bulb or o in sum(rows[:4],[]))) else bpy.data.materials[o["m"]]
        r.filepath=os.path.join(A.out,f"{d}-{ps}.png"); bpy.ops.render.render(write_still=True)
