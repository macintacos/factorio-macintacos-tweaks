from PIL import Image, ImageFilter
import numpy as np
def halve(im,k=2):
    a=np.asarray(im.convert("RGBA"),dtype=np.float32).copy(); a[...,:3]*=a[...,3:]/255; h,w=a.shape[:2]; a=a.reshape(h//k,k,w//k,k,4).mean((1,3)); al=a[...,3:]; a[...,:3]=np.where(al>.5,a[...,:3]*255/np.maximum(al,.5),0); return Image.fromarray(np.clip(a+.5,0,255).astype("uint8"),"RGBA")
_g=np.random.default_rng(5).standard_normal((640,640,1)); _g=(_g+.6*np.roll(_g,1,0)+.6*np.roll(_g,1,1)); _g/=_g.std()
def grade(im,k=2):
    """Down to 64 pixels a tile, with the slight smear and grain of the game's own sprites."""
    al=im.getchannel("A"); rgb=im.convert("RGB").filter(ImageFilter.MedianFilter(3)); rgb.putalpha(al); im=halve(rgb,k)
    a=np.asarray(im,dtype=np.float32)/255; al=a[...,3:]; p=im.convert("RGB").filter(ImageFilter.UnsharpMask(1.0,85,0)); f=np.asarray(p,dtype=np.float32)/255
    L=f.mean(-1,keepdims=True); h,w=L.shape[:2]; f=L+(f-L)*.96; f=f*(1+.045*_g[:h,:w])*np.array([1.01,1.,.95]); L=f.mean(-1,keepdims=True); t=np.clip(L,0,1); c=np.clip((t-.035)/.965,0,1)**1.22; c=c+.55*c*(1-c)*(c-.30); f=f*(c*1.10/np.maximum(t,1e-3))
    return Image.fromarray((np.clip(np.concatenate([f,al],-1),0,1)*255+.5).astype("uint8"),"RGBA")
