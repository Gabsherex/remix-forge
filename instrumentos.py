"""Banda do Remix Forge: instrumentos gravados para qualquer estilo. Baixa so o que for usado, na primeira vez.

    b = Banda('../instrumentos')
    som = b.tocar('piano', [(0, 4, 60, 90), (4, 4, 64, 90)], bpm=90)     # (passo de 1/16, duracao em passos, nota MIDI, forca 1-127)

python instrumentos.py            mostra a hierarquia
python instrumentos.py --teste    toca e confere a afinacao de tudo"""
import re, shutil, subprocess, sys, tempfile
from pathlib import Path
import mido, numpy as np, soundfile as sf
SR = 44100
GH = 'https://github.com/'
# A hierarquia. Nota = cobertura de estilos (40) + qualidade do som (30) + licenca (20) + leveza e confiabilidade (10). Julgamento nosso, nao medida oficial.
CATALOGO = [  # (posicao, chave, nome, repositorio, licenca, nota, serve para, pastas ou None = tudo)
    (1, 'gs', 'GeneralUser GS', 'mrbumpy409/GeneralUser-GS', 'livre para fazer musica, inclusive comercial', 88, 'base de tudo: 128+ instrumentos, sanfona, cuica, surdo', ['/GeneralUser-GS.sf2', '/documentation/LICENSE.txt']),
    (2, 'vcsl', 'VCSL', 'sgossner/VCSL', 'CC0', 86, 'samba, latino, africano, blues, jazz', 'VCSL'),
    (3, 'bateria', 'Virtuosity Drums', 'sfzinstruments/virtuosity_drums', 'CC0', 84, 'bateria acustica de qualquer estilo', None),
    (4, 'piano', 'Salamander Grand Piano', 'sfzinstruments/SalamanderGrandPiano', 'CC BY 3.0: creditar Alexander Holm', 82, 'gospel, pop, balada, classico', None),
    (5, 'coral', 'Sonatina (coral)', 'peastman/sso', 'CC Sampling Plus 1.0', 78, 'gospel, epico, trilha', ['/Sonatina Symphonic Orchestra/Chorus*', '/Sonatina Symphonic Orchestra/Samples*/Chorus/', '/README.md']),
    (6, 'violao', 'Violao classico FreePats', 'freepats/spanish-classical-guitar', 'CC0', 77, 'MPB, bossa, samba, sertanejo', None),
    (7, 'guitarra', 'Emily Guitar', 'sfzinstruments/karoryfer.emilyguitar', 'CC0', 74, 'rock, metal, pop, funk americano', None),
    (8, 'baixo', 'Black And Blue Basses', 'sfzinstruments/karoryfer.black-and-blue-basses', 'CC0', 73, 'baixo eletrico de qualquer banda', None),
    (9, 'rhodes', 'jRhodes3d', 'sfzinstruments/jlearman.jRhodes3d', 'CC0 para quem faz musica', 70, 'lo-fi, R&B, jazz, neo soul', None),
    (10, 'matchering', 'Matchering', 'sergree/matchering', 'GPLv3', 68, 'masterizar imitando uma musica de referencia', 'PIP'),
]
LIB = {c[1]: c for c in CATALOGO}
# nome -> (biblioteca, arquivo sfz ou programa GM, ajuste em semitons, volume)
INSTR = {
    'piano': ('piano', 'Salamander Grand Piano V3.sfz', 0, 1.7), 'rhodes': ('rhodes', 'jRhodes3d-st.sfz', 0, .9), 'violao': ('violao', 'SpanishClassicalGuitar-20190618.sfz', 0, 1.),
    'guitarra': ('guitarra', 'emily_clean.sfz', 0, 1.6), 'power_chord': ('guitarra', 'emily_chords.sfz', 12, 1.1), 'baixo': ('baixo', 'Programs/04-babyblue_warm.sfz', 12, 1.6), 'baixo_palheta': ('baixo', 'Programs/05-darkblack_pluck.sfz', 12, 1.6),
    'coral': ('coral', 'Sonatina Symphonic Orchestra/Chorus - Performance/Large Chorus.sfz', 0, 3.2), 'coral_pequeno': ('coral', 'Sonatina Symphonic Orchestra/Chorus - Performance/Mixed Chorus.sfz', 0, 4.), 'bateria': ('bateria', 'Programs/01-basic-kit.sfz', 0, 1.3),
    'percussao': ('vcsl', 'percussao', 0, 1.), 'sax': ('vcsl', 'sax', 0, .8), 'gaita': ('vcsl', 'gaita', 0, .7), 'kalimba': ('vcsl', 'kalimba', 0, .9), 'balafon': ('vcsl', 'balafon', 0, .8), 'vibrafone': ('vcsl', 'vibrafone', 0, .8), 'orgao_tubos': ('vcsl', 'orgao_tubos', 0, .7), 'flauta_doce': ('vcsl', 'flauta_doce', 0, .7),
    'sanfona': ('gs', 21, 0, 1.2), 'gaita_ponto': ('gs', 23, 0, 1.2), 'violao_aco': ('gs', 25, 0, 1.4), 'orgao_igreja': ('gs', 19, 0, 1.), 'orgao_hammond': ('gs', 16, 0, 1.), 'guitarra_distorcida': ('gs', 30, 0, 1.), 'baixo_acustico': ('gs', 32, 0, 1.4), 'banjo': ('gs', 105, 0, 1.3),
    'metais': ('gs', 61, 0, 1.), 'cordas': ('gs', 48, 0, 1.), 'flauta': ('gs', 73, 0, 1.2), 'flauta_pan': ('gs', 75, 0, 1.2), 'percussao_gs': ('gs', 'bateria', 0, 1.2),
}
# VCSL vem sem mapa pronto: montamos um. nome -> (pasta, filtro do nome do arquivo)
VCSL_NOTAS = {'sax': ('Aerophones/Reed Aerophones/Tenor Saxophone/Non-Vibrato', ''), 'gaita': ('Aerophones/Free Aerophones/Harmonica-Hohner-Super64', '^(?!.*rel).*'), 'kalimba': ('Idiophones/Plucked Idiophones/Kalimba, Kenya', ''),
    'balafon': ('Idiophones/Struck Idiophones/Balafon/Traditional Mallet', ''), 'vibrafone': ('Idiophones/Struck Idiophones/Vibraphone/Soft Mallets', ''), 'orgao_tubos': ('Aerophones/Edge-blown Aerophones/Pipe Organ/Quiet', ''), 'flauta_doce': ('Aerophones/Edge-blown Aerophones/Baroque Tenor Recorder', 'Sus')}
SI, SM = 'Idiophones/Struck Idiophones/', 'Membranophones/Struck Membranophones/'
VCSL_PERC = {36: (SM + 'Bass Drum 1', 'hit_v[345]'), 41: (SM + 'Frame Drum', r'HDrumL_Hit_'), 43: (SM + 'Frame Drum', r'HDrumS_Hit_'), 39: (SI + 'Claps', ''), 47: (SI + 'Cajon', 'hit1'), 48: (SI + 'Cajon', 'hit3'), 54: (SI + 'Tambourine 1', '_Hit'), 55: (SI + 'Tambourine 1', '_Shake'), 56: (SI + 'Cowbells', 'Cowbell1_Hit'),
    60: (SM + 'Bongos', 'BongoH_Hit1'), 61: (SM + 'Bongos', 'BongoL_Hit1'), 62: (SM + 'Conga', 'Quinto_HitN'), 63: (SM + 'Conga', 'Conga_HitN'), 64: (SM + 'Conga', 'Tumba_HitN'), 67: (SI + 'Agogo Bells', 'Agogo_High'), 68: (SI + 'Agogo Bells', 'Agogo_Low'), 69: (SI + 'Cabasa', 'Hit'), 70: (SI + 'Shaker, Small', 'Double_Down'), 71: (SI + 'Shaker, Small', 'Double_Up'),
    73: (SI + 'Guiro', 'Hit'), 75: (SI + 'Claves', ''), 80: (SI + 'Triangles', 'hit_mp_muted'), 81: (SI + 'Triangles', r'^Triangle1_[Hh]it')}
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def git(*a): subprocess.run(['git', '-c', 'advice.detachedHead=false', *map(str, a)], check=True, stdout=subprocess.DEVNULL)

class Banda:
    def __init__(s, raiz='../instrumentos'): s.raiz = Path(raiz).resolve(); s.raiz.mkdir(parents=True, exist_ok=True)
    def baixar(s, lib):
        """Clona so as pastas necessarias. Clone interrompido fica com nome temporario e nao engana a proxima vez."""
        _, _, nome, repo, _, _, _, pastas = LIB[lib]; d = s.raiz / repo.split('/')[1]
        if d.exists(): return d
        print(f'baixando {nome}...', file=sys.stderr); tmp = d.with_name(d.name + '.parcial'); shutil.rmtree(tmp, ignore_errors=True)
        git('clone', '-q', '--depth', '1', '--filter=blob:none', *(['--sparse'] if pastas else []), GH + repo, tmp)
        if pastas == 'VCSL': pastas = sorted({'/' + p + '/' for p, _ in [*VCSL_NOTAS.values(), *VCSL_PERC.values()]})
        if pastas: git('-C', tmp, 'sparse-checkout', 'set', '--no-cone', *pastas)
        if lib == 'vcsl': s.mapear_vcsl(tmp)
        tmp.rename(d); return d
    def mapear_vcsl(s, d):
        for n, (pasta, filtro) in VCSL_NOTAS.items():
            it = {}
            for f in sorted((d / pasta).rglob('*.wav')):
                m = re.search(r'_([A-G])(#?)(\d)(?=[_.])(?:.*?_vl?(\d))?', f.name)
                if m and re.search(filtro, f.name): it.setdefault(PC[m[1]] + bool(m[2]) + 12 * (int(m[3]) + 2), {}).setdefault(int(m[4] or 1), []).append(f)
            ks = sorted(it); t = '<global> ampeg_release=0.15\n'
            for i, k in enumerate(ks):
                lo = 0 if i == 0 else (ks[i - 1] + k) // 2 + 1; hi = 127 if i == len(ks) - 1 else (k + ks[i + 1]) // 2; vs = sorted(it[k])
                for j, v in enumerate(vs):
                    for q, f in enumerate(it[k][v]):
                        x, sr = sf.read(f, dtype='float32', always_2d=True); e = desvio(x.mean(1), k) if sr == SR else desvio(x.mean(1), k - 12 * np.log2(sr / SR)); t += f'<region> sample={f.relative_to(d)} tune={round(-100 * e) if abs(e) < 1.3 else 0} pitch_keycenter={k} lokey={lo} hikey={hi} lovel={1 if j == 0 else j * 127 // len(vs) + 1} hivel={(j + 1) * 127 // len(vs)} seq_length={len(it[k][v])} seq_position={q + 1}\n'
            (d / f'{n}.sfz').write_text(t)
        t = '<global> loop_mode=one_shot amp_veltrack=70\n'
        for k, (pasta, filtro) in VCSL_PERC.items():
            fs = [f for f in sorted((d / pasta).rglob('*.wav')) if re.search(filtro, f.name)]; cam = {}
            if not fs: raise FileNotFoundError(f'VCSL mudou: nada em {pasta} com {filtro}')
            for f in fs: m = re.search(r'_v(\d)', f.name); cam.setdefault(int(m[1]) if m else {'ppp': 0, 'pp': 1, 'p': 2, 'mp': 3, 'mf': 4, 'f': 5, 'ff': 6, 'fff': 7}.get((re.search(r'_(p+|mp|mf|f+)_', f.name) or [0, ''])[1], 1), []).append(f)
            vs = sorted(cam)
            for j, v in enumerate(vs):
                for q, f in enumerate(cam[v]): t += f'<region> sample={f.relative_to(d)} key={k} pitch_keytrack=0 lovel={1 if j == 0 else j * 127 // len(vs) + 1} hivel={(j + 1) * 127 // len(vs)} seq_length={len(cam[v])} seq_position={q + 1}\n'
        (d / 'percussao.sfz').write_text(t)
    def sfizz(s):
        achado = shutil.which('sfizz_render') or s.raiz / '_sfizz/build/library/bin/sfizz_render'
        if Path(achado).exists(): return achado
        print('montando o tocador sfizz (1 a 2 min, so na primeira vez)...', file=sys.stderr); d = s.raiz / '_sfizz'; shutil.rmtree(d, ignore_errors=True)
        git('clone', '-q', '--depth', '1', '-b', '1.2.3', '--recurse-submodules', '--shallow-submodules', GH + 'sfztools/sfizz', d)
        off = [f'-DSFIZZ_{x}=OFF' for x in 'JACK LV2 VST AU SHARED TESTS BENCHMARKS DEVTOOLS DEMOS UI'.split()]
        for c in (['cmake', '-S', d, '-B', d / 'build', '-DCMAKE_BUILD_TYPE=Release', '-DSFIZZ_RENDER=ON', *off], ['cmake', '--build', d / 'build', '-j2', '--target', 'sfizz_render']): subprocess.run(list(map(str, c)), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return achado
    def tocar(s, nome, notas, bpm=120, swing=0., tipo_acorde='power'):
        """Som estereo (2, n) comecando no passo 0. tipo_acorde vale para power_chord: power, menor ou maior."""
        if nome not in INSTR: raise KeyError(f'{nome} nao existe. Opcoes: ' + ', '.join(INSTR))
        lib, arq, sobe, vol = INSTR[nome]; d = s.baixar(lib); ch = 9 if arq == 'bateria' else 0; ev = []
        for p, dur, m, v in notas: p += swing if int(p) % 2 else 0; ev += [(round(p * 120), 1, int(m) + sobe, max(1, min(127, int(v)))), (max(round((p + dur) * 120) - 2, round(p * 120) + 1), 0, int(m) + sobe, 0)]
        mf = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm))); u = 0
        if isinstance(arq, int): tr.append(mido.Message('program_change', program=arq, channel=0))
        if nome == 'power_chord': k = {'power': 33, 'menor': 34, 'maior': 35}[tipo_acorde]; tr += [mido.Message('note_on', note=k, velocity=1), mido.Message('note_off', note=k)]
        for tk, on, m, v in sorted(ev): tr.append(mido.Message('note_on' if on else 'note_off', channel=ch, note=m, velocity=v, time=tk - u)); u = tk
        tr.append(mido.MetaMessage('end_of_track', time=round(480 * bpm / 60 * 2.5)))   # 2,5 s de cauda
        with tempfile.TemporaryDirectory() as t:
            mf.save(f'{t}/a.mid')
            if lib == 'gs':
                if not shutil.which('fluidsynth'): raise RuntimeError('falta o FluidSynth: apt-get install fluidsynth')
                c = ['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '0.6', '-r', str(SR), '-O', 'float', '-T', 'wav', '-F', f'{t}/a.wav', str(d / 'GeneralUser-GS.sf2'), f'{t}/a.mid']
            else: c = [str(s.sfizz()), '--sfz', str(d / (arq if arq.endswith('.sfz') else arq + '.sfz')), '--midi', f'{t}/a.mid', '--wav', f'{t}/a.wav', '-s', str(SR), '--use-eot']
            r = subprocess.run(c, capture_output=True, text=True); x, _ = sf.read(f'{t}/a.wav', dtype='float32', always_2d=True)
        if not np.abs(x).max() > 1e-4: raise RuntimeError(f'{nome} ficou mudo (nota fora do alcance?): {r.stderr[-200:]}')
        return (x.T[:2] if x.shape[1] > 1 else np.repeat(x.T, 2, 0)) * vol

def masterizar(musica, referencia, saida):
    """Deixa o volume e o timbre de `musica` parecidos com os de `referencia` (Matchering)."""
    import matchering as mg   # pip install --no-deps matchering resampy statsmodels patsy
    mg.process(target=str(musica), reference=str(referencia), results=[mg.pcm24(str(saida))])

def desvio(x, m):
    """Quantos semitons a nota soa longe de m, olhando os primeiros harmonicos; 99 se m nao estiver no som."""
    i = int(np.argmax(np.abs(x) > np.abs(x).max() * .3)) + 2000; x = x[i:i + 40000]; S = np.abs(np.fft.rfft(x * np.hanning(len(x)), 2 ** 19)); f = np.fft.rfftfreq(2 ** 19, 1 / SR)
    for h in (1, 2):
        f0 = 440 * 2 ** ((m - 69) / 12) * h; k = np.flatnonzero((f > f0 * .92) & (f < f0 * 1.087)); p = k[S[k].argmax()]
        if S[p] > S.max() * .05: return round(float(12 * np.log2(f[p] / f0)), 2)
    return 99

def teste(raiz):
    b = Banda(raiz); ruim = []
    for n in INSTR:
        if n in ('bateria', 'percussao', 'percussao_gs'):
            ks = sorted(VCSL_PERC) if n == 'percussao' else (36, 38, 42, 46, 49, 51); mudos = []
            for k in ks:
                try: b.tocar(n, [(0, 4, k, 100)])
                except RuntimeError: mudos.append(k)
            print(f'{n:20} {len(ks) - len(mudos)}/{len(ks)} pecas soam', mudos or ''); ruim += [n] * bool(mudos); continue
        er = []
        for m in ((31, 36, 43) if 'baixo' in n else (45, 52) if n == 'power_chord' else (55, 60, 67)):
            try: x = b.tocar(n, [(2, 8, m, 100)]).mean(0)
            except RuntimeError as e: er.append(99); continue
            er.append(desvio(x, m))
        ok = max(map(abs, er)) < (.6 if 'coral' in n else .35); ruim += [n] * (not ok); print(f'{n:20} erro em semitons {er}', '' if ok else '<<<')
    assert not ruim, f'com problema: {ruim}'
    print('OK')

if __name__ == '__main__':
    if '--teste' in sys.argv: teste('../instrumentos')
    else:
        for p, _, n, r, l, nt, u, _ in CATALOGO: print(f'{p:2}. {n:26} {nt}  {u}\n    {GH}{r} | {l}')
