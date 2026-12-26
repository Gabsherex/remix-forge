"""Epico orquestral (90 BPM, Re menor -> Mi menor) com baleia, lobo, cascavel, onca e harpia + orquestra gravada (VSCO 2 CE).
uso: python imponentes.py pasta_com_mp3 pasta_da_VSCO-2-CE saida"""
import sys
from pathlib import Path
import numpy as np, pedalboard as pb, soundfile as sf
import remix as R
from remix import SR, T, bordas, filtro, tocar
from beat_bichos import corte, ler, tom
from passaros import nivelar
from orquestra import Orquestra
BPM = 90; st = 15 / BPM

def main(pasta, vsco, saida):
    p = Path(pasta); saida = Path(saida); saida.mkdir(parents=True, exist_ok=True); rg = R.rng; O = Orquestra(vsco)
    s = {n: ler(p / f'{n}.mp3') for n in 'onca harpia baleia lobo cascavel'.split()}; c = lambda n, a, b, hp, r=.05: corte(s[n], a, b, hp, r)
    # shortcut: tempos medidos nestes cinco arquivos
    canto1, canto2, canto3 = c('baleia', .55, 3.60, 180, .3), c('baleia', 3.70, 8.70, 180, .6), c('baleia', 9.15, 13.7, 180, .6)
    uivo1, uivo2 = c('lobo', .05, 5.60, 200, .5), c('lobo', 5.72, 10.2, 200, .5)
    ts_ = np.arange(len(uivo1)) / SR; uivo1 = tom(uivo1, np.interp(ts_, [0, .72, .92, 2.65, 2.95, 9], [1.1, 1.1, -.1, -.1, 1.2, 1.2]).astype(np.float64)); uivo2 = tom(uivo2, -.3)   # uivo vira La-Re-La
    grito = [filtro(c('harpia', a, a + 1.25, 1800, .15), 7000) for a in (3.72, 6.12, 8.55, 11.02, 13.46)]; grito = [(g / np.abs(g).max()).astype(np.float32) for g in grito]
    rugido, longo, bufo = c('onca', .92, 2.62, 45, .2), c('onca', 3.80, 6.90, 45, .4), c('onca', 7.05, 7.44, 45, .06); choc = c('cascavel', 2.0, 7.2, 2500, .3)
    INST = {}
    for n, (x, lo, hi) in dict(baleia=(c('baleia', .75, 2.95, 200), 330, 620), lobo=(c('lobo', 3.45, 5.45, 200), 250, 700)).items(): INST[n] = nivelar(x, lo, hi)[:2]
    cache = {}
    def voz(n, m, d, sobe=0., ataque=.09, lento=.5):
        k = (n, m, sobe, lento)
        if k not in cache:
            x, nt = INST[n]; cv = m - nt + (sobe * -np.exp(-np.arange(len(x)) / SR * 9) if sobe else 0.); cache[k] = tom(x, cv if sobe else float(cv), lento, n == 'lobo')
        return bordas(cache[k][:int(d * SR)], ataque, min(.35, d / 3))
    def chocalho(d, g0, g1): i = rg.integers(0, len(choc) - int(d * SR) - 1); return bordas(choc[i:i + int(d * SR)] * np.linspace(g0, g1, int(d * SR)), .002, min(.03, d / 3))
    V1 = 'VSCO 1 Percussion/'; G = V1 + 'drums/other/ethnic/giant/'
    gigante = [O.batida(G + f) for f in ('mallet/EthnicLargeMallet_hit_ff_1.wav', 'mallet/EthnicLargeMallet_hit_ff_2.wav', 'sticks/EthnicLargeSticks_hit_fff_1.wav', 'hand/EthnicLargeHand_hit_ff_1.wav')]; manso = [O.batida(G + f) for f in ('mallet/EthnicLargeMallet_hit_mf_1.wav', 'sticks/EthnicLargeSticks_hit_mf_1.wav', 'sticks/EthnicLargeSticks_hit_mf_2.wav')]
    bumbao = [O.batida(V1 + f'drums/bass/bdrum_fff_{i}.wav') for i in (1, 2)]; afina = lambda x, r: np.stack([np.interp(np.arange(0, x.shape[1] - 1, r), np.arange(x.shape[1]), k) for k in x]).astype(np.float32)
    timp = O.batida('Percussion/Timpani/Timpani1_Hit_v3_rr1_Sum.wav'); rufo = afina(O.batida('Percussion/Timpani/Rolls/Timpani1_Roll_v5_rr1_Sum.wav'), 2 ** ((45 - TIMPANO) / 12))
    gongo, gongo_p, prato, cresc = O.batida('Percussion/gongHit_fff.wav'), O.batida('Percussion/gongHit_p.wav'), O.batida(V1 + 'varMetal/Cymbals/clash/crash_hit_fff_loose.wav'), O.batida('Percussion/susCymb1-cresc-Long_v1.wav')
    t = T(4); impacto = bordas(np.tanh(1.6 * np.sin(2 * np.pi * (31 * t + 5 * (1 - np.exp(-t * 6))))) * np.exp(-t * 1.1), .001, .6)
    # harmonia: baixo, acorde fechado
    AC = {'Dm': (38, (57, 62, 65)), 'Bb': (34, (58, 62, 65)), 'F': (41, (57, 60, 65)), 'C': (36, (55, 60, 64)), 'Gm': (31, (58, 62, 67)), 'A': (33, (57, 61, 64))}
    H = ['Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'Gm', 'A']
    TEMA = [[(0, 8, 62), (8, 8, 69)], [(0, 6, 70), (6, 2, 69), (8, 8, 65)], [(0, 8, 69), (8, 4, 67), (12, 4, 65)], [(0, 12, 67), (12, 4, 64)], [(0, 8, 62), (8, 8, 69)], [(0, 8, 74), (8, 8, 72)], [(0, 8, 70), (8, 4, 69), (12, 4, 67)], [(0, 15, 69)]]
    CONTRA = [[(0, 16, 77)], [(0, 8, 77), (8, 8, 74)], [(0, 16, 72)], [(0, 8, 72), (8, 8, 76)], [(0, 16, 77)], [(0, 8, 77), (8, 8, 81)], [(0, 8, 82), (8, 8, 79)], [(0, 8, 76), (8, 8, 73)]]   # violinos no alto, por cima do tema
    plano = [('abismo_baleia', 8), ('noite_lobo', 8), ('deserto_cascavel', 8), ('selva_onca', 8), ('ceu_harpia', 5), ('todos_juntos', 16), ('cadencia', 2), ('despedida', 5)]
    P = R.Projeto(BPM, sum(n for _, n in plano) + 1); c0 = 0; marcas = []; vz = [0]
    PAN = dict(violinos=-.35, violinos_trem=-.35, violinos_spic=-.4, violas=.1, violas_spic=.1, cellos=.35, cellos_spic=.35, cellos_trem=.35, contrabaixo=.3, trompas=-.25, trompas_stac=-.25, trombones=.25, trombones_stac=.25, trompetes=.1, tuba=.2, tuba_stac=.2, harpa=-.5, flauta=.05)
    GRUPO = {'v': 'cordas', 'c': 'cordas', 't': 'metais', 'h': 'harpa', 'f': 'flauta'}
    def toca(i, m, q, d, f, g=1.):
        """instrumento da orquestra; notas longas entram um tico antes, porque arco e sopro demoram a abrir"""
        curta = '_spic' in i or '_stac' in i or i == 'harpa'; x = O.nota(i, m, d * st + (0 if curta else .12), f, vz[0]); vz[0] += 1; pn = PAN[i]; x = x * np.array([[min(1, 1 - pn)], [min(1, 1 + pn)]], np.float32)
        P.som(GRUPO[i[0]] if not curta or i == 'harpa' else ('cordas_curtas' if i[0] in 'vc' else 'metais'), x, max(0, q - (0 if curta else .45) + rg.uniform(-.04, .04)), g); P.nota(i, m, q, d, 40 + 80 * f)
    def bate(x, q, g, faixa='tambores', pan=0.): P.som(faixa, x * np.array([[min(1, 1 - pan)], [min(1, 1 + pan)]], np.float32), max(0, q + rg.uniform(-.03, .03)), g)
    def timpano(n, q, g): bate(afina(timp, 2 ** ((((n - TIMPANO + 6) % 12) - 6) / 12)), q, g, 'timpanos'); P.nota('timpanos', 36 + n % 12, q, 2, 100)
    def onca(x, q, g, pan=0.): P.som('onca', x, q, g, pan); P.som('onca', tom(x, -7), q, g * .45, pan)
    for sec, nc in plano:
        marcas.append((sec, c0)); ini = c0 * 16; todos = sec == 'todos_juntos'
        for n in range(nc):
            q = ini + 16 * n; up = 2 if todos and n >= 8 or sec in ('cadencia', 'despedida') else 0; pr = n / nc
            nome = {'abismo_baleia': ('Dm', 'Dm', 'Bb', 'Bb', 'Dm', 'Dm', 'Gm', 'A'), 'ceu_harpia': ('Bb', 'C', 'Gm', 'A', 'A'), 'cadencia': ('Bb', 'A'), 'despedida': ('Dm',) * 5}.get(sec, H)[n % 8]
            bx, ac = AC[nome]; bx += up; ac = [a + up for a in ac]; mudo = sec == 'ceu_harpia' and n == 4
            if mudo: continue                                                     # um compasso de silencio: so a respiracao da onca
            if sec == 'abismo_baleia':
                f = .15 + .25 * pr; toca('contrabaixo', max(bx, 30), q, 16, f, .55); toca('cellos', bx + 12 if bx < 36 else bx, q, 16, f, .3)
                if n >= 4: toca('violas', ac[0], q, 16, .15, .25); toca('cellos', ac[1] - 12, q, 16, .15, .25)
                if n % 2: [toca('harpa', m, q + 2 * i, 3, .5, .4) for i, m in enumerate((bx + 24, ac[0] + 12, ac[1] + 12, ac[2] + 12))]
            if sec == 'noite_lobo':
                toca('contrabaixo', max(bx, 30), q, 16, .4, .55); toca('cellos', bx + 12, q, 16, .4, .45)
                for m in (ac[1], ac[2]): toca('violas', m, q, 16, .35, .4)
                for m in (ac[0] + 12, ac[2] + 12): toca('violinos_trem', m, q, 16, .2, .3 + .15 * pr)
                if n >= 4: [toca('trompas', m, q, 16, .2, .4) for m in (ac[0], ac[1])]
            if sec == 'deserto_cascavel':
                toca('contrabaixo', max(bx, 30), q, 16, .5, .5)
                for a in range(16):
                    m = (ac[0], ac[0], ac[1], ac[0], ac[2], ac[0], ac[1], ac[0])[a % 8]; fo = .45 + .35 * pr + (.15 if a % 4 == 0 else 0)
                    toca('cellos_spic', m - 12, q + a, .8, fo, .6)
                    if n >= 2: toca('violas_spic', m, q + a, .8, fo, .5)
                    if n >= 4 and a % 2 == 0: toca('violinos_spic', m + 12, q + a, .8, fo, .45)
                for a, g in ((0, 1), (6, .55), (10, .7)) if n >= 2 else ((0, .7),): bate(manso[(n + a) % 3], q + a, g * (.45 + .4 * pr), pan=.3 * np.sin(a))
                if n >= 2: timpano(bx, q, .4 + .3 * pr); timpano(bx + 7, q + 14, .3 + .3 * pr)
                if n in (4, 5): [toca('trompas', m + (0 if m > 60 else 0), q + a, d, .45, .7) for a, d, m in TEMA[n]]        # trompas lembram o tema ao longe
            if sec == 'selva_onca':
                for a, d in ((0, 3), (3, 2), (6, 2), (8, 3), (11, 2), (14, 1.5)):
                    f = .95 if a in (0, 8) else .7
                    for i, m in (('tuba_stac', max(bx, 34)), ('trombones_stac', bx + 12), ('trombones_stac', bx + 19), ('trompas_stac', ac[1])): toca(i, m, q + a, d, f, .6)
                    toca('cellos_spic', bx + 12, q + a, d, f, .6)
                for a in range(16): toca('violas_spic', (ac[0], ac[1], ac[2], ac[1])[a % 4], q + a, .8, .8, .5); toca('violinos_spic', (ac[0], ac[1], ac[2], ac[1])[a % 4] + 12, q + a, .8, .8, .5)
                toca('contrabaixo', max(bx, 30), q, 16, .9, .6)
                if n < 3 or 4 <= n < 7:
                    for a, d, m in TEMA[n]: toca('trompas', m, q + a, d, .95, .95); toca('trompas', m - 12, q + a, d, .9, .5)      # o tema ja aparece, em forca
            if sec == 'ceu_harpia':
                for m in (ac[0] + 12, ac[1] + 12, ac[2] + 12): toca('violinos', m + (12 if n >= 2 and m < 74 else 0), q, 16, .3 + .6 * pr, .45); toca('violinos_trem', m, q, 16, .4 + .5 * pr, .35)
                for m in ac: toca('violas', m, q, 16, .3 + .6 * pr, .4)
                toca('contrabaixo', max(33, 30), q, 16, .3 + .6 * pr, .5); toca('cellos_trem', 45, q, 16, .3 + .6 * pr, .5)                          # pedal na dominante
                if n >= 2: [toca('trompas', m, q, 16, .4 + .4 * pr, .5) for m in ac]
            if todos or sec == 'cadencia':
                f = .95; lento = sec == 'cadencia'
                toca('contrabaixo', max(bx, 30), q, 16, f, .7); toca('tuba', max(bx, 30) if bx >= 30 else bx + 12, q, 15.5, .9, .6)
                for m in (bx + 12, bx + 19): toca('trombones', m if m <= 65 else m - 12, q, 15.5, .9, .55)
                toca('cellos', bx + 12, q, 16, f, .6)
                for m in ac: toca('violas', m, q, 16, f, .4); toca('trombones', m, q, 15.5, .6, .28)
                for i, m in enumerate(ac): P.som('coro_baleias', voz('baleia', m, 16 * st + .3, 0, .35), q, .36, (i - 1) * .6); P.nota('coro_baleias', m, q, 16, 80)
                if not lento:
                    for i, (a, d, m) in enumerate(TEMA[n % 8]):
                        m += up; P.som('lobo', voz('lobo', m, d * st + .12, 3. if i == 0 else 1.), q + a, 1.9, -.1); P.nota('tema_lobo', m, q + a, d, 110)
                        toca('trompas', m, q + a, d, f, .85); toca('trompas', m - 12, q + a, d, f, .45); toca('violinos', m + 12, q + a, d, f, .55)
                        if n >= 4: toca('trompetes', m if m >= 64 else m + 12, q + a, d, f, .6)
                    for a, d, m in CONTRA[n % 8]: toca('violinos', m + up, q + a, d, f, .5 if n >= 4 else .3)
                    for a in range(16):
                        m = (ac[0], ac[1], ac[2], ac[1])[a % 4] + 12; toca('violinos_spic', m, q + a, .8, .8 if a % 4 else 1, .42); toca('violas_spic', m - 12, q + a, .8, .8 if a % 4 else 1, .42)
                else:
                    for m in ac: toca('trompetes', m + 12, q, 15, f, .5); toca('trompas', m, q, 15, f, .6); toca('violinos', m + 12, q, 16, f, .5)
            if sec in ('selva_onca', 'cadencia') or todos: P.som('grave', tocar('sub', bx if bx > 32 else bx + 12, 15.5 * st), q, .5); P.som('grave', tocar('sub', (bx if bx > 32 else bx + 12) - 12, 15.5 * st), q, .35)   # so reforco de peso
            # percussao pesada
            if sec == 'selva_onca' or todos:
                for a, g in ((0, 1), (3, .5), (6, .75), (8, .95), (11, .55), (14, .7)): bate(gigante[(n + a) % 4], q + a, g * .8, pan=.35 * np.sin(a * 2)); P.nota('tambores', 41, q + a, 1, 60 + 60 * g)
                for a in (0, 8): bate(bumbao[a // 8], q + a, .8); timpano(bx, q + a, .8)
                timpano(bx + 7, q + 14, .6)
                if n % 4 == 3: [bate(gigante[a % 4], q + a, .35 + .08 * (a - 8), pan=.4 * (-1) ** a) for a in range(8, 16)]
                if n % 4 == 0: bate(prato, q, .9, 'pratos', .2)
            if sec == 'deserto_cascavel' or todos or sec == 'selva_onca':
                for a in range(0, 16, 1 if n >= 2 or todos else 2):
                    ac_ = a % 4 == 0 or a % 8 == 6; P.som('cascavel', chocalho(st * (.95 if ac_ else .5), 1, .25), q + a, (.42 if ac_ else .2) * rg.uniform(.85, 1.1) * (.7 if sec == 'selva_onca' else 1), .35 * np.sin(a)); P.nota('cascavel', 70, q + a, 1, 95 if ac_ else 60)
        # ---- cenas: os animais conversam
        if sec == 'abismo_baleia':
            bate(gongo_p, ini, .5, 'pratos'); P.som('baleia', tom(canto1, -.5), ini + 6, .75, -.2)
            for a, d, m in ((32, 14, 62), (46, 16, 69), (64, 12, 70), (76, 4, 69), (80, 16, 65)): P.som('baleia', voz('baleia', m, d * st + .3, 2., .4, .33), ini + a, .75, .1); P.nota('tema_baleia', m, ini + a, d, 90)   # a baleia apresenta o tema, bem lenta
            P.som('baleia', tom(canto2, -12.7), ini + 100, .5); P.som('lobo', uivo1, ini + 104, .16, .55)                   # la de cima, muito longe, o lobo escuta
        if sec == 'noite_lobo':
            P.som('lobo', uivo1, ini + 6, .8, -.25); P.som('baleia', tom(canto2, -.8), ini + 38, .42, .5)                     # lobo chama, baleia responde
            for n in range(4, 8):
                for i, (a, d, m) in enumerate(TEMA[n]): P.som('lobo', voz('lobo', m, d * st + .15, 3. if i == 0 else 1.), ini + 16 * n + a, .85, -.1); P.nota('tema_lobo', m, ini + 16 * n + a, d, 100)
        if sec == 'deserto_cascavel':
            P.som('cascavel', bordas(choc * np.linspace(.2, 1, len(choc)) ** 1.5, .3, .05), ini, .9)
            for a, g in ((56, .5), (88, .7), (108, 1.)): P.som('cascavel', chocalho(5 * st, .05, 1), ini + a, g, .3)              # ameaca...
            onca(bufo, ini + 62, .45, -.5); onca(bufo, ini + 94, .65, -.5); onca(bordas(longo, .3, .4), ini + 114, .7, -.4); bate(cresc, ini + 128 - min(cresc.shape[1] / SR, 5) / st, .5, 'pratos')   # ...e a onca responde cada vez mais perto
        if sec == 'selva_onca':
            for a, x, g in ((0, rugido, 1.8), (30, bufo, 1.2), (48, longo, 1.5), (64, rugido, 1.8), (94, bufo, 1.2), (112, longo, 1.6)): onca(x, ini + a, g)
            P.som('cascavel', chocalho(8 * st, .05, 1), ini + 40, .7, .4); P.som('cascavel', chocalho(8 * st, .05, 1), ini + 104, .7, .4); bate(gongo, ini, .7, 'pratos')
        if sec == 'ceu_harpia':
            for i, a in enumerate((1, 14, 27, 40, 52)): P.som('harpia', grito[i], ini + a, .5 + .08 * i, (-.5, .5, -.2, .2, 0)[i])
            P.som('lobo', uivo2, ini + 18, .3, -.5); P.som('baleia', tom(canto3, -.9), ini + 32, .35, .5)
            d = min(rufo.shape[1], int(30 * st * SR)); bate(rufo[:, :d] * np.linspace(.1, 1, d) ** 1.5, ini + 33.5, .7, 'timpanos'); d = min(cresc.shape[1], int(32 * st * SR)); bate(cresc[:, :d], ini + 63 - d / SR / st, .8, 'pratos')
            onca(bordas(longo[:int(2.2 * SR)], .5, .5), ini + 66, .42)
        if todos:
            for a, x, g in ((0, rugido, 3.4), (60, bufo, 2.2), (124, bufo, 2.2), (128, longo, 3.2), (192, rugido, 3.)): onca(x, ini + a, g)
            for i, a in enumerate((24, 56, 88, 118, 152, 184, 216, 244)): P.som('harpia', tom(grito[i % 5], 0 if a < 128 else 2), ini + a, 1.2, .5 * (-1) ** i)
            P.som('baleia', tom(canto2, -.8), ini + 64, .7, .4); P.som('baleia', tom(canto3, 1.2), ini + 160, .7, -.4); bate(gongo, ini, .9, 'pratos'); bate(gongo, ini + 128, .9, 'pratos')
        if sec == 'cadencia':
            for a in (0, 16): bate(gongo, ini + a, .8, 'pratos'); bate(prato, ini + a, .7, 'pratos', .2); bate(bumbao[0], ini + a, 1.); [bate(g, ini + a, .8) for g in gigante[:2]]; timpano(36 if a == 0 else 35, ini + a, 1.)
            onca(rugido, ini, 2.6); P.som('harpia', tom(grito[3], 2), ini + 17, .8, .2); d = min(rufo.shape[1], int(14 * st * SR)); bate(rufo[:, :d] * np.linspace(.2, 1, d), ini + 17, .7, 'timpanos')
        if sec == 'despedida':
            bate(gongo, ini, .9, 'pratos'); [bate(g, ini, .9) for g in gigante[:2]]; timpano(28 + 12, ini, 1.); [toca(i, m, ini, 20, .9, g) for i, m, g in (('contrabaixo', 40, .7), ('tuba', 40, .6), ('trombones', 52, .5), ('trombones', 59, .4), ('cellos', 52, .5), ('violas', 64, .4), ('violinos', 67, .4), ('trompas', 64, .5), ('violinos', 76, .4))]
            toca('contrabaixo', 40, ini + 20, 44, .2, .4); toca('violas', 59, ini + 24, 34, .15, .25); toca('violinos', 71, ini + 28, 34, .15, .22)
            P.som('lobo', uivo2, ini + 22, .4, -.35); P.som('baleia', tom(canto1, 1.5), ini + 46, .6, .3); [toca('harpa', m, ini + 48 + 2 * i, 4, .4, .4) for i, m in enumerate((52, 59, 64, 67, 71, 76))]; onca(bordas(longo[:int(2.4 * SR)], .4, .7), ini + 66, .4)
        if sec in ('selva_onca', 'todos_juntos', 'cadencia', 'despedida'): P.som('impacto', impacto, ini, 1.)
        if todos: P.som('impacto', impacto, ini + 128, 1.)
        c0 += nc
    # ---- mixagem: a mesma sala para todos
    b = pb.Pedalboard; par = lambda *x: pb.Mix([pb.Gain(0), *x]); sala = lambda g, tam=.86, hp=160: b([pb.HighpassFilter(hp), pb.Reverb(tam, .4, 1, 0, 1), pb.Gain(g)]); eco = lambda g: b([pb.HighpassFilter(300), pb.Delay(6 * st, .3, 1), pb.LowpassFilter(4500), pb.Gain(g)])
    fx = dict(baleia=b([pb.HighpassFilter(120), par(eco(-10), sala(-4, .95))]), coro_baleias=b([pb.HighpassFilter(180), pb.LowpassFilter(4000), pb.Chorus(.4, .3, mix=.4), par(sala(-4))]), lobo=b([pb.HighpassFilter(180), pb.Compressor(-20, 3, 8, 150), pb.PeakFilter(1600, 2, .8), par(eco(-14), sala(-7))]),
              cascavel=b([pb.HighpassFilter(2500), pb.Compressor(-22, 3, 2, 60), par(sala(-15, .5))]), onca=b([pb.Compressor(-18, 3, 4, 150), pb.PeakFilter(900, 3, .8), par(sala(-11, .8))]), harpia=b([pb.HighpassFilter(1800), par(eco(-11), sala(-4, .93))]),
              cordas=b([par(sala(-8))]), cordas_curtas=b([par(sala(-12, .7))]), metais=b([par(sala(-9))]), harpa=b([par(sala(-7))]), tambores=b([pb.HighpassFilter(30), par(sala(-11, .8, 90))]), timpanos=b([par(sala(-11, .8, 80))]), pratos=b([pb.HighpassFilter(60), par(sala(-14))]), impacto=b([]), grave=b([pb.Distortion(3), pb.LowpassFilter(400)]))
    vol = VOL
    f = {k: fx[k](v, SR) * vol[k] for k, v in P.faixas.items()}
    bicho = sum(f[k] for k in ('baleia', 'lobo', 'onca', 'harpia')); e = np.sqrt(R.sg.sosfiltfilt(R.sg.butter(1, 3, fs=SR, output='sos'), (bicho ** 2).mean(0)).clip(0)); a = np.clip(e / (e.max() * .3), 0, 1)
    sil = dict(marcas)['todos_juntos'] * 16 * st; tt = np.arange(P.n) / SR; corta = np.interp(tt, [0, sil - 16 * st, sil - 16 * st + .5, sil - .02, sil, 9999], [1, 1, .0, .0, 1, 1])   # corta ate a cauda da sala antes do auge
    f = {k: (v * (1 - .38 * a if k in ('cordas', 'cordas_curtas', 'metais', 'coro_baleias', 'cascavel', 'tambores') else 1) * (corta if k != 'onca' else 1)).astype(np.float32) for k, v in f.items()}
    db = dict(abismo_baleia=-4, noite_lobo=3.5, deserto_cascavel=1, selva_onca=-1.5, ceu_harpia=0, todos_juntos=2.5, cadencia=2.5, despedida=1.5); pts = [(c * 16 * st, db[n]) for n, c in marcas]   # regencia: volume por cena
    reg = 10 ** (np.interp(tt, [v for t0, _ in pts for v in (max(0, t0 - .05), t0 + .05)][1:] + [9999], [v for i, (_, d) in enumerate(pts) for v in (pts[i - 1][1] if i else d, d)][1:] + [pts[-1][1]]) / 20); f = {k: (v * reg).astype(np.float32) for k, v in f.items()}
    x = sum(f.values()); x *= .5 / np.abs(x).max(); x = b([pb.HighpassFilter(26), pb.Compressor(-12, 1.5, 30, 250), pb.HighShelfFilter(5000, 1)])(x, SR)
    y, l = R.exportar(x, f'{saida}/imponentes', -14); fa = saida / 'faixas'; fa.mkdir(exist_ok=True); pico = max(np.abs(v).max() for v in f.values())
    for k, v in f.items(): sf.write(fa / f'{k}.flac', (v / pico * .9).T, SR, 'PCM_16')
    P.salvar_midi(fa / 'notas.mid'); seg = lambda c: f'{int(c * 240 / BPM) // 60}:{int(c * 240 / BPM) % 60:02d}'
    (fa / 'LEIA.txt').write_text(f'BPM {BPM} | Re menor, sobe para Mi menor no auge\nOrquestra: VSCO 2 Community Edition (CC0)\nNo FL Studio: BPM {BPM} e arraste os FLAC para a Playlist, todos no compasso 1.\n' + '\n'.join(f'{seg(c)}  {s}' for s, c in marcas))
    print('LUFS', l, [(s, seg(c)) for s, c in marcas]); assert np.isfinite(y).all() and np.abs(y).max() < .95
TIMPANO = 41.46   # nota medida do timpano 1
VOL = dict(baleia=1., coro_baleias=.9, lobo=1.05, cascavel=1.6, onca=2.2, harpia=.6, cordas=.75, cordas_curtas=.75, metais=.6, harpa=.6, tambores=1.05, timpanos=.8, pratos=.4, impacto=.7, grave=.4)
if __name__ == '__main__': main(*sys.argv[1:4])
