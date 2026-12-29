"""HOD Annual Day reels.  python render.py shows/<name>.json theme|highlight|both [--still t1,t2]"""
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = os.path.dirname(os.path.abspath(__file__)); A = H + "/assets/"
W, HT, FPS, SR = 1080, 1920, 30, 44100
FIRE, ICE, CYAN = (255,138,30), (40,160,255), (125,240,255)   # RGB; cyan = HOD deck accent

def frames(st): return st if isinstance(st,range) else {int(t*FPS) for t in st}
def ease(x): x = min(max(x,0),1); return 1-(1-x)**3
def font(name, size, wght=None):
    f = ImageFont.truetype(A+name, size)
    if wght: f.set_variation_by_axes([wght])
    return f
def grad(w, h):
    x = np.linspace(0,1,w); k = [0,.38,.5,.62,1]; c = np.array([FIRE,(255,190,90),(235,232,225),(120,205,255),ICE],float)
    g = np.stack([np.interp(x,k,c[:,q]) for q in range(3)],-1)[None]
    return np.repeat(g,h,0).astype(np.uint8)

def text(parts, size, fname="Anton-Regular.ttf", wght=None, track=0, glow=0, maxw=860):
    """parts: [(str, colour|'grad')] on one line -> RGBA float array, auto-shrunk to maxw."""
    while True:
        f = font(fname,size,wght); w = sum(f.getlength(c)+track for s,_ in parts for c in s)
        if w <= maxw: break
        size -= 2
    asc, desc = f.getmetrics(); pad = 30; iw, ih = int(w)+pad*2, asc+desc+pad*2
    im = Image.new("RGBA",(iw,ih),(0,0,0,0)); x = pad
    for s,c in parts:
        m = Image.new("L",(iw,ih),0); d = ImageDraw.Draw(m); x0 = x
        for ch in s: d.text((x,pad),ch,font=f,fill=255); x += f.getlength(ch)+track
        fill = Image.fromarray(grad(iw,ih)) if c=="grad" else Image.new("RGB",(iw,ih),c)
        im.paste(fill,(0,0),m)
    al = im.getchannel("A"); base = Image.new("RGBA",(iw,ih),(0,0,0,0))
    sh = al.filter(ImageFilter.GaussianBlur(10)).point(lambda v:int(v*.75)); base.putalpha(sh)
    if glow:
        g = Image.composite(im,Image.new("RGBA",im.size),al).filter(ImageFilter.GaussianBlur(glow)); base = Image.alpha_composite(base,g)
    return np.array(Image.alpha_composite(base,im)).astype(np.float32)

def pill(s):
    """Rounded black tag with a fire-to-ice outline, sits on the lower edge of the video."""
    f = font("Montserrat.ttf",30,800); w = int(sum(f.getlength(ch)+4 for ch in s))+64; h = 62; q = 3
    m = Image.new("L",(w*q,h*q),0); ImageDraw.Draw(m).rounded_rectangle((0,0,w*q-1,h*q-1),h*q//2,fill=255); m = m.resize((w,h),Image.LANCZOS)
    n = Image.new("L",(w*q,h*q),0); ImageDraw.Draw(n).rounded_rectangle((4*q,4*q,w*q-1-4*q,h*q-1-4*q),h*q//2-4*q,fill=255); n = n.resize((w,h),Image.LANCZOS)
    im = Image.fromarray(grad(w,h)); im.paste((8,10,16),(0,0),n); im.putalpha(m); d = ImageDraw.Draw(im); x = 32
    for ch in s: d.text((x,h/2),ch,font=f,fill=(255,255,255,255),anchor="lm"); x += f.getlength(ch)+4
    return np.array(im).astype(np.float32)

def png(name, w):
    im = Image.open(A+name).convert("RGBA"); return np.array(im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)).astype(np.float32)

def put(fr, el, cx, y, op=1.0, sc=1.0):
    """Alpha-composite RGBA el centred on cx with top at y (scaled about its centre)."""
    if op <= .003: return
    if abs(sc-1) > .002:
        h,w = el.shape[:2]; el = cv2.resize(el,(max(2,int(w*sc)),max(2,int(h*sc))),interpolation=cv2.INTER_LINEAR); y += (h-el.shape[0])/2
    h,w = el.shape[:2]; x,y = int(round(cx-w/2)),int(round(y))
    x0,y0,x1,y1 = max(x,0),max(y,0),min(x+w,W),min(y+h,HT)
    if x1<=x0 or y1<=y0: return
    e = el[y0-y:y1-y,x0-x:x1-x]; a = e[...,3:]*(op/255); r = fr[y0:y1,x0:x1]
    fr[y0:y1,x0:x1] = (r*(1-a)+e[...,:3]*a).astype(np.uint8)

class Loop:
    def __init__(s, name):
        c = cv2.VideoCapture(A+name); s.f=[]
        while True:
            ok,x = c.read()
            if not ok: break
            s.f.append(cv2.cvtColor(x,cv2.COLOR_BGR2RGB))
    def __call__(s,i): return s.f[i%len(s.f)]

def reader(src, t0, n, vf="null", size=(1280,720)):
    p = subprocess.Popen(["ffmpeg","-v","error","-ss",f"{t0:.4f}","-i",src,"-vf",vf+f",fps={FPS}","-frames:v",str(n),"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    last=None
    for _ in range(n):
        b = p.stdout.read(size[0]*size[1]*3)
        if len(b)==size[0]*size[1]*3: last = np.frombuffer(b,np.uint8).reshape(size[1],size[0],3)
        yield last
    p.stdout.close(); p.kill(); p.wait()

class Sink:
    def __init__(s,path,_=None):
        s.p = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{HT}","-r",str(FPS),"-i","-",
            "-vf","scale=out_color_matrix=bt709:out_range=tv","-c:v","libx264","-preset","medium","-crf","18","-maxrate","12M","-bufsize","18M","-pix_fmt","yuv420p",
            "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709",path],stdin=subprocess.PIPE)
    def __call__(s,f): s.p.stdin.write(f.tobytes())
    def close(s):
        s.p.stdin.close()
        if s.p.wait(): sys.exit("encode failed")

def load_audio(src):
    r = subprocess.run(["ffmpeg","-v","error","-i",src,"-f","f32le","-ac","2","-ar",str(SR),"-"],capture_output=True,check=True).stdout
    return np.frombuffer(r,np.float32).reshape(-1,2)
def save_audio(a,path):
    subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ac","2","-ar",str(SR),"-i","-","-af","loudnorm=I=-14:TP=-1.5:LRA=11","-ar",str(SR),path],input=a.astype(np.float32).tobytes(),check=True)

CLEAN = ("deblock=filter=strong:block=8:alpha=0.12:beta=0.08:gamma=0.08:delta=0.08,atadenoise=0a=0.03:0b=0.06:1a=0.06:1b=0.12:2a=0.06:2b=0.12:s=9,"
         "nlmeans=s=2.6:p=5:r=9:pc=7:rc=15,scale=1920:1080:flags=lanczos,cas=0.35,unsharp=7:7:0.35:7:7:-0.6,unsharp=13:13:0.28:3:3:0,"
         "curves=all='0/0 0.06/0.045 0.45/0.47 0.8/0.79 1/0.95',eq=saturation=1.1")
def clean_path(src): return os.path.splitext(src)[0]+"_clean.mp4"
def enhance(src):
    """Restore a compressed clip once: remove blocking and noise, 1080p upscale, gentle sharpening, softer highlights."""
    out = clean_path(src); d = len(load_audio(src))/SR; N = int(d*FPS); e = [round(N*k/PARTS) for k in range(PARTS+1)]
    kids = [subprocess.Popen(["ffmpeg","-v","error","-y","-ss",f"{e[k]/FPS:.4f}","-i",src,"-vf",f"fps={FPS},"+CLEAN,"-frames:v",str(e[k+1]-e[k]),"-an",
        "-c:v","libx264","-preset","veryfast","-crf","12","-pix_fmt","yuv420p",f"{out}.{k}.mp4"]) for k in range(PARTS)]
    if any([p.wait() for p in kids]): sys.exit("enhance failed")
    with open(out+".txt","w") as t: t.writelines(f"file '{os.path.abspath(out)}.{k}.mp4'\n" for k in range(PARTS))
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",out+".txt","-c","copy",out],check=True)
    for x in [out+".txt"]+[f"{out}.{k}.mp4" for k in range(PARTS)]: os.remove(x)
    print("cleaned",out)
def picture(src): return (clean_path(src),True) if os.path.exists(clean_path(src)) else (src,False)

class Theme:
    """Animated fire/ice backdrop shared by the theme reel and the end card."""
    def __init__(s):
        s.logo, s.badge = png('hod_logo.png',196), png('badge.png',468)   # sharp logos registered over the invite art
        s.hero, s.crowd = Loop("hero.mp4"), Loop("crowd.mp4")
        h,w = s.hero(0).shape[:2]; xx = np.minimum(np.arange(w),np.arange(w)[::-1])/12; yy = np.minimum(np.arange(h)/40,1)
        s.hm = (np.clip(xx,0,1)[None]*yy[:,None])[...,None].astype(np.float32)
        s.fd = np.clip((h-np.arange(h))/70,0,1)[:,None,None].astype(np.float32)
        q = np.zeros((h,w),np.float32); cv2.rectangle(q,(372,108),(492,132),1,-1)      # hide the invite's soft wordmark
        s.wm = 1-np.clip(cv2.GaussianBlur(q,(0,0),2.5)*1.25,0,1)[...,None]
        s.cm = np.clip(np.arange(162)/70,0,1)[:,None,None].astype(np.float32)
        b = cv2.resize(s.hero(0),(W,HT)); b = cv2.GaussianBlur(b,(0,0),60).astype(np.float32)
        v = np.linspace(1,.35,HT)[:,None,None]; s.base = np.clip(b*.42*v,0,255).astype(np.uint8)
        rng = np.random.default_rng(11); s.pt = rng.random((90,5))
    def __call__(s,i,hero_y,fade=False):
        f = s.base.copy(); h = s.hero(i)*s.wm*(s.fd if fade else 1); hh,hw = h.shape[:2]; x = (W-hw)//2
        r = f[hero_y:hero_y+hh,x:x+hw]; f[hero_y:hero_y+hh,x:x+hw] = np.maximum(r,(h*s.hm).astype(np.uint8))
        c = s.crowd(i); f[-162:] = np.maximum(f[-162:],(c*s.cm).astype(np.uint8))
        t = i/FPS
        for a,b,v,z,ph in s.pt:   # embers rise left, ice sparks rise right
            y = HT*((b-t*(.03+.07*v))%1); px = a*W+14*np.sin(t*1.3+ph*6)
            k = (.35+.65*abs(np.sin(t*2+ph*9))); col = FIRE if a<.5 else ICE
            cv2.circle(f,(int(px*8),int(y*8)),int((1.2+2.2*z)*8),tuple(int(q*k) for q in col),-1,cv2.LINE_AA,3)
        put(f,s.logo,x+432,hero_y+19); put(f,s.badge,x+189-2+234,hero_y+424)
        return f

def frame_glow(w,h):
    """Neon border, fire on the left to ice on the right, as an additive layer."""
    p = 40; m = np.zeros((h+2*p,w+2*p),np.uint8); cv2.rectangle(m,(p-3,p-3),(p+w+2,p+h+2),255,5)
    g = m.astype(np.float32)/255; g = g+1.3*cv2.GaussianBlur(g,(0,0),9)+1.2*cv2.GaussianBlur(g,(0,0),22)
    return (g[...,None]*grad(w+2*p,h+2*p)), p
def add(fr,lay,x,y,k):
    h,w = lay.shape[:2]; x0,x1 = max(x,0),min(x+w,W)
    r = fr[y:y+h,x0:x1]; fr[y:y+h,x0:x1] = np.clip(r+lay[:,x0-x:x1-x]*k,0,255).astype(np.uint8)

WHITE=(255,255,255)
class CTA:
    def __init__(s):
        s.a = text([("COMMENT ",WHITE),("“DANCE”",CYAN)],96,glow=14); s.b = text([("OR VISIT ",WHITE),("HIGHONDANCE.COM",WHITE)],32,"Montserrat.ttf",700,track=5)
        s.A = text([("COMMENT",WHITE)],150); s.B = text([("“DANCE”",CYAN)],210,glow=22)
        s.C = text([("VISIT",WHITE)],34,"Montserrat.ttf",600,track=12); s.D = text([("HIGHONDANCE.COM","grad")],92,glow=12)
        s.th = Theme()
    def card(s,i):
        """End card frame i: brand art on top, both calls to action inside the safe area."""
        t = i/FPS; f = s.th(i,120,True)
        for el,y,d in((s.A,880,.10),(s.B,1035,.22),(s.C,1330,.5),(s.D,1378,.6)):
            k = ease((t-d)/.4); pulse = 1+(.025*np.sin((t-1)*5) if el is s.B and t>1 else 0)
            put(f,el,540,y+(1-k)*50,k,pulse)
        return f

PARTS = 4
def run_parallel(gen,n,path,audio):
    """Render PARTS slices in separate processes, then join them with the soundtrack."""
    w = f"{path}.wav"; save_audio(audio,w); e = [round(n*k/PARTS) for k in range(PARTS+1)]
    kids = [subprocess.Popen([sys.executable,os.path.abspath(__file__),sys.argv[1],"highlight" if path.endswith("_highlight.mp4") else "theme",
        *(["--part",sys.argv[sys.argv.index("--part")+1]] if "--part" in sys.argv else []),"--slice",f"{e[k]},{e[k+1]},{path}.{k}.mp4"]) for k in range(PARTS)]
    if any([p.wait() for p in kids]): sys.exit("render failed")
    with open(path+".txt","w") as t: t.writelines(f"file '{path}.{k}.mp4'\n" for k in range(PARTS))
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",path+".txt","-i",w,"-map","0:v","-map","1:a","-c:v","copy","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart",path],check=True)
    for x in [w,path+".txt"]+[f"{path}.{k}.mp4" for k in range(PARTS)]: os.remove(x)
    print(path,round(n/FPS,2),"s")

def run(gen,n,path,audio,stills):
    if "--slice" in sys.argv:
        a,b,out = sys.argv[sys.argv.index("--slice")+1].split(",",2); cv2.setNumThreads(1); s = Sink(out)
        for f in gen(range(int(a),int(b))): s(f)
        s.close(); return
    if stills is not None:
        for i,f in enumerate(gen(stills)): cv2.imwrite(f"{path[:-4]}_still{i}.jpg",cv2.cvtColor(f,cv2.COLOR_RGB2BGR))
        return
    run_parallel(gen,n,path,audio)

def theme_reel(c,src,path,stills,part=None):
    """Whole performance, or part k (0-based) of c["parts"] = list of split points in seconds."""
    au = load_audio(src); dur = len(au)/SR; end = c.get("theme_end",dur-3.8); tail = 4.0
    pic,ok = picture(src); t0 = 0.0; tag = None
    if part is not None:
        e = [0.0]+c["parts"]+[end]; t0,end = e[part],e[part+1]; au = au[int(t0*SR):]
        tag = pill(f"PART {part+1} OF {len(e)-1}")
    n = int(round((end-t0)*FPS)); m = int(tail*FPS); up = 44 if c.get("title") else 0; vy,vh = 812-up,608   # a batch name needs a second line, so the art and video move up
    cta = CTA(); th = cta.th; gl,p = frame_glow(W,vh); title = text([(c.get("title") or "11TH ANNUAL STUDENT SHOWCASE","grad")],96 if up else 84,glow=10,maxw=900)
    sub = text([("11TH ANNUAL STUDENT SHOWCASE",WHITE)],34,"Montserrat.ttf",700,track=4,maxw=860)
    def gen(st):
        want = frames(st)
        lo = min(want); hi = min(max(want)+1,n)
        for i,v in enumerate(reader(pic,t0+lo/FPS,max(hi-lo,0),"scale=1080:608:flags=lanczos,unsharp=5:5:"+("0.3" if ok else "0.6"),(1080,608))):
            i += lo
            if i not in want: continue
            t = i/FPS; f = th(i,66-up); f[vy:vy+vh] = v
            add(f,gl,-p,vy-p,.62+.2*np.sin(t*2.2))
            if tag is not None: put(f,tag,540,vy+vh-tag.shape[0]//2+4)
            k = ease((t-.3)/.5); put(f,title,540,(1374 if up else 1428)+(1-k)*30,k)
            if up: k = ease((t-.45)/.5); put(f,sub,540,1502+(1-k)*30,k)
            k = ease((t-.6)/.5); put(f,cta.a,540,1512+up*3//4+(1-k)*30,k,1+.03*max(0,np.sin(t*np.pi/2))**8)
            k = ease((t-.9)/.5); put(f,cta.b,540,1652+up//2,k)
            if i>=n-10: f = cv2.addWeighted(f,(n-i)/10,cta.card(0),1-(n-i)/10,0)
            yield f
        for i in range(m):
            if n+i in want: yield cta.card(i)
    a = np.zeros((int((n+m)/FPS*SR),2),np.float32); k = min(len(a),len(au)); a[:k] = au[:k]
    q = int(1.5*SR); e = k; a[e-q:e] *= np.linspace(1,0,q)[:,None]; run(gen,n+m,path,a,stills)

def highlight_reel(c,src,path,stills):
    pic,ok = picture(src); sw = 1920 if cv2.VideoCapture(pic).get(cv2.CAP_PROP_FRAME_WIDTH)>=1920 else 1280   # shot list is always in 1280-wide units
    au = load_audio(src); shots=[]; pos=0; X=int(.02*SR); clips=[]
    for pi,ps in enumerate(c["passages"]):
        n0 = pos
        for j,(t0,cx,sc) in enumerate(ps["shots"]):
            a = round((t0-ps["shots"][0][0])*FPS); b = round(((ps["shots"][j+1][0] if j+1<len(ps["shots"]) else ps["end"])-ps["shots"][0][0])*FPS)
            shots.append((n0+a,b-a,ps["shots"][0][0]+a/FPS,cx,sc,j==0 and pi>0)); pos = n0+b
        clips.append((n0,pos,ps["shots"][0][0]))
    m = int(4*FPS); total = pos+m; A_ = np.zeros((int(total/FPS*SR)+SR,2),np.float32)
    for q,(a,b,t0) in enumerate(clips):          # audio stays locked to its picture; 40 ms crossfades
        last = q==len(clips)-1; L = int((b-a)/FPS*SR)+(m*SR//FPS if last else 0); s0 = int(t0*SR)-X; seg = au[max(s0,0):s0+L+2*X].copy()
        r = np.sin(np.linspace(0,np.pi/2,2*X))[:,None]; seg[:2*X]*=r
        if last: z=min(int(1.5*SR),len(seg)); seg[-z:]*=np.linspace(1,0,z)[:,None]
        else: seg[-2*X:]*=r[::-1]
        o = max(int(a/FPS*SR)-X,0); A_[o:o+len(seg)] += seg
    A_ = A_[:int(total/FPS*SR)]
    cta = CTA(); logo,badge = png("hod_logo.png",190),png("badge.png",250)
    sh = np.ones((HT,1,1),np.float32); y = np.arange(HT)
    sh[:,0,0] = np.clip((y-165)/240,0,1)*np.clip(1-(y-1420)/190,0,1)
    side = grad(W,HT).astype(np.float32); flash = side*.8; floor = side*(.16*np.clip((y-1480)/300,0,1)[:,None,None]).astype(np.float32)
    caps = [(t0,t1,text([(a,WHITE),(b,CYAN)],110,glow=8)) for t0,t1,a,b in c["captions"]]
    def gen(st):
        want = frames(st)
        for n0,n,t0,cx,sc,brk in shots:
            if not any(n0<=q<n0+n for q in want): continue
            for i,v in enumerate(reader(pic,t0,n,f"scale={sw}:{sw*9//16}"+("" if ok else ",hqdn3d=1.5:1.5:3:3"),(sw,sw*9//16))):
                g = n0+i
                if g not in want: continue
                u = i/max(n,1); s = sc*(1+.035*u+.05*(1-ease(i/7)))            # push-in + punch on the cut
                x = cx if not isinstance(cx,list) else cx[0]+(cx[1]-cx[0])*(u*u*(3-2*u))
                hw = 540/s; x = min(max(x,hw),1280-hw)
                q = sw/1280; M = np.float32([[s/q,0,540-s*x],[0,s/q,1440-s*648]])                # stage front edge sits at y=1440
                f = cv2.warpAffine(v,M,(W,HT),flags=cv2.INTER_LANCZOS4)
                bl = cv2.GaussianBlur(f,(0,0),2.2); g_ = .3 if ok else .55; f = cv2.addWeighted(f,1+g_,bl,-g_,0)
                f = (f*sh+floor).astype(np.uint8); f[-162:] = np.maximum(f[-162:],(cta.th.crowd(g)*cta.th.cm).astype(np.uint8))
                if brk and i<7: f = np.clip(f+flash*(1-i/7)**2,0,255).astype(np.uint8)
                k = ease(g/FPS/.5); put(f,logo,160,118,k); put(f,badge,905,96,k)
                t = g/FPS
                for a,b,el in caps:
                    if a<=t<b: k = ease((t-a)/.22); put(f,el,540,1462,k*min(1,(b-t)/.12),1.18-.18*k)
                if t>=c["cta_from"]:
                    k = ease((t-c["cta_from"])/.35); put(f,cta.a,540,1452+(1-k)*30,k,1+.035*max(0,np.sin(t*np.pi))**6); put(f,cta.b,540,1592,k)
                if g>=pos-8: f = cv2.addWeighted(f,(pos-g)/8,cta.card(0),1-(pos-g)/8,0)
                yield f
        for i in range(m):
            if pos+i in want: yield cta.card(i)
    run(gen,total,path,A_,stills)

if __name__=="__main__":
    c = json.load(open(sys.argv[1])); c["video"] = os.path.join(H,c["video"]); what = sys.argv[2]; name = os.path.splitext(os.path.basename(sys.argv[1]))[0]
    st = [float(x) for x in sys.argv[sys.argv.index("--still")+1].split(",")] if "--still" in sys.argv else None
    os.makedirs(H+"/out",exist_ok=True)
    if what=="enhance": enhance(c["video"])
    if what in("theme","both"):
        if "parts" not in c: theme_reel(c,c["video"],f"{H}/out/{name}_theme.mp4",st)
        elif "--part" in sys.argv:
            k = int(sys.argv[sys.argv.index("--part")+1]); theme_reel(c,c["video"],f"{H}/out/{name}_part{k}.mp4",st,k-1)
        else:
            for k in range(1,len(c["parts"])+2): subprocess.run([sys.executable,os.path.abspath(__file__),sys.argv[1],"theme","--part",str(k)]+sys.argv[3:],check=True)
    if what in("highlight","both"): highlight_reel(c,c["video"],f"{H}/out/{name}_highlight.mp4",st)
