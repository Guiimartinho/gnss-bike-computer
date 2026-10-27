# 12 · Revisão da caixa, parte por parte

Pedido do dono em 2026-10-18: reanalisar a caixa uma parte de cada vez, para
ver se a placa, a célula e o resto batem com ela, a começar pelos encaixes dos
painéis contra a água, as três teclas, o sensor de luz e o USB-C. **Nada foi
impresso.** Cada parte diz o que o gerador ([`caixa/make_caixa.py`](caixa/make_caixa.py))
desenha, o que o dry run ([`caixa/dry_run_caixa.py`](caixa/dry_run_caixa.py))
mede, o que foi conferido com a ficha da peça, o que mudou e o que fica para o
dono decidir.

**Nesta página:** [Resumo](#resumo) · [1 · Painéis solares](#1--painéis-solares) · [2 · Teclas, membrana e LEDs](#2--teclas-membrana-e-leds) · [3 · Sensor de luz](#3--sensor-de-luz) · [4 · USB-C](#4--usb-c) · [5 · Tela e janela](#5--tela-e-janela) · [6 · Célula](#6--célula) · [7 · Placa na caixa](#7--placa-na-caixa) · [8 · Buzzer e barômetro](#8--buzzer-e-barômetro) · [9 · Antenas](#9--antenas) · [10 · Fechamento](#10--fechamento) · [11 · A caixa montada em sólidos](#11--a-caixa-montada-em-sólidos) · [12 · Altura, formato e o encaixe Garmin](#12--altura-formato-e-o-encaixe-garmin)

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
| 12 · Altura, formato e encaixe Garmin (2026-10-27) | **conceito aprovado; o gerador ainda é o de hoje** | o lado de fora em sólidos (`conceito.py`), aprovado pelo dono: face a 17,15 mm, chanfro contínuo de pé nivelado, raios, partição num plano só, faceta de 0,9 e o macho Garmin; nylon MJF ou SLS num serviço | o redesenho no gerador; as seis medidas de um suporte de guidão real; qual serviço |
| 11 · A caixa montada (2026-10-26 e 2026-10-27) | **pronta para a primeira prova**; 19 regras em sólidos cumpridas, com a ordem de montagem, os ajustes no pior caso, o chicote dos painéis e a vedação da caixa fechada | STL no sistema certo; caixa de 68 com chanfro de 9,5; faceta à parte; tampão de TPU no USB-C; nervuras da 705050; M2 × 8 e M2 × 6; bolso só da JDI, com abas; placa 0,7 mm à esquerda e tela 0,7 à direita; a tela liga na placa antes da tampa, sobre quatro espumas; as pontas dos chanfros fechadas; os parafusos da tampa por baixo | o `J102` na montagem da placa, que já foi fabricada; a junta da partição, os furos do fundo e a vedação dos parafusos; o encaixe do suporte da bicicleta, no fundo |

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

No mesmo dia o dono mandou a placa para a fábrica, comprou as peças e pediu
certeza nas medidas antes de imprimir. A segunda passada mediu o que a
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

A Garmin não publica as cotas do encaixe de 1/4 de volta, e as duas fontes
abertas não batem:

| Fonte | O macho, do lado do aparelho |
|---|---|
| [`outer.scad` de chadkirby](https://github.com/chadkirby/quarter-turn-mount), um suporte de guidão em OpenSCAD com o macho de referência | corpo de Ø 24,9 × 3,0 e duas abas de 1,5 × 11 mm, com Ø 28,6 de ponta a ponta. A fêmea tem lábio de 1,25 com furo de Ø 26 sobre uma cavidade de Ø 30 |
| [Kapy CAD](https://kapycad.com/en/learn/standards/garmin-quarter-turn), medido numa unidade | 20 a 24 mm de ponta a ponta; abas de 1 a 1,5 mm |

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
   primitivas novas nas duas versões dele;
4. o macho Garmin no fundo, com as medidas do suporte real, e a peça de
   prova;
5. as 16 regras, a animação e os documentos de novo.

### O conceito

O primeiro passo do redesenho, feito em 2026-10-27 para o dono aprovar o
formato, e **aprovado por ele no mesmo dia**. O [`conceito.py`](caixa/conceito.py) desenha o lado de fora da caixa
em sólidos de CadQuery, sobre as cotas da caixa de hoje e da placa fabricada,
e o mostra ao lado da caixa atual no mesmo ângulo. **É só o lado de fora:** o
gerador, as 16 regras e a animação ainda são os da caixa de hoje.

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

A conferir quando o gerador for refeito (passo 3):
- a tampa como capa funda: a ordem de montagem (CC7), os parafusos (CC6) e o
  chicote dos painéis (CC15). Quando a tampa desce, a saia abaixo da abertura
  do USB-C passa rente à boca do conector e pede um rebaixo de 0,2 mm por
  dentro;
- o aperto do tampão numa parede de 0,93 a 2,0 mm, no lugar dos 2,0 de hoje;
- as teclas 0,7 mm mais curtas e os módulos na rampa do chanfro de 10 mm
  (CC4);
- as 16 regras, com a tolerância do serviço no lugar da de FDM;
- o macho, com as seis medidas e a peça de prova.

