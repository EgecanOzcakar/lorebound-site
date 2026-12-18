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
    ('SORCMERC','sorcmerc/trailer_tmp/clips/short_boss.avi',417,47,(.70,.473),(.735,.48),.715,.72),
    ('I AM A|ROGUE','i-am-a-rogue/trailer_tmp/review/take%08d.png',483,47,(.5,.5),(.45,.5),.318,.228),
    ('BATTLING|BUNS','battling-buns/trailer_tmp/%d.jpg',258,51,(.50,.581),(.50,.576),.772,.298),
    ('POP OFF','games-for-casuals/pop-off/shorts/p%d.jpg',247,43,(.50,.50),(.50,.50),.65,.305),
    ('SWARM','games-for-casuals/swarm/shorts/short_9x16.mp4',243,47,(.54,.526),(.58,.595),.57,.397),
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

# Freeze subject x, crop centre y, and crop height in source coordinates.
FOCUS = [
    (.737,.47,.596), (.425,.54,.30), (.255,.525,.56),
    (.5,.52,.61), (.661,.631,.622), (.52,.60,.465), (.468,.555,.56),
]

def slot(i,w,h):
    cols,row,k= (7,0,i) if w>h else ((4,0,i) if i<4 else (3,1,i-4))
    height=h if w>h else h//2
    return (round(w*k/cols),row*height,round(w*(k+1)/cols),(row+1)*height)

def panel(frame,box,size):
    return frame.resize(size,Image.Resampling.NEAREST if frame.width==640 else Image.Resampling.BICUBIC,box=box)

def crop(frame,x,y,z,aspect):
    dh=min(frame.height*z,frame.width/aspect)
    dw=dh*aspect
    left=max(0,min(frame.width-dw,frame.width*x-dw/2))
    top=max(0,min(frame.height-dh,frame.height*y-dh/2))
    return left,top,min(frame.width,left+dw),min(frame.height,top+dh)

def decorate(im,i):
    w,h=im.size
    shadow=Image.new('RGB',im.size,INK)
    mask=Image.fromarray(np.interp(np.arange(h)/h,[0,.1,.51,.68,1],[130,0,0,255,255]).astype('uint8')[:,None])
    im.paste(shadow,mask=mask.resize(im.size))
    lines=GAMES[i][0].split('|')
    for k,line in enumerate(reversed(lines)):
        height=66 if not k else 41
        width=min(w-26,int(height*.71*len(line)))
        center(im,lettering(line,width,height,LIME if not k else WHITE),w/2,h*.815-k*62)
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,w-1,h-1),outline=INK,width=4)
    d.polygon([(w/2-33,h*.88),(w/2+36,h*.88),(w/2+30,h*.89),(w/2-39,h*.89)],LIME)
    return im

def board(w,h):
    base=Image.new('RGB',(w,h),INK)
    d=ImageDraw.Draw(base)
    for x in range(-h,w,32):
        d.line((x,0,x+h,h),'#171621',4)
    for k in range(len(GAMES)):
        d.rectangle(slot(k,w,h),outline='#302e39',width=3)
    return base

def source(game):
    name,path,start,count,a,b,ph,wh=game
    file=str(Path.home()/path)
    if '%' in file:
        for j in range(48):
            yield Image.open(file%(start+round(count*j/47))).convert('RGB')
        return
    width,height=(1080,1920) if name=="SWARM" else (1920,1080)
    # Decode by frame number even for AVI captures missing their seek table.
    cmd=['ffmpeg','-loglevel','error','-threads','3','-i',file,'-an','-vf',
         f'trim=start_frame={start}:end_frame={start+count+1},scale={width}:{height}','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        k=-1
        for j in range(48):
            while k<round(count*j/47):
                data=proc.stdout.read(width*height*3)
                k+=1
            yield Image.frombytes('RGB',(width,height),data)
        if proc.wait():
            raise RuntimeError(file)

def gameplay(game,w,h):
    name,path,start,count,a,b,ph,wh=game
    for j,frame in enumerate(source(game)):
        t=j/47
        x,y=[v+(u-v)*t for v,u in zip(a,b)]
        if name.startswith("I AM"):
            y=np.interp(j,[0,10,24,32,47],[218,218,181,181,181])/360
            x=np.interp(j,[0,20,37,47],[320,317,298,277])/640
            frame=frame.point([round(255*(k/255)**.8) for k in range(256)]*3)
        if name.startswith("BATTLING") and w>h:
            y=.445
        if name=="SWARM" and w>h:
            y=np.interp(j,[0,14,22,34,47],[.52,.61,.665,.669,.648])
        z=(ph if w<h else wh)*(1-.065*t-.06*max(0,1-j/6)**2)
        if name.startswith("BATTLING") and w<h:
            y=.241+z/2
        box=crop(frame,x,y,z,w/h)
        yield frame,box,ImageEnhance.Color(panel(frame,box,(w,h))).enhance(1.24)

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
        gray=board(w,h)
        color=gray.copy()
        for k in range(i):
            pos=slot(k,w,h)[:2]
            for target,mode in [(gray,'gray'),(color,'color')]:
                target.paste(Image.open(OUT/f'{w}-{k}-{mode}.png'),pos)
        for j in range(12):
            yield Image.blend(gray,color,min(1,(j+1)/3))
        mark=Image.open(io.BytesIO(cairosvg.svg2png(url=str(ROOT/'img/lorebound-mark.svg'),scale=4)))
        logo=Image.new('RGBA',(1060,800))
        center(logo,mark.resize((320,400)),530,210)
        center(logo,lettering('LOREBOUND',998,155,WHITE),530,535)
        center(logo,lettering('GAMES',425,74,LIME,32),530,702)
        for j in range(60):
            im=Image.new('RGB',(w,h),INK)
            if j<10: burst(im,j)
            s=(.86 if tall else .95)*(1+(.22 if tall else .37)*max(0,1-j/5)**2+.04*j/60)
            center(im,logo.resize((int(1060*s),int(800*s))),w/2,h/2)
            yield ImageEnhance.Brightness(im).enhance(min(1,(59-j)/9))
        return
    game=GAMES[i]

    def meter(im):
        d=ImageDraw.Draw(im)
        step=round(394/len(GAMES))
        for k in range(len(GAMES)):
            x=w/2-197+k*step
            y=int(h*.074)
            pts=[(x,y),(x+step-6,y),(x+step-12,y+17),(x-6,y+17)]
            d.polygon(pts,LIME if k==i else WHITE if k<i else INK,outline="#676776",width=2)
    for j,(frame,box,im) in enumerate(gameplay(game,w,h)):
        if j<8: burst(im,j+2)
        meter(im)
        yield im
    target=slot(i,w,h)
    l,t,r,b=target
    size=(r-l,b-t)
    focus=crop(frame,*FOCUS[i],size[0]/size[1])
    color=ImageEnhance.Color(panel(frame,focus,size)).enhance(1.3)
    gray=ImageOps.autocontrast(frame.convert('L'),cutoff=.5)
    still=decorate(panel(gray,focus,size).convert('RGB'),i)
    still.save(OUT/f'{w}-{i}-gray.png')
    decorate(color,i).save(OUT/f'{w}-{i}-color.png')
    frame.save(OUT/f'{w}-{i}-source.png')
    np.save(OUT/f'{w}-{i}.npy',box)

def reveal(i,w,h):
    frame=Image.open(OUT/f'{w}-{i}-source.png')
    box=np.load(OUT/f'{w}-{i}.npy')
    target=slot(i,w,h)
    l,t,r,b=target
    focus=crop(frame,*FOCUS[i],(r-l)/(b-t))
    gray=ImageOps.autocontrast(frame.convert('L'),cutoff=.5)
    still=Image.open(OUT/f'{w}-{i}-gray.png')
    base=board(w,h)
    for k in range(i):
        base.paste(Image.open(OUT/f'{w}-{k}-gray.png'),slot(k,w,h)[:2])
    for j in range(24):
        im=base.copy()
        if j<8:
            u=1-(1-j/8)**2
            dest=tuple(round(a+(b-a)*u) for a,b in zip((0,0,w,h),target))
            # Interpolate the camera centre and height. Match the moving
            # aperture's aspect ratio so sprites never stretch during docking.
            x0,y0,x1,y1=[a+(b-a)*u for a,b in zip(box,focus)]
            aspect=(dest[2]-dest[0])/(dest[3]-dest[1])
            area=crop(frame,(x0+x1)/(2*frame.width),(y0+y1)/(2*frame.height),
                      (y1-y0)/frame.height,aspect)
            tile=panel(gray,area,(dest[2]-dest[0],dest[3]-dest[1])).convert('RGB')
            if j<3: tile=Image.blend(tile,Image.new('RGB',tile.size,WHITE),.43-j*.15)
            im.paste(tile,dest[:2])
            ImageDraw.Draw(im).rectangle(dest,outline=LIME,width=7)
        else:
            im.paste(still,(l,t))
            if j<15: ImageDraw.Draw(im).rectangle(target,outline=LIME,width=16-j)
        yield im

def score():
    sr=48000
    end=len(GAMES)*2.4+.4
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
        at=2.4*i if i<len(GAMES) else end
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
    t=time(.36)
    add(end-.4,wave(55*t+2*(1-np.exp(-50*t)))*np.exp(-10*t)+.2*noise(t,3200)*np.exp(-12*t))
    mix[-12000:]*=np.linspace(1,0,12000)[:,None]
    wavfile.write(OUT/'score.wav',sr,np.tanh(mix*.88).astype('float32'))


def encode(job):
    w,h,i,fn=job
    path=OUT/f'{w}-{i}-{fn.__name__}.mp4'
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','30','-i','-',
         '-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-threads','3','-crf','15',path]
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        for frame in fn(i,w,h):
            p.stdin.write(frame.tobytes())
        p.stdin.close()
        if p.wait():
            raise RuntimeError(path)
    return path

def build():
    score()
    n=len(GAMES)
    with ProcessPoolExecutor(6) as pool:
        jobs=[(w,h,i) for w,h in [(1080,1920),(1920,1080)] for i in range(n)]
        play=list(pool.map(encode,[(*job,segment) for job in jobs]))
        holds=list(pool.map(encode,[(*job,reveal) for job in jobs]))
        logos=list(pool.map(encode,[(w,h,n,segment) for w,h in [(1080,1920),(1920,1080)]]))
    parts=[]
    for k in range(2):
        for i in range(k*n,(k+1)*n):
            parts.extend([play[i],holds[i]])
        parts.append(logos[k])
    n=2*n+1
    for name,clips in [('hype_9x16',parts[:n]),('hype',parts[n:])]:
        manifest=OUT/'clips.txt'
        manifest.write_text(''.join(f"file '{p.name}'\n" for p in clips))
        # AAC encoding reduces integrated loudness by 0.2 LU on this mix.
        sp.run(['ffmpeg','-loglevel','error','-y','-f','concat','-i',manifest,'-i',OUT/'score.wav',
                '-c:v','copy','-af','loudnorm=I=-13.8:TP=-2:LRA=7','-ar','48000','-c:a','aac','-b:a','192k',
                '-movflags','+faststart',OUT/(name+'.mp4')],check=True)
    small=OUT/'hype_discord.mp4'
    rate=min(3400,int(59000/(2.4*len(GAMES)+2.4))-210)
    sp.run(['ffmpeg','-y','-loglevel','error','-i',OUT/'hype.mp4','-vf','scale=1280:720:flags=lanczos',
            '-c:v','libx264','-b:v',f'{rate}k','-maxrate',f'{rate}k','-bufsize','1700k','-c:a','copy',
            '-movflags','+faststart',small],check=True)
    if small.stat().st_size>=8000000:
        raise ValueError('Discord cap exceeded')
    for p in parts:
        p.unlink()
    manifest.unlink()
    for w,h,i in jobs:
        for suffix in ['-gray.png','-color.png','-source.png','.npy']:
            (OUT/f'{w}-{i}{suffix}').unlink()

if __name__=='__main__':
    build()
