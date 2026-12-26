"""Confere um remix: python teste.py musica.mp3 [estilo]. Falha se a voz sair do tempo ou o volume estourar."""
import sys, tempfile, librosa, numpy as np, soundfile as sf, remix
SR = remix.SR
def atrasos(i):
    """Compara o espectro da voz original (deformado pelo mapa) com o da voz esticada: atraso em ms por janela de 2 s."""
    F = lambda x: librosa.power_to_db(librosa.feature.melspectrogram(y=x.mean(0), sr=SR, hop_length=441, n_mels=60), top_db=60)
    A, B = F(i['voz_antes']), F(i['voz_depois']); t, g = zip(*i['pares']); col = 30 / i['bpm']; alto = A.mean(0).max(); r = []
    for s in np.arange(1, min(120, g[-1] * col - 3), 2.):
        f = np.arange(int(s * 100), int(s * 100) + 200); a = A[:, np.clip((np.interp(f / 100 / col, g, t) * 100).astype(int), 0, A.shape[1] - 1)]
        if a.mean() < alto - 25: continue  # silencio
        a = a - a.mean(); r.append(10 * max(range(-30, 31), key=lambda d: np.corrcoef(a.ravel(), B[:, np.clip(f + d, 0, B.shape[1] - 1)].ravel())[0, 1]))
    return np.array(r)
if __name__ == '__main__':
    est = (sys.argv[2:3] or ['funk'])[0]
    with tempfile.TemporaryDirectory() as d:
        i = remix.remixar(sys.argv[1], est, saida=d); y, _ = sf.read(f'{d}/remix_{est}.wav')
    r = atrasos(i); print(est, i['bpm'], i['tom'], 'LUFS', i['lufs'], 'atraso da voz (ms):', r)
    assert np.isfinite(y).all() and np.abs(y).max() < .95 and -13 < i['lufs'] < -8
    assert len(r) and np.median(np.abs(r)) <= 30 and (np.abs(r) <= 60).mean() > .8
    print('OK')
