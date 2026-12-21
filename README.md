# lorebound-site

The Lorebound Games website, served by GitHub Pages at https://loreboundgames.win.
One static page: edit `index.html` (images are embedded as data URIs).

## Studio intro

Run `python3 tools/intro.py` on Linux to rebuild the five-second ident. The ignored
`studio-intro/` folder receives `intro.mp4`, `intro_9x16.mp4`, `intro_discord.mp4`
and the full-size landscape still `intro_logo_end.png`, plus a working WAV.
Requires FFmpeg with libx264 and AAC, Git, NumPy, SciPy, Pillow and CairoSVG.
Keep `~/sorcmerc` alongside this checkout for the studio vista and founding sting.
The script reads Alegreya Sans Medium from that repo's local
`origin/lorebound-intro` ref without switching branches.

## Logo ending

`python3 tools/logo_ending.py` renders the three-second ending with its campfire
and seal-hit sound into `studio-intro/` (9:16 and 16:9, 24 and 30 fps). It uses
`tools/intro.py`, so the same requirements apply. The logo lands at 1.000 s.

`python3 tools/append_ending.py OUTDIR CLIP.mp4 ...` joins it to finished 1080x1920
clips as new `*_logo.mp4` files, keeping each clip's frame rate and channel count.

Both take `--sound fireworks|dreamy|inspiring` for the other sounds; without it they
use the first version, a campfire and seal hit. Render the plain version first:
dreamy and inspiring reuse its picture.
