# Called by bin/emby-rip-cd: encode ripped WAVs to FLAC, tag from MusicBrainz release JSON, name files.
# Args: <workdir with rel.json + track*.cdda.wav> <disc#> <RIP_DIR>. Prints '<album folder>\t<artist folder>'.
import json, os, re, subprocess, sys, glob, wave
if sys.argv[1] == "--verify":  # compare WAV audio lengths with the drutil TOC saved before ripping
    work = sys.argv[2]; t = open(f"{work}/toc.txt").read()
    fr = lambda m, s, f: (int(m) * 60 + int(s)) * 75 + int(f)
    st = [fr(*x) for x in re.findall(r"Track +\d+: +(\d+):(\d+)\.(\d+)", t)]
    lo = fr(*re.search(r"Lead-out: +(\d+):(\d+)\.(\d+)", t).groups())
    bad = [i for i, (a, b) in enumerate(zip(st, st[1:] + [lo]), 1)
           if not os.path.exists(f"{work}/track{i:02d}.cdda.wav")
           or wave.open(f"{work}/track{i:02d}.cdda.wav").getnframes() * 4 != (b - a) * 2352]
    def silent(path):  # a misread can give the right length but all zeros: sample 20 spots for real audio
        w = wave.open(path); n = w.getnframes(); loud = 0
        for k in range(20):
            w.setpos(n * k // 20); b = w.readframes(4410)
            loud += sum(1 for x in b if x) > len(b) // 4
        return loud < 5
    bad += [i for i in range(1, len(st) + 1) if i not in bad and silent(f"{work}/track{i:02d}.cdda.wav")]
    print(f"verified {len(st) - len(bad)}/{len(st)} tracks (length + not silent)", f"bad: {sorted(bad)}" if bad else ""); sys.exit(1 if bad else 0)
work, discno, ripdir = sys.argv[1], int(sys.argv[2]), sys.argv[3]
r = json.load(open(f"{work}/rel.json"))
credit = lambda ac: "".join(a["name"] + a.get("joinphrase", "") for a in ac)
safe = lambda s: re.sub(r'[/:\\]', '-', s).replace('?', '').replace('"', "'").strip().rstrip('.')
albumartist = credit(r["artist-credit"]); album = r["title"]; year = (r.get("date") or "")[:4]
media = [m for m in r["media"] if m.get("position", 1) == discno][0]
ndiscs = len(r["media"])
folder = f"{safe(albumartist)}/{safe(album)}" + (f" ({year})" if year else "")
out = os.path.join(ripdir, folder); os.makedirs(out, exist_ok=True)
wavs = sorted(glob.glob(f"{work}/track*.cdda.wav"))
tracks = media["tracks"]
if len(wavs) != len(tracks):
    sys.exit(f"track count mismatch: ripped {len(wavs)}, release has {len(tracks)}")
for wav, t in zip(wavs, tracks):
    n = int(t["position"])
    name = (f"{discno}-" if ndiscs > 1 else "") + f"{n:02d} - {safe(t['title'])}.flac"
    dst = os.path.join(out, name)
    tags = {"TITLE": t["title"], "ARTIST": credit(t["artist-credit"]), "ALBUM": album,
            "ALBUMARTIST": albumartist, "TRACKNUMBER": str(n), "TRACKTOTAL": str(len(tracks)),
            "DISCNUMBER": str(discno), "DISCTOTAL": str(ndiscs), "DATE": r.get("date", ""),
            "MUSICBRAINZ_ALBUMID": r["id"], "MUSICBRAINZ_TRACKID": t["recording"]["id"],
            "MUSICBRAINZ_RELEASETRACKID": t["id"]}
    if albumartist == "Various Artists": tags["COMPILATION"] = "1"
    args = ["flac", "-s", "-8", "-f", "-o", dst] + [f"--tag={k}={v}" for k, v in tags.items() if v] + [wav]
    subprocess.run(args, check=True)
print(folder + "\t" + safe(albumartist))
