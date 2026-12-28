from PIL import Image, ImageFilter
import numpy as np
def halve(im,k=2):
    a=np.asarray(im.convert("RGBA"),dtype=np.float32).copy(); a[...,:3]*=a[...,3:]/255; h,w=a.shape[:2]; a=a.reshape(h//k,k,w//k,k,4).mean((1,3)); al=a[...,3:]; a[...,:3]=np.where(al>.5,a[...,:3]*255/np.maximum(al,.5),0); return Image.fromarray(np.clip(a+.5,0,255).astype("uint8"),"RGBA")
def soft(a,al,r):
    """Blur that ignores what lies outside the sprite."""
    k=np.exp(-.5*(np.arange(-int(3*r+1),int(3*r+1)+1)/r)**2); k=(k/k.sum()).astype("float32"); n=len(k)//2
    def B(x):
        for ax in (0,1): q=np.pad(x,[(n,n) if i==ax else (0,0) for i in (0,1)]); x=sum(w*np.take(q,range(i,i+x.shape[ax]),ax) for i,w in enumerate(k))
        return x
    w=np.maximum(B(al),1e-3); return np.stack([B(a[...,i]*al)/w for i in range(a.shape[-1])],-1)
def grade(im,k=2):
    """Down to 64 pixels a tile, then the pass a painter would do: pull the shapes apart, deepen creases, pick out edges."""
    im=halve(im,k); a=np.asarray(im,dtype=np.float32)/255; al=a[...,3]; f=a[...,:3]; L=f@np.array([.3,.59,.11],"float32")
    form=soft(L[...,None],al,7)[...,0]; near=soft(L[...,None],al,2.2)[...,0]; fine=soft(L[...,None],al,.8)[...,0]
    t=L+.30*(near-form)+.35*(L-near)+.75*(L-fine); r=t/np.maximum(L,1e-3); t=np.where(r<1,L*(.45+.55*np.exp((np.minimum(r,1)-1)/.55)),t)      # never all the way to black
    t=t-.10*np.clip(1-t/.22,0,1)*t; t=np.where(t>.80,.80+(t-.80)*.55,t)
    f=f*(t/np.maximum(L,1e-3))[...,None]; g=f@np.array([.3,.59,.11],"float32"); f=g[...,None]+(f-g[...,None])*1.04
    return Image.fromarray((np.clip(np.concatenate([f,al[...,None]],-1),0,1)*255+.5).astype("uint8"),"RGBA")
