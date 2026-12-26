# Remix Forge: guia para o Claude
O usuário manda um áudio e quer o remix pronto. Rode o app, não reescreva do zero.

1. Instale: `pip install --break-system-packages torch --index-url https://download.pytorch.org/whl/cpu` e depois `pip install --break-system-packages -r requirements.txt`. Precisa de ffmpeg.
2. Rode `python remix.py audio.mp3 --estilo ESTILO --saida pasta`. Se ele não disser o estilo, escolha pelo clima da música: canto livre e emotivo pede `epico`.
3. Confira com `python teste.py audio.mp3 ESTILO` e meça o volume de cada faixa: voz e melodia não podem sumir atrás de grave ou coral.
4. Entregue o MP3 e um zip com as faixas em FLAC + `notas.mid` + `LEIA.txt` (BPM e tom) para o FL Studio.

- Sons soltos (animais, objetos): use `beat_bichos.py` como modelo. Meça tempo e altura de cada som, recorte, nivele a nota e afine no tom.
- Estilo novo: entra em `ESTILOS`; se a estrutura for muito diferente, faça uma função como `montar_epico`.
- Pedalboard `stretch_factor` em lista deriva ~0,6 ms/s: por isso a voz é processada em blocos.
- Nunca suba áudio para o repositório (direitos de terceiros).
- Som orquestral: `orquestra.py` toca a VSCO 2 CE (CC0), de https://github.com/sgossner/VSCO-2-CE. `Orquestra('../VSCO-2-CE').nota('trompas', 62, 2.0, .8)` baixa sozinha os instrumentos na primeira vez. Prefira isso a cordas e metais sintetizados. Modelo de uso: `imponentes.py`.
- Voz com letra: a voz deve ficar uns 8 dB acima do resto na faixa de 300 a 4000 Hz, senão a letra some (ver `gospel.py`).
- Instrumentos reais para qualquer estilo: `instrumentos.py`. Antes: `apt-get install -y fluidsynth`. `Banda('../instrumentos').tocar(nome, notas, bpm)` baixa sozinha a biblioteca. `python instrumentos.py` mostra a hierarquia; as levadas de `demo_estilos.py` servem de modelo.
- Prefira nesta ordem: gravado específico (orquestra.py ou bibliotecas 2 a 9) > GeneralUser GS > sintetizado. Exceção: funk, trap, house, phonk e 8bit usam os sintetizadores de `remix.py`.
- Ainda sem gravação livre boa: cavaquinho, viola caipira, pandeiro e surdo de verdade. Sanfona só na versão GS. Se ele mandar esses sons, vire instrumento.
- `instrumentos.masterizar(musica, referencia, saida)` imita o som de uma música que ele indicar.
