"""Builds the sound package from wav/ and wwise/.
usage: tonbank.py <outdir> [folder with E5_Car01_LOD04.gltf]     (Windows, Wwise 2022.1.13 and the SDK of MSFS 2024)
The sample project of the SDK is only read. A copy without its aircraft is built, because Wwise without a licence key takes no more than 200 sounds.
One object and one small sound bank per sound: creating the object starts the sound, removing it ends the sound (drive/ton_wasm.h). Only category "airplane" can be heard, and such objects pass only a few simulation variables on to the sound: see AGENTS.md."""
import array, glob, json, math, os, re, shutil, subprocess, sys, tempfile, time, uuid, wave, xml.etree.ElementTree as ET
from pathlib import Path
HERE = Path(__file__).resolve().parent; SDK = Path(os.environ.get('MSFS_SDK', r'C:\MSFS 2024 SDK')) / 'Samples/WWise/WwiseSampleProject_MFS2024'
WWISE = os.environ.get('WWISE', r'D:\Wwise\Wwise2022.1.13.8454\Authoring\x64\Release\bin\WwiseConsole.exe')
OUT = Path(sys.argv[1]).resolve() / 'japan-shinkansen-sound'; MODEL = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / 'community/japan-shinkansen-tohoku-trains/SimObjects/Misc/E5_Shinkansen/model.car01'
NS = uuid.UUID('6a1f0c0e-8a55-4f0b-9d3b-700700700700'); gid = lambda s: '{' + str(uuid.uuid5(NS, s)).upper() + '}'
SPEEDS = (10, 25, 45, 75); LOOPS = {'bahnhof_atmosphaere'} | {f'fahrt_{k}_{v}' for k in ('zug', 'e5') for v in SPEEDS}; TAIL = .8      # silence after every single sound: the object is removed a little later than the sound ends
LEVEL = (('bahnhof_atmosphaere', -30), ('fahrt_zug_10', -31.5), ('fahrt_e5_10', -31.5), ('fahrt_zug_25', -29.5), ('fahrt_e5_25', -29.5), ('fahrt_zug_45', -26.5), ('fahrt_e5_45', -26.5), ('fahrt_zug_75', -22.5), ('fahrt_e5_75', -22.5), ('fahrt_', -29.5),
         ('ansage_', -27), ('teil_', -27), ('melodie_', -29), ('zug_druckluft', -36), ('zug_tuer', -32), ('bahnsteigtor_zu', -29), ('bahnsteigtuer', -34))      # mean loudness in dB close to the source
LEVELS = {}
def fnv(s):
    h = 2166136261
    for c in s.lower().encode(): h = (h * 16777619 & 0xffffffff) ^ c
    return h
def block(t, kind, name):                                         # one element with its whole content
    a = t.index(f'<{kind} Name="{name}"'); i = a; depth = 0
    for m in re.finditer(rf'<{kind}[ >]|</{kind}>', t[a:]):
        depth += 1 if m[0][1] != '/' else -1
        if not depth: return t[a:a + m.end()]
def clone(b, tag, names):                                         # copy with names and identities of its own; references to shared objects stay
    own = set(re.findall(r'<(?!ObjectRef)\w+ Name="[^"]*" ID="(\{[^}]+\})"', b))
    for g in own: b = b.replace(g, gid(tag + g))
    b = re.sub(r' ShortID="\d+"', '', b)
    for o, n in names: b = b.replace(f'"{o}"', f'"{n}"').replace(f'N700S_{o}.wav', f'N700S_{n}.wav')
    return b
def actor(stations, events):
    t = (HERE / 'wwise/actor.wwu').read_text('utf-8')
    far = re.sub(r'<ObjectRef Name="N700S_Ansage_250m" ID="[^"]+"', '<ObjectRef Name="N700S_Zug_600m" ID="{B4657599-69D7-527E-9E15-57AB31EB220C}"', block(t, 'Sound', 'piep1')); trains = [e for e in events if e.startswith('fahrt_')]
    t = t.replace(block(t, 'Sound', 'zug_bremse'), '')             # the recorded arrival has its own brakes
    for k in range(1, 7): t = t.replace(block(t, 'Sound', f'piep{k}'), '')
    names = {'ansage_' + h.lower(): 'ansage_' + h for h in re.findall(r'<Sound Name="ansage_(\w+)"', t)}; have = set(re.findall(r'<Sound Name="ansage_(\w+)"', t)); tpl = block(t, 'Sound', 'ansage_Tokyo'); new = ''.join(clone(tpl, s, [('ansage_Tokyo', 'ansage_' + s)]) for s in stations if s not in {h.lower() for h in have}); new += ''.join(clone(tpl, n, [('ansage_Tokyo', n)]) for n in events if n.startswith('teil_')); t = t.replace(tpl, tpl + new)
    gate = block(t, 'Sound', 'bahnsteigtuer'); t = t.replace(gate, gate + clone(gate, 'bahnsteigtor_zu', [('bahnsteigtuer', 'bahnsteigtor_zu')]))
    t = t.replace(block(t, 'BlendContainer', 'zug'), ''.join(clone(far, n, [('piep1', n)]) for n in trains))
    for n in events: t = t.replace(s := block(t, 'Sound', names.get(n, n)), loud(s, next(v for k, v in LEVEL if n.startswith(k)) - LEVELS[n], n in LOOPS))
    return t
def loud(s, db, loop):                                            # volume and looping of one sound
    s = re.sub(r'<PropertyList>.*?</PropertyList>', f'<PropertyList><Property Name="3DSpatialization" Type="int16" Value="2" />{'<Property Name="IsLoopingEnabled" Type="bool" Value="True" />' if loop else ''}<Property Name="Volume" Type="Real64"><ValueList><Value>{db:.2f}</Value></ValueList></Property></PropertyList>', s, count=1, flags=re.S); return s
def main():
    wav = {p.stem: p for p in sorted((HERE / 'wav').glob('*.wav'))}; shots = [n for n in wav if n not in LOOPS]
    events = sorted(LOOPS) + shots; assert len(events) <= 200 or os.environ.get('WWISE_LIZENZ'), f'{len(events)} sounds, without a licence key Wwise takes 200'; tmp = Path(tempfile.mkdtemp(prefix='ww_')); p = tmp / 'p'
    def skip(d, names):
        r = Path(d).relative_to(SDK).as_posix()
        if r == '.': return [n for n in names if n in ('.cache', 'GeneratedSoundBanks') or n.startswith('N700S_') or n.endswith(('.validationcache', '.log', '-sicherung'))]
        if r.endswith('/AIRCRAFTS'): return ['AIRCRAFT_WWISEDATA']
        if r == 'SoundBanks': return [n for n in names if n != 'Default Work Unit.wwu']
        if r == 'Originals/SFX': return list(names)
        return [n for n in names if n.startswith('N700S')]
    shutil.copytree(SDK, p, ignore=skip); (p / 'GeneratedSoundBanks').mkdir(); sfx = p / 'Originals/SFX/N700S'; sfx.mkdir(parents=True)
    for n, f in wav.items():
        w = wave.open(str(f)); data = w.readframes(w.getnframes()); a = [v * v for v in array.array('h', data)]; k = w.getframerate() // 5; part = [m for m in (sum(a[i:i + k]) / k for i in range(0, len(a), k)) if m > 1e4]; LEVELS[n] = -15.1 if n.startswith('teil_') else 10 * math.log10(sum(part) / len(part) / 2 ** 30); o = wave.open(str(sfx / f'N700S_{n}.wav'), 'wb'); o.setparams(w.getparams()); o.writeframes(data + (b'\0\0' * int(TAIL * w.getframerate()) if n in shots else b'')); o.close()
    t = actor([n[7:] for n in shots if n.startswith('ansage_') and n[7:] not in ('einfahrt', 'durchfahrt', 'tueren')], events); (p / 'Actor-Mixer Hierarchy/N700S.wwu').write_text(t, 'utf-8'); ET.fromstring(t.encode())
    shutil.copy(HERE / 'wwise/attenuation.wwu', p / 'Attenuations/N700S.wwu')
    obj = {m[2].lower(): (m[2], m[3]) for m in re.finditer(r'<(Sound|BlendContainer) Name="([^"]+)" ID="(\{[^}]+\})"', t)}; wu = re.search(r'<WorkUnit Name="N700S" ID="(\{[^}]+\})"', t)[1]
    bank = lambda e: f'JST_{e}_AI'; EV, SB = gid('events'), gid('banks'); ev = sb = pk = ''
    for e in events:
        name, oid = obj[e]; refs = ''
        for n in (f'Play_{bank(e)}_{e}', f'Play_{bank(e)}_AI_{e}'):  # both ways the simulator may form the name, as other add-ons have it
            ev += f'<Event Name="{n}" ID="{gid(n)}"><ChildrenList><Action Name="" ID="{gid(n + "a")}"><PropertyList><Property Name="ActionType" Type="int16" Value="1" />{"<Property Name=\'FadeTime\' Type=\'Real64\' Value=\'0.8\' />" if e.startswith("fahrt_") or e in LOOPS else ""}</PropertyList><ReferenceList><Reference Name="Target"><ObjectRef Name="{name}" ID="{oid}" WorkUnitID="{wu}" /></Reference></ReferenceList></Action></ChildrenList></Event>\n'
            refs += f'<ObjectRef Name="{n}" ID="{gid(n)}" WorkUnitID="{EV}" Origin="Manual" Filter="7" />'
        sb += f'<SoundBank Name="{bank(e)}" ID="{gid(bank(e))}"><ObjectInclusionList>{refs}</ObjectInclusionList><ObjectExclusionList /><GameSyncExclusionList /></SoundBank>\n'
        pk += f'<Package Id="{uuid.uuid5(NS, "p" + e)}" Name="{bank(e)}.PC.PCK"><Items><PackageContentItem Id="{fnv(bank(e))}" Language="SFX" FileName="{bank(e)}" InclusionMode="BankAndStreamsAndLooseMedia" /></Items><LayoutItems><ContentItemBase Id="0" Language="" FileName="" /></LayoutItems></Package>\n'
    unit = lambda folder, name, g, body: f'<?xml version="1.0" encoding="utf-8"?>\n<WwiseDocument Type="WorkUnit" ID="{g}" SchemaVersion="110"><{folder}><WorkUnit Name="{name}" ID="{g}" PersistMode="Standalone"><ChildrenList>\n{body}</ChildrenList></WorkUnit></{folder}></WwiseDocument>\n'
    (p / 'Events/JST.wwu').write_text(unit('Events', 'JST', EV, ev), 'utf-8'); (p / 'SoundBanks/JST.wwu').write_text(unit('SoundBanks', 'JST', SB, sb), 'utf-8')
    proj = (SDK / 'PCK_PC.wfpproj').read_text('utf-8-sig'); (p / 'PCK_PC.wfpproj').write_text(re.sub(r'<Packages>.*</Packages>', lambda m: '<Packages>\n' + pk + '</Packages>', proj, flags=re.S), 'utf-8-sig')
    cmd = [WWISE, 'generate-soundbank', str(p / 'FlightSim.wproj'), '--platform', 'Windows'] + [x for e in events for x in ('--bank', bank(e))]
    r = subprocess.run(cmd, capture_output=True, text=True, errors='replace'); log = r.stdout + r.stderr; (OUT.parent / 'tonbank.log').write_text(log, 'utf-8')
    bad = [l for l in log.splitlines() if 'Error' in l and not ("Bank 'Init'" in l and 'MissingPlugin' in l)]; assert not bad, '\n'.join(bad[:8])      # the reverb plug-in only concerns the Init bank, which is not used
    shutil.rmtree(OUT, ignore_errors=True); air = (HERE / 'wwise/aircraft.cfg').read_text(); g = json.loads((MODEL / 'E5_Car01_LOD04.gltf').read_text('utf-8'))
    for m in g['materials']: m.clear(); m.update(name='Sound', pbrMetallicRoughness={'baseColorFactor': [0, 0, 0, 1], 'metallicFactor': 0, 'roughnessFactor': 1})
    for k in ('textures', 'images', 'samplers'): g.pop(k, None)
    g['nodes'] = [{'name': 'Sound', 'mesh': 0, 'scale': [.001] * 3, 'extensions': {'ASOBO_unique_id': {'id': 'Sound'}}}]; g['scenes'] = [{'nodes': [0]}]; g['extensionsUsed'] = [x for x in g.get('extensionsUsed', []) if 'light' not in x]              # 26 mm long: an object without a model is not safe to be created
    g['buffers'][0]['uri'] = 'sound.bin'; b = g['asset']['extensions']['ASOBO_asset_optimized']; b['BoundingBoxMin'] = [v * .001 for v in b['BoundingBoxMin']]; b['BoundingBoxMax'] = [v * .001 for v in b['BoundingBoxMax']]
    for e in events:
        src = p / 'GeneratedSoundBanks' / f'{bank(e)}.PC.PCK'; raw = src.read_bytes(); assert b'RIFF' in raw and len(raw) > 5000 and fnv('miscellaneous_outside').to_bytes(4, 'little') in raw and fnv('miscellaneous_ai').to_bytes(4, 'little') not in raw and all(fnv(f'Play_{bank(e)}_{x}{e}').to_bytes(4, 'little') in raw for x in ('', 'AI_')), (e, len(raw))
        d = OUT / 'SimObjects/Airplanes' / f'JST_Ton_{e}'; (d / 'model').mkdir(parents=True); (d / 'soundai').mkdir(); shutil.copy(src, d / 'soundai'); (d / 'aircraft.cfg').write_text(air % f'N700S_A_Ton_{e}'); shutil.copy(HERE / 'wwise/flight_model.cfg', d); shutil.copy(HERE / 'wwise/engines.cfg', d)      # no engine, so the simulator has none to play
        (d / 'model/model.cfg').write_text('[models]\nnormal=sound.xml\n'); (d / 'model/sound.xml').write_text('<?xml version="1.0" encoding="utf-8"?>\n<ModelInfo version="1.1"><LODS><LOD minSize="0" ModelFile="sound.gltf"/></LODS></ModelInfo>\n'); (d / 'model/sound.gltf').write_text(json.dumps(g)); shutil.copy(MODEL / 'E5_Car01_LOD04.bin', d / 'model/sound.bin')
        (d / 'soundai/soundai.xml').write_text(f'<?xml version="1.0" encoding="utf-8"?>\n<SoundInfo Version="0.1">\n  <WwisePackages><MainPackage Name="{bank(e)}" /></WwisePackages>\n  <AlwaysPlaySounds>\n    <Sound WwiseData="true" WwiseEvent="{e}" PositionX="0" PositionY="0" PositionZ="0"></Sound>\n  </AlwaysPlaySounds>\n</SoundInfo>\n')
    shutil.copy(HERE / 'CREDITS.txt', OUT / 'SimObjects/Airplanes/JST_Ton_fahrt_e5_25/credits.txt')
    (HERE.parent / 'drive/ton_laengen.inc').write_text(''.join(f'{{"{e}",{(lambda w: w.getnframes() / w.getframerate())(wave.open(str(wav[e]))):.2f}}},\n' for e in shots), newline='\n')
    F = sorted(f for f in OUT.rglob('*') if f.is_file()); S = sum(f.stat().st_size for f in F); ft = int((time.time() + 11644473600) * 1e7)
    (OUT / 'layout.json').write_text(json.dumps({'content': [{'path': f.relative_to(OUT).as_posix(), 'size': f.stat().st_size, 'date': ft} for f in F]}, indent=1))
    (OUT / 'manifest.json').write_text(json.dumps({'dependencies': [], 'content_type': 'SIMOBJECT', 'title': 'Japan Shinkansen Sound', 'manufacturer': '', 'creator': 'Japan Shinkansen Project', 'package_version': '1.0.0', 'minimum_game_version': '1.9.37', 'release_notes': {'neutral': {'LastUpdate': '', 'OlderHistory': ''}}, 'total_package_size': f'{S:020d}'}, indent=1))
    shutil.rmtree(tmp); print(len(events), 'sounds', round(S / 1e6, 1), 'MB')
main()
