---
name: setup
description: First-time setup of the Emby Workspace. Discover the user's Emby server, library paths, SMB share, ownership and ffmpeg, then write local/config.env and local/SERVER.md. Use when local/config.env is missing, or the user says their server or share changed.
---

# Set up the Emby Workspace

Goal: fill in `local/config.env` (template: `config.example.env`) and write `local/SERVER.md` with anything
odd about this setup. Discover what you can; ask only for what you can't find. Never commit `local/`.

## 1. Mac side
- **SMB mounts:** `mount | grep -i smbfs`. The server's IP or hostname appears in the mount source.
- **SSH:** `grep -iA3 '^Host ' ~/.ssh/config`, then `ssh -o BatchMode=yes <host> hostname`. If key login fails,
  ask the user to set it up (don't take passwords in chat).
- **MakeMKV:** `ls /Applications/MakeMKV.app/Contents/MacOS/makemkvcon`. Also check `drutil status` for the drive.
- **DVD autoplay:** offer to turn it off (`defaults write com.apple.digihub com.apple.digihub.dvd.video.appeared -dict action -int 1`).
- **SSH agent:** if keys live in a password manager agent, warn that it may stop signing when locked.
- `RIP_DIR`: ask; the default is `~/Movies`. Note any unrelated app folders there (iMovie, etc.) to ignore.

## 2. Server side (over SSH)
- **OS:** TrueNAS (`midclt`), Unraid, Synology, plain Linux?
- **Emby:** `docker ps --format '{{.Names}} {{.Image}}' | grep -iE 'emby|jellyfin'`.
  - Containerised: `docker inspect <name> --format '{{json .Mounts}} {{json .Config.Env}}'`. The bind mount
    gives `LIBRARY_HOST` ↔ `LIBRARY_CONTAINER`, and UID/GID or PUID/PGID gives the owner.
  - Bare metal: `systemctl status emby-server`; the library folders are in Emby's dashboard, so ask.
- **Library folders:** `ls "$LIBRARY_HOST"`. Note the existing naming style (`Season 1` vs `Season 01`, `Specials`).
  `stat` a few files to confirm the owner and modes.
- **Share path on the server:** TrueNAS: `midclt call sharing.smb.query`. Elsewhere: `/etc/samba/smb.conf`.
  `SERVER_STAGING` = that path + `/emby-staging`. Watch for odd characters (e.g. trailing spaces).
- **ffmpeg:** in the container, `docker exec <name> sh -c 'ls /bin | grep ff; /bin/ffmpeg -hide_banner -encoders | grep -E "x265|hevc"'`.
  libx265 must be present. Note any hardware encoders in SERVER.md.
- **CPU:** `nproc`, plus `uptime` for load. COMPRESS_JOBS ≈ threads / 6, max 8, lower if the server is busy.
- **Datasets that look like the library but aren't** (e.g. an empty `emby` folder): note them in SERVER.md.

## 3. Write and verify
- Write `local/config.env` and `local/SERVER.md`, and create an empty `local/rips.jsonl` if missing.
- Dry-run checks: `source local/config.env`, `ls "$SMB_MOUNT"`, `ssh "$SERVER" ls "$LIBRARY_HOST"`.
- Show the user the config and the findings that surprised you.
