# lorebound-site

The Lorebound Games website, served by GitHub Pages at https://loreboundgames.win.
One static page: edit `index.html` (images are embedded as data URIs).

## Studio hype trailer

Run `python3 tools/hype.py` with FFmpeg (libx264 and AAC), Pillow, CairoSVG,
NumPy and SciPy. The script reads the full-size local recordings listed in
`GAMES` relative to your home directory and the site’s SVG mark. It creates
the score and three 30 fps videos in the ignored `studio-hype/` directory.
Each export runs 19.2 seconds with stereo AAC at a measured −14 LUFS.
The intermediate `score.wav` is the original mix before normalization.

| File | Frame | Lineup |
| --- | --- | --- |
| `hype_9x16.mp4` | 1080 × 1920 | Four 270 px panels above three 360 px panels |
| `hype.mp4` | 1920 × 1080 | Seven panels of 274 or 275 px |
| `hype_discord.mp4` | 1280 × 720 | Widescreen cut under 8,000,000 bytes |

At 150 BPM each game plays full-screen for four beats (48 frames).
On beat five the last frame freezes in grey and crops into the next slot.
The lineup fills left to right with Sorcmerc, I Am a Rogue, Battling Buns
and Pop Off, then Swarm, Horde and Yet Another 4X. After the last two-beat
reveal, colour returns for one beat before the five-beat Lorebound end card.

Both formats use `~/games-for-casuals/swarm/shorts/short_9x16.mp4` to keep
the bats and fireflies in the same shot without the widescreen captions.
The Rogue sequence comes from `~/i-am-a-rogue/trailer_tmp/review/`.
To retime a shot, edit the starting frame and frame span in `GAMES`.
The corresponding `FOCUS` entry sets the final crop centre and height
as fractions of the source dimensions. Use `|` to split a panel title.
Recheck loudness after changing the mix or encoder with
`ffmpeg -i studio-hype/hype.mp4 -vn -af ebur128=peak=true -f null -`.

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
