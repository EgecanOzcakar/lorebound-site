#!/usr/bin/env python3
"""Narrated 9:16 shorts for Sorcmerc: "The Last Tithe" (lore) and "Forge Log #1" (devlog).

Each short is cut against a voice track whose word timings live next to its
script in shorts/sorcmerc/*.words.json, so subtitles and shots line up with the
voice. Three files per short land in out/narrated/:

  <name>_voice.mp4   placeholder synthetic voice + music bed + burned subtitles
  <name>_clean.mp4   music bed only, no voice, no subtitles (record over this)
  <name>.srt         the subtitles, timed to the placeholder voice

Footage is the clean 1920x1080 capture that sorcmerc's tools/trailer/record_all.sh
--short leaves in trailer_tmp/clips/ (no captions burned in), plus that run's
short_9x16.mp4 for the Forge Log's "after" shots. The "before" shots are a fixed
centre crop of the same frames, standing in for the old vertical cut, which was
overwritten.

  SORCMERC=~/sorcmerc VO=/path/to/mp3s python3 tools/narrated.py [lore|forge-log-1]

VO holds <name>.mp3 for each short. Swap in your own recording under the same
name and re-run: shots are timed to the words file, so re-time it (or keep the
pacing) if your read is faster or slower.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SORC = Path(os.environ.get("SORCMERC", "~/sorcmerc")).expanduser()
CLIPS = SORC / "trailer_tmp/clips"
AFTER = SORC / "trailer_tmp/short_9x16.mp4"
FONTS = SORC / "assets/fonts"
VO = Path(os.environ.get("VO", ROOT / "out/vo"))
OUT = ROOT / "out/narrated"
TMP = OUT / "tmp"
FF = ["ffmpeg", "-v", "error", "-y"]
W, H, FPS = 1080, 1920, 24
LEAD = 0.6  # voice starts this far into the picture
SANS, SERIF = FONTS / "AlegreyaSans-Bold.ttf", FONTS / "Alegreya-Variable.ttf"
GOLD, CREAM = "0xffca65", "0xfff5de"

# Shots: (seconds, kind, args). crop = (clip, source second, (x, y, w, h)) placed
# at full width over a blurred fill; naive = fixed centre 608x1080 crop, full
# bleed (the old way); after = short_9x16.mp4 from a second; split = naive
# beside after; card = still image. Durations sum to the picture length.
SHOTS = {
    "lore": [
        # The map is on screen for only ~1.4 s of each capture, so the opening slows it down.
        (3.6, "crop", ("town", 0.0, (250, 130, 1350, 640), 2.6)),      # Once upon a time...
        (2.1, "crop", ("aftermath", 0.0, (250, 130, 1350, 640), 1.5)),  # ...their caravans.
        (2.5, "crop", ("lair", 1.2, (300, 150, 1300, 620))),             # one road together
        (4.9, "crop", ("town", 6.0, (100, 230, 860, 330))),      # waystones, wardens (the inn's warden's-sword line)
        (6.5, "crop", ("boss", 14.0, (860, 180, 1000, 640))),     # they paid. Cattle...
        (2.0, "crop", ("town", 10.2, (560, 150, 800, 650))),      # Then the money ran out.
        (2.1, "crop", ("lair", 12.0, (380, 140, 1100, 620))),     # The wardens went unpaid.
        (2.9, "crop", ("lair", 20.5, (800, 110, 1000, 600)), "dark"),  # The stones went dark
        (2.1, "crop", ("boss", 2.0, (1080, 280, 840, 760))),      # nobody brought the cattle
        (2.9, "crop", ("boss", 6.5, (1000, 240, 920, 780))),      # The wyrms remember being fed.
        (4.4, "card", ("end",)),
    ],
    # Forge Log #1, final: what a merc's death does (sorcmerc docs/plan/2026-09-25-mercs-remembered.md).
    "forge-log-1": [
        (2.8, "card", ("title", "When a merc dies")),              # Forge Log, number one.
        (3.6, "crop", ("lair", 23.5, (900, 150, 1000, 620))),      # a death costs more than a sword
        (3.0, "crop", ("aftermath", 3.0, (580, 40, 760, 1000))),   # Anyone close to the dead rolls a save.
        (4.6, "crop", ("aftermath", 20.0, (260, 100, 1300, 880))), # Grieving: -1 to hit, seven days
        (2.6, "crop", ("aftermath", 14.5, (260, 100, 1300, 880))), # Saw it happen? You can break too.
        (5.6, "crop", ("aftermath", 31.3, (520, 120, 940, 840), 1.15)),  # At the next campfire...
        (3.3, "after", (10.0, None, 1.65)),                        # the dead stay dead (the crossed-out portrait)
        (3.6, "crop", ("aftermath", 21.5, (260, 100, 1300, 880))), # Should grief hit harder? Tell us...
        (3.9, "card", ("discord", "Should grief hit harder?")),   # after the voice, so no subtitle sits on it
    ],
    # The first Forge Log cut, about the 9:16 framing; its voice also says "number one".
    "forge-log-vertical": [
        (2.9, "card", ("title", "Sorcmerc goes vertical")),        # Forge Log, number one.
        (3.1, "crop", ("lair", 17.25, (0, 0, 1920, 1080)), "16:9 SOURCE"),  # built for a wide screen
        (3.6, "naive", ("lair", 1.96)),                            # chopped out the middle. Half a menu
        (3.0, "naive", ("boss", 2.0)),                             # Half a number. The dice.
        (2.3, "after", (0.0,)),                                    # So we rebuilt it.
        (2.0, "split", ("lair", 1.96, 2.0)),                       # follows the fight,
        (2.0, "split", ("lair", 17.25, 4.0)),                      # every piece of UI
        (1.5, "split", ("lair", 24.125, 6.0)),                     # whole on screen, or gone
        (2.1, "after", (10.0,)),                                   # Nothing gets stretched.
        (2.0, "split", ("boss", 26.83, 8.0)),                      # Same footage,
        (0.9, "split", ("boss", 12.08, 0.0)),                      # two seconds a shot
        (1.9, "after", (6.0,)),                                    # Now it reads on a phone.
        (5.7, "card", ("discord", "What should we fix next?")),
    ],
}
MUSIC = {"lore": "unmapped.ogg", "forge-log-1": "frontier.ogg", "forge-log-vertical": "settlement.ogg"}
HOOK = {"lore": ("SORCMERC LORE", "The Last Tithe")}


def esc(text):
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")


def text(words, y, size, color, font=SANS, extra=""):
    return (f"drawtext=fontfile={font}:text='{esc(words)}':x=(w-text_w)/2:y={y}:fontsize={size}"
            f":fontcolor={color}:borderw=4:bordercolor=0x100e0b{extra}")


def chip(words, x, y, color):
    return (f"drawtext=fontfile={SANS}:text='{esc(words)}':x={x}:y={y}:fontsize=44:fontcolor=0x100e0b"
            f":box=1:boxcolor={color}:boxborderw=14")


def blurred_fill(src):
    return (f"[{src}]crop=608:1080:656:0,scale={W}:{H},boxblur=24:2,eq=brightness=-0.22:saturation=0.8[bg]")


def segment(i, dur, kind, args, extra=None):
    out = TMP / f"{i:02d}.mp4"
    inputs, graph = [], []
    if kind == "crop":
        clip, at, (x, y, w, h), *slow = args
        slow = slow[0] if slow else 1.0
        inputs = ["-ss", str(at), "-i", CLIPS / f"short_{clip}.avi"]
        graph += [f"[0]setpts={slow}*PTS,fps={FPS},split[a][b]", blurred_fill("a"),
                  f"[b]crop={w}:{h}:{x}:{y},scale={W}:-2[fg]",
                  "[bg][fg]overlay=0:(H-h)/2-60[v0]"]
        last = "v0"
        if extra == "dark":
            graph.append(f"[v0]fade=t=out:st={dur-1.6}:d=1.6[v1]")
            last = "v1"
        elif extra:
            graph.append(f"[v0]{chip(extra, 60, 300, GOLD)}[v1]")
            last = "v1"
    elif kind == "naive":
        clip, at = args
        inputs = ["-ss", str(at), "-i", CLIPS / f"short_{clip}.avi"]
        graph.append(f"[0]fps={FPS},crop=608:1080:656:0,scale={W}:{H},{chip('BEFORE', 60, 300, '0xe0644f')}[v0]")
        last = "v0"
    elif kind == "after":
        at, label, slow = (*args, "AFTER", 1.0)[:3]
        inputs = ["-ss", str(at), "-i", AFTER]
        tag = f",{chip(label, 60, 470, GOLD)}" if label else ""
        graph.append(f"[0]setpts={slow}*PTS,fps={FPS}{tag}[v0]")
        last = "v0"
    elif kind == "split":
        clip, at, after_at = args
        inputs = ["-ss", str(at), "-i", CLIPS / f"short_{clip}.avi", "-ss", str(after_at), "-i", AFTER]
        graph += [f"[0]fps={FPS},crop=608:1080:656:0,scale=532:946[l]",
                  f"[1]fps={FPS},scale=532:946[r]",
                  f"color=0x0a0808:s={W}x{H}:r={FPS}:d={dur}[bg]",
                  "[bg][l]overlay=6:420[t]", "[t][r]overlay=542:420,"
                  + chip("BEFORE", 30, 330, "0xe0644f") + "," + chip("AFTER", 572, 330, GOLD) + "[v0]"]
        last = "v0"
    elif kind == "card":
        which, line = (*args, "")[:2]
        cap = SORC / "store/vertical_capsule.png"
        inputs = ["-loop", "1", "-i", cap]
        base = [f"[0]scale={W}:-2,crop={W}:1180:0:0,pad={W}:{H}:0:0:0x0a0808,fps={FPS}"]
        if which == "end":
            # Everything stays above the bottom 380 px, where Reels and TikTok draw their UI.
            base += [text("A company for hire", 1220, 78, CREAM, SERIF),
                     text("COMING TO STEAM", 1335, 54, GOLD),
                     text("discord.gg/9QSJa8DUPY", 1430, 50, CREAM)]
        elif which == "discord":
            # Sits higher than the end card: the last subtitle is still up under it.
            base += [text("FORGE LOG #1", 1200, 60, GOLD),
                     text(line, 1280, 76, CREAM, SERIF),
                     text("discord.gg/9QSJa8DUPY", 1385, 56, CREAM)]
        else:  # title: the shot itself is dimmed, the words carry it
            base[0] += ",eq=brightness=-0.35"
            base += [text("FORGE LOG #1", 760, 120, GOLD),
                     text(line, 900, 84, CREAM, SERIF)]
        graph.append(",".join(base) + f",fade=t=in:d=0.4[v0]")
        last = "v0"
    subprocess.run(FF + inputs + ["-filter_complex", ";".join(graph), "-map", f"[{last}]", "-t", str(dur),
                                  "-r", str(FPS), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out],
                   check=True)
    return out


def srt_time(t):
    ms = round(t * 1000)
    return f"{ms//3600000:02d}:{ms//60000 % 60:02d}:{ms//1000 % 60:02d},{ms % 1000:03d}"


def subtitles(words, limit=26):
    """Phrases of up to `limit` characters, broken after punctuation where possible."""
    cues, line = [], []
    for word in words:
        line.append(word)
        text = " ".join(w[0] for w in line)
        if word[0][-1] in ".,?" and (word[0][-1] != "," or len(text) > limit * .6) or len(text) > limit:
            cues.append((line[0][1] + LEAD, word[2] + LEAD, text))
            line = []
    if line:
        cues.append((line[0][1] + LEAD, line[-1][2] + LEAD, " ".join(w[0] for w in line)))
    # Hold each cue until the next starts, so the screen never flashes empty mid-read.
    return [(a, min(b + .5, cues[i+1][0]) if i + 1 < len(cues) else b + .6, t)
            for i, (a, b, t) in enumerate(cues)]


def build(name):
    TMP.mkdir(parents=True, exist_ok=True)
    shots = SHOTS[name]
    length = sum(s[0] for s in shots)
    words = json.loads((ROOT / f"shorts/sorcmerc/{name}.words.json").read_text())
    assert words[-1][2] + LEAD < length - 2, "voice runs into the end card"
    cues = subtitles(words)
    srt = "\n".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues, 1))
    (OUT / f"{name}.srt").write_text(srt)
    (ROOT / f"shorts/sorcmerc/{name}.srt").write_text(srt)

    parts = [segment(i, s[0], s[1], s[2], s[3] if len(s) > 3 else None) for i, s in enumerate(shots)]
    (TMP / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    picture = TMP / f"{name}_picture.mp4"
    overlay = ["null"]
    if name in HOOK:
        small, big = HOOK[name]
        overlay = [text(small, 200, 50, GOLD, extra=":enable='lt(t,4)'"),
                   text(big, 270, 104, CREAM, SERIF, ":enable='lt(t,4)'")]
    subprocess.run(FF + ["-f", "concat", "-safe", "0", "-i", TMP / "list.txt", "-vf", ",".join(overlay),
                         "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", picture], check=True)

    music = SORC / "assets/audio/music" / MUSIC[name]
    bed = f"[1:a]atrim=end={length},volume=0.30,afade=in:d=0.5,afade=out:st={length-1.5}:d=1.5[m]"
    finish = "loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000"
    enc = ["-c:v", "libx264", "-crf", "20", "-preset", "slow", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", str(length)]
    # Clean: the bed stays at under-voice level so a recorded read sits on top of it.
    subprocess.run(FF + ["-i", picture, "-stream_loop", "-1", "-i", music, "-filter_complex",
                         bed + f";[m]loudnorm=I=-20:TP=-2,aresample=48000[a]",
                         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                         "-movflags", "+faststart", "-t", str(length), OUT / f"{name}_clean.mp4"], check=True)
    style = ("FontName=Alegreya Sans,Bold=1,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H000B0E10,"
             "BorderStyle=1,Outline=1.2,Shadow=0,Alignment=2,MarginV=64")
    subs = f"subtitles={OUT / (name + '.srt')}:fontsdir={FONTS}:force_style='{style}'"
    subprocess.run(FF + ["-i", picture, "-stream_loop", "-1", "-i", music, "-i", VO / f"{name}.mp3",
                         "-filter_complex", bed + f";[2:a]adelay={int(LEAD*1000)}:all=1,volume=1.0[v];"
                         f"[m][v]amix=inputs=2:duration=first:normalize=0,{finish}[a];[0:v]{subs}[vid]",
                         "-map", "[vid]", "-map", "[a]", *enc, OUT / f"{name}_voice.mp4"], check=True)
    print(name, f"{length:.1f}s", OUT)


if __name__ == "__main__":
    for name in sys.argv[1:] or list(SHOTS):
        build(name)
