#!/usr/bin/env python3
"""Remix Forge: audio entra, remix sai (WAV, MP3, faixas separadas e MIDI para o FL Studio).

uso: python remix.py musica.mp3 --estilo funk [--bpm 140] [--saida pasta] [--semente 1]
"""
import argparse, subprocess, sys
from pathlib import Path
import librosa, mido, numpy as np, soundfile as sf
import scipy.signal as sg
import pedalboard as pb

SR = 44100
NOMES = 'C C# D D# E F F# G G# A A# B'.split()

# Cada linha de bateria tem 16 passos (1 compasso), como o channel rack do FL Studio.
ESTILOS = {
    'funk': dict(bpm=(128, 145), swing=0, baixo='808', gancho='voz', acorde='pluck',
        kick='x.......x.x.....', clap='...x..x.....x...', hat='x.x.x.x.x.x.x.x.', tamborim='x.xx.x.xx.x.x.xx',
        conga='..x..x.x...x..x.', linha='x..x..x.x.x.x...', prog=(0, 5, 3, 4)),
    'house': dict(bpm=(120, 128), swing=0, baixo='slap', gancho='voz', acorde='serra',
        kick='x...x...x...x...', clap='....x.......x...', hat='x.xxx.xxx.xxx.xx', aberto='..x...x...x...x.',
        tamborim='..x..x..x..x..x.', linha='..xx..x...xx..x.', prog=(0, 5, 2, 6)),
    'phonk': dict(bpm=(130, 150), swing=0, baixo='808', gancho='cowbell', acorde='pluck', sujo=1,
        kick='x..x..x...x..x..', clap='....x.......x...', hat='x.x.x.xxx.x.x.xx', linha='x..x..x...x..x..', prog=(0, 0, 5, 6)),
    'lofi': dict(bpm=(72, 90), swing=.16, baixo='sub', gancho='rhodes', acorde='rhodes', vinil=1,
        kick='x......x..x.....', clap='....x.......x...', hat='x.x.x.x.x.x.x.x.', linha='x......x..x.....', prog=(3, 6, 2, 0)),
    '8bit': dict(bpm=(120, 150), swing=0, baixo='tri', gancho='quadrada', acorde='arpejo',
        kick='x...x...x...x...', clap='....x.......x...', hat='x.x.x.x.x.x.x.x.', linha='x.xxx.xxx.xxx.xx', prog=(0, 5, 2, 6)),
    'epico': dict(bpm=(114, 126), solto=1.1),  # arranjo proprio em montar_epico
}

# ---------------------------------------------------------------- analise
def separar(y):
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model
    m = get_model('htdemucs')
    x = torch.tensor(y, dtype=torch.float32)
    ref = x.mean(0); mu, s = ref.mean(), ref.std() + 1e-8
    with torch.no_grad():
        o = apply_model(m, ((x - mu) / s)[None], split=True, overlap=.25)[0] * s + mu
    return {n: a.numpy() for n, a in zip(m.sources, o)}

rms = lambda a: float(np.sqrt(np.mean(np.square(a))) + 1e-9)

def notas_cantadas(y):
    """[(inicio_s, fim_s, midi)] da melodia."""
    z = librosa.resample(y.mean(0), orig_sr=SR, target_sr=22050)
    f0, _, _ = librosa.pyin(z, fmin=80, fmax=1000, sr=22050, hop_length=256)
    m = np.nan_to_num(librosa.hz_to_midi(f0)); m = sg.medfilt(m, 15)
    e = librosa.feature.rms(y=z, hop_length=256)[0][:len(m)]
    m[e < e.max() * .1] = 0
    q = np.round(m); dt = 256 / 22050; out = []; i = 0
    while i < len(q):
        j = i
        while j < len(q) and abs(m[j] - q[i]) < .8 and (q[j] > 0) == (q[i] > 0): j += 1
        j = max(j, i + 1)
        if q[i] and (j - i) * dt > .11:
            if out and out[-1][2] == q[i] and i * dt - out[-1][1] < .09: out[-1][1] = j * dt
            else: out.append([i * dt, j * dt, int(q[i])])
        i = j
    return out

def achar_tom(notas):
    h = np.zeros(12)
    for a, b, n in notas: h[n % 12] += b - a
    h = np.sqrt(h)  # uma nota muito longa nao decide sozinha
    P = {'menor': [6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17],
         'maior': [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]}
    return max(((np.corrcoef(np.roll(p, k), h)[0, 1], k, modo) for modo, p in P.items() for k in range(12)))[1:]

# ---------------------------------------------------------------- encaixe no tempo
def encaixar_canto(notas, bpm, solto=.3, balada=False):
    """Programacao dinamica: coloca cada nota na grade de colcheias esticando pouco a voz.
    Volta (custo, [(tempo_original, colcheia)])."""
    col = 30 / bpm
    anc = [notas[0]]
    for n in notas[1:]:
        if n[0] - anc[-1][0] > solto or n[1] - n[0] > 2 or n[0] - max(q[1] for q in notas if q[0] < n[0]) > .8: anc.append(n)
    A = np.array([n[0] for n in anc]); D = np.array([n[1] - n[0] for n in anc])
    G = int(A[-1] / col * 1.3) + 80; g = np.arange(G)
    fim = max(n[1] for n in notas)
    pausa = [False] + [A[i] - max(n[1] for n in notas if n[0] < A[i]) > .8 for i in range(1, len(A))]
    cauda = [0] + [max(n[1] for n in notas if n[0] < A[i]) - A[i - 1] for i in range(1, len(A))]
    def lugar(i):
        c = np.where(g % 8 == 0, 0, np.where(g % 4 == 0, .02, np.where(g % 2 == 0, .05, .11))) * min(D[i], 1.5)
        if balada: return c * 1.6  # canto lento: frase entra em qualquer tempo, so a nota longa busca o compasso
        if i == 0 or pausa[i] or D[i] > 4: c = c + np.where(g % 64 == 0, 0, np.where(g % 32 == 0, .6, 9))
        return c
    C = np.full((len(A), G), 1e9); B = np.zeros((len(A), G), int); C[0, 0] = 0
    if balada: C[0, :16] = lugar(0)[:16]
    for i in range(1, len(A)):
        L = lugar(i); d = A[i] - A[i - 1]
        for k in range(1, G):
            r = (k - g[:k]) * col / d
            c = 6 * np.log(r) ** 2 * d + np.where((r < .8) | (r > 1.25), 50 * abs(np.log(r)), 0)
            if pausa[i]: c = np.where((k - g[:k]) * col > cauda[i], .25 * np.abs(r - 1) * d, 1e6)  # so nao pode atropelar o fim da frase
            t = C[i - 1, :k] + c; b = int(np.argmin(t)); C[i, k] = t[b] + L[k]; B[i, k] = b
    k = int(np.argmin(C[-1])); custo = C[-1, k]; pos = [k]
    for i in range(len(A) - 1, 0, -1): k = B[i, k]; pos.append(k)
    pares = list(zip(A.tolist(), pos[::-1]))
    return custo, pares + [(fim + .15, pares[-1][1] + (fim + .15 - A[-1]) / col)], pausa + [False]

def esticar(y, pares, pausa, col):
    """Aplica o encaixe com Rubber Band. Nas pausas nada e esticado, so entra silencio."""
    out = np.zeros((2, int((pares[-1][1] + 8) * col * SR)), np.float32)
    ini = 0
    for i in range(1, len(pares) + 1):
        if i < len(pares) and not pausa[i]: continue
        bl = pares[ini:i]
        fim_o = pares[i][0] if i < len(pares) else y.shape[1] / SR
        # 60 ms de folga antes da primeira nota preservam a consoante
        a = max(0, bl[0][0] - .06); folga = bl[0][0] - a
        s0 = int(a * SR); s1 = min(int((min(fim_o - .06, bl[-1][0] + 1.5)) * SR), y.shape[1])
        vel = np.ones(s1 - s0)
        for (t0, g0), (t1, g1) in zip(bl, bl[1:]):
            vel[int(t0 * SR) - s0:int(t1 * SR) - s0] = (t1 - t0) / ((g1 - g0) * col)
        seg = pb.time_stretch(np.ascontiguousarray(y[:, s0:s1], np.float32), SR, stretch_factor=vel, high_quality=True)
        f = min(400, seg.shape[1] // 4); seg[:, :f] *= np.linspace(0, 1, f); seg[:, -f:] *= np.linspace(1, 0, f)
        p = int((bl[0][1] * col - folga) * SR)
        if p < 0: seg = seg[:, -p:]; p = 0
        if i < len(pares): seg = seg[:, :max(1, int(pares[i][1] * col * SR) - p - 2600)]
        f = min(1500, seg.shape[1]); seg[:, -f:] *= np.linspace(1, 0, f)
        n = min(seg.shape[1], out.shape[1] - p); out[:, p:p + n] += seg[:, :n]
        ini = i
    return out

def ir_para(t, pares):
    a, b = zip(*pares); return np.interp(t, a, b)

# ---------------------------------------------------------------- instrumentos
rng = np.random.default_rng(1)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
T = lambda s: np.arange(int(s * SR)) / SR
def filtro(x, fc, tipo='low', o=2): return sg.sosfilt(sg.butter(o, fc, tipo, fs=SR, output='sos'), x)
def serra(f, t, fase=0.):
    dt = f / SR; p = (fase + f * t) % 1; y = 2 * p - 1
    a = p < dt; x = p[a] / dt; y[a] -= 2 * x - x * x - 1
    a = p > 1 - dt; x = (p[a] - 1) / dt; y[a] -= x * x + 2 * x + 1
    return y
def quadrada(f, t, d=.5): return (serra(f, t) - serra(f, t, d)) * .5
def bordas(x, a=.003, r=.02):
    n, m = max(1, int(a * SR)), max(1, int(r * SR)); x = x.copy()
    x[:n] *= np.linspace(0, 1, len(x[:n])); x[-m:] *= np.linspace(1, 0, len(x[-m:])); return x

def bateria(estilo):
    t = T(.45); r = lambda s: rng.standard_normal(int(s * SR))
    kick = np.sin(2 * np.pi * (48 * t + 7.5 * (1 - np.exp(-t * 32)))) * np.exp(-t * 8.5)
    kick = np.tanh(1.8 * kick); kick[:220] += r(1)[:220] * np.linspace(.3, 0, 220)
    tc = T(.28); env = sum(np.exp(-np.maximum(tc - d, 0) * 220) * (tc >= d) for d in (0, .011, .022)) * .6 + np.exp(-tc * 19) * .7
    clap = filtro(r(.28)[:len(tc)], (900, 7500), 'band') * env
    th = T(.07); hat = filtro(r(.07)[:len(th)], 7500, 'high') * np.exp(-th * 75)
    to = T(.3); ab = filtro(r(.3)[:len(to)], 6500, 'high') * np.exp(-to * 13)
    tt = T(.09); tam = (np.sin(2 * np.pi * 760 * tt) + .6 * np.sin(2 * np.pi * 1180 * tt)) * np.exp(-tt * 60) + filtro(r(.09)[:len(tt)], 3000, 'high') * np.exp(-tt * 110) * .5
    tg = T(.22); con = np.sin(2 * np.pi * (215 * tg + 1.1 * (1 - np.exp(-tg * 45)))) * np.exp(-tg * 19)
    ts = T(.22); cai = np.sin(2 * np.pi * 190 * ts) * np.exp(-ts * 28) * .7 + filtro(r(.22)[:len(ts)], 1800, 'high') * np.exp(-ts * 20) * .6
    k = dict(kick=kick, clap=clap, hat=hat, aberto=ab, tamborim=tam, conga=con, caixa=cai)
    if estilo == '8bit':
        k = {n: np.round(np.repeat(v[::4], 4)[:len(v)] * 7) / 7 for n, v in k.items()}
    return {n: bordas(v / np.abs(v).max(), .0003, .01) for n, v in k.items()}

def tocar(tipo, m, d):
    f = hz(m)
    if tipo == '808':
        t = T(d + .05); x = np.sin(2 * np.pi * (f * t + 1.2 * (1 - np.exp(-t * 40)))) * np.exp(-t * 2.2)
        return bordas(np.tanh(2.6 * x) * .8, .002, .04)
    if tipo == 'sub':
        t = T(d); return bordas(np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t), .01, .06) * .8
    if tipo == 'tri':
        t = T(d); return bordas(np.round(sg.sawtooth(2 * np.pi * f * t, .5) * 7.5) / 7.5, .001, .005)
    if tipo == 'slap':
        t = T(d + .03); mod = np.exp(-t * 16) * 3.2
        x = np.sin(2 * np.pi * f * t + mod * np.sin(2 * np.pi * 2 * f * t)) * .8 + np.tanh(3 * np.sin(2 * np.pi * f * t)) * .45
        x += filtro(serra(2 * f, t), 1600) * np.exp(-t * 13) * .5
        return bordas(x * np.exp(-t * 3), .002, .03)
    if tipo == 'rhodes':
        t = T(d + .4); return bordas(np.sin(2 * np.pi * f * t + 1.1 * np.exp(-t * 5) * np.sin(2 * np.pi * f * t)) * np.exp(-t * 2) + .12 * np.sin(2 * np.pi * 7 * f * t) * np.exp(-t * 14), .004, .3)
    if tipo == 'cowbell':
        t = T(.32); x = quadrada(f, t) + quadrada(f * 1.48, t) * .7
        return bordas(filtro(x, (400, 6000), 'band') * np.exp(-t * 11), .001, .03)
    if tipo in ('quadrada', 'arpejo'):
        t = T(d); return bordas(quadrada(f, t, .25 if tipo == 'arpejo' else .5) * (.45 + .55 * np.exp(-t * 8)), .001, .01)
    if tipo == 'pluck':
        t = T(d + .25); x = serra(f, t) + serra(f * 1.006, t, .3) + .5 * quadrada(f / 2, t)
        return bordas((filtro(x, 5000) * np.exp(-t * 26) + filtro(x, 1300) * np.exp(-t * 7)) * .5, .002, .1)
    if tipo == 'piano':
        t = T(d + 1.6); x = sum(np.sin(2 * np.pi * f * k * np.sqrt(1 + 4e-4 * k * k) * t) * np.exp(-t * (.9 + .55 * k)) / k ** 1.5 for k in range(1, 9) if f * k < 14000)
        x[:900] += filtro(rng.standard_normal(900), 1800) * np.linspace(.12, 0, 900); return bordas(x * .5, .003, .5)
    if tipo == 'arp':
        t = T(d + .2); x = serra(f, t) + serra(f * 1.008, t, .4)
        return bordas((filtro(x, 6500) * np.exp(-t * 30) * .5 + filtro(x, 2000) * np.exp(-t * 11)) * .5, .002, .08)
    if tipo == 'rolante':
        t = T(d); x = filtro(serra(f * 2, t) + serra(f * 2.01, t, .5), 900) * np.exp(-t * 9) * .5 + np.sin(2 * np.pi * f * t) * .8
        return bordas(np.tanh(1.5 * x), .003, .02)
    raise KeyError(tipo)

def super_serra(notas, d, brilho):
    """Acorde estereo de serras desafinadas."""
    t = T(d); o = np.zeros((2, len(t)))
    for m in notas:
        for k, c in enumerate((-14, -7, 0, 6, 13)):
            x = serra(hz(m + c / 100), t, rng.random()); p = .5 + (k - 2) * .2
            o[0] += x * np.cos(p * np.pi / 2); o[1] += x * np.sin(p * np.pi / 2)
    return np.stack([bordas(filtro(c, brilho), .02, .06) for c in o]) / (3 * len(notas))

# ---------------------------------------------------------------- composicao
class Projeto:
    def __init__(s, bpm, compassos, swing=0):
        s.bpm, s.passo, s.swing = bpm, 15 / bpm, swing
        s.n = int((compassos * 16 * s.passo + 2.5) * SR); s.faixas, s.midi, s.kicks = {}, {}, []
    def som(s, faixa, x, passo, g=1., pan=0.):
        b = s.faixas.setdefault(faixa, np.zeros((2, s.n), np.float32))
        p = int((passo + (s.swing if int(passo) % 2 else 0)) * s.passo * SR)
        if x.ndim == 1: x = np.stack([x * min(1, 1 - pan), x * min(1, 1 + pan)])
        n = min(x.shape[1], s.n - p)
        if n > 0: b[:, p:p + n] += x[:, :n] * g
    def nota(s, faixa, m, passo, dur, vel=100): s.midi.setdefault(faixa, []).append((passo, dur, int(m), int(vel)))
    def salvar_midi(s, arq):
        mf = mido.MidiFile(ticks_per_beat=480); t0 = mido.MidiTrack(); mf.tracks.append(t0)
        t0.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(s.bpm)))
        for ch, (nome, ns) in enumerate(s.midi.items()):
            tr = mido.MidiTrack(); mf.tracks.append(tr); tr.append(mido.MetaMessage('track_name', name=nome)); ev = []
            c = 9 if nome == 'bateria' else ch % 9
            for p, d, m, v in ns: ev += [(round(p * 120), 1, m, v), (round((p + d) * 120), 0, m, 0)]
            ult = 0
            for tk, on, m, v in sorted(ev):
                tr.append(mido.Message('note_on' if on else 'note_off', channel=c, note=m, velocity=v, time=tk - ult)); ult = tk
        mf.save(arq)

def acorde(tonica, modo, grau):
    e = [0, 2, 3, 5, 7, 8, 10] if modo == 'menor' else [0, 2, 4, 5, 7, 9, 11]
    return [tonica + e[(grau + k) % 7] + 12 * ((grau + k) // 7) for k in (0, 2, 4)]

def harmonizar(mel, tonica, modo, n, funcional=False):
    """Viterbi: um acorde por compasso que combine com o que esta sendo cantado."""
    graus = [0, 2, 3, 4, 5, 6] if modo == 'menor' else [0, 1, 2, 3, 4, 5]
    S = np.zeros((n, len(graus)))
    for a, b, m in mel:
        for c in range(max(0, int(a // 8)), min(n, int(b // 8) + 1)):
            d = max(0, min(b, c * 8 + 8) - max(a, c * 8)) / 8
            for j, g in enumerate(graus):
                ac = [x % 12 for x in acorde(tonica, modo, g)]
                S[c, j] += d * (1 if m % 12 in ac else .1 if (m - ac[0]) % 12 in (2, 10, 11) else -.6)
    TR = np.array([[-.35 if a == b else .15 if (b - a) % 7 in (3, 4, 5) else 0 for b in graus] for a in graus])
    if funcional:  # balada: so caminhos de hino (I-IV-V-I, ii-V, V-vi-IV); troca preferindo a cabeca do compasso
        bons = {0: {3: .3, 4: .25, 5: .25, 1: .1}, 1: {4: .4}, 2: {5: .3, 3: .2}, 3: {0: .3, 4: .3, 1: .1}, 4: {0: .4, 5: .3}, 5: {3: .35, 1: .25, 4: .1}}
        TR = np.array([[.12 if a == b else bons.get(a, {}).get(b, -.5) for b in graus] for a in graus]); S = S - .15 * np.array([g == 2 for g in graus])
    C = S[0] + [.3 if g == 0 else 0 for g in graus]; volta = []
    for c in range(1, n):
        M = C[:, None] + TR; volta.append(M.argmax(0)); C = M.max(0) + S[c] + (.12 * (np.array(graus) == 0) if c % 4 == 0 else 0)
    k = int(C.argmax()); r = [k]
    for v in volta[::-1]: k = int(v[k]); r.append(k)
    return [graus[k] for k in r[::-1]]

def voz_perto(ac, centro):
    return sorted(m + 12 * round((centro - m) / 12) for m in ac)

def montar(voz, mel, tonica, modo, bpm, nome, amostra):
    E = ESTILOS[nome]; col = 30 / bpm; bar = int(8 * col * SR)
    nb = int(np.ceil(voz.shape[1] / bar)); ativo = [rms(voz[:, c * bar:(c + 1) * bar]) for c in range(nb)]
    lim = max(ativo) * .12
    jan = [c for c in range(0, nb, 4) if sum(a > lim for a in ativo[c:c + 8]) >= 3] or [0]
    sel = [jan[0]]
    for c in jan:
        if c >= sel[-1] + 8: sel.append(c)
    if len(sel) > 3:  # musica longa: comeco + os dois trechos de voz mais fortes, em ordem
        sel = sel[:1] + sorted(sorted(sel[1:], key=lambda c: -sum(ativo[c:c + 8]))[:2])
    A, B, C = (sel + [sel[-1]] * 2)[:3]
    # (secao, compassos, trecho da voz, intensidade)
    plano = [('intro', 8, A, 0), ('verso', 8, B, 1), ('subida', 8, C, 0), ('drop', 16, None, 3),
             ('pausa', 8, A, 1), ('subida', 8, B, 1), ('drop', 16, C, 3), ('final', 4, None, 1)]
    total = sum(p[1] for p in plano); P = Projeto(bpm, total, E['swing']); K = bateria(nome)
    graus_voz = harmonizar(mel, tonica, modo, nb + 8)
    base = 36 + (tonica - 4) % 12 - 8 if E['baixo'] != 'slap' else 36 + (tonica - 4) % 12 - 8  # Mi1..Re#2: grave audivel
    motivo = [(0, 2, 2), (3, 2, 1), (6, 2, 2), (8, 1, 0), (10, 2, 1), (13, 2, 2)]
    motivo2 = [(0, 1, 0), (2, 1, 1), (4, 2, 2), (7, 2, 1), (10, 1, 2), (11, 1, 2), (12, 3, 0)]
    c0 = 0; marcas = []
    for si, (sec, nc, tr, forca) in enumerate(plano):
        marcas.append((sec, c0)); ini = c0 * 16
        if tr is not None:
            v = voz[:, tr * bar:(tr + 8) * bar].copy()
            f = 900; v[:, -f:] *= np.linspace(1, 0, f); v[:, :60] *= np.linspace(0, 1, 60)
            P.som('voz', v, ini, .8 if sec == 'drop' else 1)
        for c in range(nc):
            s0 = ini + c * 16; ult = c == nc - 1
            g = graus_voz[tr + c] if tr is not None and c < 8 else E['prog'][c % 4]
            ac = acorde(tonica, modo, g); raiz = base + (ac[0] - tonica) % 12
            if raiz > base + 7: raiz -= 12
            ac5 = voz_perto(ac, 62)
            corta = sec == 'subida' and ult       # vazio de meio compasso antes do drop
            # --- acordes
            prog = c / nc
            if E['acorde'] == 'serra' or sec in ('intro', 'subida', 'pausa') and nome not in ('8bit', 'lofi'):
                br = {'intro': 900, 'verso': 1300, 'pausa': 1300, 'final': 900}.get(sec, 700 * 9 ** prog if sec == 'subida' else 5200)
                if sec == 'drop':
                    for p in (0, 3, 6, 10, 13): P.som('acordes', super_serra(ac5, 2 * P.passo, br), s0 + p, .55)
                else: P.som('acordes', super_serra(ac5, (8 if corta else 16) * P.passo, br), s0, .55)
                for m in ac5: P.nota('acordes', m, s0, 8 if corta else 16, 80)
            if E['acorde'] != 'serra' and not corta:
                if E['acorde'] == 'arpejo':
                    for p in range(0, 16): P.som('acordes', tocar('arpejo', ac5[p % 3] + 12 * (p % 6 > 2), P.passo * .9), s0 + p, .22 if forca else .3); P.nota('arpejo', ac5[p % 3] + 12 * (p % 6 > 2), s0 + p, 1, 80)
                elif sec != 'subida' or nome == 'lofi':
                    for p in ((0, 10) if E['acorde'] == 'rhodes' else (0, 3, 6, 10, 12)):
                        for m in ac5: P.som('acordes', tocar(E['acorde'], m, (6 if E['acorde'] == 'rhodes' else 1.5) * P.passo), s0 + p, .2 if sec != 'intro' else .12, (m % 5 - 2) * .15); P.nota('pluck', m, s0 + p, 2, 85)
            # --- bateria
            def bate(n, linha, g, midi, pan=0., ate=16):
                for p, ch in enumerate(linha):
                    if ch == 'x' and p < ate:
                        h = g * (1 if n in ('kick', 'clap') else (1 if p % 4 == 0 else .72) * rng.uniform(.88, 1.05))
                        P.som('bumbo' if n == 'kick' else 'bateria', K[n], s0 + p, h, pan); P.nota('bateria', midi, s0 + p, 1, 60 + 60 * min(1, h))
                        if n == 'kick': P.kicks.append(s0 + p)
            ate = 8 if corta else 16
            if forca >= 1 and sec != 'subida':
                bate('hat', E['hat'], .2, 42, .15); bate('tamborim', E.get('tamborim', ''), .13, 75, -.35)
            if sec in ('verso', 'pausa') and c >= 4 or sec == 'final': bate('kick', E['kick'], .75, 36); bate('clap', E['clap'], .35, 39)
            if sec == 'drop':
                virada = c % 8 == 7
                bate('kick', E['kick'], 1, 36, ate=12 if virada else 16); bate('clap', E['clap'], .6, 39)
                bate('conga', E.get('conga', ''), .3, 63, .3); bate('aberto', E.get('aberto', ''), .24, 46, -.1)
                if virada:
                    for p in (12, 13, 14, 15): P.som('bateria', K['caixa'], s0 + p, .3 + .1 * (p - 12))
            if sec == 'subida' and nome != 'lofi' and c >= nc - 4:
                dens = {0: 4, 1: 2, 2: 1, 3: 1}[c - (nc - 4)]
                for p in range(0, ate, dens): P.som('bateria', K['caixa'], s0 + p, .12 + .4 * ((c - nc + 4) * 16 + p) / 64); P.nota('bateria', 38, s0 + p, 1, 90)
            # --- baixo
            if sec == 'drop' or sec in ('verso', 'pausa', 'final') and c >= (0 if sec == 'final' else 4):
                ps = [p for p, ch in enumerate(E['linha']) if ch == 'x']
                for i, p in enumerate(ps):
                    d = (ps[i + 1] if i + 1 < len(ps) else 16) - p
                    m = raiz + (12 if E['baixo'] == 'slap' and i % 4 == 3 else 0)
                    P.som('baixo', tocar(E['baixo'], m, min(d, 4) * P.passo * .95), s0 + p, .75 if sec == 'drop' else .55); P.nota('baixo', m, s0 + p, min(d, 4), 100)
            elif sec == 'subida' and c < nc - 2:
                P.som('baixo', tocar('sub', raiz, 16 * P.passo), s0, .3); P.nota('baixo', raiz, s0, 16, 70)
            # --- gancho do drop
            if sec == 'drop':
                alto = voz_perto(ac, 71 if E['gancho'] != 'cowbell' else 76)
                for p, d, k in (motivo2 if c % 8 >= 4 else motivo):
                    if c % 4 == 3: k = (k + 1) % 3
                    if tr is not None and c < 8 and p not in (0, 6, 10): continue  # abre espaco para a voz
                    m = alto[k]
                    if E['gancho'] == 'voz': P.som('gancho', amostra(m, d * P.passo * 1.1), s0 + p, .62, .12 * (k - 1)); P.som('gancho', tocar('pluck', m, d * P.passo), s0 + p, .2, -.12 * (k - 1))
                    else: P.som('gancho', tocar(E['gancho'], m, d * P.passo), s0 + p, .4)
                    P.nota('gancho', m, s0 + p, d, 100)
        # --- efeitos
        if sec == 'subida' and nome != 'lofi':
            d = (nc * 16 - 8) * P.passo; t = T(d); r = rng.standard_normal((2, len(t)))
            q = (t / d) ** 2; r = np.stack([filtro(x, 900, 'high') * q * .5 + filtro(x, 5000, 'high') * q ** 2 * .6 for x in r])
            tom_ = np.sin(2 * np.pi * np.cumsum(hz(tonica % 12 + 60) * 2 ** (t / d)) / SR) * q * .12
            P.som('efeitos', np.stack([bordas(x + tom_, .01, .03) for x in r]), ini, .3)
        if sec == 'drop':
            t = T(2.2); x = filtro(rng.standard_normal(len(t)), 3500, 'high') * np.exp(-t * 2.1) * .35 + np.sin(2 * np.pi * (38 * t + 3 * (1 - np.exp(-t * 9)))) * np.exp(-t * 2.4) * .6
            P.som('efeitos', bordas(x, .001, .1), ini, .6)
        c0 += nc
    t = T(1); fim = total * 16
    P.som('efeitos', K['kick'], fim, .8)
    for m in voz_perto(acorde(tonica, modo, 0), 62): P.som('acordes', tocar('pluck' if nome != 'lofi' else 'rhodes', m, 1.2), fim, .3)
    if E.get('vinil'):
        x = rng.standard_normal(P.n) * .004; i = rng.integers(0, P.n, P.n // 9000); x[i] += rng.uniform(-.12, .12, len(i)); P.som('efeitos', filtro(x, 6000), 0)
    return P, marcas, E

def montar_epico(voz, mel, tonica, modo, bpm, coral):
    """Arranjo cinematografico: piano e coral da propria voz -> tambores -> drop melodico -> despedida."""
    if modo == 'maior': tonica, modo = (tonica - 3) % 12, 'menor'  # mesma escala, cor mais dramatica
    E = ESTILOS['epico']; bar = int(240 / bpm * SR); nb = int(np.ceil(voz.shape[1] / bar))
    ativo = [rms(voz[:, c * bar:(c + 1) * bar]) for c in range(nb)]; lim = max(ativo) * .12
    sel = []
    for c in range(0, nb, 4):
        if (not sel or c >= sel[-1] + 8) and sum(a > lim for a in ativo[c:c + 8]) >= 3: sel.append(c)
    sel = sel or [0]
    if len(sel) > 3: sel = sel[:1] + sorted(sorted(sel[1:], key=lambda c: -sum(ativo[c:c + 8]))[:2])
    A, B, C = (sel + [sel[-1]] * 2)[:3]
    plano = [('intro', 8, A), ('verso', 8, B), ('subida', 8, C), ('drop', 16, None), ('pausa', 8, A), ('subida', 8, B), ('drop', 16, C), ('final', 8, A)]
    P = Projeto(bpm, sum(p[1] for p in plano)); K = bateria('epico'); st = P.passo; gv = harmonizar(mel, tonica, modo, nb + 8)
    esc = [0, 2, 3, 5, 7, 8, 10]; grau = lambda g, b: b + esc[g % 7] + 12 * (g // 7)
    t = T(1.6); taiko = np.sin(2 * np.pi * (52 * t + 2.2 * (1 - np.exp(-t * 22)))) * np.exp(-t * 3.6) + filtro(rng.standard_normal(len(t)), (120, 900), 'band') * np.exp(-t * 16) * .8
    taiko = bordas(np.tanh(1.6 * taiko), .001, .2)
    MEL = [[(0, 8, 4), (8, 4, 2), (12, 4, 3)], [(0, 8, 2), (8, 8, 0)], [(0, 6, 4), (6, 6, 6), (12, 4, 4)], [(0, 10, 3), (10, 6, 1)],
           [(0, 8, 4), (8, 4, 7), (12, 4, 8)], [(0, 12, 9), (12, 4, 7)], [(0, 6, 9), (6, 6, 8), (12, 4, 6)], [(0, 16, 8)]]
    tb = 60 + (tonica + 6) % 12 - 6; rb = 33 + (tonica - 9) % 12; c0 = 0; marcas = []; ndrop = 0
    for sec, nc, tr in plano:
        marcas.append((sec, c0)); ini = c0 * 16; ndrop += sec == 'drop'
        if tr is not None:
            v = voz[:, tr * bar:(tr + 8) * bar].copy(); v[:, -900:] *= np.linspace(1, 0, 900); v[:, :60] *= np.linspace(0, 1, 60); P.som('voz', v, ini)
        for c in range(nc):
            s0 = ini + 16 * c; q = c / nc; corta = sec == 'subida' and c == nc - 1; dur = 8 if corta else 16
            g = gv[tr + c] if tr is not None and c < 8 else (0, 5, 2, 6)[c % 4]
            ac = acorde(tonica, modo, g); raiz = rb + (ac[0] - tonica) % 12
            if raiz > 44: raiz -= 12
            ac4 = voz_perto(ac, 62); cheio = sec == 'drop'
            # piano: arpejo lento e aberto
            if sec in ('intro', 'verso', 'pausa', 'final') or cheio and c >= 8:
                ns = [raiz + 12, ac4[0], ac4[1], ac4[2], ac4[0] + 12, ac4[2], ac4[1], ac4[2]]
                for i, m in enumerate(ns if sec != 'intro' or c >= 4 else ns[:4]):
                    p = i * (2 if sec != 'intro' or c >= 4 else 4)
                    P.som('piano', tocar('piano', m, 3 * st), s0 + p, (.5 if i == 0 else .34) * rng.uniform(.88, 1.08), (m - 62) / 60); P.nota('piano', m, s0 + p, 4, 80 if i else 95)
            # coral feito com a nota longa do proprio cantor
            if not (sec in ('intro', 'pausa') and c < 4) and sec != 'verso':
                for i, m in enumerate(ac4): P.som('coral', coral(m, dur * st + .25), s0, .34 if cheio else .2 + .14 * q, (i - 1) * .5); P.nota('coral', m, s0, dur, 80)
            # cordas que abrem o brilho aos poucos
            if sec in ('verso', 'subida', 'drop') or sec in ('pausa', 'final') and c >= 4 and sec == 'pausa':
                br = {'verso': 800 + 700 * q, 'pausa': 900}.get(sec, 900 * 6 ** q if sec == 'subida' else 4800)
                P.som('cordas', super_serra([raiz + 12, *ac4, ac4[0] + 12], dur * st + .06, br), s0, .55); [P.nota('cordas', m, s0, dur, 80) for m in [raiz + 12, *ac4]]
            # arpejo eletronico
            if (sec == 'verso' and c >= 4 or sec == 'subida' or cheio) and not corta:
                so = [ac4[0], ac4[1], ac4[2], ac4[0] + 12, ac4[2], ac4[1] + 12, ac4[0] + 12, ac4[2]]
                for p in range(16):
                    if sec == 'verso' and p % 2: continue
                    m = so[p % 8] + 12; P.som('arpejo', tocar('arp', m, st), s0 + p, (.2 + .1 * q if not cheio else .3) * (1 if p % 4 == 0 else .7), .4 * (-1) ** p); P.nota('arpejo', m, s0 + p, 1, 80)
            # tambores
            if sec == 'subida':
                for p, f in ([(0, 1), (6, .6), (8, .8), (14, .6)] if c < 4 else [(0, 1), (3, .6), (6, .8), (8, .7), (11, .7), (12, .9), (14, .8)]):
                    if p < dur: P.som('tambores', taiko, s0 + p, f * (.45 + .4 * q)); P.nota('tambores', 41, s0 + p, 1, 60 + 60 * f * q)
                if c >= 6:
                    for p in range(0, dur, 1): P.som('bateria', K['caixa'], s0 + p, .1 + .3 * ((c - 6) * 16 + p) / 24)
            if sec in ('verso', 'pausa') and c in (0, 4): P.som('tambores', taiko, s0, .4)
            if cheio:
                for p in (0, 4, 8, 12): P.som('bumbo', K['kick'], s0 + p, 1); P.kicks.append(s0 + p); P.nota('bateria', 36, s0 + p, 1, 115)
                for p in (4, 12): P.som('bateria', K['clap'], s0 + p, .6); P.nota('bateria', 39, s0 + p, 1, 100)
                for p in range(16): P.som('bateria', K['aberto' if p % 4 == 2 else 'hat'], s0 + p, .22 if p % 4 == 2 else .13 * rng.uniform(.7, 1), .15); P.nota('bateria', 46 if p % 4 == 2 else 42, s0 + p, 1, 80)
                if c % 4 == 0: P.som('tambores', taiko, s0, .7)
                if c % 8 == 7: [P.som('tambores', taiko, s0 + p, f) for p, f in ((8, .5), (11, .6), (14, .8))]
                for p in range(16):
                    if p % 4: P.som('baixo', tocar('rolante', raiz, st * .92), s0 + p, .75); P.nota('baixo', raiz, s0 + p, 1, 100)
                if tr is None or c >= 8:
                    for p, d, k in MEL[c % 8]:
                        m = grau(k, tb + 12); alto = [m, m - 12] if ndrop == 1 and c < 8 else [m, m - 12, m + 12]
                        P.som('lead', super_serra(alto, d * st + .05, 5500), s0 + p, .75); P.nota('lead', m, s0 + p, d, 105)
                        if d >= 4: P.som('coral', coral(m if m < 80 else m - 12, d * st + .1), s0 + p, .4)
            elif sec in ('verso', 'subida') and not corta: P.som('baixo', tocar('sub', raiz, 16 * st), s0, .4); P.nota('baixo', raiz, s0, 16, 70)
        if sec == 'subida':
            d = (nc * 16 - 8) * st; t = T(d); u = t / d; r = [bordas(filtro(rng.standard_normal(len(t)), 1200, 'high') * u ** 2.5 * .5, .01, .02) for _ in (0, 1)]
            P.som('efeitos', np.stack(r), ini, .3)
        if cheio:
            t = T(3.5); x = filtro(rng.standard_normal(len(t)), 3000, 'high') * np.exp(-t * 1.3) * .3 + np.sin(2 * np.pi * (34 * t + 4 * (1 - np.exp(-t * 7)))) * np.exp(-t * 1.6) * .7
            P.som('efeitos', bordas(x, .001, .3), ini, .7)
        c0 += nc
    for i, m in enumerate([rb + 12, *voz_perto(acorde(tonica, modo, 0), 62)]): P.som('piano', tocar('piano', m, 1.5), c0 * 16 + i * .5, .45)
    return P, marcas, E

# ---------------------------------------------------------------- mixagem
def mixar(P, E):
    b = pb.Pedalboard
    f = P.faixas; colch = 60 / P.bpm * .75
    fx = {
        'voz': b([pb.HighpassFilter(110), pb.Compressor(-22, 3.5, 4, 120), pb.PeakFilter(300, -2, .8), pb.HighShelfFilter(6500, 3), pb.Gain(2),
                  pb.Mix([pb.Gain(0), b([pb.HighpassFilter(350), pb.Delay(colch, .3, 1), pb.LowpassFilter(4500), pb.Gain(-17)]), b([pb.HighpassFilter(300), pb.Reverb(.75, .4, 1, 0, 1), pb.Gain(-13)])])]),
        'gancho': b([pb.HighpassFilter(220), pb.Mix([pb.Gain(0), b([pb.Delay(colch, .3, 1), pb.Gain(-13)]), b([pb.Reverb(.6, .5, 1, 0, 1), pb.Gain(-12)])])]),
        'acordes': b([pb.HighpassFilter(180), pb.Chorus(.6, .2, mix=.3), pb.Mix([pb.Gain(0), b([pb.Reverb(.7, .5, 1, 0, 1), pb.Gain(-12)])])]),
        'baixo': b([pb.Distortion(9 if E.get('sujo') else 4), pb.LowpassFilter(5000), pb.Gain(-9 if E.get('sujo') else -4)]),
        'bateria': b([pb.HighpassFilter(90), pb.Compressor(-14, 2.5, 8, 80), pb.Mix([pb.Gain(0), b([pb.HighpassFilter(500), pb.Reverb(.25, .6, 1, 0, 1), pb.Gain(-17)])])]),
        'bumbo': b([pb.Gain(0)]), 'efeitos': b([pb.HighpassFilter(32), pb.Reverb(.8, .4, .3, .8, 1)]),
    }
    if E.get('solto'):  # espaco de sala grande
        sala = lambda g, hp=250, tam=.9: b([pb.HighpassFilter(hp), pb.Reverb(tam, .3, 1, 0, 1), pb.Gain(g)]); eco = lambda g: b([pb.HighpassFilter(350), pb.Delay(colch, .42, 1), pb.LowpassFilter(4000), pb.Gain(g)])
        fx['voz'] = b([pb.HighpassFilter(110), pb.Compressor(-22, 3, 6, 150), pb.PeakFilter(300, -2, .8), pb.HighShelfFilter(6500, 3), pb.Gain(2), pb.Mix([pb.Gain(0), eco(-15), sala(-9)])])
        fx['piano'] = b([pb.HighpassFilter(70), pb.Mix([pb.Gain(0), sala(-9)])]); fx['cordas'] = b([pb.HighpassFilter(160), pb.Chorus(.4, .25, mix=.35), pb.Mix([pb.Gain(0), sala(-9)])])
        fx['coral'] = b([pb.HighpassFilter(200), pb.Chorus(.7, .3, mix=.4), pb.LowpassFilter(7000), pb.Mix([pb.Gain(-3), sala(-3)])]); fx['arpejo'] = b([pb.HighpassFilter(350), pb.Mix([pb.Gain(0), eco(-8), sala(-11)])])
        fx['lead'] = b([pb.HighpassFilter(250), pb.Mix([pb.Gain(0), eco(-12), sala(-8)])]); fx['tambores'] = b([pb.HighpassFilter(38), pb.Mix([pb.Gain(0), sala(-8, 120, .85)])])
    duck = np.ones(P.n, np.float32); n = int(.17 * SR); curva = 1 - np.linspace(1, 0, n) ** 1.6
    for k in P.kicks:
        p = int((k + (P.swing if k % 2 else 0)) * P.passo * SR); m = min(n, P.n - p); duck[p:p + m] = np.minimum(duck[p:p + m], curva[:m])
    forca = {'baixo': .85, 'acordes': .75, 'gancho': .35, 'voz': .12, 'efeitos': .3, 'cordas': .75, 'coral': .5, 'arpejo': .45, 'lead': .4, 'piano': .3, 'tambores': .3}
    vol = {'voz': 1.15, 'baixo': .42, 'bumbo': .62, 'bateria': 2.1, 'acordes': .8, 'gancho': 1.0, 'efeitos': .8, 'cordas': 1.5, 'coral': .36, 'arpejo': 1.1, 'lead': .8, 'piano': .75, 'tambores': .7}
    if E.get('solto'): vol.update(bumbo=1.0, bateria=2.9, baixo=.55, voz=1.3)
    for k in f:
        x = fx[k](f[k], SR); d = forca.get(k, 0); f[k] = x * (1 - d + d * duck) * vol[k]
    # a voz manda: abre um buraco nos acordes/gancho enquanto ela canta
    e = np.sqrt(sg.sosfiltfilt(sg.butter(1, 4, fs=SR, output='sos'), (f['voz'] ** 2).mean(0)).clip(0)) if 'voz' in f else np.zeros(P.n)
    abre = 1 - .35 * np.clip(e / (e.max() * .4 + 1e-9), 0, 1)
    for k in ('acordes', 'gancho', 'cordas', 'coral', 'arpejo', 'piano'):
        if k in f: f[k] = f[k] * abre
    f = P.faixas = {k: v.astype(np.float32) for k, v in f.items()}
    m = sum(f.values()); m *= .5 / np.abs(m).max()
    m = b([pb.HighpassFilter(28), pb.Compressor(-16, 2, 20, 150), pb.HighShelfFilter(9000, 1.5)])(m, SR)
    if E.get('vinil'): m = pb.LowpassFilter(9000)(m, SR)
    return m

def exportar(m, arq, lufs=-10):
    """Ajusta o volume final (LUFS) com limitador e grava WAV + MP3."""
    def medir(x):
        r = subprocess.run(['ffmpeg', '-hide_banner', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=x.T.astype(np.float32).tobytes(), capture_output=True, check=True)
        return float(r.stderr.decode().rsplit('I:', 1)[1].split()[0])
    g = lufs - medir(m)
    for _ in range(3):
        y = pb.Pedalboard([pb.Gain(g), pb.Clipping(1.5), pb.Limiter(-1.5, 80)])(m, SR); g += lufs - medir(y)
    y *= min(1, .84 / np.abs(y).max())  # folga de pico para o MP3
    sf.write(f'{arq}.wav', y.T, SR, 'PCM_24')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{arq}.wav', '-b:a', '320k', f'{arq}.mp3'], check=True)
    return y, medir(y)

# ---------------------------------------------------------------- principal
def remixar(entrada, estilo='funk', bpm=None, saida='saida', semente=1):
    global rng
    rng = np.random.default_rng(semente); E = ESTILOS[estilo]; saida = Path(saida); saida.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(entrada), '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-'], capture_output=True)
    if r.returncode or len(r.stdout) < SR * 8 * 3: sys.exit(f'Nao consegui ler pelo menos 3 s de audio de {entrada}: {r.stderr.decode()[-200:]}')
    y = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).T.copy()
    st = separar(y); voz = st['vocals']; resto = st['drums'] + st['bass'] + st['other']
    acapella = rms(resto) < rms(voz) * .35
    if acapella:
        # o separador rouba pedacos da voz; devolve o que for tonal, deixa fora chiado e plateia
        fl = librosa.feature.spectral_flatness(y=st['other'].mean(0), hop_length=512)[0]; ev = librosa.feature.rms(y=st['other'].mean(0), hop_length=512)[0]
        dr = librosa.feature.rms(y=st['drums'].mean(0), hop_length=512)[0]
        g = sg.medfilt(((fl < .02) & (dr < ev * .15)).astype(float), 41); voz = voz + st['other'] * np.interp(np.arange(y.shape[1]), np.arange(len(g)) * 512, g)
    notas = notas_cantadas(voz)
    if not notas: sys.exit('Nao encontrei melodia cantada neste audio.')  # shortcut: precisa de voz, criar modo instrumental quando aparecer um caso
    tonica, modo = achar_tom(notas)
    if acapella:
        opcoes = [bpm] if bpm else range(E['bpm'][0], E['bpm'][1] + 1, 2)
        custo, bpm, pares, pausa = min((*(lambda r: (r[0], b, r[1], r[2]))(encaixar_canto(notas, b, E.get('solto', .3))),) for b in opcoes)
    else:
        z = (y if rms(st['drums']) < .01 else st['drums']).mean(0)
        t, bt = librosa.beat.beat_track(y=z, sr=SR, units='time'); t = float(np.atleast_1d(t)[0])
        op = [t * k for k in (.5, 1, 2)]; meio = sum(E['bpm']) / 2
        alvo = min(op, key=lambda x: abs(np.log(x / meio))); bpm = bpm or round(float(np.clip(alvo, *E['bpm'])) if .8 < np.clip(alvo, *E['bpm']) / alvo < 1.25 else alvo)
        k = {0: 4, 1: 2, 2: 1}[op.index(alvo)]  # colcheias por batida detectada
        lo = librosa.onset.onset_strength(y=filtro(z, 150), sr=SR); ft = librosa.time_to_frames(bt, sr=SR)
        fase = int(np.argmax([lo[np.minimum(ft[i::4], len(lo) - 1)].mean() for i in range(4)])) if len(bt) >= 8 else 0
        if len(bt) < 4: sys.exit('Nao achei a batida da musica; mande so a voz.')
        # introducao/fim sem bateria: continua a batida para os dois lados, mantendo o compasso
        dt = float(np.median(np.diff(bt))); a0 = float(bt[fase]); antes = int(a0 / dt) // 4 * 4
        bt = np.concatenate([a0 - dt * np.arange(antes, 0, -1), bt[fase:], np.arange(bt[-1] + dt, y.shape[1] / SR, dt)])
        pares = [(float(x), i * k) for i, x in enumerate(bt)]
        pausa = [i > 0 and i * k % 64 == 0 for i in range(len(pares))]  # recomeca a cada 8 compassos: Rubber Band deriva ~0,6 ms/s
    col = 30 / bpm; va = esticar(voz, pares, pausa, col); va *= .11 / rms(va[:, np.abs(va).max(0) > .02])
    mel = [(float(ir_para(a, pares)), float(ir_para(b, pares)), n) for a, b, n in notas]
    L = max(notas, key=lambda n: min(n[1] - n[0], 3) - abs(n[2] - 69) * .05); meio = (L[0] + min(L[1], L[0] + 4)) / 2
    fatia = voz[:, int(max(L[0] + .15, meio - .5) * SR):int(min(L[1], meio + .6) * SR)].astype(np.float32); fatia = fatia / (np.abs(fatia).max() + 1e-9); cache = {}
    def amostra(m, d):
        if m not in cache: cache[m] = pb.time_stretch(np.ascontiguousarray(fatia), SR, 1., pitch_shift_in_semitones=m - L[2], high_quality=True)
        x = cache[m][:, 2000:2000 + int(d * SR)]; return np.stack([bordas(c, .006, .04) for c in x])
    longa = voz[:, int((L[0] + .3) * SR):int(min(L[1] - .1, L[0] + 4.3) * SR)].astype(np.float32); longa = longa / (np.abs(longa).max() + 1e-9); vozes = {}
    def coral(m, d):
        if m not in vozes:
            x = [pb.time_stretch(np.ascontiguousarray(longa), SR, min(1, longa.shape[1] / SR / 3), pitch_shift_in_semitones=m - L[2] + c) for c in (-.09, .08)]
            vozes[m] = np.stack([x[0][0], x[1][1]])
        x = vozes[m]; x = np.tile(x, int(np.ceil(d * SR / x.shape[1])))[:, :int(d * SR)]; return np.stack([bordas(c, .12, .2) for c in x])
    P, marcas, E = montar_epico(va, mel, tonica, modo, bpm, coral) if estilo == 'epico' else montar(va, mel, tonica, modo, bpm, estilo, amostra)
    mix = mixar(P, E); nome = f'{saida}/remix_{estilo}'; m, l = exportar(mix, nome)
    pasta = saida / f'faixas_{estilo}'; pasta.mkdir(exist_ok=True); pico = max(np.abs(v).max() for v in P.faixas.values())
    for k, v in P.faixas.items(): sf.write(pasta / f'{k}.wav', (v / pico * .9).T, SR, 'PCM_24')
    P.salvar_midi(pasta / 'notas.mid')
    seg = lambda c: f'{int(c * 240 / bpm) // 60}:{int(c * 240 / bpm) % 60:02d}'
    info = dict(bpm=bpm, tom=f'{NOMES[tonica]} {modo}', acapella=acapella, lufs=l, secoes=[(s, seg(c)) for s, c in marcas], pares=pares, melodia=mel, voz_antes=voz, voz_depois=va)
    (pasta / 'LEIA.txt').write_text(f"BPM {bpm} | tom {info['tom']}\nNo FL Studio: ajuste o BPM para {bpm} e arraste os WAV para a Playlist, todos no compasso 1.\nnotas.mid abre pelo menu File > Import > MIDI file.\n" + '\n'.join(f'{t}  {s}' for s, t in info['secoes']))
    return info

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('entrada'); a.add_argument('--estilo', choices=ESTILOS, default='funk'); a.add_argument('--bpm', type=float)
    a.add_argument('--saida', default='saida'); a.add_argument('--semente', type=int, default=1); o = a.parse_args()
    i = remixar(o.entrada, o.estilo, o.bpm, o.saida, o.semente)
    print({k: v for k, v in i.items() if k not in ('pares', 'melodia', 'voz_antes', 'voz_depois')})
