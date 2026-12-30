"""Models and renders the offshore outfall: a geared turbine basin that spills over the shore.
See studio.py for units, camera and materials."""
from studio import *

# ------------------------------------------------------------------------------------------------- the machine
# Two inlets rise into copper surge domes and feed an open basin. A toothed turbine wheel, driven by an electric pinion,
# pushes the fluid under a sluice gate and down an open chute.
NS=FF>1.2 or A.angle is not None
IC=A.icon; ZT=.14; HK=1.18; RW=.85; YB=.32 if NS else .30; YF=.92 if NS else 1.10; YG=YB+(RW+.135)/FF; YL=1.47 if NS else 1.68; HC=.50; HL=.66
YP=-1.5; Y0=-1.40; DX,DY,DR=.61,(-1.02 if NS else -1.06),.335; DH=.40; SC=-1 if A.dirs=="west" else 1      # SC: the side that faces the viewer, east and west
if IC: YL,HL,DX,DY,DR=1.42,.70,.70,-.62,.38
ZF=ZT+.27*HK; ZR=ZT+.40*HK; ZL=ZT+.12*HK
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

# ------------------------------------------------------------------------------------------------- passes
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
