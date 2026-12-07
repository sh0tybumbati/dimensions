"""Record narration.json beat by beat with ElevenLabs. Cached: delete audio/<id>.mp3 to re-record one line.
Usage: python3 -I tts.py [VOICE_ID]   (key is read from ../../draco-short/.env, never printed)"""
import json, os, sys, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(HERE, '..', '..', 'draco-short', '.env')
key = next(l.split('=', 1)[1].strip().strip('"\'') for l in open(ENV) if l.startswith('ELEVENLABS_API_KEY'))
VOICE = sys.argv[1] if len(sys.argv) > 1 else "KhpuFRhu6kfNvpalcYtz"
nar = json.load(open(os.path.join(HERE, 'narration.json')))
os.makedirs(os.path.join(HERE, 'audio'), exist_ok=True)
for ch, lines in nar.items():
    for i, s in enumerate(lines):
        out = os.path.join(HERE, 'audio', f'{ch}_{i}.mp3')
        if os.path.exists(out): continue
        body = {"text": s, "model_id": "eleven_multilingual_v2",
                "previous_text": lines[i-1] if i else None, "next_text": lines[i+1] if i+1 < len(lines) else None,
                "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "style": 0.35, "speed": 1.08, "use_speaker_boost": True}}
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
                                     data=json.dumps(body).encode(), headers={"xi-api-key": key, "Content-Type": "application/json"})
        try: data = urllib.request.urlopen(req).read()
        except urllib.error.HTTPError as e: sys.exit(f"{ch}_{i}: HTTP {e.code} {e.read()[:300]}")
        open(out, 'wb').write(data); print('rec', ch, i, s[:48], flush=True)
