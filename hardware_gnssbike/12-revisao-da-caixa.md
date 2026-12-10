# 12 · Revisão da caixa, parte por parte

Pedido do dono em 2026-10-18: reanalisar a caixa uma parte de cada vez, para
ver se a placa, a célula e o resto batem com ela, a começar pelos encaixes dos
painéis contra a água, as três teclas, o sensor de luz e o USB-C. **Nada foi
impresso.** Cada parte diz o que o gerador ([`caixa/make_caixa.py`](caixa/make_caixa.py))
desenha, o que o dry run ([`caixa/dry_run_caixa.py`](caixa/dry_run_caixa.py))
mede, o que foi conferido com a ficha da peça, o que mudou e o que fica para o
dono decidir.

**Nesta página:** [Resumo](#resumo) · [1 · Painéis solares](#1--painéis-solares) · [2 · Teclas, membrana e LEDs](#2--teclas-membrana-e-leds) · [3 · Sensor de luz](#3--sensor-de-luz) · [4 · USB-C](#4--usb-c) · [5 · Tela e janela](#5--tela-e-janela) · [6 · Célula](#6--célula) · [7 · Placa na caixa](#7--placa-na-caixa) · [8 · Buzzer e barômetro](#8--buzzer-e-barômetro) · [9 · Antenas](#9--antenas) · [10 · Fechamento](#10--fechamento) · [11 · A caixa montada em sólidos](#11--a-caixa-montada-em-sólidos) · [12 · Altura, formato e o encaixe Garmin](#12--altura-formato-e-o-encaixe-garmin) · [13 · O lado de fora, em 11 itens](#13--o-lado-de-fora-em-11-itens)

## Resumo

| Parte | Situação | O que mudou | Para o dono |
|---|---|---|---|
| 1 · Painéis solares | corrigida no gerador; dry run 12/0/1 | bolsos pela tolerância da ficha, fendas para a solda, fita de 0,15, caixa de 64 de largura, faceta de 1,95 | módulo fino de 1,2 mm, que devolveria a caixa a 63; a vedação da linha de partição (parte 10) |
| 2 · Teclas, membrana e LEDs | corrigida no gerador; dry run 12/0/1 | 0,15 mm de ar entre a tecla e a membrana; membrana e coberturas de filme cortado, não impressas | nenhum |
| 3 · Sensor de luz | corrigida no gerador e na placa | janela vedada por disco transparente num rebaixo, fora da membrana e da faceta; o `U505` desce 0,4 mm; a faceta desce 3 mm | nenhum |
| 4 · USB-C | **decisão do dono** | nada ainda | a porta não veda, e a capa de um cabo comum pode não deixar o plugue entrar até o fim: tampão de TPU e rebaixo para a capa (recomendado), ou voltar ao receptáculo IPX8 |
| 5 · Tela e janela | certa; dois pontos só com a tela na mão | nada | a fita da janela em anel de peça única |
| 6 · Célula | certa no desenho; o pack ainda não existe | nada | especificar ao fabricante 60 × 36 × 7 **no máximo, com o PCM**, e o lado da saída do cabo |
| 7 · Placa na caixa | certa | nada | nenhum |
| 8 · Buzzer e barômetro | **furos abertos** | nada ainda | membrana de ePTFE adesiva por dentro de cada furo (recomendado) |
| 9 · Antenas | certa na caixa; o `RF9` da placa continua violado, como registrado | nada | nenhum novo |
| 10 · Fechamento | **sem vedação na linha de partição** | nada ainda | junta em canaleta e 6 parafusos (recomendado), ou tampa colada com silicone |
| 12 · Altura, formato e encaixe Garmin (2026-10-27) | **conceito aprovado; no gerador desde 2026-12-09, sem o encaixe** | o lado de fora aprovado pelo dono, que o gerador desenha desde 2026-12-09: face a 17,15 mm, chanfro contínuo de pé nivelado, raios, partição num plano só, faceta de 0,9 e o macho Garmin; nylon MJF ou SLS num serviço | o macho Garmin, pelos cupons da [parte 13](#13--o-lado-de-fora-em-11-itens); a tolerância do fornecedor do dono |
| 11 · A caixa montada (2026-10-26 e 2026-10-27) | **pronta para a primeira prova**; 19 regras em sólidos cumpridas, com a ordem de montagem, os ajustes no pior caso, o chicote dos painéis e a vedação da caixa fechada | STL no sistema certo; caixa de 68 com chanfro de 9,5; faceta à parte; tampão de TPU no USB-C; nervuras da 705050; M2 × 8 e M2 × 6; bolso só da JDI, com abas; placa 0,7 mm à esquerda e tela 0,7 à direita; a tela liga na placa antes da tampa, sobre quatro espumas; as pontas dos chanfros fechadas; os parafusos da tampa por baixo | o `J102` na montagem da placa, que já foi fabricada; a junta da partição, os furos do fundo e a vedação dos parafusos; o encaixe do suporte da bicicleta, no fundo |
| 13 · O lado de fora, em 11 itens (2026-12-09) | **decidida pelo dono no mesmo dia; nada desenhado** | nada no gerador; a tabela do encaixe da parte 12 corrigida | os cupons do primeiro pedido e depois o redesenho com as [11 decisões](#as-decisões-dos-11-itens) |

## 1 · Painéis solares

### O que está desenhado

Seis módulos ANYSOLAR KXOB25-05X3F: dois lado a lado na faceta abaixo das
teclas e dois em cada chanfro de 45° das laterais longas. Cada módulo fica num
bolso, sob uma cobertura transparente colada no rebaixo em volta. Os fios
descem por fendas no fundo do bolso e correm por dentro da tampa até o `J103`
da placa (JST ZH de 4 vias: os três grupos de dois módulos, frente, chanfro
esquerdo e chanfro direito, e o terra comum).

### O que a ficha diz

A [ficha da ANYSOLAR](https://anysolar.biz/wp-content/uploads/2026/09/KXOB25-05X3F-DATASHEET.pdf)
(preliminar, setembro de 2026, p. 3) dá:

| Item | Valor |
|---|---|
| Corpo | 23 × 8 × 1,8 mm, **±0,3 em todas as cotas** sem tolerância própria |
| Células | três de 7,20 × 6,59 mm na frente |
| Terminais | no verso, **um em cada ponta**, 2,0 mm ao longo do módulo e 7,4 mm através; `+` numa ponta, `−` na outra |
| Solda | à mão, 5 s abaixo de 400 °C, ou refusão com liga de baixa temperatura (Sn42Bi58) |
| Limpeza | água morna; detergente e IPA podem estragar o filme da frente |

### O que estava errado

O gerador usava a medida nominal, e a lista de ferragens do PDF da caixa pedia
fita de 0,5 mm sob os módulos, que não cabia no bolso.

| Item | Antes | Problema | Agora |
|---|---|---|---|
| Folga do bolso | 0,2 mm por lado (23,4 × 8,4) | o maior módulo da ficha, 23,3 × 8,3, não entra num bolso impresso, que sai menor que o desenho | 0,4 ao longo e 0,3 através: **23,8 × 8,6** |
| Fundo do bolso | 1,9 mm (1,8 + 0,1) | um módulo de 2,1 levanta a cobertura 0,2 mm, e a fita de 0,5 levanta 0,4 a 0,7: a colagem que segura a chuva abre | **2,35 mm**: módulo de até 2,1 em fita de 0,15, com 0,1 de ar |
| Fita sob o módulo | 0,5 mm, "para a célula e os módulos" | não cabe sob o módulo | **0,15 mm**, acrílica dupla face da classe 3M 9080A; a de 0,5 fica só na célula |
| Passagem do fio na faceta | furo de 1,0 mm a 1,5 mm da ponta do bolso | a solda do fio no terminal não entra num furo de 1 mm, e o módulo assenta sobre ela | **fenda de 1,6 × 3,0** sob o meio de cada terminal, conferida pelo CX10 |
| Passagem do fio no chanfro | fenda de 1,5 × 2,0 a 0,4 mm da ponta | nenhum: cai sob o terminal | mantida |
| Largura da caixa | 63 mm | com o bolso mais fundo, o canto de dentro do bolso ficava a 0,06 mm da face interna do chanfro, que encosta a 1,0 mm do vidro da tela | **64 mm**: 0,5 mm de parede atrás do bolso, 1,0 mm do vidro, chanfro de 7,5 mantido |
| Faceta | 1,5 mm acima da tampa | o bolso mais fundo não cabia | **1,95 mm**, derivada do bolso |

Resultado do dry run da caixa com a placa de 2026-10-19: **12 regras medidas e
cumpridas, 0 violadas, 1 não medida**. O CX10 passou a conferir a folga contra
a tolerância da ficha, o fundo contra o módulo mais grosso na fita e uma
passagem de solda sob cada terminal.

### A água

```mermaid
flowchart LR
    CHUVA["chuva"] --> COB["cobertura<br/>colada com 1,0 mm de borda"]
    COB -->|"se a colagem falhar"| BOLSO["bolso do módulo"]
    BOLSO --> FENDA["fenda do fio"]
    FENDA --> DENTRO["interior da caixa"]
    CHUVA --> RAMPA["água que desce<br/>pela cobertura do chanfro"]
    RAMPA --> PE["pé do chanfro:<br/>linha de partição tampa-concha, z 10,7"]
    PE -->|"sem junta desenhada"| DENTRO
```

- **A cobertura é a única barreira do bolso.** A borda de colagem tem 1,0 mm
  em volta dos bolsos da faceta e 1,0 mm nas laterais e nas pontas da tira de
  cada chanfro (rampa de 10,61 mm, bolso de 8,6). A recomendação é cobertura
  de PC ou PET de 0,5 mm cortada a laser, e não impressa em resina, que
  amarela e espalha a luz; colada com cordão contínuo de silicone de cura
  neutra (o de cura acética solta ácido, que ataca o filme do módulo e o PC)
  ou adesivo UV transparente. Depois de soldar, uma gota de silicone em cada
  fenda de fio é a segunda barreira.
- **O pé de cada chanfro é a linha de partição entre a tampa e a concha**, em
  z = 10,7 mm, de y = 16 a 76 mm nos dois lados. A água que desce pela
  cobertura chega direto nela, e ela não tem junta: o PDF da caixa só diz
  "silicone neutro para a partição". É o ponto fraco da vedação inteira, e é
  a [parte 10](#resumo), do fechamento.

### Para o dono

- **Módulo fino.** A ANYSOLAR tem o KXOB25-05X3TF, com 23 × 8 × 1,2 mm e a
  mesma potência anunciada na DigiKey. Com ele o bolso perde 0,6 mm de fundo,
  a caixa volta a 63 mm e a faceta a 1,35 mm. Falta conferir a ficha dele, a
  tolerância e a oferta, antes de trocar.

## 2 · Teclas, membrana e LEDs

### O que está desenhado

Três chaves XunPu TS-1088R-02026 na placa (3,90 × 3,00 × 2,00 mm, 260 gf,
curso de **0,2 ± 0,1 mm**), no passo de 13,4 mm. Sobre cada uma, uma tecla
impressa: um pé de 7,0 × 7,0 × 0,5 mm apoiado no êmbolo e uma haste de
5,0 × 5,0 mm que sobe por um furo de 5,6 mm da tampa. O pé, mais largo que o
furo, prende a tecla por baixo. Por cima, uma membrana de 0,3 mm num rebaixo
de 0,4 mm cobre os três furos e as janelas dos LEDs: o RGB (`D601`, janela de
2,5 mm entre a segunda e a terceira tecla) e os dois de carga (`D103` e
`D104`, janelas de 1,5 mm entre a primeira e a segunda).

### O que foi conferido

| Item | Medido | Situação |
|---|---|---|
| Tecla sobre a chave | desvio de 0,00 mm nas três (CX4) | certo |
| Haste no furo | 0,3 mm de folga por lado | certo |
| Borda de colagem da membrana | 3,2 mm ao lado da primeira e da última tecla, 2,2 mm acima e abaixo dos furos | certo |
| Janelas dos LEDs | dentro do rebaixo, cortadas também no fundo dele (corrigido em 2026-10-18) | certo |
| Pilha da tecla | êmbolo em z = 13,3; topo da tecla rente ao fundo do rebaixo, em z = 17,8: **folga zero** | **errado** |

**Folga zero na pilha.** A tecla encostava na membrana com a chave em
repouso. A pilha soma a placa nas bossas, os 2,0 mm da chave, a tecla impressa
e a tampa, cada uma com décimos de tolerância, e o curso da chave é de 0,2 ±
0,1 mm: uma pilha 0,1 mm alta deixa a chave apertada para sempre. Agora a
tecla parou **0,15 mm abaixo da membrana** (`TECLA_FOLGA`). Desde 2026-10-26
são **0,4 mm**. A pilha somada em quadratura varia ± 0,24 mm (a regra CC14
da [parte 11](#11--a-caixa-montada-em-sólidos)), e com 0,15 uma tecla podia
ficar apertada. É curso morto sob o dedo, e a tecla nunca se aperta sozinha.
O CX4 confere que essa folga fica entre 0,3 e 0,5 mm.

### A água

A membrana colada no rebaixo é a barreira dos três furos e das três janelas.
O PDF mandava imprimir a membrana em TPU de 0,3 mm. Com uma ou duas camadas,
a TPU impressa fica com poros e não veda. Agora o STL serve de contorno para
cortar filme de TPU ou PU de 0,2 a 0,3 mm, natural e translúcido, colado com
cordão contínuo em volta do rebaixo. A mesma troca vale para as coberturas
dos painéis: PC ou PET de 0,5 mm cortado a laser, no lugar de resina
transparente impressa.

### Para a parte 3

A membrana translúcida conduz luz por dentro dela. Ela não pode cobrir o
sensor de luz junto com os LEDs: o sensor leria o LED.

## 3 · Sensor de luz

### O que estava desenhado

O OPT3001 (`U505`) fica na frente da placa, abaixo da primeira tecla, longe
de toda peça mais alta que o dobro da altura dele (a regra da ficha contra
reflexo secundário, conferida na colocação). Sobre ele, a tampa tinha um furo
quadrado de 3,5 mm, **aberto**.

### O que estava errado

| Item | Problema |
|---|---|
| Furo aberto | a chuva entra direto na caixa, sobre a placa |
| Faceta | o furo entrava 0,95 mm na borda da faceta dos painéis |
| Debaixo da membrana? | não serve: a membrana translúcida conduz a luz dos três LEDs por dentro dela, e o sensor leria os LEDs |

### O que mudou

```mermaid
flowchart TB
    REB["rebaixo da membrana<br/>teclas e LEDs"] ---|"0,9 mm"| SEN["janela do sensor<br/>abertura de 3,0 mm<br/>disco de PC ou PET de 0,5<br/>num rebaixo de 5,0 × 0,6"]
    SEN ---|"0,9 mm"| FAC["faceta dos painéis<br/>agora 3 mm mais baixa"]
```

- A janela tem uma abertura de 3,0 mm e, por fora, um rebaixo de 5,0 × 0,6 mm
  para um disco transparente de 0,5 mm colado (0,1 de cola). O disco fica
  rente à tampa e veda a janela sem passar pela membrana.
- A faixa entre o rebaixo da membrana e a faceta tinha 3,8 mm. A faceta
  desceu 3 mm (começa 9,0 mm abaixo dos furos das teclas, e não 6,0), e o
  `U505` desceu 0,4 mm na placa (y = 74,4). Assim o rebaixo do disco fica a
  0,9 mm de cada vizinho. A faceta ainda tem 15,7 mm de altura para os bolsos
  de 8,6 mm e a borda da cobertura.
- Os vizinhos do sensor mantêm a distância da ficha: `J102` e `J202` ficam ao
  lado e não mudam; `SW601` fica mais longe; `D102` fica a 2,7 mm, contra os
  0,8 que pede.
- O CX9 passou a acusar janela sem disco, rebaixo a menos de 0,8 mm da
  membrana ou da faceta e abertura menor que 2,5 mm.

O campo de visão fica num cone de cerca de ±13° para cima: a abertura de
3,0 mm está uns 6,2 mm acima do sensor. Serve para decidir a luz da tela, mas
não é uma medida de lux de ângulo aberto. Se um dia precisar disso, o caminho
é um guia de luz.

## 4 · USB-C

### O que está desenhado

O `J101` é o HRO TYPE-C-31-M-12 (LCSC C165948), um receptáculo comum, sem
vedação, que entrou no lugar do Molex 2036150003 (IPX8) em 2026-09-24 pelo
preço e pela montagem na JLCPCB ([19](../docs/19-lista-de-compras.md)). A
parede de baixo tem um entalhe de 10 × 4,2 mm centrado nele, e por fora uma
porta de 14,0 × 8,2 × 1,2 mm articulada em dois ressaltos com um pino de
1,5 mm. O CX6 confere o entalhe centrado, a altura dele sobre o receptáculo e
a porta cobrindo o entalhe com 2 mm de aba.

### O que está errado

| Item | Medido | Problema |
|---|---|---|
| Vedação | a porta é uma aba lisa encostada na parede, sem junta e sem nada que entre no entalhe | a chuva escorre pela borda da aba, entra pelo entalhe em volta do receptáculo e chega à placa |
| Boca do receptáculo | a 1,54 mm da face de fora da parede (CX6: o fim do contorno do `J101` passa 0,46 mm da face de dentro de uma parede de 2,0) | o plugue só assenta se a capa do cabo entrar no entalhe. O entalhe tem 10 × 4,2 mm, e a capa de muitos cabos é maior que isso: o plugue para antes de fazer contato |

O segundo item depende do cabo, e não há medida de cabo neste projeto. O teste
é simples: com o cabo que o dono vai usar, medir a largura e a altura da capa
e a distância da ponta do plugue até ela.

### Opções

| Opção | O que muda | Custo |
|---|---|---|
| **A (recomendada)** | a porta vira um tampão de TPU 95A que entra no entalhe com 0,15 mm de interferência, preso por uma alça à caixa; por fora, um rebaixo em volta do entalhe do tamanho da capa do cabo (largura e altura medidas, com a profundidade que deixa a capa a 0,3 mm da boca) | só a caixa: o `J101` e a placa ficam |
| B | volta o receptáculo IPX8 (Molex 2036150003), vedado no corpo e por um anel de silicone contra a parede, com a boca na face de fora; sem porta | o `J101` e o land mudam; US$ 5,69 por peça na LCSC em 2026-09-24, e não é peça básica da JLCPCB |

A opção A mantém a placa como está e fecha os dois problemas na caixa. Ela só
espera a medida do cabo.

## 5 · Tela e janela

O bolso é a união dos contornos das três telas (43,02 × 64,57 mm, com 0,3 mm
de folga), e o vidro fica colado sob a tampa por uma fita de 0,2 mm em volta
da janela. O dry run mede: janela de 36,28 × 59,80 centrada na área ativa,
1,50 mm de vidro nos lados curtos e 5,04 mm nos longos para a fita (CX5);
1,0 mm do vidro à face interna de cada chanfro (CX11); nenhuma peça sob o
vidro acima de 2,7 mm e nenhuma sob a barra do Azumo (CX3).

- **A fita é a vedação da janela.** Ela precisa ser um anel de peça única,
  cortado no contorno, sem emenda nos cantos (fita acrílica de 0,2 mm, da
  classe tesa 4965 ou 3M 9474LE). Nos lados curtos sobra 1,5 mm de largura,
  o mínimo que ainda veda.
- **Só com a tela na mão:** a dobra de cada fita até a boca do `J401` (o
  alcance calculado tem cerca de 0,6 mm de folga) e o jeito de abrir a caixa.
  A tela vai colada na tampa, e a fita dela no `J401`, que fica na placa,
  dentro da concha: a tampa só sobe o que a dobra da fita deixa, e o atuador
  do conector fica sob a borda da tela. Montar é ligar a fita com a tampa
  inclinada ao lado e fechar o atuador antes de baixar a tampa; abrir é o
  inverso, com uma espátula pela fresta.

## 6 · Célula

A célula de 60 × 36 × 7 mm fica colada no fundo com fita de 0,5 mm, entre
quatro nervuras de 2 × 5 mm a 0,25 mm dela, sob a placa (z de 1,8 a 8,8).
Entre a célula e a placa sobram 1,7 mm, para peças do verso de até 1,2 mm, e
o CX2 confere 0,3 mm no mínimo entre cada uma e a célula.

O pack ainda não existe: é uma encomenda a um fabricante, LiPo 1S de
2000 mAh com PCM, dois NTC de 10 kΩ e cabo com o JST SHR-06V-S-B
([05](05-materiais.md), [14](../docs/14-hardware-placa-nova.md)). Duas coisas
precisam ir escritas no pedido:

- **60 × 36 × 7 mm no máximo, com o PCM e a fita.** Em muitos packs a placa
  de proteção dobra sobre a ponta da célula e soma 2 a 4 mm ao comprimento. O
  bolso tem 60,5 mm entre as nervuras.
- **A ponta de saída do cabo**, que tem de ser a de baixo (do lado do `J102`,
  na frente da placa, em y = 75 a 85 mm da placa): o cabo contorna a borda da
  placa até ele.

Uma LiPo incha com o uso, alguns décimos na espessura, e a peça do verso
mais perto da célula fica a 0,3 mm dela (CX2). O pedido ao fabricante deve
dizer o inchaço máximo; e uma fita de poliimida de 0,05 mm no topo da célula
protege o pouch das quinas das peças, sem mudar a medida do `RT101`, que fica
de propósito sobre a célula para ler a temperatura dela.

## 7 · Placa na caixa

A placa de 34 × 95 mm fica centrada, a 0,5 mm da parede de baixo, presa por
dois parafusos M2 nos furos `H1` e `H2` (os dois fora da célula, cada um com
bossa) e apoiada em quatro pilares de 3 mm sob os cantos (CX7). O empurrão do
plugue USB-C vai para os dois parafusos, e o pilar ao lado do USB-C fica entre
as pernas do receptáculo e o `J103` do verso. Nada a mudar.

## 8 · Buzzer e barômetro

O buzzer (`LS601`) e o barômetro (`U502`) ficam no verso da placa, e o fundo
da caixa tem três furos de som de 1,2 mm sob o buzzer e um respiro de 1,5 mm
sob o barômetro (CX9). Os quatro são **furos abertos**: a água que entra por
eles cai sobre a placa.

A recomendação é uma membrana de ePTFE adesiva por dentro de cada furo
(respiro acústico para o buzzer, respiro de pressão para o barômetro): passa
ar e som, segura água. Ela pede só um rebaixo de uns 0,2 mm por dentro, para
a membrana assentar plana, e um item a mais na lista de ferragens. A
atenuação do som pela membrana se mede na primeira prova.

## 9 · Antenas

As quatro bossas da tampa ficam a mais de 8 mm das duas antenas (CX8), e o
berço da antena GNSS externa cabe contra a parede de cima, fora da placa e
das bossas (CX12). Na caixa, nada a mudar.

O `RF9` da placa continua violado, como já está registrado em
[10](10-dry-run-2026-09-26.md): a ficha do módulo de rádio pede 25 mm entre a
antena dele e uma tela, e a sombra da tela fica a 13,4 mm. Numa placa de
95 mm com uma tela de 64,57 mm isso não se cumpre; o alcance do BLE e do
ANT+ se mede na bancada.

## 10 · Fechamento

A tampa assenta na concha numa linha de partição em degrau: z = 16,7 mm nos
lados curtos e nos cantos, z = 10,7 mm no pé dos chanfros (de y = 16 a 76 mm
nas duas laterais), com degraus verticais em y = 16 e 76. Quatro parafusos M2
nos cantos, de cima, em bossas de 5 mm. **Não há junta**: o PDF da caixa só
diz "silicone neutro para a partição". E o pé dos chanfros é justamente onde
escorre a água das coberturas dos painéis ([parte 1](#a-água)).

```mermaid
flowchart LR
    A["linha de partição<br/>sem junta"] --> B{"como vedar"}
    B -->|"recomendado"| C["canaleta na parede<br/>cordão de silicone de 1,0 mm<br/>6 parafusos"]
    B --> D["tampa colada<br/>com silicone neutro"]
    C --> E["abre e fecha<br/>para trocar a tela"]
    D --> F["abrir é cortar o silicone"]
```

| Opção | O que muda | Prós e contras |
|---|---|---|
| **A (recomendada)** | uma canaleta de 1,2 × 0,8 mm no topo da parede da concha, ao longo de toda a linha (a parede ganha um ressalto de 1,5 mm por dentro, para a canaleta ter 1 mm de parede de cada lado); um cordão de silicone de 1,0 mm, comprimido 25 %; nos degraus, rampa de 45° no lugar do degrau vertical, para o aperto chegar ao cordão; e mais dois parafusos M2, por baixo, entre os dois módulos de cada chanfro, em bossas que sobem do fundo até o pé do chanfro | a caixa abre e fecha, o que este projeto precisa para escolher a tela; é a mudança maior na caixa |
| B | a tampa colada na concha com cordão de silicone neutro, sem canaleta | nada a desenhar; abrir a caixa é cortar o silicone e limpar as faces |

Com quatro parafusos nos cantos, cada lateral fica com 95 mm entre parafusos,
e um cordão comprimido levanta o pé do chanfro no meio: por isso a opção A
leva os dois parafusos a mais. A porosidade da impressão também conta:
PETG ou ASA com quatro perímetros nas paredes e no fundo, para a parede não
deixar a água passar por dentro dela.

## 11 · A caixa montada em sólidos

Pedido do dono em 2026-10-26: refazer a análise com tudo montado, para saber
se a caixa está pronta para imprimir uma versão. **Não estava.** As
correções entraram no mesmo dia ([abaixo](#as-correções-de-2026-10-26)), e
a caixa passou a cumprir todas as regras da medição em sólidos.

O dry run da caixa compara retângulos. Desta vez a caixa foi medida como
sólidos de CAD de verdade, pelo
[`caixa/caixa_cad.py`](caixa/caixa_cad.py), que roda no CadQuery:

- **Sólidos:** o script repete o desenho do `make_caixa.py` com cada primitiva
  virando um sólido, então a geometria continua num lugar só.
- **Placa montada:** a placa entra com o corpo real de cada componente, um
  nó do GLB do `kicad-cli` por referência.
- **Peças compradas:** a tela, a célula, as teclas, os módulos, a porta, os
  parafusos e os plugues encaixados nos conectores, com as cotas montadas
  dos desenhos da JST.
- **Folgas:** cada par é medido com a distância exata do OCCT
  (`BRepExtrema`). Um choque conta como volume em comum ou como vértice de
  um componente dentro de um sólido.
- **Impressão:** os balanços são contados por região, como no gabinete
  `gabinete-cub-ice`. Furo, ponte curta e friso estreito o fatiador
  atravessa; o resto pede suporte.

| # | Achado | Medida | Gravidade |
|---|---|---|---|
| 1 | Os STL saíam **espelhados**: o `Malha.stl()` gravava a planta, com y para baixo, como veio | a bossa do furo da placa saía em y 15,5, e o furo está em y 90,5; girar a peça 180° a leva a (45,8; 90,5), e o furo está em (18,2; 90,5) | bloqueio, **corrigido**: y vai a `H_C - y`, com o sentido do triângulo invertido |
| 2 | As **orelhas da dobradiça da porta USB** estão soltas | ficam em z 17,16 a 19,66, por fora da parede de baixo; a concha termina em 16,7, então a concha sai em 3 sólidos, e as orelhas passam 1,46 mm acima do topo da tampa | bloqueio |
| 3 | O **bolso de cada módulo dos chanfros fura o pé do chanfro** | o bolso desce 2,95 mm perpendicular à rampa (0,6 da cobertura e 2,35 do bolso); na ponta de baixo, a 1,0 mm do pé, o canto fica em z 9,32, 1,38 mm abaixo da base em 10,7; o perfil cruza a si mesmo (no STL virava triângulos soltos); o bolso abre para dentro da caixa, e cada um dos 4 módulos entra 0,28 mm³ na quina de cima da parede da concha | bloqueio |
| 4 | A **tampa não tem face plana para a mesa** | a faceta sobe 1,95 mm acima do topo; de cabeça para baixo, 2.255 mm² do topo visível ficam a 1,9 mm da mesa (3.051 mm² com suporte ao todo); de pé, 3.156 mm² da face de baixo pedem suporte, inclusive o anel onde a fita da tela veda a janela | grave |
| 5 | **Parafusos** | o M2×6 da tampa morde 4,5 mm, e um autoatarraxante em PETG pede 5 a 6: vai **M2×8**; o da placa, de M2×5 para **M2×6**; a cabeça dos dois parafusos da tampa do lado do USB (cabeça abaulada de ø4,0) entra na quina da faceta | médio |
| 6 | A **célula de prateleira** não cabe | o bolso tem 60,5 mm entre as nervuras, e uma 703660 com o PCM dobrado tem 61 a 64; a 705050 (7 × 50 × 50, 2500 mAh) cabe de y 22 a 76 na planta (corpo e PCM), x 7 a 57: 0,30 mm do fundo (a fita), 1,04 do `D105`, 1,30 do `RT101`, que continua sobre ela, 1,70 da placa | bloqueio para a bateria do AliExpress: mudar as nervuras |
| 7 | O **plugue da bateria no `J102`** não entra até o fim (placa) | encaixado, o SH sai 2,0 mm da boca (montado: 6,25 sobre um conector de 4,25) e tem 9,0 de largura; o `R606` e o `R114` (0402) ficam embaixo dele, o `R606` a 1,4 mm da boca | grave: mudar os dois resistores ou girar o `J102` |
| 8 | O **plugue do USB-C** não entra até o fim, como a [parte 4](#4--usb-c) já dizia | a boca do receptáculo fica 2,04 mm atrás da face de fora da parede; o entalhe tem 10 × 4,16, e a capa de um cabo chega a 12,35 × 6,5: a capa para na parede, e o plugue entra 4,6 dos 6,65 mm | depende da decisão da parte 4 |
| 9 | Justas, sem bloquear | a tecla apoia no atuador (o modelo da chave tem 2,05 mm com a solda, e os 0,15 mm de ar sob a membrana viram 0,10); o vidro da tela fica a 0,24 mm do `U301`; o `J103` fica a 0,20 mm da nervura da ponta da célula, que muda com o item 6 | a conferir na prova |

O plugue do painel no `J103` tem espaço: a boca fica de frente para a borda,
a 13,9 mm da parede. A placa desce na concha na vertical sem bater, e o
USB-C passa pelo entalhe, que é aberto em cima, com 0,5 mm de cada lado.

### As correções de 2026-10-26

O dono pediu a caixa com a tela JDI que comprou, a placa, a bateria 705050,
os seis painéis, as teclas à prova d'água, a janela do sensor de luz e a do
LED RGB, e validada como no gabinete da BC-250.

| # | Correção | Onde |
|---|---|---|
| 1 | os STL saem no sistema da impressora | `Malha.stl()` |
| 2 | sem porta nem dobradiça: abertura de 13 × 7 do tamanho da capa de um cabo, fechada por um tampão de TPU com aba e puxador (a opção da [parte 4](#4--usb-c)) | `USB_ABERTURA`, `tampao_3d()` |
| 3 | o chanfro foi a 9,5 mm e a caixa a **68** de largura; o módulo subiu 1,3 mm na rampa. O bolso agora tem 0,5 mm de material embaixo e atrás, 3,72 mm de cobertura colada no pé e 1,12 no alto | `CHANFRO`, `W_C`, `CHANFRO_DESLOC_MOD` |
| 4 | a faceta virou peça à parte, colada na tampa plana e posicionada por dois pinos de filamento. A tampa imprime de cabeça para baixo sem suporte: o único balanço é o fundo do rebaixo da membrana, uma ponte de 10 mm. Os dois parafusos de canto do lado do USB-C, que a faceta enterrava sem furo, ficaram livres | `faceta_3d()`, `FACETA_ALT` |
| 5 | parafusos M2 × 8 na tampa (mordem 6,5) e M2 × 6 na placa (5,2) | `PARAFUSOS` |
| 6 | nervuras para a 705050, com a ponta do PCM livre; a nervura do fundo passa sobre as laterais, porque encostada só na quina deixava uma aresta de quatro faces | `CELULA_*`, `SOMBRA_CELULA` |
| 8 | o plugue entra até a boca do receptáculo: a capa de 12,35 × 6,5 passa com 0,25 mm | abertura do item 2 |
| 9 | a tecla encurtou 0,05: apoia no êmbolo sem entrar nele | `TECLA_ALT` |

O dry run de retângulos ganhou a medida que deixou passar o item 3: o
material sob o fundo do bolso, acima do pé do chanfro. Ele dá 12 regras
cumpridas, 0 violadas, 1 não medida.

### A segunda passada, com a placa fabricada

No mesmo dia o dono mandou a placa para a fábrica e pediu certeza nas
medidas antes de imprimir. A segunda passada mediu o que a
primeira supunha:
- **As fitas da tela:** com o reforço rígido da ponta e o jogo de cada peça.
- **A ordem de montagem:** com cada peça no caminho até o lugar dela.
- **Cada ajuste:** no pior caso da impressão e das peças compradas.

| # | Achado | Correção | Onde |
|---|---|---|---|
| 10 | o bolso da tela era a união dos contornos da JDI, da Sharp e do Azumo: a JDI corria 2,8 mm de través e 1,9 ao longo, e nessa folga a fita podia não alcançar ou entrar torta | bolso só da JDI, que o dono comprou. Abas de 1,7 mm sob a tampa, a 0,35 do vidro, com entrada a 45°: três no lado das fitas, a 1 mm delas, uma na ponta de cima e três na ponta das teclas, entre os furos. A face do chanfro direito é o quarto lado | `JDI_*`, `FOLGA_TELA`, `_abas_tela()` |
| 11 | o alcance das fitas não contava o reforço rígido da ponta (5 ± 0,5 mm na da imagem e 3,5 ± 0,5 na da luz), a inserção do Molex 503480 (1,58) nem o jogo; saindo do vidro a 1,1 mm, sobravam 0,09 | a placa 0,7 mm à esquerda e a tela 0,7 à direita, 1,4 mm mais perto uma da outra | `PLACA_DESLOC`, `TELA_DESLOC` |
| 12 | a ordem de montagem não fechava: com a tela colada na tampa, as fitas de 11,5 mm não chegam aos conectores, e o atuador de cada um fica embaixo do vidro | a tela liga em pé sobre a borda esquerda da placa e deita sobre quatro espumas de 5 × 5 na placa nua; a tampa desce depois, com a fita da janela | `_espumas()`, [13](13-montagem-da-caixa.md) |
| 13 | a aba de cada tecla passa 0,25 mm por baixo da ponta do vidro: com a tela já no lugar, a tecla que viesse com a tampa bateria nela | as teclas vão nas chaves antes da tela, e os furos da tampa descem em volta das hastes | [13](13-montagem-da-caixa.md) |
| 14 | ajustes que o pior caso fechava. A célula entre as nervuras tinha 0,25 por lado, e a 705050 mede 50 ± 0,5. O tampão de TPU tinha 0,05 de aperto. O M2 passava num furo de 2,2 da tampa, as bossas tinham 1,6, e os pinos de filamento iam num furo 0,2 maior | nervuras a 0,6 por lado; tampão com 0,25 de aperto; furos de 2,4 na tampa e de 1,7 nas bossas; pinos num furo 0,3 maior; tecla a 0,4 da membrana | `TAMPAO_INTERF`, `FURO_M2`, `BOSSA_FURO`, `TECLA_FOLGA` |

### A terceira passada: os cantos, a vedação e os parafusos

Em 2026-10-27 o dono olhou a animação e viu os quatro cantos abertos com a
tampa fechada. Nenhuma regra conferia se a caixa fecha: as de colisão medem
o que se toca, não o que fica aberto. A terceira passada criou essa regra
(CC16) e corrigiu o que ela achou:

| # | Achado | Correção | Onde |
|---|---|---|---|
| 15 | as pontas dos chanfros ficavam abertas. A concha cortava cada parede longa numa ponta só do chanfro, e a parede ficava baixa de y 16 a 99, com uma fenda de 23 × 8 mm de cada lado na ponta da faceta. Em cada ponta do chanfro sobrava um triângulo aberto de cerca de 6 × 6 mm. A tampa não tinha aba nos lados longos fora do chanfro, e ficava um entalhe de 2 × 1,5 mm | a parede longa vai em três trechos: alta, baixa sob o chanfro e alta. Uma tampa de 1,6 mm na tampa fecha cada ponta do chanfro, com junta de 0,2 até a parede, e a aba corre pelos lados longos | `make_caixa.py`: `PAREDE_BAIXA`, `CANTO_TAMPA`, `FOLGA_CANTO` |
| 16 | em voxels de 0,2 mm, os furos dos pinos da faceta (2,05 mm numa faixa de 2,0) passavam da borda da faceta e abriam a tampa | furos cegos de 1,0 mm na tampa e na faceta, e os pinos 0,1 mm para dentro; os pinos ficam com 1,75 × 1,85 | `FACETA_PINO_CEGO`, `PINO_CEGO_TAMPA` |
| 17 | os parafusos da tampa entravam por cima: a cabeça e o furo ficavam virados para o céu, e a água descia pela rosca até a bossa | os parafusos entram por baixo (decisão do dono, 2026-10-27). Cada canto do fundo tem um rebaixo de 5 × 1,8 para a cabeça e um reforço de 1,0, e a bossa desce da tampa, com furo cego de 9,0. Ela para 0,3 acima do reforço, e o aperto vai todo para a linha de partição. O teto do rebaixo sai em duas camadas de ponte, sem suporte | `REBAIXO_M2`, `PE_BOSSA`, `VAO_BOSSA`, `FURO_CEGO_TAMPA`, `CAMADA` |
| 18 | com a parede alta de volta na ponta da faceta, os fios da saída do chicote, em x 2,4, encostavam nela | as emendas foram para x 3,6 a 13,6; a menor folga à concha passou a 0,55 mm | `caixa_cad.py`: `EMENDA_X` |

A regra CC16 enche de voxels de 0,2 mm as peças que fecham a caixa. Entram a
concha, a tampa, a faceta, as coberturas, a membrana, o disco do sensor, o
tampão, os pinos, os parafusos e o anel da fita da janela. Ela engrossa o
material em um voxel, para que as juntas do desenho fiquem fechadas: a
linha de partição, que leva vedação, e as juntas de até cerca de 0,4 mm.
Os furos do fundo também contam como fechados, porque levam as membranas.
Depois ela inunda o ar a partir de fora e confere se ele chega a quatro
pontos do miolo:
- entre a placa e a tela;
- sob a placa;
- em cada ponta da caixa.

Sem as tampas dos cantos, a regra falha nas quatro pontas dos chanfros. Com
elas, o ar de fora não chega ao miolo. O furo de cada parafuso conta como
fechado pelo próprio parafuso, uma junta do desenho como a da partição: ele
precisa de vedação própria, que está entre as decisões abertas.

A medição em sólidos dá **19 regras cumpridas, 0 violadas na caixa** e
grava os arquivos para imprimir. Cada regra:
- **CC1:** sólidos fechados.
- **CC2:** os furos da placa a 0,00 mm das bossas.
- **CC3:** as folgas de 1498 pares, as espumas incluídas. As menores são
  as do desenho: 0,05 mm entre a ponta de cada pino e o fundo do furo cego
  da tampa, e 0,10 no disco do sensor e no furo cego da faceta.
- **CC4:** os módulos longe da concha.
- **CC5:** os plugues encaixados e o cabo USB-C.
- **CC6:** os parafusos e a chave. Os da tampa entram por baixo e mordem
  7,0 mm de um furo cego de 9,0; a chave chega reta de baixo em cada um.
- **CC7:** a montagem na ordem nova, sem nada atravessar nada:
  1. a célula e a placa descem;
  2. as teclas assentam nas chaves;
  3. a tela deita girando na dobra, de 90 a 10 graus, sem tocar a concha, a
     placa, as peças, as teclas, os plugues nem os parafusos;
  4. a tampa desce sobre tudo.
- **CC8:** as janelas sobre os LEDs e o sensor, com desvio de 0,00.
- **CC9:** a cola das vedações.
- **CC10:** a impressão. A concha, a faceta, as teclas e o tampão saem sem
  suporte; na concha, o teto dos rebaixos dos parafusos sai como ponte curta. A tampa tem uma região de 283 mm², o fundo do rebaixo da
  membrana, que sai em ponte de 10 mm a 0,4 mm da mesa; as abas da tela
  imprimem para cima.
- **CC11:** a mesa de 200 mm.
- **CC12:** STL estanques.
- **CC13:** as duas fitas da tela, dobradas em C. Elas alcançam com a fita
  mais curta (11,31 mm) e o reforço mais longo, e com a tampa, a placa e o
  conector até 0,40 mm fora. A tela fica livre 0,35 no bolso, e a fita a
  puxa até onde precisa de menos. Com isso, as fitas alcançam saindo do
  vidro em qualquer altura até 2,2 mm, a espessura toda. A sobra maior,
  3,3 mm, vira uma laçada que passa livre da rampa e das abas; a fita fica
  0,35 acima da placa.
- **CC14:** os ajustes no pior caso. A impressão fica 0,1 mm fora por lado,
  e cada peça comprada no limite da ficha; todos ainda fecham (a tabela em
  [13](13-montagem-da-caixa.md#peças-e-materiais)).
- **CC15:** o chicote dos painéis, fio a fio, com a caixa fechada:
  - **o que mede:** 12 fios de 0,9 mm presos à tampa, 4 emendas no canto
    esquerdo e a sobra da saída enrolada no fundo;
  - **o que confere:** nada disso toca a placa, as peças, a tela, as fitas
    dela, a célula, as teclas ou as espumas;
  - **folgas:** nenhum fio passa a menos de 1,1 mm de uma janela ou furo da
    tampa, e a menor folga é de 0,55 mm, à parede da concha
    ([o caminho](13-montagem-da-caixa.md#o-chicote-dos-painéis)).
- **CC16:** a caixa fechada não deixa o ar de fora chegar ao miolo (a
  [terceira passada](#a-terceira-passada-os-cantos-a-vedação-e-os-parafusos)).

Ficam:

- **Na placa (CC5):** o plugue da bateria apoia no `R606` e no `R114`. A
  placa já foi fabricada, então a saída é na montagem dela:
  - **recomendada:** soldar o cabo da bateria direto nas ilhas do `J102`,
    sem o conector;
  - **para manter o conector:** deixar o `R606` de fora, ligar a ilha do
    lado da chave à rede `KEY_R` fora do plugue com um fio fino, e cortar a
    orelha da carcaça do lado do `R114`.
- **Decisões do dono sobre a vedação:**
  - a junta da linha de partição ([10](#10--fechamento));
  - as membranas de ePTFE nos furos do fundo ([8](#8--buzzer-e-barômetro));
  - a vedação dos quatro parafusos do fundo: silicone neutro no rebaixo ou
    anel de vedação sob a cabeça.
- **O encaixe do suporte da bicicleta:** em 2026-10-27 o dono decidiu que o
  encaixe Garmin de 1/4 de volta faz parte da caixa, no fundo, sem
  adaptador. Ele ainda não está desenhado ([12](#12--altura-formato-e-o-encaixe-garmin)).

A ordem de montagem, com a animação, uma imagem 3D por passo e o procedimento para fixar
e vedar os painéis, está em [13](13-montagem-da-caixa.md).

## 12 · Altura, formato e o encaixe Garmin

Em 2026-10-27, com a caixa fechada, o dono pediu três coisas:
- o encaixe da bicicleta como parte da caixa, no fundo, e não um adaptador
  colado;
- ver quanto a caixa baixa mexendo só nela;
- um formato mais arredondado, no estilo dos Garmin.

Esta parte é a análise. **Nada disso está desenhado ainda.**

### A altura

Os 18,2 mm da caixa, de baixo para cima, com as peças medidas no modelo 3D
da placa:

| Camada | mm | Quem define |
|---|---|---|
| fundo | 1,5 | a caixa |
| fita da célula, de espuma | 0,5 | a caixa |
| célula 705050 | 7,4 | o máximo admitido na compra (7,0 nominal) |
| folga até o `RT101` | 0,7 | a margem para a célula inchar |
| `RT101`, o NTC da face de trás, e a placa | 0,4 + 0,8 | a placa |
| `U301` (MAX-F10S) e a folga até a tela | 2,76 + 0,24 | a placa |
| tela JDI | 2,2 | a tela |
| fita da janela | 0,2 | a fita |
| tampa | 1,5 | a caixa |

Os limites são da placa: o `U301` fica a 0,24 mm da tela, e sobre a célula
só passa o `RT101`. Mexendo só na caixa, sai cerca de 1 mm:
- **a tampa vira um lábio de 0,8 mm sobre a borda do vidro**, no lugar da
  placa de 1,5: −0,7. A tela fica quase rente à face, como nos Garmin. As
  teclas encurtam o mesmo tanto, e os chanfros ficam 0,7 mais baixos: a
  regra CC4 confere se os módulos ainda cabem na rampa;
- **a fita da célula** passa de espuma de 0,5 para acrílica de 0,15: −0,35;
- **total: cerca de 17,2 mm.** O Edge 530 tem 50 × 82 × 20 mm, pelo iFixit.

Reduzir a folga sobre a célula não é recomendado, porque é a margem para ela
inchar com o uso. O fundo também não afina, porque é ele que leva o encaixe.

### O encaixe Garmin

A Garmin não publica as cotas do encaixe de 1/4 de volta. As duas fontes
abertas com cotas ficam a 0,6 mm uma da outra nas pontas, e a terceira
repete as duas:

| Fonte | O macho, do lado do aparelho |
|---|---|
| [`outer.scad` de chadkirby](https://github.com/chadkirby/quarter-turn-mount), um suporte de guidão em OpenSCAD com o macho de referência | corpo de Ø 24,9 × 3,0 e duas abas de 1,5 × 11 mm, com Ø 28,6 de ponta a ponta. A fêmea tem lábio de 1,25 com furo de Ø 26 sobre uma cavidade de Ø 30 |
| [`QuarterTurn.scad` de gazhay](https://github.com/gazhay/quickturnScad) | corpo de Ø 25, pontas a Ø 28 e abas de 1,75 mm num arco de 40°. A fêmea tem abertura de Ø 26,5 sobre uma cavidade de Ø 31,5 |
| [Kapy CAD](https://kapycad.com/en/learn/standards/garmin-quarter-turn) | repete as duas: pontas de Ø 28,0 a 28,6, abas de 1,5 a 1,75, abertura de Ø 26 a 26,5 e lábio de 1,25 a 2. Até 2026-12-09 esta linha dava a Kapy como "medido numa unidade, 20 a 24 mm de ponta a ponta"; a página lida nesse dia não traz medida de unidade (o 20 é a distância dos furos M3 do berço, e o 24,9 a 25, o diâmetro do corpo) |

Por isso o encaixe parte da medida de um suporte de guidão real, com
paquímetro, e de uma peça de prova impressa com três folgas antes da caixa.
As medidas da fêmea:
1. o diâmetro do furo do lábio, por onde passa o corpo do macho;
2. a espessura do lábio;
3. o diâmetro da cavidade debaixo do lábio, onde as abas giram;
4. a largura de cada entrada das abas;
5. a profundidade, do topo do lábio ao fundo da cavidade;
6. o diâmetro do topo do suporte, onde o fundo da caixa encosta.

O processo de impressão decide como o macho entra na caixa:

```mermaid
flowchart TD
    Q{"onde a caixa é impressa?"} -->|"serviço, MJF ou SLS de nylon"| M["o macho sai inteiro na concha, sem suporte;<br/>raio em qualquer aresta;<br/>folgas refeitas para o processo"]
    Q -->|"FDM"| F["a concha sai com o fundo na mesa,<br/>e o macho saliente ergue o fundo 3 mm"]
    F --> F1["suporte sob o fundo todo:<br/>o verso sai áspero"]
    F --> F2["frente inteira e tampa de trás com o macho:<br/>redesenho grande"]
```

A construção dos Garmin, com a frente inteira e uma tampa de trás que leva o
encaixe, tira de cima a junta que pega a chuva. Em FDM, porém, a tampa de
trás não pode ter ao mesmo tempo o macho por fora e bossas e nervuras por
dentro. Além disso, um dos furos da placa fica debaixo da tela, onde nenhuma
bossa da frente chega.

### O formato

O que deixa a caixa quadrada hoje:
- o poço de 1,5 mm em volta da tela;
- os chanfros que terminam em triângulo nas pontas;
- a faceta saliente debaixo das teclas;
- as arestas vivas em cima e embaixo.

A proposta mantém os painéis planos:
- um chanfro contínuo em volta do topo, que passa pelas pontas e pelos cantos
  sem quina, com os módulos nos trechos retos dos lados;
- raio nas arestas. Em FDM, na face que fica na mesa, o raio vira chanfro de
  45° com raio, porque o raio puro ali não imprime;
- a tela quase rente, com o mesmo lábio de 0,8 da altura;
- a faceta rente à tampa;
- o raio dos cantos de 7 para 10 mm.

O gerador hoje só tem caixas, prismas, extrusões e cilindros. Arredondar
pede primitivas novas nas duas versões dele, a malha e a de CadQuery, e
refazer as 16 regras.

### Decisões do dono

| Decisão | Recomendação | Decidido em 2026-10-27 |
|---|---|---|
| onde imprimir | um serviço com MJF ou SLS de nylon: o macho e o raio saem sem suporte, e o nylon aguenta as abas. As folgas são refeitas com a tolerância publicada do serviço | **nylon MJF ou SLS num serviço**; falta dizer qual |
| a altura | baixar para cerca de 17,2 mm, com o lábio de 0,8 e a fita de 0,15 | **cerca de 17,2 mm** |
| o formato | a proposta acima, com uma imagem do conceito para aprovar antes do desenho completo | **arredondar tudo**; o conceito foi aprovado no mesmo dia |
| o encaixe | as seis medidas de um suporte de guidão real; depois, a peça de prova com três folgas | pendente: as medidas |

A ordem do redesenho:
1. a imagem do conceito, para o dono aprovar o formato ([feita e
   aprovada em 2026-10-27](#o-conceito));
2. a tolerância publicada do serviço escolhido, que passa a ser a base da
   regra CC14; as folgas e as regras de impressão (CC10) mudam de FDM para
   pó;
3. a altura de cerca de 17,2 mm e o formato arredondado no gerador, com as
   primitivas novas nas duas versões dele ([feito em 2026-12-09](#o-conceito));
4. o macho Garmin no fundo, com as medidas do suporte real, e a peça de
   prova;
5. as 16 regras, a animação e os documentos de novo.

### O conceito

O primeiro passo do redesenho, feito em 2026-10-27 para o dono aprovar o
formato, e **aprovado por ele no mesmo dia**. O `conceito.py` desenhava o lado de fora da caixa
em sólidos de CadQuery, sobre as cotas da caixa de então e da placa
fabricada, e o mostrava ao lado da caixa de 2026-10-26 no mesmo ângulo. Ele
saiu do repositório em 2026-12-09, quando o gerador passou a desenhar a caixa
arredondada (o passo 3), e a imagem abaixo ficou como o registro dele.

![A caixa de hoje e o conceito arredondado: de frente, de lado e o verso](../docs/img/hardware/gnssbike-3d-caixa-conceito.png)

| O que muda | Hoje | No conceito | Por quê |
|---|---|---|---|
| altura | face a 18,2 mm; a faceta sobe até 21,65 | face a 17,15 mm; a faceta sobe até 18,05 | o lábio de 0,8 sobre o vidro e a fita de 0,15 na célula; a faceta vira um platô de 0,9 |
| tela | vidro 1,7 mm abaixo da face | vidro 1,0 mm abaixo da face, com a borda da janela chanfrada em 0,5 | o lábio de 0,8 e a fita de 0,2 da janela |
| chanfro | 9,5 mm a 45°, de y 16 a 76, terminando em triângulo nas pontas | contínuo em volta do topo, regrado de um pé nivelado a 7,15 mm até a face: 10 mm a 45° nos módulos, 5,5 ao lado da faceta, 6 na ponta de cima e 1,2 na do USB-C | 10, e não 9,5, para o raio de 1 mm da aresta de cima passar das coberturas dos módulos: com 9,5, a ponta de cima de cada cobertura fica a 0,11 mm da aresta |
| raios | nenhum | 1,0 na aresta de cima, 1,2 no pé do chanfro, 2,0 no fundo e 10 nos cantos da planta | o pedido do dono |
| parafusos da tampa | a 5,5 mm das bordas | a 6,5 mm | com o canto de raio 10, a bossa a 5,5 entraria na parede da concha; a 6,5, sobram 0,55 mm |
| linha de partição | em degraus: alta nas pontas, baixa sob os chanfros, com as tampas dos cantos | um plano só, a 5,65 mm, 1,5 abaixo do pé do chanfro | a junta da vedação vira um anel plano. A tampa vira uma capa funda, e a abertura do USB-C fica nela |
| faceta | peça à parte, 3,45 mm acima da tampa, presa por pinos | um platô de 0,9 mm da própria tampa | em pó, a faceta não precisa de pinos nem de suporte. 0,9 é o mínimo sobre o `J101`, de 3,32 mm: o fundo dos bolsos fica 0,33 acima dele |
| ponta do USB-C | parede reta; tampão com aba de 1,0 por fora e puxador | a face inclina 1,2 mm em 10; o tampão fica rente a ela, com uma covinha para a unha embaixo | a aba subiria até 17,08 mm, dentro do raio da aresta de cima. Sobre a abertura ficam 0,93 mm de parede, e 1,15 na altura do topo do conector |
| encaixe | nenhum | o macho Garmin no meio do fundo, 3,1 mm abaixo dele | as cotas do chadkirby, até medir um suporte real |

O pé do chanfro fica nivelado de propósito. A primeira tentativa foi um
chanfro sempre a 45°, com largura variável. Nela, ao lado da faceta, o pé subia
de 7,15 para 11,65 mm em 14 mm de comprimento e virava um dente na lateral.
Com o pé nivelado, a lateral tem uma linha de cintura só, e o que muda é o
ângulo do chanfro: 45° nos módulos, cerca de 61° ao lado da faceta e 59° na
ponta de cima.

Medido no conceito:
- os sólidos saem válidos no CadQuery, com os raios: a tampa, a concha, as
  seis coberturas, os seis módulos, o tampão, os parafusos e o macho;
- com 1,0 mm de chanfro na ponta do USB-C, a face fica a 5,7° da parede e o
  raio do pé não se constrói; com 1,2, constrói;
- debaixo da faceta, o fundo dos bolsos fica 0,33 mm acima do `J101`, 0,62
  acima do `J102` e 1,19 acima do `U201`;
- nos chanfros, cada cobertura para 0,46 mm antes do raio de cima e 2,17
  depois do raio do pé.

Conferido no gerador em 2026-12-09, no passo 3, com as regras da caixa
montada:
- a tampa como capa funda passa nos parafusos (CC6) e no chicote dos painéis
  (CC15), e na ordem de montagem (CC7) desce até o plano de partição sem
  atravessar nada, nem o conector do USB-C;
- o tampão fica rente à face, com 0,25 mm de aperto por lado, e o corpo dele
  fica a 0,4 mm da boca (CX6);
- as teclas mais curtas param 0,4 mm abaixo da membrana (CX4), e os módulos
  ficam 0,9 mm acima do meio da rampa de 14,14 (CC4);
- o resultado: 19 regras cumpridas, 0 violadas na caixa e 2 a conferir. As
  duas a conferir são as vedações em aberto e as chapas finas que dependem
  das regras do serviço.

Ficam para depois: a CC14 com a tolerância do fornecedor do dono no lugar
dos 0,1 mm por lado, e o macho Garmin. Os dois vêm com as decisões da
[parte 13](#13--o-lado-de-fora-em-11-itens).

## 13 · O lado de fora, em 11 itens

Em 2026-12-09, com a placa fabricada e a tela na mão, o dono perguntou três
coisas: se a tela quebra, se a caixa com os painéis está boa, e se as teclas
e a luz dos LEDs podem ficar numa parte flexível, sem furo, contra a chuva. A
conversa virou uma lista de 11 itens, todos fora da placa. A análise junta:
- as medidas do gerador em andamento, que já desenha a caixa do
  [conceito](#o-conceito), com a face a 17,15 mm;
- três pesquisas na web, de preferência em fontes primárias, com o endereço
  de cada número;
- contas próprias, marcadas como estimativa.

Cada item termina numa recomendação. **O dono aprovou as recomendações no
mesmo dia, com duas mudanças:** o teclado e o tampão saem impressos em TPU
de várias cores, e o encaixe se acerta no suporte dele, com cupons
([as decisões](#as-decisões-dos-11-itens)). Nada está desenhado nem testado.

### A faixa entre a tela e a faceta

A placa põe as chaves logo abaixo da tela e o sensor de luz logo abaixo da
primeira chave. No gerador, com y crescendo da ponta de cima para a do USB-C:

| O que | y (mm) |
|---|---|
| fim do contorno da tela | 71,25 |
| fim do bolso da tela | 71,60 |
| furos das teclas, de 5,6 mm (chaves em y = 74,5, no passo de 13,4) | 71,70 a 77,30 |
| janelas dos LEDs, na linha das chaves | 73,25 a 75,75 |
| janela do sensor, sob a primeira tecla, com o rebaixo do disco | 80,40 a 85,40 |
| começo da faceta dos painéis | 87,85 |

**A tela termina a 0,45 mm dos furos das teclas.** A membrana de hoje não
sente isso, porque cola por cima da tampa, numa borda de 2,2 mm. Por dentro,
porém, não há borda. Um teclado prensado por dentro precisa de uma faixa de
vedação entre a tela e as teclas, e uma lente rente à face, de uma faixa de
cola em volta da tela. As duas caem nesses 0,45 mm, e por isso os itens 1, 2
e 5 se decidem juntos.

```mermaid
flowchart LR
    I1["1 · lente"] ---|"a faixa de 0,45 mm"| I2["2 · teclas"]
    I1 ---|"lente rente à face:<br/>a borda que os módulos ocupam"| I5["5 · painéis"]
    I2 --> I3["3 · LEDs"]
    I2 --> I4["4 · sensor"]
    I5 ---|"caixa estreita:<br/>menos lugar para a junta"| I8["8 · junta"]
    I7["7 · respiros"] ---|"a caixa vedada respira"| I8
    I8 --> I9["9 · parafusos"]
    I11["11 · material"] --> I8
    I11 --> I10["10 · encaixe Garmin"]
    I11 --> I6["6 · USB-C"]
```

### Item 1 · Lente sobre a tela

**Hoje.** O vidro da JDI fica colado sob o lábio de 0,8 mm por um anel de
fita de 0,2, com a janela aberta. A frente do aparelho é o polarizador, de
dureza 2H, e a ficha da tela pede cuidado com risco e com choque. A
LPM027M128C saiu de linha, e o dono tem uma.

**O que os outros usam.** Vidro quimicamente temperado: Gorilla Glass 3 no
Forerunner 255 ([Garmin](https://www.garmin.com.sg/products/wearables/forerunner-255-slate-grey/)),
Gorilla Glass DX no fēnix 6X Pro ([Corning](https://www.corning.com/gorillaglass/worldwide/en/products-with-gorilla-glass/wearables/garmin/fenix-6x-pro.html))
e Gorilla Glass no Wahoo ROAM v2 ([Wahoo](https://support.wahoofitness.com/hc/en-us/articles/7872367410962)).
Nenhum publica a espessura. Tudo indica vidro laminado na tela: no ROAM, ele
quase não sai sem quebrar a tela ([bike-magazin](https://www.bike-magazin.de/en/bike-computer/wahoo-elemnt-roam-repair-your-bike-sat-nav-yourself-less-easy-but-doable/)),
e no Edge 530 os dois se trocam juntos ([iFixit](https://www.ifixit.com/Guide/Garmin+Edge+530+LCD+Screen+Display+Replacement/148399)).

**A leitura ao sol.** Cada face de vidro sem antirreflexo reflete cerca de
4 %; com antirreflexo, menos de 0,5 % ([Newport](https://www.newport.com/n/broadband-multilayer-antireflection-coatings)).
A pesquisa estimou o contraste com o céu refletido na linha de visão pela
fórmula da [Planar](https://www.planar.com/media/98794/planar-optical-bonding-achieving-greater-legibility.pdf),
com o contraste de 40:1 da LPM027M128B tirado de uma fonte secundária:

| Montagem | Contraste estimado |
|---|---|
| polarizador nu, como hoje | cerca de 5:1 |
| lente sem antirreflexo, com vão de ar | cerca de 2,4:1 |
| lente com antirreflexo nas duas faces, com vão de ar | cerca de 4,4:1 |
| lente laminada com adesivo óptico, com antirreflexo | cerca de 17:1 |

- **O antirreflexo é obrigatório:** é ele que faz a lente com vão de ar quase
  não piorar a leitura.
- **Laminar em casa não compensa:** colar duas peças rígidas pede autoclave
  ([patente](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8920592)),
  as bolhas podem voltar ([Rotlex](https://rotlex.com/loca-vs-oca/)), e um
  erro perde a única tela.
- **O vão de ar não faz anéis de Newton:** eles só aparecem com o vão perto
  de 1 µm, e a lente nunca pode encostar na tela.
- **Vidro, e não policarbonato:** pelas contas da pesquisa, o vidro de 0,7 mm
  aguenta cerca de 1,6 vez a carga do de 0,55 e é 2,1 vezes mais rígido. O
  policarbonato de 1,0 mm dobra cerca de 10 vezes mais que esse vidro, risca
  e amarela sem estabilizante.
- **O vidro não barra o UVA:** o Gorilla Glass 3 passa mais de 91,5 % em
  380 nm ([ficha](https://www.orientdisplay.com/pdf/Corning-Gorilla-Glass-3.pdf)).
  O filme do polarizador já traz o absorvedor.

**A altura.** A tela não desce, porque o `U301` fica 0,24 mm abaixo dela
([a altura](#a-altura)). Sobre as cotas do gerador:

| Montagem | Face | Vão até a tela | O que pede |
|---|---|---|---|
| **A · lente sobre o lábio** | cerca de 18,0 mm, ou 18,2 com a lente 0,2 abaixo da borda | cerca de 1,1 mm | só a tampa. A lente, de cerca de 39 × 63 mm, cola num rebaixo da face, sobre o lábio. A fita da janela deixa de ser a vedação, e a tela pode ficar presa entre as espumas e o lábio, sem cola |
| B · lente no lugar do lábio | cerca de 17,05 mm, ou 17,25 com a lente 0,2 abaixo da borda | 0,2 mm | uma lente de cerca de 45 × 66 mm e uma faixa de cola de 1,2 mm em volta da tela inteira. Dos lados, ela só cabe sem os módulos do chanfro (item 5), ou a caixa cresce uns 3 mm. Do lado das teclas, elas se afastam de 1,2 a 1,4 mm do centro das chaves (item 2). Do lado esquerdo, a faixa passa sobre a saída das duas fitas da tela (regra CC13) |

**Compra.** Não há preço publicado para 5 a 20 peças de vidro sob medida. As
fábricas cobram o gabarito de corte, a tela de serigrafia e o preparo do
antirreflexo sem dizer quanto ([Saida](https://www.saidaglass.com/news/what-is-nre-cost-for-customize-glass-and-what-includes)).
O vidro se corta antes da têmpera ([Valley Design](https://valleydesign.com/gorilla-glass/)):
recortar uma janela pronta deixa a borda com a resistência de vidro comum. Na
AliExpress há películas de vidro sob medida e vidros de reposição do ROAM e
da DURA, todos sem medida no anúncio.

**Uma pista de tela de reserva.** O ROAM v1 tem tela de 2,7", 240 × 400 e 8
cores ([Wahoo](https://support.wahoofitness.com/hc/en-us/articles/115000485450)),
como a C. A da DURA não serve: tem 64 cores e toque ([BikeRadar](https://www.bikeradar.com/reviews/training/gps-computers/coros-dura-review)).
A AliExpress vende a tela do ROAM v1 com o vidro colado ([anúncio](https://pt.aliexpress.com/item/1005012309216245.html),
R$ 317,53 em 2026-12-09). Se for a mesma JDI, com as mesmas fitas, é uma
reserva já protegida. **Não conferido:** falta a foto das fitas ou o código
da tela.

**Recomendação.** Vidro aluminossilicato quimicamente temperado de
**0,7 mm**, cortado e chanfrado antes da têmpera, com antirreflexo nas duas
faces, camada antidigital por fora e serigrafia preta na borda, por dentro,
na **montagem A**:
- ela não depende dos painéis;
- deixa as teclas quase no centro das chaves e a tela sem cola;
- custa cerca de 0,85 mm de altura, e a face fica perto dos 18,2 de antes
  do conceito.

A montagem B só vale se o dono quiser manter os 17,2 mm e aceitar o que ela
pede. A compra é uma cotação de 20 peças com duas ou três fábricas, como
pedido de amostra, com o DXF. Na primeira prova impressa, uma película de
vidro sob medida serve de lente de teste.

### Item 2 · Teclas

**Hoje.** Uma tecla rígida sobre cada chave TS-1088R (260 gf, curso de
0,2 ± 0,1 mm), num furo de 5,6 mm, sob uma membrana de filme de 0,2 a 0,3 mm
colada num rebaixo de 0,4. Para a pilha de ± 0,24 mm nunca apertar a chave
sozinha, a tecla para 0,4 mm abaixo da membrana, o que dá curso morto sob o
dedo ([parte 2](#o-que-foi-conferido)). A tecla fica rente à face, ruim de
achar com luva, e quem veda é a cola.

**A proposta.** Um teclado de silicone de uma peça só, com as três teclas
salientes, preso por dentro. A aba em volta das teclas fica prensada entre a
tampa e um quadro impresso parafusado na tampa, com um cordão de vedação na
aba. O que os fabricantes pedem:
- membrana de cerca de 0,5 mm e paredes de apoio de cerca de 1 mm
  ([Mekoprint](https://images.nuernbergmesse.de/files/5dcad853-60f0-a4a9-ba73-f7867645ef38.pdf)),
  em silicone de 40 a 80 Shore A ([Diamond](https://www.diamondhmi.co.uk/wp-content/uploads/2025/10/Rubber-keypad-design-guide-2025.pdf));
- 0,3 mm ou mais entre a tecla e a borda do furo ([JWT](https://www.jwtrubber.com/news/silicone-keypad-design-rules-and-recommendations));
  num teclado vedado, os canais de ar ficam entre as teclas e não saem pela
  borda ([N&H](https://www.nh-technology.de/download/Design-Guide-Silicone-Rubber-Keypad.pdf));
- a aba comprimida contra a caixa, o que chega a IP67 ([Mekoprint](https://images.nuernbergmesse.de/files/5dcad853-60f0-a4a9-ba73-f7867645ef38.pdf)).

O que muda no uso:
- **Sem curso morto.** A membrana de silicone faz de 20 a 80 g, contra os
  260 da chave, e o êmbolo pode encostar na chave: uma pilha alta só levanta
  a tecla, sem apertar a chave. O toque fica em cerca de 280 a 340 g (conta
  da pesquisa).
- **Tecla saliente,** que se acha com luva.
- **Sem cola** na vedação das teclas.

**O ponto difícil.** O cordão do lado da tela precisa de cerca de 1,3 mm de
aba entre o bolso da tela e o furo, e hoje há 0,1. Com teclas de cerca de
3,5 mm de altura, largas de lado para a luva, e o centro delas 0,5 mm abaixo
do centro da chave, o furo começa em y = 72,95 e sobram 1,35 mm. O êmbolo
continua sobre a chave. Na montagem B da lente, o deslocamento sobe para 1,2
a 1,4 mm. **Só o desenho confirma** se o quadro passa pelas peças da placa
nessa faixa.

**Como fazer de 5 a 10.** Moldar em casa:
- **o molde,** impresso em resina (SLA), com pós-cura UV de 6 h em todas as
  faces, para a resina não inibir a cura do silicone ([Smooth-On](https://smooth-on.com/assets/pdf/Molding%20UV%20Cured%20Resin%20Best%20Practices%20Guide.pdf));
- **o silicone,** de platina, de 40 Shore A, como o Sorta-Clear 40 (60 min
  para trabalhar, desgaseificado, [Smooth-On](https://www.smooth-on.com/products/sorta-clear-40/)).

Os serviços de vacuum casting moldam PU, não silicone ([PCBWay](https://www.pcbway.com/rapid-prototyping/3d-printing/3d-printing-VC.html)).
Imprimir direto em silicone existe ([Formlabs Silicone 40A](https://formlabs.com/store/materials/silicone-40a-resin/)),
mas falta achar um serviço que o ofereça.

**Recomendação.** Teclado de silicone preto, prensado por dentro, com teclas
salientes de cerca de 3,5 mm de altura, deslocadas 0,5 mm. A membrana colada
de hoje fica de plano B, se moldar não for viável.

### Item 3 · LEDs

**Hoje.** Janelas de 1,5 mm (`D103` e `D104`) e de 2,5 mm (`D601`) na tampa,
entre as teclas, sob a membrana translúcida.

**Com o teclado.** Um silicone translúcido inteiro conduz a luz por dentro
dele: as teclas brilham em volta, e um LED acende a janela do outro (`D103` e
`D104` ficam a 3,5 mm um do outro). Os fabricantes resolvem com tinta opaca
por cima e janelas abertas a laser ([N&H](https://www.nh-technology.de/download/Design-Guide-Silicone-Rubber-Keypad.pdf))
e com blocos opacos de 1 mm entre os LEDs ([Mekoprint](https://images.nuernbergmesse.de/files/5dcad853-60f0-a4a9-ba73-f7867645ef38.pdf)).

**Recomendação.** O teclado em silicone **preto**, com as três janelas em
silicone transparente, vazado em duas etapas: primeiro as janelas, depois o
preto em volta, que cola nelas. O quadro impresso por baixo leva um canal por
LED, que conduz a luz e separa um LED do outro. A luz passa sem furo, como o
dono pediu.

### Item 4 · Sensor de luz

**Hoje.** Uma abertura de 3,0 mm com um disco transparente de 0,5 colado num
rebaixo de 5,0 × 0,6, fora da membrana, porque a membrana translúcida levaria
a luz dos LEDs ao sensor ([parte 3](#3--sensor-de-luz)). O campo de visão é de
cerca de ± 13°. A TI pede ± 35° ou mais e desaconselha guia de luz
([TI](https://ti.com/document-viewer/OPT3001/datasheet/optical-interface-sbos6814640));
para decidir a luz da tela, o campo estreito serve.

**Com o teclado preto,** o motivo da parte 3 some, porque o silicone preto
não conduz luz. A janela do sensor pode virar uma quarta janela transparente
no teclado, e a última colagem da frente sai. Para isso o teclado se estende
até o sensor, a cerca de 2 mm da faceta.

**Recomendação.** A janela do sensor no teclado, se o desenho couber com
0,9 mm até a faceta; senão, o disco de hoje, em vidro ou em PC com camada
dura.

### Item 5 · Painéis solares

**Hoje.** Seis módulos KXOB25-05X3F, cada um sob uma cobertura colada: dois
na faceta, abaixo das teclas, e dois em cada chanfro de 45°. Os 12 fios
passam por fendas na tampa até o `J103`. Os módulos do chanfro é que dão os
68 mm de largura: o canto de cima do bolso deles pede o vidro a 12,3 mm da
parede de fora.

**Quanto rendem.** Com os seis, um pedal de sol devolve de 23 a 46 min por
hora no consumo típico de cerca de 58 mW, e o modo econômico se sustenta
sozinho no sol ([13](../docs/13-placa-nova.md)). Sem sol, a célula 705050 de
2500 mAh dá cerca de 143 h. Os dois da faceta ficam deitados. Com o sol a 50°
de altura e o rumo da bicicleta variando, um módulo a 45° recebe em média
cos 45°, cerca de 71 %, do que recebe um deitado (conta minha, sem a luz
difusa): os dois da faceta dão cerca de 40 % do conjunto.

| Opção | Largura | Coberturas coladas | Fendas de fio | Devolvido por hora de pedal de sol |
|---|---|---|---|---|
| A · os seis, como hoje | 68 mm | 6 | 12 | 23 a 46 min |
| **B · só os dois da faceta** | cerca de 56 a 60 mm | 2 | 4 | cerca de 9 a 19 min (estimativa); o modo econômico deixa de se sustentar no sol |
| C · sem painel | cerca de 56 a 60 mm | 0 | 0 | nada |

A largura de B e C sai da célula de 50 mm e de onde passa a junta (item 8).

**Recomendação.** B. A caixa fica de 8 a 12 mm mais estreita e perde quatro
coberturas coladas, oito fendas e oito fios do chicote; fica cerca de 40 % do
sol. Sem os módulos, o chanfro não precisa mais de 10 mm, e o formato
aprovado muda: pede uma imagem nova do conceito para o dono aprovar.

### Item 6 · USB-C

**Hoje.** O `J101` (HRO TYPE-C-31-M-12) não veda. No conceito, um tampão de
TPU entra na abertura com 0,25 mm de interferência, rente à face inclinada,
com uma covinha para a unha ([parte 4](#4--usb-c), [o conceito](#o-conceito)).

**A pesquisa.** Como a água passa por dentro do receptáculo, quem veda é o
tampão contra a caixa. Uma vedação radial pede de 18 a 32 % de aperto numa
parede lisa ([Apple Rubber](https://www.applerubber.com/src/pdf/table-a-static.pdf)),
e o MJF sai com rugosidade de 10 a 25 µm ([Protolabs](https://protolabs.com/media/2u3dih2x/pa12-black-en-11_14_24.pdf)).
A tampa do Garmin Edge 1040 abria com a vibração até a Garmin mandar uma que
encaixa melhor ([fórum da Garmin](https://forums.garmin.com/sports-fitness/cycling/f/edge-1040-series/301782/weather-cap-charge-door-continues-to-open/1666497)).

**Recomendação.** Tampão de silicone de 40 Shore A, moldado como o teclado,
com dois anéis de aperto radial e uma aba de retenção; a parede da abertura
lixada; e uma alça presa por uma cabeça em T num bolso cego, com rebaixo, no
fundo, sem furo passante.

### Item 7 · Respiros do buzzer e do barômetro

**Hoje.** Três furos de 1,2 mm sob o buzzer e um de 1,5 mm sob o barômetro,
abertos para dentro da caixa ([parte 8](#8--buzzer-e-barômetro)).

**Por que a caixa precisa respirar.** Uma caixa fechada a 50 °C que a chuva
esfria a 15 °C fica cerca de 110 mbar abaixo da pressão de fora (288/323 de
1013 mbar), o mesmo que 1,1 m de coluna d'água: ela puxa água pela pior
vedação. A membrana de ePTFE passa ar e vapor e segura a água, o que iguala a
pressão e reduz a condensação ([Gore](https://www.gore.com/solutions-condensation-management)).

- **Buzzer:** respiro acústico. A Gore dá perda, a 1 kHz, abaixo de 0,1 dB
  nos de IP64 e de 0,4 a 1,4 dB nos de IP67 e IP68 ([Gore](https://www.gore.com/products/gore-acoustic-vents)).
  A perda na frequência do buzzer se mede.
- **Barômetro:** respiro de pressão, de vazão alta. Com cerca de 50 ml de ar
  dentro, um respiro da classe VE8 (282 ml/min a 70 mbar) iguala a pressão em
  cerca de 0,7 s, e um da classe VE7 (25 ml/min), em cerca de 8 s
  ([ficha da Gore](https://www.gore.com/sites/default/files/resources/pdf/2026-11/gore-ptv-adhesive-series-datasheet-en.pdf)):
  numa descida de 1 m/s, 8 m de atraso na altitude. A Bosch pede o gel do
  BMP585 protegido por tela ou canal, e sem luz direta ([Bosch](https://www.bosch-sensortec.com/media/boschsensortec/downloads/handling_soldering_mounting_instructions/bst-bmp585-hs001.pdf)).
- **Onde comprar:**
  - os acústicos (GAW) e os de pressão (PE) da Gore, só pela Gore;
  - o adesivo VE80308, de 3,3 × 7,6 mm, na RS (código 283-6170);
  - a pesquisa não achou Gore na DigiKey nem na Mouser;
  - a AliExpress tem adesivos de ePTFE que dizem IP68 sem dizer o ensaio.

**Recomendação.** As duas membranas por dentro, como a parte 8 já pedia:
acústica de IP67 no buzzer e de pressão de vazão alta no barômetro. Na prova,
membranas da AliExpress, com imersão, o som medido e a altitude comparada; na
versão final, Gore. Os furos de 1,2 mm do buzzer passam a 1,5, o mínimo da
JLC3DP (item 11).

### Item 8 · Junta da linha de partição

**Hoje.** O conceito tem a partição num plano só, a 5,65 mm, e nada
desenhado nela. A [parte 10](#10--fechamento) recomendava, para a caixa de
FDM, um cordão de silicone de 1,0 mm comprimido 25 % numa canaleta de
1,2 × 0,8, e seis parafusos.

**O que muda em pó.** Um anel de vedação de face pede canaleta com 19 a 33 %
de aperto e assento de 0,4 a 0,8 µm ([Apple Rubber](https://www.applerubber.com/src/pdf/table-a-static.pdf),
[Marco](https://www.marcorubber.com/o-ring-groove-design-face-seal.htm)).
Num cordão de 1,5 mm, o aperto é de 0,34 a 0,45 mm, da ordem da tolerância
do MJF (item 11), e a peça sai com 10 a 25 µm; o de 1,0 mm fica ainda mais
justo. Duas juntas toleram mais:

| Junta | Compressão | Fonte |
|---|---|---|
| espuma de silicone de células fechadas, cortada em anel, de cerca de 1,6 mm | 25 a 35 %, com menos de 10 psi a 25 % | [Rogers](https://rogerscorp.com/blog/2025/the-mechanics-of-enclosure-seal-design-gap-spacing-cfd-and-compressibility) |
| cordão de silicone formado no lugar, curado na canaleta | 15 a 45 %, ocupando 60 a 75 % da canaleta | [Henkel](https://dm.henkel-dam.com/is/content/henkel/brochure-worldwide-sealing-guidelines-cured-in-place-gaskets-print-en) |

As duas vão num macho e fêmea: um ressalto de uma peça entra na canaleta da
outra e comprime a junta até o batente, nylon contra nylon. Quem fixa o aperto
é o batente, e não o torque dos parafusos nem a rigidez da tampa. É o desenho
da Hammond 1554C, de 120 × 65 × 40 mm, com quatro parafusos e IP66
([Hammond](https://media.onlinecomponents.com/productfiles/mf-ham/1958993627795749c-1554.pdf)).

**Onde a canaleta cabe.** Ela pede cerca de 1 mm de parede de cada lado
([Materialise](https://www.materialise.com/en/industrial/3d-printing-materials/pa12-mjf)),
e a parede da caixa tem 2,0: na linha de partição, a parede engrossa para
dentro, até cerca de 4 a 4,5 mm. Na caixa de 68 há cerca de 7 mm entre a
parede e a célula. Numa caixa estreita (item 5), a célula de 50 mm fica
rente à parede, e há dois caminhos:
- a caixa fica com cerca de 60 mm, com a junta na altura da célula;
- a partição sobe para cima da célula, e a caixa fica com cerca de 56 mm. A
  partição passa então pela abertura do USB-C, que começa em z = 9,08, e
  pede um degrau nessa ponta.

**Recomendação.** Macho e fêmea com batente e espuma de silicone de células
fechadas cortada em anel; o cordão formado no lugar fica de alternativa. Um
cupom de junta, uma caixinha impressa com o mesmo perfil, vai no primeiro
pedido, para o teste de imersão antes da caixa.

### Item 9 · Parafusos

**Hoje.** Quatro M2 nos cantos, a 6,5 mm das bordas, que entram por baixo,
pelo fundo, em bossas que descem da tampa. O furo de cada um atravessa o
fundo e precisa de vedação ([a terceira passada](#a-terceira-passada-os-cantos-a-vedação-e-os-parafusos)).

**A pesquisa.** Numa junta que depende do aperto dos parafusos, a Henkel os
quer a cerca de 7 a 10 mm um do outro, para um M2 ([Henkel](https://dm.henkel-dam.com/is/content/henkel/brochure-worldwide-sealing-guidelines-cured-in-place-gaskets-print-en)).
Com quatro a cerca de 93 mm, quem segura o aperto é o batente do item 8.
Para os furos, o melhor é a junta passar por dentro de cada bossa: a bossa
fica do lado de fora da vedação, e o furo não precisa de nada. A alternativa
é um parafuso com anel sob a cabeça, como o Seelskrew M2 ([APM](https://apmhexseal.com/?p=1308)),
que pede assento liso.

**Recomendação.** A junta por dentro das quatro bossas, sem vedação nos
parafusos. Dois parafusos a mais, no meio dos lados longos, só se o cupom ou
a primeira caixa vazarem ali; na caixa estreita, eles disputam lugar com a
célula.

### Item 10 · Encaixe Garmin

**Hoje.** O macho do conceito usa as cotas do chadkirby, até medir um
suporte real ([o encaixe](#o-encaixe-garmin)).

**A pesquisa.** A Garmin não publica o desenho. As duas fontes abertas com
cotas ficam a 0,6 mm uma da outra nas pontas, e a página da Kapy repete as
duas (a tabela de [o encaixe](#o-encaixe-garmin) foi corrigida nesse ponto).
Um suporte de nylon impresso não mostrou desgaste depois de alguns meses
([road.cc](https://road.cc/content/review/140422-raceware-direct-garmin-1000-mount)).
A HP sugere 0,4 mm de folga entre peças ([HP](https://www.hp.com/us-en/printers/3d-printers/learning-center/how-to-design-3d-print-model.html)),
e a espessura da aba, se ficar no eixo Z da máquina, varia de ± 0,34 a
± 0,42 mm na HP 5600 ([HP](https://h20195.www2.hp.com/v2/getpdf.aspx/4AA8-5029ENW.pdf)).

**Recomendação.** As seis medidas de um suporte real, como já previsto, e
cupons do macho no primeiro pedido:
- pontas de Ø 28,0, 28,3 e 28,6 mm;
- abas de 1,4, 1,5, 1,6 e 1,75 mm;
- em PA11 e em PA12, na mesma orientação da caixa.

O teste é em dois ou três suportes (o original e cópias), com imersão e
queda.

### Item 11 · Material e serviço

**Hoje.** Decidido em 2026-10-27: nylon MJF ou SLS num serviço; falta qual.

| Na HP MJF | PA12 | PA11 |
|---|---|---|
| tração | 54 MPa | 54 MPa |
| alongamento na ruptura, XY / Z | 18 / 10 % | 40 / 25 % |
| impacto Izod com entalhe, XY / Z | 4,5 / 4,4 kJ/m² | 7,0 / 4,5 kJ/m² |
| tolerância de 50 a 80 mm, XY / Z | ± 0,30 / ± 0,60 mm | ± 0,44 / ± 1,18 mm |
| ficha | [PA12](https://h20195.www2.hp.com/v2/getpdf.aspx/4AA8-5029ENW.pdf) | [PA11](https://h20195.www2.hp.com/v2/getpdf.aspx/4AA8-5027ENW.pdf) |

- **Água:** a HP diz que o PA12 veda sem pós-processo, e num ensaio uma
  parede de 0,7 mm segurou 0,4 MPa ([estudo](https://pmc.ncbi.nlm.nih.gov/articles/PMC6120015/)).
  Com 1,5 a 2,0 mm sobra parede; o risco está nas juntas.
- **Sol:** em 750 h de xenônio, o PA12 MJF tingido caiu de 44,9 para
  31,4 MPa e de 12,9 para 2,5 % de alongamento, e desbotou
  ([MDPI](https://www.mdpi.com/1996-1944/18/19/4478)). Não há ensaio de UV
  do PA11 em pó. As abas do encaixe ficam na sombra; um verniz com
  absorvedor de UV na face é hipótese a medir.
- **JLC3DP:** PA12 e PA11 da HP, em preto ou cinza; ± 0,3 mm até 100 mm;
  parede acima de 1,0 mm e furo de 1,5 mm ou mais ([JLC3DP](https://jlc3dp.com/capabilities/3d-printing-service/multi-jet-fusion)).
  A JLC3DP é do grupo da JLCPCB, cuja placa já chegou ao Brasil. Quatro
  pontos da caixa ficam fora dessas regras ou no limite:
  - o lábio de 0,8 sobre a tela;
  - os 0,4 mm de tampa sob o rebaixo da membrana, na ponta da tela;
  - os furos de 1,2 do buzzer;
  - as janelas de 1,5 dos LEDs.
- **Custo** (conta da pesquisa sobre os STL de hoje, 26,4 cm³): cerca de
  US$ 8 por conjunto em PA11, sem tingimento, frete e impostos. Fora do
  Remessa Conforme, o imposto de importação é de 60 %, mais ICMS de 17 a 20 %
  ([Receita Federal](https://www.gov.br/receitafederal/pt-br/assuntos/aduana-e-comercio-exterior/manuais/remessas-postal-e-expressa/preciso-pagar-impostos-nas-compras-internacionais/quanto-pagarei-de-imposto)).

**Recomendação.** MJF em PA11 tingido de preto, sem alisamento a vapor, na
JLC3DP: as abas do encaixe e as quedas pedem o alongamento do PA11, e a junta
do item 8 aceita a tolerância maior. O primeiro pedido é de prova: dois
conjuntos, os cupons do encaixe em PA11 e PA12, o cupom da junta e o molde
do teclado. Os 5 a 10 conjuntos vêm depois dos testes. O alisamento a vapor
(Craftcloud, Xometry ou Shapeways) só entra se o cupom vazar.

### As decisões dos 11 itens

Decididas pelo dono em 2026-12-09, depois da análise.

| Item | Recomendação | Decidido em 2026-12-09 |
|---|---|---|
| 1 · lente | vidro temperado de 0,7 mm com antirreflexo e borda preta, sobre o lábio (montagem A, face perto de 18 mm) | **como recomendado** |
| 2 · teclas | teclado de silicone preto prensado por dentro, teclas salientes de cerca de 3,5 mm de altura deslocadas 0,5 mm | **prensado por dentro, mas impresso em TPU de várias cores, numa peça só** |
| 3 · LEDs | janelas de silicone transparente no teclado preto | **janelas de TPU translúcido, impressas com o teclado** |
| 4 · sensor | janela no teclado, se couber; senão, o disco | **como recomendado, em TPU translúcido** |
| 5 · painéis | só os dois da faceta | **como recomendado** |
| 6 · USB-C | tampão de silicone com alça presa em T | **tampão impresso em TPU, com a alça presa em T** |
| 7 · respiros | ePTFE: acústico no buzzer, de pressão de vazão alta no barômetro | **como recomendado** |
| 8 · junta | macho e fêmea com batente e espuma de silicone | **como recomendado** |
| 9 · parafusos | junta por dentro das bossas, sem vedação neles | **como recomendado**; em 2026-12-10, a torre do canto esquerdo do USB-C passou para dentro da junta, com parafuso de vedação ([o redesenho](#o-redesenho-no-gerador-2026-12-10)) |
| 10 · encaixe Garmin | as seis medidas de um suporte real e os cupons | **os cupons, provados no suporte do dono, sem paquímetro** |
| 11 · material | MJF PA11 preto na JLC3DP, com um primeiro pedido de prova | **o fornecedor é do dono; o material e o pedido de prova, como recomendado** |

### O teclado em TPU impresso

O dono prefere não moldar silicone. O teclado sai de uma impressora de vários
filamentos, com o corpo preto e as janelas translúcidas na mesma peça, e o
tampão do USB-C também sai em TPU. Isso muda três pontos do desenho:
- **Vedação contra toque.** TPU impresso com uma ou duas camadas fica poroso
  ([parte 2](#2--teclas-membrana-e-leds)), e os TPUs de impressão, de cerca de
  85A a 95A, são de 8 a 25 vezes mais rígidos que o silicone de 40A (pela
  relação de Gent entre dureza Shore e módulo). A membrana em volta de cada
  tecla fica entre os dois: grossa, ela veda mas endurece o toque; fina, ela
  dobra fácil mas pode vazar. Do lado da tela, ela só tem 1,35 mm para ser
  larga. Uma impressão de prova do teclado sozinho, com teste de imersão e o
  toque medido, acha o ponto antes da caixa.
- **Luz:** o TPU translúcido impresso sai leitoso. Nos LEDs isso ajuda, porque
  a janela acende inteira; no sensor, a leitura em lux muda e pede um fator
  de calibração no firmware.
- **Impressora:** dois TPUs na mesma peça pedem uma impressora que troque de
  bico ou de ferramenta; quem imprime confirma.

### O STEP do encaixe

O dono lembrou de um STEP do encaixe. No projeto e nas pastas dele não há
nenhum: a busca de 2026-12-09 passou pelo disco F: inteiro e pelas pastas do
usuário, e não terminou em D: e E:. Na web, um modelo do Thingiverse, o
"Garmin Quarter Turn Mount Plate", traz um STEP medido com paquímetro em dois
Edge usados, segundo o [STLFinder](https://www.stlfinder.com/model/garmin-quarter-turn-mount-plate-HIC0Ap4Y/1311493),
mas a página dele não abriu daqui. Sem paquímetro, quem decide é o cupom: o
macho que entra e trava firme no suporte do dono.

### O primeiro pedido: as peças de prova

Desenhadas em 2026-12-09 pelo [`cupons.py`](caixa/cupons.py), que confere
cada peça de volta no sólido e grava os STL em [`caixa/cupons/`](caixa/cupons/).
**Nada foi impresso.** Cada peça responde uma pergunta que o desenho não
responde.

![As peças de prova: os 12 machos do encaixe, a caixinha da junta com o anel de espuma e a tampa virada, e a tampa do teclado montada, com o teclado e o quadro ao lado](../docs/img/hardware/gnssbike-3d-cupons.png)

| Peça | Arquivos | Material | Qtd. |
|---|---|---|---|
| macho Garmin | `garmin-<ponta>-<aba>.stl`, 12 tamanhos: pontas de Ø 28,0, 28,3 e 28,6, abas de 1,4, 1,5, 1,6 e 1,75 | PA11 e PA12, com o eixo do macho no Z da máquina, como a caixa | 12 de cada |
| caixinha da junta | `junta-concha.stl`, `junta-tampa.stl` (tampa A) | PA11 | 1 |
| anel da junta | `junta-espuma.dxf`, anel de 2,0 mm | espuma de silicone de células fechadas de 3,2 mm (1/8"), cortada | 2 |
| tampa do teclado | `teclado-tampa.stl` (tampa B, na mesma concha) | PA11 | 1 |
| teclado | `teclado-preto.stl` e `teclado-translucido.stl`, no mesmo referencial | TPU preto e TPU translúcido, numa impressora de dois bicos ou de troca de ferramenta, deitado no fundo, sem suporte | 1 |
| quadro e pinos | `teclado-quadro.stl`, `teclado-pinos.stl` (3 num galho) | PA11 | 1 |
| parafusos | — | M2 × 8 autoatarraxante de cabeça panela (3), M2 × 8 de vedação, com anel sob a cabeça (1), e M2 × 5 (2) | 6 |

Os números que o script confere:
- **Encaixe:** o corpo do macho tem Ø 24,9 e 3,0 mm de altura, como o do
  chadkirby. A aba tem 10,5 mm de largura, entre lados paralelos. A aba mais
  grossa deixa um vão mais estreito sob ela para o lábio do suporte: de
  1,6 mm, com a aba de 1,4, a 1,25 mm, com a de 1,75.
- **Junta:** desde 2026-12-10 o cupom usa as medidas e o caminho da junta
  da própria caixa; até então a espuma era de 1,6 num canal de 2,4. A
  canaleta tem 2,2 × 3,5 mm, e o ressalto tem 1,4 de largura e 1,26 de
  altura. O ressalto aperta a espuma de 3,2 até 2,24 mm, ou 30 %, e o
  batente de nylon na borda de fora fixa esse aperto. Com a tolerância do
  MJF em z na canaleta e no ressalto (± 0,59 mm em quadratura), o aperto
  fica entre 11 e 49 %. Três bossas descem em poços murados, e o caminho da
  junta contorna cada poço por dentro, com 1,0 mm de parede e curvas de
  raio 2,5. A quarta fica dentro da junta, como a do canto esquerdo do
  USB-C na caixa, e leva o parafuso de vedação.
- **Teclado:**
  - **Posições:** as teclas, as janelas do `D103`, do `D104` e do `D601` e a
    do sensor de luz ficam onde a placa as põe.
  - **Furos e aba:** a capa tem 4,6 × 3,5 mm e sai 1,0 mm da face. O furo
    tem 0,3 mm de folga em volta e começa a 1,35 mm da borda da tela.
  - **Membranas:** cada tecla tem a sua (0,6, 0,8 e 1,0 mm) e o lado da tela
    vira dobradiça.
  - **Quadro:** o friso aperta a borda da manta 0,3 mm contra a tampa.
  - **Pinos:** cada pino tem 2,35 mm da chave à manta, numa guia de 2,5 e
    com a cabeça num alojamento de 3,5, como na caixa (2,3 e 3,4 até
    2026-12-10).
  - **Conferências:** as oito peças montadas não se cruzam, e o teclado de
    TPU imprime sem suporte.

Os testes, na ordem:
1. **Encaixe.** Cada macho, no suporte original e nas cópias:
   - **Ajuste:** vale o menor que gira 1/4 de volta com estalo firme e sem
     folga, que não sai ao sacudir. Compare o PA11 com o PA12.
   - **Orientação:** com o cupom travado, a seta tem de apontar para a frente
     da bicicleta. Se apontar para o lado, o macho gira 90° na caixa.
2. **Junta.** Corte o anel, ponha-o na canaleta e um lenço de papel seco
   dentro. Feche com os três M2 × 8 nas torres de fora e o de vedação na
   torre de dentro da junta, e mergulhe pelo menos 30 cm por 30 min (o IPX7
   pede 1 m). A borda de fora da tampa tem de assentar no
   batente sem fresta. O lenço tem de sair seco.
3. **Teclado.**
   - **Montagem:** cole três TS-1088R nas marcas do suporte da concha. Monte
     o teclado na tampa B, os pinos e o quadro (dois M2 × 5), e feche na
     concha com outro anel.
   - **Toque:** aperte cada tecla. A membrana que der o melhor toque, com o
     clique da chave, vai para a caixa.
   - **Luz:** antes de fechar, ponha uma lanterna sob cada canal do quadro.
     A janela de cima tem de acender, e as vizinhas não.
   - **Água:** repita o mergulho do teste 2. Se só o teclado vazar, a junta
     já está provada.

### O redesenho no gerador (2026-12-10)

O gerador desenha agora a caixa com as 11 decisões, e ela passa nas regras
dos sólidos. **Nada foi impresso.**

| | | |
|---|---|---|
| ![A caixa de 2026-12-10 vista de frente: a lente sobre a tela, as três teclas com as janelas dos LEDs entre elas, a janela do sensor de luz e a faceta com os dois módulos solares](../docs/img/hardware/gnssbike-3d-caixa-frente.png) | ![A caixa aberta, sem a tampa: na concha, a tela deitada sobre a placa, as três teclas, o módulo de rádio e o USB-C com o tampão](../docs/img/hardware/gnssbike-3d-caixa-aberta.png) | ![A caixa em vista explodida: a tampa, com a lente, as teclas e a faceta, erguida sobre a concha com a placa e o tampão do USB-C](../docs/img/hardware/gnssbike-3d-caixa-explodida.png) |
| *De frente: a lente rente à face, o teclado e a faceta com os dois módulos* | *Aberta, sem a tampa: a tela deitada sobre a placa, na concha* | *Explodida: a tampa sobre a concha* |

A montagem dela, em 31 passos, está animada no [13](13-montagem-da-caixa.md#animação).

| Item | Como ficou |
|---|---|
| Tamanho | **60,2 × 111 × 18 mm**. A largura é a da opção C do dono, com a área ativa da tela no meio da caixa (a placa fica 3,07 mm à esquerda do meio). O comprimento cresceu para a junta (abaixo) |
| 1 · lente | vidro de 0,7 sobre fita de 0,15, num rebaixo de 0,85 da face, rente a ela; borda preta 1,4 mm além da janela; o lábio sob a lente fica com 0,8 |
| 2 a 4 · teclado | manta de TPU de 1,0 em L, prensada contra a tampa pelo friso de um quadro de PA11 com dois M2 × 5; três capas de 4,6 × 3,5, 1,0 acima da face e 0,5 além das chaves; membranas de 0,6, 0,8 e 1,0; um pino de 2,0 solto no quadro entre a manta e cada chave; janelas de TPU translúcido sobre o `D103`, o `D104`, o `D601` e o `U505`, cada uma sobre um tubo de luz do quadro |
| 5 · painéis | os dois módulos da faceta; os quatro dos chanfros saíram |
| 6 · USB-C | tampão de TPU rente à face, com dois anéis de 0,3 × 0,5 e a alça presa em T numa fenda do fundo |
| 7 · respiros | ePTFE adesivo sobre os furos do buzzer e do barômetro, num rebaixo de 0,4 por dentro |
| 8 · junta | espuma de silicone de 3,2 × 2,0 num canal de 2,2 × 3,5, apertada 30 % pela língua da tampa até o batente. Com a tolerância do MJF em z na canaleta e na língua (± 0,59 em quadratura), o aperto fica entre 11 e 49 %. Com a espuma de 1,6 do cupom de 2026-12-09, a mesma tolerância levaria o aperto para fora da faixa de 10 a 50 % |
| 9 · parafusos | três torres fora da junta, que desvia por dentro delas com curvas de raio 2,5; a do canto esquerdo do USB-C fica dentro dela, com parafuso de vedação (abaixo) |
| 10 · encaixe Garmin | o macho no meio do fundo, com as medidas do meio dos cupons (pontas de 28,3, abas de 1,5) até o dono escolher o dele |

**A torre vedada.** A junta por dentro das quatro torres, como o item 9
recomendava, não coube no canto esquerdo do USB-C. A borda esquerda da placa
passa a 3,5 mm do centro daquela torre, e a língua da tampa, no desvio da
junta em volta dela, chega a 5,8 mm do centro. Mais comprimento de caixa não
resolve, porque o aperto é na largura. Em 2026-12-10 o dono escolheu a
alternativa do item 9 só para essa torre: ela fica dentro da junta, com
bossa de 4,5, e o parafuso dela é de vedação, com anel sob a cabeça num
assento liso, como o Seelskrew M2. As outras três ficam fora da junta, sem
vedação. O cupom da junta tem a mesma torre e o mesmo parafuso.

**O comprimento.** A face de dentro da língua fica a 3,0 mm da pele em
toda a volta, e a tampa desce com ela na montagem. Para a língua passar livre
da ponta da placa (0,76 mm), dos cantos da tela (0,32) e do `J101` (0,30), a
caixa cresceu de 107,4 (a primeira passada da opção C) para 111 mm: 2,34 na
ponta de cima e 1,26 na do USB-C, onde a placa fica a 1,76 da parede. A
boca do `J101` ficou 1,2 mm para dentro da face de dentro da parede, e a
capa de um cabo entra 3,3 mm na abertura até ela, contra cerca de 2,0 antes.
A abertura tem o tamanho da capa da USB-IF (12,35 × 6,5), mas um cabo de
capa maior perto da ponta não assenta: os cabos do dono vão para o teste de
bancada.

**As regras.** O `caixa_cad.py` cumpre 19 regras, nenhuma violada na caixa,
deixa 4 a conferir e grava os arquivos para imprimir. A única violada é da
placa: o plugue do `J102` sobre o `R114` e o `R606`
([parte 11](#11--a-caixa-montada-em-sólidos)). O
`dry_run_caixa.py` cumpre 12 regras, nenhuma violada, e deixa 1 sem medir,
a da bancada. A CX6 media a boca do `J101` contra um máximo de 1,0 mm da
parede, um limite do tempo do entalhe de 10 × 4,2, quando a capa não
entrava. Desde 2026-10-26 a abertura tem o tamanho da capa, e a regra passou
a medir quanto a capa entra.

### A ordem agora

1. O primeiro pedido, com as peças de prova acima, no fornecedor do dono.
   Desde 2026-12-10 elas têm a junta da caixa: a espuma de 3,2 e a torre
   vedada.
2. Feito em 2026-12-10: a animação e o [13](13-montagem-da-caixa.md)
   mostram a montagem da caixa nova, em 31 passos.
3. As medidas que as peças de prova escolherem (a membrana, o macho Garmin,
   o comprimento do pino) entram no gerador. A tolerância parte das fichas
   da HP até o fornecedor do dono dar a dele.
