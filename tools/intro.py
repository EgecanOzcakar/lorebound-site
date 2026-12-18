"""Render the studio ident offline on Linux."""
from pathlib import Path
import subprocess as sp, io, multiprocessing as mp
import numpy as np
from math import sin, pi, exp
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import cairosvg
from scipy.io import wavfile
from scipy import signal

root=Path(__file__).resolve().parents[1]
out=root/'studio-intro'
out.mkdir(exist_ok=True)
game=Path.home()/'sorcmerc'
font=sp.check_output(['git','-C',game,'show','origin/lorebound-intro:AlegreyaSans-Medium.ttf'])
vista=Image.open(game/'assets/generated/studio-vista.png').convert('RGB')
svg=(root/'img/lorebound-mark.svg').read_text()
def layer(a,b):
    s=svg[:svg.index('<g ')]+svg[svg.index(a):svg.index(b)]+'</svg>'
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(),scale=5))).getchannel('A')
gate=layer('<g ','<path d="M 64 4')
spire=layer('<path d="M 64 4','<path d="M 64 68')
star=layer('<path d="M 64 68','</svg>').crop((200,340,440,580))
def ease(x):
    x=min(1,max(0,x))
    return x*x*(3-2*x)
def pulse(t,d):
    return exp(-(t/d)**2)
def mix():
    r=48000
    t=np.arange(r*5)/r
    rate,x=wavfile.read(game/'assets/audio/sfx/music_founding.wav')
    x=signal.resample_poly(x.astype(float)/32768,r,rate)[44000:44000+len(t)]
    x*=.78*np.minimum(1,t[:,None]*1.6)*np.clip((5-t[:,None])/1.35,0,1)**2
    u=np.maximum(t-1.6,0)
    for f,v in [(55,.16),(110,.08),(880,.045),(1320,.03)]:
        x+=(v*np.sin(2*pi*f*u)*np.exp(-u*2)*(1-np.exp(-u*100)))[:,None]
    # A little air follows the traveller's spark, then two struck notes.
    rng=np.random.default_rng(5)
    for side in range(2):
        air=signal.sosfilt(signal.butter(2,[350,4100],fs=r,btype='bandpass',output='sos'),rng.normal(size=len(t)))
        x[:,side]+=.029*air*np.exp(-((t-1.32)/.32)**2)
        for onset,hz,level in [(1.6,880,.105),(2.68,1320,.048)]:
            for delay,gain in [(0,1),(.145+.04*side,.26),(.33-.06*side,.15)]:
                v=np.maximum(0,t-onset-delay)
                for partial,decay in [(1,2.6),(2.01,5),(3.99,9)]:
                    x[:,side]+=level*gain/partial*np.sin(2*pi*hz*partial*v)*np.exp(-decay*v)*(1-np.exp(-v*300))
    wavfile.write(out/'mix.wav',r,(.84*np.tanh(1.63*x)).astype('float32'))

def setup(w,h):
    global W,H,S,X,Y,K,sky,points
    W,H=w,h
    S=min(w,h)/1080
    X=w/2
    Y=(297 if w>h else 720)*S
    K=(1.68 if w>h else 2.15)*S
    bh=round(w*9/16)
    horizon=round(230*S) if w>h else h-bh
    sky=Image.new('RGB',(w,h))
    sky.paste(vista.resize((w,bh),Image.Resampling.LANCZOS),(0,horizon))
    y,x=np.ogrid[:h,:w]
    upper=np.array(vista.crop((0,0,1280,45)).filter(ImageFilter.GaussianBlur(5)).resize((w,horizon+bh//16)),float)
    upper=upper*(.42+.58*np.linspace(0,1,len(upper))[:,None,None])
    # Feather the extended sky into the painted clouds.
    blend=np.clip((np.arange(len(upper))-horizon)/(bh/16),0,1)[:,None,None]
    upper=upper*(1-blend)+np.asarray(sky)[:len(upper)]*blend
    upper+=np.random.default_rng(9).normal(0,1.3,blend.shape[:1]+(w,1))
    sky.paste(Image.fromarray(np.clip(upper,0,255).astype('uint8')))
    shade=1-.27*((x-X)/X)**2-.14*np.exp(-((y-Y)/(380*S))**2)
    sky=ImageChops.multiply(sky,Image.fromarray((shade*255).astype('uint8')).convert('RGB'))
    points=np.random.default_rng(22).random((145,4))
def paste(im,mask,x,y,color,alpha=1):
    if alpha<1: mask=mask.point(lambda v:v*alpha)
    im.paste(color,(round(x-mask.width/2),round(y-mask.height/2),round(x-mask.width/2)+mask.width,round(y-mask.height/2)+mask.height),mask)
def glow(im,x,y,r,p):
    if p<.005:return
    a=np.linspace(-1,1,151)**2
    m=Image.fromarray((255*np.exp(-5*(a+a[:,None]))).astype('uint8')).resize((max(2,int(r*2)),)*2)
    paste(im,m,x,y,(255,187,89),min(1,p))
def flight(t):
    q=ease((t-.36)/1.24)
    z=.028*(1-t/5)**2
    ground=230*S if W>H else H-W*9/16
    return (X-.22*W*(1-q)/(1-2*z)+S*265*sin(pi*q)**2,
            Y+(H/2+(ground+.34*W-H/2)/(1-2*z)-Y)*(1-q)-S*205*sin(pi*q))
def frame(i):
    t=i/30
    z=.028*(1-t/5)**2
    im=sky.resize((W,H),Image.Resampling.BILINEAR,box=(W*z,H*z,W*(1-z),H*(1-z)))
    draw=ImageDraw.Draw(im,'RGBA')
    for a,b,c,d in points:
        x,y=a*W,b*(H-.255*W)
        r=S*(.6+c)
        draw.ellipse((x-r,y-r,x+r,y+r),fill=(226,237,255,int((75+60*sin(3*t+d*40))*(1-.86*ease(t-1.5)*pulse((y-Y)/S-105,310)*pulse((x-X)/S,390)))))
    ink=(248,234,207)
    for mask,start,dur in [(gate,1.55,1.02),(spire,2.43,.41)]:
        q=ease((t-start)/dur)
        if not q:continue
        m=mask.resize((round(128*K),round(160*K)),Image.Resampling.LANCZOS)
        top=round(((150-122*q) if mask is gate else (51-48*q))*K)
        if mask is gate and q<1:
            for sign in [-1,1]:
                glow(im,X+sign*K*(41-34*max(0,(q-.48)/.52)**2.45),Y-92*K+top,74*S,.58*sin(pi*q))
        if mask is spire:
            glow(im,X,Y-92*K+top,85*S,.65*sin(pi*q))
        if q<1:ImageDraw.Draw(m).rectangle((0,0,m.width,top),fill=0)
        paste(im,m,X,Y-12*K,ink)
    x,y=flight(t)
    p=pulse(t-1.6,.18)
    if .36<t<2.1:
        prev=flight(t-.42)
        for j in range(1,91):
            k=j/90
            pos=flight(t-.42*(1-k))
            draw.line([prev,pos],fill=(255,210,128,int(210*k*(1-ease((t-1.45)/.36)))),width=max(1,round(7*k*S)))
            prev=pos
        for a,b,c,d in points:
            age=t-(.38+a*1.12)
            if 0<age<.56:
                u,v=flight(t-age)
                u+=S*age*(b-.5)*165
                v+=S*age*(c-.35)*185
                r=S*(1+d*1.6)
                draw.ellipse((u-r,v-r,u+r,v+r),fill=(255,213,141,round(230*(1-age/.56))))
    glow(im,x,y,S*(118+200*p),.33+.21*p)
    if p>.003:
        for j in range(1,16):
            dx=S*j*19*p
            dy=S*4*p
            draw.polygon([(x-dx,y),(x,y-dy),(x+dx,y),(x,y+dy)],fill=(255,239,191,int(33*p)))
    size=round(48*K*(.39+.61*ease((t-1.21)/.39)+.32*p))
    m=star.resize((size,size),Image.Resampling.LANCZOS).rotate(180*ease((t-.45)/1.15),Image.Resampling.BICUBIC,expand=True)
    paste(im,m,x,y,(255,224,151))
    offset=48 if W<H else 0
    progress=ease((t-2.94)/.82)
    if progress:
        for side in [-1,1]:
            u=X+side*120*S
            v=Y+(287+offset)*S
            draw.polygon([(u,v-1.6*S),(u+side*145*progress*S,v),(u,v+1.6*S)],fill=(255,213,141,round(210*progress)))
    for word,fs,base,space,start in [('LOREBOUND',100,541,23,2.25),('GAMES',40,623,16,2.83)]:
        q=ease((t-start)/.82)
        if not q:continue
        f=ImageFont.truetype(io.BytesIO(font),round(fs*S))
        widths=[f.getlength(c)+(space+17*(1-q))*S for c in word]
        left=X-(sum(widths)-(space+17*(1-q))*S)/2
        for c,d in zip(word,widths):
            draw.text((left,Y+(base+offset-322+16*(1-q))*S),c,font=f,anchor='ls',fill=(*ink,round(255*q)))
            left+=d
    if t<.55:im=Image.blend(Image.new('RGB',im.size),im,ease(t/.55))
    return im.tobytes()
def render(w,h,name):
    setup(w,h)
    with mp.get_context('fork').Pool(8) as pool:
        proc=sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r','30','-i','-','-i',out/'mix.wav','-c:v','libx264','-threads','8','-preset','fast','-crf','22' if w==1280 else '16','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart',out/name],stdin=sp.PIPE)
        for data in pool.imap(frame,range(150)):proc.stdin.write(data)
        proc.stdin.close()
        if proc.wait(): raise RuntimeError(name)
if __name__=='__main__':
    mix()
    render(1920,1080,'intro.mp4')
    Image.frombytes('RGB',(W,H),frame(149)).save(out/'intro_logo_end.png')
    render(1080,1920,'intro_9x16.mp4')
    render(1280,720,'intro_discord.mp4')
