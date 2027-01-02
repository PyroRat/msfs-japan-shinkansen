"""Announcements of the stations, spoken by Open JTalk with the voice "Mei" (CC BY 3.0, see LICENSE-ASSETS.md).
usage: ansagen.py   (needs pyopenjtalk-plus, numpy, scipy) -> wav/ansage_*.wav for every station in NEW. Texts and pauses are those of the first 17 stations."""
import os, numpy as np, pyopenjtalk
from scipy.io import wavfile
from scipy.signal import fftconvolve, resample_poly
HERE = os.path.dirname(os.path.abspath(__file__)); SR = 32000
NEW = dict(ueno='上野', omiya='大宮', shinkobe='新神戸', nishiakashi='西明石', himeji='姫路', aioi='相生', okayama='岡山', shinkurashiki='新倉敷', fukuyama='福山', shinonomichi='新尾道', mihara='三原',
           higashihiroshima='東広島', hiroshima='広島', shiniwakuni='新岩国', tokuyama='徳山', shinyamaguchi='新山口', asa='厚狭', shinshimonoseki='新下関', kokura='小倉', hakata='博多')
READ = dict(ueno='ウエノ', omiya='オーミヤ', shinkobe='シンコーベ', nishiakashi='ニシアカシ', himeji='ヒメジ', aioi='アイオイ', okayama='オカヤマ', shinkurashiki='シンクラシキ', fukuyama='フクヤマ', shinonomichi='シンオノミチ', mihara='ミハラ',
            higashihiroshima='ヒガシヒロシマ', hiroshima='ヒロシマ', shiniwakuni='シンイワクニ', tokuyama='トクヤマ', shinyamaguchi='シンヤマグチ', asa='アサ', shinshimonoseki='シンシモノセキ', kokura='コクラ', hakata='ハカタ')
def say(text):
    x, sr = pyopenjtalk.tts(text); x = resample_poly(x / 32768, SR, sr); on = np.flatnonzero(np.abs(x) > .01); return x[max(0, on[0] - 300):on[-1] + 300]
def hall(x, r=np.random.default_rng(7)):
    n = int(.9 * SR); t = np.arange(n) / SR; ir = r.standard_normal(n) * np.exp(-t * 7.5) * (t > .012); ir *= .38 / np.sqrt((ir ** 2).sum()); ir[0] = 1; return fftconvolve(x, ir)
def main():
    for key, kanji in NEW.items():
        spoken = pyopenjtalk.g2p(kanji, kana=True)
        name = kanji if spoken.replace('’', '') == READ[key] else READ[key]        # a wrong reading of the dictionary is replaced by kana
        parts = [name, name + 'です。', 'ご乗車', 'ありがとうございました。', 'お忘れ物のないよう', 'ご注意ください。']; gap = [.38, .87, .91, .55, .75, .65]; out = np.zeros(0)
        for p, g in zip(parts, gap): out = np.r_[out, np.zeros(int(g * SR)), say(p)]
        out = hall(np.r_[out, np.zeros(SR)]); act = out[np.abs(out) > .02]; out *= .175 / np.sqrt((act ** 2).mean()); out = np.tanh(out / .9) * .9
        wavfile.write(f'{HERE}/wav/ansage_{key}.wav', SR, (out * 32767).astype('int16')); print(key, spoken, '' if name == kanji else '-> ' + name, round(len(out) / SR, 2))
main()
