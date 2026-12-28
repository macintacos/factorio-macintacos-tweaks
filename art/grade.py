from PIL import Image, ImageFilter
import numpy as np
def grade(im,contrast=1.):
    """The finishing pass: deeper shadows, crisp local contrast, a little warmth."""
    a=np.asarray(im,dtype=np.float32)/255; rgb,al=a[...,:3].copy(),a[...,3:]
    p=Image.fromarray((rgb*255).astype("uint8")); s=im.width/640
    f=np.asarray(p.filter(ImageFilter.UnsharpMask(2.2*s,34,0)).filter(ImageFilter.UnsharpMask(.9*s,30,0)),dtype=np.float32)/255
    L=f.mean(-1,keepdims=True); t=np.clip(L,0,1); curve=t**1.12; curve=curve+contrast*.32*(curve-.42)*curve*(1-curve)*4*.5
    f=f*(curve/np.maximum(t,1e-3)); f=f.mean(-1,keepdims=True)+(f-f.mean(-1,keepdims=True))*.95; f*=np.array([1.02,1.0,.955])
    return Image.fromarray((np.clip(np.concatenate([f,al],-1),0,1)*255+.5).astype("uint8"),"RGBA")
