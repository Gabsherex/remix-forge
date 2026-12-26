"""Beat de rap (trap, 140 BPM, La menor) tocado por 7 passaros brasileiros, no estilo do beat_bichos.
uso: python passaros.py pasta_com_mp3 saida   (sabia, canario, pomba, bemtevi, galo, azulao, papagaio .mp3)"""
import sys
from pathlib import Path
from types import SimpleNamespace
import librosa, numpy as np, pedalboard as pb, soundfile as sf
import remix as R
from remix import SR, T, bordas, filtro, tocar
from beat_bichos import corte, ler, tom
BPM = 140; st = 15 / BPM

def nivelar(x, lo, hi):
    """Tira o deslize do canto e devolve (som reto, nota): assim ele vira instrumento afinado."""
    f = lambda x: librosa.hz_to_midi(librosa.pyin(x, fmin=lo, fmax=hi, sr=SR, frame_length=2048, hop_length=256)[0])
    for _ in range(3):
        m = f(x); ok = np.flatnonzero(~np.isnan(m)); alvo = np.nanmedian(m)
        x = tom(x, np.clip(alvo - np.interp(np.arange(len(x)) / 256, ok, m[ok]), -5, 5).astype(np.float64))
    m = f(x); return x, float(np.nanmedian(m)), float(np.nanstd(m))

def carregar(pasta):
    """Recorta e afina os passaros. Devolve um objeto com os sons e a funcao ave(nome, nota, duracao)."""
    p = Path(pasta)
    s = {n: ler(p / f'{n}.mp3') for n in 'sabia canario pomba bemtevi galo azulao papagaio'.split()}
    # shortcut: tempos medidos nestes sete arquivos, detectar sozinho quando vierem outros
    c = lambda n, a, b, hp, r=.02: corte(s[n], a, b, hp, r)
    bem, te, vi = c('bemtevi', 2.72, 2.88, 1300), c('bemtevi', 3.16, 3.36, 1300), c('bemtevi', 3.38, 3.76, 1300, .06)
    zap = [c('canario', a, a + .16, 2500, .05) for a in (1.60, 2.43, 2.73, 3.24, 3.45, 3.68)]
    galo = c('galo', 3.20, 5.86, 350, .08); arrulho = filtro(c('pomba', 2.40, 3.22, 300, .08), 1100); arrulho = (arrulho / np.abs(arrulho).max()).astype(np.float32)
    frase_s = c('sabia', 1.38, 5.16, 1300, .05); frase_a = c('azulao', .20, 4.86, 1800, .05); corrida = c('azulao', 6.48, 8.54, 1800, .04)
    INST = {}
    for n, (a, b, hp, lo, hi) in dict(papagaio=(2.02, 2.52, 250, 350, 1100), sabia=(3.60, 3.87, 1300, 1300, 3500)).items():
        x = c(n, a, b, hp, .03)
        x, nota, desv = nivelar(x, lo, hi); INST[n] = (x, nota); print(n, 'nota', round(nota, 2), 'oscila', round(desv, 2))
    cache = {}
    def ave(n, m, d, lento=.45):
        k = (n, m, lento)
        if k not in cache: cache[k] = tom(INST[n][0], m - INST[n][1], lento, n == 'papagaio')
        x = cache[k][900:]; x = np.tile(x, int(d * SR / len(x)) + 1)[:int(d * SR)] if len(x) < d * SR else x[:int(d * SR)]
        t = np.arange(len(x)) / SR; return bordas(x * (.75 + .25 * np.exp(-t * 6)), .01, min(.08, d / 3))
    return SimpleNamespace(**locals())

def main(pasta, saida):
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True); A = carregar(pasta)
    c, ave, bem, te, vi, zap, galo, arrulho, frase_s, frase_a, corrida = (getattr(A, k) for k in 'c ave bem te vi zap galo arrulho frase_s frase_a corrida'.split())
    chim, co = [bordas(z[:int(.05 * SR)], .001, .02) for z in zap], c('galo', 3.22, 3.43, 350, .05)
    BX = [45, 45, 43, 43, 41, 41, 40, 40]; AC = [(60, 64, 69)] * 2 + [(59, 62, 67)] * 2 + [(60, 65, 69)] * 2 + [(59, 64, 68)] * 2
    MEL = [[(0, 6, 76), (8, 3, 72), (12, 4, 74)], [(0, 5, 71), (6, 8, 69)], [(0, 6, 74), (8, 3, 71), (12, 4, 72)], [(0, 9, 67)],
           [(0, 6, 77), (8, 3, 72), (12, 4, 76)], [(0, 7, 72), (8, 7, 69)], [(0, 6, 71), (8, 3, 76), (12, 4, 80)], None]
    BUMBO = [(0, 6, 10), (0, 3, 11), (0, 7, 10), (0, 3, 6, 14)]
    plano = [('intro', 8), ('refrao', 8), ('verso', 16), ('refrao', 8), ('verso', 16), ('refrao', 16), ('final', 4)]
    P = R.Projeto(BPM, sum(n for _, n in plano)); K = R.bateria('funk'); rg = R.rng; c0 = 0; marcas = []
    def bemtevi(q, g, pan, sem=0.):
        for x, d in ((bem, 0), (te, 3), (vi, 4)): P.som('bemtevi', tom(x, sem) if sem else x, q + d, g, pan)
    for sec, nc in plano:
        marcas.append((sec, c0)); ref = sec == 'refrao'; cheio = ref or sec == 'verso'; ini = c0 * 16
        for n in range(nc):
            q = ini + 16 * n; k = n % 8; bx, ac = BX[k], AC[k]; ult = n == nc - 1; pausa = ult and sec != 'final'
            # canario = chimbal, com rufadas
            if cheio or sec == 'intro' and n >= 4:
                for a in range(0, 16, 2):
                    if a >= 12 + 2 * (n % 4 == 1) and n % 2: continue
                    P.som('canario', chim[(n + a) % 6], q + a, (.6 if a % 4 == 0 else .4) * rg.uniform(.9, 1.05), .18); P.nota('canario_chimbal', 42, q + a, 1, 90)
                if n % 2:
                    m, de, dur = (6, 14, 2) if n % 4 == 1 else (8, 12, 4)
                    for i in range(m): P.som('canario', tom(chim[1], i * (.5 if m == 6 else -.6)), q + de + dur * i / m, .3 + .04 * i, .18 - .06 * i); P.nota('canario_chimbal', 42, q + de + dur * i / m, .25, 70 + 5 * i)
                P.som('canario', zap[n % 6], q + 10, .3, -.45)
            # bem-te-vi + galo = caixa; bem-te-vi inteiro responde
            if cheio:
                P.som('bemtevi', tom(te, -12), q + 8, .45); P.som('galo', tom(co, -7), q + 8, .4); P.som('bateria', K['clap'], q + 8, .75); P.som('bateria', K['caixa'], q + 8, .45); P.nota('caixa', 38, q + 8, 1, 115)
                if n % 4 == 3: bemtevi(q + 10, .55, .3)
                elif n % 2 == 0: P.som('galo', tom(co, -12), q + 5, .24, -.35); P.som('galo', tom(co, -10), q + 13, .2, .35)
                # 808 e bumbo
                ps = [a for a in BUMBO[n % 4] if not (pausa and a >= 8)]
                for i, a in enumerate(ps):
                    d = min((ps[i + 1] if i + 1 < len(ps) else (8 if pausa else 16)) - a, 7); m = bx + (12 if a == 14 else 0)
                    P.som('bumbo', K['kick'], q + a, 1); P.kicks.append(q + a); P.som('808', tocar('808', m, d * st), q + a, .8); P.nota('808', m, q + a, d, 110); P.nota('bumbo', 36, q + a, 1, 115)
            # papagaio = melodia, sabia dobra na repeticao; azulao fecha a frase
            if ref:
                for i, (a, d, m) in enumerate(MEL[k] or []):
                    P.som('papagaio', ave('papagaio', m, d * st), q + a, .7); P.nota('papagaio_melodia', m, q + a, d, 105)
                    if nc == 16 and n >= 8 or i == 0 and k % 2 == 0: P.som('sabia', ave('sabia', m + 24, d * st), q + a, .24, .25); P.nota('sabia_melodia', m + 24, q + a, d, 90)
                if not MEL[k]: P.som('azulao', tom(corrida, 0, 2.06 / (15 * st)), q, .5, -.1)
            if sec == 'verso' and k == 3: P.som('sabia', tom(c('sabia', 3.44, 4.32, 1300, .05), 0), q + 9, .22, .4)
            if sec == 'verso' and k == 7: P.som('azulao', tom(corrida[:SR], 0), q + 1, .26, -.35)
            # coro de papagaio; pomba faz o arrulho (a gravacao tem vento demais para virar acorde)
            if n % 2 == 0 and (ref or sec in ('intro', 'final') or n >= 8):
                for i, m in enumerate(ac): P.som('coro_papagaio', bordas(ave('papagaio', m, 32 * st, .1), .3, .4), q, .26 if ref else .2, (i - 1) * .5); P.nota('coro_papagaio', m, q, 32, 70)
            if cheio and n % 4 == 0 or sec == 'intro' and n % 2: P.som('pomba', tom(arrulho, -.5 if sec == 'intro' else -12.5), q, .7, -.2)
            # sino de apoio
            if not (pausa and sec == 'verso'):
                for i, a in enumerate((0, 3, 6, 8, 11, 14) if k % 2 == 0 else (0, 3, 6, 8)):
                    m = (ac[2], ac[0] + 12, ac[1] + 12, ac[2], ac[1] + 12, ac[0] + 12)[i]; P.som('sino', tocar('rhodes', m + 12, 2 * st), q + a, .2 if ref else .26, (-1) ** i * .25); P.nota('sino', m + 12, q + a, 2, 80)
        if sec == 'intro':   # amanhecer: cantos inteiros; o galo termina quando o beat entra
            P.som('sabia', frase_s, ini + 8, .36, .25); P.som('azulao', frase_a, ini + 58, .16, -.4); bemtevi(ini + 48, .5, -.3); bemtevi(ini + 88, .5, .3); P.som('galo', galo, ini + 126 - 2.58 / st, .7)
        if sec == 'verso': P.som('galo', galo, ini + nc * 16 - 1 - 2.58 / st, .34, .1)
        if sec == 'final': P.som('sabia', frase_s, ini + 6, .34, .25); bemtevi(ini + 44, .5, -.3)
        if ref: t = T(2); P.som('efeitos', bordas(filtro(rg.standard_normal(len(t)), 4000, 'high') * np.exp(-t * 2.4), .001, .1), ini, .22)
        c0 += nc
    P.som('808', tocar('808', 45, 2), c0 * 16, .6); P.som('papagaio', ave('papagaio', 69, .55), c0 * 16, .4)
    # mixagem
    b = pb.Pedalboard; par = lambda *x: pb.Mix([pb.Gain(0), *x]); eco = lambda g: b([pb.HighpassFilter(400), pb.Delay(3 * st, .35, 1), pb.LowpassFilter(5000), pb.Gain(g)]); sala = lambda g, t=.7: b([pb.HighpassFilter(300), pb.Reverb(t, .4, 1, 0, 1), pb.Gain(g)])
    fx = {'papagaio': b([pb.HighpassFilter(220), pb.Compressor(-20, 3, 5, 100), pb.PeakFilter(3000, 3, 1), pb.LowpassFilter(9000), par(eco(-14), sala(-13))]), 'sabia': b([pb.HighpassFilter(1200), par(eco(-12), sala(-8, .85))]), 'bemtevi': b([pb.HighpassFilter(1200), par(eco(-13), sala(-11))]),
          'azulao': b([pb.HighpassFilter(1700), par(sala(-9, .8))]), 'canario': b([pb.HighpassFilter(2200), pb.LowpassFilter(12000), par(sala(-16, .4))]), 'galo': b([pb.HighpassFilter(300), pb.Compressor(-18, 3, 5, 100), par(eco(-12), sala(-8, .85))]),
          'pomba': b([pb.HighpassFilter(170), pb.LowpassFilter(1800), pb.Chorus(.4, .25, mix=.35), par(sala(-7, .85))]), 'coro_papagaio': b([pb.HighpassFilter(200), pb.LowpassFilter(3000), pb.Chorus(.5, .3, mix=.4), par(sala(-4, .9))]), 'sino': b([pb.LowpassFilter(5000), par(sala(-9, .8), eco(-14))]), '808': b([pb.Distortion(5), pb.LowpassFilter(3500), pb.Gain(-4)]),
          'bumbo': b([]), 'bateria': b([pb.Compressor(-12, 3, 8, 80), par(sala(-15, .35))]), 'efeitos': b([par(sala(-8))])}
    vol = dict(papagaio=2.1, sabia=1.3, bemtevi=1.0, azulao=1.0, canario=1.0, galo=1.0, pomba=1.0, coro_papagaio=.7, sino=.7, bateria=1.2, bumbo=.75, efeitos=.8); vol['808'] = .42
    duck = np.ones(P.n, np.float32); n = int(.13 * SR); cv = 1 - np.linspace(1, 0, n) ** 1.6
    for k in P.kicks: i = int(k * st * SR); duck[i:i + n] = np.minimum(duck[i:i + n], cv[:max(0, P.n - i)])
    f = {}
    for k, v in P.faixas.items(): w = {'808': .8, 'coro_papagaio': .5}.get(k, 0); f[k] = (fx[k](v, SR) * vol[k] * (1 - w + w * duck)).astype(np.float32)
    x = sum(f.values()); x *= .5 / np.abs(x).max(); x = b([pb.HighpassFilter(28), pb.Compressor(-15, 2, 20, 150)])(x, SR)
    y, l = R.exportar(x, f'{saida}/beat_passaros', -10.5); fa = saida / 'faixas'; fa.mkdir(exist_ok=True); pico = max(np.abs(v).max() for v in f.values())
    for k, v in f.items(): sf.write(fa / f'{k}.flac', (v / pico * .9).T, SR, 'PCM_16')
    P.salvar_midi(fa / 'notas.mid'); seg = lambda c: f'{int(c * 240 / BPM) // 60}:{int(c * 240 / BPM) % 60:02d}'
    (fa / 'LEIA.txt').write_text(f'BPM {BPM} | La menor\nNo FL Studio: BPM {BPM} e arraste os FLAC para a Playlist, todos no compasso 1.\n' + '\n'.join(f'{seg(c)}  {s}' for s, c in marcas))
    print('LUFS', l, [(s, seg(c)) for s, c in marcas]); assert np.isfinite(y).all() and np.abs(y).max() < .95
if __name__ == '__main__': main(*sys.argv[1:3])
