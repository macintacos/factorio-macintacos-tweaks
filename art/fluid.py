"""Looping particle simulation of the jet, its splash and the foam it leaves. Greyscale + alpha, tinted per fluid in game."""
import numpy as np, sys
from PIL import Image
from scipy.ndimage import gaussian_filter as G
NF=32; T=NF/30.; PX=64; SS=2; N=5; C=N*PX*SS; R=np.random.default_rng(7)
Z0=.17; WL=-.14; Y0=1.12; V0=1.45; GR=3.1
ROT={"north":(1,0,0,1),"east":(0,1,-1,0),"south":(-1,0,0,-1),"west":(0,-1,1,0)}
_a=np.radians(225); ROT["icon"]=(np.cos(_a),-np.sin(_a),np.sin(_a),np.cos(_a))
def proj(d,x,y,z):
    a,b,c_,e=ROT[d]; X=a*x+b*y; Y=c_*x+e*y          # model -> world (north up)
    return (X+N/2)*PX*SS, (N/2-(Y+z))*PX*SS
def splat(px,py,w,sig):
    im=np.zeros((C,C)); fx,fy=np.floor(px-.5).astype(int),np.floor(py-.5).astype(int); u,v=px-.5-fx,py-.5-fy
    for i,j,k in ((0,0,(1-u)*(1-v)),(1,0,u*(1-v)),(0,1,(1-u)*v),(1,1,u*v)):
        xi,yi=fx+i,fy+j; ok=(xi>=0)&(xi<C)&(yi>=0)&(yi<C); np.add.at(im,(yi[ok],xi[ok]),(w*k)[ok])
    return G(im,sig)
# jet: strands of water, each a bundle of particles with its own offset, speed and rhythm
nS=260; nP=150; r=.315*np.sqrt(R.random(nS)); th=2*np.pi*R.random(nS)
sx,sz=r*np.cos(th),r*np.sin(th); sv=V0*(1+.10*R.standard_normal(nS)-.25*(r/.315)**2*.4); sp=R.random(nS)*T; sl=.12+.5*R.random(nS)
k=lambda a:np.repeat(a,nP)
jx=k(sx)+.012*R.standard_normal(nS*nP); jz=k(sz)+.012*R.standard_normal(nS*nP); jv=k(sv); jp=(k(sp)+k(sl)*T*R.random(nS*nP))%T; jdx=.10*k(sx)/.315+.05*R.standard_normal(nS*nP)*.6
def tland(z0): return np.sqrt(np.maximum(2*(z0-WL)/GR,0.))
jT=tland(Z0+jz); land_x=jx+jdx*jT; land_y=Y0+jv*jT
# droplets thrown up where the jet lands
nd=420; i=R.integers(0,nS*nP,nd); dx0,dy0=land_x[i],land_y[i]; a=2*np.pi*R.random(nd); s=.15+.5*R.random(nd)**2; dvx,dvy,dvz=s*np.cos(a)*1.2,s*np.sin(a)*.9+.25,.45+.75*R.random(nd); dp=R.random(nd)*T; dT=2*dvz/GR; dw=.35+1.0*R.random(nd)**2
# foam drifting outwards on the surface
nf=60000; cl=620; ci=R.integers(0,cl,nf); j=R.integers(0,nS*nP,cl); ca=2*np.pi*R.random(cl); cs=.14+.42*R.random(cl); cp=R.random(cl)*T; cL=.7+1.1*R.random(cl)
cr=.03+.075*R.random(cl); fa=2*np.pi*R.random(nf); fr=np.sqrt(R.random(nf))
# brightness belongs to the particle, so streaks and pulses travel with the flow
br=k(.50+.50*R.random(nS)**1.3)*(.86+.14*np.sin(2*np.pi*(3*jp/T+k(R.random(nS)))))
VIEW={"north":-1,"south":1,"east":0,"west":0}
def frame(d,t):
    out={}
    age=(t-jp)%T; y=Y0+jv*age; ok=(age<jT)&(y>(1.30 if d in("east","west") else 1.12))
    x=jx+jdx*age; z=Z0+jz-.5*GR*age**2
    # nearest to the camera dominates: high, and towards the viewer
    X,Y=(lambda r:(r[0]*x+r[1]*y,r[2]*x+r[3]*y))(ROT[d]); near=np.exp(5.5*((z-Z0)-(Y-Y[ok].mean())*.8))
    px,py=proj(d,x,y,z); D=splat(px[ok],py[ok],np.ones(ok.sum()),1.15*SS); D/=np.percentile(D[D>D.max()*.02],60)
    W=splat(px[ok],py[ok],near[ok],.75*SS); B=splat(px[ok],py[ok],(near*br)[ok],.75*SS); B=B/np.maximum(W,W.max()*1e-5)
    al=np.clip(1-np.exp(-2.4*D**1.15),0,1)
    h=G(np.minimum(D,1.6),2.2*SS); rel=-(np.gradient(h,axis=1)*.8+np.gradient(h,axis=0))*-7
    lum=.16+.88*B+np.clip(rel,-.07,.20); lum=lum+.9*(lum-G(lum,1.6*SS))
    churn=np.clip((WL+.16-z)/.16,0,1); Cn=splat(px[ok],py[ok],(near*churn)[ok],1.*SS)/np.maximum(G(W,.6*SS),W.max()*1e-5)
    lum=lum+.22*np.clip(Cn,0,1)
    age=(t-dp)%T; ok=age<dT; S=np.zeros((C,C))
    for q in (0,.35,.7):          # short motion blur
        ag=age-q/30.; px,py=proj(d,dx0+dvx*ag,dy0+dvy*ag,WL+dvz*ag-.5*GR*ag**2); S+=splat(px[ok],py[ok],dw[ok]*(1-(age/dT)[ok]*.6),.55*SS)
    sa=np.clip(S*3.4,0,1)*.8
    A=1-(1-al)*(1-sa); L=(np.clip(lum,.22,1)*al*(1-sa)+.97*sa)/np.maximum(A,1e-4); out["jet"]=(np.clip(L,.2,1),np.clip(A,0,1))
    F=np.zeros((C,C))
    for g in range(2):
        age=((t-cp)%T+g*T); u=np.minimum(age/cL,1); ok=(u<1)[ci]; e=1-np.exp(-2.2*age)
        X=land_x[j]*1.1+np.cos(ca)*cs*e*1.2; Y=land_y[j]+np.sin(ca)*cs*e+.08*e; rad=cr*(1+1.9*u)
        x=X[ci]+rad[ci]*fr*np.cos(fa); y=Y[ci]+rad[ci]*fr*np.sin(fa)*.85; w=((1-u)**1.2*np.minimum(1,age*10))[ci]
        ok&=y>.62; px,py=proj(d,x,y,np.full_like(x,WL)); F+=splat(px[ok],py[ok],w[ok],.9*SS)
    F/=np.percentile(F[F>F.max()*.03],70); FA=np.clip(1-np.exp(-1.0*F**1.35),0,1)*.82; h=G(F,1.*SS)-G(F,3*SS); out["foam"]=(np.clip(.78+.22*h,.5,1),FA)
    return out
def img(L,A):
    a=np.zeros((C,C,4)); a[...,:3]=L[...,None]*A[...,None]; a[...,3]=A
    b=a.reshape(C//SS,SS,C//SS,SS,4).mean((1,3)); al=b[...,3:]; b[...,:3]=np.where(al>1e-4,b[...,:3]/np.maximum(al,1e-4),b[...,:3]); return Image.fromarray((np.clip(b,0,1)*255+.5).astype("uint8"),"RGBA")
if __name__=="__main__":
    d=sys.argv[1]; o=sys.argv[2]; fs=range(NF) if sys.argv[3]=="all" else map(int,sys.argv[3].split(","))
    for f in fs:
        for n,(L,A) in frame(d,f/30.).items(): img(L,A).save(f"{o}/{d}-{n}-{f:02d}.png")
