"""Demonstracao: 4 compassos originais de cada estilo, com os instrumentos do catalogo. Serve de modelo de levada.
uso: python demo_estilos.py saida.mp3 [pasta_instrumentos]"""
import subprocess, sys
import numpy as np, pedalboard as pb, soundfile as sf
from instrumentos import Banda, SR
C = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'm7': (0, 3, 7, 10), 'M7': (0, 4, 7, 11), '6': (0, 4, 7, 9)}; N = {'C': 0, 'Db': 1, 'D': 2, 'Eb': 3, 'E': 4, 'F': 5, 'Gb': 6, 'G': 7, 'Ab': 8, 'A': 9, 'Bb': 10, 'B': 11}
def ac(s, centro=60):
    r = s[:2] if s[1:2] == 'b' else s[:1]; return sorted(N[r] + i + 12 * round((centro - N[r] - i) / 12) for i in C[s[len(r):]])
def raiz(s, lo=28): r = N[s[:2] if s[1:2] == 'b' else s[:1]]; return lo + (r - lo) % 12
def linha(p, nota, v=95, ac_=20):  # 'x' normal, 'X' acento, '.' pausa
    return [(i % 16 + 16 * (i // 16), 1, nota, v + (ac_ if c == 'X' else 0)) for i, c in enumerate(p) if c in 'xX']
def rep(f, n=4): return [(p + 16 * c, *r) for c in range(n) for p, *r in f(c)]
def mel(t): return [(p, d, m, 100) for p, d, m in t]

def estilos():
    h = ['F', 'C', 'Dm', 'Bb']
    yield 'gospel', 76, 0, {'piano': (rep(lambda c: [(0, 8, m, 75) for m in ac(h[c])] + [(2 * i, 3, ac(h[c])[i % 3] + 12, 60) for i in range(1, 8)] + [(0, 14, raiz(h[c]) + 12, 80)]), 1.1), 'coral': (rep(lambda c: [(0, 15.5, m, 95) for m in ac(h[c], 65)]), .7), 'orgao_hammond': (rep(lambda c: [(0, 15, m, 60) for m in ac(h[c])]), .16),
        'baixo': (rep(lambda c: [(0, 9, raiz(h[c]), 95), (10, 5, raiz(h[c]), 85)]), .55), 'bateria': (rep(lambda c: linha('X.....x.x.......', 36) + linha('....X.......X...', 38) + linha('x.x.x.x.x.x.x.x.', 42, 60) + ([(0, 4, 49, 90)] if c == 0 else [])), .8)}
    h = ['Dm7', 'G7', 'CM7', 'A7']
    yield 'samba', 100, 0, {'violao': (rep(lambda c: [(p, d, m, v) for p, d, v in ((0, 2, 90), (3, 2, 80), (6, 1, 75), (8, 2, 85), (11, 3, 85), (14, 1, 75)) for m in ac(h[c])] + [(0, 6, raiz(h[c], 40), 100), (8, 6, raiz(h[c], 40) + 7, 95)]), 1.2), 'percussao': (rep(lambda c: linha('x...X.x.x...X.x.', 36, 85, 40) + linha('X.xxX.xxX.xxX.xx', 54, 55, 45) + linha('x.x..x.x.x.x..x.', 67, 60) + linha('...x..x...x..x..', 68, 60) + linha('xxxxxxxxxxxxxxxx', 70, 45) + linha('..x.x..x..x.x..x', 60, 75)), 1.), 'percussao_gs': (rep(lambda c: [(6, 1, 79, 80), (9, 1, 78, 70), (11, 2, 79, 85)] if c % 2 else []) , .5),
        'flauta': (mel([(2, 2, 77), (4, 1, 76), (5, 3, 74), (10, 2, 72), (12, 3, 74), (17, 3, 71), (22, 2, 74), (24, 5, 77), (32, 3, 76), (35, 3, 79), (40, 2, 76), (42, 4, 72), (48, 3, 73), (51, 3, 76), (56, 6, 81)]), .5)}
    h = ['A', 'G', 'D', 'A']
    yield 'forro', 112, 0, {'sanfona': (mel([(0, 3, 76), (3, 3, 79), (6, 2, 78), (8, 4, 76), (12, 4, 73), (16, 3, 74), (19, 3, 71), (22, 2, 74), (24, 6, 79), (32, 3, 78), (35, 3, 81), (38, 2, 79), (40, 4, 78), (44, 4, 74), (48, 3, 76), (51, 3, 73), (54, 8, 69)]) + rep(lambda c: [(p, 1.5, m, 70) for p in (2, 6, 10, 14) for m in ac(h[c], 62)]), .75), 'percussao': (rep(lambda c: linha('X..x....X..x....', 36, 105) + linha('......x.......x.', 48, 95) + linha('xx.xxx.xxx.xxx.x', 80, 60) + linha('..X...X...X...X.', 81, 70)), 1.), 'baixo': (rep(lambda c: [(0, 3, raiz(h[c]), 100), (3, 4, raiz(h[c]), 90), (8, 3, raiz(h[c]) + 7, 95), (11, 4, raiz(h[c]), 90)]), .5), 'violao_aco': (rep(lambda c: [(p, 1, m, 70) for p in (2, 6, 10, 14) for m in ac(h[c], 67)]), .4)}
    h = [40, 43, 45, 38]; r = [(0, 2), (2, 1), (4, 2), (6, 2), (8, 1), (10, 2), (12, 2), (14, 2)]
    yield 'rock', 132, 0, {'power_chord': (rep(lambda c: [(p, d * .95, h[c] if h[c] >= 40 else h[c] + 12, 115) for p, d in r]), .55), 'baixo_palheta': (rep(lambda c: [(p, 1.8, (h[c] - 12) if h[c] - 12 >= 28 else h[c], 110) for p in range(0, 16, 2)]), .5), 'bateria': (rep(lambda c: linha('X.x...x.X.x.....', 36, 110, 15) + linha('....X.......X...', 38, 112, 15) + linha('x.x.x.x.x.x.x.x.', 42, 95) + ([(0, 4, 49, 115)] if c % 2 == 0 else []) + (linha('..........xxxxxx', 38, 100) if c == 3 else [])), 1.1), 'guitarra_distorcida': (mel([(32, 6, 76), (38, 2, 74), (40, 4, 71), (44, 4, 69), (48, 8, 74), (56, 6, 78)]), .28)}
    h = ['Dm7', 'G7', 'CM7', 'Am7']
    yield 'lo-fi', 80, .18, {'rhodes': (rep(lambda c: [(p, 7, m, 72) for p in (0, 9) for m in ac(h[c], 62)]), 1.), 'baixo': (rep(lambda c: [(0, 7, raiz(h[c]), 85), (10, 4, raiz(h[c]), 75)]), .6), 'bateria': (rep(lambda c: linha('X......x..X.....', 36, 80) + linha('....X.......X...', 38, 62) + linha('x.x.x.x.x.x.x.x.', 42, 50)), .8), 'vibrafone': (mel([(4, 3, 77), (7, 5, 76), (20, 3, 74), (23, 6, 71), (36, 3, 76), (39, 2, 79), (41, 6, 83), (54, 6, 72)]), .5)}
    h = ['A7', 'D7', 'A7', 'E7']
    yield 'blues', 104, .33, {'gaita': (mel([(0, 3, 76), (3, 1, 74), (4, 4, 72), (10, 2, 69), (12, 3, 72), (18, 6, 74), (26, 4, 72), (32, 3, 76), (35, 5, 79), (42, 2, 76), (44, 3, 74), (48, 3, 71), (51, 1, 74), (52, 8, 69)]), .5), 'guitarra': (rep(lambda c: [(p, 1.5, m, 80) for p in (4, 12) for m in ac(h[c], 62)]), .7), 'baixo': (rep(lambda c: [(4 * i, 3.6, raiz(h[c]) + n, 95) for i, n in enumerate((0, 4, 7, 9))]), .6), 'bateria': (rep(lambda c: linha('X.......x.......', 36, 90) + linha('....X.......X...', 38, 85) + linha('x..xx..xx..xx..x', 51, 75)), .9), 'piano': (rep(lambda c: [(p, 1, m, 70) for p in (3, 7, 11, 15) for m in ac(h[c], 67)]), .6)}
    yield 'africano', 112, 0, {'kalimba': (rep(lambda c: [(p, 3, m, 100) for p, m in zip((0, 3, 6, 8, 10, 12, 14), ((66, 71, 73, 78, 75, 73, 71), (64 + 2, 68, 73, 75, 73, 71, 68))[c % 2])]), .9), 'balafon': (rep(lambda c: [(p, 1, m, 95) for p, m in zip((0, 2, 3, 6, 8, 10, 11, 14), (78, 80, 83, 80, 78, 75, 73, 75))] if c >= 1 else []), .55), 'percussao': (rep(lambda c: linha('X..x..x...x.x...', 64, 100) + linha('..x..x.xx..x..xx', 63, 85) + linha('....x...x.....x.', 62, 85) + linha('X.xxX.xxX.xxX.xx', 70, 60, 30) + linha('x..x..x...x.x...', 67, 60) + linha('X.......X.......', 41, 100)), 1.), 'baixo': (rep(lambda c: [(0, 3, 35, 95), (6, 2, 35, 85), (10, 4, 30 if c % 2 else 35, 90)]), .5)}
    h = ['DM7', 'B7', 'Em7', 'A7']
    yield 'bossa', 128, 0, {'violao': (rep(lambda c: [(p, d, m, 78) for p, d in ((0, 2), (4, 2), (7, 3), (12, 2)) for m in ac(h[c])]), 1.), 'baixo_acustico': (rep(lambda c: [(0, 6, raiz(h[c]), 95), (6, 2, raiz(h[c]) + 7, 80), (8, 6, raiz(h[c]) + 7, 90), (14, 2, raiz(h[c]), 80)]), .8), 'sax': (mel([(0, 6, 66), (6, 2, 69), (8, 7, 73), (16, 6, 71), (22, 2, 69), (24, 6, 66), (32, 5, 67), (37, 3, 71), (40, 6, 74), (48, 4, 73), (52, 4, 71), (56, 7, 69)]), .5), 'percussao': (rep(lambda c: linha('XxxxXxxxXxxxXxxx', 70, 45, 25) + linha(('x..x..x...x..x..', 'x..x..x...x..x..')[c % 2], 75, 60)), .6), 'bateria': (rep(lambda c: linha('x..xx..xx..xx..x', 36, 55)), .5)}

def montar(b, nome, bpm, sw, partes):
    n = int((64 * 15 / bpm + 1.6) * SR); mix = np.zeros((2, n), np.float32); pan = dict(violao=-.3, violao_aco=.35, guitarra=.35, piano=-.2, orgao_hammond=.3, balafon=.35, kalimba=-.25, vibrafone=.3, percussao_gs=.35)
    for i, (notas, g) in partes.items():
        x = b.tocar(i, notas, bpm, sw)
        if i == 'power_chord': x = np.concatenate([pb.Pedalboard([pb.HighpassFilter(90), pb.Distortion(26), pb.LowpassFilter(4300), pb.PeakFilter(700, 2, .8), pb.Gain(-10)])(np.roll(x[:1], d, 1), SR) for d in (0, 700)])   # duas guitarras abertas
        x = pb.Pedalboard([pb.HighpassFilter(28 if 'baixo' in i or i in ('bateria', 'percussao') else 110), pb.Mix([pb.Gain(0), pb.Pedalboard([pb.HighpassFilter(300), pb.Reverb(.55 if i != 'coral' else .85, .5, 1, 0, 1), pb.Gain(-30 if 'baixo' in i else -13)])])])(x.astype(np.float32), SR)
        x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * .06 * g; p = pan.get(i, 0); m = min(n, x.shape[1]); mix[:, :m] += x[:, :m] * np.array([[1 - max(p, 0)], [1 + min(p, 0)]], np.float32)
    f = int(1.4 * SR); mix[:, -f:] *= np.linspace(1, 0, f) ** 1.5; return mix * (.1 / np.sqrt((mix[:, :-f] ** 2).mean()))

if __name__ == '__main__':
    b = Banda(sys.argv[2] if len(sys.argv) > 2 else '../instrumentos'); tudo, t = [], 0.
    for nome, bpm, sw, partes in estilos(): x = montar(b, nome, bpm, sw, partes); print(f'{int(t) // 60}:{int(t) % 60:02d} {nome}'); tudo.append(x); t += x.shape[1] / SR
    from remix import exportar
    y, l = exportar(np.concatenate(tudo, 1), sys.argv[1].removesuffix('.mp3'), -14); print('LUFS', l)
