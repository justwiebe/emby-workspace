# Emby Workspace

An AI-agent workspace (Claude Code, Codex, or anything that reads `AGENTS.md`) for turning a stack of DVDs into a
tidy, compressed [Emby](https://emby.media) or Jellyfin library.

Put a disc in the drive and say "inserted a movie". The agent:

1. **Rips** it with MakeMKV, choosing the main feature and skipping duplicates, then ejects it.
2. **Identifies** it: for a movie, by runtime and frames; for TV, by reading each episode's title card.
3. **Names** it the way Emby expects (`Movies/Title (Year)/…`, `TV/Show (Year)/Season 1/Show S01E01.mkv`).
4. **Uploads** it to your server over SMB and moves it into the library with the right owner and permissions.
5. **Compresses** it on the server (x265, about 60–70% smaller, no visible loss) in a queue that keeps going
   after your laptop sleeps.
6. **Logs** it, so "did I already rip this?" has an answer.

## Requirements

- macOS with [MakeMKV](https://www.makemkv.com) and `ffmpeg` (`brew install ffmpeg`) and a DVD drive
- An Emby/Jellyfin server you can reach over SSH with key login, with an SMB share mounted on the Mac
- `libx265` in the server's ffmpeg (Emby's bundled ffmpeg has it)

## Getting started

```sh
git clone https://github.com/<you>/emby-workspace && cd emby-workspace
claude    # or your agent of choice
> set up the workspace
```

The **setup** skill inspects your server (container, library paths, share, owner, ffmpeg) and writes
`local/config.env` and `local/SERVER.md`. Everything in `local/` is gitignored, including your rip log.

## Layout

```
AGENTS.md              how the agent should work: pipeline, naming rules, gotchas
config.example.env     settings template → local/config.env
bin/emby-push          upload + move into library + fix permissions
bin/emby-queue         queue server-side compression (flock)
bin/emby-compress      the server-side encoder
.claude/skills/        setup, rip-disc, identify-episodes, compress, library-audit
local/                 your config, server notes and rip log (gitignored)
```

Please only rip discs you own, for personal use, and check the laws where you live.

## License

MIT
