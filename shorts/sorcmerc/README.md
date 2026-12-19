# Sorcmerc narrated shorts: test scripts

Two formats, 9:16, about 35 s each. The test cuts use a placeholder ElevenLabs voice so you
can judge pacing. To record your own read, play the `_clean.mp4` cut (music only, no voice, no
subtitles) and read against the timings below or the `.srt`. Build with `tools/narrated.py`.

Times are seconds into the video. The voice starts at 0.6 s.

## A. "The Last Tithe" (lore story)

Grounded in sorcmerc's `docs/world-bible.md`: the Concord of the Roads, the cattle tithe to
the wyrms, the Lapse (the money ran out, the wardens went unpaid, the waystones went dark).
Every line restates a bible fact and adds nothing new. "Wyrms remember being fed" is the
bible's own line for the Deeps.

| Time | Line | Picture (clean capture, `trailer_tmp/clips/`) |
|---|---|---|
| 0.0–5.7 | Once upon a time, three peoples got tired of losing their caravans. | World map, slowed (town 0 s, then aftermath 0 s) |
| 5.7–8.2 | So they built one road together. | Map close-up: the road and Goblin Warren (lair 1.2 s) |
| 8.2–13.1 | Waystones every day's march. Bronze wardens at the gates. | Riverhold inn, the innkeeper's story of a warden's sword over a door (town 6 s) |
| 13.1–19.6 | To keep the wyrms off it, they paid. Cattle, left at the last waystone, every season. | Frozen Cave, the white wyrm wide (boss 14 s) |
| 19.6–21.6 | Then the money ran out. | Riverhold market, a failed haggle roll (town 10.2 s) |
| 21.6–23.7 | The wardens went unpaid. | Goblin Camp fight (lair 12 s) |
| 23.7–26.6 | The stones went dark, one by one. | Goblin Camp, fades to black (lair 20.5 s) |
| 26.6–28.7 | And nobody brought the cattle. | Wyrm, CRIT 30 (boss 2 s) |
| 28.7–31.6 | The wyrms remember being fed. | Wyrm close (boss 6.5 s) |
| 31.6–36.0 | (silence) | End card: capsule art, "A company for hire", "Coming to Steam", Discord |

- **On-screen text:** "SORCMERC LORE / The Last Tithe" for the first 4 s; end card as above.
- **Read:** slow and plain, like telling it at a fire. Pause a full beat after "they paid" and
  after "the money ran out".
- **Music:** the game's `unmapped.ogg`, low and cold, under the voice the whole way.

**Caption**

> Nobody brought the cattle. The wyrms remember.
> Sorcmerc by Lorebound Games. Follow for the rest of the story.
> Join the Discord: discord.gg/9QSJa8DUPY
> #sorcmerc #tacticalrpg #fantasylore #indiegame #loreboundgames

## B. "Forge Log #1" (devlog, before/after)

About the 9:16 framing in sorcmerc PR 584 (`tools/trailer/social.py`: each shot has its own
tall field, a crop is never stretched, a UI element is shown whole or not at all). The
"after" shots are the real `short_9x16.mp4`. The "before" shots are a fixed centre crop of the
same frames, standing in for the old vertical cut, which was overwritten. If you still have
the old render, it can replace them.

| Time | Line | Picture |
|---|---|---|
| 0.0–2.9 | Forge Log, number one. | Title card "FORGE LOG #1 / Sorcmerc goes vertical" |
| 2.9–6.0 | Sorcmerc was built for a wide screen. | Full 16:9 fight in the frame, tag "16:9 SOURCE" |
| 6.0–9.6 | Our first vertical cut just chopped out the middle. Half a menu here. | BEFORE: centre crop of the map, portraits cut |
| 9.6–12.6 | Half a number there. You couldn't read the dice. | BEFORE: centre crop of the wyrm fight, the CRIT number off frame |
| 12.6–14.9 | So we rebuilt it. | AFTER: the shipped 9:16 opening shot |
| 14.9–20.4 | Each shot now follows the fight, and every piece of UI is either whole on screen, or gone. | Three BEFORE / AFTER side-by-sides |
| 20.4–22.5 | Nothing gets stretched. | AFTER: the campfire, portraits whole |
| 22.5–25.4 | Same footage, same two seconds a shot. | Two BEFORE / AFTER side-by-sides of the wyrm |
| 25.4–27.3 | Now it reads on a phone. | AFTER: "Goblins land critical hits" |
| 27.3–33.0 | Next log, we'll show what you ask for in the Discord. | End card: "What should we fix next?" and the Discord link |

- **On-screen text:** BEFORE (red) and AFTER (gold) tags on every comparison shot.
- **Read:** casual, first person, like showing a friend. Faster than the lore short.
- **Music:** the game's `settlement.ogg`, light.

**Caption**

> Our first vertical cut chopped the middle out. Here is the fix.
> Forge Log #1: Sorcmerc by Lorebound Games. Follow for the next log.
> What should we fix next? Tell us in the Discord: discord.gg/9QSJa8DUPY
> #gamedev #indiedev #sorcmerc #devlog #loreboundgames

## Files

- `*.words.json`: the placeholder voice's word timings (ElevenLabs), which the cut and the
  subtitles follow.
- `*.srt`: subtitles timed to the placeholder voice. Re-time them if your read differs.
- Rendered cuts are not committed (`out/` is ignored); they are in the project files under
  `narrated/`.
