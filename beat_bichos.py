"""Beat de rap (trap, 140 BPM, Mi menor) tocado por grilo (chimbal), gibao (melodia) e galinha d'angola (percussao).
uso: python beat_bichos.py grilo.mp3 gibao.mp3 angola.mp3 pasta_saida"""
import sys
from pathlib import Path
import librosa, numpy as np, pedalboard as pb, soundfile as sf
import remix as R
from remix import SR, T, bordas, filtro, tocar

def ler(a): return librosa.load(a, sr=SR, mono=True)[0].astype(np.float32)
def corte(y, a, b, hp, r=.012):
    x = bordas(filtro(y[int(a * SR):int(b * SR)], hp, 'high', 4), .002, r); return (x / np.abs(x).max()).astype(np.float32)
def tom(x, semis, vel=1., formante=False): return pb.time_stretch(x[None], SR, vel, pitch_shift_in_semitones=semis, preserve_formants=formante)[0]

def main(grilo, gibao, angola, saida):
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True); g, m, a = ler(grilo), ler(gibao), ler(angola)
    # recortes medidos nestes tres arquivos  # shortcut: tempos fixos, detectar sozinho quando vierem outros sons
    pulso, cri = corte(g, .716, .752, 2500, .006), corte(g, .668, .812, 2500)
    to, fraco, chamada = corte(a, .47, .61, 500), corte(a, .655, .87, 500), corte(a, .47, .88, 500)
    nota, sobe, cai, yodel, grave = corte(m, 5.88, 6.46, 400, .05), corte(m, 2.95, 3.57, 400, .04), corte(m, .14, .62, 400, .04), corte(m, 3.62, 5.6, 400, .05), corte(m, 7.42, 8.0, 120, .08)
    for _ in range(2):  # o gibao oscila ~1 semitom dentro da nota: nivela em Mi6 para poder virar instrumento
        f0 = librosa.pyin(nota, fmin=900, fmax=1800, sr=SR, hop_length=256)[0]; h = librosa.hz_to_midi(f0); ok = np.flatnonzero(~np.isnan(h))
        nota = tom(nota, np.clip(88 - np.interp(np.arange(len(nota)) / 256, ok, h[ok]), -2, 2).astype(np.float64))
    cache = {}
    def gib(n, d):  # gibao como instrumento
        if n not in cache: cache[n] = tom(nota, n - 88, .5)
        x = cache[n]; x = x[1200:1200 + int(d * SR)]; return bordas(x, .012, min(.12, d / 3))
    longa = {}
    def coro(n, d):
        if n not in longa: longa[n] = [tom(nota[3000:-5000], n - 88 + c, .1, True) for c in (-.1, .1)]
        return np.stack([bordas(x[:int(d * SR)], .25, .35) for x in longa[n]])
    plano = [('intro', 8), ('refrao', 8), ('verso', 16), ('refrao', 8), ('verso', 16), ('refrao', 16), ('final', 4)]
    P = R.Projeto(140, sum(n for _, n in plano)); st = P.passo; K = R.bateria('funk'); rg = R.rng
    BX = [40, 40, 36, 36, 33, 33, 35, 35]; AC = [(64, 67, 71)] * 2 + [(60, 64, 67)] * 2 + [(60, 64, 69)] * 2 + [(63, 66, 71)] * 2
    MEL = [[(0, 6, 88), (8, 3, 83), (12, 4, 86)], [(0, 9, 83)], [(0, 6, 84), (8, 3, 79), (12, 4, 83)], [(0, 9, 79)],
           [(0, 6, 81), (8, 3, 76), (12, 4, 84)], [(0, 7, 83), (8, 7, 81)], [(0, 6, 83), (8, 3, 87), (12, 4, 78)], None]
    BUMBO = [(0, 6, 10), (0, 3, 11), (0, 7, 10), (0, 3, 6, 14)]
    sin = [0, 3, 6, 8, 11, 14]
    c0 = 0; marcas = []
    for sec, nc in plano:
        marcas.append((sec, c0)); ref = sec == 'refrao'; cheio = ref or sec == 'verso'
        for c in range(nc):
            s = (c0 + c) * 16; k = c % 8; bx, ac = BX[k], AC[k]; ult = c == nc - 1; pausa = ult and sec != 'final'
            # --- grilo = chimbal
            if cheio or sec == 'intro' and c >= 4:
                for p in range(0, 16, 2):
                    if p >= 14 and c % 2: continue
                    P.som('grilo', pulso, s + p, (.62 if p % 4 == 0 else .42) * rg.uniform(.9, 1.05), .18); P.nota('grilo_chimbal', 42, s + p, 1, 90)
                if c % 2:                                              # rufada em tercina / fusa, subindo de tom
                    n = 6 if c % 4 == 1 else 8
                    for i in range(n): P.som('grilo', tom(pulso, i * (.5 if c % 4 == 1 else -.6)), s + 14 + 2 * i / n if n == 6 else s + 12 + 4 * i / n, .3 + .04 * i, .18 - .06 * i); P.nota('grilo_chimbal', 42, s + 14 + 2 * i / n, .25, 70 + 5 * i)
                P.som('grilo', cri, s + 10, .3, -.45)
            if sec in ('intro', 'final'):                              # o mato: grilo inteiro ao fundo
                for p in (0, 4, 8, 12): P.som('grilo', cri, s + p, .28, -.3 if p % 8 else .3)
            # --- galinha d'angola = caixa e respostas
            if cheio:
                P.som('angola', tom(fraco, -8.5) if ref else tom(fraco, -13.5), s + 8, .62); P.som('bateria', K['clap'], s + 8, .75); P.som('bateria', K['caixa'], s + 8, .45); P.nota('caixa', 38, s + 8, 1, 115)
                if c % 4 == 3:
                    for p, x, f in ((11, to, .4), (12, fraco, .5), (14, to, .4), (15, fraco, .45)): P.som('angola', tom(x, -1.5), s + p, f, .35)
                elif c % 2 == 0: P.som('angola', tom(to, -6.5), s + 5, .3, -.35); P.som('angola', tom(to, -8.5), s + 13, .26, .35)
            if sec == 'intro' and c in (3, 5, 7) or sec == 'final' and c == 3: P.som('angola', chamada, s + 8, .5, .3); P.som('angola', chamada, s + 12, .4, -.3)
            # --- 808 e bumbo
            if cheio:
                ps = [p for p in BUMBO[c % 4] if not (pausa and p >= 8)]
                for i, p in enumerate(ps):
                    d = min((ps[i + 1] if i + 1 < len(ps) else (8 if pausa else 16)) - p, 7); n = bx + (12 if p == 14 else 0)
                    P.som('bumbo', K['kick'], s + p, 1); P.kicks.append(s + p); P.som('808', tocar('808', n, d * st), s + p, .8); P.nota('808', n, s + p, d, 110); P.nota('bumbo', 36, s + p, 1, 115)
            # --- gibao
            if ref:
                if MEL[k]:
                    for i, (p, d, n) in enumerate(MEL[k]):
                        P.som('gibao', gib(n - 12, d * st), s + p, .6); P.nota('gibao_melodia', n - 12, s + p, d, 105)
                        if i == 0 and k % 2 == 0: P.som('gibao', tom(sobe, n - 87.4), s + p, .34, .2)     # uivo original em cima
                        elif c >= 8: P.som('gibao', gib(n, d * st), s + p, .2, -.2)
                else: P.som('gibao', tom(yodel, .1, 1.98 / (15 * st)), s, .55)                                 # solo dele: termina em Re#, puxa de volta pro Mi
            if sec == 'intro' and c in (0, 4): P.som('gibao', tom(sobe, .6), s, .4, -.2); P.som('gibao', tom(cai, .6 - 7), s + 8, .3, .3)
            if sec == 'intro' and ult: P.som('gibao', tom(yodel, .1, 1.98 / (13 * st)), s, .5)
            if sec == 'verso' and c % 8 == 7: P.som('gibao', tom(cai, 8.6 - 12), s + 4, .3, -.35)              # resposta curta, deixa espaco pro MC
            if sec == 'verso' and c % 8 == 3: P.som('gibao', tom(sobe, .6 - 12), s + 10, .24, .4)
            if cheio and c % 4 == 0: P.som('gibao', tom(grave, 40 - 39.6 - 12), s, .35)
            if c % 2 == 0 and (ref or sec in ('intro', 'final') or c >= 8):
                for i, n in enumerate(ac): P.som('coro_gibao', coro(n, 32 * st if not (pausa) else 8 * st), s, .3 if ref else .2, (i - 1) * .5)
            # --- sino escuro de apoio
            if not (pausa and sec == 'verso'):
                for i, p in enumerate(sin if k % 2 == 0 else sin[:4]):
                    n = (ac[2], ac[0] + 12, ac[1] + 12, ac[2], ac[1] + 12, ac[0] + 12)[i]
                    P.som('sino', tocar('rhodes', n + 12, 2 * st), s + p, .2 if ref else .26, (-1) ** i * .25); P.nota('sino', n + 12, s + p, 2, 80)
        if ref:
            t = T(2); P.som('efeitos', bordas(filtro(R.rng.standard_normal(len(t)), 4000, 'high') * np.exp(-t * 2.4), .001, .1), c0 * 16, .22)
        c0 += nc
    P.som('808', tocar('808', 40, 2), c0 * 16, .6); P.som('gibao', gib(76, .55), c0 * 16, .4)
    # --- mixagem
    b = pb.Pedalboard; q = 60 / 140 * .75
    par = lambda *x: pb.Mix([pb.Gain(0), *x]); sala = lambda g, t=.6: b([pb.HighpassFilter(300), pb.Reverb(t, .45, 1, 0, 1), pb.Gain(g)]); eco = lambda g: b([pb.HighpassFilter(400), pb.Delay(q, .38, 1), pb.LowpassFilter(3500), pb.Gain(g)])
    fx = {'grilo': b([pb.LowpassFilter(14000), par(sala(-22, .3))]), 'angola': b([pb.LowpassFilter(8500), pb.Compressor(-18, 3, 3, 80), par(sala(-14, .4), eco(-20))]),
          'gibao': b([pb.HighpassFilter(180), pb.PeakFilter(2600, -3, 1), pb.Compressor(-20, 3, 5, 120), par(sala(-9, .8), eco(-11))]), 'coro_gibao': b([pb.HighpassFilter(180), pb.LowpassFilter(3000), pb.Chorus(.5, .3, mix=.4), par(sala(-5, .9))]),
          'sino': b([pb.LowpassFilter(5000), par(sala(-9, .8), eco(-14))]), 'bateria': b([pb.Compressor(-12, 3, 8, 80), par(sala(-15, .35))]), 'bumbo': b([]), '808': b([pb.Distortion(5), pb.LowpassFilter(3500), pb.Gain(-4)]), 'efeitos': b([par(sala(-8, .8))])}
    vol = {'grilo': 1.0, 'angola': 1.45, 'gibao': 1.25, 'coro_gibao': .6, 'sino': .7, 'bateria': 1.2, 'bumbo': .75, '808': .42, 'efeitos': .8}
    duck = np.ones(P.n, np.float32); n = int(.12 * SR); cv = 1 - np.linspace(1, 0, n) ** 1.6
    for k in P.kicks: p = int(k * st * SR); duck[p:p + n] = np.minimum(duck[p:p + n], cv[:max(0, P.n - p)])
    f = {k: (fx[k](v, SR) * vol[k] * (1 - w + w * duck)).astype(np.float32) for k, v in P.faixas.items() for w in [{'808': .8, 'coro_gibao': .5}.get(k, 0)]}
    x = sum(f.values()); x *= .5 / np.abs(x).max(); x = b([pb.HighpassFilter(28), pb.Compressor(-15, 2, 20, 150)])(x, SR)
    y, l = R.exportar(x, f'{saida}/beat_bichos', -10.5); pasta = saida / 'faixas'; pasta.mkdir(exist_ok=True); pico = max(np.abs(v).max() for v in f.values())
    for k, v in f.items(): sf.write(pasta / f'{k}.flac', (v / pico * .9).T, SR, 'PCM_16')
    P.salvar_midi(pasta / 'notas.mid'); seg = lambda c: f'{int(c * 240 / 140) // 60}:{int(c * 240 / 140) % 60:02d}'
    (pasta / 'LEIA.txt').write_text('BPM 140 | Mi menor\nNo FL Studio: BPM 140 e arraste os FLAC para a Playlist, todos no compasso 1.\n' + '\n'.join(f'{seg(c)}  {s}' for s, c in marcas))
    print('LUFS', l, [(s, seg(c)) for s, c in marcas]); assert np.isfinite(y).all() and np.abs(y).max() < .95
if __name__ == '__main__': main(*sys.argv[1:5])
