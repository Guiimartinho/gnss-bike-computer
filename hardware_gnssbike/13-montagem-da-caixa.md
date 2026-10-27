# 13 · Montagem da caixa, passo a passo

A ordem de montagem do aparelho, com uma imagem 3D por passo, as peças e os
materiais, e o procedimento para fixar e vedar os painéis solares. Em
2026-10-26 a caixa foi medida montada, em sólidos de CAD, peça por peça e
com cada componente da placa no tamanho real. As regras dessa medição estão
na [parte 11 da revisão](12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos).
**Nada foi impresso nem montado ainda.**

**Nesta página:** [Peças e materiais](#peças-e-materiais) · [Passo a passo](#passo-a-passo) · [Fixar e vedar os painéis](#fixar-e-vedar-os-painéis) · [Prova de água](#prova-de-água) · [O que ainda falta](#o-que-ainda-falta)

As imagens e os arquivos para imprimir saem do
[`caixa/caixa_cad.py`](caixa/caixa_cad.py) (`--imagens`), e só quando a
montagem inteira passa nas regras dele.

```mermaid
flowchart LR
    C1["1-2 · concha<br/>e célula"] --> C2["3-4 · placa<br/>e cabos"]
    T1["5-6 · módulos e tiras<br/>dos chanfros"] --> T2["7 · faceta"]
    T2 --> T3["8 · teclas, membrana<br/>e disco do sensor"]
    T3 --> T4["9 · tela sob a tampa"]
    C2 --> F["10 · fitas da tela<br/>e tampa fechada"]
    T4 --> F
    F --> U["11-12 · tampão do USB-C<br/>e pronto"]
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
| 4 parafusos M2 × 8, autoatarraxantes de cabeça abaulada | a tampa (mordem 6,5 mm na bossa) |
| 2 parafusos M2 × 6, idem | a placa (mordem 5,2 mm) |
| 2 pedaços de filamento de 1,75 × 2,4 mm | os pinos que posicionam a faceta |
| fita dupla face de espuma de 0,5 | a célula no fundo |
| fita acrílica dupla face de 0,15 (classe 3M 9080A) | os módulos no fundo de cada bolso |
| fita acrílica de 0,2 em anel de peça única (classe tesa 4965 ou 3M 9474LE) | a tela por baixo da tampa: é ela que veda a janela |
| silicone de cura neutra, transparente | coberturas, faceta, membrana, disco do sensor e fendas dos fios |
| álcool isopropílico | limpar toda superfície que leva cola |

O silicone tem de ser de **cura neutra**. O de cura acética (cheiro de
vinagre) solta ácido acético enquanto cura e corrói os terminais dos módulos
e a placa.

Peças compradas: a célula LiPo 705050 com placa de proteção (PCM), os seis
módulos ANYSOLAR KXOB25-05X3F, a tela JDI LPM027M128C e os cabos. O cabo da
bateria leva a carcaça JST SHR-06V-S-B, crimpada pela pinagem do `J102`
([06](06-conectores-e-pontos-de-teste.md#j102--bateria)). O chicote dos
painéis leva a JST ZHR-4 ([desenho](../docs/img/chicote-solar.svg)).

## Passo a passo

### 1 · A concha

![Passo 1](../docs/img/hardware/montagem/passo-01.png)

Confira as três nervuras da célula, os quatro pilares e as duas bossas da
placa, e a abertura do USB-C, de 13 × 7 mm, do tamanho da capa de um cabo.
Tire as rebarbas da abertura e dos furos das bossas: o autoatarraxante abre a
rosca no furo de ø1,6.

### 2 · A célula

![Passo 2](../docs/img/hardware/montagem/passo-02.png)

Crimpe antes a carcaça SH no cabo da célula, pela pinagem do `J102`. Fita
dupla face de 0,5 no fundo, entre as nervuras. A célula entra com a ponta do
PCM e do cabo para o lado do USB-C, onde não há nervura, porque o cabo sobe
até o `J102`.

### 3 · O chicote dos painéis no `J103`

![Passo 3](../docs/img/hardware/montagem/passo-03.png)

O `J103` fica no verso da placa: o plugue ZHR-4 entra **antes** de a placa
descer. A boca dele olha para a parede esquerda, a 13,9 mm dela. Os fios
correm junto à parede e sobem até a tampa, onde se emendam aos módulos.

### 4 · A placa

![Passo 4](../docs/img/hardware/montagem/passo-04.png)

A placa desce na vertical sobre os quatro pilares e as duas bossas. Dois
M2 × 6, sem apertar demais. Depois, o plugue da bateria no `J102`, pela
esquerda.

> [!WARNING]
> **O plugue da bateria não entra até o fim na placa de hoje.** Encaixado, o
> SH sai 2,0 mm da boca do `J102` e tem 9,0 mm de largura, e o `R606` e o
> `R114` ficam embaixo dele, o `R606` a 1,4 mm da boca. Antes de fabricar a
> placa, os dois resistores precisam sair de 2,2 mm em volta da boca, ou o
> `J102` precisa girar ([o que ainda falta](#o-que-ainda-falta)).

### 5 · Os módulos dos chanfros

![Passo 5](../docs/img/hardware/montagem/passo-05.png)

Os quatro módulos dos chanfros ficam **por fora** da tampa, cada um num bolso
sob uma tira transparente. O procedimento completo está em
[fixar e vedar os painéis](#fixar-e-vedar-os-painéis).

### 6 · As tiras dos chanfros

![Passo 6](../docs/img/hardware/montagem/passo-06.png)

Cada tira cobre a rampa inteira, do topo da parede ao topo da tampa, e passa
1,0 mm além do bolso nas pontas. A cola veda 3,72 mm no pé e 1,12 mm no alto.

### 7 · A faceta

![Passo 7](../docs/img/hardware/montagem/passo-07.png)

A faceta é uma peça à parte, com os dois módulos de baixo das teclas. Primeiro
os módulos e a cobertura dela, do mesmo jeito dos chanfros. Depois os dois
pinos de filamento nos furos da tampa, um cordão de silicone em volta das
quatro fendas dos fios e da base, e a faceta assentada nos pinos.

### 8 · Teclas, membrana e disco do sensor

![Passo 8](../docs/img/hardware/montagem/passo-08.png)

As três teclas entram por dentro: a aba fica por baixo da tampa e a haste
quadrada atravessa o furo. Por fora, a membrana translúcida vai no rebaixo,
com um cordão contínuo de silicone em volta (2,2 mm de cola em volta das
teclas e dos LEDs). A luz dos LEDs passa pela membrana. O disco transparente
do sensor de luz vai no rebaixo próprio, fora da membrana, para o sensor não
ler os LEDs.

### 9 · A tela

![Passo 9](../docs/img/hardware/montagem/passo-09.png)

A tela cola **por baixo** da tampa, com a fita acrílica de 0,2 em anel de
peça única em volta da janela, sem emenda nos cantos: é ela que veda a
janela. Alinhe a área ativa com a janela antes de encostar.

### 10 · Fitas da tela e tampa fechada

![Passo 10](../docs/img/hardware/montagem/passo-10.png)

Com a tampa inclinada ao lado da concha, ligue a fita da imagem no `J401` e a
da luz no `J402` e feche o atuador de cada conector. Depois baixe a tampa na
vertical. Quatro M2 × 8 nos cantos, sem apertar demais.

### 11 · O tampão do USB-C

![Passo 11](../docs/img/hardware/montagem/passo-11.png)

O tampão de TPU entra apertado na abertura (0,05 mm por lado), com a aba por
fora e o puxador embaixo. Sem ele, um cabo comum entra até a boca do
receptáculo.

### 12 · Pronto

![Passo 12](../docs/img/hardware/montagem/passo-12.png)

Por baixo ficam os três furos de som do buzzer e o respiro do barômetro.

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

Antes da primeira saída, com a caixa fechada e **sem a placa** (um papel
toalha dentro mostra onde a água entra): jato de chuveiro por 5 minutos em
todas as faces, com a caixa nas posições de uso. Depois abra e procure
umidade no papel, nas fendas dos fios, na janela e no tampão do USB-C.

## O que ainda falta

| Item | Situação | Onde |
|---|---|---|
| O plugue da bateria no `J102` | **mudar a placa**: tirar o `R606` e o `R114` de 2,2 mm em volta da boca, ou girar o `J102` | regra CC5 da [revisão](12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos) |
| A dobra das fitas da tela até o `J401` e o `J402` | **medir com a tela na mão** a altura h em que cada fita sai do vidro, contada da face de trás: com a dobra em C, a fita alcança até h = 1,2 mm (folga = 1,215 − h; o desenho mostra 1,1 ± 0,5) | regra CC13 |
| A junta da linha de partição | decisão do dono: canaleta com cordão de silicone e seis parafusos, ou tampa colada | [parte 10](12-revisao-da-caixa.md#10--fechamento) |
| Os furos do fundo | decisão do dono: membrana de ePTFE adesiva por dentro de cada furo | [parte 8](12-revisao-da-caixa.md#8--buzzer-e-barômetro) |
| A primeira prova impressa | os encaixes, o aperto das teclas na membrana e a rosca dos autoatarraxantes só se medem impressos | regra CX13 do [dry run da caixa](caixa/README.md) |
