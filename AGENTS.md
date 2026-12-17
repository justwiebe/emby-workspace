# Emby Workspace

An agent workspace for turning DVDs into a well-named, compressed Emby (or Jellyfin) library:
rip on a Mac with MakeMKV → identify → name → upload to the server → compress on the server.

## Start here

- **Personal setup lives in `local/` (gitignored).** Read `local/config.env` and `local/SERVER.md` before acting.
  If `local/config.env` is missing, run the **setup** skill first.
- `local/rips.jsonl` is the log of everything ripped. Check it to answer "did I already do X?", and append
  one line per disc you rip (format below).
- Never commit or publish anything from `local/`: it has hostnames, paths and the user's library.
- `local/LEARNINGS.md` collects what this workspace learned in use (see **Learnings** below).

## Skills (`.claude/skills/`)

| Skill | Use when |
|---|---|
| `setup` | First run, or the server/share changed. Discovers the server and writes `local/`. |
| `rip-disc` | The user inserted a disc. |
| `identify-episodes` | TV rips need episode numbers, or a rip's content is unclear. |
| `compress` | Queue/watch compression and report savings. |
| `library-audit` | Find duplicates, misnamed or uncompressed files, bad permissions. |
| `rip-cd` | The user inserted an audio CD. |

## Scripts (`bin/`, read `local/config.env`)

- `bin/emby-push <movie|tv|music> "<folder in RIP_DIR>"`: upload over SMB into a per-push folder in
  `$SMB_MOUNT/emby-staging`, then on the server move it into the library at the same relative path (merging into an
  existing folder), delete `._*`/`.DS_Store`, set `$EMBY_OWNER`, dirs 755, files 644, and remove the staging folder.
  Push one album (`"Artist/Album (Year)"`), not a whole artist: ripped folders stay in `RIP_DIR`, so pushing the
  artist re-uploads everything. Pushes can overlap rips and each other.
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

**Mac housekeeping**
- **Stop macOS auto-playing DVDs.** It can grab the drive, so MakeMKV sees no disc:
  `defaults write com.apple.digihub com.apple.digihub.dvd.video.appeared -dict action -int 1` (= Ignore; also in
  System Settings → CDs & DVDs while a drive is connected).
- **Keep the Mac awake** for long unattended sessions: `(nohup caffeinate -dimsu -t 21600 >/dev/null 2>&1 &)`.
  Don't run it as an agent background task: those are killed at the agent's time limit. A plain `& disown` from an
  agent's shell can still be killed when that command ends: check with `pgrep -lf caffeinate`. On battery (lid
  closed) macOS sleeps anyway: keep the Mac plugged in with the lid open.
- **SSH keys in a password manager agent** (1Password, etc.) stop signing when it locks while the user is away.
  Server jobs keep running, but new SSH connections fail. Tell the user why updates stopped, and put anything
  long-running on the server, not on the Mac.
- **Agent background tasks are killed after about 2 hours.** A feature upload over a slow link (VPN, ~1 MB/s) takes
  longer, so run rip → push → queue chains detached (`(nohup script > log 2>&1 &)`) and wait on the log instead.
- **Remote network on the same subnet:** if the Mac's local network uses the same range as the server's (both
  `192.168.1.x`) and the server is reached over a VPN, local routing wins and the server is unreachable ("No route
  to host"). Change one network's subnet, then remount the share (`osascript -e 'mount volume "smb://…/Share"'`).

## Metadata sources (name things so these match)

Emby identifies media by looking the folder/file name up in these databases. Name as **they** list the title:

| Library | Primary | Also |
|---|---|---|
| Movies | TheMovieDb (TMDb) | OMDb/IMDb; artwork from Fanart.tv |
| TV | TheTVDB (episode numbering!) | TMDb; Fanart.tv |
| Music | MusicBrainz (via embedded tags) | TheAudioDB (artist bios/artwork; its free API key now returns nothing) |

Fallbacks when those come up empty: **Wikipedia's REST summary** (`/api/rest_v1/page/summary/<title>`: extract +
original image) for artist bios/photos; the **iTunes Search/Lookup API** for albums not on MusicBrainz (`lookup?id=…&entity=song`
gives track lengths to compare with the TOC; swap `100x100bb` for `1400x1400bb` in the artwork URL). Check a Wikipedia hit
is the right person, not a generic article.

If a title is ambiguous or matches wrongly, pin it with an ID in the **folder** name:
`Movies/Batman (1966) [tmdbid=2661]/`, `TV/Show (2002) [tvdbid=12345]/`, `[imdbid=tt0060153]`. Look the ID up
rather than recalling it. Music matches on embedded tags, not folder names, so tag with MusicBrainz IDs.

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

**Music (CDs)**: `Music/Artist/Album (Year)/NN - Title.flac`, with embedded tags (artist, album artist,
album, track/disc number, year, and ideally MusicBrainz release/recording IDs) and `cover.jpg` in the
album folder. Compilations: album artist `Various Artists`. Multi-disc: `Disc 1/`, `Disc 2/` subfolders or
`1-01 - Title.flac`, with disc numbers in the tags. See **Ripping CDs** below.

## Ripping (MakeMKV CLI)

- `$MAKEMKVCON -r --minlength=120 info $DISC | grep -E '^(CINFO:2,|TINFO:[0-9]+,(9|10|27),)'`:
  `CINFO:2` = disc name, `TINFO` 9 = length, 10 = size, 27 = output file name.
- `$MAKEMKVCON -r mkv $DISC <title#> <dir>`, then `drutil eject`. A DVD takes about 10–20 minutes.
- "Failed to open disc" right after insertion: the disc is still loading. Check `drutil status`, wait, and ask
  the user to reseat it if it still fails.
- **"Can't find any usable optical drives"** with a mounted disc, or a title MakeMKV calls fake ("declared length
  1:45 while its real length is 0:51"): check the drive before blaming the disc. Time a raw read,
  `dd if=/dev/rdiskN of=/dev/null bs=2048 count=2048 skip=1000000`: a healthy drive reads MB/s; ~75 KB/s or I/O
  errors mean it is struggling. Slim bus-powered USB drives degrade over long sessions (heat, too little power on a
  USB 2 link through an adapter): replug, let it cool, use a direct port or powered hub. Quit apps holding the
  drive (`ioreg -l -w0 | grep -A3 'class SCSITaskUserClient,'` shows them).
- **After a disc swap macOS can keep the previous disc's volume name.** Trust MakeMKV's `CINFO:2` and frames.
- Update MakeMKV from the DMG at makemkv.com: the Homebrew cask is disabled (fails Gatekeeper).
- Discs often hold the main feature twice, plus "play all" titles. Rip one copy; skip short extras unless asked.
- Movie year: check the runtime against the candidates (e.g. Batman 1:44 = 1966, 2:06 = 1989), then confirm with frames.

## Ripping CDs

- **Default: copy the tracks macOS mounts** (`/Volumes/<CD>/N Title.aiff`, via cddafs) and convert them with
  `afconvert`: about 5× on a USB DVD drive, so ~15 min per CD. Each track's length is checked against the disc's TOC.
  The drive's own error correction applies, but there's no re-reading of scratched spots and no AccurateRip check.
- **If you value accuracy over speed**, pick one of these instead:
  - `emby-rip-cd … --paranoia`: `cd-paranoia` (`brew install libcdio-paranoia`) re-reads until results agree.
    On some USB drives under macOS it runs at ~1× or stalls (`-S`/`-Z` didn't help in testing). It can't see the
    drive while the volume is unmounted, or for ~10 s after `drutil toc`.
  - **XLD** (download from its site; the Homebrew cask is disabled because it fails Gatekeeper; approve it once in
    System Settings → Privacy & Security): secure ripping plus **AccurateRip** verification against other
    people's rips. GUI-driven, so the user clicks through each CD; tag/name the output to the rules below.
  - Either way, a clean disc gives identical audio; the difference is only on scratched discs.
- **Identify:** compute the MusicBrainz disc ID from `drutil toc` and look it up
  (`/ws/2/discid/<id>`). An exact disc-ID match settles the release, including which disc of a set it is.
- **Disc not identified yet?** `bin/emby-rip-cd unknown` rips + verifies now and tags later (`--resume`). Don't copy
  tracks by hand: `drutil toc` during a copy unmounts the CD and kills it.
- **`bin/emby-rip-cd <release-mbid> [disc#] [--paranoia]`** does the rest: rip all tracks, FLAC `-8`, tag from MusicBrainz
  (incl. MBIDs, `COMPILATION=1` for Various Artists), Cover Art Archive `cover.jpg`, name files, eject, and push to
  `LIB_MUSIC`. Run it with `nohup … & disown`, since it outlasts agent background-task limits.
- MusicBrainz sometimes answers "server is busy"; the script retries. Send a generic User-Agent; no personal details.
- Also stop macOS opening Music on CD insert: `defaults write com.apple.digihub com.apple.digihub.cd.music.appeared -dict action -int 1`.
- Format: FLAC, no further compression. Log `"kind":"music"` with the release MBID in `local/rips.jsonl`.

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

## Learnings

Keep `local/LEARNINGS.md` (gitignored) as a running log of things that surprised you, broke, or worked
better than documented: one dated bullet each, with what to change. Write it as it happens, not at the end.

Every so often (after a fix, a new kind of disc, or when a few general learnings have piled up), **suggest**
turning the general ones into an issue or pull request on the upstream repo (`gh repo view` / `git remote -v`).
Strip anything personal first: hostnames, IPs, paths, usernames, library contents. Only open one after the user agrees. If the user maintains the upstream repo and prefers it, commit and
push straight to it instead (note that preference in `local/SERVER.md`).
Mark learnings as `→ upstreamed (#n)` once they're in.

## Gotchas

- **Remote quoting:** `ssh host cmd args` re-parses args in the server's login shell. Quote with `printf %q`
  (`q` in `bin/_config.sh`); titles contain spaces, `'`, `(`.
- **rsync to an SMB mount** fails on temp files ("write: Is a directory"). Use `--inplace`.
- **Resuming an interrupted upload:** a killed rsync can leave a corrupt tail on the partial file, and macOS's
  openrsync has no `--append-verify` (its `--append` onto the SMB mount hung). Append over SSH from a point well
  before the end (`dd if=src bs=1M skip=N | ssh host 'dd of=partial bs=1M seek=N conv=notrunc'`), compare md5,
  then do the server half of `emby-push`. To find a bad region, md5 the file in 256 MB blocks on both sides.
- **macOS `bash` is 3.2.** A heredoc inside `$( )`/`<( )` is mis-parsed: put embedded Python etc. in its own file.
  Write `${VAR}` when any character follows a variable (`"$VAR…"` breaks under `set -u`).
- **Expensive steps (ripping) keep their output on failure and can resume** (`emby-rip-cd --resume <workdir>`).
- **Don't overwrite a script a running job is executing**: bash reads as it goes. `emby-queue` uses hashed names.
- Server paths may contain odd characters (e.g. a trailing space in a dataset name). Always quote.
- **Long jobs:** watch the server log with a Monitor (`tail -F … | grep --line-buffered -E "done:|FAIL|ALL DONE"`)
  and report each file as it finishes.
- **Before moving or renaming library folders:** back the library up, and save what Emby keeps outside the files.
  Covers set in Emby's UI live in `config/metadata/library/<id>/folder.*`, tied to the item, so a moved folder
  loses them: copy them into the folder as `folder.jpg` first. Albums (and audio-book series) take their art from
  the audio files, so also embed it (`covr`/`APIC`). User playlists (`config/data/userplaylists/*.m3u`) list file
  paths: remap them after the move (matching on an audio-only hash survives retagging). Per-album `.m3u` files
  from rippers show up as Emby playlists; don't delete them without asking.
- **Music/audiobook metadata: use the API, not `.nfo`.** Emby ignores hand-written `album.nfo`/`artist.nfo` there, and
  its Nfo saver overwrites `artist.nfo` with blanks. Set Overview with `GET /Users/{u}/Items/{id}`, edit, `POST /Items/{id}`;
  images with `POST /Items/{id}/Images/Primary` (base64 body).
- **Composer tags (`TCOM`/`©wrt`) show up as artists** in Emby: junk like "(Slane) Traditional Irish" in the artist list
  comes from there. Strip or fix composer tags rather than adding artist metadata.
- **A library scan doesn't re-read artwork** for existing items: use Refresh metadata with "Replace existing images".
- **Tools on the server:** ffmpeg/ffprobe may exist only inside the Emby container (`docker exec <container> …`,
  container paths). If there's no pip/venv, unzip the pure-Python `mutagen` wheel into a folder and use `PYTHONPATH`.
- **Spoken word** (audio drama, Bible readings, podcasts) belongs in an Audio Books library, not Music: one folder per
  book, `Disc N/` subfolders, and one album tag across discs (not `Title (disc 2)`) so it shows as one book.
- **WAV → FLAC:** check the WAV's codec first; ADPCM/µ-law WAVs grow when made lossless. Verify by comparing the
  decoded audio's md5 before deleting the WAV.
