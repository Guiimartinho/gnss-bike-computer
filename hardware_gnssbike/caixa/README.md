# A caixa

A proposta de caixa em volta da placa real, desenhada por programa e medida
de dois jeitos:
- por um dry run de retângulos;
- montada em sólidos de CAD, com cada componente no tamanho real.

**Nada foi impresso.** As decisões, o que cada regra mede e o que ficou para
o dono estão em
[04 · Placa e caixa](../04-pcb-e-caixa.md#a-placa-de-hoje-dentro-da-caixa-do-conceito)
e na [revisão parte por parte](../12-revisao-da-caixa.md). A ordem de
montagem, com uma imagem por passo, está em
[13 · Montagem da caixa](../13-montagem-da-caixa.md).

> [!IMPORTANT]
> **Pronta para imprimir a primeira prova** desde 2026-10-26. A caixa
> montada em sólidos passa nas 15 regras do `caixa_cad.py`, e os arquivos
> para imprimir saem dele. Ficam pendentes, e nenhum impede a prova impressa:
> - o plugue da bateria apoia em dois resistores da placa (o `R606` e o
>   `R114`): é para corrigir na placa, antes de fabricá-la;
> - a dobra das fitas da tela, que só se confere com a tela na mão;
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
| [`caixa_cad.py`](caixa_cad.py) | a mesma `Caixa` em sólidos de CAD (CadQuery), montada com os corpos reais dos componentes, a tela, a célula, as teclas, os módulos, os parafusos, os plugues encaixados e a capa de um cabo USB-C. Mede 13 regras: sólidos fechados, furos nas bossas, folgas exatas de cada par, chanfros, conectores, parafusos, a ordem de montagem, a luz, a vedação, a impressão, a mesa, STL estanques e as duas fitas da tela dobradas até os conectores. Só grava os arquivos para imprimir se todas as regras da caixa passarem. Com `--imagens`, a montagem passo a passo |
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
# a caixa montada em sólidos, num Python com CadQuery 2.x (o .venv-cad do dono): cerca de 45 s,
# código 1 se uma regra da caixa falhar; os arquivos para imprimir aqui; --imagens, cerca de 1 min
F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/caixa_cad.py --imagens
```

Resultado de 2026-10-26:
- **`dry_run_caixa.py`:** 12 regras cumpridas, 0 violadas, 1 não medida. A
  passagem dos fios dos módulos, as juntas, o aperto das capas e os parafusos
  autoatarraxantes só uma prova impressa mede.
- **`caixa_cad.py`:** 15 regras cumpridas, 0 violadas na caixa, 1 violada na
  placa (o plugue do `J102`) e 2 a conferir (as fitas da tela e as vedações
  em aberto).

## O que a caixa é

| Item | Valor |
|---|---|
| Caixa | **68 × 106 × 18,2 mm**, raio 7, paredes 2, fundo e tampa 1,5; chanfro de 45° e 9,5 mm. A largura veio de 64 para 68 em 2026-10-26: medida em sólidos, o canto de baixo de cada bolso de módulo do chanfro ficava 1,38 mm abaixo do pé do chanfro. Hoje o módulo fica 1,3 mm acima do meio da rampa, com 0,5 mm de material sob o bolso, 0,5 atrás dele e 1,12 mm de cola acima dele ([12, parte 11](../12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos)) |
| Placa | 34 × 95, centrada, a 0,5 mm da parede de baixo; duas bossas M2 e quatro pilares; dois M2 × 6 |
| Pilha | célula colada no fundo entre nervuras (z 1,8 a 8,8); 1,2 mm de peças do verso; placa em z 10,5 a 11,3; 3,0 mm sob o display; display em z 14,3 a 16,5, colado sob a tampa em volta da janela |
| Célula | LiPo 705050 do AliExpress (7 × 50 × 50, 2500 mAh), com o PCM dobrado na ponta (até 54 mm), entre três nervuras; a ponta do PCM e do cabo fica livre, do lado do `J102` |
| Telas | a JDI LPM027M128C **ou** a Sharp LS027B7DH01A, nua ou como o módulo Azumo 11103-06, no mesmo `J401` da placa ([11](../11-revisao-do-esquematico.md)). As áreas ativas coincidem, e a janela fica centrada nelas, 1,67 mm à direita do meio da placa; o bolso é a união dos contornos, 43,02 × 64,57 mm |
| Teclas | três capas de 5 em furos de 5,6, exatamente sobre as chaves da placa (passo 13,4), sob membrana de TPU **natural, translúcida**: as janelas do LED RGB (`D601`) e dos LEDs de carga (`D103`, `D104`) ficam no rebaixo da membrana. Cada tecla apoia no êmbolo e para 0,15 mm abaixo da membrana (o curso da chave é de 0,2 ± 0,1 mm) |
| Painéis | dois módulos de 23 × 8 na faceta, uma peça à parte colada na tampa abaixo das teclas, e dois em cada chanfro, sob coberturas de PC ou PET de 0,5 mm coladas; bolsos de 23,8 × 8,6 × 2,35 mm; fendas de solda sob os terminais. A vedação passo a passo está em [13](../13-montagem-da-caixa.md#fixar-e-vedar-os-painéis) |
| Sensor de luz | janela de 3,0 mm vedada por um disco transparente num rebaixo de 5,0 × 0,6, fora da membrana e da faceta; vê o céu num cone de ±13° |
| USB-C | abertura de 13 × 7 mm na parede de baixo, do tamanho da capa de um cabo, para o plugue entrar até o fim; fechada por um tampão de TPU com aba e puxador |
| Antena GNSS externa | berço com duas nervuras e lábio contra a parede de cima, para uma patch de 12 × 12 × 4 em pé (opção) |
| Tampa | plana em cima; quatro M2 × 8 nos cantos |
