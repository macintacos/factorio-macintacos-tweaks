from PIL import Image, ImageFilter
import numpy as np
def halve(im,k=2):
    a=np.asarray(im.convert("RGBA"),dtype=np.float32).copy(); a[...,:3]*=a[...,3:]/255; h,w=a.shape[:2]; a=a.reshape(h//k,k,w//k,k,4).mean((1,3)); al=a[...,3:]; a[...,:3]=np.where(al>.5,a[...,:3]*255/np.maximum(al,.5),0); return Image.fromarray(np.clip(a+.5,0,255).astype("uint8"),"RGBA")
def grade(im,k=2):
    """Down to 64 pixels a tile, crisp, with deep creases and clean highlights."""
    im=halve(im,k); al=np.asarray(im.getchannel("A"),dtype=np.float32)[...,None]/255; f=np.asarray(im.convert("RGB").filter(ImageFilter.UnsharpMask(.9,70,0)),dtype=np.float32)/255
    L=f.mean(-1,keepdims=True); t=np.clip(L,0,1); c=np.clip((t-.02)/.98,0,1); c=c+.45*c*(1-c)*(c-.34); f=(L+(f-L)*1.06)*(c/np.maximum(t,1e-3))
    return Image.fromarray((np.clip(np.concatenate([f,al],-1),0,1)*255+.5).astype("uint8"),"RGBA")
