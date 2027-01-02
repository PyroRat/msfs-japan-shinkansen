"""Announcements of the stations with two voices of ElevenLabs: first Japanese, then English, both in one file, so they can never overlap.
usage: ansagen_elevenlabs.py stimmen                     lists female voices for both languages, with a link to listen
       ansagen_elevenlabs.py machen JA_VOICE EN_VOICE [name ...]     writes wav/ansage_<name>.wav (all, or only those named); then tonbank.py
       ansagen_elevenlabs.py test JA_VOICE EN_VOICE      all stations and as many parts as fit into 200 sounds together with the rest
       ansagen_elevenlabs.py teile JA_VOICE EN_VOICE [number]      writes wav/teil_*.wav, the parts for announcements of certain trains (the most important ones, or all)
       ansagen_elevenlabs.py zuege n700s_fahrplan.txt     reads from the timetable which trains, tracks and stations occur -> zuege.txt
       ansagen_elevenlabs.py texte                       shows the texts and the number of characters, costs nothing
The key is asked for and not stored (or taken from the environment variable ELEVENLABS_API_KEY). Spoken parts are kept in klang/elevenlabs/, so a second run costs nothing. Needs numpy and scipy."""
import base64, getpass, hashlib, json, os, re, subprocess, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, fftconvolve, sosfilt
HERE = Path(__file__).resolve().parent; RAW = HERE / 'elevenlabs'; SR = 32000; API = 'https://api.elevenlabs.io/v1/'; MODEL = 'eleven_v3'
STATIONS = dict(tokyo=('東京', 'Tokyo'), shinagawa=('品川', 'Shinagawa'), shinyokohama=('新横浜', 'Shin-Yokohama'), odawara=('小田原', 'Odawara'), atami=('熱海', 'Atami'), mishima=('三島', 'Mishima'), shinfuji=('新富士', 'Shin-Fuji'), shizuoka=('静岡', 'Shizuoka'),
                kakegawa=('掛川', 'Kakegawa'), hamamatsu=('浜松', 'Hamamatsu'), toyohashi=('豊橋', 'Toyohashi'), mikawaanjo=('三河安城', 'Mikawa-Anjo'), nagoya=('名古屋', 'Nagoya'), gifuhashima=('岐阜羽島', 'Gifu-Hashima'), maibara=('まいばら', 'Maibara'), kyoto=('京都', 'Kyoto'),
                shinosaka=('新大阪', 'Shin-Osaka'), ueno=('上野', 'Ueno'), omiya=('大宮', 'Omiya'), shinkobe=('新神戸', 'Shin-Kobe'), nishiakashi=('西明石', 'Nishi-Akashi'), himeji=('姫路', 'Himeji'), aioi=('あいおい', 'Aioi'), okayama=('岡山', 'Okayama'), shinkurashiki=('新倉敷', 'Shin-Kurashiki'),
                fukuyama=('福山', 'Fukuyama'), shinonomichi=('新尾道', 'Shin-Onomichi'), mihara=('みはら', 'Mihara'), higashihiroshima=('東広島', 'Higashi-Hiroshima'), hiroshima=('広島', 'Hiroshima'), shiniwakuni=('新岩国', 'Shin-Iwakuni'), tokuyama=('徳山', 'Tokuyama'),
                shinyamaguchi=('新山口', 'Shin-Yamaguchi'), asa=('あさ', 'Asa'), shinshimonoseki=('新下関', 'Shin-Shimonoseki'), kokura=('小倉', 'Kokura'), hakata=('博多', 'Hakata'))
TEXT = {'einfahrt': ('まもなく、列車がまいります。危ないですから、黄色い線の内側まで、お下がりください。', 'A train is arriving. For your safety, please stand behind the yellow line.'),
        'durchfahrt': ('まもなく、列車が通過いたします。危ないですから、黄色い線の内側まで、お下がりください。', 'A train is passing through. For your safety, please stand behind the yellow line.'),
        'tueren': ('ドアが閉まります。ご注意ください。', 'The doors are closing. Please stand clear.')}
TEXT |= {k: (f'{j}、{j}です。|ご乗車、ありがとうございました。お忘れ物のないよう、ご注意ください。', f'{e}. This is {e}.|Thank you for travelling with us. Please make sure you have all your belongings.') for k, (j, e) in STATIONS.items()}
KEY = ''
def ask():                                                        # Ctrl+V reaches the hidden prompt of Windows only as a control character, then the text comes from the clipboard
    k = os.environ.get('ELEVENLABS_API_KEY', '') or getpass.getpass('ElevenLabs API-Key einfügen und Enter drücken (bleibt unsichtbar, wird nicht gespeichert): ')
    if '\x16' in k: k = subprocess.run(['powershell', '-NoProfile', '-Command', 'Get-Clipboard -Raw'], capture_output=True, text=True, errors='replace').stdout
    k = re.sub(r'\s', '', k)
    if not re.fullmatch(r'[A-Za-z0-9_-]{20,200}', k): sys.exit(f'Das sieht nicht nach einem API-Key aus ({len(k)} Zeichen gelesen). Bitte den Key bei ElevenLabs neu kopieren und noch einmal starten.')
    return k
def call(path, body=None):
    global KEY
    KEY = KEY or ask()
    q = urllib.request.Request(API + path, None if body is None else json.dumps(body).encode(), {'xi-api-key': KEY, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(q, timeout=90) as r: return r.read()
    except urllib.error.HTTPError as e: 
        m = e.read().decode(errors='replace'); why = 'Der Key ist falsch oder gelöscht.' if 'invalid_api_key' in m else 'Dem Key fehlt ein Recht: bei ElevenLabs Text to Speech und Voices (lesen) erlauben.' if 'missing_permissions' in m else ''
        sys.exit(f'ElevenLabs lehnt ab ({e.code}). {why}\n{m[:400]}')
    except urllib.error.URLError as e: sys.exit(f'ElevenLabs nicht erreichbar: {e.reason}')
# Single Japanese names sound chopped, each like the end of a sentence. So they are spoken as one list and cut apart at the commas, by the times that ElevenLabs sends along.
LISTED = {}
def listed(names, end):
    s = '途中、' + ''.join(n + '、' for n in names) + end + 'に停まります。'
    for i, x in enumerate(re.findall('[^、]+[、]|[^、]+$', s)): LISTED.setdefault(x, (s, i))
_j = [v[0] for v in STATIONS.values()]
for _i in range(0, len(_j), 8): listed(_j[_i:_i + 8], '広島' if _i == 0 else '小倉')
for _n in _j: listed(['名古屋'], _n)
def cut(voice, sentence, k):
    f = RAW / f'liste_{hashlib.sha256(f"{MODEL}|{voice}|{sentence}".encode()).hexdigest()[:20]}.json'
    if not f.exists():
        d = json.loads(call(f'text-to-speech/{urllib.parse.quote(voice, safe="")}/with-timestamps?output_format=pcm_32000', {'text': sentence, 'model_id': MODEL, 'language_code': 'ja', 'seed': 7})); RAW.mkdir(exist_ok=True); f.write_text(json.dumps(d), 'utf-8')
    d = json.loads(f.read_text('utf-8')); x = np.frombuffer(base64.b64decode(d['audio_base64']), '<i2') / 32768; x = x / np.sqrt((x[np.abs(x) > .02] ** 2).mean()) * .1; al = d.get('alignment') or {}; ch = al.get('characters') or []
    if ''.join(ch) != sentence: sys.exit('ElevenLabs schickt zu dieser Aufzählung keine passenden Zeiten: ' + sentence)
    marks = [0.]; n = SR // 50; e = np.convolve(x ** 2, np.ones(n) / n, 'same')
    for i, c in enumerate(ch):                                    # the quietest place around each comma
        if c == '、': a = int(max(al['character_start_times_seconds'][i] - .08, marks[-1]) * SR); b = int((al['character_end_times_seconds'][i] + .08) * SR); marks.append((a + int(np.argmin(e[a:max(b, a + 1)]))) / SR)
    y = x[int(marks[k] * SR):int(marks[k + 1] * SR) if k + 1 < len(marks) else len(x)].copy(); on = np.flatnonzero(np.abs(y) > .012)
    if len(on) < SR // 20: sys.exit(f'Teil {k} der Aufzählung ist leer: {sentence}')
    runs = np.split(on, np.flatnonzero(np.diff(on) > .2 * SR) + 1); on = max(runs, key=len)      # a breath after a pause does not belong to the name
    y = y[max(0, on[0] - 300):on[-1] + 600]; r = SR // 200; y[:r] *= np.linspace(0, 1, r); y[-r:] *= np.linspace(1, 0, r); return y
def even(x, text):                                                # pauses of the voice: none longer than .45 s; where the text has no comma or full stop inside, only the longest stretch of speech counts
    n = SR // 50; on = np.flatnonzero(np.sqrt(np.convolve(x ** 2, np.ones(n) / n, 'same')) > .008)
    if not len(on): return x
    runs = [(r[0], r[-1]) for r in np.split(on, np.flatnonzero(np.diff(on) > .45 * SR) + 1)]
    if len(runs) > 1 and not re.search(r'[、。.,].', text): runs = [max(runs, key=lambda r: r[1] - r[0])]
    k = int(.22 * SR); out = []
    for i, (a, b) in enumerate(runs): y = x[max(0, a - (k if i else 300)):b + (k if i + 1 < len(runs) else 600)].copy(); r = SR // 200; y[:r] *= np.linspace(0, 1, r); y[-r:] *= np.linspace(1, 0, r); out.append(y)
    return np.concatenate(out)
def speak(voice, lang, text):                                     # one spoken part, from the folder if it was made before
    if lang == 'ja' and text in LISTED: return cut(voice, *LISTED[text])
    f = RAW / f'{lang}_{hashlib.sha256(f"{MODEL}|{voice}|{text}".encode()).hexdigest()[:20]}.pcm'
    if not f.exists():
        data = call(f'text-to-speech/{urllib.parse.quote(voice, safe="")}?output_format=pcm_32000', {'text': text, 'model_id': MODEL, 'language_code': lang, 'seed': 7})
        if len(data) < SR // 10 or len(data) % 2: sys.exit(f'Unbrauchbare Antwort für: {text}')
        RAW.mkdir(exist_ok=True); f.write_bytes(data)
    x = np.frombuffer(f.read_bytes(), '<i2') / 32768; on = np.flatnonzero(np.abs(x) > .01)
    if not len(on): sys.exit(f'Nur Stille für: {text}')
    x = x[max(0, on[0] - 300):on[-1] + 1200]; return even(x / np.sqrt((x[np.abs(x) > .02] ** 2).mean()) * .1, text)       # both voices equally loud
def hall(x):                                                      # loudspeaker and hall of a station
    r = np.random.default_rng(7); x = sosfilt(butter(2, [220, 7000], 'band', fs=SR, output='sos'), x); t = np.arange(int(.9 * SR)) / SR; ir = r.standard_normal(len(t)) * np.exp(-t * 7.5) * (t > .012); ir *= .38 / np.sqrt((ir ** 2).sum()); ir[0] = 1; return fftconvolve(x, ir)
def make(name, ja, en):                                           # "|" in a text: spoken apart, because the second half is the same for all stations
    say = lambda v, l, s: np.concatenate([y for k in s.split('|') for y in (speak(v, l, k), np.zeros(int(.5 * SR)))]); j, e = TEXT[name]; x = hall(np.r_[say(ja, 'ja', j), np.zeros(int(.3 * SR)), say(en, 'en', e)]); x *= .175 / np.sqrt((x[np.abs(x) > .02] ** 2).mean()); x = np.tanh(x / .9) * .9
    wavfile.write(HERE / f'wav/ansage_{name}.wav', SR, (x * 32767).astype('int16')); print(f'{name:20}{len(x) / SR:6.1f} s', flush=True)
# Announcements of a certain train are put together by the module (drive/stations.h) from parts, so that a part serves many trains: wav/teil_<name>.wav
TRAIN = dict(nozomi='のぞみ', hikari='ひかり', kodama='こだま', mizuho='みずほ', sakura='さくら', tsubame='つばめ', hayabusa='はやぶさ', yamabiko='やまびこ', nasuno='なすの')
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); TENS = dict(zip(range(2, 6), 'twenty thirty forty fifty'.split()))
words = lambda n: ONES[n] if n < 20 else TENS[n // 10] + ('-' + ONES[n % 10] if n % 10 else '')
def timetable():                                                  # klang/zuege.txt: what is needed, made from drive/run/n700s_fahrplan.txt by "zuege"
    return [l.split() for l in (HERE / 'zuege.txt').read_text('utf-8').splitlines() if l and l[0] != '#']
def parts():                                                      # name -> language, text. The order is that of importance: a test version takes the first ones
    P = {}; R = timetable(); of = lambda k: [r[1:] for r in R if r[0] == k]
    def ja(n, x): P['ja_' + n] = ('ja', x)
    def en(n, x): P['en_' + n] = ('en', x)
    def train(k, no=''): ja(f'zug_{k}' + (f'_{no}' if no else ''), f'{TRAIN[k]}、{no}号、' if no else f'{TRAIN[k]}号、'); en(f'zug_{k}' + (f'_{no}' if no else ''), f'The {k.title()} {no},' if no else f'The {k.title()},')
    def to(s): j, e = STATIONS[s]; ja('kommt_' + s, j + '行きがまいります。'); ja('faehrt_' + s, j + '行きが発車いたします。'); ja('ist_' + s, j + '行きです。'); en('nach_' + s, f'bound for {e},')
    def track(g): ja(f'an_{g}', f'まもなく、{g}番線に、'); ja(f'ab_{g}', f'{g}番線から、'); en(f'an_{g}', f'will soon arrive at Track {g}.'); en(f'ab_{g}', f'is now departing from Track {g}.'); en(f'naechster_{g}', f'The next train to depart from Track {g} will be')
    def call(s): ja('ort_' + s, STATIONS[s][0] + '、'); en('ort_' + s, STATIONS[s][1] + ',')
    def final(s): ja('letzter_' + s, STATIONS[s][0] + 'に停まります。'); en('letzter_' + s, STATIONS[s][1] + '.')
    def hour(h): ja(f'h_{h}', f'{h}時'); en(f'h_{h}', f'departing at {words(h)}')
    def minute(m): ja(f'm_{m}', f'{m}分発、' if m else 'ちょうど発、'); en(f'm_{m}', (words(m) if m > 9 else 'oh ' + words(m) if m else "o'clock") + '.')
    ja('an', 'まもなく、'); ja('gelb', '危ないですから、黄色い点字ブロックまでお下がりください。'); ja('tueren', 'ドアが閉まります。ご注意ください。'); ja('kommt_ende', '当駅止まりの電車がまいります。'); en('achtung', 'Your attention, please.'); en('gelb', 'For your safety, please stand behind the yellow tactile paving.'); en('tueren', 'Please be careful of the closing doors.'); en('nach_ende', 'terminating here,'); en('an', 'will soon arrive.'); en('ab', 'is now departing.')
    for n, j, e, c in (('nozomi', '1号車と2号車', 'cars 1 and 2', 16), ('hikari', '1号車から5号車', 'cars 1 through 5', 16), ('16', '', '', 16), ('10', '', '', 10)): ja('wagen_' + n, f'この電車は、{c}両編成です。' + (f'自由席は、{j}です。' if j else '')); en('wagen_' + n, f'This train consists of {c} cars.' + (f' Non-reserved seats are available in {e}.' if e else ''))      # cars without reservation, only where the railway states them
    ja('danke', '本日も、新幹線をご利用くださいまして、ありがとうございます。'); ja('naechster', '次に発車いたします電車は、'); en('danke', 'Thank you for using the Shinkansen.'); en('naechster', 'The next train to depart will be')
    for k in 'nozomi hikari kodama hayabusa yamabiko nasuno'.split(): train(k)
    for g in range(14, 24): track(g)                              # Tokyo
    for (s,) in of('ziel'): to(s)
    ja('halt', '途中、'); en('halt', 'This train will stop at'); en('und', 'and')
    for k in TRAIN: train(k)                                      # from here on all the rest, for the version without a limit
    for (g,) in of('gleis'): track(g)
    for (s,) in of('ziel'): to(s)
    for (s,) in of('halt'): call(s)
    for (s,) in of('letzter'): final(s)
    for (h,) in of('stunde'): hour(int(h))
    for m in range(60): minute(m)
    for k, no in of('zug'): train(k, no)
    return P
def trains(file):                                                 # the part of the timetable that matters here
    K = list(TRAIN); M = [k for k in STATIONS if k not in ('ueno', 'omiya')]; O = ['tokyo', 'ueno', 'omiya']; T = [M, M[::-1], O, O[::-1]]; D = dict(gleis=set(), ziel={}, halt=set(), letzter=set(), stunde=set(), zug={})
    for l in open(file, encoding='utf-8'):
        p = l.split()
        if not p or p[0] != 'T' or int(p[3]) >= len(K): continue
        d = int(p[2]); c = [x.split(':') for x in p[5:] if x[0] not in '<>-' and x.count(':') == 4]; D['zug'][K[int(p[3])], p[4]] = D['zug'].get((K[int(p[3])], p[4]), 0) + len(c); z = T[d][int(c[-1][0])]; D['ziel'][z] = D['ziel'].get(z, 0) + len(c); D['halt'] |= {T[d][int(x[0])] for x in c[1:-2]}; D['gleis'] |= {int(x[3]) for x in c if x[3] != '0'}; D['stunde'] |= {int(float(x[2])) // 3600 % 24 for x in c}
        if len(c) > 2: D['letzter'].add(T[d][int(c[-2][0])])
    o = ['# made by "ansagen_elevenlabs.py zuege", frequent ones first']
    for k, v in D.items(): o += [f'{k} {a} {b}' for a, b in sorted(v, key=lambda x: -v[x])] if k == 'zug' else [f'{k} {x}' for x in sorted(v, key=lambda x: -v[x] if k == 'ziel' else x)]
    (HERE / 'zuege.txt').write_text('\n'.join(o) + '\n', 'utf-8'); print({k: len(v) for k, v in D.items()})
def costly(ja, en):                                               # the same for the announcements of the stations
    need = {(l, s) for x in TEXT.values() for l, v in zip(('ja', 'en'), x) for s in v.split('|')}; return sum(len(s) for l, s in need if not (RAW / f'{l}_{hashlib.sha256(f"{MODEL}|{ja if l == "ja" else en}|{s}".encode()).hexdigest()[:20]}.pcm').exists())
def cost(ja, en, names):                                          # characters that still have to be paid
    P = parts(); need = {}
    for n in names:
        l, t = P[n]; voice = ja if l == 'ja' else en; s, f = (LISTED[t][0], 'liste') if l == 'ja' and t in LISTED else (t, l); g = RAW / f'{f}_{hashlib.sha256(f"{MODEL}|{voice}|{s}".encode()).hexdigest()[:20]}{".json" if f == "liste" else ".pcm"}'
        if not g.exists(): need[g] = len(s)
    return sum(need.values())
def write(ja, en, names):
    P = parts(); print(f'{len(names)} Satzteile, noch {cost(ja, en, names)} Zeichen zu bezahlen', flush=True)
    for f in (HERE / 'wav').glob('teil_*.wav'): f.unlink() if f.stem[5:] not in names else None
    for i, n in enumerate(names):
        l, t = P[n]; x = speak(ja if l == 'ja' else en, l, t); d = len(x); x = hall(np.r_[x, np.zeros(SR // 2)])[:d + SR // 2]; r = SR // 10; x[-r:] *= np.linspace(1, 0, r); x *= .175 / .1      # the half second of echo after each part is known to drive/stations.h
        wavfile.write(HERE / f'wav/teil_{n}.wav', SR, (np.tanh(x / .9) * .9 * 32767).astype('int16'))
        if i % 20 == 19 or i + 1 == len(names): print(f'{i + 1} von {len(names)}', flush=True)
def voices():
    for lang, title in (('ja', 'Japanisch'), ('en', 'Englisch')):
        print(f'\n== {title}, weiblich ==')
        for v in json.loads(call('shared-voices?' + urllib.parse.urlencode(dict(language=lang, gender='female', page_size=15, sort='usage_character_count_1y'))))['voices']:
            print(f"{v['voice_id']}  {v['name'][:44]:44} {v.get('use_case') or '':24} {'' if v.get('free_users_allowed') else '[nur bezahlt] '}{v.get('preview_url') or ''}")
def main():
    a = sys.argv[1:]; m = a[0] if a else ''
    if m == 'stimmen': voices()
    elif m == 'test' and len(a) == 3:
        n = list(parts())[:140]; print(f'Zusammen noch {costly(*a[1:]) + cost(*a[1:], n)} Zeichen', flush=True)
        for k in TEXT: make(k, a[1], a[2])
        write(a[1], a[2], n); print('Fertig')
    elif m == 'zuege' and len(a) == 2: trains(a[1])
    elif m == 'teile' and len(a) in (3, 4): write(a[1], a[2], list(parts())[:int(a[3]) if len(a) == 4 else None])
    elif m == 'texte':
        for n, t in TEXT.items(): print(f'{n}\n  {t[0]}\n  {t[1]}')
        print(f'\n{len(TEXT)} Ansagen, {sum(len(x) for t in TEXT.values() for x in t)} Zeichen')
    elif m == 'machen' and len(a) >= 3:
        names = a[3:] or list(TEXT); bad = [n for n in names if n not in TEXT]
        if bad: sys.exit('Unbekannt: ' + ' '.join(bad))
        for n in names: make(n, a[1], a[2])
    else: print(__doc__)
if __name__ == '__main__': main()
