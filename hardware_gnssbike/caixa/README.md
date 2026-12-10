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
> **Não imprima a caixa ainda.** Desde 2026-12-09 o gerador desenha a caixa
> arredondada do [conceito aprovado](../12-revisao-da-caixa.md#o-conceito)
> (68 × 106 × 17,15 mm), que passa nas 19 regras do `caixa_cad.py`. No
> mesmo dia o dono decidiu as
> [11 mudanças do lado de fora](../12-revisao-da-caixa.md#as-decisões-dos-11-itens):
> lente sobre o lábio, teclado de TPU impresso, só os dois painéis da
> faceta, junta macho e fêmea e o encaixe Garmin. Nenhuma está no gerador
> ainda. O primeiro pedido é só de peças de prova.
>
> Ficam pendentes:
> - o plugue da bateria apoia em dois resistores da placa (o `R606` e o
>   `R114`); a placa já foi fabricada, e a saída é na montagem dela
>   ([13](../13-montagem-da-caixa.md#o-que-ainda-falta));
> - a junta da linha de partição, as membranas dos furos do fundo e a
>   vedação dos parafusos do fundo, que as 11 decisões resolvem;
> - a animação, as imagens da montagem e os outros documentos ainda mostram
>   a caixa de 2026-10-26 (68 × 106 × 18,2), até o redesenho fechar.

![A caixa aberta, com a placa, o display e a célula dentro](../../docs/img/hardware/gnssbike-3d-caixa-aberta.png)

| Arquivo | O que é |
|---|---|
| [`make_caixa.py`](make_caixa.py) | desenha a caixa em volta de `cad/gnssbike.kicad_pcb` (o courtyard, a altura e a face de cada peça, e o GLB da placa): o PDF e as três vistas 3D |
| [`dry_run_caixa.py`](dry_run_caixa.py) | mede a mesma `Caixa` com 13 regras de retângulos: folga sob a tampa e sobre a célula, o teto do display, capas sobre as chaves, janela e vidro, abertura e tampão do USB-C, bossas e pilares, bossas da tampa contra as antenas, janelas do LED e do sensor, furos do buzzer e do barômetro, bolsos, coberturas e fendas de fio dos módulos (com o material sob o bolso, acima do pé do chanfro), o chanfro assentando na parede e a folga da face interna dele, o berço da antena externa; uma regra que não acha o que medir **falha** |
| [`caixa_cad.py`](caixa_cad.py) | a mesma `Caixa` em sólidos de CAD (CadQuery), montada com os corpos reais dos componentes, a tela JDI, a célula, as teclas, os módulos, as espumas, os parafusos, os plugues encaixados e a capa de um cabo USB-C. Mede 15 regras: sólidos fechados, furos nas bossas, folgas exatas de cada par, chanfros, conectores, parafusos, a ordem de montagem (a tela girando na dobra até deitar), a luz, a vedação, a impressão, a mesa, STL estanques, as duas fitas da tela dobradas até os conectores, cada ajuste no pior caso e o chicote dos painéis fio a fio. Só grava os arquivos para imprimir se todas as regras da caixa passarem |
| [`animacao.py`](animacao.py) | a montagem inteira animada, como uma pessoa monta, sobre as peças do `caixa_cad.py` e a placa colorida do GLB: `docs/img/hardware/montagem/montagem.gif` e um quadro do fim de cada passo (`passo-01.png` a `passo-27.png`) |
@@DEL@@ o conceito da caixa arredondada, aprovado pelo dono em 2026-10-27: só o lado de fora, em sólidos de CadQuery, ao lado da caixa de hoje no mesmo ângulo, em `docs/img/hardware/gnssbike-3d-caixa-conceito.png` ([parte 12 da revisão](../12-revisao-da-caixa.md#o-conceito)) |
| [`cupons.py`](cupons.py) | as peças de prova do primeiro pedido (2026-12-09): os 12 machos do encaixe Garmin, a caixinha da junta com o anel de espuma, e o teclado de TPU com a tampa, o quadro e os pinos. Confere cada peça de volta no sólido e grava os STL e o DXF em [`cupons/`](cupons/) e a vista em `docs/img/hardware/gnssbike-3d-cupons.png`. Os testes estão em [12, o primeiro pedido](../12-revisao-da-caixa.md#o-primeiro-pedido-as-peças-de-prova) |
| [`gnssbike-caixa.pdf`](gnssbike-caixa.pdf) | três páginas: frente com a tampa e o tampão, por dentro com o berço, cortes A-A e B-B, a tecla e o bolso de um módulo, as premissas, o que não bate e as peças |
| `caixa-concha`, `caixa-tampa` (`.stl` e `.step`) | a concha e a tampa, com a faceta, sólidos fechados para imprimir em nylon MJF ou SLS |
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
# a caixa montada em sólidos, num Python com CadQuery 2.x (o .venv-cad do dono): cerca de 10 min,
# código 1 se uma regra da caixa falhar; os arquivos para imprimir aqui
F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/caixa_cad.py
# as peças de prova (mesmo venv): cerca de 2 min, código 1 se uma conferência falhar
F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/cupons.py
# a montagem animada (VTK, no mesmo venv): cerca de 10 min; --teste faz só alguns quadros em build/anim/
F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/animacao.py
```

Resultado de 2026-12-09, com a caixa arredondada:
- **`dry_run_caixa.py`:** 12 regras cumpridas, 0 violadas, 1 não medida. A
  passagem dos fios dos módulos, as juntas, o aperto das capas e os parafusos
  autoatarraxantes só uma prova impressa mede.
- **`caixa_cad.py`:** 19 regras cumpridas, 0 violadas na caixa, 1 violada na
  placa (o plugue do `J102`) e 2 a conferir: as vedações em aberto e as
  chapas finas, que dependem das regras do serviço. A CC16 confere em voxels
  de 0,2 mm que a caixa fechada não deixa o ar de fora chegar ao miolo.
  Levou 590 s.
- **`animacao.py`** (de 2026-10-26, da caixa de antes): 27 passos, 57 s, com o chicote dos painéis e a tampa
  ligada a ele; o GIF tem 572 quadros a 10 por segundo, 720 × 405, 9,4 MB.

## O que a caixa é

| Item | Valor |
|---|---|
| Caixa | **68 × 106 × 17,15 mm**, a faceta até 18,05; cantos de raio 10, paredes de 2 (1,6 nas pontas), fundo de 1,5, e a tampa de 0,8, que é o lábio sobre o vidro. O chanfro dá a volta no topo, regrado de um pé nivelado em z 7,15 até a face: 10 mm a 45° nos lados dos módulos, 5,5 ao lado da faceta e 1,2 nas pontas. Os raios são de 1,0 na aresta de cima, 1,2 no pé do chanfro e 2,0 no fundo. A concha é uma bandeja até o plano de partição, em z 5,65, e a tampa é uma capa funda até ele ([12, o conceito](../12-revisao-da-caixa.md#o-conceito)) |
| Placa | 34 × 95, **0,7 mm à esquerda do meio** (desde 2026-10-26, para as fitas da tela), a 0,5 mm da parede de baixo; duas bossas M2 (furo de 1,7) e quatro pilares; dois M2 × 6 |
| Pilha | célula no fundo, sobre fita de 0,15, entre nervuras (z 1,65 a 8,65; até 9,05 na mais grossa); 1,1 mm sobre a mais grossa até o verso da placa; placa em z 10,15 a 10,95; 3,0 mm sob o display, com quatro espumas nos cantos; display em z 13,95 a 16,15, colado sob a tampa em volta da janela com fita de 0,2 |
| Célula | LiPo 705050 do AliExpress (7 × 50 × 50, 2500 mAh), com o PCM dobrado na ponta (até 54 mm), entre três nervuras a 0,6 mm por lado; cabe uma de até 51 × 56,5 com o PCM dobrado e 7,4 de espessura; a ponta do PCM e do cabo fica livre, do lado do `J102` |
| Tela | a **JDI LPM027M128C** que o dono comprou (a placa aceita também a Sharp, mas a tampa é só da JDI desde 2026-10-26): 62,5 × 42,2 × 2,2, 0,7 mm à direita do lugar que a placa dá a ela, presa por abas de 1,7 mm sob a tampa a 0,35 do vidro e pela face do chanfro direito. A janela fica centrada na área ativa. A tela liga na placa em pé e deita sobre quatro espumas antes de a tampa fechar ([13](../13-montagem-da-caixa.md)) |
| Teclas | três capas de 5 em furos de 5,6, exatamente sobre as chaves da placa (passo 13,4), sob membrana de TPU **natural, translúcida**: as janelas do LED RGB (`D601`) e dos LEDs de carga (`D103`, `D104`) ficam no rebaixo da membrana. Cada tecla apoia no êmbolo e para 0,4 mm abaixo da membrana: a pilha impressa varia ± 0,24, e o curso da chave é de 0,2 ± 0,1 mm |
| Painéis | dois módulos de 23 × 8 na faceta, um platô de 0,9 mm da própria tampa abaixo das teclas, e dois em cada chanfro, todos sob coberturas de PC ou PET de 0,5 mm coladas; bolsos de 23,8 × 8,6 × 2,35 mm; fendas de solda sob os terminais. A vedação passo a passo está em [13](../13-montagem-da-caixa.md#fixar-e-vedar-os-painéis) |
| Sensor de luz | janela de 3,0 mm vedada por um disco transparente num rebaixo de 5,0 × 0,6, fora da membrana e da faceta; vê o céu num cone de ±13° |
| USB-C | abertura de 13 × 7 mm na ponta de baixo, do tamanho da capa de um cabo, para o plugue entrar até o fim. A ponta inclina 1,2 mm em 10, e um tampão de TPU rente à face a fecha, com 0,25 mm de aperto por lado e uma covinha para a unha embaixo |
| Antena GNSS externa | berço com duas nervuras e lábio contra a parede de cima, para uma patch de 12 × 12 × 4 em pé (opção) |
| Tampa | uma capa funda até o plano de partição, plana em cima e sem furo de parafuso: os quatro M2 × 8 entram por baixo, pelos cantos do fundo (rebaixo de 5 × 1,8 para a cabeça, furo de 2,4), e mordem 7,0 mm em bossas de furo cego que descem da tampa, a 6,5 mm das bordas |
| Suporte da bicicleta | o encaixe Garmin de 1/4 de volta faz parte da caixa, no fundo, sem adaptador (decisão do dono, 2026-10-27); **ainda não desenhado**: as medidas saem dos cupons provados no suporte do dono ([12, parte 13](../12-revisao-da-caixa.md#13--o-lado-de-fora-em-11-itens)) |
