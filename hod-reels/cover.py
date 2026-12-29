"""Reel covers.  python cover.py <out prefix> "BATCH NAME" photo:x0,y0,x1 [photo:x0,y0,x1 ...]
One photo crop per part, in fractions of the photo's width (x) and height (y); height follows from the frame shape.
Everything important sits inside y 240-1680, the part Instagram shows on the profile grid."""
import sys
import cv2, numpy as np
from PIL import Image
from render import W, HT, WHITE, CYAN, Theme, text, png, put, pill

prefix, name, parts = sys.argv[1], sys.argv[2].upper().split(), sys.argv[3:]
top, bh = 365, 820                                            # photo band
th = Theme()
for k,part in enumerate(parts,1):
    src,crop = part.rsplit(':',1); x0,y0,x1 = map(float,crop.split(','))
    photo = cv2.cvtColor(cv2.imread(src),cv2.COLOR_BGR2RGB); ph,pw = photo.shape[:2]
    f = th.base.copy(); c = th.crowd(60*k); f[-162:] = np.maximum(f[-162:],(c*th.cm).astype(np.uint8))
    cw = int((x1-x0)*pw); ch = int(cw*bh/W); X,Y = int(x0*pw),min(int(y0*ph),ph-ch)
    v = cv2.resize(photo[Y:Y+ch,X:X+cw],(W,bh),interpolation=cv2.INTER_AREA if cw>W else cv2.INTER_LANCZOS4).astype(np.float32)/255
    v = np.clip(v,0,1)**.72; l = v.mean(2,keepdims=True); v = np.clip(l+(v-l)*1.12,0,1)*255      # lift the dark hall
    y = np.arange(bh); m = (np.clip(y/130,0,1)*np.clip((bh-y)/170,0,1))[:,None,None]
    f[top:top+bh] = (f[top:top+bh]*(1-m)+v*m).astype(np.uint8)
    for a,b,u,z,q in th.pt:
        if top-40 < b*HT < 1680: continue                         # no sparks on faces or lettering
        cv2.circle(f,(int(a*W),int(b*HT)),int(2+3*z),tuple(int(t*.8) for t in ((255,138,30) if a<.5 else (40,160,255))),-1,cv2.LINE_AA)
    put(f,png("hod_logo.png",210),540,268)
    p = pill(f"PART {k}"); p = np.array(Image.fromarray(p.astype(np.uint8)).resize((int(p.shape[1]*1.7),int(p.shape[0]*1.7)),Image.LANCZOS)).astype(np.float32)
    put(f,p,540,1040); y = 1165
    size = min([255]+[int(270*900/(text([(w,WHITE)],270,maxw=9999).shape[1]-60)) for w in name])
    for w in name:                                              # stack on the visible letters, not the font's line height
        el = text([(w,"grad")],size,glow=14); ys = np.where((text([(w,WHITE)],size)[...,:3].min(2)>200).any(1))[0]
        put(f,el,540,y-ys[0]); y += ys[-1]-ys[0]+24
    el = text([("11TH ANNUAL ",WHITE),("STUDENT SHOWCASE",CYAN)],60,maxw=900); ys = np.where((el[...,:3].max(2)>200).any(1))[0]; put(f,el,540,y+6-ys[0])
    if y+62 > 1665: print("warning: text runs below the grid-safe area; use a shorter batch name")
    cv2.imwrite(f"{prefix}_part{k}_cover.jpg",cv2.cvtColor(f,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,95])
