---
name: compress
description: Queue, watch and report on server-side x265 compression of Emby library items. Use when the user asks to compress or shrink media, asks about compression progress, or after pushing new rips.
---

# Compress on the server

1. **Pick the preset.** `--animation` for cartoons and animated films; omit it for live action. Interlaced video
   is handled automatically. Files that are already HEVC/H.264 are skipped, so whole folders are safe to queue.
2. **Queue:** `bin/emby-queue [--animation] "Movies/Title (Year)" "TV/Show (Year)"`. Jobs run one after another
   under `flock` on the server and keep going if the Mac goes offline.
3. **Watch** with a Monitor, re-arming it when it expires:
   ```sh
   source local/config.env
   ssh -o ServerAliveInterval=60 "$SERVER" "tail -n0 -F $SERVER_WORKDIR/compress.log" | grep --line-buffered -E "done:|FAIL|skip|ALL DONE"
   ```
   Report each finished file briefly (name, new size, n of total).
4. **On FAIL:** the original is untouched and the temp file is removed. Check the file with ffprobe and report.
5. **When done:** report the before/after totals (`du -sh`) and update `compressed` in `local/rips.jsonl`.

**Test first** on one file if the source is unusual (new kind of disc, HD, odd frame rate): encode in the
scratchpad, compare a frame side by side (`hstack`), and show the user the size and the frame.
