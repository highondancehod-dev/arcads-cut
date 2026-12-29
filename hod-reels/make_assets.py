"""Cut the reusable theme pieces out of the invitation video (run once)."""
import subprocess, sys
import cv2, numpy as np
inv, out = sys.argv[1], sys.argv[2]
N = 540  # first 18 s, loop-blended over 1 s
def grab(crop, size, name):
    w, h = size
    p = subprocess.run(["ffmpeg","-v","error","-i",inv,"-vf",f"crop={crop},scale={w}:{h}:flags=lanczos,unsharp=5:5:0.5",
        "-frames:v",str(N+30),"-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True,check=True).stdout
    a = np.frombuffer(p,np.uint8).reshape(-1,h,w,3).copy()
    for i in range(30):  # seamless loop
        k = i/30; a[i] = (a[i]*k + a[N+i]*(1-k)).astype(np.uint8)
    q = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{w}x{h}","-r","30","-i","-",
        "-c:v","libx264","-crf","14","-pix_fmt","yuv420p",f"{out}/{name}.mp4"],stdin=subprocess.PIPE)
    q.stdin.write(a[:N].tobytes()); q.stdin.close(); q.wait()
grab("640:554:40:160",(864,748),"hero")     # ring + dancer + HOD logo + show badge
grab("640:96:40:1022",(1080,162),"crowd")   # dancing crowd silhouettes
# still logos with alpha (fallbacks; replace with full-res PNGs of the same name when available)
p = subprocess.run(["ffmpeg","-v","error","-ss","2.2","-i",inv,"-frames:v","1","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True).stdout
f = np.frombuffer(p,np.uint8).reshape(1280,720,3)
def up(a,k): return cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_LANCZOS4)
l = up(f[168:259,280:440],2).min(2).astype(float); a = np.clip((l-120)/90,0,1)
cv2.imwrite(f"{out}/hod_logo.png",np.dstack([np.full(l.shape+(3,),255,np.uint8),(a*255).astype(np.uint8)]))
b = up(f[474:722,178:552],2)
poly = np.array([[180,598],[208,582],[236,512],[348,475],[425,488],[455,512],[511,509],[511,560],[519,602],[509,655],[430,690],[349,720],[300,700],[232,672],[212,620]])-[178,474]
m = np.zeros(b.shape[:2],np.uint8); cv2.fillPoly(m,[poly*2],255); m = cv2.GaussianBlur(m,(0,0),2)
cv2.imwrite(f"{out}/badge.png",np.dstack([b,m]))
