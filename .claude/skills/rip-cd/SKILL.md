---
name: rip-cd
description: Rip an audio CD on the Mac to tagged FLAC named for Emby (Artist/Album (Year)/NN - Title.flac), matched to MusicBrainz, then push it to the music library. Use when the user inserts a music CD or asks to rip a CD. Initial version — refine it as CDs get ripped and record what changed in local/LEARNINGS.md.
---

# Rip a CD into Emby (initial)

Read the **Ripping CDs** and **Metadata sources** sections of `AGENTS.md` first.

1. **Tooling:** `which flac metaflac` (`brew install flac`; ask first). Default rip copies the mounted tracks (~5×). If the user values accuracy over speed, offer `--paranoia` (needs `libcdio-paranoia`, can be ~1× on USB drives) or XLD with AccurateRip; see AGENTS.md **Ripping CDs**.
   Turn off Music autoplay (see AGENTS.md).
2. **Identify:** compute the MusicBrainz disc ID from `drutil toc` (track offsets in frames, lead-out, SHA-1 →
   base64 with `._-`) and query `https://musicbrainz.org/ws/2/discid/<id>?fmt=json`. If several releases match,
   show the user the candidates. Without an exact match, search by artist + album and compare track count and lengths.
3. **Rip, tag, push:** `nohup bin/emby-rip-cd <release-mbid> <disc#> > local/rip-cd-<name>.log 2>&1 & disown`, then
   watch for it to finish. It ejects when the reading is done (~1 h per CD).
4. **Check** the "verified N/N tracks" line, `metaflac --list --block-type=VORBIS_COMMENT` on one file, and the track
   count against the release.
5. **Log** a `"kind":"music"` line in `local/rips.jsonl` (album, disc, release MBID, track count), and add anything
   learned to `local/LEARNINGS.md`.
