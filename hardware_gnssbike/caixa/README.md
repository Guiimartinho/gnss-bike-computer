# A caixa

A proposta de caixa em volta da placa real, desenhada por programa e medida
de dois jeitos:
- por um dry run de retângulos;
- montada em sólidos de CAD, com cada componente no tamanho real.

**Nada foi impresso.** As decisões, o que cada regra mede e o que ficou para
o dono estão em
[04 · Placa e caixa](../04-pcb-e-caixa.md#a-placa-de-hoje-dentro-da-caixa-do-conceito)
e na [revisão parte por parte](../12-revisao-da-caixa.md). A ordem de
montagem, com a animação e uma imagem por passo, está em
[13 · Montagem da caixa](../13-montagem-da-caixa.md).

> [!IMPORTANT]
> **Pronta para imprimir a primeira prova** desde 2026-10-26. A caixa
> montada em sólidos passa nas 19 regras do `caixa_cad.py`, e os arquivos
> para imprimir saem dele. As regras cobrem três coisas:
> - **a ordem de montagem:** cada peça no caminho até o lugar dela;
> - **as fitas da tela:** dobradas, para qualquer altura em que saiam do
>   vidro;
> - **cada ajuste:** no pior caso da impressão e das peças compradas;
> - **o chicote dos painéis:** cada fio no caminho dele, preso à tampa.
>
> Ficam pendentes, e nenhum impede a prova impressa:
> - o plugue da bateria apoia em dois resistores da placa (o `R606` e o
>   `R114`); a placa já foi fabricada, e a saída é na montagem dela
>   ([13](../13-montagem-da-caixa.md#o-que-ainda-falta));
> - a junta da linha de partição e as membranas dos furos do fundo, que são
>   decisões do dono.
>
> Até 2026-10-26 os STL saíam espelhados, e com defeitos que só a medição em
> sólidos mostrou ([12, parte 11](../12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos)).

![A caixa aberta, com a placa, o display e a célula dentro](../../docs/img/hardware/gnssbike-3d-caixa-aberta.png)

| Arquivo | O que é |
|---|---|
| [`make_caixa.py`](make_caixa.py) | desenha a caixa em volta de `cad/gnssbike.kicad_pcb` (o courtyard, a altura e a face de cada peça, e o GLB da placa): o PDF e as três vistas 3D |
| [`dry_run_caixa.py`](dry_run_caixa.py) | mede a mesma `Caixa` com 13 regras de retângulos: folga sob a tampa e sobre a célula, o teto do display, capas sobre as chaves, janela e vidro, abertura e tampão do USB-C, bossas e pilares, bossas da tampa contra as antenas, janelas do LED e do sensor, furos do buzzer e do barômetro, bolsos, coberturas e fendas de fio dos módulos (com o material sob o bolso, acima do pé do chanfro), o chanfro assentando na parede e a folga da face interna dele, o berço da antena externa; uma regra que não acha o que medir **falha** |
| [`caixa_cad.py`](caixa_cad.py) | a mesma `Caixa` em sólidos de CAD (CadQuery), montada com os corpos reais dos componentes, a tela JDI, a célula, as teclas, os módulos, as espumas, os parafusos, os plugues encaixados e a capa de um cabo USB-C. Mede 15 regras: sólidos fechados, furos nas bossas, folgas exatas de cada par, chanfros, conectores, parafusos, a ordem de montagem (a tela girando na dobra até deitar), a luz, a vedação, a impressão, a mesa, STL estanques, as duas fitas da tela dobradas até os conectores, cada ajuste no pior caso e o chicote dos painéis fio a fio. Só grava os arquivos para imprimir se todas as regras da caixa passarem |
| [`animacao.py`](animacao.py) | a montagem inteira animada, como uma pessoa monta, sobre as peças do `caixa_cad.py` e a placa colorida do GLB: `docs/img/hardware/montagem/montagem.gif` e um quadro do fim de cada passo (`passo-01.png` a `passo-27.png`) |
| [`conceito.py`](conceito.py) | o conceito da caixa arredondada, aprovado pelo dono em 2026-10-27: só o lado de fora, em sólidos de CadQuery, ao lado da caixa de hoje no mesmo ângulo, em `docs/img/hardware/gnssbike-3d-caixa-conceito.png` ([parte 12 da revisão](../12-revisao-da-caixa.md#o-conceito)) |
| [`gnssbike-caixa.pdf`](gnssbike-caixa.pdf) | três páginas: frente com a tampa e o tampão, por dentro com o berço, cortes A-A e B-B, a tecla e o bolso de um módulo, as premissas, o que não bate e as peças |
| `caixa-concha`, `caixa-tampa`, `caixa-faceta` (`.stl` e `.step`) | a concha, a tampa e a faceta, sólidos fechados na posição de imprimir: PETG ou ASA, 0,2 mm; a concha e a faceta com o fundo na mesa, a tampa de cabeça para baixo sobre o topo plano |
| `caixa-tecla-1`, `-2`, `-3` (`.stl` e `.step`) | as três capas das teclas, cada uma com a sua aba |
| `caixa-tampao-usb` (`.stl` e `.step`) | o tampão do USB-C, em TPU 95A |
| `caixa-cobertura-faceta.dxf`, `caixa-cobertura-chanfro.dxf`, `caixa-disco-sensor.dxf` | contornos para cortar em PC ou PET transparente de 0,5: a cobertura da faceta, as tiras dos chanfros (quatro) e o disco do sensor de luz |
| `caixa-membrana-teclas.dxf` | o contorno da membrana, em filme de TPU ou PU de 0,2 a 0,3 |

As vistas 3D ficam em [`docs/img/hardware/`](../../docs/img/hardware/)
(`gnssbike-3d-caixa-aberta.png`, `-frente.png`, `-explodida.png`), e os passos
da montagem em [`docs/img/hardware/montagem/`](../../docs/img/hardware/montagem/).

## Como rodar

Depois da cadeia da placa ([`cad/README.md`](../cad/README.md#verificação)),
porque os três leem a placa colocada e o GLB que o `dry_run_pcb.py` exporta:

```sh
python hardware_gnssbike/caixa/dry_run_caixa.py   # 13 regras de retângulos; código 1 se alguma falhar
python hardware_gnssbike/caixa/make_caixa.py      # o PDF aqui, as vistas em docs/img/hardware/
# a caixa montada em sólidos, num Python com CadQuery 2.x (o .venv-cad do dono): cerca de 3 min,
# código 1 se uma regra da caixa falhar; os arquivos para imprimir aqui
F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/caixa_cad.py
# a montagem animada (VTK, no mesmo venv): cerca de 10 min; --teste faz só alguns quadros em build/anim/
F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/animacao.py
# o conceito da caixa arredondada (mesmo venv): cerca de 6 s
F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/conceito.py
```

Resultado de 2026-10-26:
- **`dry_run_caixa.py`:** 12 regras cumpridas, 0 violadas, 1 não medida. A
  passagem dos fios dos módulos, as juntas, o aperto das capas e os parafusos
  autoatarraxantes só uma prova impressa mede.
- **`caixa_cad.py`:** 19 regras cumpridas, 0 violadas na caixa, 1 violada na
  placa (o plugue do `J102`) e 1 a conferir (as vedações em aberto). A CC16
  confere em voxels de 0,2 mm que a caixa fechada não deixa o ar de fora
  chegar ao miolo.
- **`animacao.py`:** 27 passos, 57 s, com o chicote dos painéis e a tampa
  ligada a ele; o GIF tem 572 quadros a 10 por segundo, 720 × 405, 9,4 MB.

## O que a caixa é

| Item | Valor |
|---|---|
| Caixa | **68 × 106 × 18,2 mm**, raio 7, paredes 2, fundo e tampa 1,5; chanfro de 45° e 9,5 mm. A largura veio de 64 para 68 em 2026-10-26: medida em sólidos, o canto de baixo de cada bolso de módulo do chanfro ficava 1,38 mm abaixo do pé do chanfro. Hoje o módulo fica 1,3 mm acima do meio da rampa, com 0,5 mm de material sob o bolso, 0,5 atrás dele e 1,12 mm de cola acima dele ([12, parte 11](../12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos)) |
| Placa | 34 × 95, **0,7 mm à esquerda do meio** (desde 2026-10-26, para as fitas da tela), a 0,5 mm da parede de baixo; duas bossas M2 (furo de 1,7) e quatro pilares; dois M2 × 6 |
| Pilha | célula colada no fundo entre nervuras (z 1,8 a 8,8); 1,2 mm de peças do verso; placa em z 10,5 a 11,3; 3,0 mm sob o display, com quatro espumas nos cantos; display em z 14,3 a 16,5, colado sob a tampa em volta da janela |
| Célula | LiPo 705050 do AliExpress (7 × 50 × 50, 2500 mAh), com o PCM dobrado na ponta (até 54 mm), entre três nervuras a 0,6 mm por lado; cabe uma de até 51 × 56,5 com o PCM dobrado e 7,4 de espessura; a ponta do PCM e do cabo fica livre, do lado do `J102` |
| Tela | a **JDI LPM027M128C** que o dono comprou (a placa aceita também a Sharp, mas a tampa é só da JDI desde 2026-10-26): 62,5 × 42,2 × 2,2, 0,7 mm à direita do lugar que a placa dá a ela, presa por abas de 1,7 mm sob a tampa a 0,35 do vidro e pela face do chanfro direito. A janela fica centrada na área ativa. A tela liga na placa em pé e deita sobre quatro espumas antes de a tampa fechar ([13](../13-montagem-da-caixa.md)) |
| Teclas | três capas de 5 em furos de 5,6, exatamente sobre as chaves da placa (passo 13,4), sob membrana de TPU **natural, translúcida**: as janelas do LED RGB (`D601`) e dos LEDs de carga (`D103`, `D104`) ficam no rebaixo da membrana. Cada tecla apoia no êmbolo e para 0,4 mm abaixo da membrana: a pilha impressa varia ± 0,24, e o curso da chave é de 0,2 ± 0,1 mm |
| Painéis | dois módulos de 23 × 8 na faceta, uma peça à parte colada na tampa abaixo das teclas, e dois em cada chanfro, sob coberturas de PC ou PET de 0,5 mm coladas; bolsos de 23,8 × 8,6 × 2,35 mm; fendas de solda sob os terminais. A vedação passo a passo está em [13](../13-montagem-da-caixa.md#fixar-e-vedar-os-painéis) |
| Sensor de luz | janela de 3,0 mm vedada por um disco transparente num rebaixo de 5,0 × 0,6, fora da membrana e da faceta; vê o céu num cone de ±13° |
| USB-C | abertura de 13 × 7 mm na parede de baixo, do tamanho da capa de um cabo, para o plugue entrar até o fim; fechada por um tampão de TPU com aba e puxador, 0,25 mm de aperto por lado |
| Antena GNSS externa | berço com duas nervuras e lábio contra a parede de cima, para uma patch de 12 × 12 × 4 em pé (opção) |
| Tampa | plana em cima e sem furo de parafuso desde 2026-10-27: os quatro M2 × 8 entram por baixo, pelos cantos do fundo (rebaixo de 5 × 1,8 para a cabeça, furo de 2,4), e mordem 7,0 mm em bossas que descem da tampa, de furo cego; a bossa para 0,3 acima do fundo, e o aperto vai para a linha de partição. Uma tampa de 1,6 mm fecha cada ponta dos chanfros |
| Suporte da bicicleta | o encaixe Garmin de 1/4 de volta faz parte da caixa, no fundo, sem adaptador (decisão do dono, 2026-10-27); **ainda não desenhado**: a análise, com a altura e o formato, está na [parte 12 da revisão](../12-revisao-da-caixa.md#12--altura-formato-e-o-encaixe-garmin) |
