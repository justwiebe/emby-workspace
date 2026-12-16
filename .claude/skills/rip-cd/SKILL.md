---
name: rip-cd
description: Rip an audio CD on the Mac to tagged FLAC named for Emby (Artist/Album (Year)/NN - Title.flac), matched to MusicBrainz, then push it to the music library. Use when the user inserts a music CD or asks to rip a CD. Initial version — refine it as CDs get ripped and record what changed in local/LEARNINGS.md.
---

# Rip a CD into Emby (initial)

Read the **Ripping CDs** and **Metadata sources** sections of `AGENTS.md` first.

1. **Tooling.** Check `ls /Applications | grep -i xld`, `which cdparanoia flac metaflac`. If nothing can rip,
   recommend XLD (`brew install --cask xld`) and ask before installing. First time with a tool: rip one track
   and check it before doing the whole disc.
2. **Identify.** Get the disc's table of contents (track count and lengths): `drutil toc`, or the ripper's
   output. Find the release on MusicBrainz (disc ID lookup, or search artist + album and compare track count
   and lengths). If several releases match, show the user the candidates. Note the release MBID.
3. **Rip** to FLAC in `$RIP_DIR/<Artist>/<Album (Year)>/`, securely (XLD with AccurateRip, or cdparanoia), then `drutil eject`.
4. **Tag** every track: title, artist, album, album artist, track and disc number, date, plus
   `MUSICBRAINZ_ALBUMID` and `MUSICBRAINZ_TRACKID` (`metaflac --set-tag=...`, or MusicBrainz Picard). Add `cover.jpg`
   (Cover Art Archive: `https://coverartarchive.org/release/<mbid>/front`). Rename files to `NN - Title.flac`;
   replace `/` and `:` in titles.
5. **Check** with `metaflac --list --block-type=VORBIS_COMMENT` on one file, and count the files against the release.
6. **Push:** `bin/emby-push music "<Artist>"`. It merges into an existing artist folder.
7. **Log** a `"kind":"music"` line in `local/rips.jsonl` (album, release MBID, track count), and add anything you
   learned to `local/LEARNINGS.md`.
