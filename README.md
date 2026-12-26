# Remix Forge
Áudio entra, remix sai: WAV, MP3, faixas separadas e MIDI para abrir no FL Studio.

    pip install -r requirements.txt      # precisa também do ffmpeg
    python remix.py musica.mp3 --estilo funk

Estilos: `funk`, `house`, `phonk`, `lofi`, `8bit`, `epico`. Opções: `--bpm 140`, `--semente 2`, `--saida pasta`.
Teste: `python teste.py musica.mp3 funk`

## Orquestra
`orquestra.py` toca uma orquestra gravada de verdade ([VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE), licença CC0): cordas, metais, harpa, flauta e percussão. As amostras não ficam aqui: na primeira vez, o app baixa só os instrumentos que usa.

    from orquestra import Orquestra
    som = Orquestra('../VSCO-2-CE').nota('trompas', 62, 2.0, .8)   # instrumento, nota MIDI, segundos, força

## Banda: instrumentos para qualquer estilo
`instrumentos.py` reúne as 10 bibliotecas gratuitas mais úteis, em ordem de prioridade. Cada uma é baixada só quando um instrumento dela é usado. Precisa de `fluidsynth`, `cmake` e `g++`.

| # | Biblioteca | Nota | Serve para | Licença |
|---|---|---|---|---|
| 1 | [GeneralUser GS](https://github.com/mrbumpy409/GeneralUser-GS) | 88 | base de tudo: 128+ instrumentos, sanfona, cuica, surdo | livre para fazer musica, inclusive comercial |
| 2 | [VCSL](https://github.com/sgossner/VCSL) | 86 | samba, latino, africano, blues, jazz | CC0 |
| 3 | [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums) | 84 | bateria acustica de qualquer estilo | CC0 |
| 4 | [Salamander Grand Piano](https://github.com/sfzinstruments/SalamanderGrandPiano) | 82 | gospel, pop, balada, classico | CC BY 3.0: creditar Alexander Holm |
| 5 | [Sonatina (coral)](https://github.com/peastman/sso) | 78 | gospel, epico, trilha | CC Sampling Plus 1.0 |
| 6 | [Violao classico FreePats](https://github.com/freepats/spanish-classical-guitar) | 77 | MPB, bossa, samba, sertanejo | CC0 |
| 7 | [Emily Guitar](https://github.com/sfzinstruments/karoryfer.emilyguitar) | 74 | rock, metal, pop, funk americano | CC0 |
| 8 | [Black And Blue Basses](https://github.com/sfzinstruments/karoryfer.black-and-blue-basses) | 73 | baixo eletrico de qualquer banda | CC0 |
| 9 | [jRhodes3d](https://github.com/sfzinstruments/jlearman.jRhodes3d) | 70 | lo-fi, R&B, jazz, neo soul | CC0 para quem faz musica |
| 10 | [Matchering](https://github.com/sergree/matchering) | 68 | masterizar imitando uma musica de referencia | GPLv3 |

A nota é um julgamento nosso: cobertura de estilos (40), qualidade do som (30), licença (20) e leveza (10).

    from instrumentos import Banda
    som = Banda('../instrumentos').tocar('sanfona', [(0, 4, 69, 100)], bpm=112)   # passo, duração, nota MIDI, força

`python instrumentos.py --teste` confere se tudo soa e está afinado. `python demo_estilos.py demo.mp3` toca gospel, samba, forró, rock, lo-fi, blues, africano e bossa.

**Créditos ao publicar:** com o piano, cite "Salamander Grand Piano, de Alexander Holm (CC BY 3.0)". Com o coral, cite "Sonatina Symphonic Orchestra, de Mattias Westlund (CC Sampling Plus 1.0)".

## Músicas de exemplo (cada uma precisa dos próprios áudios, que não estão aqui)
- `passaros.py`: beat de rap com 7 pássaros brasileiros.
- `gospel.py`: balada gospel em cima de uma voz a capela, com os pássaros como instrumentos.
- `imponentes.py`: épico com baleia, lobo, cascavel, onça, harpia e a orquestra.
- `beat_bichos.py`: exemplo de beat de rap feito só com sons de animais (grilo, gibão e galinha d'angola). Os recortes são fixos para aqueles três áudios.

Como funciona: separa a voz, lê a melodia e o tom, encaixa o canto na grade, cria harmonia, bateria, baixo e gancho com pedaços da voz, monta intro/verso/subida/drop e mixa.

Limites: precisa de voz ou melodia cantada, compasso 4/4.

Projetos usados: VSCO 2 CE (CC0), Demucs (MIT), librosa (ISC), mido (MIT), pedalboard do Spotify (GPLv3, então distribuir este app exige GPLv3).
