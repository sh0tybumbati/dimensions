# Video render

Turns the explainer into a narrated video by rendering `../index.html` frame by frame in headless Chromium.
Nothing here is part of the live page.

- `narration.json`: one spoken line per on-screen beat (40 beats, in page order).
- `tts.py VOICE_ID`: records each line with ElevenLabs into `audio/` (cached; delete a clip to re-record it). The key is read from `ELEVENLABS_API_KEY` in `../../draco-short/.env`; change the path at the top if yours lives elsewhere. Narrator used: Callum, `N2lVS1w4EtoT3dr4eOWO`.
- `music.py`: composes an instrumental bed into `music/bed.mp3` with the ElevenLabs music API.
- `build_timeline.py`: measures each clip, stretches each beat's scroll range over its clip, writes `timeline.json`, and mixes `narration.wav` and `mix.wav` (music ducks under the voice).
- `render.mjs OUTDIR`: renders every frame. `W=540 H=960 DSF=2` gives 1080x1920 portrait; the default is 1920x1080. Pass seconds after OUTDIR for stills.

```
npm install
python3 build_timeline.py
node render.mjs frames
ffmpeg -framerate 30 -i frames/f%06d.jpg -i mix.wav -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -shortest dimensions.mp4
```

The recorded clips and the music bed are committed, so the video can be re-rendered without spending credits. The finished videos are not.
