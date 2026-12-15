# Emby Workspace

An agent workspace for turning DVDs into a well-named, compressed Emby (or Jellyfin) library:
rip on a Mac with MakeMKV → identify → name → upload to the server → compress on the server.

## Start here

- **Personal setup lives in `local/` (gitignored).** Read `local/config.env` and `local/SERVER.md` before acting.
  If `local/config.env` is missing, run the **setup** skill first.
- `local/rips.jsonl` is the log of everything ripped. Check it to answer "did I already do X?", and append
  one line per disc you rip (format below).
- Never commit or publish anything from `local/`: it has hostnames, paths and the user's library.

## Skills (`.claude/skills/`)

| Skill | Use when |
|---|---|
| `setup` | First run, or the server/share changed. Discovers the server and writes `local/`. |
| `rip-disc` | The user inserted a disc. |
| `identify-episodes` | TV rips need episode numbers, or a rip's content is unclear. |
| `compress` | Queue/watch compression and report savings. |
| `library-audit` | Find duplicates, misnamed or uncompressed files, bad permissions. |

## Scripts (`bin/`, read `local/config.env`)

- `bin/emby-push <movie|tv> "<folder in RIP_DIR>"`: upload over SMB to `$SMB_MOUNT/emby-staging`, then on the
  server move it into the library (merging into an existing folder), delete `._*`/`.DS_Store`, set
  `$EMBY_OWNER`, dirs 755, files 644.
- `bin/emby-queue [--animation] "<Movies/Title (Year)>"...`: queue compression on the server. Jobs run one at a
  time under `flock` and survive the Mac going offline. Log: `$SERVER_WORKDIR/compress.log`.
- `bin/emby-compress`: the server-side encoder; `emby-queue` copies it over under a content-hashed name.

## Pipeline

1. **Rip** with MakeMKV → `$RIP_DIR/<Title (Year)>/`. Eject when done so the user can swap discs.
2. **Identify and name** (rules below). Identify by **looking**, never by guessing: grab frames with ffmpeg,
   tile them, read the image.
3. **Push** with `bin/emby-push`.
4. **Compress** with `bin/emby-queue`.
5. **Log** to `local/rips.jsonl`, and tell the user what landed where.

Ripping (on the Mac, limited by the drive) overlaps fine with compression (on the server's CPU). The Mac must stay
awake until the rip and upload finish; after that everything happens on the server.

## Naming (Emby and Jellyfin)

**Movies**: one folder per film:
```
Movies/Toy Story (1995)/Toy Story (1995).mkv
Movies/Kill Bill (2003)/Kill Bill (2003) - part1.mkv      # multi-disc
Movies/Toy Story (1995)/extras/Making Of.mkv              # extras/, trailers/, behindthescenes/
```
Direct-to-video specials (Charlie Brown, VeggieTales) are movies, named as TMDb lists them,
e.g. `VeggieTales - The League of Incredible Vegetables (2012)`.

**TV**: `Show (Year)/Season N/Show SxxEyy.mkv`, year = first air year:
```
TV/Gilligan's Island (1964)/Season 1/Gilligan's Island S01E01.mkv
TV/Gilligan's Island (1964)/Specials/Gilligan's Island S00E01.mkv
TV/Show (2001)/Season 1/Show S01E01-E02.mkv               # one file, two episodes
```
Episode numbers follow **TheTVDB** (Emby's default). Shows with 11-minute segments (SpongeBob) number each
segment as its own episode. Match the existing library's folder style (`Season 1` vs `Season 01`).

Replace `:` with ` -` or drop it (`Spider-Man Homecoming (2017)`); SMB mangles colons.

## Ripping (MakeMKV CLI)

- `$MAKEMKVCON -r --minlength=120 info $DISC | grep -E '^(CINFO:2,|TINFO:[0-9]+,(9|10|27),)'`:
  `CINFO:2` = disc name, `TINFO` 9 = length, 10 = size, 27 = output file name.
- `$MAKEMKVCON -r mkv $DISC <title#> <dir>`, then `drutil eject`. A DVD takes about 10–20 minutes.
- "Failed to open disc" right after insertion: the disc is still loading. Check `drutil status`, wait, and ask
  the user to reseat it if it still fails.
- Discs often hold the main feature twice, plus "play all" titles. Rip one copy; skip short extras unless asked.
- Movie year: check the runtime against the candidates (e.g. Batman 1:44 = 1966, 2:06 = 1989), then confirm with frames.

## Compression

DVD rips are MPEG-2. x265 CRF 20 `-preset slow` (`--animation` adds `-tune animation`) with audio, subs and
chapters copied: cartoons shrink about 72% and live action 55–65%, with no visible loss. Interlaced
sources get `bwdif`. Files already in HEVC/H.264 are skipped. Each original is replaced only after the new file's
duration matches. An 11-minute SD episode takes ~4 minutes; a feature takes hours, so run several at once
(`COMPRESS_JOBS`), because x265 can't use many threads on one SD stream. Heavy jobs leave Emby less CPU for live transcoding.

DVD audio is AC-3: it plays silently in browsers and in-app previewers. That's expected, and Emby handles it.
Keep it.

## Rip log format (`local/rips.jsonl`, one JSON object per line)

```json
{"date":"2026-12-15","disc":"BATMAN","kind":"movie","library":"Movies/Batman (1966)","runtime":"1:44:30","size":"5.9G","compressed":"5.9G->2.1G","notes":""}
```
TV: add `"episodes":"S01E02-S01E17"` and note gaps (e.g. "S01E01 not on disc").

## Gotchas

- **Remote quoting:** `ssh host cmd args` re-parses args in the server's login shell. Quote with `printf %q`
  (`q` in `bin/_config.sh`); titles contain spaces, `'`, `(`.
- **rsync to an SMB mount** fails on temp files ("write: Is a directory"). Use `--inplace`.
- **Don't overwrite a script a running job is executing**: bash reads as it goes. `emby-queue` uses hashed names.
- Server paths may contain odd characters (e.g. a trailing space in a dataset name). Always quote.
- **Long jobs:** watch the server log with a Monitor (`tail -F … | grep --line-buffered -E "done:|FAIL|ALL DONE"`)
  and report each file as it finishes.
