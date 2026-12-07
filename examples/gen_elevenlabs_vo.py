"""
gen_elevenlabs_vo.py — Generates documentary narrator VO via ElevenLabs API
with exact character/word timestamps, saves 03_audio/ch00_cold_open/vo.mp3
and 03_audio/ch00_cold_open/words.json. Never prints API key.
"""

import os
import re
import json
import base64
import urllib.request
import urllib.error

PROJ = os.environ.get("DOC_PROJECT_DIR", os.getcwd())
KEY_PATH = os.path.join(PROJ, "03_audio", ".elevenlabs_key")
AUD = os.path.join(PROJ, "03_audio", "ch00_cold_open")

API_KEY = os.environ.get("ELEVENLABS_API_KEY") or (open(KEY_PATH).read().strip() if os.path.exists(KEY_PATH) else "")
if not API_KEY:
    raise SystemExit("Set ELEVENLABS_API_KEY or create 03_audio/.elevenlabs_key")

HEADERS = {
    "xi-api-key": API_KEY,
    "Content-Type": "application/json",
    "Accept": "application/json",
}

TEXT = (
    "Paris, 1911. This handyman is about to steal the Mona Lisa.\n\n"
    "No gun. No getaway car. Just a white workman's smock—and a Monday morning when the Louvre is closed.\n\n"
    "In less than ten minutes, he lifts Leonardo da Vinci's painting off four iron hooks, "
    "strips the heavy frame on a dark staircase, and walks straight out the front door.\n\n"
    "For twenty-four hours, nobody notices it's gone.\n\n"
    "When Paris finally sees the empty wall, the world goes mad.\n\n"
    "What nobody realizes yet is that this single theft is about to make the painting famous forever."
)

# Preferred calm, deep documentary narrator voices (in priority order)
PREFERRED = [
    ("Brian", "nPczCjzI2devNBz1zQrb"),
    ("George", "JBFqnCBsd6RMkjVDRZzb"),
    ("Daniel", "onwK4e9ZLuTAKqWW03F9"),
    ("Adam", "pNInz6obpgDQGcFmaJgB"),
    ("Bill", "pqHfZKP75CvOlQylNhV4"),
]

# Verify available voices on the account
chosen_name, chosen_id = PREFERRED[0]
try:
    req = urllib.request.Request("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": API_KEY})
    with urllib.request.urlopen(req, timeout=20) as r:
        vdata = json.loads(r.read().decode())
    avail = {v["name"].split(" - ")[0].strip(): v["voice_id"] for v in vdata.get("voices", [])}
    print(f"Found {len(avail)} voices on account.")
    for pname, pid in PREFERRED:
        if pname in avail:
            chosen_name, chosen_id = pname, avail[pname]
            break
    else:
        if vdata.get("voices"):
            v0 = vdata["voices"][0]
            chosen_name, chosen_id = v0["name"], v0["voice_id"]
except Exception as e:
    print(f"Voice list lookup fallback ({e}); using default {chosen_name}")

print(f"Selected documentary voice: {chosen_name} ({chosen_id})")

# Backup old placeholder VO once
old_vo = os.path.join(AUD, "vo.mp3")
bak_vo = os.path.join(AUD, "vo_macos_placeholder.mp3")
if os.path.exists(old_vo) and not os.path.exists(bak_vo):
    os.rename(old_vo, bak_vo)

payload = json.dumps({
    "text": TEXT,
    "model_id": "eleven_multilingual_v2",
    "voice_settings": {
        "stability": 0.48,
        "similarity_boost": 0.80,
        "style": 0.22,
        "use_speaker_boost": True,
    },
}).encode("utf-8")

url = f"https://api.elevenlabs.io/v1/text-to-speech/{chosen_id}/with-timestamps?output_format=mp3_44100_192"
req = urllib.request.Request(url, data=payload, headers=HEADERS, method="POST")
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        res = json.loads(r.read().decode())
except urllib.error.HTTPError as e:
    body = e.read().decode(errors="ignore")
    print(f"HTTP {e.code} error from ElevenLabs: {body[:400]}")
    raise SystemExit(1)

audio_bytes = base64.b64decode(res["audio_base64"])
with open(old_vo, "wb") as f:
    f.write(audio_bytes)

align = res.get("alignment") or res.get("normalized_alignment") or {}
chars = align.get("characters", [])
starts = align.get("character_start_times_seconds", [])
ends = align.get("character_end_times_seconds", [])

# Convert character-level timestamps into exact word-level timestamps
words = []
cur_w, cur_s, cur_e = "", None, None
for ch, s, e in zip(chars, starts, ends):
    if ch.isspace():
        if cur_w:
            words.append({"word": cur_w, "start": round(cur_s, 3), "end": round(cur_e, 3)})
            cur_w, cur_s, cur_e = "", None, None
    else:
        if cur_s is None:
            cur_s = s
        cur_w += ch
        cur_e = e
if cur_w:
    words.append({"word": cur_w, "start": round(cur_s, 3), "end": round(cur_e, 3)})

# Group words into clean readable subtitle clauses (splitting on sentence/comma punctuation)
clauses = []
buf, c_start, c_end = [], None, None
for w in words:
    if c_start is None:
        c_start = w["start"]
    buf.append(w["word"])
    c_end = w["end"]
    if w["word"].endswith((".", "!", "?", ",", "—")) and (len(buf) >= 3 or w["word"].endswith((".", "!", "?"))):
        clauses.append({"text": " ".join(buf), "start": round(c_start, 3), "end": round(c_end, 3)})
        buf, c_start, c_end = [], None, None
if buf:
    clauses.append({"text": " ".join(buf), "start": round(c_start, 3), "end": round(c_end, 3)})

dur = round(ends[-1] if ends else 37.5, 3)
out_json = os.path.join(AUD, "words.json")
with open(out_json, "w") as f:
    json.dump({
        "voice": f"ElevenLabs {chosen_name} ({chosen_id})",
        "model": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.48, "similarity_boost": 0.80, "style": 0.22, "use_speaker_boost": True},
        "duration_sec": dur,
        "alignment": "elevenlabs-character-timestamps",
        "clauses": clauses,
        "words": words,
    }, f, indent=2)

print(f"SUCCESS: Saved {old_vo} ({len(audio_bytes)//1024} KB), duration={dur}s, {len(words)} words, {len(clauses)} clauses")
for c in clauses:
    print(f"  [{c['start']:5.2f}s - {c['end']:5.2f}s] {c['text']}")
