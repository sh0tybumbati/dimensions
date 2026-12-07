"""Compose an instrumental bed with the ElevenLabs music API -> music/bed.mp3 (cached)."""
import json, os, sys, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__))
key = next(l.split('=', 1)[1].strip().strip('"\'') for l in open(os.path.join(HERE, '..', '..', 'draco-short', '.env')) if l.startswith('ELEVENLABS_API_KEY'))
MS = int(sys.argv[1]) if len(sys.argv) > 1 else 315000
PROMPT = ("Instrumental underscore for a narrated science explainer with an eerie mid-century suspense feel. Very sparse and slow: "
          "low sustained strings, a faint wavering theremin, soft muted brass swells, occasional distant piano notes, long silences. "
          "Mysterious and contemplative, never loud, no drums, no melody that competes with a speaking voice, no vocals. Quiet enough to sit under narration.")
body = {"prompt": PROMPT, "music_length_ms": MS, "force_instrumental": True}
req = urllib.request.Request("https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128", data=json.dumps(body).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"})
try: data = urllib.request.urlopen(req, timeout=600).read()
except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code} {e.read()[:400]}")
open(os.path.join(HERE, 'music', 'bed.mp3'), 'wb').write(data); print('ok', len(data))
