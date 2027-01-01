#!/usr/bin/env python3
"""Make an on-brand ADCO poster or reel cover.  python3 make_post.py spec.json out.png   (also writes out.svg)
Needs: pip install fonttools, and Chrome, Chromium or Playwright for the PNG.
spec: {"type":"event","format":"4x5|a-series|reel","headline":["WORLD","DANCE","FESTIVAL"],"korean":["월드 댄스","페스티벌"],
       "facts":[["Date","14 May 2027"],["Place","Seoul"],["Entry","Link in profile"]],"photo":"path.jpg","cutout":"path.png"}
Loud types take 1 to 3 capital lines. "update" is the quiet layout: sentence-case lines."""
import sys,json,math,base64,os,shutil,subprocess,glob
from html import escape as E
from pathlib import Path
from functools import lru_cache
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
ROOT=Path(__file__).resolve().parent.parent
INK,PAPER,RED,BLUE,YEL,JADE='#111111','#F7F7F4','#DA291C','#0047BB','#F6BE00','#009775'
# background, text, symbol head, accent, label, korean label, headline line colors, symbol
TYPES={'announcement':(RED,PAPER,PAPER,PAPER,'Announcement','공지',(PAPER,INK,PAPER),'call'),
'event':(BLUE,PAPER,YEL,YEL,'Event','행사',(PAPER,YEL,PAPER),'meet'),
'highlight':(YEL,INK,INK,INK,'Highlight','하이라이트',(INK,INK,INK),'leap'),
'update':(PAPER,INK,RED,RED,'Update','소식',(INK,INK,INK),'flow'),
'open-call':(JADE,INK,INK,INK,'Open call','모집',(INK,PAPER,INK),'open')}
SYM=json.loads((ROOT/'scripts/symbols.json').read_text())
F=TTFont(ROOT/'fonts/Archivo-Variable.ttf'); CMAP=F.getBestCmap(); UPM=F['head'].unitsPerEm; CAP=.686
@lru_cache(None)
def glyphs(w): return F.getGlyphSet(location={'wdth':w,'wght':900})
def stretch(text,x,y,W,peak,color,spread=.45):
    """One line justified to W. `peak` (0 to 1) is where the widest letter sits."""
    n=len(text); ws=[round(62+63*math.exp(-((i/max(1,n-1)-peak)/spread)**2)) for i in range(n)]
    bad=[c for c in text if c!=' ' and ord(c) not in CMAP]
    if bad: sys.exit(f'Archivo has no glyph for {bad}. Use "korean" for Korean text.')
    a=[.17 if c==' ' else glyphs(w)[CMAP[ord(c)]].width/UPM-.012 for c,w in zip(text,ws)]
    fs=W/(sum(a)-.058); cx=x-.035*fs; d=''
    for c,w,v in zip(text,ws,a):
        if c!=' ':
            p=SVGPathPen(glyphs(w),ntos=lambda v:f'{v:.1f}'); k=fs/UPM
            glyphs(w)[CMAP[ord(c)]].draw(TransformPen(p,(k,0,0,-k,cx,y+fs*CAP))); d+=p.getCommands()
        cx+=v*fs
    return f'<path d="{d}" fill="{color}"/>',fs*CAP
def uri(p):
    p=Path(p); t={'.svg':'svg+xml','.png':'png'}.get(p.suffix.lower(),'jpeg')
    return f'data:image/{t};base64,'+base64.b64encode(p.read_bytes()).decode()
def image(p,x,y,w,h,fit='xMidYMid slice'): return f'<image href="{uri(p)}" x="{x}" y="{y:.0f}" width="{w}" height="{h:.0f}" preserveAspectRatio="{fit}"/>'
def text(x,y,s,size,color,wt=600,a='start',fam='Pretendard'): return f'<text x="{x}" y="{y:.0f}" font-family="{fam}" font-weight="{wt}" font-size="{size}" fill="{color}" text-anchor="{a}">{E(s)}</text>'
def symbol(k,x,y,z,c,h): return f'<g transform="translate({x:.0f} {y:.0f}) scale({z/200:.3f})">'+SYM[k].replace('"C"',f'"{c}"').replace('"H"',f'"{h}"')+'</g>'
def build(s):
    bg,fg,hd,ac,en,ko,cols,sym=TYPES[s['type']]; fmt=s.get('format','4x5'); W,H={'4x5':(1080,1350),'a-series':(1080,1527),'reel':(1080,1920)}[fmt]
    reel=fmt=='reel'; top=262 if reel else 56; end=1500 if reel else H-168
    o=f'<rect width="{W}" height="{H}" fill="{bg}"/>'+image(ROOT/f'logo/adco-logo-{"black" if fg==INK else "white"}.svg',56,top,250,115,'xMinYMin')
    o+=text(1020,top+36,en,40,ac,800,'end')+text(1020,top+84,ko,40,ac,800,'end')
    lines=s['headline']; kor=s.get('korean',[]); kor=[kor] if isinstance(kor,str) else kor
    if not 1<=len(lines)<=3: sys.exit('Use one to three headline lines.')
    if sum(len(l.split()) for l in lines)>8: sys.exit('Keep the headline to eight words.')
    if s['type']=='update':
        size=min([104]+[968/(.74*len(l)) for l in lines]); b=end-130-len(kor)*56; y0=b-(len(lines)-1)*size*1.06
        z=min(440,y0-size-top-150); o+=symbol(sym,1020-z*.86,top+150,z,fg,hd)
        for i,l in enumerate(lines): o+=text(56,y0+i*size*1.06,l,round(size),fg,400,fam='Archivo Expanded')
        for i,l in enumerate(kor): o+=text(58,b+84+i*56,l,46,fg,800)
        if not reel: o+=f'<rect x="60" y="{H-214}" width="960" height="6" fill="{fg}"/>'
    else:
        y=top+150
        for i,l in enumerate(lines):
            p,h=stretch(l.upper(),56,y,968,s.get('peaks',[.15,.95,.4])[i],cols[i]); o+=p; y+=h+22
        y-=22
        if end-y<260: sys.exit('Headline too tall: use longer words on each line, or fewer lines.')
        if s.get('cutout'): o+=image(s['cutout'],0,y-60,W,end+30-y+60,'xMidYMax meet')
        elif s.get('photo'): o+=image(s['photo'],0,y+44,W,end-y-44)
        else:
            z=min(520,end-y-60); o+=symbol(sym,1030-z*.97,y+50+(end-y-50-z)/2,z,fg,hd)
            for i,l in enumerate(kor): o+=text(56,end-62-(len(kor)-1-i)*80,l,72,fg,900)
    if not reel:
        for (a,b),x in zip(s.get('facts',[])[:3],(60,440,760)): o+=text(x,H-98,a,26,ac,800)+text(x,H-62,b,26,fg,600)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{o}</svg>',W,H
def main():
    spec=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8')); out=Path(sys.argv[2]).resolve(); svg,W,H=build(spec)
    out.with_suffix('.svg').write_text(svg,encoding='utf-8'); fonts=(ROOT/'fonts').as_uri()
    page=out.with_suffix('.tmp.html'); page.write_text(f'''<meta charset=utf8><style>@font-face{{font-family:Pretendard;src:url({fonts}/Pretendard-Variable.ttf);font-weight:45 920}}@font-face{{font-family:"Archivo Expanded";src:url({fonts}/ArchivoExpanded.ttf)}}*{{margin:0}}svg{{display:block}}</style>{svg}''',encoding='utf-8')
    try:
        exe=next((e for e in [os.environ.get('CHROME'),*map(shutil.which,['google-chrome','chromium','chromium-browser','chrome','msedge']),'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',r'C:\Program Files\Google\Chrome\Application\chrome.exe','/opt/pw-browsers/chromium'] if e and os.path.isfile(e)),None)
        if not exe: sys.exit('SVG written. NEED_CHROME for the PNG: install Chrome or set CHROME to its path.')
        subprocess.run([exe,'--headless','--no-sandbox','--hide-scrollbars','--force-device-scale-factor=2',f'--window-size={W},{H}','--virtual-time-budget=4000',f'--screenshot={out}',page.as_uri()],check=True,stderr=subprocess.DEVNULL,timeout=90)
    finally: page.unlink(missing_ok=True)
    print(out)
if __name__=='__main__': main()
