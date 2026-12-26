"""Orquestra gravada (VSCO 2 Community Edition, CC0): https://github.com/sgossner/VSCO-2-CE
Orquestra('VSCO-2-CE').nota('trompas', 62, 2.0, .8)   # na primeira vez baixa sozinha so os instrumentos usados"""
import re, subprocess
from pathlib import Path
import librosa, numpy as np, soundfile as sf
SR = 44100
PASTAS = dict(violinos='Strings/Violin Section/susVib', violinos_trem='Strings/Violin Section/Trem', violinos_spic='Strings/Violin Section/Spic', violas='Strings/Viola Section/susvib', violas_spic='Strings/Viola Section/spic', cellos='Strings/Cello Section/susvib', cellos_spic='Strings/Cello Section/spic', cellos_trem='Strings/Cello Section/trem',
    contrabaixo='Strings/Solo Contrabass/SusVib', trompas='Brass/F Horn/sus', trompas_stac='Brass/F Horn/stac', trombones='Brass/Tenor Trombone/sus', trombones_stac='Brass/Tenor Trombone/stac', trompetes='Brass/Trumpet/sus', tuba='Brass/Tuba/sus', tuba_stac='Brass/Tuba/stac', harpa='Strings/Harp', flauta='Woodwinds/Flute/susvib')
EXTRAS = ['Percussion', 'VSCO 1 Percussion/drums/other/ethnic/giant', 'VSCO 1 Percussion/drums/bass', 'VSCO 1 Percussion/varMetal/Cymbals', 'VSCO 1 Percussion/varMetal/Gong']
CURTAS = ('_spic', '_stac')
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def baixar(raiz):
    git = lambda *a: subprocess.run(['git', *a], check=True)
    git('clone', '-q', '--depth', '1', '--filter=blob:none', '--sparse', 'https://github.com/sgossner/VSCO-2-CE', str(raiz))
    git('-C', str(raiz), 'sparse-checkout', 'set', *PASTAS.values(), *EXTRAS)

class Orquestra:
    def __init__(s, raiz):
        if not Path(raiz).exists(): baixar(raiz)
        s.raiz, s.mapa, s.cache, s.crus = Path(raiz), {}, {}, {}
        for n, p in PASTAS.items():
            it = []
            for f in sorted((s.raiz / p).glob('*.wav')):
                m = re.search(r'_([A-G])(#?)(-?\d)_(?:v(\d))?', f.stem)
                if m: it.append((PC[m[1]] + bool(m[2]) + 12 * (int(m[3]) + (1 if n == 'harpa' else 2)), int(m[4] or 1), f))   # nesta biblioteca o Do central e C3
            if not it: raise FileNotFoundError(f'sem amostras em {s.raiz / p}')
            s.mapa[n] = it
    def ler(s, f):
        if f not in s.crus:
            x, sr = sf.read(f, dtype='float32', always_2d=True); x = x.T[:2]
            if len(x) == 1: x = np.repeat(x, 2, 0)
            if sr != SR: x = librosa.resample(x, orig_sr=sr, target_sr=SR)
            e = np.abs(x).max(0); i = int(np.argmax(e > e.max() * .04)); x = x[:, max(0, i - 200):]
            s.crus[f] = x / (np.percentile(np.abs(x[:, :SR * 2]), 99.5) + 1e-6)
        return s.crus[f]
    def nota(s, inst, m, d, forca=.8, vez=0):
        """Som estereo da nota midi m durante d segundos; forca escolhe a camada de intensidade gravada."""
        it = s.mapa[inst]; perto = min({a for a, _, _ in it}, key=lambda a: abs(a - m)); vs = sorted({v for a, v, _ in it if a == perto}); v = vs[min(len(vs) - 1, int(forca * len(vs)))]
        fs = [f for a, b, f in it if a == perto and b == v]; f = fs[vez % len(fs)]; k = (f, m)
        if k not in s.cache:
            x = s.ler(f); r = 2 ** ((m - perto) / 12)
            s.cache[k] = x if r == 1 else np.stack([np.interp(np.arange(0, x.shape[1] - 1, r), np.arange(x.shape[1]), c) for c in x]).astype(np.float32)
        curta = inst.endswith(CURTAS) or inst == 'harpa'; rel = .25 if curta else .22; x = s.cache[k][:, :int((d + (rel if not curta else 1.2)) * SR)].copy()
        n = min(int(rel * SR), x.shape[1]); x[:, -n:] *= np.linspace(1, 0, n) ** 1.5; x[:, :60] *= np.linspace(0, 1, 60); return x * forca
    def batida(s, caminho, g=1.):
        x = s.ler(s.raiz / caminho).copy(); n = min(4000, x.shape[1]); x[:, -n:] *= np.linspace(1, 0, n); return x * g

if __name__ == '__main__':   # confere se o nome dos arquivos bate com a nota gravada
    import sys
    o = Orquestra(sys.argv[1])
    for n, it in o.mapa.items():
        er = []
        for a, _, f in it[::max(1, len(it) // 7)]:
            x = o.ler(f).mean(0)[2000:2000 + SR]; h = librosa.yin(x, fmin=max(25, 440 * 2 ** ((a - 69 - 14) / 12)), fmax=440 * 2 ** ((a - 69 + 14) / 12), sr=SR, frame_length=8192); er.append(float(np.median(librosa.hz_to_midi(h))) - a)
        print(f'{n:15} {min(i[0] for i in it)}-{max(i[0] for i in it)} camadas {max(i[1] for i in it)} dur {np.median([o.ler(i[2]).shape[1] / SR for i in it[:6]]):.1f}s erro {np.round(er, 1)}')
