"""Crops rendered frames into sprite sheets and writes their sizes and shifts to sprites.lua."""
import sys, os, math
from PIL import Image, ImageFilter, ImageEnhance
import numpy as np
ren, flu, repo = sys.argv[1:4]
gdir=f"{repo}/graphics/offshore-outfall"; os.makedirs(gdir,exist_ok=True)
D=["north","east","south","west"]; T=5; meta={}
WHEEL={"north":(-.42,-1.25,.42,-.35),"east":(-.42,-1.25,.46,-.35),"south":(-.42,-1.2,.42,-.30),"west":(-.46,-1.25,.42,-.35)}
def load(p,px):
    im=Image.open(p); a=np.asarray(im.convert("RGBA") if im.mode!="RGBA" else im,dtype=np.float32)
    k=a.shape[0]//(T*px); a=a.copy(); a[...,:3]*=a[...,3:]/255
    a=a.reshape(T*px,k,T*px,k,4).mean((1,3)); al=a[...,3:]; a[...,:3]=np.where(al>.5,a[...,:3]*255/np.maximum(al,.5),0)
    return Image.fromarray(np.clip(a+.5,0,255).astype("uint8"),"RGBA")
def sharp(im):
    a=im.getchannel("A"); o=im.convert("RGB").filter(ImageFilter.UnsharpMask(1.1,75,0)); o=ImageEnhance.Contrast(o).enhance(1.06); o.putalpha(a); return o
def bbox(ims,lo=3):
    m=np.max([np.asarray(i.getchannel("A")) for i in ims],0)>lo; y,x=np.where(m); return [x.min(),y.min(),x.max()+1,y.max()+1]
def save(key,ims,px,box=None,line=8):
    b=list(box or bbox(ims)); b=[max(0,b[0]-2),max(0,b[1]-2),min(T*px,b[2]+2),min(T*px,b[3]+2)] if not box else b
    if (b[2]-b[0])%2: b[2]+=1
    if (b[3]-b[1])%2: b[3]+=1
    w,h=b[2]-b[0],b[3]-b[1]; n=len(ims); line=min(line,n); S=Image.new("RGBA",(w*line,h*math.ceil(n/line)))
    for i,im in enumerate(ims): S.paste(im.crop(b),(w*(i%line),h*(i//line)))
    S.save(f"{gdir}/{key}.png",optimize=True); c=T*px/2
    meta[key]=dict(width=w,height=h,frame_count=n,line_length=line,scale=32/px,shift=((b[0]+b[2])/2/px-T/2,(b[1]+b[3])/2/px-T/2))
def black(im,gain=1.):
    a=np.asarray(im.getchannel("A"),dtype=np.float32)*gain; o=np.zeros((*a.shape,4),"uint8"); o[...,3]=np.clip(a,0,255); return Image.fromarray(o,"RGBA")
for d in D:
    save(f"{d}-body",[sharp(load(f"{ren}/{d}-body-00.png",128))],128)
    b=[round((v+T/2)*128) for v in WHEEL[d]]; b=[b[0]+2,b[1]+2,b[2]-2,b[3]-2]
    save(f"{d}-wheel",[sharp(load(f"{ren}/{d}-wheel-{f:02d}.png",128)) for f in range(32)],128,b)
    save(f"{d}-shadow",[black(load(f"{ren}/{d}-shadow-00.png",64),1.15)],64)
    save(f"{d}-window",[load(f"{ren}/{d}-glass-00.png",128)],128)
    jets=[Image.open(f"{flu}/{d}-jet-{f:02d}.png") for f in range(32)]
    if d=="north":   # the machine stands in front of its own jet
        body=np.asarray(load(f"{ren}/{d}-body-00.png",64).getchannel("A"),dtype=np.float32)/255; o=[]
        for j in jets:
            a=np.asarray(j).copy(); a[...,3]=(a[...,3]*(1-body)).astype("uint8"); o.append(Image.fromarray(a,"RGBA"))
        jets=o
    save(f"{d}-jet",jets,64); save(f"{d}-foam",[Image.open(f"{flu}/{d}-foam-{f:02d}.png") for f in range(32)],64)
# reflection: red marks where the water darkens, one variation per direction
R=Image.new("RGBA",(132*4,156))
for i,d in enumerate(D):
    a=load(f"{ren}/{d}-body-00.png",32).getchannel("A").crop((80-66,80-78,80+66,80+78)).filter(ImageFilter.GaussianBlur(5)); o=Image.new("RGBA",(132,156),(255,0,0,0)); o.putalpha(a); R.paste(o,(132*i,0))
R.save(f"{gdir}/reflection.png",optimize=True)
# wreckage
rem=load(f"{ren}/rem/north-remnant-00.png",128); a=rem.getchannel("A"); rem=ImageEnhance.Brightness(ImageEnhance.Color(sharp(rem)).enhance(.75)).enhance(.72); rem.putalpha(a)
base=black(load(f"{ren}/rem/north-rshadow-00.png",128),.55); base.alpha_composite(rem); save("remnants",[base],128)   # corpses draw no separate shadow
# icon with mipmaps, and the mod thumbnail
I=load(f"{ren}/icon/north-main-00.png",256); win=load(f"{ren}/icon/north-glass-00.png",256)
def tint(im,c): r,g,b,a=im.split(); return Image.merge("RGBA",[x.point(lambda v,k=k:int(v*k)) for x,k in zip((r,g,b),c)]+[a])
j=tint(Image.open(f"{flu}/icon-jet-08.png"),(.62,.84,.97)).resize(I.size,Image.LANCZOS); fo=tint(Image.open(f"{flu}/icon-foam-08.png"),(.80,.93,1.)).resize(I.size,Image.LANCZOS)
C=Image.new("RGBA",I.size); C.alpha_composite(fo); C.alpha_composite(I); C.alpha_composite(tint(win,(.35,.62,.8))); C.alpha_composite(j)
b=bbox([I],20); jb=bbox([j],90); b=[min(b[0],jb[0]),min(b[1],jb[1]),max(b[2],jb[2]),max(b[3],jb[3])]; s=max(b[2]-b[0],b[3]-b[1])*1.03; cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2; C=C.crop((int(cx-s/2),int(cy-s/2),int(cx+s/2),int(cy+s/2)))
out=Image.new("RGBA",(120,64)); x=0
for z in (64,32,16,8):
    m=C.resize((z,z),Image.LANCZOS); al=m.getchannel("A"); m=ImageEnhance.Brightness(m.convert("RGB").filter(ImageFilter.UnsharpMask(.8,90,0))).enhance(1.18); m.putalpha(al); out.paste(m,(x,0)); x+=z
out.save(f"{gdir}/icon.png",optimize=True)
th=Image.new("RGBA",(144,144),"#2b3b3d"); 
g=np.linspace(0,1,144)[:,None,None]; th=Image.fromarray(np.broadcast_to(np.array([[[58,74,72,255]]])*(1-g)+np.array([[[24,33,36,255]]])*g,(144,144,4)).astype("uint8"),"RGBA"); th.alpha_composite(C.resize((132,132),Image.LANCZOS),(6,6)); th.convert("RGB").save(f"{repo}/thumbnail.png",optimize=True)
with open(f"{repo}/features/offshore-outfall/sprites.lua","w") as f:
    f.write("-- Written by art/pack.py. Sizes and shifts of the sheets in graphics/offshore-outfall.\nreturn {\n")
    for k,m in meta.items(): f.write(f'  ["{k}"] = {{ width = {m["width"]}, height = {m["height"]}, frame_count = {m["frame_count"]}, line_length = {m["line_length"]}, scale = {m["scale"]:g}, shift = {{ {m["shift"][0]:.5f}, {m["shift"][1]:.5f} }} }},\n')
    f.write("}\n")
