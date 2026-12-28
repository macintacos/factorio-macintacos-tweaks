"""Crops rendered frames into sprite sheets, builds the icon and writes sizes and shifts to sprites.lua."""
import sys, os, math
from PIL import Image, ImageFilter, ImageEnhance, ImageChops
from scipy.ndimage import binary_dilation, binary_opening, gaussian_filter
import numpy as np
from grade import grade, halve
ren, flu, repo = sys.argv[1:4]
gdir=f"{repo}/graphics/offshore-outfall"; os.makedirs(gdir,exist_ok=True)
D=["north","east","south","west"]; T=5; NF=32; meta={}
arr=lambda im: np.asarray(im,dtype=np.float32)
pic=lambda a: Image.fromarray(np.clip(a+.5,0,255).astype("uint8"),"RGBA")
def load(p,px):
    a=arr(Image.open(p).convert("RGBA")).copy(); k=a.shape[0]//(T*px); a[...,:3]*=a[...,3:]/255
    a=a.reshape(T*px,k,T*px,k,4).mean((1,3)); al=a[...,3:]; a[...,:3]=np.where(al>.5,a[...,:3]*255/np.maximum(al,.5),0); return pic(a)
def bbox(ims,lo=3):
    m=np.max([np.asarray(i.getchannel("A")) for i in ims],0)>lo; y,x=np.where(m); return [x.min(),y.min(),x.max()+1,y.max()+1]
def save(key,ims,px,line=8,lo=3):
    b=bbox(ims,lo); b=[max(0,b[0]-2),max(0,b[1]-2),min(T*px,b[2]+2),min(T*px,b[3]+2)]
    if (b[2]-b[0])%2: b[2]+=1
    if (b[3]-b[1])%2: b[3]+=1
    w,h=b[2]-b[0],b[3]-b[1]; n=len(ims); line=min(line,n); S=Image.new("RGBA",(w*line,h*math.ceil(n/line)))
    for i,im in enumerate(ims): S.paste(im.crop(b),(w*(i%line),h*(i//line)))
    S.save(f"{gdir}/{key}.png",optimize=True)
    meta[key]=dict(width=w,height=h,frame_count=n,line_length=line,scale=32/px,shift=((b[0]+b[2])/2/px-T/2,(b[1]+b[3])/2/px-T/2))
def tint(im,c): return pic(arr(im)*np.array([*c,1],dtype=np.float32))
def alpha(im,a): a=np.clip(a,0,255).astype("uint8"); o=im.copy(); o.putalpha(Image.fromarray(a)); return o
grid=lambda px: ((np.mgrid[0:T*px,0:T*px][::-1]+.5)/px-T/2)                     # tiles from the centre, x then y down
FWD={"north":(0,-1),"east":(1,0),"south":(0,1),"west":(-1,0)}
def shadow(d,folder,px,water):
    """The cast shadow plus soft contact shading, weaker where it falls on water."""
    c=arr(load(f"{ren}/{folder}{d}-shadow-00.png",px).getchannel("A"))/255; k=arr(load(f"{ren}/{folder}{d}-contact-00.png",px).getchannel("A"))/255
    k=np.clip((k-.03)*1.15,0,1); x,y=grid(px); ahead=x*FWD[d][0]+y*FWD[d][1]
    if water: f=1-.35*np.clip((ahead-.45)/.5,0,1); c=c*f; k=k*f*f
    return pic(np.dstack([np.zeros((*c.shape,3)),255*(1-(1-np.clip(c*1.1,0,1))*(1-.75*k))]))
def rolling_texture(n=128,seed=3):
    """Streaks that repeat along the pipe, so scrolling them loops."""
    r=np.random.default_rng(seed).standard_normal((n,n)); r=gaussian_filter(r,(13,2.2),mode="wrap"); r=(r-r.min())/(r.max()-r.min()); return np.clip((r-.28)/.44,0,1)
TEX=rolling_texture()
def window(d):
    """Fluid behind the sight glass, streaming towards the spout. Shading comes from the render."""
    a=arr(load(f"{ren}/{d}-glass-00.png",64)); x,y=grid(64); fx,fy=FWD[d]; o=[]
    for f in range(NF):
        s=TEX[((((x*fx+y*fy)/.5-f/NF)%1)*128).astype(int),(((x*fy+y*fx)/1.2+.5)%1*127).astype(int)]
        l=np.clip(a[...,:3]*(.38+.80*s[...,None]**1.3),0,255); o.append(pic(np.dstack([l,a[...,3:]])))
    return o
for d in D:
    big=lambda p: Image.open(f"{ren}/{d}-{p}.png").convert("RGBA")
    raw=load(f"{ren}/{d}-body-00.png",64); body=grade(big("body-00")); save(f"{d}-body",[body],64)
    frames=[big(f"moving-{f:02d}") for f in range(NF)]; small=[load(f"{ren}/{d}-moving-{f:02d}.png",64) for f in range(NF)]
    l,t,r_,b=[float(v) for v in open(f"{ren}/{d}-moving.txt").read().split()]; x,y=grid(64); inside=(x>l+.035)&(x<r_-.035)&(y>t+.035)&(y<b-.035)
    base=arr(raw); m=np.zeros(base.shape[:2],bool)
    for f in small: m|=np.abs(arr(f)-base).max(-1)>22
    m=binary_dilation(m&inside,iterations=1)&inside
    save(f"{d}-moving",[alpha(grade(f),arr(q.getchannel("A"))*m) for f,q in zip(frames,small)],64)
    save(f"{d}-shadow",[shadow(d,"",64,True)],64)
    save(f"{d}-window",window(d),64)
    jets=[Image.open(f"{flu}/{d}-jet-{f:02d}.png") for f in range(NF)]
    if d!="south":  # the spout stands in front of its own water
        front=1-arr(raw.getchannel("A"))/255; jets=[alpha(j,arr(j.getchannel("A"))*front) for j in jets]
    save(f"{d}-jet",jets,64); save(f"{d}-foam",[Image.open(f"{flu}/{d}-foam-{f:02d}.png") for f in range(NF)],64)
# reflection: red marks where the water darkens, one variation per direction
R=Image.new("RGBA",(132*4,156))
for i,d in enumerate(D):
    a=load(f"{ren}/{d}-body-00.png",32).getchannel("A").crop((80-66,80-78,80+66,80+78)).filter(ImageFilter.GaussianBlur(5)); o=Image.new("RGBA",(132,156),(255,0,0,0)); o.putalpha(a); R.paste(o,(132*i,0))
R.save(f"{gdir}/reflection.png",optimize=True)
# wreckage; corpses draw no separate shadow, so it is part of the picture
w=grade(Image.open(f"{ren}/rem/north-main-00.png").convert("RGBA")); a=w.getchannel("A"); w=ImageEnhance.Brightness(ImageEnhance.Color(w).enhance(.78)).enhance(.80); w.putalpha(a)
base=shadow("north","rem/",64,False); base.putalpha(base.getchannel("A").point(lambda v:int(v*.55))); base.alpha_composite(w); save("remnants",[base],64)
# icon with mipmaps, and the mod thumbnail
n=640; big=lambda p: Image.open(p).convert("RGBA").resize((n,n),Image.LANCZOS)
def water(p,lo,hi):
    a=arr(big(p)); L=np.clip((a[...,:1]/255-.42)/.56,0,1)**1.1; return pic(np.concatenate([(np.array(lo)*(1-L)+np.array(hi)*L)*255,np.clip((a[...,3:]-40)*2.4,0,255)],-1))
I=grade(Image.open(f"{ren}/icon/north-main-00.png").convert("RGBA")); a=I.getchannel("A"); I=ImageEnhance.Color(ImageEnhance.Brightness(I).enhance(1.30)).enhance(1.12); I.putalpha(a)
j=water(f"{flu}/icon-jet-08.png",(.03,.24,.46),(.80,.97,1)); j.putalpha(ImageChops.multiply(j.getchannel("A"),ImageChops.invert(a)))
C=Image.new("RGBA",(n,n)); C.alpha_composite(water(f"{flu}/icon-foam-08.png",(.10,.42,.62),(.78,.95,1))); C.alpha_composite(j); C.alpha_composite(I); C.alpha_composite(tint(big(f"{ren}/icon/north-glass-00.png"),(.4,1.,1.5)))
b=bbox([C],90); s=max(b[2]-b[0],b[3]-b[1])*1.02; cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2; C=C.crop((int(cx-s/2),int(cy-s/2),int(cx+s/2),int(cy+s/2)))
out=Image.new("RGBA",(120,64)); x=0
for z,sharpen,light in ((64,95,1.),(32,95,1.06),(16,60,1.12),(8,60,1.15)):
    m=C.resize((z,z),Image.LANCZOS); q=m.getchannel("A"); m=ImageEnhance.Brightness(m.convert("RGB").filter(ImageFilter.UnsharpMask(.8,sharpen,0))).enhance(light); m.putalpha(q); out.paste(m,(x,0)); x+=z
out.save(f"{gdir}/icon.png",optimize=True)
g=np.linspace(0,1,144)[:,None,None]; th=pic(np.broadcast_to(np.array([[[74,84,80,255]]])*(1-g)+np.array([[[26,33,36,255]]])*g,(144,144,4)).copy()); th.alpha_composite(C.resize((132,132),Image.LANCZOS),(6,6)); th.convert("RGB").save(f"{repo}/thumbnail.png",optimize=True)
with open(f"{repo}/features/offshore-outfall/sprites.lua","w") as f:
    f.write("-- Written by art/pack.py. Sizes and shifts of the sheets in graphics/offshore-outfall.\nreturn {\n")
    for k,m in meta.items(): f.write(f'  ["{k}"] = {{ width = {m["width"]}, height = {m["height"]}, frame_count = {m["frame_count"]}, line_length = {m["line_length"]}, scale = {m["scale"]:g}, shift = {{ {m["shift"][0]:.5f}, {m["shift"][1]:.5f} }} }},\n')
    f.write("}\n")
