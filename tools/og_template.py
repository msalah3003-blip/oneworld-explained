#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One share-card template per section, fed by the article title alone.

    python3 og_template.py --section dalil-alashum --title "البورصة المفتوحة عالية..." [--out card.png]

Every section shares one layout; only the accent, the section name and the
writing direction change. Same template, so a new article gets a card without
anyone asking for one.
"""
import argparse, os, subprocess, math, re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE) if os.path.basename(HERE) == 'tools' else HERE
LOCAL_FONTS = os.path.join(HERE, 'og_fonts', 'fonts.css')
GFONTS = ('https://fonts.googleapis.com/css2?'
          'family=IBM+Plex+Sans+Arabic:wght@400;600&family=Reem+Kufi&display=swap')


def find_chrome():
    """A browser we can screenshot with, or stop loudly."""
    import shutil, glob
    cand = [os.environ.get('OG_CHROME')] + ['google-chrome', 'google-chrome-stable',
                                            'chromium', 'chromium-browser']
    for c in cand:
        if c and (shutil.which(c) or (os.path.isabs(c) and os.path.exists(c))):
            return shutil.which(c) or c
    for pat in ('~/.cache/ms-playwright/chromium-*/chrome-linux/chrome',
                '/root/.cache/ms-playwright/chromium-*/chrome-linux/chrome'):
        hits = glob.glob(os.path.expanduser(pat))
        if hits:
            return hits[0]
    raise SystemExit('og_template: no Chrome/Chromium found. Set OG_CHROME or install one.')


def check_fonts():
    """Local font set, or the CDN. Either way the card must come out with text."""
    if os.path.exists(LOCAL_FONTS):
        return "file://" + LOCAL_FONTS, False
    return GFONTS, True
BG='#0b1220'; INK='#ffffff'; MUT='#93a6bd'

SECTIONS = {
 'dalil-alashum':      ('دليل الأسهم',        '#4ade80', 'ar'),
 'thiqa-oneworld':     ('ثِقة',               '#d9c27a', 'ar'),
 'tarikh-hadarat':     ('تاريخ وحضارات',      '#e0a94a', 'ar'),
 'ulum-basita-science':('علوم بسيطة',         '#4cc9f0', 'ar'),
 'sharh-bebasata':     ('شروحات ببساطة',      '#7b8cff', 'ar'),
 'bazaker-sah':        ('بذاكر صح',           '#ffd166', 'ar'),
 'architecture-engineer':('هندسة وعمارة',     '#f0a33a', 'ar'),
 'ala-ras-kol-daqiqa': ('على رأس كل دقيقة',   '#ef476f', 'ar'),
 'mostaqbal-alalam':   ('مستقبل العالم',      '#4cc9f0', 'ar'),
 'flosk-bebasata':     ('فلوسك ببساطة',       '#4ade80', 'ar'),
 'lemondeexplique':    ('Le Monde Expliqué',  '#4cc9f0', 'fr'),
 'simple-science-explained':('لماذا؟',        '#4cc9f0', 'ar'),
 'drafts':             ('عالم واحد',          '#4cc9f0', 'ar'),
}
DEFAULT = ('عالم واحد', '#93a6bd', 'ar')
RATIOS = {'wide': (1200, 630), '16x9': (1200, 675), 'square': (1200, 1200)}

def ring(accent, size=300, n=10):
    cx=cy=size/2; R=size*0.40; r=size*0.052
    cols=['#ff6b81','#4cc9f0','#57d9a3','#ffd166','#8b7cff','#ff9f68','#6ee7b7','#ff8fa3','#e0a94a','#2ec4b6']
    s=[f"<svg width='{size}' height='{size}' viewBox='0 0 {size} {size}' xmlns='http://www.w3.org/2000/svg'>"]
    s.append(f"<circle cx='{cx}' cy='{cy}' r='{R}' fill='none' stroke='{MUT}' stroke-width='1' opacity='.35'/>")
    for i in range(n):
        a=-math.pi/2+i*2*math.pi/n
        x=cx+R*math.cos(a); y=cy+R*math.sin(a)
        s.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{r:.1f}' fill='{cols[i%n]}' opacity='.95'/>")
        s.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='{r*2.1:.1f}' fill='{cols[i%n]}' opacity='.12'/>")
    s.append(f"<circle cx='{cx}' cy='{cy}' r='{size*0.155:.1f}' fill='{accent}' opacity='.18'/>")
    s.append(f"<circle cx='{cx}' cy='{cy}' r='{size*0.115:.1f}' fill='{accent}'/>")
    s.append(f"<text x='{cx}' y='{cy+size*0.048:.1f}' font-family=\"'Reem Kufi'\" font-size='{size*0.13:.1f}' fill='#0b1220' text-anchor='middle' font-weight='700'>ع</text>")
    s.append('</svg>')
    return ''.join(s)

def clean_title(t):
    t = re.sub(r'\s*[·|—-]\s*(على رأس كل دقيقة|عالم واحد|One World Explained)\s*$','',t)
    return t.strip()

def split_title(title):
    """Headline = the part before the colon; the rest becomes a smaller sub-line."""
    for sep in (':', ' — ', ' – '):
        if sep in title:
            head, _, rest = title.partition(sep)
            if len(head.strip()) >= 12:
                return head.strip(), rest.strip()
    return title.strip(), ''

def wrap(title, per_line):
    """Greedy wrap on word boundaries so the title never overflows the card."""
    words=title.split(); lines=[]; cur=''
    for w in words:
        cand=(cur+' '+w).strip()
        if len(cand)<=per_line or not cur: cur=cand
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines[:3]

def build(section, title, out, sub_override=None, ratio='wide', legible=False, crop_safe=False):
    font_href, remote_fonts = check_fonts()
    name, accent, lang = SECTIONS.get(section, DEFAULT)
    rtl = lang=='ar'; d='rtl' if rtl else 'ltr'
    title=clean_title(title)
    head, sub = split_title(title)
    if sub_override: sub = sub_override
    per = 16 if len(head)<=30 else (19 if len(head)<=42 else 22)
    lines=wrap(head, per)
    while len(lines)>3:
        per += 3; lines=wrap(head, per)
    longest=max(len(l) for l in lines)
    tsize = 92 if longest<=12 else (78 if longest<=16 else (66 if longest<=20 else 56))
    if len(lines)==3 and tsize>60: tsize=60
    if len(lines)>=3 and longest>22: tsize=52
    fam = "'IBM Plex Sans Arabic'"
    W,H = RATIOS[ratio]
    k = W/1200.0                      # everything below is authored at 1200 wide
    def px(v): return max(9,int(round(v*k)))
    square = ratio=='square'
    cropsafe = (ratio=='wide' and crop_safe)
    tsize = int(tsize*k*(1.18 if square else 1.0))
    if legible:                        # small cards get type that survives the shrink
        tsize = int(tsize*1.55)
    side = ("right:%dpx;text-align:right" % px(64) if rtl else "left:%dpx;text-align:left" % px(64))
    top  = ("right:%dpx" % px(64) if rtl else "left:%dpx" % px(64))
    fig_size = int(300*k*(0.80 if square else 1.0))
    if cropsafe:
        # everything a centre-crop to 1:1 or 3:2 must keep lives inside 630px
        safe = 520
        art_w = safe; art_top = None
        side = "left:%dpx;right:%dpx;text-align:center" % ((W-safe)//2, (W-safe)//2)
        fig_size = int(190*k)
        fig_side = ("left:%dpx" % px(28) if rtl else "right:%dpx" % px(28))
        fig_top = px(230)
        bar_m = "margin:%dpx auto %dpx auto" % (px(18),px(16))
        sub_max = safe
        per = 13
        lines = wrap(head, per)
        while len(lines) > 4:
            per += 2; lines = wrap(head, per)
        longest = max(len(l) for l in lines)
        tsize = 62 if longest<=11 else (56 if longest<=14 else (50 if longest<=17 else 44))
        if legible: tsize = int(tsize*1.12)
    elif square:
        # square: the mark sits centred at the top, the headline centred under it
        fig_size = int(240*k)
        art_top = px(470); art_w = W - px(140)
        fig_top = px(150)
        fig_side = "left:50%%;margin-left:-%dpx" % (fig_size//2)
        side = "left:%dpx;right:%dpx;text-align:center" % (px(80),px(80))
        bar_m = "margin:%dpx auto %dpx auto" % (px(22),px(20))
        sub_max = art_w
        tsize = int(tsize*1.34)
    else:
        art_top = px(158); art_w = int(752*k)
        fig_top = px(165)
        fig_side = ("left:%dpx" % px(74) if rtl else "right:%dpx" % px(74))
        bar_m = "margin:%dpx 0 %dpx auto" % (px(20),px(18)) if rtl else "margin:%dpx auto %dpx 0" % (px(20),px(18))
        sub_max = int(700*k)
    html=f"""<!doctype html><html lang='{lang}' dir='{d}'><head><meta charset='utf-8'>
<link rel='stylesheet' href='{font_href}'>
<style>
 *{{margin:0;padding:0;box-sizing:border-box}}
 html,body{{width:{W}px;height:{H}px;overflow:hidden}}
 body{{background:{BG};color:{INK};font-family:{fam},sans-serif;direction:{d};position:relative}}
 .glow{{position:absolute;width:{int(820*k)}px;height:{int(820*k)}px;border-radius:50%;
   background:radial-gradient(circle,{accent}26 0%,transparent 62%);left:-{int(180*k)}px;top:-{int(110*k)}px}}
 .top{{position:absolute;top:{px(50)}px;{top};display:flex;align-items:center;gap:{px(12)}px;white-space:nowrap}}
 .dots{{display:flex;gap:{px(6)}px}}
 .dots i{{width:{px(9)}px;height:{px(9)}px;border-radius:50%;display:block}}
 .mark{{font-size:{px(22)}px;color:{MUT};font-weight:600;padding:0 {px(6)}px}}
 .art{{position:absolute;{('top:%dpx;bottom:%dpx;display:flex;flex-direction:column;justify-content:center;' % (px(96),px(104))) if crop_safe else ('top:%dpx;' % art_top)}{side};width:{art_w}px}}
 h1{{font-size:{tsize}px;line-height:1.2;font-weight:600;color:#fff}}
 .bar{{height:{max(4,px(6))}px;width:{int(112*k)}px;background:{accent};border-radius:4px;{bar_m}}}
 .sub{{-webkit-line-clamp:2;display:-webkit-box;-webkit-box-orient:vertical;overflow:hidden;margin-top:{px(22)}px;font-size:{int(27*k*(1.1 if legible else 1.0))}px;line-height:1.45;color:{MUT};max-width:{sub_max}px;{'margin-left:auto;margin-right:auto' if (square or crop_safe) else ('margin-left:auto' if rtl else '')}}}
 .fig{{position:absolute;top:{fig_top}px;{fig_side};width:{fig_size}px;height:{fig_size}px}}
 .foot{{position:absolute;bottom:{px(44)}px;left:{px(64)}px;right:{px(64)}px;display:flex;justify-content:space-between;
        align-items:flex-end;border-top:1px solid #1e2a3c;padding-top:{px(16)}px}}
 .dom{{font-size:{px(19)}px;color:#7f92a8}}
 .latin{{font-size:{px(15)}px;letter-spacing:.34em;color:#7f92a8;text-transform:uppercase}}
</style></head><body>
<div class='glow'></div>
<div class='top'><div class='dots'>
 <i style='background:#ff6b81'></i><i style='background:#4cc9f0'></i><i style='background:#57d9a3'></i>
 <i style='background:#ffd166'></i><i style='background:#8b7cff'></i><i style='background:#ff9f68'></i>
</div><div class='mark'>{name}</div></div>
<div class='art'><h1>{'<br>'.join(lines)}</h1><div class='bar'></div>{('<div class="sub">%s</div>' % sub) if sub else ''}</div>
<div class='fig'>{ring(accent, size=fig_size)}</div>
<div class='foot'><span class='latin'>One World Explained</span><span class='dom'>{name}</span></div>
</body></html>"""
    hp=os.path.join('/tmp','ogcard_'+os.path.basename(out)+'.html'); open(hp,'w',encoding='utf-8').write(html)
    cmd=[find_chrome(),'--headless=new','--disable-gpu','--no-sandbox','--hide-scrollbars',
         '--allow-file-access-from-files','--force-device-scale-factor=1','--window-size=%d,%d'%(W,H)]
    if remote_fonts:
        cmd.append('--virtual-time-budget=8000')
    cmd += ['--screenshot='+out,'file://'+os.path.abspath(hp)]
    subprocess.run(cmd,capture_output=True,timeout=120)
    verify_card(out, title, W, H)
    return out, lines


def verify_card(path, title, want_w=1200, want_h=630):
    """Refuse to hand back a blank or textless card."""
    from PIL import Image
    if not os.path.exists(path):
        raise SystemExit('og_template: the browser produced no file at %s' % path)
    im = Image.open(path).convert('RGB')
    if im.size != (want_w, want_h):
        raise SystemExit('og_template: %s is %s, expected %s' % (path, im.size, (want_w, want_h)))
    # the headline is white on #0b1220; a missing font renders far too little of it
    box = im.crop((int(want_w*0.25), int(want_h*0.19), want_w-20, int(want_h*0.75)))
    bright = sum(1 for p in box.getdata() if p[0] > 200 and p[1] > 200 and p[2] > 200)
    if bright < max(600, int(4000*(want_w/1200.0)*(want_h/630.0)*0.5)):
        raise SystemExit('og_template: %s has almost no headline text (%d bright px) - '
                         'the font did not load; refusing to emit a half card' % (path, bright))

def feed_batch(section, limit, repo, dry):
    """Generate a card for every recent post of a blog that has none yet."""
    import json, urllib.request
    UA={'User-Agent':'InstinctBot/1.0 (share cards; contact m.salah3003@gmail.com)'}
    u='https://%s.blogspot.com/feeds/posts/default?alt=json&max-results=%d'%(section,limit)
    d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read().decode('utf-8','ignore'))
    outdir=os.path.join(repo,'img',section,'og1200'); os.makedirs(outdir,exist_ok=True)
    made=[]
    for e in d['feed']['entry']:
        title=e['title']['$t']
        link=[l['href'] for l in e['link'] if l['rel']=='alternate'][0]
        slug=link.rstrip('/').split('/')[-1].replace('.html','')
        dst=os.path.join(outdir,slug+'.png')
        if os.path.exists(dst):
            continue
        if dry:
            made.append((slug,'would-create')); continue
        build(section,title,dst)
        made.append((slug,'made'))
    return made

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--section',required=True)
    ap.add_argument('--title')
    ap.add_argument('--out',help='defaults to <repo>/img/<section>/og1200/<slug>.png')
    ap.add_argument('--slug',help='post slug; writes <repo>/img/<section>/og1200/<slug>.png')
    ap.add_argument('--sub',help='subtitle line; when given the title is used as the headline verbatim')
    ap.add_argument('--ratio',default='wide',choices=['wide','16x9','square'],help='wide=1200x630, 16x9=1200x675, square=1200x1200')
    ap.add_argument('--legible',action='store_true',help='bigger type for small thumbnails (400px wide)')
    ap.add_argument('--crop-safe',dest='crop_safe',action='store_true',
                    help='keep the headline inside the 630px centre so a 1:1 or 3:2 crop keeps it whole')
    ap.add_argument('--webp',action='store_true',help='also write <slug>-400/-800/-1200.webp next to the PNG')
    ap.add_argument('--manifest',help='defaults to <repo>/og-manifest.json')
    ap.add_argument('--feed',action='store_true',help='batch: every recent post without a card')
    ap.add_argument('--limit',type=int,default=10)
    ap.add_argument('--repo',default=REPO)
    ap.add_argument('--dry',action='store_true')
    a=ap.parse_args()
    a.manifest = a.manifest or os.path.join(a.repo,'og-manifest.json')
    if a.slug:
        import json, datetime
        from PIL import Image
        outdir=os.path.join(a.repo,'img',a.section,'og1200'); os.makedirs(outdir,exist_ok=True)
        dst=a.out or os.path.join(outdir,a.slug+'.png')
        os.makedirs(os.path.dirname(dst),exist_ok=True)
        build(a.section,a.title,dst,a.sub,a.ratio,a.legible,a.crop_safe)
        im=Image.open(dst).convert('RGB').quantize(colors=160, method=Image.MEDIANCUT, dither=Image.NONE)
        im.save(dst,'PNG',optimize=True)
        size=os.path.getsize(dst)
        rel='img/%s/og1200/%s.png'%(a.section,a.slug)
        url='https://msalah3003-blip.github.io/oneworld-explained/'+rel
        try: man=json.load(open(a.manifest,encoding='utf-8'))
        except Exception: man={'cards':[]}
        man['cards']=[c for c in man.get('cards',[]) if c.get('path')!=rel]
        man['cards'].append({'blog':a.section,'slug':a.slug,'path':rel,'url':url,
                             'title':a.title,'generated':datetime.date.today().isoformat(),'bytes':size})
        man['cards'].sort(key=lambda c:(c['blog'],c['slug']))
        json.dump(man,open(a.manifest,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
        if a.webp:
            base=os.path.splitext(dst)[0]
            im2=Image.open(dst).convert('RGB')
            for w in (1200,800,400):
                h=round(im2.height*w/im2.width)
                o=im2.resize((w,h),Image.LANCZOS)
                o.save('%s-%d.webp'%(base,w),'WEBP',quality=82,method=6)
        print('ok %s %d bytes'%(dst,size))
    elif a.feed:
        for slug,st in feed_batch(a.section,a.limit,a.repo,a.dry):
            print(st,slug)
    else:
        out=a.out or os.path.join(a.repo,'img',a.section,'og1200',(a.slug or 'card')+'.png')
        os.makedirs(os.path.dirname(out),exist_ok=True)
        p,lines=build(a.section,a.title,out,a.sub,a.ratio,a.legible,a.crop_safe)
        print(('ok ' if os.path.exists(p) else 'FAIL ')+p, '| lines:', lines)
