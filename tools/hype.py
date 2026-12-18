"""Offline 150 BPM roster cut. Run with python tools/hype.py."""
import io, math, random, subprocess as sp
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cairosvg
import numpy as np
from PIL import Image, ImageDraw, ImageOps, ImageEnhance
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'studio-hype'
OUT.mkdir(exist_ok=True)
# Title lines, path under home, first frame at native fps, frames advanced,
# normalized focus at start and end, visible fraction of height in portrait/wide.
GAMES = [
    ('SORCMERC','sorcmerc/trailer_tmp/clips/short_boss.avi',423,57,(.70,.424),(.69,.44),.75,.78),
    ('I AM A|ROGUE','i-am-a-rogue/trailer_tmp/cyan/take%08d.png',457,47,(.5,.5),(.45,.5),.318,.228),
    ('BATTLING|BUNS','battling-buns/trailer_tmp/%d.jpg',258,51,(.50,.559),(.50,.539),.71,.298),
    ('POP OFF','games-for-casuals/pop-off/shorts/p%d.jpg',247,43,(.50,.50),(.50,.50),.65,.305),
    ('HORDE','trailpartyops/trailer_tmp/clips/w19.avi',451,62,(.50,.5),(.54,.52),.65,.69),
    ('YET ANOTHER|4X','repos/yetanother4x/build/short/raw.avi',322,68,(.60,.57),(.51,.57),.78,.74),
]
# Original cut-corner capitals on a 60 x 100 grid. Holes use even-odd fill.
O='M13 0H47L60 13V87L47 100H13L0 87V13Z M22 20V80H38V20Z'
P='M0 0H47L60 13V54L47 67H22V100H0Z M22 20V47H38V20Z'
GLYPH={
'O':O,'P':P,'R':P.replace('47 67H22','51 63L62 100H39L30 67H22'),
'A':'M0 100L11 0H49L60 100H38L36 80H24L22 100Z M25 60H35L30 17Z',
'B':'M0 0H48L59 11V40L50 49L60 59V88L48 100H0Z M22 19V40H37V19Z M22 59V81H38V59Z',
'C':'M13 0H47L60 13V38H38V20H22V80H38V61H60V87L47 100H13L0 87V13Z',
'D':'M0 0H45L60 15V85L45 100H0Z M22 20V80H38V20Z',
'E':'M0 0H58V20H22V40H52V59H22V80H58V100H0Z',
'F':'M0 0H58V20H22V42H52V62H22V100H0Z',
'G':'M13 0H47L60 13V33H38V20H22V80H38V61H30V43H60V87L47 100H13L0 87V13Z',
'H':'M0 0H22V39H38V0H60V100H38V60H22V100H0Z',
'I':'M0 0H22V100H0Z','L':'M0 0H22V79H55V100H0Z',
'M':'M0 100V0H24L36 44L48 0H72V100H52V49L41 86H31L20 49V100Z',
'N':'M0 100V0H21L40 50V0H60V100H39L20 50V100Z',
'S':'M13 0H47L60 13V32H38V19H22V35L60 54V87L47 100H13L0 87V67H22V81H38V66L0 47V13Z',
'T':'M0 0H60V21H41V100H19V21H0Z',
'U':'M0 0H22V80H38V0H60V87L47 100H13L0 87Z',
'X':'M0 0H23L30 31L38 0H60L44 49L61 100H38L30 68L22 100H0L16 49Z',
'Y':'M0 0H23L31 39L39 0H62L42 63V100H20V63Z',
'4':'M0 55L20 0H43L22 56H34V37H54V56H62V76H54V100H33V76H0Z',
'W':'M0 0H21L25 57L33 0H49L57 57L61 0H82L71 100H49L41 49L33 100H11Z',
}

def lettering(word, width, height, color, tracking=6):
    paths=''
    x=0
    for c in word:
        if c!=' ':
            paths+=f'<path transform="translate({x} 0)" d="{GLYPH[c]}"/>'
        x+=dict(I=22,M=72,W=82).get(c,30 if c==' ' else 60)+tracking
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width*2}" height="{height*2}" viewBox="0 0 {x+16-tracking} 100" preserveAspectRatio="none"><g fill-rule="evenodd" fill="{color}" transform="translate(15 0) skewX(-8.5)">{paths}</g></svg>'
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).resize((width,height),Image.Resampling.LANCZOS)

INK='#0a0911'
LIME='#dcff27'
WHITE='#fffdf0'

def center(im, layer, x, y):
    im.paste(layer,(round(x-layer.width/2),round(y-layer.height/2)),layer)

def plaque(name,i,w,h):
    tall=w<h
    im=Image.new('RGBA',(w*2,round(h*.52)))
    d=ImageDraw.Draw(im)
    y=im.height//2
    lines=name.split('|') if tall else [name.replace('|',' ')]
    size=int(min(w*.174,h*.175))
    depth=int(size*(.74 if len(lines)==1 else 1.26))
    r=random.Random(12)
    d.rectangle((0,y-depth,w*2,y+depth),INK)
    for side in (-1,1):
        edge=y+side*depth
        for j in range(95):
            x=r.randrange(w//3,5*w//3)
            a=r.randint(4,54)
            d.polygon([(x,edge-side*3),(x+260,edge-side*3),(x+side*440,edge+side*a)],INK)
        d.line((w*.52,edge,w*1.48,edge),LIME,width=5)
    for j,line in enumerate(lines):
        width=int(min(w*(.89 if tall else .82),size*(.78*len(line)+.29)))
        yy=y+(j-(len(lines)-1)/2)*size*1.05
        center(im,lettering(line,width,size,LIME if j==len(lines)-1 else WHITE),w,yy)
    return im.rotate(5,resample=Image.Resampling.BICUBIC,expand=True)

def source(game,tall):
    name,path,start,count,a,b,ph,wh=game
    file=str(Path.home()/path)
    if '%' in file:
        for j in range(48):
            yield Image.open(file%(start+round(count*j/47))).convert('RGB')
        return
    # Decode by frame number even for AVI captures missing their seek table.
    cmd=['ffmpeg','-loglevel','error','-threads','3','-i',file,'-an','-vf',
         f'trim=start_frame={start}:end_frame={start+count+1},scale=1920:1080','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        k=-1
        for j in range(48):
            while k<round(count*j/47):
                data=proc.stdout.read(1920*1080*3)
                k+=1
            yield Image.frombytes('RGB',(1920,1080),data)
        if proc.wait():
            raise RuntimeError(file)

def gameplay(game,w,h):
    name,path,start,count,a,b,ph,wh=game
    for j,frame in enumerate(source(game,w<h)):
        t=j/47
        x,y=[v+(u-v)*t for v,u in zip(a,b)]
        if name.startswith("I AM"):
            y=np.interp(j,[0,8,14,33,40,47],[180,219,218,217,191,181])/360
            x=np.interp(j,[0,34,44,47],[320,319,308,286])/640
            frame=frame.point([round(255*(k/255)**.8) for k in range(256)]*3)
        if name.startswith("BATTLING") and w>h:
            y=.365
        z=(ph if w<h else wh)*(1-.065*t-.06*max(0,1-j/6)**2)
        dh=min(frame.height*z,frame.width*h/w)
        dw=dh*w/h
        left=max(0,min(frame.width-dw,frame.width*x-dw/2))
        top=max(0,min(frame.height-dh,frame.height*y-dh/2))
        method=Image.Resampling.NEAREST if frame.width==640 else Image.Resampling.BICUBIC
        im=frame.resize((w,h),method,box=(left,top,left+dw,top+dh))
        yield ImageEnhance.Color(im).enhance(1.24)

def burst(im,j):
    w,h=im.size
    d=ImageDraw.Draw(im)
    r=random.Random(16)
    for k in range(85):
        angle=r.random()*6.28
        dx,dy=math.cos(angle)*w,math.sin(angle)*h
        u=.16+r.random()*.42+j*.042
        v=u+r.uniform(.03,.31)
        x,y=w/2+v*dx,h/2+v*dy
        d.polygon([(x,y),(x+dy*.006,y-dx*.006),(w/2+dx*u,h/2+dy*u)],LIME if k%3 else WHITE)

def segment(i,w,h):
    tall=w<h
    if i==len(GAMES):
        mark=Image.open(io.BytesIO(cairosvg.svg2png(url=str(ROOT/'img/lorebound-mark.svg'),scale=4)))
        logo=Image.new('RGBA',(1060,800))
        center(logo,mark.resize((320,400)),530,210)
        center(logo,lettering('LOREBOUND',998,155,WHITE),530,535)
        center(logo,lettering('GAMES',425,74,LIME,32),530,702)
        for j in range(60):
            im=Image.new('RGB',(w,h),INK)
            if j<10: burst(im,j)
            s=(.86 if tall else .95)*(1+.64*max(0,1-j/5)**2+.04*j/60)
            center(im,logo.resize((int(1060*s),int(800*s))),w/2,h/2)
            yield ImageEnhance.Brightness(im).enhance(min(1,(59-j)/9))
        return
    game=GAMES[i]
    card=plaque(game[0],i,w,h)
    def meter(im):
        d=ImageDraw.Draw(im)
        step=round(394/len(GAMES))
        for k in range(len(GAMES)):
            x=w/2-197+k*step
            y=int(h*.074)
            pts=[(x,y),(x+step-6,y),(x+step-12,y+17),(x-6,y+17)]
            d.polygon(pts,LIME if k==i else WHITE if k<i else INK,outline="#676776",width=2)
    for j,im in enumerate(gameplay(game,w,h)):
        base=im.copy()
        if j<8: burst(im,j+2)
        if j>=45: im=ImageEnhance.Color(im).enhance((48-j)/4)
        meter(im)
        yield im
    gray=ImageOps.autocontrast(base.convert('L'),cutoff=1).convert('RGB')
    for j in range(24):
        im=gray.copy()
        if j<9: burst(im,j)
        if j<3: im=Image.blend(im,Image.new('RGB',im.size,WHITE),.52-j*.21)
        s=[1.68,1.33,1.1,.96,.98,1][min(j,5)]
        layer=card if s==1 else card.resize((int(card.width*s),int(card.height*s)))
        center(im,layer,w/2+(1-s)*w*.32,h*(.69 if tall else .72))
        meter(im)
        if j>=21:
            d=ImageDraw.Draw(im)
            x=w*(j-21)*.55
            for offset,color in [(0,LIME),(-.12,INK)]:
                u=x+w*offset
                d.polygon([(0,0),(u+.22*w,0),(u-.19*w,h),(0,h)],color)
        yield im

def score():
    sr=48000
    end=len(GAMES)*2.4
    mix=np.zeros((round(sr*(end+2)),2))
    rng=np.random.default_rng(86)
    tau=math.tau
    def add(at,x,pan=0):
        n=round(at*sr)
        dest=mix[n:n+len(x)]
        dest+=x[:len(dest),None]*np.array([1-pan,1+pan])
    def noise(t,freq):
        return sosfilt(butter(2,freq,'high',fs=sr,output='sos'),rng.normal(size=len(t)))
    def wave(p):
        return np.sin(tau*p)
    def time(d):
        return np.arange(round(sr*d))/sr
    for i in range(len(GAMES)+1):
        at=2.4*i
        root=55*2**([0,-2,-4,-5,-4,-2][i%6]/12) if at<end else 55
        # Four-beat break with a stop on the fifth beat and a pickup.
        for j in ([0,3,6,10,11,14,16,22] if at<end else [0]):
            t=time(.34)
            add(at+j*.1,1.1*wave(47*t+3*(1-np.exp(-t*60)))*np.exp(-t*12)+.18*noise(t,3000)*np.exp(-t*350))
        if at<end:
            for j in [4,12,21,23]:
                t=time(.24)
                add(at+j*.1,(.38*noise(t,950)*np.exp(-t*18)+.53*wave(182*t+.9*(1-np.exp(-80*t)))*np.exp(-32*t))*(1 if j<16 else .55))
            for j in range(16):
                t=time(.12)
                add(at+j*.1,noise(t,7300)*(.125 if j%4==2 else .067)*np.exp(-t*(32 if j%4==2 else 73)),(-1)**j*.45)
            for j,n,d in [(0,0,3),(3,0,2),(6,12,2),(8,7,2),(10,0,1),(11,0,2),(14,3,2)]:
                t=time(.1*d)
                f=root*2**(n/12)
                env=np.minimum(1,(.1*d-t)*140)*np.exp(-t*4)
                add(at+.1*j,.53*np.tanh(2*wave(f*t)+.6*wave(f*2*t)+.32*wave(f*3*t))*env)
            for j,n in enumerate([12,19,24,27,31,27,24,19]):
                t=time(.31)
                f=root*2**((n+12)/12)
                pluck=(wave(t*f)+.33*wave(t*f*2.007)+.2*wave(t*f*3))*np.exp(-t*14)*np.minimum(1,t*400)
                add(at+.2*j,.17*pluck,(-1)**j*.32)
                add(at+.2*j+.3,.05*pluck,-(-1)**j*.55)
        hit=at+(1.6 if at<end else 0)
        t=time(.28)
        add(hit-.28,.22*noise(t,1900)*(t/.28)**3)
        t=time(1.9)
        add(hit,.87*wave(43*t+6*(1-np.exp(-t*23)))*np.exp(-5*t))
        for side in [-1,1]:
            add(hit,.24*noise(t,2200)*np.exp(-7*t),side)
            for m in [1,1.5,2,4]:
                p=t*root*m*(1+side*.004)
                add(hit,.16*np.tanh(2.4*wave(p)+wave(p*2))*np.exp(-t*(4 if at<end else 2.3)),side)
        for j,ratio in enumerate([8,12,16]):
            add(hit+.043*j,.117*wave(t*ratio*root)*np.exp(-6*t),.38*(j-1))
    mix[-12000:]*=np.linspace(1,0,12000)[:,None]
    wavfile.write(OUT/'score.wav',sr,np.tanh(mix*.88).astype('float32'))


def encode(job):
    w,h,i=job
    path=OUT/f'{w}-{i}.mp4'
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','30','-i','-',
         '-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-threads','3','-crf','15',path]
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        for frame in segment(i,w,h):
            p.stdin.write(frame.tobytes())
        p.stdin.close()
        if p.wait():
            raise RuntimeError(path)
    return path

def build():
    score()
    n=len(GAMES)+1
    with ProcessPoolExecutor(5) as pool:
        jobs=[(w,h,i) for w,h in [(1080,1920),(1920,1080)] for i in range(n)]
        parts=list(pool.map(encode,jobs))
    for name,clips in [('hype_9x16',parts[:n]),('hype',parts[n:])]:
        manifest=OUT/'clips.txt'
        manifest.write_text(''.join(f"file '{p.name}'\n" for p in clips))
        sp.run(['ffmpeg','-loglevel','error','-y','-f','concat','-i',manifest,'-i',OUT/'score.wav',
                '-c:v','copy','-af','loudnorm=I=-14:TP=-2:LRA=7','-ar','48000','-c:a','aac','-b:a','192k',
                '-movflags','+faststart',OUT/(name+'.mp4')],check=True)
    small=OUT/'hype_discord.mp4'
    rate=min(3400,int(59000/(2.4*len(GAMES)+2))-210)
    sp.run(['ffmpeg','-y','-loglevel','error','-i',OUT/'hype.mp4','-vf','scale=1280:720:flags=lanczos',
            '-c:v','libx264','-b:v',f'{rate}k','-maxrate',f'{rate}k','-bufsize','1700k','-c:a','copy',
            '-movflags','+faststart',small],check=True)
    if small.stat().st_size>=8000000:
        raise ValueError('Discord cap exceeded')
    for p in parts:
        p.unlink()
    manifest.unlink()

if __name__=='__main__':
    build()
