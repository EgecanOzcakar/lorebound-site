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
