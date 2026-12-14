"""Exercise the standalone Elementary 2 web UI without a browser or ESP32."""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "host/bridge.py").read_text(encoding="utf-8")
match = re.search(r"<script>\n(?P<script>.*?)\n</script>", source, re.S)
assert match, "Web script not found"

harness = r"""
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const script = fs.readFileSync(process.argv[2], 'utf8');

const dynamicDeviceOnly = [];
function element(id = '') {
  return {
    id, children: [], value: '', textContent: '', className: '',
    _innerHTML: '',
    get innerHTML() { return this._innerHTML; },
    set innerHTML(value) {
      this._innerHTML = value;
      if (value === '') this.children = [];
      if (value.includes('class="primary device-only"')) dynamicDeviceOnly.push(element());
    },
    hidden: false, src: '', currentTime: 0, playCount: 0, listeners: {},
    appendChild(child) { this.children.push(child); },
    replaceChildren() { this.children = []; },
    addEventListener(name, callback) { this.listeners[name] = callback; },
    play() { this.playCount += 1; return Promise.resolve(); },
  };
}
const ids = ['webAudio', 'inA', 'inB', 'lessonGrid', 'trackList', 'summaryBox',
  'nowPlayingTitle', 'airplayOutputs', 'airplayResult'];
const elements = Object.fromEntries(ids.map(id => [id, element(id)]));
elements.inA.value = '0';
elements.inB.value = '12';
const deviceOnly = [element(), element(), element()];
let lesson = 26;
let postedLesson = null;
function lessonTracks(n) {
  const first = (n - 26) * 9 + 1;
  return Array.from({length: 9}, (_, offset) => ({
    index: first + offset,
    title: `第${n}课 音轨${offset + 1}`,
    section: '测试', duration: 30,
  }));
}
const context = {
  console,
  Option: function(name, value) { this.name = name; this.value = value; },
  document: {
    getElementById(id) { return elements[id] || (elements[id] = element(id)); },
    querySelectorAll(selector) { return selector === '.device-only' ? [...deviceOnly, ...dynamicDeviceOnly] : []; },
    createElement(tag) { return element(tag); },
  },
  setInterval() { return 1; },
  fetch: async (url, options = {}) => {
    if (url === '/api/esp/lesson') {
      postedLesson = JSON.parse(options.body).lesson;
      lesson = postedLesson;
      return {json: async () => ({ok: true, lesson})};
    }
    assert.equal(url, '/api/state');
    return {json: async () => ({
      ok: true, web_only: true, lesson, tracks: lessonTracks(lesson), summary: {},
    })};
  },
};
vm.createContext(context);
vm.runInContext(script, context);
const value = name => vm.runInContext(name, context);

(async () => {
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(elements.lessonGrid.children.length, 25);
  assert.equal(elements.lessonGrid.children[0].textContent, '第26课');
  assert.equal(elements.lessonGrid.children[24].textContent, '第50课');
  assert.equal(elements.trackList.children.length, 9);
  assert.equal(dynamicDeviceOnly.length, 9);
  assert.ok(deviceOnly.every(el => el.hidden));
  assert.ok(dynamicDeviceOnly.every(el => el.hidden));

  await context.selectLesson(50);
  assert.equal(postedLesson, 50);
  assert.equal(value('currentLesson'), 50);
  assert.equal(value('currentTrackIndex'), 217);
  assert.equal(value('tracks').length, 9);
  assert.equal(value('tracks')[8].index, 225);
  assert.equal(dynamicDeviceOnly.length, 18);
  assert.ok(dynamicDeviceOnly.slice(-9).every(el => el.hidden));
  assert.equal(elements.lessonGrid.children[24].className, 'active');

  context.playWebTrack(value('tracks')[8]);
  assert.equal(dynamicDeviceOnly.length, 27);
  assert.ok(dynamicDeviceOnly.slice(-9).every(el => el.hidden));
  assert.equal(value('currentTrackIndex'), 225);
  assert.equal(elements.webAudio.src, '/api/audio/225.mp3');
  assert.match(elements.nowPlayingTitle.textContent, /第50课 音轨9/);

  elements.webAudio.currentTime = 7.6;
  context.markWebA();
  assert.equal(elements.inA.value, 7);
  elements.webAudio.currentTime = 13.2;
  context.markWebB();
  assert.equal(elements.inB.value, 14);
  assert.equal(value('webLoop'), true);
  elements.inA.value = '3';
  elements.inB.value = '5';
  elements.webAudio.currentTime = 5.1;
  const playsBefore = elements.webAudio.playCount;
  elements.webAudio.listeners.timeupdate();
  assert.equal(elements.webAudio.currentTime, 3);
  assert.equal(elements.webAudio.playCount, playsBefore + 1);
  console.log('Web UI: L26-L50, 9 tracks per lesson, tracks 1/225, web-only controls and AB loop OK');
})().catch(error => { console.error(error); process.exitCode = 1; });
"""

with tempfile.TemporaryDirectory(dir=ROOT / "evidence") as tmp:
    tmp_path = Path(tmp)
    script_path = tmp_path / "bridge-ui.js"
    harness_path = tmp_path / "check.cjs"
    script_path.write_text(match.group("script"), encoding="utf-8")
    harness_path.write_text(harness, encoding="utf-8")
    subprocess.run(["node", str(harness_path), str(script_path)], cwd=ROOT, check=True)

print(json.dumps({"ok": True, "lessons": 25, "tracks_per_lesson": 9,
                  "first_track": 1, "last_track": 225, "ab_loop": True}, ensure_ascii=False))
