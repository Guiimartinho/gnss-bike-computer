# 13 · Montagem da caixa, passo a passo

A ordem de montagem do aparelho, com a animação inteira, uma imagem 3D por
passo, as peças e os materiais, e o procedimento para fixar e vedar os
painéis solares. Em 2026-10-26 a caixa foi medida montada, em sólidos de CAD,
peça por peça, com cada componente da placa no tamanho real e cada ajuste no
pior caso de impressão e de tolerância das peças compradas. A própria ordem
de montagem também foi medida: cada peça percorre o caminho dela até o
lugar. Em 2026-10-27 as quatro pontas dos chanfros ganharam tampas que
fecham a caixa, a vedação passou a ser medida (regra CC16) e os parafusos da
tampa passaram a entrar por baixo, pelo fundo, para o topo ficar sem furo. As
regras estão na
[parte 11 da revisão](12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos).
**Nada foi impresso nem montado ainda.**

> [!WARNING]
> **Esta página mostra a caixa de 2026-10-26.** Desde 2026-12-09 o gerador
> desenha a caixa arredondada, com a faceta como um platô da tampa e a tampa
> como uma capa funda ([12, o conceito](12-revisao-da-caixa.md#o-conceito)).
> As 11 decisões do lado de fora do mesmo dia
> ([12, parte 13](12-revisao-da-caixa.md#13--o-lado-de-fora-em-11-itens))
> mudam a montagem de novo: a animação e os passos são refeitos quando o
> redesenho fechar.

**Nesta página:** [Animação](#animação) · [Peças e materiais](#peças-e-materiais) · [Parte 1 · a tampa, na bancada](#parte-1--a-tampa-na-bancada) · [Parte 2 · na concha](#parte-2--na-concha) · [O chicote dos painéis](#o-chicote-dos-painéis) · [Fixar e vedar os painéis](#fixar-e-vedar-os-painéis) · [Prova de água](#prova-de-água) · [O que ainda falta](#o-que-ainda-falta)

> [!IMPORTANT]
> **A tela liga na placa antes de a tampa fechar.** As fitas da tela têm
> 11,5 mm e o atuador de cada conector fica embaixo do vidro. Por isso a
> tela não pode ir colada na tampa: ela fica em pé sobre a borda esquerda da
> placa, as fitas entram no `J401` e no `J402`, e ela deita sobre quatro
> espumas. Só então a tampa desce, com a fita adesiva em anel que veda a
> janela. Até 2026-10-26 este documento mandava colar a tela na tampa
> primeiro, uma ordem que não fecha.
>
> **A tampa e a placa ficam ligadas pelo chicote dos painéis.** Os seis
> painéis vão na tampa, e o chicote deles termina no `J103`, por baixo da
> placa. Por isso a tampa sai da bancada com o chicote pronto, fica deitada
> ao lado da concha enquanto o resto se monta, e no fim vira por cima, como
> a página de um livro.

## Animação

![A montagem inteira, da tampa na bancada à caixa fechada](../docs/img/hardware/montagem/montagem.gif)

As imagens, a animação e os arquivos para imprimir saem de dois programas.
Os dois só valem quando a montagem inteira passa nas regras do `caixa_cad.py`:
- **Imagens e animação:** [`caixa/animacao.py`](caixa/animacao.py).
- **Arquivos para imprimir:** [`caixa/caixa_cad.py`](caixa/caixa_cad.py).

```mermaid
flowchart LR
    subgraph T["parte 1 · a tampa, na bancada"]
        T1["1-5 · módulos, tiras,<br/>faceta, membrana"] --> T2["6-9 · chicote dos painéis<br/>e ZHR-4"]
        T2 --> T3["10 · fita adesiva<br/>da janela"]
    end
    subgraph P["parte 2 · na concha"]
        P1["11-12 · tampa ao lado,<br/>concha e célula"] --> P2["13-16 · J103, placa,<br/>parafusos e bateria"]
        P2 --> P3["17-18 · teclas<br/>e espumas"]
        P3 --> P4["19-22 · tela ligada<br/>e deitada"]
    end
    T3 --> P1
    P4 --> F["23-25 · tampa virada<br/>e parafusos"]
    F --> U["26-27 · tampão do USB-C<br/>e pronto"]
```

## Peças e materiais

| Peça | Arquivo | Material e impressão | Qtd. |
|---|---|---|---|
| Concha | [`caixa-concha.stl`](caixa/caixa-concha.stl) e `.step` | nylon MJF ou SLS (PA11 ou PA12) num serviço, sem suporte | 1 |
| Tampa | [`caixa-tampa.stl`](caixa/caixa-tampa.stl) e `.step` | idem; a faceta é um platô dela desde 2026-12-09 | 1 |
| Teclas | `caixa-tecla-1.stl` a `-3.stl` e `.step` | PETG ou resina, aba na mesa | 3 |
| Tampão do USB-C | [`caixa-tampao-usb.stl`](caixa/caixa-tampao-usb.stl) e `.step` | TPU 95A, aba na mesa | 1 |
| Coberturas dos módulos | [`caixa-cobertura-faceta.dxf`](caixa/caixa-cobertura-faceta.dxf) (1×) e [`caixa-cobertura-chanfro.dxf`](caixa/caixa-cobertura-chanfro.dxf) (4×) | PC ou PET transparente de 0,5, cortado a laser | 5 |
| Disco do sensor de luz | [`caixa-disco-sensor.dxf`](caixa/caixa-disco-sensor.dxf) | PC ou PET transparente de 0,5 | 1 |
| Membrana das teclas | [`caixa-membrana-teclas.dxf`](caixa/caixa-membrana-teclas.dxf) | filme de TPU ou PU de 0,2 a 0,3, natural (translúcido) | 1 |

Ferragens e consumíveis:

| Item | Para quê |
|---|---|
| 4 parafusos M2 × 8, autoatarraxantes de cabeça abaulada | a tampa, por baixo: entram pelos cantos do fundo (furo de 2,4, cabeça embutida num rebaixo de 5 × 1,8) e mordem 7,0 mm na bossa da tampa, de furo cego de 1,7 |
| 2 parafusos M2 × 6, idem | a placa (mordem 5,2 mm; furo de 1,7 nas bossas, que imprime perto de 1,6) |
| 2 pedaços de filamento de 1,75 × 1,85 mm | os pinos que posicionam a faceta (furos cegos de 1,0 na tampa e na faceta) |
| fita dupla face de espuma de 0,5 | a célula no fundo |
| 4 espumas macias de 5 × 5 mm, 3,5 a 4 mm de espessura (EVA ou PE, com adesivo de um lado só) | apoiar a tela e apertá-la contra a fita da janela quando a tampa fecha |
| fita acrílica dupla face de 0,15 (classe 3M 9080A) | os módulos no fundo de cada bolso |
| fita acrílica de 0,2 em anel de peça única (classe tesa 4965 ou 3M 9474LE) | a tela por baixo da tampa: é ela que veda a janela |
| silicone de cura neutra, transparente | coberturas, faceta, membrana, disco do sensor, fendas dos fios e, se for essa a vedação escolhida, os rebaixos dos parafusos do fundo |
| fio de silicone AWG 28 (0,9 mm por fora) em vermelho, laranja, amarelo e preto, cerca de 1,5 m no todo | o chicote dos painéis ([o chicote](#o-chicote-dos-painéis)) |
| termorretrátil de 2 a 3 mm, fita kapton e solda | as quatro emendas do chicote e os fios presos por dentro da tampa |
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
| o M2 no furo do fundo | 0,20 | + 0,10 |
| a bossa da tampa sobre o reforço do fundo (a tampa assenta na parede, não na bossa) | 0,30 de vão | + 0,10 |
| o pino de filamento (1,75 ± 0,05) nos furos | 0,15 | + 0,03 |
| o módulo (± 0,3) no bolso, ao longo / de través | 0,40 / 0,30 | + 0,15 / + 0,05 |
| a capa do cabo USB-C na abertura, largura / altura | 0,33 / 0,25 | + 0,23 / + 0,15 |
| o tampão de TPU, apertado na abertura | 0,25 de aperto | + 0,05 de aperto |
| a placa (± 0,2) contra a parede de baixo | 0,50 | + 0,20 |

## Parte 1 · A tampa, na bancada

A tampa se prepara inteira antes, sozinha, com os painéis e o chicote
deles. Ela sai da bancada ligada a um plugue ZHR-4, que vai no `J103` da
placa.

### 1 · A tampa e as peças dela

![Passo 1](../docs/img/hardware/montagem/passo-01.png)

A tampa de face para cima, com as peças dela soltas em volta. Antes de
tudo, solde um par de fios em cada um dos seis módulos, no `+` e no `−` da
serigrafia do verso, um em cada ponta. Corte os fios com folga, pela
[tabela do chicote](#o-chicote-dos-painéis). Teste cada módulo na luz com o
multímetro: depois de coberto, não se troca. Confira também:
- **Bolsos:** os dos chanfros e os da faceta;
- **Fendas:** as dos fios, no fundo dos bolsos;
- **Rebaixos:** o da membrana e o do sensor;
- **Furos:** os dos pinos da faceta, cegos (1,0 mm de fundo).

Tire as rebarbas dos furos das teclas.

### 2 · Os módulos dos chanfros

![Passo 2](../docs/img/hardware/montagem/passo-02.png)

Os quatro módulos dos chanfros ficam **por fora** da tampa, cada um num bolso
sobre fita de 0,15. Os fios de cada um entram pelas duas fendas debaixo das
pontas dele. O procedimento completo está em
[fixar e vedar os painéis](#fixar-e-vedar-os-painéis).

### 3 · As tiras dos chanfros

![Passo 3](../docs/img/hardware/montagem/passo-03.png)

Cada tira cobre a rampa inteira, do topo da parede ao topo da tampa, e passa
1,0 mm além do bolso nas pontas. A cola veda 3,72 mm no pé e 1,12 mm no alto.

### 4 · A faceta

![Passo 4](../docs/img/hardware/montagem/passo-04.png)

A faceta é uma peça à parte, com os dois módulos de baixo das teclas.
1. Monte os módulos e a cobertura dela, do mesmo jeito dos chanfros, com os
   fios passando pelas fendas do fundo.
2. Ponha os dois pinos de filamento nos furos da tampa.
3. Passe um cordão de silicone em volta das quatro fendas dos fios e da base.
4. Assente a faceta nos pinos: os fios descem pelas fendas da tampa.

### 5 · Membrana e disco do sensor

![Passo 5](../docs/img/hardware/montagem/passo-05.png)

A membrana translúcida vai no rebaixo das teclas, com um cordão contínuo de
silicone em volta (2,2 mm de cola em volta das teclas e dos LEDs). A luz dos
LEDs passa por ela. O disco transparente do sensor de luz vai no rebaixo
próprio, fora da membrana, para o sensor não ler os LEDs.

### 6 · A tampa virada

![Passo 6](../docs/img/hardware/montagem/passo-06.png)

Vire a tampa. Por baixo aparecem duas coisas:
- **As abas que seguram a tela:**
  - no lado das fitas, três abas, a 1 mm delas;
  - na ponta de cima, uma aba corrida;
  - na ponta das teclas, três abas, entre os furos;
  - a face do chanfro direito fecha o quarto lado.

  Cada aba tem 1,7 mm de altura, fica a 0,35 mm do vidro e tem uma entrada a
  45° que guia o vidro quando a tampa desce.
- **As pontas dos fios:** os doze fios saindo das fendas.

### 7 · Os fios por dentro da tampa

![Passo 7](../docs/img/hardware/montagem/passo-07.png)

Prenda os fios com fita kapton, cada um no caminho dele. O caminho está em
[o chicote dos painéis](#o-chicote-dos-painéis):
- **Chanfros:** pela face de dentro, até a ponta dele.
- **Chanfro direito e faceta:** atravessam por baixo da tampa, numa faixa
  livre entre a janela do sensor de luz e as fendas da faceta.

Depois sele cada fenda por dentro com uma gota de silicone ou epóxi.

### 8 · As emendas

![Passo 8](../docs/img/hardware/montagem/passo-08.png)

No canto, entre a parede esquerda e a janela do sensor, faça quatro emendas
com solda e termorretrátil, presas por baixo da tampa:
- **A:** os dois `+` da faceta;
- **B:** os dois `+` do chanfro esquerdo;
- **C:** os dois `+` do chanfro direito;
- **negativo:** os seis `−` juntos.

### 9 · O ZHR-4

![Passo 9](../docs/img/hardware/montagem/passo-09.png)

De cada emenda sai um fio de 60 mm até a carcaça ZHR-4, crimpado no terminal
SZH-002T-P0.5 e encaixado na ordem do `J103`:
1. emenda A;
2. emenda B;
3. emenda C;
4. negativo.

Com os módulos no sol, meça cada via contra a 4 no multímetro: cada face
abre em cerca de 2,07 V. Fio invertido no crimp é o erro a pegar aqui.

### 10 · A fita da janela

![Passo 10](../docs/img/hardware/montagem/passo-10.png)

Cole a fita acrílica de 0,2 em anel, de peça única e sem emenda nos cantos,
em volta da janela. Ela vai na faixa em que o vidro da tela vai encostar:
2,8 mm do lado das fitas e 1,0 mm nos outros três. Alinhe com cuidado: é
essa fita que veda a janela. O liner de baixo fica até fechar a caixa. Deixe
o silicone curar 24 h antes de fechar.

## Parte 2 · Na concha

### 11 · A tampa de lado e a concha

![Passo 11](../docs/img/hardware/montagem/passo-11.png)

A tampa fica deitada à esquerda da concha, de face para baixo, com o
chicote para o lado da concha. Na concha, confira:
- **Nervuras:** as três da célula;
- **Placa:** os quatro pilares e as duas bossas;
- **Abertura do USB-C:** 13 × 7 mm, do tamanho da capa de um cabo.

Tire as rebarbas da abertura e dos furos das bossas. O autoatarraxante abre a
rosca no furo.

### 12 · A célula

![Passo 12](../docs/img/hardware/montagem/passo-12.png)

Crimpe antes a carcaça SH no cabo da célula, pela pinagem do `J102`. Ponha a
fita dupla face de 0,5 no fundo, entre as nervuras. A célula entra com a
ponta do PCM e do cabo para o lado do USB-C, onde não há nervura. O plugue
dela fica no fundo, à esquerda, até o passo 16.

### 13 · O ZHR-4 no `J103`

![Passo 13](../docs/img/hardware/montagem/passo-13.png)

Segure a placa sobre a concha e encaixe o ZHR-4 do chicote no `J103`, que
fica no verso da placa com a boca para a parede esquerda. Ele entra
**antes** de a placa descer.

### 14 · A placa

![Passo 14](../docs/img/hardware/montagem/passo-14.png)

A placa desce na vertical sobre os quatro pilares e as duas bossas, com o
chicote passando por cima da parede esquerda até a tampa.

### 15 · Os parafusos da placa

![Passo 15](../docs/img/hardware/montagem/passo-15.png)

Dois M2 × 6, sem apertar demais. Um deles fica debaixo da tela: só dá para
apertar agora.

### 16 · A bateria no `J102`

![Passo 16](../docs/img/hardware/montagem/passo-16.png)

O plugue da bateria sai do fundo e entra no `J102` pela esquerda.

> [!WARNING]
> **Na placa fabricada, o plugue SH apoia no `R606` e no `R114`.** Encaixado,
> ele sai 2,0 mm da boca do `J102`, a 0,1 mm da placa. O `R606` (100 Ω da
> tecla direita) fica 1,4 mm para o lado do eixo do plugue e entra 0,5 mm
> embaixo da traseira dele. O `R114` (0 Ω do grupo B dos painéis) fica
> embaixo da orelha da carcaça `-B`. A saída é na montagem da placa: veja
> [o que ainda falta](#o-que-ainda-falta).

### 17 · As teclas

![Passo 17](../docs/img/hardware/montagem/passo-17.png)

As três teclas assentam sobre as chaves, antes da tela: a aba de cada uma
passa 0,25 mm por baixo da ponta do vidro. Quando a tampa descer, os furos
dela entram em volta das hastes.

### 18 · As espumas

![Passo 18](../docs/img/hardware/montagem/passo-18.png)

Cole as quatro espumas de 5 × 5 mm nos cantos debaixo da tela, na placa nua.
O programa escolhe o lugar: o canto de placa sem peça mais perto de cada
canto do vidro, a 0,5 mm de toda peça e da cabeça do parafuso. O adesivo vai
na placa, e o liner de cima fica, para a tela deslizar quando as abas a
centrarem.

### 19 · A tela em pé

![Passo 19](../docs/img/hardware/montagem/passo-19.png)

Segure a tela em pé sobre a borda esquerda da placa, de frente para a parede
(a face para fora). As fitas descem da borda do vidro e chegam por baixo até
as bocas do `J401`, a fita da imagem (10 vias), e do `J402`, a da luz
(5 vias). Os contatos ficam para cima, e o conector tem contato dos dois
lados.

### 20 · As fitas nos conectores

![Passo 20](../docs/img/hardware/montagem/passo-20.png)

Para cada conector:
1. Abra o atuador. Ele gira para cima, até 1,87 mm.
2. Empurre a fita até o fim. Entram 1,58 mm de fita, e o reforço preto da
   ponta fica para fora, reto.
3. Feche o atuador.

### 21 · A tela deitada

![Passo 21](../docs/img/hardware/montagem/passo-21.png)

Deite a tela devagar, girando na dobra das fitas, até ela pousar nas
espumas. As fitas dobram em C por baixo do vidro, sempre para trás, nunca
para a frente.

### 22 · As fitas dobradas

![Passo 22](../docs/img/hardware/montagem/passo-22.png)

As duas fitas ficam dobradas em C entre a borda da placa e a tela, com o
reforço reto até o conector. A regra CC13 conferiu que elas alcançam com a
fita mais curta (11,31 mm) e o reforço mais longo (5,5 mm). Também somou o
jogo da tampa, da placa e do conector. A tela é puxada pela fita até onde
precisa de menos. Com tudo isso, as fitas alcançam saindo do vidro em
qualquer altura até 2,2 mm, a espessura toda da tela. A sobra maior, 3,3 mm,
vira uma laçada que passa livre da rampa e das abas da tampa.

### 23 · A tampa virada por cima

![Passo 23](../docs/img/hardware/montagem/passo-23.png)

Tire o liner da fita da janela. Vire a tampa por cima da concha, como a
página de um livro, pela borda esquerda. O chicote dobra junto à parede
esquerda.

### 24 · A tampa fechada

![Passo 24](../docs/img/hardware/montagem/passo-24.png)

Com a tampa sobre a concha, baixe-a na vertical:
- **Tela:** as abas a centram, e as espumas apertam o vidro contra a fita.
- **Chicote:** a sobra dele fica enrolada no canto, no fundo, além da ponta
  da célula.

Pressione a tampa sobre a faixa da fita por 30 s.

### 25 · Os parafusos da tampa

![Passo 25](../docs/img/hardware/montagem/passo-25.png)

Vire a caixa. Os quatro M2 × 8 entram por baixo, pelos cantos do fundo, e
mordem nas bossas que descem da tampa: o topo, que pega a chuva, fica sem
furo, e a cabeça fica embutida 0,2 mm no rebaixo. Aperte até a tampa assentar
na parede, sem forçar. A bossa para 0,3 mm acima do reforço do fundo, então
todo o aperto vai para a linha de partição, onde fica a vedação.

O furo de passagem de cada parafuso leva à fresta entre o reforço e a bossa,
que dá no miolo. Para a caixa ficar vedada, cada parafuso precisa de vedação
própria: uma gota de silicone neutro no rebaixo, sob a cabeça, ou um anel de
vedação. A escolha vai junto com a da junta da linha de partição
([o que ainda falta](#o-que-ainda-falta)). Enquanto o firmware estiver em
teste e a caixa for aberta muitas vezes, deixe a vedação para depois.

### 26 · O tampão do USB-C

![Passo 26](../docs/img/hardware/montagem/passo-26.png)

O tampão de TPU entra apertado na abertura (0,25 mm por lado), com a aba por
fora e o puxador embaixo. Sem ele, um cabo comum entra até a boca do
receptáculo.

### 27 · Pronto

![Passo 27](../docs/img/hardware/montagem/passo-27.png)

68 × 106 × 18,2 mm. Por baixo ficam os três furos de som do buzzer, o
respiro do barômetro e as cabeças dos quatro parafusos, embutidas nos cantos.
O encaixe do suporte da bicicleta ainda não está desenhado
([o que ainda falta](#o-que-ainda-falta)).

## O chicote dos painéis

Os seis módulos ficam **em paralelo**. Cada KXOB25-05X3F já tem 3 células em
série e abre em 2,07 V, e o MPPT do colhedor rastreia só até 2,73 V. Do
chicote saem **quatro** fios, e não dois. São três positivos, um por face, e
o negativo dos seis. Na placa, os três positivos se juntam passando pelo
`R113`, pelo `R114` e pelo `R115`, de 0 Ω. Tirando um deles, mede-se uma
face sozinha no sol
([06](06-conectores-e-pontos-de-teste.md#j103--painel-solar)).

```mermaid
flowchart LR
    F["faceta<br/>PV101 · PV102"] --> EA["emenda A"]
    E["chanfro esquerdo<br/>PV103 · PV104"] --> EB["emenda B"]
    D["chanfro direito<br/>PV105 · PV106"] --> EC["emenda C"]
    F --> EN["emenda do negativo<br/>os seis −"]
    E --> EN
    D --> EN
    EA --> Z["ZHR-4 no J103<br/>1 A · 2 B · 3 C · 4 negativo"]
    EB --> Z
    EC --> Z
    EN --> Z
    Z --> R["R113 · R114 · R115<br/>0 Ω, um por face"]
    R --> S["SRC<br/>ao colhedor"]
```

| Via do ZHR-4 | Sinal | Cor sugerida | O que chega nela |
|---|---|---|---|
| 1 | `PV_A` | vermelho | o `+` dos dois módulos da faceta |
| 2 | `PV_B` | laranja | o `+` dos dois módulos do chanfro esquerdo |
| 3 | `PV_C` | amarelo | o `+` dos dois módulos do chanfro direito |
| 4 | `GND` | preto | o `−` dos seis |

Cada fio corre preso à tampa por fita kapton. O caminho foi conferido em
sólidos pela regra CC15 do `caixa_cad.py`: nenhum fio, emenda ou sobra toca
a placa, as peças, a tela, as fitas dela, a célula, as teclas ou as espumas,
e nenhum passa a menos de 1,1 mm de uma janela ou furo da tampa. O caminho
de cada um, com o comprimento medido nele:

| Fios | Caminho | Medido | Corte com folga |
|---|---|---|---|
| chanfro esquerdo (4) | pela face de dentro do chanfro até a ponta dele, e sobe até as emendas | 13 a 67 mm | 100 mm cada |
| chanfro direito (4) | pela face de dentro do chanfro até a ponta dele, sobe para baixo da tampa e atravessa até as emendas | 66 a 118 mm | 150 mm cada |
| faceta (4) | descem pelas fendas da tampa e atravessam por baixo dela até as emendas | 8 a 53 mm | 90 mm cada |
| saída (4) | das emendas, descem pela parede esquerda até o ZHR-4 | 14 a 17 mm com a caixa fechada | **60 mm** cada |

Os 60 mm da saída deixam a tampa deitada ao lado da concha enquanto a placa
recebe o ZHR-4. Com a tampa ao lado e a placa erguida, a distância em linha
reta é de 31,5 mm. Fechada a caixa, a sobra, cerca de 45 mm, fica enrolada
no canto do fundo além da ponta da célula. Esse vão tem 6 × 8 × 6 mm e foi
conferido livre.

Os fios dos módulos se aparam na hora da emenda: o comprimento medido diz
onde cada emenda cai, e a folga é para soldar sem esticar.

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
| A vedação dos quatro parafusos do fundo | decisão do dono, junto com a da junta: silicone neutro no rebaixo ou anel de vedação sob a cabeça | [passo 25](#25--os-parafusos-da-tampa) |
| O encaixe do suporte da bicicleta | decisão do dono em 2026-10-27: o encaixe Garmin de 1/4 de volta faz parte da caixa, no fundo, sem adaptador; ainda não desenhado | [parte 12](12-revisao-da-caixa.md#12--altura-formato-e-o-encaixe-garmin) |
| Os furos do fundo | decisão do dono: membrana de ePTFE adesiva por dentro de cada furo | [parte 8](12-revisao-da-caixa.md#8--buzzer-e-barômetro) |
| A primeira prova impressa | os ajustes foram conferidos no pior caso (CC14); a rosca dos autoatarraxantes e o toque das teclas na membrana só se sentem impressos | regras CC14 e CX13 do [dry run da caixa](caixa/README.md) |
