# Remix Forge
Áudio entra, remix sai: WAV, MP3, faixas separadas e MIDI para abrir no FL Studio.

    pip install -r requirements.txt      # precisa também do ffmpeg
    python remix.py musica.mp3 --estilo funk

Estilos: `funk`, `house`, `phonk`, `lofi`, `8bit`, `epico`. Opções: `--bpm 140`, `--semente 2`, `--saida pasta`.
Teste: `python teste.py musica.mp3 funk`

## Orquestra
`orquestra.py` toca uma orquestra gravada de verdade (VSCO 2 Community Edition, licença CC0): cordas, metais, harpa, flauta e percussão. As amostras não ficam aqui: na primeira vez, o app baixa só os instrumentos que usa.

    from orquestra import Orquestra
    som = Orquestra('../VSCO-2-CE').nota('trompas', 62, 2.0, .8)   # instrumento, nota MIDI, segundos, força

## Músicas de exemplo (cada uma precisa dos próprios áudios, que não estão aqui)
- `passaros.py`: beat de rap com 7 pássaros brasileiros.
- `gospel.py`: balada gospel em cima de uma voz a capela, com os pássaros como instrumentos.
- `imponentes.py`: épico com baleia, lobo, cascavel, onça, harpia e a orquestra.
- `beat_bichos.py`: exemplo de beat de rap feito só com sons de animais (grilo, gibão e galinha d'angola). Os recortes são fixos para aqueles três áudios.

Como funciona: separa a voz, lê a melodia e o tom, encaixa o canto na grade, cria harmonia, bateria, baixo e gancho com pedaços da voz, monta intro/verso/subida/drop e mixa.

Limites: precisa de voz ou melodia cantada, compasso 4/4.

Projetos usados: VSCO 2 CE (CC0), Demucs (MIT), librosa (ISC), mido (MIT), pedalboard do Spotify (GPLv3, então distribuir este app exige GPLv3).
