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
> **Não imprima a caixa ainda.** Desde 2026-12-10 o gerador desenha a caixa
> com as [11 decisões do lado de fora](../12-revisao-da-caixa.md#as-decisões-dos-11-itens),
> em **60,2 × 111 × 18 mm**: lente sobre o lábio, teclado de TPU impresso
> com quadro e pinos, só os dois painéis da faceta, junta macho e fêmea com
> espuma, respiros de ePTFE, tampão de TPU com alça e o macho Garmin no
> fundo. Ela passa nas regras da caixa do `caixa_cad.py`
> ([o redesenho](../12-revisao-da-caixa.md#o-redesenho-no-gerador-2026-12-10)).
> O primeiro pedido é só de peças de prova.
>
> Ficam pendentes:
> - o plugue da bateria apoia em dois resistores da placa (o `R606` e o
>   `R114`); a placa já foi fabricada, e a saída é na montagem dela
>   ([13](../13-montagem-da-caixa.md#o-que-ainda-falta));
> - o que só a peça impressa diz: o aperto da espuma e do friso, o toque das
>   membranas, o encaixe Garmin e os cabos USB-C do dono, cuja capa precisa
>   entrar 3,3 mm na abertura até a boca do `J101`.

| | | |
|---|---|---|
| ![A caixa de 2026-12-10 vista de frente: a lente sobre a tela, as três teclas com as janelas dos LEDs entre elas, a janela do sensor de luz e a faceta com os dois módulos solares](../../docs/img/hardware/gnssbike-3d-caixa-frente.png) | ![A caixa aberta, sem a tampa: na concha, a tela deitada sobre a placa, as três teclas, o módulo de rádio e o USB-C com o tampão](../../docs/img/hardware/gnssbike-3d-caixa-aberta.png) | ![A caixa em vista explodida: a tampa, com a lente, as teclas e a faceta, erguida sobre a concha com a placa e o tampão do USB-C](../../docs/img/hardware/gnssbike-3d-caixa-explodida.png) |
| *De frente* | *Aberta, sem a tampa* | *Explodida* |

![A montagem da caixa animada, em 31 passos: na bancada, a tampa recebe os dois módulos solares, a lente, o teclado e o chicote; na concha entram a célula, a placa e a tela; a tampa vira por cima e os parafusos fecham a caixa](../../docs/img/hardware/montagem/montagem.gif)

| Arquivo | O que é |
|---|---|
| [`make_caixa.py`](make_caixa.py) | desenha a caixa em volta de `cad/gnssbike.kicad_pcb` (o courtyard, a altura e a face de cada peça, e o GLB da placa): o PDF e as três vistas 3D |
| [`dry_run_caixa.py`](dry_run_caixa.py) | mede a mesma `Caixa` com 13 regras de retângulos: folga sob a tampa, o quadro do teclado e o fundo da faceta, sobre a célula e sob o display; capas, furos e pinos das teclas; janela e vidro; abertura, tampão e a profundidade que a capa de um cabo entra no USB-C; bossas e pilares; bossas da tampa contra as antenas; janelas translúcidas dos LEDs e do sensor; furos do buzzer e do barômetro; bolsos, cobertura e fendas de fio dos módulos; a tampa como capa funda; o berço da antena |
| [`caixa_cad.py`](caixa_cad.py) | a mesma `Caixa` em sólidos de CAD (CadQuery), montada com os corpos reais dos componentes, a tela JDI, a célula, a lente, o teclado com o quadro e os pinos, os módulos, a espuma da junta, os ePTFE, as espumas, os parafusos, os plugues encaixados e a capa de um cabo USB-C. Mede 16 regras: sólidos fechados, furos nas bossas, folgas exatas de cada par, a lente e o rebaixo, conectores, parafusos, a ordem de montagem (a tela girando na dobra até deitar, a tampa descendo com a língua da junta), a luz pelos tubos do quadro, a vedação, a impressão, a mesa, STL estanques, as duas fitas da tela dobradas até os conectores, cada ajuste no pior caso do MJF, o chicote dos painéis fio a fio e a caixa fechada estanque em voxels. Só grava os arquivos para imprimir se todas as regras da caixa passarem |
| [`animacao.py`](animacao.py) | a montagem inteira animada, como uma pessoa monta, sobre as peças do `caixa_cad.py` e a placa colorida do GLB: `docs/img/hardware/montagem/montagem.gif` e um quadro do fim de cada passo (`passo-01.png` a `passo-31.png`), na ordem que a regra CC7 confere |
| [`vitrine.py`](vitrine.py) | o aparelho montado, de frente, no estúdio do VTK (materiais PBR, luz de ambiente e oclusão), com as 44 telas de [`docs/telas`](../../docs/telas/README.md) na área ativa da JDI, nas cores de uma MIP à luz do dia, e a tecla de cada passo afundando: `docs/img/vitrine/vitrine.gif`, o GIF do topo do README |
| [`comparativo.py`](comparativo.py) | o mesmo aparelho em escala ao lado de 11 ciclocomputadores comerciais, como volumes nas medidas publicadas: `docs/img/vitrine/comparativo.png`, e com `--tabela` a tabela do README, das mesmas fichas, com a fonte de cada uma |
| [`cupons.py`](cupons.py) | as peças de prova do primeiro pedido (2026-12-09): os 12 machos do encaixe Garmin, a caixinha da junta com o anel de espuma, e o teclado de TPU com a tampa, o quadro e os pinos. Desde 2026-12-10 a junta é a da caixa, com o mesmo caminho (`caixa_cad.caminho_junta`) e a torre vedada. Confere cada peça de volta no sólido e grava os STL e o DXF em [`cupons/`](cupons/) e a vista em `docs/img/hardware/gnssbike-3d-cupons.png`. Os testes estão em [12, o primeiro pedido](../12-revisao-da-caixa.md#o-primeiro-pedido-as-peças-de-prova) |
| [`gnssbike-caixa.pdf`](gnssbike-caixa.pdf) | três páginas: frente com a lente, o teclado e o tampão; por dentro com a junta, as torres e o berço; os cortes A-A e B-B com a junta; a tecla da chave à capa e o bolso de um módulo; as premissas, o que não bate e as peças |
| `caixa-concha`, `caixa-tampa` (`.stl` e `.step`) | a concha, com o canal da junta, as torres e o macho Garmin, e a tampa, com a língua, a faceta e o rebaixo da lente: sólidos fechados para imprimir em PA11 por MJF |
| `caixa-quadro-teclado`, `caixa-pinos-teclado` (`.stl` e `.step`) | o quadro que prensa o teclado contra a tampa, com os tubos de luz, e os três pinos das teclas, em PA11 |
| `caixa-teclado`, `caixa-teclado-janelas` (`.stl` e `.step`) | o teclado de TPU preto e as quatro janelas de TPU translúcido, no mesmo referencial, para uma impressão de duas cores |
| `caixa-tampao-usb` (`.stl` e `.step`) | o tampão do USB-C, em TPU, com os anéis e a alça |
| `caixa-cobertura-faceta.dxf`, `caixa-lente.dxf` | contornos para cortar: a cobertura dos painéis, em PC ou PET de 0,6, e a lente de vidro de 0,7, com a janela clara e a borda preta |
| `caixa-junta-espuma.dxf`, `caixa-eptfe-buzzer.dxf`, `caixa-eptfe-barometro.dxf` | o anel da junta, em espuma de silicone de células fechadas de 3,2, e os dois adesivos de ePTFE dos respiros |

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
# a vitrine (mesmo venv): --teste faz 4 quadros em build/vitrine/, --reusar pula a construção da
# caixa (build/vitrine/malhas.npz) e --so-gif só regrava o GIF dos quadros guardados
F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/vitrine.py
# o comparativo, depois da vitrine (usa as malhas dela); --tabela escreve a tabela do README
F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/comparativo.py
```

Resultado de 2026-12-10, com as 11 decisões:
- **`dry_run_caixa.py`:** 12 regras cumpridas, 0 violadas, 1 não medida: o
  que só os cupons e uma prova impressa dizem.
- **`caixa_cad.py`:** 19 regras cumpridas, 0 violadas na caixa, 1 violada
  na placa (o plugue do `J102`) e 4 a conferir: o aperto da espuma e do
  friso nos cupons, os ajustes que só fecham com todas as peças no pior
  lado, o comprimento do pino e as chapas finas, que dependem das regras do
  serviço. A CC16 confere em voxels de 0,2 mm que a caixa fechada não deixa
  o ar de fora chegar ao miolo. Levou 250 s.
- **`cupons.py`:** 19 peças, nenhuma falha; o aperto da espuma fica entre
  11 e 49 % com a tolerância do MJF em z.
- **`animacao.py`:** 31 passos, 59,6 s, com o teclado montado na tampa, o
  chicote dos painéis e a tampa ligada a ele; o GIF tem 596 quadros a 10 por
  segundo, que o Pillow grava como 516 ao juntar os repetidos, 672 × 378,
  9,8 MB.
- **`vitrine.py`:** as 44 telas em 69 quadros (25 deles com a tecla
  afundada), 105 s, 640 × 1120, 1,8 MB: cada quadro grava só o que mudou e
  deixa o resto transparente, e o programa relê o GIF e confere cada quadro.
  A direção de cada canto do estúdio foi medida com uma mancha de luz por
  vez, e o brilho da lente é desenhado sobre a máscara do vidro, porque a
  câmera de frente vê quase uma só direção do estúdio nele.
- **`comparativo.py`:** 3 filas, 1240 × 2009, 464 kB, na escala de 3 pixels
  por milímetro, com a régua de 50 mm em cada fila.

## O que a caixa é

| Item | Valor |
|---|---|
| Caixa | **60,2 × 111 × 18 mm**, com a área ativa da tela no meio (a opção C do dono); cantos de raio 10 (8 na ponta do USB-C), paredes de 2 (1,6 nas pontas da tampa), fundo de 1,5. Um chanfro dá a volta no topo, regrado de um pé nivelado em z 13 até a face: 5 mm nos lados, 2,5 ao lado da faceta e 1,2 nas pontas; raios de 1 na aresta de cima, 1,2 no pé do chanfro e 2 no fundo |
| Placa | 34 × 95, 3,07 mm à esquerda do meio, a 1,76 mm da parede da ponta do USB-C, para a língua da junta passar 0,3 mm do `J101`; duas bossas M2 (furo de 1,7) e quatro pilares; dois M2 × 6 |
| Pilha | célula no fundo, sobre fita de 0,15 (z 1,65 a 8,65); 1,1 mm sobre a mais grossa até o verso da placa; placa em z 10,15 a 10,95; 3,0 mm sob o display, com quatro espumas nos cantos; display em z 13,95 a 16,15, colado sob a tampa em volta da janela; a tampa de z 16,35 até a face, em 18 |
| Célula | LiPo 705050 (7 × 50 × 50), com o PCM dobrado na ponta (até 54 mm), entre as paredes da concha a 0,6 mm por lado e contra uma nervura na ponta de cima; cabe uma de até 7,4 de espessura |
| Tela | a **JDI LPM027M128C** que o dono comprou: 62,5 × 42,2 × 2,2, presa por abas de 1,7 mm sob a tampa a 0,35 do vidro. A janela tem 36,28 × 59,8, a área visível, e fica no centro da largura da caixa |
| Lente | vidro de 0,7 com borda preta, sobre fita de 0,15 num rebaixo de 0,85 da face, rente a ela; a borda preta passa 1,4 mm além da janela, e o lábio sob a lente fica com 0,8 |
| Teclado | manta de TPU preto de 1,0 em L, com três capas de 4,6 × 3,5 que saem 1,0 da face, 0,5 além das chaves (passo 13,4), e membranas de 0,6, 0,8 e 1,0 para o dono escolher; janelas de TPU translúcido sobre o `D103`, o `D104`, o `D601` e o `U505`, a do sensor de luz com 3 mm. Um quadro de PA11 com dois M2 × 5 prensa a manta contra a tampa pelo friso e tem um tubo de luz sob cada janela; um pino de 2,0 solto no quadro vai da chave à manta |
| Painéis | dois módulos de 23 × 8 na faceta, abaixo das teclas, sob uma cobertura de PC ou PET de 0,6 colada; bolsos de 23,8 × 8,6 × 2,35 mm; fendas de solda sob os terminais; o chicote dos dois até o `J103` |
| Junta | a concha é uma bandeja até o plano de partição em z 5,65; um anel de espuma de silicone de células fechadas de 3,2 × 2,0, num canal de 2,2 × 3,5, apertado 30 % pela língua da tampa até o batente (de 11 a 49 % no pior caso do MJF) |
| Tampa | uma capa funda até o plano de partição, sem furo de parafuso em cima: os quatro M2 × 8 entram por baixo, pelo fundo (rebaixo de 5 × 1,8 para a cabeça), em bossas de furo cego que descem da tampa por torres da concha. Três torres ficam fora da junta; a do canto esquerdo do USB-C fica dentro dela, e o parafuso dela é de vedação, com anel sob a cabeça |
| USB-C | abertura de 13 × 7 mm na ponta, do tamanho da capa de um cabo, que entra 3,3 mm até a boca do `J101`; tampão de TPU rente à face, com dois anéis de 0,3 × 0,5 e a alça presa em T numa fenda do fundo |
| Respiros | os furos do buzzer e do barômetro no fundo, cada um sob um adesivo de ePTFE num rebaixo de 0,4 por dentro |
| Antena GNSS externa | berço com duas nervuras e lábio contra a parede de cima, para uma patch de 12 × 12 × 4 em pé (opção) |
| Suporte da bicicleta | o macho Garmin de 1/4 de volta no meio do fundo, com as medidas do meio dos cupons (pontas de 28,3, abas de 1,5) até o dono escolher o dele no suporte ([12, parte 13](../12-revisao-da-caixa.md#13--o-lado-de-fora-em-11-itens)) |
