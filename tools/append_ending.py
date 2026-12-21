"""Append the logo ending (tools/logo_ending.py) to finished 9:16 clips, as new files.

usage: append_ending.py [--sound NAME] [--max-cut SECONDS] OUTDIR CLIP.mp4 [CLIP.mp4 ...]
NAME is inspiring (default), dreamy, fireworks or seal.
--max-cut limits how much of a silent end card is cut (0.8 by default); lower it to keep a short card readable.
"""
from pathlib import Path
import argparse, json, subprocess as sp
import numpy as np

END = Path(__file__).resolve().parents[1] / 'studio-intro'
X = 1 / 3        # crossfade, a whole number of frames at 24 and 30 fps
LENGTH = 3.0     # the ending
# One channel measures 3 dB below the same sound in two, so the ending is lifted to sit level with a mono clip.
# The limiter leaves room for AAC overshoot; it only touches the hit.
LAYOUT = {1: 'pan=mono|c0=.5*c0+.5*c1,volume=3dB', 2: 'aformat=channel_layouts=stereo'}
LIMIT = 'alimiter=limit=0.68:level=0:attack=2:release=60:latency=1'
UNTAG = ',setparams=range=unknown:colorspace=unknown:color_primaries=unknown:color_trc=unknown'
TAG = ',setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709'

def probe(f):
    d = json.loads(sp.check_output(['ffprobe', '-v', 'error', '-count_packets', '-show_streams', '-of', 'json', f]))
    v = next(s for s in d['streams'] if s['codec_type'] == 'video')
    a = next(s for s in d['streams'] if s['codec_type'] == 'audio')
    assert (v['width'], v['height']) == (1080, 1920), f'{f}: not 1080x1920'
    assert v['r_frame_rate'] in ('24/1', '30/1'), f"{f}: {v['r_frame_rate']} fps"
    fps = int(v['r_frame_rate'].split('/')[0])
    return fps, int(v['nb_read_packets']), a['channels']

def silent_tail(f):
    """Seconds of near silence at the end; a clip that ends silent joins earlier, so no dead gap."""
    x = np.frombuffer(sp.check_output(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '48000', '-f', 'f32le', '-']), 'f4')
    b = x[:len(x) // 2400 * 2400].reshape(-1, 2400)
    loud = np.nonzero(np.sqrt((b ** 2).mean(1)) > 10 ** (-30 / 20))[0]
    return (len(b) - 1 - loud[-1]) / 20

def append(f, out, sound, max_cut):
    end = '' if sound == 'seal' else sound + '_'     # the seal version has no name in its files
    fps, frames, ch = probe(f)
    cut = round(min(max_cut, max(0, silent_tail(f) - X)) * fps)
    dur = (frames - cut) / fps
    at = dur - X
    total = at + LENGTH
    # The ending is untagged, which players show as bt709 limited range. A clip tagged otherwise is converted to that.
    space = sp.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=color_space', '-of', 'csv=p=0', f], text=True).strip()
    tagged = space not in ('', 'unknown', 'bt709')
    colour = 'scale=out_color_matrix=bt709:out_range=tv,' if tagged else ''
    tags = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv'] if tagged else []
    fc = (f'[0:v]trim=end_frame={frames - cut},setpts=PTS-STARTPTS,settb=1/{fps},fps={fps},{colour}format=yuv420p,setsar=1{UNTAG if tagged else ""}[a];'
          f'[1:v]settb=1/{fps},fps={fps},format=yuv420p,setsar=1[b];'
          f'[a][b]xfade=transition=fade:duration={X:.6f}:offset={at:.6f}{TAG if tagged else ""}[v];'
          # The clips already fade their own music out, so only a cut clip and the fire are faded here.
          f'[0:a]atrim=end={dur:.6f},afade=t=out:st={dur - .05:.6f}:d=0.05,apad=whole_dur={total:.6f}[m];'
          f'[2:a]{LAYOUT[ch]},{LIMIT},afade=t=in:d={X:.6f},adelay={round(at * 48000)}S:all=1[e];'
          f'[m][e]amix=inputs=2:duration=first:normalize=0,atrim=end={total:.6f}[o]')
    assert not out.exists(), f'{out} exists'
    sp.run(['ffmpeg', '-v', 'error', '-n', '-i', f, '-i', END / f'ending_{end}9x16_{fps}.mp4', '-i', END / f'ending_{end[:-1] or "mix"}.wav',
            '-filter_complex', fc, '-map', '[v]', '-map', '[o]', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow',
            '-crf', '16', '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
            '-ac', str(ch), *tags, '-movflags', '+faststart', out], check=True)
    got = probe(out)
    assert got == (fps, round(total * fps), ch), f'{out}: {got}'
    print(f'{out.name}: {total:.2f}s, {fps} fps, {ch} ch, join {at:.2f}s, logo {at + 1:.2f}s, cut {cut / fps:.2f}s of silent end card')

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument('--sound', choices=('inspiring', 'dreamy', 'fireworks', 'seal'), default='inspiring')
    cli.add_argument('--max-cut', type=float, default=.8)
    cli.add_argument('outdir', type=Path)
    cli.add_argument('clips', type=Path, nargs='+')
    a = cli.parse_args()
    a.outdir.mkdir(parents=True, exist_ok=True)
    for f in a.clips:
        append(f, a.outdir / f'{f.stem}_logo_{a.sound}.mp4', a.sound, a.max_cut)
