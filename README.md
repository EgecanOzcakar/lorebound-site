# lorebound-site

The Lorebound Games website, served by GitHub Pages at https://loreboundgames.win.
One static page: edit `index.html` (images are embedded as data URIs).

## Studio hype trailer

Run `python3 tools/hype.py` with FFmpeg (libx264 and AAC), Pillow, CairoSVG,
NumPy and SciPy. The script reads the full-size local recordings listed in
`GAMES` relative to your home directory and the site’s SVG mark. It creates
the score and three 30 fps videos in the ignored `studio-hype/` directory.
Use `hype_9x16.mp4` for vertical, `hype.mp4` for widescreen and
`hype_discord.mp4` for the smaller 720p share.

For a fresh Horde capture, run the following from `~/trailpartyops` on
`claude/horde-short-clip`. The temporary launcher forces silent playback.

```bash
(
  bin=$(mktemp -d)
  trap 'rm -f "$bin/godot" && rmdir "$bin"' EXIT
  printf '#!/bin/sh\nexec "%s" --audio-driver Dummy "$@"\n' "$(command -v godot)" > "$bin/godot"
  chmod +x "$bin/godot"
  PATH="$bin:$PATH" gamescope --backend headless -W 1920 -H 1080 -- env GODOT=godot tools/trailer/record_all.sh --short
)
```

To add Swarm, append one tuple to `GAMES`, for example
`('SWARM','swarm/trailer_tmp/game.avi',0,47,(.5,.5),(.5,.5),.95,.9),`.
Adjust the path, first frame, frame span and normalized camera settings to
the capture. Use `|` for a portrait line break. Each entry gets four beats
of play and two beats for the reveal. The score and roster indicator follow
the list automatically.
