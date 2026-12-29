"""Suggest where to split a performance into parts under 1 minute.  python find_splits.py footage/<clip>.mp4"""
import math, subprocess, sys
import numpy as np
SR, H, MAXP = 22050, 441, 55.5          # 55.5 s of dance + 4 s end card stays under 60 s
raw = subprocess.run(["ffmpeg","-v","error","-i",sys.argv[1],"-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True,check=True).stdout
x = np.frombuffer(raw,np.float32); dur = len(x)/SR; end = dur-3.8; n = math.ceil(end/MAXP)
print(f"clip {dur:.1f}s -> theme_end {end:.1f}, {n} part(s)")
if n > 1:
    N = (len(x)-2048)//H; f = np.fft.rfftfreq(2048,1/SR); w = np.hanning(2048); e = np.geomspace(40,9000,33)
    S = np.stack([np.abs(np.fft.rfft(x[i*H:i*H+2048]*w)) for i in range(N)])
    B = np.stack([np.log1p(10*S[:,(f>=a)&(f<b)].mean(1)) for a,b in zip(e[:-1],e[1:]) if ((f>=a)&(f<b)).any()],1)
    hit = np.r_[0,np.maximum(np.diff(B,axis=0),0).sum(1)]; C = np.concatenate([[0*B[0]],np.cumsum(B,0)]); k = 150
    change = np.array([np.linalg.norm(C[i+k]-2*C[i]+C[i-k])/k if k<=i<N-k else 0 for i in range(N)])
    score = hit/hit.std()+1.5*change/change.std()
    for p in range(1,n):
        lo,hi = max(end-(n-p)*MAXP,8),min(p*MAXP,end-8); a,b = int(lo*50),int(hi*50); s = score.copy(); out=[]
        for _ in range(5):
            i = a+int(s[a:b].argmax()); out.append(f"{i/50+.03:.2f}"); s[max(i-40,0):i+40] = -9
        print(f"split {p}: allowed {lo:.1f}-{hi:.1f}, strongest musical changes first: {', '.join(out)}")
    print("Look at frames around each candidate and choose one where the choreography changes. No part may exceed 55.5 s.")
