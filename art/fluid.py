"""Looping particle simulation of the jet, its splash and the foam it leaves. Greyscale + alpha, tinted per fluid in game."""
import numpy as np, sys, math
from PIL import Image
from scipy.ndimage import gaussian_filter as G
NF=32; T=NF/30.; PX=64; SS=2; N=5; C=N*PX*SS; R=np.random.default_rng(11)
# nozzle, from outfall.py: where the bellows end, then .265 further along
B=math.radians(44); SB,CB=math.sin(B),math.cos(B); YN=.655+.28*SB+.25*CB; ZN=.485-.28*(1-CB)-.25*SB; SIZE=1.22
WL=-.17; V0=1.8; GR=3.4; RAD=.215
if sys.argv[1:2] and sys.argv[1].startswith("icon"): YN=.565+1.12*(YN-.655); ZN=.485+1.18*(ZN-.485); RAD=.25; WL=-.22; V0=1.35
VIEWS={"north":(0,None),"west":(90,None),"south":(180,None),"east":(270,None)}
YN*=SIZE; ZN*=SIZE; RAD*=SIZE
def view(d):
    a,p=VIEWS[d]; a=math.radians(a); c,s=math.cos(a),math.sin(a)
    return (c,-s,s,c),((1.,1.) if p is None else (math.sin(math.radians(p)),math.cos(math.radians(p))))
def world(d,x,y): (a,b,c,e),_=view(d); return a*x+b*y, c*x+e*y
def proj(d,x,y,z):
    X,Y=world(d,x,y); _,(ky,kz)=view(d); oz=.2*kz if VIEWS[d][1] is not None else 0
    return (X+N/2)*PX*SS, (N/2-(Y*ky+z*kz)+oz)*PX*SS
def splat(px,py,w,sig):
    im=np.zeros((C,C)); fx,fy=np.floor(px-.5).astype(int),np.floor(py-.5).astype(int); u,v=px-.5-fx,py-.5-fy
    for i,j,k in ((0,0,(1-u)*(1-v)),(1,0,u*(1-v)),(0,1,(1-u)*v),(1,1,u*v)):
        xi,yi=fx+i,fy+j; ok=(xi>=0)&(xi<C)&(yi>=0)&(yi<C); np.add.at(im,(yi[ok],xi[ok]),(w*k)[ok])
    return G(im,sig)
# jet: strands of water, each a bundle of particles with its own offset, speed and rhythm
nS=230; nP=420; r=RAD*np.sqrt(R.random(nS)); th=2*np.pi*R.random(nS); a_,b_=r*np.cos(th),r*np.sin(th)
sv=V0*(1+.08*R.standard_normal(nS)-.16*(r/RAD)**2); sp=R.random(nS)*T; sl=.45+.5*R.random(nS); k=lambda a:np.repeat(a,nP); M=nS*nP
jx=k(a_)+.014*R.standard_normal(M); q=k(b_)+.014*R.standard_normal(M); jy=YN+q*SB; jz=ZN+q*CB
jv=k(sv); vy=jv*CB; vz=-jv*SB; jdx=.16*k(a_)/RAD+.02*R.standard_normal(M); vz=vz+.10*q/RAD
jp=(k(sp)+k(sl)*T*R.random(M))%T; jT=(vz+np.sqrt(vz**2+2*GR*(jz-WL)))/GR; land_x=jx+jdx*jT; land_y=jy+vy*jT
cy=float(np.median(land_y))
# droplets thrown up where the jet lands
nd=230; i=R.integers(0,M,nd); dx0,dy0=land_x[i],land_y[i]; a=2*np.pi*R.random(nd); s=.22+.62*R.random(nd)**1.6
dvx,dvy,dvz=s*np.cos(a)*1.25,s*np.sin(a)*.9+.32,.5+.85*R.random(nd); dp=R.random(nd)*T; dT=2*dvz/GR; dw=.35+1.0*R.random(nd)**2
# foam drifting outwards on the surface
nf=90000; cl=420; ci=R.integers(0,cl,nf); j=R.integers(0,M,cl); ca=2*np.pi*R.random(cl); cs=.16+.46*R.random(cl); cp=R.random(cl)*T; cL=.7+1.1*R.random(cl)
cr=.035+.085*R.random(cl); fa=2*np.pi*R.random(nf); fr=np.where(R.random(nf)<.42,.86+.10*R.standard_normal(nf),np.sqrt(R.random(nf)))*(1+.30*np.sin(2*fa+6.3*R.random(cl)[ci])+.22*np.sin(3*fa+6.3*R.random(cl)[ci])+.12*np.sin(5*fa+6.3*R.random(cl)[ci]))
# brightness belongs to the particle, so streaks and pulses travel with the flow
br=k(.30+.70*R.random(nS)**1.2)*(.84+.16*np.sin(2*np.pi*(4*jp/T+k(R.random(nS)))))
def frame(d,t):
    out={}; age=(t-jp)%T; ok=age<jT; x,y,z=jx+jdx*age, jy+vy*age, jz+vz*age-.5*GR*age**2
    _,Y=world(d,x,y); near=np.exp(7.*((z-ZN)-(Y-Y[ok].mean())*.8))       # nearest to the camera dominates
    px,py=proj(d,x,y,z); D=splat(px[ok],py[ok],np.ones(ok.sum()),1.15*SS); D/=np.percentile(D[D>D.max()*.02],60)
    W=splat(px[ok],py[ok],near[ok],.95*SS); Bq=splat(px[ok],py[ok],(near*br)[ok],.95*SS); Bq=Bq/np.maximum(W,W.max()*1e-5)
    al=np.clip(1-np.exp(-5.5*D**1.3),0,1)
    h=G(np.minimum(D,1.6),2.2*SS); rel=(np.gradient(h,axis=1)*.8+np.gradient(h,axis=0))*7
    lum=.10+.86*Bq+np.clip(rel,-.10,.22); lum=lum+1.5*(lum-G(lum,2.2*SS))
    churn=np.clip((WL+.17-z)/.17,0,1); Cn=splat(px[ok],py[ok],(near*churn)[ok],2.*SS)/np.maximum(G(W,1.75*SS),W.max()*1e-5); lum=lum+.30*np.clip(Cn,0,1)
    age=(t-dp)%T; ok=age<dT; Sp=np.zeros((C,C))
    for g in (0,.35,.7):          # short motion blur
        ag=age-g/30.; px,py=proj(d,dx0+dvx*ag,dy0+dvy*ag,WL+dvz*ag-.5*GR*ag**2); Sp+=splat(px[ok],py[ok],dw[ok]*(1-(age/dT)[ok]*.6),.55*SS)
    sa=np.clip(Sp*2.6,0,1)*.9
    lum=.34+.66*np.clip(lum,0,1); sa=sa*(1-.75*al); A=1-(1-al)*(1-sa); L=(np.clip(lum,.2,1)*al*(1-sa)+.98*sa)/np.maximum(A,1e-4); out["jet"]=(np.clip(L,.18,1),np.clip(A,0,1))
    F=np.zeros((C,C))
    for g in range(2):
        age=((t-cp)%T+g*T); u=np.minimum(age/cL,1); ok=(u<1)[ci]; e=1-np.exp(-2.2*age)
        X=land_x[j]*1.1+np.cos(ca)*cs*e*1.2; Y=land_y[j]+np.sin(ca)*cs*e+.10*e; rad=cr*(1+1.9*u)
        x=X[ci]+rad[ci]*fr*np.cos(fa); y=Y[ci]+rad[ci]*fr*np.sin(fa)*.85; w=((1-u)**1.2*np.minimum(1,age*10))[ci]
        ok&=y>.62; px,py=proj(d,x,y,np.full_like(x,WL)); F+=splat(px[ok],py[ok],w[ok],.9*SS)
    F/=np.percentile(F[F>F.max()*.03],72); FA=np.clip(1-np.exp(-1.15*F**1.7),0,1); FA=np.clip(FA*.9+.25*(FA-G(FA,2*SS)),0,.92); h=G(F,.8*SS)-G(F,3*SS); out["foam"]=(np.clip(.74+.30*h,.45,1),FA)
    return out
def img(L,A):
    a=np.zeros((C,C,4)); a[...,:3]=L[...,None]*A[...,None]; a[...,3]=A
    b=a.reshape(C//SS,SS,C//SS,SS,4).mean((1,3)); al=b[...,3:]; b[...,:3]=np.where(al>1e-4,b[...,:3]/np.maximum(al,1e-4),b[...,:3]); return Image.fromarray((np.clip(b,0,1)*255+.5).astype("uint8"),"RGBA")
if __name__=="__main__":
    d,o,fs=sys.argv[1:4]
    if ":" in d: d,a,p=d.split(":"); VIEWS[d]=(float(a),float(p))
    for f in (range(NF) if fs=="all" else map(int,fs.split(","))):
        for n,(L,A) in frame(d,f/30.).items(): img(L,A).save(f"{o}/{d}-{n}-{f:02d}.png")
    print(d,"lands at",round(cy,3))
