---
name: rip-disc
description: Rip the DVD in the Mac's drive with MakeMKV, identify it, name it for Emby, push it to the server, queue compression and log it. Use when the user says they inserted a disc, "rip this", or names a movie or show they just put in.
---

# Rip a disc into Emby

Read `AGENTS.md` and `local/config.env` first. Run everything from the workspace root.

1. **Already done?** `grep -i '<title>' local/rips.jsonl`, and check the library if unsure.
2. **Inspect.** If you get "Failed to open disc", wait and check `drutil status`; then ask the user to reseat it.
   ```sh
   source local/config.env
   "$MAKEMKVCON" -r --minlength=120 info "$DISC" | grep -E '^(CINFO:2,|TINFO:[0-9]+,(9|10|27),|MSG:3028)'
   ```
3. **Decide what it is.**
   - **Movie:** one long title. Use the runtime to settle which year's version it is.
   - **TV:** many similar-length titles → after ripping, use the `identify-episodes` skill.
   - **Skip:** duplicate main titles, "play all" titles and short extras (unless the user wants extras → `extras/`).
4. **Rip, eject, name, push and queue** in one background command (`run_in_background`), so the user can swap
   discs as soon as it ejects:
   ```sh
   source local/config.env; N="Title (Year)"; D="$RIP_DIR/$N"; mkdir -p "$D"
   "$MAKEMKVCON" -r mkv "$DISC" <title#> "$D" 2>&1 | grep MSG:5036; drutil eject
   mv "$D"/*.mkv "$D/$N.mkv"
   bin/emby-push movie "$N" && bin/emby-queue [--animation] "Movies/$N"
   ```
   For TV, rip all episode titles (`all`), identify, rename into `Show (Year)/Season N/`, then push `tv`.
5. **Confirm** movies with a few frames (cast and era) once the rip lands, if the year was at all uncertain.
6. **Log** one line in `local/rips.jsonl` (format in AGENTS.md).
7. **Report:** title, size, library path and place in the compression queue. Ripping the next disc can start right away.
