"""Darmowy lektor (Google Translate TTS, pl) + szacowane czasy słów.
Użycie: python3 tts.py nazwa "tekst" -> nazwa_voice.mp3, nazwa_words.json"""
import json, re, subprocess, sys, time, urllib.parse, urllib.request, os, tempfile

TEMPO = 1.12
GAP = 0.16


def fetch(text, out):
    url = 'https://translate.googleapis.com/translate_tts?ie=UTF-8&tl=' + os.environ.get('TTS_LANG','pl') + '&client=tw-ob&q=' + urllib.parse.quote(text)
    for i in range(4):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read()
            open(out, 'wb').write(data)
            return
        except Exception as e:
            print('retry', e); time.sleep(2 * (i + 1))
    raise SystemExit('tts failed')


def dur(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))


def main(name, text):
    sents = [s for s in re.split(r'(?<=[.!?])\s+', text.strip()) if s]
    tmp = tempfile.mkdtemp()
    parts, words, t = [], [], 0.0
    for i, s in enumerate(sents):
        assert len(s) < 200, s
        raw, wav = f'{tmp}/{i}.mp3', f'{tmp}/{i}.wav'
        fetch(s, raw)
        time.sleep(0.3)
        flt = ('silenceremove=start_periods=1:start_threshold=-45dB,areverse,'
               f'silenceremove=start_periods=1:start_threshold=-45dB,areverse,atempo={TEMPO}')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', raw, '-af', flt, '-ar', '44100', '-ac', '1', wav], check=True)
        d = dur(wav)
        toks = s.split()
        wts = [len(w) + 2 + (5 if w.endswith(('…', ',', ':')) else 0) for w in toks]
        # ostatnie słowo nie ma pauzy po sobie
        tot = sum(wts)
        c = t
        for w, k in zip(toks, wts):
            ln = d * k / tot
            words.append({'text': w, 'type': 'word', 'start': round(c, 3), 'end': round(c + ln * 0.85, 3)})
            c += ln
        parts.append(wav)
        t += d + GAP
    lst = f'{tmp}/list.txt'
    sil = f'{tmp}/sil.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', str(GAP), sil], check=True)
    with open(lst, 'w') as f:
        for p in parts:
            f.write(f"file '{p}'\nfile '{sil}'\n")
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-af', 'loudnorm=I=-16', '-ar', '44100',
                    '-c:a', 'libmp3lame', '-b:a', '160k', f'{name}_voice.mp3'], check=True)
    json.dump(words, open(f'{name}_words.json', 'w'), ensure_ascii=False)
    print(name, round(t, 2), 's,', len(words), 'słów')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
