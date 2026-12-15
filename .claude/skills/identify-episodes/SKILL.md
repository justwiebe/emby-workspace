---
name: identify-episodes
description: Work out which TV episodes (or which film) a set of MakeMKV rips contain by reading title cards from extracted frames, then rename them to Emby's SxxEyy scheme. Use after ripping a TV disc, or when rips have names like D2_t01.mkv.
---

# Identify episodes from frames

Runtimes rarely help: a season's episodes are all about the same length. Title cards do.

1. **List** each file's duration: `ffprobe -v error -show_entries format=duration -of csv=p=0 <f>`. Outliers are
   usually intros, recaps, credits-only titles or "play all".
2. **Grab title cards** into the scratchpad (never into the rip folder), at 2, 5 and 8 seconds per file:
   ```sh
   for f in *.mkv; do for t in 2 5 8; do ffmpeg -v error -y -ss $t -i "$f" -frames:v 1 -vf scale=320:-2 "$S/${f%.mkv}_$t.jpg"; done; done
   ffmpeg -v error -y -pattern_type glob -i "$S/*.jpg" -vf "scale=320:240,tile=6x8" -frames:v 1 "$S/grid.jpg"
   ```
   Read `grid.jpg`. Glob order = file name order, three frames per file. Only 16 files fit per grid; batch the rest.
3. **If there's no title card** (cold opens), sample later (60 s, 120 s, mid-file) and identify by plot. If that
   fails, say so and ask the user. Don't guess.
4. **Map titles to numbers** using TheTVDB's order (Emby's default). Shows with 11-minute segments number each
   segment separately. If unsure of the order, look it up rather than relying on memory.
5. **Rename** with a `file|episode` map and `mv -n` into `Show (Year)/Season N/Show SxxEyy.mkv`. Note anything
   odd (extra intro attached, missing episode) for the rip log and the user.
