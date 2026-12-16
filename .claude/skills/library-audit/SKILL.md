---
name: library-audit
description: Audit the Emby library on the server for problems: uncompressed MPEG-2 rips, duplicate copies, misnamed folders/files, empty folders, macOS junk and wrong ownership. Use when the user asks what needs cleaning up, what could be compressed, or whether the library is healthy.
---

# Audit the library

Read-only until the user approves the fixes. Run on the server over SSH, quoting paths with `printf %q`.

Check, per library (Movies, TV):
1. **Codecs:** ffprobe the video stream of every `.mkv`/`.mp4`/`.m4v` (inside the container if there is one).
   List `mpeg2video` files with sizes as compression candidates. Flag interlaced ones (`field_order` tt/bb).
2. **Duplicates:** more than one video file per movie folder (e.g. `.mkv` and `.mp4` of the same film), not counting `extras/` and `- partN`.
3. **Naming:** movie folders without `(Year)`, files not matching their folder name, TV files without `SxxEyy`,
   season folders that don't match the library's style.
4. **Empty or video-less folders.**
5. **Junk:** `._*`, `.DS_Store`, leftover `*.tmp.mkv` (when no compression job is running).
6. **Permissions:** anything not owned by `$EMBY_OWNER`, or not readable (dirs 755, files 644).

For **Music**, also check: loose files at the library root; `Artist - Album` folders instead of `Artist/Album (Year)/`;
albums without MusicBrainz IDs (look them up and match tracks by title before retagging); labels or series names
tagged as the artist; one album split per disc; placeholder tags ("New Artist", "Track 1"); WAV files (lossless
FLAC saves ~45%); identical audio under two names; empty or zero-byte files; spoken word that belongs in Audio Books.

Report as a short table per category, with the space that compression could save (about 70% for animation, about
60% for live action). Offer fixes; on approval, delete or move only what the user confirmed.
