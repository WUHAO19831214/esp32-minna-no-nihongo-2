#!/usr/bin/env python3
"""Validate every Elementary 2 MP3 and the web/ESP32 A-B slice path without playback."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
from audio_engine import AUDIO_DIR, CACHE_DIR, get_lesson_tracks, load_manifest, slice_track_mp3

FFPROBE = "/opt/homebrew/bin/ffprobe" if Path("/opt/homebrew/bin/ffprobe").exists() else "ffprobe"
FFMPEG = "/opt/homebrew/bin/ffmpeg" if Path("/opt/homebrew/bin/ffmpeg").exists() else "ffmpeg"


def inspect(track: dict) -> dict:
    path = AUDIO_DIR / track["file"]
    result = {"index": track["index"], "lesson": track["lesson"], "file": track["file"]}
    try:
        probe = subprocess.run(
            [FFPROBE, "-v", "error", "-select_streams", "a:0", "-show_entries",
             "stream=codec_name,duration", "-of", "json", str(path)],
            capture_output=True, text=True, check=True, timeout=30,
        )
        stream = json.loads(probe.stdout)["streams"][0]
        decode = subprocess.run(
            [FFMPEG, "-v", "error", "-i", str(path), "-map", "0:a:0", "-f", "null", "-"],
            capture_output=True, text=True, timeout=90,
        )
        result.update(ok=decode.returncode == 0 and not decode.stderr.strip(),
                      codec=stream.get("codec_name"), duration=float(stream.get("duration") or 0),
                      bytes=path.stat().st_size, error=decode.stderr.strip())
    except Exception as exc:
        result.update(ok=False, error=str(exc))
    return result


def main() -> None:
    manifest = load_manifest()
    tracks = manifest.get("tracks") or []
    errors = []
    if manifest.get("total_tracks") != 225 or len(tracks) != 225:
        errors.append(f"Expected 225 tracks, got {len(tracks)}")
    if sorted(int(t["index"]) for t in tracks) != list(range(1, 226)):
        errors.append("Track indices are not exactly 1..225")
    if len({int(t["track_id"]) for t in tracks}) != 225:
        errors.append("Track IDs are not unique")
    lesson_counts = {}
    for lesson in range(26, 51):
        rows = get_lesson_tracks(str(lesson))
        lesson_counts[str(lesson)] = len(rows)
        if len(rows) != 9:
            errors.append(f"L{lesson:02d}: expected 9 tracks, got {len(rows)}")

    with ThreadPoolExecutor(max_workers=6) as pool:
        checked = list(pool.map(inspect, tracks))
    bad = [row for row in checked if not row.get("ok")]
    errors.extend(f"Track {row['index']}: {row.get('error', 'decode failed')}" for row in bad)

    clip, start, end = slice_track_mp3(1, 0, 5, volume_pct=0)
    clip_path = CACHE_DIR / "validation_ab_track_001.mp3"
    clip_path.write_bytes(clip)
    clip_probe = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "json", str(clip_path)],
        capture_output=True, text=True, check=True, timeout=30,
    )
    clip_duration = float(json.loads(clip_probe.stdout)["format"]["duration"])
    if not 4.0 <= clip_duration <= 6.5:
        errors.append(f"A-B clip duration is {clip_duration}, expected about 5 seconds")

    report = {
        "ok": not errors, "album_id": manifest.get("album_id"), "album_title": manifest.get("album_title"),
        "track_count": len(tracks), "decoded_ok": len(checked) - len(bad),
        "lesson_track_counts": lesson_counts, "total_bytes": sum(row.get("bytes", 0) for row in checked),
        "ab_slice": {"track": 1, "start": start, "end": end, "duration": clip_duration, "bytes": len(clip)},
        "errors": errors, "tracks": checked,
    }
    output = ROOT / "evidence" / "audio-validation-minna2.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "tracks"}, ensure_ascii=False))
    raise SystemExit(1 if errors else 0)


if __name__ == "__main__":
    main()
