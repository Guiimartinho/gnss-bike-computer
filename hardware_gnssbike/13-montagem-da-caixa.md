# 13 · Montagem da caixa, passo a passo

A ordem de montagem do aparelho, com a animação inteira, uma imagem 3D por
passo, as peças e os materiais, e o procedimento para fixar e vedar os
painéis solares. Esta página mostra a caixa de 2026-12-10, de
60,2 × 111 × 18 mm, com as 11 decisões do lado de fora
([12, o redesenho](12-revisao-da-caixa.md#o-redesenho-no-gerador-2026-12-10)).
O `caixa_cad.py` mediu a caixa montada em sólidos de CAD, peça por peça, com
cada componente da placa no tamanho real e cada ajuste no pior caso do MJF e
da tolerância das peças compradas. A ordem de montagem também foi medida
(regra CC7): cada peça percorre o caminho dela até o lugar. As regras estão na
[parte 11 da revisão](12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos).
**Nada foi impresso nem montado ainda.**

**Nesta página:** [Animação](#animação) · [Peças e materiais](#peças-e-materiais) · [Parte 1 · a tampa, na bancada](#parte-1--a-tampa-na-bancada) · [Parte 2 · na concha](#parte-2--na-concha) · [O chicote dos painéis](#o-chicote-dos-painéis) · [Fixar e vedar os painéis](#fixar-e-vedar-os-painéis) · [Prova de água](#prova-de-água) · [O que ainda falta](#o-que-ainda-falta)

> [!IMPORTANT]
> **A tela liga na placa antes de a tampa fechar.** As fitas da tela têm
> 11,5 mm e o atuador de cada conector fica embaixo do vidro. Por isso a
> tela não pode ir colada na tampa: ela fica em pé sobre a borda esquerda da
> placa, as fitas entram no `J401` e no `J402`, e ela deita sobre quatro
> espumas. Só então a tampa desce, com a fita adesiva em anel que prende a
> tela por baixo dela.
>
> **A tampa e a placa ficam ligadas pelo chicote dos painéis.** Os dois
> painéis vão na faceta da tampa, e o chicote deles termina no `J103`, por
> baixo da placa. Por isso a tampa sai da bancada com o teclado e o chicote
> prontos, fica deitada ao lado da concha enquanto o resto se monta, e no fim
> vira por cima, como a página de um livro.

## Animação

![A montagem inteira, da tampa na bancada à caixa fechada](../docs/img/hardware/montagem/montagem.gif)

As imagens, a animação e os arquivos para imprimir saem de dois programas.
Os dois só valem quando a montagem inteira passa nas regras do `caixa_cad.py`:
- **Imagens e animação:** [`caixa/animacao.py`](caixa/animacao.py).
- **Arquivos para imprimir:** [`caixa/caixa_cad.py`](caixa/caixa_cad.py).

```mermaid
flowchart LR
    subgraph T["parte 1 · a tampa, na bancada"]
        T1["1-4 · módulos, cobertura<br/>e lente"] --> T2["5-9 · teclado, pinos<br/>e quadro"]
        T2 --> T3["10-12 · chicote dos painéis<br/>e ZHR-4"]
        T3 --> T4["13 · fita adesiva<br/>da janela"]
    end
    subgraph P["parte 2 · na concha"]
        P1["14-16 · tampa ao lado,<br/>ePTFE e célula"] --> P2["17-20 · J103, placa,<br/>parafusos e bateria"]
        P2 --> P3["21-25 · espumas e tela<br/>ligada e deitada"]
        P3 --> P4["26 · anel da junta"]
    end
    T4 --> P1
    P4 --> F["27-29 · tampa virada<br/>e parafusos"]
    F --> U["30-31 · tampão do USB-C<br/>e pronto"]
```

## Peças e materiais

Peças impressas, para um serviço de MJF (nylon) e de TPU:

| Peça | Arquivo | Material e impressão | Qtd. |
|---|---|---|---|
| Concha | [`caixa-concha.stl`](caixa/caixa-concha.stl) e `.step` | PA11 em MJF (ou PA12, ou SLS) num serviço, sem suporte | 1 |
| Tampa | [`caixa-tampa.stl`](caixa/caixa-tampa.stl) e `.step` | idem | 1 |
| Quadro do teclado | [`caixa-quadro-teclado.stl`](caixa/caixa-quadro-teclado.stl) e `.step` | idem | 1 |
| Pinos das teclas | [`caixa-pinos-teclado.stl`](caixa/caixa-pinos-teclado.stl) e `.step` | idem, os três num galho | 3 |
| Teclado | [`caixa-teclado.stl`](caixa/caixa-teclado.stl) e [`caixa-teclado-janelas.stl`](caixa/caixa-teclado-janelas.stl), e os `.step` | TPU 95A em duas cores no mesmo trabalho: a manta preta e as janelas natural (translúcidas), a manta na mesa | 1 |
| Tampão do USB-C | [`caixa-tampao-usb.stl`](caixa/caixa-tampao-usb.stl) e `.step` | TPU 95A, face de fora na mesa | 1 |

Peças cortadas:

| Peça | Arquivo | Material | Qtd. |
|---|---|---|---|
| Lente | [`caixa-lente.dxf`](caixa/caixa-lente.dxf) | vidro temperado de 0,7 com antirreflexo, 39,08 × 63,00, com a borda preta impressa por baixo e a janela clara | 1 |
| Cobertura dos módulos | [`caixa-cobertura-faceta.dxf`](caixa/caixa-cobertura-faceta.dxf) | PC ou PET transparente de 0,6, 50,2 × 10,6, cortado a laser | 1 |
| Anel da junta | [`caixa-junta-espuma.dxf`](caixa/caixa-junta-espuma.dxf) | espuma de silicone de células fechadas de 3,2 mm (1/8"), anel de 2,0 de largura, de peça única | 1 |
| Respiros | [`caixa-eptfe-buzzer.dxf`](caixa/caixa-eptfe-buzzer.dxf) (10 × 5) e [`caixa-eptfe-barometro.dxf`](caixa/caixa-eptfe-barometro.dxf) (5,3 × 5,3) | membrana de ePTFE adesiva | 2 |

Ferragens e consumíveis:

| Item | Para quê |
|---|---|
| 3 parafusos M2 × 8 autoatarraxantes de cabeça panela | a tampa, por baixo, nas três torres de fora da junta: entram pelo fundo, com a cabeça num rebaixo de 5 × 1,8, e mordem 6,7 mm na bossa da tampa |
| 1 parafuso M2 × 8 de vedação, com anel sob a cabeça (classe Seelskrew M2) | a torre do canto esquerdo do USB-C, a única dentro da junta |
| 2 parafusos M2 × 6, autoatarraxantes | a placa (mordem 5,2 mm) |
| 2 parafusos M2 × 5, autoatarraxantes | o quadro do teclado, pelas orelhas (mordem 3,7 mm) |
| fita dupla face de 0,15 | a célula no fundo |
| 4 espumas macias de 5 × 5 mm, 3,5 a 4 mm de espessura (EVA ou PE, com adesivo de um lado só) | apoiar a tela e apertá-la contra a fita da janela quando a tampa fecha |
| fita acrílica dupla face de 0,15 (classe 3M 9080A) | os módulos no fundo de cada bolso e a lente no lábio |
| fita acrílica de 0,2 em anel de peça única (classe tesa 4965 ou 3M 9474LE) | a tela por baixo da tampa, em volta da janela |
| silicone de cura neutra, transparente | a cobertura dos módulos e as fendas dos fios |
| fio de silicone AWG 28 (0,9 mm por fora) em vermelho e preto, cerca de 35 cm no todo | o chicote dos painéis ([o chicote](#o-chicote-dos-painéis)) |
| termorretrátil de 2 a 3 mm, fita kapton e solda | o jumper, as duas emendas e os fios presos por dentro da tampa |
| álcool isopropílico | limpar toda superfície que leva cola |

O silicone tem de ser de **cura neutra**. O de cura acética (cheiro de
vinagre) solta ácido acético enquanto cura e corrói os terminais dos módulos
e a placa.

Peças compradas: a célula LiPo 705050 com placa de proteção (PCM), os dois
módulos ANYSOLAR KXOB25-05X3F, a tela JDI LPM027M128C e os cabos. A célula
cabe com até 50,5 mm de largura (a ficha dá 50 ± 0,5) e 7,4 de espessura, e
o desenho reserva 54 mm de comprimento com o PCM dobrado na ponta: confira
isso no anúncio antes de comprar. O cabo da bateria leva a carcaça JST
SHR-06V-S-B, crimpada pela pinagem do `J102`
([06](06-conectores-e-pontos-de-teste.md#j102--bateria)). O chicote dos
painéis leva a JST ZHR-4 ([desenho](../docs/img/chicote-solar.svg)).

Cada ajuste foi conferido no pior caso, pela regra CC14: o MJF pelas fichas
da HP (Cpk 1,33), o TPU a 0,1 mm por lado e cada peça comprada no limite da
ficha. A folga por lado que sobra, com as tolerâncias somadas em quadratura
e somadas direto:

| Ajuste | Folga por lado, desenhada | Em quadratura | Somada |
|---|---|---|---|
| a tela JDI (± 0,2) entre as abas da tampa | 0,35 | + 0,14 | + 0,07 |
| a célula 705050 (50 ± 0,5) entre as paredes da concha | 0,60 | + 0,27 | + 0,13 |
| a placa (± 0,2) contra a parede da ponta do USB-C | 2,16 | + 1,91 | + 1,81 |
| a lente (± 0,1) no rebaixo | 0,25 | + 0,06 | + 0,02 |
| a capa da tecla (TPU) no furo da tampa | 0,30 | + 0,12 | + 0,05 |
| a janela translúcida (TPU) no furo da tampa; o TPU aceita até 0,3 de aperto | 0,10 | − 0,08 | − 0,15 |
| o pino na guia do quadro | 0,25 | + 0,04 | − 0,05 |
| a cabeça do pino no alojamento | 0,25 | + 0,04 | − 0,05 |
| o M2 no furo do fundo e da orelha do quadro | 0,20 | + 0,05 | + 0,05 |
| a bossa da tampa no bolso da torre | 0,50 | + 0,21 | + 0,00 |
| a língua da tampa no canal, de través | 0,40 | + 0,09 | − 0,12 |
| a bossa da tampa sobre o fundo da torre (a tampa assenta no batente) | 0,60 | + 0,01 | − 0,24 |
| a capa do cabo USB-C na abertura, de largura / de altura | 0,33 / 0,25 | + 0,18 / + 0,10 | + 0,18 / + 0,10 |
| os anéis do tampão (TPU) na abertura | 0,30 de aperto | 0,12 de aperto | 0,05 de aperto |

Quatro ajustes só fecham com todas as peças no pior lado ao mesmo tempo: o
pino na guia e a cabeça dele no alojamento, a língua no canal e a bossa da
tampa sobre o fundo da torre. As peças de prova do primeiro pedido decidem
esses quatro ([12, o primeiro pedido](12-revisao-da-caixa.md#o-primeiro-pedido-as-peças-de-prova)).

## Parte 1 · A tampa, na bancada

A tampa se prepara inteira antes, sozinha: os painéis e a lente por fora, o
teclado e o chicote por dentro. Ela sai da bancada ligada a um plugue ZHR-4,
que vai no `J103` da placa.

### 1 · A tampa e as peças da face

![Passo 1](../docs/img/hardware/montagem/passo-01.png)

A tampa de face para cima, com as peças da face soltas em volta. Antes de
tudo, solde um par de fios em cada módulo, no `+` e no `−` da serigrafia do
verso, um em cada ponta. No módulo da esquerda o `−` fica na ponta esquerda;
no da direita, na ponta direita. Os dois `+` ficam no meio. Corte os fios com
folga, pela [tabela do chicote](#o-chicote-dos-painéis). Teste cada módulo na
luz com o multímetro: depois de coberto, não se troca. Confira também:
- **Bolsos:** os dois da faceta, com uma fenda de 1,6 × 3,0 mm sob cada
  terminal;
- **Rebaixo da lente:** 0,85 mm de fundo, em volta da janela;
- **Furos:** os das três teclas e os das quatro janelas, a dos LEDs `D103`,
  `D104` e `D601` e a do sensor de luz `U505`;
- **Abertura do USB-C:** 13 × 7 mm, na ponta.

Tire as rebarbas dos furos.

### 2 · Os módulos da faceta

![Passo 2](../docs/img/hardware/montagem/passo-02.png)

Os dois módulos ficam **por fora** da tampa, cada um num bolso da faceta,
sobre fita de 0,15. Os fios de cada um entram pelas duas fendas debaixo das
pontas dele. O procedimento completo está em
[fixar e vedar os painéis](#fixar-e-vedar-os-painéis).

### 3 · A cobertura

![Passo 3](../docs/img/hardware/montagem/passo-03.png)

Passe um cordão contínuo de silicone neutro no rebaixo, em volta dos dois
bolsos, e assente a cobertura de 0,6, rente à face. Ela sobra 0,8 mm em
volta de cada bolso: é essa a faixa de cola.

### 4 · A lente

![Passo 4](../docs/img/hardware/montagem/passo-04.png)

Limpe o vidro dos dois lados: depois de fechada a caixa, o lado de dentro
não se limpa mais. A lente vai no rebaixo da face, sobre fita acrílica de
0,15 em anel no lábio, com a borda preta para baixo, e fica rente à face. A
borda preta passa 1,4 mm além da janela e esconde a fita e o lábio. Colada
em anel, a lente fecha a janela por fora. O filme de proteção de fora fica
até o fim da montagem.

### 5 · A tampa virada

![Passo 5](../docs/img/hardware/montagem/passo-05.png)

Vire a tampa sobre um pano limpo, com a lente para baixo. Por dentro
aparecem:
- **A língua da junta:** em volta de toda a borda, a 3,0 mm da pele;
- **As bossas:** as quatro dos parafusos da tampa, que descem até as torres
  da concha, e as duas do quadro do teclado;
- **As abas que seguram a tela:** de 1,7 mm, a 0,35 mm do vidro, com uma
  entrada a 45° que guia o vidro quando a tampa desce. Ficam nos dois lados
  compridos, a 1 mm de cada fita no lado delas. Na ponta das teclas, quem
  segura o vidro é a borda da manta do teclado;
- **As pontas dos fios:** os quatro fios saindo das fendas da faceta.

### 6 · O teclado

![Passo 6](../docs/img/hardware/montagem/passo-06.png)

O teclado é uma peça só de TPU, impressa em duas cores: a manta preta de
1,0 mm, em L, com as três capas, e as quatro janelas translúcidas. Ele entra
por dentro: cada capa no furo da sua tecla, com 0,3 mm de folga por lado, e
cada janela no seu furo, com 0,1. As capas saem 1,0 mm da face. Cada tecla
tem uma membrana diferente, de 0,6, 0,8 e 1,0 mm, para o dono escolher pelo
toque.

### 7 · Os pinos

![Passo 7](../docs/img/hardware/montagem/passo-07.png)

Os três pinos vão de cabeça para baixo sobre a manta, um em cada tecla. Cada
pino tem 2,0 mm de diâmetro e uma cabeça de 3,0 que encosta na manta; a
ponta de baixo assenta na chave quando a tampa fecha.

### 8 · O quadro

![Passo 8](../docs/img/hardware/montagem/passo-08.png)

O quadro desce sobre a manta. Cada pino entra na guia de 2,5 mm, e a cabeça
dele no alojamento de 3,5, onde fica solta. Sob cada janela fica um tubo de
luz do quadro, que leva a luz do LED, ou do ambiente até o sensor, sem vazar
para a janela vizinha. O friso do quadro aperta a borda da manta 0,3 mm
contra a tampa: é ele que veda os furos das teclas e das janelas.

### 9 · Os parafusos do quadro

![Passo 9](../docs/img/hardware/montagem/passo-09.png)

Dois M2 × 5 entram pelas orelhas do quadro e mordem 3,7 mm nas bossas da
tampa. Aperte até o quadro encostar nas bossas, sem forçar: o friso faz o
aperto da manta.

### 10 · Os fios por dentro da tampa

![Passo 10](../docs/img/hardware/montagem/passo-10.png)

Prenda os fios com fita kapton, cada um no caminho dele
([o chicote dos painéis](#o-chicote-dos-painéis)):
- **Os dois `+`:** um jumper de 3,4 mm os liga por baixo do fundo da faceta,
  e dali segue um fio só até a emenda A.
- **O `−` do módulo esquerdo:** pela borda esquerda até a emenda do
  negativo.
- **Os que atravessam:** o `+` e o `−` do módulo direito correm numa faixa
  entre a ilha do sensor de luz e o fundo da faceta, em duas camadas, até a
  borda esquerda.

Depois sele cada fenda por dentro com uma gota de silicone ou epóxi.

### 11 · As emendas

![Passo 11](../docs/img/hardware/montagem/passo-11.png)

Ao lado da borda esquerda da placa, faça duas emendas com solda e
termorretrátil, cada uma com todos os fios entrando pela mesma ponta, a
aberta para o lado da ponta de cima:
- **A:** o fio do `+`, que já junta os dois módulos;
- **negativo:** os dois `−`.

### 12 · O ZHR-4

![Passo 12](../docs/img/hardware/montagem/passo-12.png)

De cada emenda sai um fio de 60 mm até a carcaça ZHR-4, crimpado no terminal
SZH-002T-P0.5 e encaixado na ordem do `J103`:
1. emenda A;
2. vazia;
3. vazia;
4. negativo.

Com os módulos no sol, meça a via 1 contra a 4 no multímetro: abre em cerca
de 2,07 V. Fio invertido no crimp é o erro a pegar aqui.

### 13 · A fita da janela

![Passo 13](../docs/img/hardware/montagem/passo-13.png)

Cole a fita acrílica de 0,2 em anel, de peça única e sem emenda nos cantos,
em volta da janela. Ela vai na faixa em que o vidro da tela vai encostar:
2,8 mm do lado das fitas e 1,0 mm nos outros três. Ela prende a tela por
baixo da tampa e fecha contra a poeira o vão entre o vidro da tela e a
lente. O liner de baixo fica até fechar a caixa. Deixe o silicone curar 24 h
antes de fechar.

## Parte 2 · Na concha

### 14 · A tampa de lado e a concha

![Passo 14](../docs/img/hardware/montagem/passo-14.png)

A tampa fica deitada à esquerda da concha, de face para baixo, com o
chicote para o lado da concha. Na concha, confira:
- **Canal da junta:** 2,2 × 3,5 mm, em volta de toda a borda, com o batente
  por fora;
- **Torres:** as três de fora da junta e a do canto esquerdo do USB-C,
  dentro dela;
- **Placa:** os quatro pilares e as duas bossas;
- **Célula:** as paredes e a nervura da ponta de cima;
- **Respiros:** os furos do buzzer e do barômetro, com o rebaixo de 0,4 por
  dentro;
- **Fenda da alça:** no fundo, junto da ponta do USB-C.

Tire as rebarbas dos furos das bossas e das torres. O autoatarraxante abre a
rosca no furo.

### 15 · O ePTFE dos respiros

![Passo 15](../docs/img/hardware/montagem/passo-15.png)

Limpe os dois rebaixos com álcool e cole os adesivos de ePTFE por dentro,
cada um sobre os seus furos: o do buzzer (10 × 5) e o do barômetro
(5,3 × 5,3). A membrana deixa passar o som e o ar e barra a água. Não toque
nela com o dedo.

### 16 · A célula

![Passo 16](../docs/img/hardware/montagem/passo-16.png)

Crimpe antes a carcaça SH no cabo da célula, pela pinagem do `J102`. Ponha a
fita dupla face de 0,15 no fundo. A célula entra entre as paredes da concha,
com 0,6 mm por lado, contra a nervura da ponta de cima, com a ponta do PCM e
do cabo para o lado do USB-C. O plugue dela fica no fundo, à esquerda, até o
passo 20.

### 17 · O ZHR-4 no `J103`

![Passo 17](../docs/img/hardware/montagem/passo-17.png)

Segure a placa sobre a concha e encaixe o ZHR-4 do chicote no `J103`, que
fica no verso da placa com a boca para a esquerda. Ele entra **antes** de a
placa descer.

### 18 · A placa

![Passo 18](../docs/img/hardware/montagem/passo-18.png)

A placa desce na vertical sobre os quatro pilares e as duas bossas, com os
fios do chicote saindo pela esquerda até a tampa.

### 19 · Os parafusos da placa

![Passo 19](../docs/img/hardware/montagem/passo-19.png)

Dois M2 × 6, sem apertar demais. Um deles fica debaixo da tela: só dá para
apertar agora.

### 20 · A bateria no `J102`

![Passo 20](../docs/img/hardware/montagem/passo-20.png)

O plugue da bateria sai do fundo e entra no `J102` pela esquerda.

> [!WARNING]
> **Na placa fabricada, o plugue SH apoia no `R606` e no `R114`.** Encaixado,
> ele sai 2,0 mm da boca do `J102`, a 0,1 mm da placa. O `R606` (100 Ω da
> tecla direita) fica 1,4 mm para o lado do eixo do plugue e entra 0,5 mm
> embaixo da traseira dele. O `R114` (0 Ω do grupo B dos painéis) fica
> embaixo da orelha da carcaça `-B`. Desde 2026-12-09 o grupo B não tem
> módulo, e o `R114` pode ficar fora da montagem: veja
> [o que ainda falta](#o-que-ainda-falta).

### 21 · As espumas

![Passo 21](../docs/img/hardware/montagem/passo-21.png)

Cole as quatro espumas de 5 × 5 mm nos cantos debaixo da tela, na placa nua.
O vão entre a placa e o vidro tem 3,0 mm. O programa escolhe o lugar: o canto
de placa sem peça mais perto de cada canto do vidro, a 0,5 mm de toda peça e
da cabeça do parafuso. O adesivo vai na placa, e o liner de cima fica, para a
tela deslizar quando as abas a centrarem.

### 22 · A tela em pé

![Passo 22](../docs/img/hardware/montagem/passo-22.png)

Segure a tela em pé sobre a borda esquerda da placa, com a face para a
esquerda. As fitas descem da borda do vidro e chegam por baixo até as bocas
do `J401`, a fita da imagem (10 vias), e do `J402`, a da luz (5 vias). Os
contatos ficam para cima, e o conector tem contato dos dois lados.

### 23 · As fitas nos conectores

![Passo 23](../docs/img/hardware/montagem/passo-23.png)

Para cada conector:
1. Abra o atuador. Ele gira para cima, até 1,87 mm.
2. Empurre a fita até o fim. Entram 1,58 mm de fita, e o reforço preto da
   ponta fica para fora, reto.
3. Feche o atuador.

### 24 · A tela deitada

![Passo 24](../docs/img/hardware/montagem/passo-24.png)

Deite a tela devagar, girando na dobra das fitas, até ela pousar nas
espumas. As fitas dobram em C por baixo do vidro, sempre para trás, nunca
para a frente.

### 25 · As fitas dobradas

![Passo 25](../docs/img/hardware/montagem/passo-25.png)

As duas fitas ficam dobradas em C entre a borda da placa e a tela, com o
reforço reto até o conector. A regra CC13 conferiu que elas alcançam com a
fita mais curta (11,31 mm) e o reforço mais longo (5,5 mm). Também somou o
jogo da tampa, da placa e do conector. Com tudo isso, as fitas alcançam
saindo do vidro em qualquer altura até 2,2 mm, a espessura toda da tela. A
sobra maior, 3,3 mm, vira uma laçada que passa livre das abas da tampa, da
placa e das espumas.

### 26 · O anel da junta

![Passo 26](../docs/img/hardware/montagem/passo-26.png)

O anel de espuma de silicone, de peça única, vai no canal da concha, sem
esticar nem torcer. Ele passa por dentro das três torres de fora da junta e
por fora da torre do canto esquerdo do USB-C. Quando a tampa fechar, a língua
o aperta 30 %, de 3,2 para 2,24 mm, até o batente; no pior caso do MJF, o
aperto fica entre 11 e 49 %.

### 27 · A tampa virada por cima

![Passo 27](../docs/img/hardware/montagem/passo-27.png)

Tire o liner da fita da janela. Vire a tampa por cima da concha, como a
página de um livro, pela borda esquerda. O chicote dobra junto à borda
esquerda.

### 28 · A tampa fechada

![Passo 28](../docs/img/hardware/montagem/passo-28.png)

Com a tampa sobre a concha, baixe-a na vertical:
- **Junta:** a língua entra no canal e aperta a espuma até a borda de fora
  da tampa assentar no batente.
- **Tela:** as abas a centram, e as espumas apertam o vidro contra a fita.
- **Teclas:** cada pino assenta na sua chave.
- **Chicote:** a sobra dos dois fios de saída fica enrolada no canto do
  fundo, junto do USB-C.

Pressione a tampa sobre a faixa da fita por 30 s.

### 29 · Os parafusos da tampa

![Passo 29](../docs/img/hardware/montagem/passo-29.png)

Vire a caixa. Os quatro M2 × 8 entram por baixo, pelo fundo, com a cabeça
num rebaixo de 5 × 1,8, e mordem 6,7 mm nas bossas que descem da tampa pelas
torres. O topo, que pega a chuva, fica sem furo. Aperte até a borda da tampa
assentar no batente, sem forçar. Uma chave de 4 mm chega reta em cada um.
- **As três torres de fora da junta:** o furo delas não dá no miolo, e os
  parafusos não precisam de vedação.
- **A torre do canto esquerdo do USB-C:** fica dentro da junta, e o furo dela
  dá no miolo. O parafuso dela é o de vedação, com o anel sob a cabeça, que
  aperta no fundo liso do rebaixo.

### 30 · O tampão do USB-C

![Passo 30](../docs/img/hardware/montagem/passo-30.png)

O tampão de TPU entra na abertura até ficar rente à face, e os dois anéis
dele apertam as paredes da abertura. A alça desce pela ponta e passa por
baixo do fundo; a cabeça em T dela entra pela fenda do fundo até o bolso de
dentro. Sem o tampão, a capa de um cabo entra 3,3 mm na abertura até a boca
do `J101`.

### 31 · Pronto

![Passo 31](../docs/img/hardware/montagem/passo-31.png)

60,2 × 111 × 18 mm. Por baixo ficam o macho Garmin, no meio do fundo, os
furos do buzzer e do barômetro, com o ePTFE por dentro, e as cabeças dos
quatro parafusos, embutidas nos cantos.

## O chicote dos painéis

Desde 2026-12-09 só os dois módulos da faceta vão na caixa
([12, parte 13](12-revisao-da-caixa.md#13--o-lado-de-fora-em-11-itens)), e
eles ficam **em paralelo** no `PV_A`. Cada KXOB25-05X3F já tem 3 células em
série e abre em 2,07 V, e o MPPT do colhedor rastreia só até 2,73 V. Do
chicote saem dois fios: o `+` e o `−` dos dois. As vias 2 e 3 do ZHR-4
(`PV_B` e `PV_C`) ficam vazias. Na placa, o `PV_A` passa pelo `R113`, de
0 Ω, até o colhedor; o `R114` e o `R115` ligam as vias vazias
([06](06-conectores-e-pontos-de-teste.md#j103--painel-solar)).

```mermaid
flowchart LR
    M["dois módulos da faceta<br/>PV101 · PV102"] -->|"os dois +"| J["jumper sob o fundo<br/>da faceta"]
    J --> EA["emenda A"]
    M -->|"os dois −"| EN["emenda do negativo"]
    EA --> Z["ZHR-4 no J103<br/>1 PV_A · 4 GND<br/>2 e 3 vazias"]
    EN --> Z
    Z --> R["R113<br/>0 Ω"]
    R --> S["SRC<br/>ao colhedor"]
```

| Via do ZHR-4 | Sinal | Cor | O que chega nela |
|---|---|---|---|
| 1 | `PV_A` | vermelho | o `+` dos dois módulos |
| 2 | `PV_B` | — | vazia |
| 3 | `PV_C` | — | vazia |
| 4 | `GND` | preto | o `−` dos dois módulos |

Cada fio corre preso à tampa por fita kapton. O caminho foi conferido em
sólidos pela regra CC15 do `caixa_cad.py`: nenhum fio, emenda ou sobra toca
a placa, as peças, a tela, as fitas dela, a célula, o teclado ou as espumas,
e nenhum passa a menos de 2,9 mm de um furo da tampa. As menores folgas são
de 0,24 mm, do jumper e do fio do `+` sobre o `U201`, e de 0,27, do fio do
`+` sobre o corpo do `J102`. O caminho de cada um, com o comprimento medido
nele:

| Fio | Caminho | Medido | Corte com folga |
|---|---|---|---|
| `−` do módulo esquerdo | desce pela fenda e vai pela borda esquerda até a emenda do negativo | 13,7 mm | 40 mm |
| jumper entre os `+` | por baixo do fundo da faceta, 0,25 mm sobre o `U201` | 3,4 mm | 15 mm |
| `+` dos dois | do `+` do módulo direito, pela faixa sob a tampa, até a emenda A | 35,2 mm | 60 mm |
| `−` do módulo direito | pela mesma faixa, na segunda camada, até a emenda do negativo | 58,7 mm | 85 mm |
| saída (2) | das emendas, descem até o ZHR-4 no `J103` | 2,6 e 7,5 mm com a caixa fechada | **60 mm** cada |

Os 60 mm da saída deixam a tampa deitada ao lado da concha enquanto a placa
recebe o ZHR-4. Com a tampa ao lado e a placa erguida 26 mm, a distância em
linha reta é de 29,2 e 30,6 mm. Fechada a caixa, a sobra fica enrolada no
canto do fundo junto do USB-C, num vão de 4,5 × 3,9 × 6,0 mm que a CC15
conferiu livre.

Os fios dos módulos se aparam na hora da emenda: o comprimento medido diz
onde cada emenda cai, e a folga é para soldar sem esticar.

O módulo direito fica sobre a ponta da antena do ME54BS13, e o `−` dele
passa por ali. Os dois dependem do teste de RSSI da revisão da placa de
2026-12-09: o módulo só entra se o teste passar.

## Fixar e vedar os painéis

Cada módulo fica num bolso **por fora** da tampa, na faceta. Por cima vai
uma cobertura transparente, uma só para os dois, colada num rebaixo. A água
tem dois caminhos até a placa, e cada um tem a sua barreira:

| Caminho da água | Barreira |
|---|---|
| a linha de cola da cobertura | um cordão contínuo de silicone neutro, nos 0,8 mm de cola em volta de cada bolso |
| as fendas dos fios no fundo do bolso | silicone ou epóxi por dentro da tampa, depois que os fios passam |

```mermaid
flowchart TD
    A["limpar bolsos e rebaixo<br/>com álcool isopropílico"] --> B["soldar os dois fios<br/>nos terminais do módulo"]
    B --> C["medir a tensão do módulo<br/>na luz"]
    C --> D["passar os fios pelas fendas"]
    D --> E["fita de 0,15 no fundo do bolso<br/>e o módulo pressionado"]
    E --> F["selar as fendas por dentro<br/>com silicone ou epóxi"]
    F --> G["cordão contínuo de silicone<br/>no rebaixo, em volta dos bolsos"]
    G --> H["cobertura assentada,<br/>pressionada e limpa"]
    H --> I["cura de 24 h<br/>sem mexer"]
    I --> J["prova de água"]
```

1. **Limpe** os bolsos e o rebaixo com álcool isopropílico. Silicone não cola
   em superfície com gordura de dedo.
2. **Solde os fios** nos dois terminais de trás do módulo, um em cada ponta.
   A solda fica dentro das fendas do fundo do bolso, de 1,6 × 3,0 mm.
3. **Teste o módulo** na luz, com o multímetro, antes de colar: depois de
   coberto, não se troca.
4. **Passe os fios pelas fendas** e assente o módulo sobre a fita de 0,15 no
   fundo do bolso. O bolso tem 2,35 mm de fundo para um módulo de até 2,1 mm
   (1,8 com a tolerância da ficha), a fita e 0,1 mm de ar. **O módulo não
   pode ficar acima do rebaixo:** a cobertura assentaria nele, e não na cola.
5. **Sele as fendas por dentro** da tampa com uma gota de silicone ou epóxi
   em volta dos fios. É a segunda barreira: a água que vencer a cobertura
   para no bolso.
6. **Cordão contínuo** de silicone neutro no rebaixo, em volta dos bolsos,
   sem falha nem emenda. Fino: o rebaixo tem a espessura da cobertura.
7. **Assente a cobertura**, pressione por igual e limpe o que escorrer com
   álcool.
8. **Cure 24 h** sem mexer, antes de fechar a caixa.

## Prova de água

A junta se prova antes, na caixinha do primeiro pedido, com o lenço de papel
dentro ([12, o primeiro pedido](12-revisao-da-caixa.md#o-primeiro-pedido-as-peças-de-prova)).
Antes da primeira saída, faça a prova também com a caixa fechada e **sem a
placa**, com um papel toalha dentro, que mostra onde a água entra:
1. Mergulhe a caixa pelo menos 30 cm por 30 min (o IPX7 pede 1 m), ou jato
   de chuveiro por 5 min em todas as faces, nas posições de uso.
2. Abra e procure umidade no papel, na junta, nas fendas dos fios, na lente,
   no teclado, nos respiros e no tampão do USB-C.

## O que ainda falta

| Item | Situação | Onde |
|---|---|---|
| O plugue da bateria no `J102`, sobre o `R606` e o `R114` | **decisão do dono, na montagem da placa** (a placa já foi fabricada). Desde 2026-12-09 a via 2 do `J103` fica vazia, e o `R114`, de 0 Ω, só liga essa via: ele pode ficar fora da montagem, e sobra o `R606`. Para o `R606` há duas saídas. A primeira solda o cabo da bateria direto nas ilhas do `J102`, sem o conector (vermelho nas 1 e 6, preto nas 2 e 5, NTC na 3); trocar a bateria passa a pedir solda. A segunda mantém o conector: deixar o `R606` de fora e ligar a ilha dele do lado da chave (`KEY_R_SW`) à rede `KEY_R`, fora do plugue, com um fio fino | regra CC5 da [revisão](12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos) |
| A junta, o teclado e o encaixe Garmin | as peças de prova do primeiro pedido decidem: o aperto da espuma e do friso, a membrana das teclas e o macho Garmin. A tolerância parte das fichas da HP até o fornecedor do dono dar a dele | [12, o primeiro pedido](12-revisao-da-caixa.md#o-primeiro-pedido-as-peças-de-prova) |
| O comprimento do pino | o pino flutua 0,30 mm no alojamento, e a pilha da tecla varia ± 0,74 em quadratura: o comprimento se acerta depois do cupom do teclado | regra CC14 |
| Os cabos USB-C do dono | a capa precisa entrar 3,3 mm na abertura até a boca do `J101` | regra CX6 do [dry run da caixa](caixa/README.md), [12, o redesenho](12-revisao-da-caixa.md#o-redesenho-no-gerador-2026-12-10) |
| O módulo direito sobre a antena do ME54BS13 | só entra se o teste de RSSI passar | [o chicote](#o-chicote-dos-painéis) |
| A primeira prova impressa | os ajustes foram conferidos no pior caso (CC14); a rosca dos autoatarraxantes e o toque das teclas só se sentem impressos | regras CC14 e CX13 do [dry run da caixa](caixa/README.md) |
