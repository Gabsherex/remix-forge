"""Balada gospel em cima de uma voz a capela, com passaros como instrumentos.
uso: python gospel.py voz.mp3 pasta_dos_passaros saida"""
import subprocess, sys
from pathlib import Path
import numpy as np, pedalboard as pb, soundfile as sf
import remix as R
from remix import SR, T, bordas, filtro, tocar
from beat_bichos import tom
from passaros import carregar

def orgao(m, d):
    t = T(d); f = R.hz(m); x = sum(g * np.sin(2 * np.pi * f * k * t + .5 * k) for k, g in ((.5, .4), (1, 1), (2, .6), (3, .35), (4, .25))); return bordas(x * (1 + .1 * np.sin(2 * np.pi * 5.8 * t)) * .3, .06, .12)

def main(entrada, pasta, saida):
    saida = Path(saida); saida.mkdir(parents=True, exist_ok=True)
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', entrada, '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).T.copy()
    voz = R.separar(y)['vocals']; notas = R.notas_cantadas(voz); ton, modo = R.achar_tom(notas)
    _, bpm, pares, pausa = min(((r := R.encaixar_canto(notas, b, .8, True))[0], b, r[1], r[2]) for b in range(62, 79))
    col = 30 / bpm; st = col / 2; bar = int(8 * col * SR); va = R.esticar(voz, pares, pausa, col); va *= .11 / R.rms(va[:, np.abs(va).max(0) > .02]); info = dict(bpm=bpm, tom='', lufs=0, pares=pares, voz_antes=voz, voz_depois=va)
    c1 = int(pares[1][1] // 8)                                   # primeiro compasso cheio; antes dele e anacruse
    nv = int(np.ceil(pares[-1][1] / 8)) - c1; nv += nv % 2       # compassos cantados
    # dois acordes por compasso: harmonia calculada em cima do que e cantado
    mel = [(float(R.ir_para(a, pares)) * 2, float(R.ir_para(b, pares)) * 2, n) for a, b, n in notas]
    ha = R.harmonizar(mel, ton, modo, 2 * (c1 + nv + 2), True)[2 * c1:]; ha[2 * nv - 2:2 * nv] = [0, 0]
    A = carregar(pasta); ave = A.ave; rg = R.rng
    plano = [('intro', 4, 0), ('voz_1', nv, 0), ('solo_dos_passaros', 8, 0), ('voz_2', nv, 1), ('final', 6, 1)]
    P = R.Projeto(bpm, sum(p[1] for p in plano)); K = R.bateria('lofi'); esc = [0, 2, 4, 5, 7, 9, 11] if modo == 'maior' else [0, 2, 3, 5, 7, 8, 10]
    SOLO = [[(0, 6, 4), (6, 2, 5), (8, 8, 4)], [(0, 6, 1), (6, 2, 2), (8, 7, 4)], [(0, 6, 5), (6, 2, 4), (8, 4, 2), (12, 4, 0)], [(0, 11, 5), (12, 4, 6)],
            [(0, 6, 7), (6, 2, 8), (8, 8, 9)], [(0, 6, 7), (6, 2, 5), (8, 7, 3)], [(0, 6, 8), (6, 2, 6), (8, 8, 4)], [(0, 10, 4)]]
    HS = [0, 0, 4, 4, 5, 5, 3, 3, 0, 0, 3, 3, 1, 4, 4, 4]; HI = [0, 0, 3, 3, 0, 0, 4, 4]; uf = max(i for i in range(1, len(notas)) if notas[i][0] - notas[i - 1][1] > .6); fi = float(R.ir_para(notas[uf][0], pares)) / 8   # ultima frase, repetida no fim
    ff = ha[2 * (int(fi) - c1):][:3]; HF = [*ff, 5, *ff, 0, 0, 0, 0, 0]
    passo = int(st * SR); c0 = 0; marcas = []
    def por_voz(a, b, comp, semi, g=1.):
        """trecho da voz [a, b) em compassos do canto -> compasso comp da musica"""
        v = va[:, int(a * bar):int(b * bar)].copy()
        if semi: v = pb.time_stretch(np.ascontiguousarray(v), SR, 1., pitch_shift_in_semitones=float(semi))
        v[:, :600] *= np.linspace(0, 1, 600); v[:, -3000:] *= np.linspace(1, 0, 3000); P.som('voz', v, comp * 16, g); return v
    def bemtevi(q, g, pan, semi):                                  # o motivo dele ja e Sol-Fa#-Mi: cabe em Mi maior
        for x, d in ((A.bem, 0), (A.te, 2), (A.vi, 3)): P.som('bemtevi', tom(x, .1 + semi + (ton - 4 + 6) % 12 - 6), q + d, g, pan)
    for sec, nc, sobe in plano:
        marcas.append((sec, c0)); ini = c0 * 16; tn = ton + sobe; v = None; canta = sec.startswith('voz')
        if canta: por_voz(c1 - 1, c1 + nv + 1, c0 - 1, sobe)
        if sec == 'final':
            for k, g in ((0, .95), (2, .85)): por_voz(fi - .12, pares[-1][1] / 8 + .3, c0 + k + fi % 1 - .12, sobe, g)
        base_v = np.pad(va[:, c1 * bar:(c1 + nv + 1) * bar].mean(0), (0, 2 * bar)) if canta else None
        for n in range(nc):
            q = ini + 16 * n; pr = n / nc; cheio = sec == 'voz_2' or sec == 'solo_dos_passaros'; bat = cheio or sec == 'voz_1' and n >= nc // 2
            for h in (0, 1):
                g = (ha if canta else HS if 'solo' in sec else HI if sec == 'intro' else HF)[2 * n + h]; qq = q + 8 * h
                tt = tn + (1 if 'solo' in sec and n == nc - 1 else 0)   # ultimo compasso do solo prepara a subida de tom
                ac = R.voz_perto(R.acorde(tt, modo, g), 64); raiz = 36 + (tt + esc[g % 7] - 0) % 12
                if raiz > 45: raiz -= 12
                if sec == 'final' and n >= 4 and h: continue
                fim = sec == 'final' and n >= 4; dur = 16 if fim else 8
                # piano
                P.som('piano', tocar('piano', raiz, 6 * st), qq, .42); P.nota('piano', raiz, qq, 8, 85)
                fig = [ac[0], ac[1], ac[2], ac[1]] if not cheio or canta else [ac[1], ac[2], ac[0] + 12, ac[2]]
                for i, m in enumerate(fig): P.som('piano', tocar('piano', m, 3 * st), qq + 2 * i, (.34 if i else .4) * rg.uniform(.85, 1.08), (m - 62) / 60); P.nota('piano', m, qq + 2 * i, 4, 75)
                # orgao e coro de papagaios
                if sec != 'intro':
                    for m in ac: P.som('orgao', orgao(m, dur * st + .1), qq, .1 + .08 * (cheio or bat)); P.nota('orgao', m, qq, dur, 70)
                if cheio or bat or sec in ('intro', 'final') or n >= 4:
                    for i, m in enumerate(ac): P.som('coro_papagaio', bordas(ave('papagaio', m, dur * st + .35, .15), .18, .35), qq, .3 if cheio and not canta else .17, (i - 1) * .8); P.nota('coro_papagaio', m, qq, dur, 80)
                # baixo
                if sec not in ('intro',) and (canta and n >= 4 or not canta or cheio): P.som('baixo', tocar('sub', raiz, (dur - .5) * st), qq, .5); P.nota('baixo', raiz, qq, dur, 90)
                # sabia: harpa de flauta em colcheias
                if sec in ('intro', 'solo_dos_passaros'):
                    for i in range(4):
                        m = [ac[0], ac[2], ac[1] + 12, ac[2]][i] + 24; t_ = np.exp(-np.arange(int(2 * st * SR)) / SR * 7); x = ave('sabia', m, 2 * st); P.som('sabia_harpa', x * t_[:len(x)], qq + 2 * i, .16, .35 * (-1) ** i); P.nota('sabia_harpa', m, qq + 2 * i, 2, 60)
                # sabia responde quando o cantor respira
                if canta:
                    e = [R.rms(base_v[(n * 16 + 8 * h + i) * passo:(n * 16 + 8 * h + i + 1) * passo]) for i in range(9)]; liv = [i for i in range(8) if e[i] < .008]
                    if len(liv) >= 3 and liv[2] - liv[0] == 2:
                        for i, a in enumerate(range(liv[0], min(liv[-1] + 1, liv[0] + 4))): m = [ac[1], ac[2], ac[0] + 12, ac[1] + 12][i] + 12; P.som('sabia', ave('sabia', m, 1.8 * st), qq + a, .36, .25); P.nota('sabia', m, qq + a, 2, 90)
            # bateria com canario de pandeirola
            if bat and not (sec == 'solo_dos_passaros' and n == nc - 1):
                forte = 1 if cheio else .55
                for a in (0, 7, 10): P.som('bumbo', K['kick'], q + a, (.85 if a == 0 else .5) * forte); P.kicks.append(q + a); P.nota('bateria', 36, q + a, 1, 100)
                for a in (4, 12): P.som('bateria', K['caixa'], q + a, .42 * forte); P.som('bateria', K['clap'], q + a, .28 * forte); P.nota('bateria', 38, q + a, 1, 95)
                for a in range(0, 16, 2): P.som('canario', A.zap[(a + n) % 6][:int((.05 if a % 4 != 2 else .13) * SR)] * np.linspace(1, 0, int((.05 if a % 4 != 2 else .13) * SR)), q + a, (.26 if a % 4 == 2 else .14) * rg.uniform(.85, 1.1), .3); P.nota('canario', 42, q + a, 1, 70)
                if n % 8 == 7:
                    for i in range(4): P.som('bateria', K['caixa'], q + 12 + i, .2 + .08 * i)
            if (canta or sec == 'intro') and n % 4 == 0: P.som('pomba', tom(A.arrulho, -.2 - 12 + (tn - 9 + 6) % 12 - 6), q, .3)
            if canta and n == nc - 1 or 'solo' in sec and n in (3, 6): bemtevi(q + 11, .32, -.35, sobe)
            if 'solo' in sec:
                for a, d, g in SOLO[n]:
                    m = 64 + (tn - 4) % 12 + esc[g % 7] + 12 * (g // 7) + (1 if n == nc - 1 else 0)
                    P.som('papagaio', ave('papagaio', m, d * st), q + a, .55, -.1); P.som('sabia', ave('sabia', m + 24, d * st), q + a, .3, .2); P.nota('solo', m, q + a, d, 100)
        if sec == 'intro':
            P.som('sabia', A.frase_s, ini + 2, .3, .3); bemtevi(ini + 36, .4, -.3, 0); P.som('azulao', A.frase_a[:int(2.6 * SR)], ini + 40, .1, -.4); P.som('galo', tom(A.galo, -.2), ini + 13, .2, .4)
        if 'solo' in sec: P.som('azulao', bordas(A.corrida, .02, .2), ini + 7 * 16 + 1, .2, -.2); P.som('galo', tom(A.galo, .8), ini + 8 * 16 - 2.58 / st, .28, .3)
        if sec in ('voz_2', 'solo_dos_passaros'):
            t = T(3); P.som('efeitos', bordas(filtro(rg.standard_normal(len(t)), 4500, 'high') * np.exp(-t * 1.6), .01, .3), ini, .14)
        if sec == 'final': bemtevi(ini + 58, .4, -.3, sobe); P.som('sabia', A.frase_s[:int(3.2 * SR)], ini + 68, .24, .3)
        c0 += nc
    # mixagem: a voz manda, o resto abre espaco
    b = pb.Pedalboard; par = lambda *x: pb.Mix([pb.Gain(0), *x]); sala = lambda g, t=.8: b([pb.HighpassFilter(280), pb.Reverb(t, .35, 1, 0, 1), pb.Gain(g)]); eco = lambda g: b([pb.HighpassFilter(400), pb.Delay(3 * st, .3, 1), pb.LowpassFilter(4000), pb.Gain(g)])
    fx = dict(voz=b([pb.HighpassFilter(90), pb.Compressor(-26, 4, 4, 120), pb.PeakFilter(300, -2.5, .8), pb.PeakFilter(2800, 3, .8), pb.HighShelfFilter(6500, 3), pb.Gain(6), par(eco(-27), sala(-18, .6))]), piano=b([pb.HighpassFilter(50), par(sala(-13))]), orgao=b([pb.HighpassFilter(140), pb.LowpassFilter(3500), pb.Chorus(5.5, .12, mix=.35), par(sala(-9))]),
              coro_papagaio=b([pb.HighpassFilter(200), pb.LowpassFilter(3800), pb.Chorus(.6, .3, mix=.45), par(sala(-3, .9))]), papagaio=b([pb.HighpassFilter(200), pb.LowpassFilter(7000), par(eco(-14), sala(-8))]), sabia=b([pb.HighpassFilter(900), par(eco(-13), sala(-6, .9))]), sabia_harpa=b([pb.HighpassFilter(900), par(sala(-4, .9))]),
              bemtevi=b([pb.HighpassFilter(1200), par(eco(-12), sala(-6, .9))]), azulao=b([pb.HighpassFilter(1700), par(sala(-5, .9))]), galo=b([pb.HighpassFilter(300), par(sala(0, .95))]), pomba=b([pb.LowpassFilter(1200), par(sala(-8))]), canario=b([pb.HighpassFilter(2500), pb.LowpassFilter(11000), par(sala(-14, .5))]),
              baixo=b([pb.Distortion(2), pb.LowpassFilter(1500)]), bumbo=b([pb.LowpassFilter(5000)]), bateria=b([pb.LowpassFilter(9000), par(sala(-10, .6))]), efeitos=b([par(sala(-6))]))
    vol = dict(voz=2.6, piano=.55, orgao=.7, coro_papagaio=1.0, papagaio=1.5, sabia=.9, sabia_harpa=1.5, bemtevi=1.0, azulao=1.0, galo=.7, pomba=.9, canario=1.3, baixo=.24, bumbo=.65, bateria=1.2, efeitos=.6)
    f = {k: fx[k](v, SR) * vol[k] for k, v in P.faixas.items()}
    e = np.sqrt(R.sg.sosfiltfilt(R.sg.butter(1, 3, fs=SR, output='sos'), (f['voz'] ** 2).mean(0)).clip(0)); canto = np.clip(e / (e.max() * .2), 0, 1)
    meio = lambda v: b([pb.PeakFilter(1800, -7, .5)])(v.astype(np.float32), SR)      # tira dos instrumentos a faixa onde mora a fala
    f = {k: (v if k in ('voz', 'baixo', 'bumbo') else (v * (1 - canto) + meio(v) * canto * .6)).astype(np.float32) for k, v in f.items()}
    x = sum(f.values()); x *= .5 / np.abs(x).max(); x = b([pb.HighpassFilter(28), pb.Compressor(-16, 1.8, 25, 200), pb.HighShelfFilter(4500, 3)])(x, SR)
    z, l = R.exportar(x, f'{saida}/gospel_passaros', -12.5); fa = saida / 'faixas'; fa.mkdir(exist_ok=True); pico = max(np.abs(v).max() for v in f.values())
    for k, v in f.items(): sf.write(fa / f'{k}.flac', (v / pico * .9).T, SR, 'PCM_16')
    P.salvar_midi(fa / 'notas.mid'); seg = lambda c: f'{int(c * 240 / bpm) // 60}:{int(c * 240 / bpm) % 60:02d}'; nt = f'{R.NOMES[ton]} {modo}, sobe para {R.NOMES[(ton + 1) % 12]} na segunda voz'
    (fa / 'LEIA.txt').write_text(f'BPM {bpm} | {nt}\nNo FL Studio: BPM {bpm} e arraste os FLAC para a Playlist, todos no compasso 1.\n' + '\n'.join(f'{seg(c)}  {s}' for s, c in marcas))
    print('BPM', bpm, nt, 'LUFS', l, [(s, seg(c)) for s, c in marcas]); print('graus', ha[:2 * nv], 'final', HF, 'frase final no compasso', round(fi, 2)); assert np.isfinite(z).all() and np.abs(z).max() < .95
    return info
if __name__ == '__main__':
    from teste import atrasos
    print('atraso da voz (ms):', atrasos(main(*sys.argv[1:4])))
