"""Render the three-second Lorebound end seal. Run from this worktree."""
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


def mix():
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
    # Measure first, then apply one fixed gain to preserve transient timing.
    log = sp.run(['ffmpeg','-f','f32le','-ar',str(RATE),'-ac','2','-i','-',
                  '-af','loudnorm=print_format=json','-f','null','-'],
                 input=x.astype('<f4').tobytes(), stderr=sp.PIPE, check=True).stderr
    stats = json.loads(log[log.rindex(b'{'):log.rindex(b'}')+1])
    gain = min(-14-float(stats['input_i']), -2-float(stats['input_tp']))
    print(f"Master gain {gain:+.2f} dB", flush=True)
    wavfile.write(WAV, RATE, (x*10**(gain/20)).astype('float32'))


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


def frame(t, logo):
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


def render(w,h):
    ident.setup(w,h)
    tag = '9x16' if w<h else '16x9'
    logo = seal(w<h)
    for fps in (30,24):
        dest = out / f'ending_{tag}_{fps}.mp4'
        print(dest, flush=True)
        args = f'''ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s {w}x{h}
            -r {fps} -i - -i {WAV} -c:v libx264 -threads 8 -preset fast -profile:v high
            -pix_fmt yuv420p -b:v 7M -maxrate 7M -bufsize 7M -x264-params nal-hrd=cbr
            -c:a aac -b:a 192k -movflags +faststart'''.split()
        with sp.Popen([*args,dest],stdin=sp.PIPE) as proc:
            for i in range(3*fps):
                proc.stdin.write(frame(i/fps,logo).tobytes())
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError(dest)


if __name__ == '__main__':
    mix()
    render(1080,1920)
    render(1920,1080)
