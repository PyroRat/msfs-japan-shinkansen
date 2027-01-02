"""Train, door and station sounds out of the first sounds of this project (original/, made by formula) and free recordings (sources in CREDITS.txt).
usage: aufnahmen.py <folder with the recordings, mono 32 kHz>   -> wav/fahrt_*.wav, wav/zug_tuer_*.wav, wav/zug_druckluft.wav, wav/bahnsteigtuer.wav, wav/bahnsteigtor_zu.wav, wav/bahnhof_atmosphaere.wav
Files: bremst = 17209, tuer_neigezug = 349140, tuer_metro = 590144, tuer_wagen = 656608, tuer_luft = 275443, motor = 122189 (all freesound.org), e5 = video of Fukushima.
N700S: rolling noise and motors of original/, both following the speed. E5 and H5: bed of sound out of recordings. Both get real wheel beats of a braking train (cars of 25 m, bogies 17.5 m and axles 2.5 m apart)."""
import os, shutil, sys, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, find_peaks
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 32000; RNG = np.random.default_rng(3); AXLES = (0, 2.5, 17.5, 20.)
def src(n, a=0, b=None):
    sr, x = wavfile.read(f'{sys.argv[1]}/{n}.wav'); assert sr == SR; return x[int(a * SR):None if b is None else int(b * SR)] / 32768
def band(x, lo, hi): return sosfiltfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), x)
rms = lambda x: np.sqrt((x ** 2).mean()); db = lambda d: 10 ** (d / 20)
def own(n): sr, x = wavfile.read(f'{HERE}/original/{n}.wav'); assert sr == SR; x = x / 32768; return x / rms(x)
def even(x, sec=.3, k=.85):                                         # the same loudness all the time
    n = int(sec * SR); e = np.sqrt(np.convolve(np.pad(x ** 2, n, 'reflect'), np.ones(2 * n) / (2 * n), 'same')[n:-n]) + 1e-6; return x / (e / e.mean()) ** k
def grains(x, n, length=.7):                                        # endless bed out of random pieces, runs round at the end
    g = int(length * SR); h = g // 2; w = np.sqrt(np.hanning(g + 1)[:-1]); c = max(1, round(n / h)); out = np.zeros(n)
    for k in range(c): i = RNG.integers(0, len(x) - g); out[(round(k * n / c) + np.arange(g)) % n] += x[i:i + g] * w
    return out
def loop_at(x, rate):                                               # endless sound, played faster or slower for every sample; the seam is blended
    f = SR // 4; w = np.linspace(0, np.pi / 2, f); y = x[:-f].copy(); y[:f] = x[:f] * np.sin(w) + x[-f:] * np.cos(w); p = np.cumsum(rate) % len(y); k = p.astype(int); r = p - k; return y[k] * (1 - r) + y[(k + 1) % len(y)] * r
brake = src('bremst'); T0, T1 = 12., 35.3; hi = band(brake, 4000, 12000); n = 320; env = np.array([rms(hi[i:i + n]) for i in range(0, len(hi) - n, n)]); pk, _ = find_peaks(env, height=np.median(env[1100:3500]) * 3, distance=6); pk = pk * n / SR
quiet = np.concatenate([even(brake[int((a + .22) * SR):int((b - .05) * SR)], .1) for a, b in zip(pk, pk[1:]) if 20 < a < 34 and b - a > .75]); SLOW = band(quiet, 110, 6000); SLOW /= rms(SLOW)
beats = []
for t in (27.05, 29.49, 30.57, 33.05, 34.12):
    y = band(brake[int((t - .03) * SR):int((t + .27) * SR)], 90, 9000); y *= np.minimum(1, np.arange(len(y)) / (.02 * SR)) * np.exp(-np.maximum(0, np.arange(len(y)) / SR - .06) * 16); beats.append(y / np.abs(y).max())
def fast(name, a, b): x = band(even(src(name, a, b)), 120, 5200); return x / rms(x)
FAST = fast('e5', 5., 7.9)
ROLL, MOTOR, CONVERTER, BRAKE = own('zug_rollen'), own('zug_motor'), own('zug_umrichter'), own('zug_bremse')
def train(kind, v, loop):                                           # v: speed in m/s for every sample
    n = len(v); s = np.cumsum(v) / SR
    bed = lambda u: loop_at(ROLL, np.clip(.6 + u / 110, .6, 1.3)) * (.25 + .75 * np.clip(u / 40, 0, 1)) * np.clip(u / 3, 0, 1) ** .7
    if kind == 'e5': m = np.clip((v - 14) / 50, 0, 1); out = grains(SLOW, n) * (.35 + .65 * np.clip(v / 20, 0, 1)) * np.sqrt(1 - m) * np.clip(v / 3, 0, 1) ** .7 + grains(FAST, n, 1.) * np.sqrt(m) * 1.1
    else: out = seam(bed(np.full(n + SR // 4, v[0]))) if loop else bed(v)
    for car in range(-1, int(s[-1] / 25) + 2):
        for k, ax in enumerate(AXLES):
            d = car * 25 + ax + 3
            if not 0 <= d < s[-1]: continue
            i = int(np.searchsorted(s, d)); u = v[min(i, n - 1)]; b = beats[(car * 4 + k) % len(beats)]
            if u < .5: continue
            L = min(len(b), int(SR * max(.07, 2.3 / u))) if u > 9 else len(b); y = b[:L].copy(); y[-200:] *= np.linspace(1, 0, 200); j = i + np.arange(L)
            if loop: j %= n
            else: y = y[j < n]; j = j[j < n]
            out[j] += y * (5.5 if kind == 'zug' else 4.5) * min(1, .35 + u / 25) * RNG.uniform(.8, 1.1)
    return out
def hum(kind, v, power):                                            # motors rise with the speed; those of the E5 are deeper and softer
    k = .74 if kind == 'e5' else 1.; power *= .6 if kind == 'e5' else 1; return (loop_at(MOTOR, np.clip(v / 60, .12, 1.3) * k) + .5 * loop_at(CONVERTER, np.clip(.55 + v / 60, .55, 1.4) * k)) * power * np.clip(v / 1.5, 0, 1) * np.clip((60 - v) / 25, .2, 1)
def save(name, x, level, loop):
    if loop: x = x
    else: k = int(.05 * SR); x[:k] *= np.linspace(0, 1, k); k = int(.6 * SR); x[-k:] *= np.linspace(1, 0, k)
    x = x * db(level) / rms(x); x = np.tanh(x / .8) * .8; wavfile.write(f'{HERE}/wav/{name}.wav', SR, (x * 32767).astype('int16')); print(f'{name:22}{len(x) / SR:6.1f} s  Spitze {np.abs(x).max():.2f}')
def seam(x): f = SR // 4; w = np.linspace(0, np.pi / 2, f); y = x[:-f].copy(); y[:f] = x[:f] * np.sin(w) + x[-f:] * np.cos(w); return y
for kind in ('zug', 'e5'):
    for speed in (10, 25, 45, 75):
        cars = max(4, round(7 * speed / 25)); v = np.full(int(cars * 25 / speed * SR), float(speed)); x = train(kind, v, True); h = hum(kind, np.full(len(v) + SR // 4, float(speed)), .3); save(f'fahrt_{kind}_{speed}', x + seam(h), -22, True)
    t = np.arange(int(33.3 * SR)) / SR; v = .6 * (33.3 - t); x = train(kind, v, False) + hum(kind, v, .35)         # arrival: 33.3 s of braking from 20 m/s
    if kind == 'e5': m = band(src('motor', 9, 28), 500, 4200); x[:len(m)] += m / rms(m) * .5 * np.interp(np.arange(len(m)), [0, SR, len(m) - 4 * SR, len(m)], [0, 1, 1, 0])
    m = len(BRAKE); p = len(x) - m - SR; x[p:p + m] += BRAKE * .45 * np.interp(np.arange(m), [0, SR, m - SR, m], [0, 1, 1, 0]); save(f'fahrt_{kind}_ankunft', x, -22, False)
    t = np.arange(int(31 * SR)) / SR; v = .64 * t; save(f'fahrt_{kind}_abfahrt', train(kind, v, False) + hum(kind, v, .6), -22, False)
shutil.copy(f'{HERE}/original/bahnhof_atmosphaere.wav', f'{HERE}/wav/bahnhof_atmosphaere.wav')      # voices in the station, unchanged
def part(n, a, b, g, lo=130, hi=12000, up=.01, down=.15):           # piece of a recording, peak g, soft ends
    x = band(src(n, a, b), lo, hi); i, o = int(up * SR), int(down * SR); x[:i] *= np.linspace(0, 1, i); x[-o:] *= np.linspace(1, 0, o) ** 2; return x * g / np.abs(x).max()
def mix(sec, *p):
    y = np.zeros(int(sec * SR))
    for at, x in p: i = int(at * SR); y[i:i + len(x)] += x[:len(y) - i]
    return y
def door(n, y, peak=.8): y = y / np.abs(y).max() * peak; k = int(.25 * SR); y[-k:] *= np.linspace(1, 0, k); wavfile.write(f'{HERE}/wav/{n}.wav', SR, (y * 32767).astype('int16')); print(f'{n:22}{len(y) / SR:6.1f} s')
hiss = lambda g, a=4.3, b=6.4, down=.9: part('tuer_metro', a, b, g, 700, 12000, .02, down)
door('zug_tuer_auf', mix(3.6, (0, hiss(.35, 1.25, 2.6, .6)), (.45, part('tuer_neigezug', .58, 2.6, .9)), (2.35, part('tuer_wagen', 7.8, 8.2, .22, 130, 5000))))      # the seal lets go, the leaf slides, it stops
door('zug_tuer_zu', mix(4.4, (0, part('tuer_luft', 7.25, 9.55, .45)), (.1, part('tuer_neigezug', .62, 1.08, .25)), (2.15, part('tuer_luft', 11.2, 12.0, .9)), (2.17, part('tuer_wagen', 9.45, 9.9, .35, 100, 6000)), (2.75, hiss(.4))))      # the leaf slides, shuts, air presses it against the frame
door('zug_druckluft', mix(2.5, (0, hiss(.9)), (0, part('tuer_metro', 3.4, 3.9, .25))))
k, x = wavfile.read(f'{HERE}/original/bahnsteigtuer.wav'); x = x / 32768; door('bahnsteigtuer', mix(3.8, (0, x / np.abs(x).max() * .45), (.05, part('tuer_wagen', .55, 1.0, .25, 130, 4000)), (2.6, part('tuer_wagen', 11.85, 12.4, .5, 130, 4000))), .7)
# Closing gate: air, motor, latch, and over it the beginning of "A Maiden's Prayer" (Tekla Badarzewska, 1856, in the public domain), played here on a music box of our own: second, MIDI note
TUNE = [(0, 87), (.18, 91), (.38, 94), (.55, 99), (.75, 103), (1.65, 101), (1.95, 101), (2.42, 99), (2.78, 98), (2.98, 96), (4.65, 89), (4.95, 92), (5.13, 98), (5.38, 101), (5.6, 98), (6.48, 96), (7.33, 94), (7.55, 92), (7.75, 91)]
def bell(m, g, sec=1.9): t = np.arange(int(sec * SR)) / SR; f = 440 * 2 ** ((m - 69) / 12); return g * np.minimum(1, t / .004) * sum(a * np.exp(-t * d) * np.sin(2 * np.pi * f * k * t) for k, a, d in ((.5, .55, 2.2), (1, 1, 2.8), (2, .16, 5), (3, .07, 9)))
t = np.arange(int(4.6 * SR)) / SR; motor = sum(np.sin(2 * np.pi * (1800 + 121 * k) * (t - .05 * np.exp(-t * 6)) + k) * a for k, a in enumerate((1, .8, .6, .5, .35))) * np.interp(t, [0, .25, 4.1, 4.5], [0, 1, 1, 0]) * .025 + band(np.random.default_rng(5).standard_normal(len(t)), 150, 900) * np.interp(t, [0, .2, 4.2, 4.5], [0, 1, 1, 0]) * .03
x = mix(10, (0, hiss(.16, 4.3, 5.0, .4)), (.3, motor), (4.6, part('tuer_wagen', 11.85, 12.4, .4, 130, 4000)), *((.35 + at, bell(m, .2)) for at, m in TUNE)); r = np.random.default_rng(9); n = int(.7 * SR); ir = r.standard_normal(n) * np.exp(-np.arange(n) / SR * 8); ir *= .25 / np.sqrt((ir ** 2).sum()); ir[0] = 1
door('bahnsteigtor_zu', np.convolve(x, ir)[:len(x)] if len(x) < 1000 else np.fft.irfft(np.fft.rfft(x, 2 ** 19) * np.fft.rfft(ir, 2 ** 19))[:len(x)])
