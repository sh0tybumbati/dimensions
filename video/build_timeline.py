"""Measure each narration clip, lay the beats out in time, write timeline.json and mix narration.wav.
Each beat's [a,b] scroll range (read from ../index.html) is stretched over its clip, so the scene's own
animation phases stay locked to what is being said."""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
LEAD = 0.4      # s of picture before the voice starts on each beat (lets the text fade in)
TAIL = 0.3      # s of hold after the voice ends
MINP = 12.0     # a beat covering the full chapter would last this long; shorter beats scale down
FADE = 0.45     # s of black at the start and end of each chapter
END_HOLD = 1.2  # extra hold on the last beat of the last chapter

html = open(os.path.join(HERE, '..', 'index.html')).read()
nar = json.load(open(os.path.join(HERE, 'narration.json')))
def dur(path):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]).decode())

chapters, segs, voice, t = [], [], [], 0.0
for m in re.finditer(r'<section class="chapter" data-id="(\w+)".*?</section>', html, re.S):
    cid = m.group(1)
    beats = [(float(a), float(b)) for a, b in re.findall(r'class="beat[^"]*" data-a="([\d.]+)" data-b="([\d.]+)"', m.group(0))]
    assert len(beats) == len(nar[cid]), (cid, len(beats), len(nar[cid]))
    c0 = t
    for i, (a, b) in enumerate(beats):
        d = dur(os.path.join(HERE, 'audio', f'{cid}_{i}.mp3'))
        last = i == len(beats) - 1
        seg = max(LEAD + d + TAIL, (min(b, 1.0) - a) * MINP)
        if last: seg += END_HOLD if cid == 'finale' else 0.4
        segs.append(dict(ch=cid, i=i, t0=round(t, 3), t1=round(t + seg, 3), a=a, b=min(b, 1.0)))
        voice.append((f'audio/{cid}_{i}.mp3', round(t + LEAD, 3)))
        t += seg
    chapters.append(dict(id=cid, t0=round(c0, 3), t1=round(t, 3)))
json.dump(dict(fps=FPS, total=round(t, 3), fade=FADE, chapters=chapters, segs=segs), open(os.path.join(HERE, 'timeline.json'), 'w'), indent=1)
# mix: every clip delayed to its start, summed
cmd = ['ffmpeg', '-v', 'error', '-y']
for f, _ in voice: cmd += ['-i', os.path.join(HERE, f)]
fl = ''.join(f'[{k}:a]adelay={int(s*1000)}|{int(s*1000)},apad[a{k}];' for k, (_, s) in enumerate(voice))
fl += ''.join(f'[a{k}]' for k in range(len(voice))) + f'amix=inputs={len(voice)}:normalize=0:duration=longest,atrim=0:{t:.3f},loudnorm=I=-16:TP=-1.5:LRA=9[o]'
cmd += ['-filter_complex', fl, '-map', '[o]', '-ar', '48000', os.path.join(HERE, 'narration.wav')]
subprocess.run(cmd, check=True)
print(f'{t:.1f} s total ({t/60:.2f} min), {int(t*FPS)} frames')
for c in chapters: print(f"  {c['id']:9s} {c['t0']:6.1f} -> {c['t1']:6.1f}")

# music bed: fade in/out, sits ~12-15 dB under the voice and ducks further while he speaks
bed = os.path.join(HERE, 'music', 'bed.mp3')
if os.path.exists(bed):
    fl = (f'[1:a]atrim=0:{t:.3f},asetpts=PTS-STARTPTS,volume=1.8,afade=t=in:d=3,afade=t=out:st={t-5:.3f}:d=5[m];'
          '[0:a]asplit=2[v][sc];[m][sc]sidechaincompress=threshold=0.02:ratio=4:attack=40:release=700[d];'
          '[v][d]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95[o]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(HERE, 'narration.wav'), '-i', bed, '-filter_complex', fl,
                    '-map', '[o]', '-ar', '48000', os.path.join(HERE, 'mix.wav')], check=True)
    print('mixed with music -> mix.wav')
