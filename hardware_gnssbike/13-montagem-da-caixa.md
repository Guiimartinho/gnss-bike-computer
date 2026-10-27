# 13 · Montagem da caixa, passo a passo

A ordem de montagem do aparelho, com a animação inteira, uma imagem 3D por
passo, as peças e os materiais, e o procedimento para fixar e vedar os
painéis solares. Em 2026-10-26 a caixa foi medida montada, em sólidos de CAD,
peça por peça, com cada componente da placa no tamanho real e cada ajuste no
pior caso de impressão e de tolerância das peças compradas. A própria ordem
de montagem também foi medida: cada peça percorre o caminho dela até o
lugar. As regras estão na
[parte 11 da revisão](12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos).
**Nada foi impresso nem montado ainda.**

**Nesta página:** [Animação](#animação) · [Peças e materiais](#peças-e-materiais) · [Parte 1 · a tampa, na bancada](#parte-1--a-tampa-na-bancada) · [Parte 2 · na concha](#parte-2--na-concha) · [Fixar e vedar os painéis](#fixar-e-vedar-os-painéis) · [Prova de água](#prova-de-água) · [O que ainda falta](#o-que-ainda-falta)

> [!IMPORTANT]
> **A tela liga na placa antes de a tampa fechar.** As fitas da tela têm
> 11,5 mm e o atuador de cada conector fica embaixo do vidro. Por isso a
> tela não pode ir colada na tampa: ela fica em pé sobre a borda esquerda da
> placa, as fitas entram no `J401` e no `J402`, e ela deita sobre quatro
> espumas. Só então a tampa desce, com a fita adesiva em anel que veda a
> janela. Até 2026-10-26 este documento mandava colar a tela na tampa
> primeiro, uma ordem que não fecha.

## Animação

![A montagem inteira, da tampa na bancada à caixa fechada](../docs/img/hardware/montagem/montagem.gif)

As imagens, a animação e os arquivos para imprimir saem de dois programas.
Os dois só valem quando a montagem inteira passa nas regras do `caixa_cad.py`:
- **Imagens e animação:** [`caixa/animacao.py`](caixa/animacao.py).
- **Arquivos para imprimir:** [`caixa/caixa_cad.py`](caixa/caixa_cad.py).

```mermaid
flowchart LR
    subgraph T["parte 1 · a tampa, na bancada"]
        T1["1-3 · módulos e tiras<br/>dos chanfros"] --> T2["4 · faceta"]
        T2 --> T3["5 · membrana e<br/>disco do sensor"]
        T3 --> T4["6-8 · abas e fita<br/>adesiva da janela"]
    end
    subgraph P["parte 2 · na concha"]
        P1["9-10 · concha<br/>e célula"] --> P2["11-14 · placa,<br/>chicotes e parafusos"]
        P2 --> P3["15-16 · teclas<br/>e espumas"]
        P3 --> P4["17-20 · tela ligada<br/>e deitada"]
    end
    T4 --> F["21-22 · tampa<br/>e parafusos"]
    P4 --> F
    F --> U["23-24 · tampão do USB-C<br/>e pronto"]
```

## Peças e materiais

| Peça | Arquivo | Material e impressão | Qtd. |
|---|---|---|---|
| Concha | [`caixa-concha.stl`](caixa/caixa-concha.stl) e `.step` | PETG ou ASA, camada de 0,2, quatro perímetros, fundo na mesa, sem suporte | 1 |
| Tampa | [`caixa-tampa.stl`](caixa/caixa-tampa.stl) e `.step` | idem, de cabeça para baixo, sobre o topo plano; o fundo do rebaixo da membrana sai em ponte de 10 mm a 0,4 mm da mesa | 1 |
| Faceta | [`caixa-faceta.stl`](caixa/caixa-faceta.stl) e `.step` | idem, fundo na mesa | 1 |
| Teclas | `caixa-tecla-1.stl` a `-3.stl` e `.step` | PETG ou resina, aba na mesa | 3 |
| Tampão do USB-C | [`caixa-tampao-usb.stl`](caixa/caixa-tampao-usb.stl) e `.step` | TPU 95A, aba na mesa | 1 |
| Coberturas dos módulos | [`caixa-cobertura-faceta.dxf`](caixa/caixa-cobertura-faceta.dxf) (1×) e [`caixa-cobertura-chanfro.dxf`](caixa/caixa-cobertura-chanfro.dxf) (4×) | PC ou PET transparente de 0,5, cortado a laser | 5 |
| Disco do sensor de luz | [`caixa-disco-sensor.dxf`](caixa/caixa-disco-sensor.dxf) | PC ou PET transparente de 0,5 | 1 |
| Membrana das teclas | [`caixa-membrana-teclas.dxf`](caixa/caixa-membrana-teclas.dxf) | filme de TPU ou PU de 0,2 a 0,3, natural (translúcido) | 1 |

Ferragens e consumíveis:

| Item | Para quê |
|---|---|
| 4 parafusos M2 × 8, autoatarraxantes de cabeça abaulada | a tampa (mordem 6,5 mm na bossa; furo de 2,4 na tampa) |
| 2 parafusos M2 × 6, idem | a placa (mordem 5,2 mm; furo de 1,7 nas bossas, que imprime perto de 1,6) |
| 2 pedaços de filamento de 1,75 × 2,4 mm | os pinos que posicionam a faceta |
| fita dupla face de espuma de 0,5 | a célula no fundo |
| 4 espumas macias de 5 × 5 mm, 3,5 a 4 mm de espessura (EVA ou PE, com adesivo de um lado só) | apoiar a tela e apertá-la contra a fita da janela quando a tampa fecha |
| fita acrílica dupla face de 0,15 (classe 3M 9080A) | os módulos no fundo de cada bolso |
| fita acrílica de 0,2 em anel de peça única (classe tesa 4965 ou 3M 9474LE) | a tela por baixo da tampa: é ela que veda a janela |
| silicone de cura neutra, transparente | coberturas, faceta, membrana, disco do sensor e fendas dos fios |
| álcool isopropílico | limpar toda superfície que leva cola |

O silicone tem de ser de **cura neutra**. O de cura acética (cheiro de
vinagre) solta ácido acético enquanto cura e corrói os terminais dos módulos
e a placa.

Peças compradas: a célula LiPo 705050 com placa de proteção (PCM), os seis
módulos ANYSOLAR KXOB25-05X3F, a tela JDI LPM027M128C e os cabos. A célula
cabe com até 51 mm de largura, 56,5 de comprimento com o PCM dobrado na
ponta e 7,4 de espessura: confira isso no anúncio antes de comprar. O cabo da
bateria leva a carcaça JST SHR-06V-S-B, crimpada pela pinagem do `J102`
([06](06-conectores-e-pontos-de-teste.md#j102--bateria)). O chicote dos
painéis leva a JST ZHR-4 ([desenho](../docs/img/chicote-solar.svg)).

Cada ajuste foi conferido no pior caso, pela regra CC14. A conta supõe a
peça impressa 0,1 mm fora por lado e cada peça comprada no limite da ficha.
A folga por lado que sobra:

| Ajuste | Folga por lado, desenhada | No pior caso |
|---|---|---|
| a tela JDI (± 0,2) entre as abas da tampa e a face do chanfro | 0,35 | + 0,05 |
| a célula 705050 (50 ± 0,5) entre as nervuras | 0,60 | + 0,25 |
| a capa da tecla no furo da tampa | 0,30 | + 0,10 |
| a tecla sob a membrana (a pilha toda, soma quadrática) | 0,40 | + 0,16 |
| o M2 no furo da tampa | 0,20 | + 0,10 |
| o pino de filamento (1,75 ± 0,05) nos furos | 0,15 | + 0,03 |
| o módulo (± 0,3) no bolso, ao longo / de través | 0,40 / 0,30 | + 0,15 / + 0,05 |
| a capa do cabo USB-C na abertura, largura / altura | 0,33 / 0,25 | + 0,23 / + 0,15 |
| o tampão de TPU, apertado na abertura | 0,25 de aperto | + 0,05 de aperto |
| a placa (± 0,2) contra a parede de baixo | 0,50 | + 0,20 |

## Parte 1 · A tampa, na bancada

A tampa se prepara inteira antes, sozinha, e só volta para fechar a caixa.

### 1 · A tampa

![Passo 1](../docs/img/hardware/montagem/passo-01.png)

A tampa de face para cima, com os seis módulos e as peças dela soltas em
volta. Confira:
- **Bolsos:** os dos chanfros e os da faceta;
- **Fendas:** as dos fios no fundo dos bolsos;
- **Rebaixos:** o da membrana e o do sensor;
- **Furos:** os dos pinos da faceta.

Tire as rebarbas dos furos das teclas.

### 2 · Os módulos dos chanfros

![Passo 2](../docs/img/hardware/montagem/passo-02.png)

Os quatro módulos dos chanfros ficam **por fora** da tampa, cada um num bolso
sobre fita de 0,15. Os fios passam pelas fendas do fundo do bolso e são
selados por dentro. O procedimento completo está em
[fixar e vedar os painéis](#fixar-e-vedar-os-painéis).

### 3 · As tiras dos chanfros

![Passo 3](../docs/img/hardware/montagem/passo-03.png)

Cada tira cobre a rampa inteira, do topo da parede ao topo da tampa, e passa
1,0 mm além do bolso nas pontas. A cola veda 3,72 mm no pé e 1,12 mm no alto.

### 4 · A faceta

![Passo 4](../docs/img/hardware/montagem/passo-04.png)

A faceta é uma peça à parte, com os dois módulos de baixo das teclas.
1. Monte os módulos e a cobertura dela, do mesmo jeito dos chanfros.
2. Ponha os dois pinos de filamento nos furos da tampa.
3. Passe um cordão de silicone em volta das quatro fendas dos fios e da base.
4. Assente a faceta nos pinos.

### 5 · Membrana e disco do sensor

![Passo 5](../docs/img/hardware/montagem/passo-05.png)

A membrana translúcida vai no rebaixo das teclas, com um cordão contínuo de
silicone em volta (2,2 mm de cola em volta das teclas e dos LEDs). A luz dos
LEDs passa por ela. O disco transparente do sensor de luz vai no rebaixo
próprio, fora da membrana, para o sensor não ler os LEDs.

### 6 · As abas, por baixo

![Passo 6](../docs/img/hardware/montagem/passo-06.png)

Vire a tampa. Por baixo, em volta da janela, ficam as abas que seguram a
tela:
- **No lado das fitas:** três abas, a 1 mm das fitas.
- **Na ponta de cima:** uma aba corrida.
- **Na ponta das teclas:** três abas, entre os furos das teclas.
- **Quarto lado:** a face do chanfro direito.

Cada aba tem 1,7 mm de altura, fica a 0,35 mm do vidro e tem uma entrada a
45° que guia o vidro quando a tampa desce.

### 7 · A fita da janela

![Passo 7](../docs/img/hardware/montagem/passo-07.png)

Cole a fita acrílica de 0,2 em anel, de peça única e sem emenda nos cantos,
em volta da janela. Ela vai na faixa em que o vidro da tela vai encostar:
2,8 mm do lado das fitas e 1,0 mm nos outros três. Alinhe com cuidado: é
essa fita que veda a janela. O liner de baixo fica até fechar a caixa.

### 8 · De lado

![Passo 8](../docs/img/hardware/montagem/passo-08.png)

Desvire a tampa e deixe-a de lado, com o silicone curando (24 h antes de
fechar).

## Parte 2 · Na concha

### 9 · A concha

![Passo 9](../docs/img/hardware/montagem/passo-09.png)

Confira:
- **Nervuras:** as três da célula;
- **Placa:** os quatro pilares e as duas bossas;
- **Abertura do USB-C:** 13 × 7 mm, do tamanho da capa de um cabo.

Tire as rebarbas da abertura e dos furos das bossas. O autoatarraxante abre a
rosca no furo.

### 10 · A célula

![Passo 10](../docs/img/hardware/montagem/passo-10.png)

Crimpe antes a carcaça SH no cabo da célula, pela pinagem do `J102`. Ponha a
fita dupla face de 0,5 no fundo, entre as nervuras. A célula entra com a
ponta do PCM e do cabo para o lado do USB-C, onde não há nervura, porque o
cabo sobe até o `J102`.

### 11 · O chicote dos painéis no `J103`

![Passo 11](../docs/img/hardware/montagem/passo-11.png)

O `J103` fica no verso da placa, então o plugue ZHR-4 entra **antes** de a
placa descer. A boca dele olha para a parede esquerda. Os fios correm junto à
parede e sobem até a tampa, onde se emendam aos módulos no passo 21.
Deixe-os longos o bastante para a tampa ficar ao lado da concha.

### 12 · A placa

![Passo 12](../docs/img/hardware/montagem/passo-12.png)

A placa desce na vertical sobre os quatro pilares e as duas bossas.

### 13 · Os parafusos da placa

![Passo 13](../docs/img/hardware/montagem/passo-13.png)

Dois M2 × 6, sem apertar demais. Um deles fica debaixo da tela: só dá para
apertar agora.

### 14 · A bateria no `J102`

![Passo 14](../docs/img/hardware/montagem/passo-14.png)

O plugue da bateria entra no `J102` pela esquerda.

> [!WARNING]
> **Na placa fabricada, o plugue SH apoia no `R606` e no `R114`.** Encaixado,
> ele sai 2,0 mm da boca do `J102`, a 0,1 mm da placa. O `R606` (100 Ω da
> tecla direita) fica 1,4 mm para o lado do eixo do plugue e entra 0,5 mm
> embaixo da traseira dele. O `R114` (0 Ω do grupo B dos painéis) fica
> embaixo da orelha da carcaça `-B`. A saída é na montagem da placa: veja
> [o que ainda falta](#o-que-ainda-falta).

### 15 · As teclas

![Passo 15](../docs/img/hardware/montagem/passo-15.png)

As três teclas assentam sobre as chaves, antes da tela: a aba de cada uma
passa 0,25 mm por baixo da ponta do vidro. Quando a tampa descer, os furos
dela entram em volta das hastes.

### 16 · As espumas

![Passo 16](../docs/img/hardware/montagem/passo-16.png)

Cole as quatro espumas de 5 × 5 mm nos cantos debaixo da tela, na placa nua.
O programa escolhe o lugar: o canto de placa sem peça mais perto de cada
canto do vidro, a 0,5 mm de toda peça e da cabeça do parafuso. O adesivo vai
na placa, e o liner de cima fica, para a tela deslizar quando as abas a
centrarem.

### 17 · A tela em pé

![Passo 17](../docs/img/hardware/montagem/passo-17.png)

Segure a tela em pé sobre a borda esquerda da placa, de frente para a parede
(a face para fora). As fitas descem da borda do vidro e chegam por baixo até
as bocas do `J401`, a fita da imagem (10 vias), e do `J402`, a da luz
(5 vias). Os contatos ficam para cima, e o conector tem contato dos dois
lados.

### 18 · As fitas nos conectores

![Passo 18](../docs/img/hardware/montagem/passo-18.png)

Para cada conector:
1. Abra o atuador. Ele gira para cima, até 1,87 mm.
2. Empurre a fita até o fim. Entram 1,58 mm de fita, e o reforço preto da
   ponta fica para fora, reto.
3. Feche o atuador.

### 19 · A tela deitada

![Passo 19](../docs/img/hardware/montagem/passo-19.png)

Deite a tela devagar, girando na dobra das fitas, até ela pousar nas
espumas. As fitas dobram em C por baixo do vidro, sempre para trás, nunca
para a frente.

### 20 · As fitas dobradas

![Passo 20](../docs/img/hardware/montagem/passo-20.png)

As duas fitas ficam dobradas em C entre a borda da placa e a tela, com o
reforço reto até o conector. A regra CC13 conferiu que elas alcançam com a
fita mais curta (11,31 mm) e o reforço mais longo (5,5 mm). Também somou o
jogo da tampa, da placa e do conector. A tela é puxada pela fita até onde
precisa de menos. Com tudo isso, as fitas alcançam saindo do vidro em
qualquer altura até 2,2 mm, a espessura toda da tela. A sobra maior, 3,3 mm,
vira uma laçada que passa livre da rampa e das abas da tampa.

### 21 · A tampa

![Passo 21](../docs/img/hardware/montagem/passo-21.png)

1. Com a tampa ao lado da concha, emende os fios dos painéis aos do chicote
   do `J103`, com solda e termorretrátil.
2. Tire o liner da fita da janela.
3. Baixe a tampa na vertical. As abas centram a tela, e as espumas apertam o
   vidro contra a fita.
4. Pressione a tampa sobre a faixa da fita por 30 s.

### 22 · Os parafusos da tampa

![Passo 22](../docs/img/hardware/montagem/passo-22.png)

Quatro M2 × 8 nos cantos, sem apertar demais.

### 23 · O tampão do USB-C

![Passo 23](../docs/img/hardware/montagem/passo-23.png)

O tampão de TPU entra apertado na abertura (0,25 mm por lado), com a aba por
fora e o puxador embaixo. Sem ele, um cabo comum entra até a boca do
receptáculo.

### 24 · Pronto

![Passo 24](../docs/img/hardware/montagem/passo-24.png)

68 × 106 × 18,2 mm. Por baixo ficam os três furos de som do buzzer e o
respiro do barômetro.

## Fixar e vedar os painéis

Cada módulo fica num bolso **por fora** da tampa: quatro nos chanfros e dois
na faceta. Por cima vai uma cobertura transparente colada num rebaixo. A água
tem dois caminhos até a placa, e cada um tem a sua barreira:

| Caminho da água | Barreira |
|---|---|
| a linha de cola da cobertura | um cordão contínuo de silicone neutro, com pelo menos 1,0 mm de cola em volta de todo bolso |
| as fendas dos fios no fundo do bolso | silicone ou epóxi por dentro da tampa, depois que os fios passam |

```mermaid
flowchart TD
    A["limpar bolso e rebaixo<br/>com álcool isopropílico"] --> B["soldar os dois fios<br/>nos terminais do módulo"]
    B --> C["medir a tensão do módulo<br/>na luz"]
    C --> D["passar os fios pelas fendas"]
    D --> E["fita de 0,15 no fundo do bolso<br/>e o módulo pressionado"]
    E --> F["selar as fendas por dentro<br/>com silicone ou epóxi"]
    F --> G["cordão contínuo de silicone<br/>no rebaixo, em volta do bolso"]
    G --> H["cobertura assentada,<br/>pressionada e limpa"]
    H --> I["cura de 24 h<br/>sem mexer"]
    I --> J["prova de água"]
```

1. **Limpe** o bolso e o rebaixo com álcool isopropílico. Silicone não cola
   em superfície com gordura de dedo.
2. **Solde os fios** nos dois terminais de trás do módulo, um em cada ponta.
   A solda fica dentro das fendas do fundo do bolso, que têm 1,6 × 3,0 mm na
   faceta e 1,5 × 2,0 mm nos chanfros.
3. **Teste o módulo** na luz, com o multímetro, antes de colar: depois de
   coberto, não se troca.
4. **Passe os fios pelas fendas** e assente o módulo sobre a fita de 0,15 no
   fundo do bolso. O bolso tem 2,35 mm de fundo para um módulo de até 2,1 mm
   (1,8 com a tolerância da ficha), a fita e 0,1 mm de ar. **O módulo não
   pode ficar acima do rebaixo:** a cobertura assentaria nele, e não na cola.
5. **Sele as fendas por dentro** da tampa com uma gota de silicone ou epóxi
   em volta dos fios. É a segunda barreira: a água que vencer a cobertura
   para no bolso.
6. **Cordão contínuo** de silicone neutro no rebaixo, em volta do bolso,
   sem falha nem emenda. Fino: o rebaixo tem a espessura da cobertura.
7. **Assente a cobertura**, pressione por igual e limpe o que escorrer com
   álcool.
8. **Cure 24 h** sem mexer, antes de fechar a caixa.

Nos chanfros, o pé de cada tira assenta no topo da parede da concha: o
silicone ali também veda a linha de partição naquele trecho.

## Prova de água

Antes da primeira saída, faça a prova com a caixa fechada e **sem a placa**.
Ponha dentro um papel toalha, que mostra onde a água entra.
1. Jato de chuveiro por 5 minutos em todas as faces, com a caixa nas
   posições de uso.
2. Abra e procure umidade no papel, nas fendas dos fios, na janela e no
   tampão do USB-C.

## O que ainda falta

| Item | Situação | Onde |
|---|---|---|
| O plugue da bateria no `J102`, sobre o `R606` e o `R114` | **decisão do dono, na montagem da placa** (a placa já foi fabricada). Recomendação: soldar o cabo da bateria direto nas ilhas do `J102`, sem o conector (vermelho nas 1 e 6, preto nas 2 e 5, NTC na 3). Os dois resistores ficam como estão, mas trocar a bateria passa a pedir solda. A outra saída mantém o conector: deixar o `R606` de fora, ligar a ilha dele do lado da chave (`KEY_R_SW`) à rede `KEY_R` fora do plugue com um fio fino, e cortar a orelha da carcaça do lado do `R114` | regra CC5 da [revisão](12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos) |
| A junta da linha de partição | decisão do dono: canaleta com cordão de silicone e seis parafusos, ou tampa colada | [parte 10](12-revisao-da-caixa.md#10--fechamento) |
| Os furos do fundo | decisão do dono: membrana de ePTFE adesiva por dentro de cada furo | [parte 8](12-revisao-da-caixa.md#8--buzzer-e-barômetro) |
| A primeira prova impressa | os ajustes foram conferidos no pior caso (CC14); a rosca dos autoatarraxantes e o toque das teclas na membrana só se sentem impressos | regras CC14 e CX13 do [dry run da caixa](caixa/README.md) |
