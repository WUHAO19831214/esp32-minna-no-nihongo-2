"""Run an isolated in-process web server; verify audio and reject all hardware routes."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import threading
from unittest.mock import patch
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
study_state_path = ROOT / ".runtime/study_state.json"
latest_snapshot_path = ROOT / "evidence/latest.json"
saved_files = {
    path: path.read_bytes() if path.exists() else None
    for path in (study_state_path, latest_snapshot_path)
}
sys.path.insert(0, str(ROOT / "host"))
from audio_engine import get_track_by_index, get_track_path

# Import through the real --web-only startup path; even a status query is forbidden.
sys.argv = [sys.argv[0], "--web-only"]
with patch("audio_engine.get_bt_status", side_effect=AssertionError("Bluetooth queried")):
    import bridge

bridge.WEB_ONLY = True
server = bridge.ThreadingHTTPServer(("127.0.0.1", 0), bridge.WebHandler)
thread = threading.Thread(target=server.serve_forever, daemon=True)
base = f"http://127.0.0.1:{server.server_port}"


def request(path: str, body: dict | None = None) -> tuple[int, bytes, str]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data,
                                 headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, response.read(), response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), exc.headers.get("Content-Type", "")


try:
    thread.start()
    status, html, content_type = request("/")
    assert status == 200 and content_type.startswith("text/html")
    page = html.decode()
    assert "大家的日语初级 2" in page and "225首" in page

    status, raw, _ = request("/api/state")
    state = json.loads(raw)
    assert status == 200 and state["web_only"] is True
    assert len(state["tracks"]) == 9

    # A browser-only lesson change must not stop Music/AirPlay or touch a device.
    with patch.object(bridge.HOST_PLAYER, "stop", side_effect=AssertionError("host audio touched")):
        status, raw, _ = request("/api/esp/lesson", {"lesson": 50})
    assert status == 200 and json.loads(raw)["lesson"] == 50
    status, raw, _ = request("/api/state")
    state = json.loads(raw)
    assert state["lesson"] == 50 and len(state["tracks"]) == 9
    assert state["tracks"][0]["index"] == 217 and state["tracks"][-1]["index"] == 225

    for index in (1, 225):
        status, audio, content_type = request(f"/api/audio/{index}.mp3")
        assert status == 200 and content_type == "audio/mpeg"
        track = get_track_by_index(index)
        assert audio == get_track_path(track).read_bytes()

    status, raw, _ = request("/api/airplay")
    assert status == 200 and json.loads(raw) == {
        "ok": True, "items": [], "uid": "", "web_only": True,
    }
    for route in ("airplay", "bt", "ab", "activate", "badge", "deploy"):
        status, raw, _ = request(f"/api/esp/{route}", {})
        assert status == 409, (route, status, raw)
        assert json.loads(raw)["error"] == "web_only_mode"
finally:
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)
    assert not thread.is_alive()
    for path, content in saved_files.items():
        if content is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(content)

print(json.dumps({"ok": True, "web_only": True, "lesson_switch": 50,
                  "audio_routes": [1, 225], "hardware_routes_rejected": 6,
                  "bluetooth_startup_queries": 0, "server_stopped": True}, ensure_ascii=False))
