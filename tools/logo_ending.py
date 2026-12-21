"""Render the three-second Lorebound logo ending. Run from this worktree."""
import argparse
import io
import json
import subprocess as sp
from math import sin, cos, pi, exp

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import signal
from scipy.io import wavfile
import intro as ident
from intro import ease, glow, paste, pulse, out

RATE = 48000
WAV = out / 'ending_mix.wav'


def seal_mix():
    rng = np.random.default_rng(17)
    t = np.arange(3 * RATE) / RATE
    u = np.maximum(t - 1, 0)

    def noise(lo, hi):
        sos = signal.butter(2, [lo, hi], 'bandpass', fs=RATE, output='sos')
        x = signal.sosfilt(sos, rng.normal(size=t.size))
        return x / x.std()

    sinwave = np.sin(2*pi*.73*t)

    def fire():
        bed = .055 * noise(46, 168) + .025 * noise(250, 940) * (1 + .3*sinwave)
        bed += .012 * noise(650, 4000) * (1 + .35*np.sin(19*t))
        for _ in range(195):
            i = rng.integers(t.size)
            v = t[:min(4800, t.size-i)]
            pop = rng.uniform(.018, .16) * np.exp(-v*rng.uniform(60, 540))
            bed[i:i+len(v)] += pop * rng.normal(size=len(v))
        return bed

    # Pitch drops as the wood takes the load. Short, inharmonic iron modes.
    hit = 1.3*np.sin(2*pi*(79*u + 1.18*(1-np.exp(-58*u)))) * np.exp(-8*u)
    for hz, amp, decay in [(217,.51,12), (351,.34,19), (587,.28,6),
                           (914,.17,9), (1447,.11,14), (2153,.07,28)]:
        hit += amp*np.sin(2*pi*hz*u)*np.exp(-decay*u)
    hit += .48*noise(320, 3100)*np.exp(-77*u) + .20*noise(100, 520)*np.exp(-6*u)
    center = .76*fire() + .84*hit*(1-np.exp(-4500*u))
    x = np.column_stack([center + .33*fire() for _ in range(2)])
    x = np.tanh(2.35*x) * np.sin(np.clip((3-t)*2, 0, 1)*pi/2)[:, None]**2
    return x


T = np.arange(3 * RATE) / RATE
TAU = 2*pi


def rise(t, duration):
    return np.sin(.5*pi*np.clip(t/duration, 0, 1))**2


def pitch(midi):
    return 440 * 2**((midi-69)/12)


def band(x, lo, hi):
    return signal.sosfilt(signal.butter(3, [lo,hi], 'bandpass', fs=RATE, output='sos'), x)


def pan(x, position):
    angle = (position+1)*pi/4
    return x[:,None]*np.array([cos(angle), sin(angle)])


def space(x, decay, wet):
    # Independent diffuse reflections, with a short gap for articulation.
    rng = np.random.default_rng(301)
    mono = x.mean(axis=1)
    for channel in x.T:
        ir = rng.normal(size=len(T))*rise(T-.025,.055)*np.exp(-T*decay)
        tail = signal.fftconvolve(mono, band(ir,140,5900))[:len(T)]
        channel += wet*mono.std()*tail/tail.std()
    return x


def fireworks():
    rng = np.random.default_rng(819)

    def air(lo, hi, n=len(T)):
        v = band(rng.normal(size=n), lo, hi)
        return v/v.std()

    q = np.clip((T-.30)/.66,0,1)
    phase = TAU*np.cumsum(570+970*q**1.5+12*np.sin(41*T)+5*air(3,16))/RATE
    flute = .17*np.sin(phase)+.038*np.sin(2*phase)+.075*air(980,3600)
    x = pan(flute*rise(q,.44)*rise(1-q,.26),-.17)
    u = np.maximum(T-1,0)
    cloud = .39*air(75,178)+.29*air(185,460)+.11*air(420,910)
    cloud += .38*np.sin(TAU*(89*u+1-np.exp(-31*u)))
    bloom = cloud*rise(u,.023)*np.exp(-7.5*u)
    x += pan(bloom,0)
    for delay, side, level in [(.139,-.58,.24),(.227,.68,.16),(.382,-.3,.08)]:
        x += pan(np.interp(T-delay,T,bloom)*level,side)
    for i, key in enumerate([55,62,71,76]):
        x += pan(.115*np.sin(TAU*pitch(key)*u)*rise(u,.24)*np.exp(-1.25*u),.32*(-1)**i)
    # A dense spray breaking into individual, pitched flecks.
    for _ in range(235):
        age = 1.59*rng.random()**1.9
        start = round((1.044+age)*RATE)
        v = T[:7200]
        f = rng.uniform(2200,7900)
        grain = air(f*.67,f*1.33,len(v))+.58*np.sin(TAU*f*v)
        grain *= rise(v,.002)*np.exp(-v*rng.uniform(56,280))
        x[start:start+len(v)] += pan(grain*rng.uniform(.046,.19)*exp(-.69*age),rng.uniform(-1,1))
    return space(x,4,.22)


def dreamy():
    rng = np.random.default_rng(71)
    x = np.zeros((len(T),2))
    # D major ninth with a high, floating sixth.
    for i, key in enumerate([57,64,50,61,66,71,76]):
        t = T-(.12 if i<2 else 1)
        env = rise(t,.75 if i<2 else .29)*np.exp(-.64*np.maximum(t-.55,0))
        for side in (-1,1):
            phase = TAU*pitch(key)*T + side*.52*np.sin(4*T+i)+rng.uniform(0,TAU)
            tone = np.sin(phase)+.24*np.sin(2*phase)+.16*np.sin(3*phase)*np.sin(3*T+i)
            x += pan(.11*tone*env,side*.63)
    for at,key,level,side in [(.26,69,.38,-.42),(.52,76,.29,.35),(.76,81,.21,-.18),
                              (1,74,.55,0),(1.08,81,.32,.46),(1.22,88,.19,-.55),
                              (1.59,85,.16,.3),(1.97,81,.12,-.36)]:
        t = np.maximum(T-at,0)
        for ratio,amp in [(1,1),(2,.36),(3,.14),(4.008,.08)]:
            note = np.sin(TAU*pitch(key)*ratio*t)*np.exp(-2.2*ratio*t)
            x += pan(level*amp*note*rise(t,.012),side)
    # Breath and a high octave halo swell behind the plucks.
    halo = rise(T-1,.46)*np.exp(-1.1*np.maximum(T-1.46,0))
    for side in (-1,1):
        breath = band(rng.normal(size=len(T)),2600,7900)
        shimmer = sum(np.sin(TAU*pitch(k)*T+.65*np.sin(k+T*side*6)) for k in (93,100,105))
        x += pan((.023*breath+.016*shimmer)*halo,side*.8)
    return space(x,1.86,.74)


def inspiring():
    rng = np.random.default_rng(12)
    x = np.zeros((len(T),2))
    # C to F. Build individual desks from band-limited harmonic tables.
    grid = np.arange(2048)*TAU/2048
    for at, keys in [(.05,[36,48,55,60,64,67]), (1,[41,48,53,57,65,69])]:
        t = np.maximum(T-at,0)
        env = (.66*rise(t,.97)**.6*rise(1.025-T,.044) if at<1 else
               rise(t,.015)*(.96+.04*rise(t,.37))*np.exp(-1.27*np.maximum(t-.51,0)))
        for i,key in enumerate(keys):
            f = pitch(key)
            for choir in (False,True):
                table = np.zeros_like(grid)
                for n in range(1, int(8500/f)):
                    hz = n*f
                    if choir:
                        colour = .19+sum(a*pulse(hz-c,w) for c,w,a in
                                         [(780,144,3),(1190,170,2),(2750,315,1.2)])
                    else:
                        colour = (.48+.65*pulse(hz-510,350)+.52*pulse(hz-2450,1100))
                    table += colour*n**(-1.24 if choir else -1)*np.sin(n*grid+rng.uniform(0,TAU))
                table /= table.std()
                for j in range(5):
                    cents = (j-2)*3+rng.uniform(-1,1)
                    cents += rng.uniform(5,13)*np.sin(TAU*rng.uniform(4.5,6)*T+rng.uniform(0,TAU))
                    phase = np.cumsum(f*2**(cents/1200))/RATE+rng.random()
                    voice = np.interp(phase%1*TAU,np.r_[grid,TAU],np.r_[table,table[0]])
                    voice *= 1+.13*np.sin(rng.uniform(4,9)*T+j)
                    side = np.clip((i-2.5)*.13+(j-2)*.26,-1,1)
                    x += pan(voice*env*(.78 if choir else 1),side)
    return space(x,3.1,.49)


def mix(sound='seal'):
    if sound == 'seal':
        return master(seal_mix(), WAV, seal=True)
    x = {'fireworks':fireworks,'dreamy':dreamy,'inspiring':inspiring}[sound]()
    x = signal.sosfilt(signal.butter(2,35,'highpass',fs=RATE,output='sos'),x,axis=0)
    x = np.tanh(.25*x/x.std())
    fade = rise(3-T,.8)[:,None]
    # Correct residual bias inside the music, preserving silent lead-ins.
    weight = rise(T-.35,.5)[:,None]
    x -= weight*(fade*x).sum(axis=0)/(fade*weight).sum()
    return master(x*fade, out/f'ending_{sound}.wav')


def master(x, dest, seal=False):
    # Measure first, then apply one fixed gain to preserve transient timing.
    log = sp.run(['ffmpeg','-f','f32le','-ar',str(RATE),'-ac','2','-i','-',
                  '-af','loudnorm=print_format=json','-f','null','-'],
                 input=x.astype('<f4').tobytes(), stderr=sp.PIPE, check=True).stderr
    stats = json.loads(log[log.rindex(b'{'):log.rindex(b'}')+1])
    gain = min((-14 if seal else -14.5)-float(stats['input_i']), (-2 if seal else -2.6)-float(stats['input_tp']))
    print(f"Master gain {gain:+.2f} dB", flush=True)
    wavfile.write(dest, RATE, (x*10**(gain/20)).astype('float32'))
    return dest


def seal(vertical):
    # Draw at double resolution so spacing stays fixed throughout the push.
    im = Image.new('RGBA', (1640, 1440))
    draw = ImageDraw.Draw(im)
    ink = (248,234,207,255)
    k = 2*ident.K
    for layer in (ident.gate, ident.spire):
        mask = layer.resize((round(128*k), round(160*k)), Image.Resampling.LANCZOS)
        paste(im, mask, 820, 600-12*k, ink)
    size = round(48*k)
    paste(im, ident.star.resize((size,size), Image.Resampling.LANCZOS),
          820, 600, (255,224,151,255))
    dy = 48 if vertical else 0
    for word, fs, base, space in [('LOREBOUND',100,219,23), ('GAMES',40,301,16)]:
        font = ImageFont.truetype(io.BytesIO(ident.font), fs*2)
        widths = [font.getlength(c)+2*space for c in word]
        left = 820-sum(widths)/2+space
        for c, width in zip(word, widths):
            draw.text((left,600+2*(base+dy)), c, font=font, anchor='ls', fill=ink)
            left += width
    y = 600+2*(287+dy)
    for s in (-1,1):
        a = 820+s*240
        draw.polygon([(a,y-3),(a+s*290,y),(a,y+3)], (255,213,141,210))
    return im


def fireworks_sky(im, t):
    if t <= .35 or t >= 2.87:
        return
    x,y = ident.X,ident.Y
    tall = im.width < im.height
    top = y-(277 if tall else 107)
    main = x-(126 if tall else 225)
    draw = ImageDraw.Draw(im,'RGBA')
    if t < 1:
        def path(q):
            return main-167*(1-q)+28*sin(pi*q), top+690*(1-q)**1.3

        q = (t-.35)/.65
        for i in range(39):
            p = q-i*.007
            if p <= 0:
                break
            a,b = path(p)
            jitter = sin(i*71)*i*.12
            draw.line((a+jitter,b,a+jitter+1,b+5), (255,178,68,int(240*(1-i/39)*ease(p*6))),2)
        a,b = path(q)
        glow(im,a,b,29,.76*ease(q*6))
        draw.ellipse((a-3,b-3,a+3,b+3),(255,239,174,int(255*ease(q*6))))
        return

    rng = np.random.default_rng(921)
    shells = [(1,main,top,278,1),
              (1.21,x+(293 if tall else 442),top+25,165,.72),
              (1.47,x-(345 if tall else 542),top+81,114,.54)]
    for at,cx,cy,r,power in shells:
        age = t-at
        if age < 0:
            break
        glow(im,cx,cy,112,power*.83*pulse(age,.14))
        for j in range(round(92*power)):
            angle = j*2.4+rng.uniform(-.06,.06)
            reach = r*rng.uniform(.42,1.08)
            life = rng.uniform(.66,1.38)
            intensity = power*(1-ease((age/life-.42)/.58))*(.81+.19*sin(32*age+j))
            if intensity <= 0:
                continue
            # Drag slows radial motion as gravity bends the trails.
            dx,dy = cos(angle)*reach,sin(angle)*reach
            for k in range(10):
                v = max(0,age-k*.013)
                d = 1-exp(-3.6*v)
                a,b = cx+dx*d,cy+dy*d+104*v*v
                alpha = intensity*(1-ease((b-y-45)/65))*(1-k/10)**2
                if k:
                    draw.line((last_x,last_y,a,b),(255,177,63,int(202*alpha)),2)
                else:
                    draw.ellipse((a-1.6,b-1.6,a+1.6,b+1.6),(255,230,142,int(255*alpha)))
                last_x,last_y = a,b


def frame(t, logo, sparks=False):
    w,h = ident.sky.size
    x,y = ident.X, ident.Y
    u = t-1
    z = .014*(1-ease(u/2))
    im = ident.sky.resize((w,h), Image.Resampling.BILINEAR,
                          box=(w*z,h*z,w*(1-z),h*(1-z)))
    draw = ImageDraw.Draw(im,'RGBA')
    for a,b,c,d in ident.points:
        px,py = a*w,b*(h-.255*w)
        r = .6+c
        alpha = (75+60*sin(3*t+d*40))*(1-.9*pulse(py-y-105,310)*pulse(px-x,390))
        draw.ellipse((px-r,py-r,px+r,py+r), (226,237,255,int(alpha)))
        if c < .45:
            px = x+(a-.5)*1250+16*sin(2*t+d*35)
            py = y+660-b*830-t*(40+c*110)
            power = ease((t-.35)/.6)*(.55+.4*sin(5*t+d*24))
            draw.line((px,py,px+1,py+3+c*6), (255,171,83,int(205*power)), 2)
    if sparks:
        fireworks_sky(im,t)
    if u < 0:
        q = ease((t-.4)/.6)
        glow(im,x,y,35+105*q,.38*q)
        glow(im,x,y,24,.7*q*q)
        return im

    dy_margin = 48 if w<h else 0
    flash = pulse(u,.084)
    glow(im,x,y,560,.30*flash)
    glow(im,x,y,145+100*flash,.32+.06*sin(5*u)+.26*flash)
    for a,b,c,d in ident.points:
        age = 1-exp(-5*u)
        r = 105+90*d+(70+295*b)*age
        dx,dy = cos(a*2*pi),sin(a*2*pi)
        px,py = x+dx*r,y+dy*r-60*u
        length = (5+30*d)*(1-age)
        clear = 1-ease((py-y-115-dy_margin)/42)
        alpha = int(245*clear*(1-ease(u/(.27+.59*c))))
        if alpha:
            draw.line((px,py,px-dx*length,py-dy*length),(255,196,105,alpha),1+int(3*c))
    scale = 1+.031*ease(u/2)+.018*pulse(u,.08)
    m = logo.resize((2*round(410*scale),2*round(360*scale)), Image.Resampling.LANCZOS)
    im.paste(m,(round(x)-m.width//2,round(y)-round(300*scale)),m)
    return im


def render(w,h,sound,wav):
    tag = '9x16' if w<h else '16x9'
    logo = None
    prefix = '' if sound == 'seal' else sound + '_'
    for fps in (30,24):
        src = out / f'ending_{tag}_{fps}.mp4'
        dest = out / f'ending_{prefix}{tag}_{fps}.mp4'
        print(dest, flush=True)
        if sound in ('dreamy','inspiring') and src.exists():
            sp.run(['ffmpeg','-loglevel','error','-y','-i',src,'-i',wav,
                    '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac',
                    '-b:a','192k','-movflags','+faststart',dest],check=True)
            continue
        if logo is None:
            ident.setup(w,h)
            logo = seal(w<h)
        inputs = ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                  '-s',f'{w}x{h}','-r',str(fps),'-i','-','-i',wav]
        args = '''-c:v libx264 -threads 8 -preset fast -profile:v high
            -pix_fmt yuv420p -b:v 7M -maxrate 7M -bufsize 7M -x264-params nal-hrd=cbr
            -c:a aac -b:a 192k -movflags +faststart'''.split()
        with sp.Popen([*inputs,*args,dest],stdin=sp.PIPE) as proc:
            for i in range(3*fps):
                proc.stdin.write(frame(i/fps,logo,sound=="fireworks").tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError(dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sound',choices=('seal','fireworks','dreamy','inspiring'),default='inspiring')
    sound = parser.parse_args().sound
    wav = mix(sound)
    render(1080,1920,sound,wav)
    render(1920,1080,sound,wav)
