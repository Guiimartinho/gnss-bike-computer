<div align="center">

# Hardware · GNSS Bike Computer

**Placa `gnssbike`, nRF54LM20A no módulo MinewSemi ME54BS13**

![Estado](https://img.shields.io/badge/estado-placa%20fabricada%2C%20caixa%20em%20CAD-EF6C00)
![Placa](https://img.shields.io/badge/placa-34%20%C3%97%2095%20mm%20%C2%B7%204%20camadas-0082FC)
![Caixa](https://img.shields.io/badge/caixa-60%2C2%20%C3%97%20111%20%C3%97%2018%20mm-0082FC)
![MCU](https://img.shields.io/badge/MCU-nRF54LM20A-00A9CE)
![DRC](https://img.shields.io/badge/DRC-0%20erros-2E7D32)
![Regras](https://img.shields.io/badge/regras%20de%20ficha-35%20cumpridas%2C%200%20violadas-2E7D32)
![Caixa medida](https://img.shields.io/badge/dry%20run%20da%20caixa-12%20cumpridas%2C%201%20sem%20medida-2E7D32)
![Montada](https://img.shields.io/badge/montada-n%C3%A3o-C62828)

</div>

![A placa vista em ângulo, com o USB-C na borda de cima, o módulo de rádio à esquerda e o receptor GNSS à direita](../docs/img/hardware/gnssbike-3d-angulo.png)

| | | |
|---|---|---|
| ![A caixa de 2026-12-10 vista de frente: a lente sobre a tela, as três teclas com as janelas dos LEDs entre elas, a janela do sensor de luz e a faceta com os dois módulos solares](../docs/img/hardware/gnssbike-3d-caixa-frente.png) | ![A caixa aberta, sem a tampa: na concha, a tela deitada sobre a placa, as três teclas, o módulo de rádio e o USB-C com o tampão](../docs/img/hardware/gnssbike-3d-caixa-aberta.png) | ![A caixa em vista explodida: a tampa, com a lente, as teclas e a faceta, erguida sobre a concha com a placa e o tampão do USB-C](../docs/img/hardware/gnssbike-3d-caixa-explodida.png) |
| *De frente: 60,2 × 111 × 18 mm desde 2026-12-10* | *Aberta: a tela deitada sobre a placa, na concha* | *Explodida: a tampa sobre a concha* |

![A montagem da caixa animada, em 31 passos: na bancada, a tampa recebe os dois módulos solares, a lente, o teclado e o chicote; na concha entram a célula, a placa e a tela; a tampa vira por cima e os parafusos fecham a caixa](../docs/img/hardware/montagem/montagem.gif)

*A caixa de 2026-12-10 ([caixa](caixa/README.md)) e a montagem dela, em 31 passos gerados do CAD ([13](13-montagem-da-caixa.md)).*

O hardware completo do aparelho: cada folha do esquemático, cada ligação, a
conta que justifica cada valor — e a placa, com as peças postas, o cobre
roteado e as vistas 2D e 3D. Nasce da especificação de
[`docs/14`](../docs/14-hardware-placa-nova.md), da avaliação de
[`docs/15`](../docs/15-avaliacao-componentes.md) e da lista validada de
[`docs/19`](../docs/19-lista-de-compras.md), e fecha o que faltava: os nós
com nome, os passivos com valor, e o mapa de pinos do
[devicetree](../zephyr_app/boards/gnss/gnssbike/) levado até o pino do
componente.

> [!WARNING]
> **A placa foi fabricada, mas nada foi montado nem medido.** As placas
> nuas da JLCPCB chegaram (registrado em 2026-12-09), e das peças o dono só
> comprou o módulo ME54BS13 e a tela JDI LPM027M128C. O CAD tem 166 peças,
> 118 redes, 2.683 segmentos e 769 vias, **todas as ligações roteadas** (0
> itens desconectados e 0 erros no DRC completo,
> [CAD](cad/README.md#o-acabamento-uma-ligação-de-cada-vez), 2026-10-19), e
> as regras das fichas medidas: 35 cumpridas, nenhuma violada e 2 com
> desvio aceito ([09](09-dry-run-da-pcb.md)). A caixa existe como proposta
> medida por um dry run próprio (12 regras cumpridas, 0 violadas e 1 ainda
> sem medida) e pelas regras em sólidos (19 cumpridas; só a do plugue do
> `J102` violada, na placa; [caixa](caixa/README.md)); nada foi impresso, e
> nenhum componente passou por bancada. A revisão do esquemático de
> 2026-10-18 ([11](11-revisao-do-esquematico.md)) achou 6 bloqueios,
> corrigidos no gerador antes da fábrica. A revisão da placa fabricada, de
> 2026-12-09 ([14](14-revisao-da-placa.md)), não achou bloqueio e achou 7
> graves, com o que fazer antes do pedido das peças, na montagem e no
> firmware. O mapa de pads do módulo só se prova com ele na mão, num teste
> de continuidade ([14](14-revisao-da-placa.md#m1--o-mapa-de-pads-do-me54bs13)),
> e a dobra das fitas das telas e a polaridade do LED do Azumo, com as
> peças. Seguem por confirmar o domínio de tensão dos pinos do nPM1300, o
> conector SWD, o cabo e o NTC da bateria pronta do AliExpress. Este aviso
> já disse "0 ligações sem trilha" com 47 em aberto: o DRC rodava só com
> erros, e os não roteados são aviso. Todo valor abaixo vem de ficha ou de
> conta feita aqui, e está marcado como tal. O que depende de decisão, de
> ficha por ler ou de medida está na lista de
> [Antes de mandar fabricar](#antes-de-mandar-fabricar).

## O CAD e o que sai dele

Tudo em [`cad/`](cad/) é **gerado por programa**, não desenhado à mão: o
esquemático, o footprint de cada peça, a colocação, o roteamento e as
vistas. A cadeia inteira e os comandos estão em
[`cad/README.md`](cad/README.md). Os arquivos que se leem ficam fora das
fontes, cada um na sua pasta (2026-09-26):

| Pasta | Arquivo | O que é |
|---|---|---|
| [`esquematico/`](esquematico/) | [`gnssbike-esquematico.pdf`](esquematico/gnssbike-esquematico.pdf) | as sete páginas do esquemático, com símbolo de peça de verdade |
| [`placa/`](placa/) | [`gnssbike-pcb.pdf`](placa/gnssbike-pcb.pdf) | sete páginas: uma por camada de cobre, mais a de conjunto |
| | [`gnssbike-2d.svg`](placa/gnssbike-2d.svg) | as quatro camadas numa folha só, para olhar rápido |
| | [`gnssbike-montagem.pdf`](placa/gnssbike-montagem.pdf) | o desenho de montagem, 166 peças com linha de chamada |
| [`caixa/`](caixa/README.md) | [`gnssbike-caixa.pdf`](caixa/gnssbike-caixa.pdf) e os `caixa-*.stl` | a proposta de caixa, medida pelo `dry_run_caixa.py`, e as peças para a primeira prova impressa |
| [`docs/img/hardware/`](../docs/img/hardware/) | `gnssbike-3d-frente.png`, `-tras.png`, `-angulo.png` | a placa vista de cima, de baixo e em ângulo, como sai na montagem da JDI (sem as peças que ela não leva, como o `J202`) |
| | `gnssbike-3d-montagem.png` | a pilha: display, placa e célula |
| | `gnssbike-3d-caixa-aberta.png`, `-frente.png`, `-explodida.png` | a caixa de 2026-12-10, aberta, de frente e explodida, com a placa e a tela dentro, pelo [`caixa_cad.py`](caixa/caixa_cad.py) |
| | `gnssbike-3d-cupons.png` | as peças de prova do primeiro pedido, pelo [`cupons.py`](caixa/cupons.py) ([12](12-revisao-da-caixa.md#o-primeiro-pedido-as-peças-de-prova)) |
| | `gnssbike-3d-caixa-conceito.png` | a caixa de 2026-10-27 ao lado do conceito arredondado que o dono aprovou ([12](12-revisao-da-caixa.md#o-conceito)) |
| [`docs/img/hardware/montagem/`](../docs/img/hardware/montagem/) | `montagem.gif`, `passo-01.png` a `passo-31.png` | a **montagem da caixa** animada e o fim de cada passo, pelo [`animacao.py`](caixa/animacao.py) ([13](13-montagem-da-caixa.md)) |
| [`docs/img/`](../docs/img/) | [`manual-de-montagem.svg`](../docs/img/manual-de-montagem.svg) | o **manual de montagem**: as peças em escala, o aparelho montado com dois cortes e os oito passos, com as medidas lidas da caixa e da placa. É da caixa de 2026-10-26: o gerador não roda com a de 2026-12-10, e a montagem de hoje, em 31 passos gerados do CAD, está no [13](13-montagem-da-caixa.md) |
| | [`chicote-solar.svg`](../docs/img/chicote-solar.svg) | como ligar os seis módulos solares na placa, com a caixa e o `J103` lidos dos arquivos. É da caixa de 2026-10-26: a de hoje leva só os dois módulos da faceta, e o chicote dela está no [13](13-montagem-da-caixa.md#o-chicote-dos-painéis) |

## Índice

| Documento | O que traz |
|---|---|
| [01 · Folhas do esquemático](01-esquematico.md) | as seis folhas, bloco a bloco, com todas as ligações |
| [02 · Cálculos](02-calculos.md) | cada valor de componente, com a conta e a origem |
| [03 · Lista de nós](03-netlist.md) | o esquemático como lista: nó, de onde sai, aonde chega |
| [04 · Placa e caixa](04-pcb-e-caixa.md) | tamanho, camadas, posicionamento, zonas proibidas |
| [05 · Materiais por folha](05-materiais.md) | o que cada folha consome, ligado à lista de compras |
| [06 · Conectores e pontos de teste](06-conectores-e-pontos-de-teste.md) | cada conector pino a pino, e onde encostar a ponta de prova |
| [07 · Sequências e proteção](07-sequencias-e-protecao.md) | em que ordem os trilhos sobem e descem, e o que protege o que sai da caixa |
| [08 · Plano de layout](08-layout.md) | regras de projeto, ordem de roteamento, terra e retorno, os nós críticos e a subida da primeira placa |
| [09 · Dry-run da placa](09-dry-run-da-pcb.md) | as regras das fichas e da IPC-2221 medidas no arquivo de CAD, com o que passa, o que falha e o que ninguém mediu |
| [10 · Dry-run de 2026-09-26](10-dry-run-2026-09-26.md) | placa roteada, esquemático, mecânica e contas, em três análises independentes: o que foi corrigido no dia e o que fica para o dono |
| [11 · Revisão do esquemático](11-revisao-do-esquematico.md) | a revisão de 2026-10-18 antes da fábrica: 6 bloqueios, 2 peças fora de venda ou em fim de vida, 15 graves, a correção de cada um e as decisões do dono |
| [12 · Revisão da caixa](12-revisao-da-caixa.md) | a caixa parte por parte (2026-10-18), e montada em sólidos de CAD com cada componente no tamanho real (2026-10-26): o que estava errado e o que mudou |
| [13 · Montagem da caixa](13-montagem-da-caixa.md) | a ordem de montagem com uma imagem 3D por passo, as peças e os materiais, e como fixar e vedar os painéis solares |
| [14 · Revisão da placa fabricada](14-revisao-da-placa.md) | a revisão de 2026-12-09 sobre a placa que a JLCPCB fabricou: nenhum bloqueio, 7 graves, e o que fazer antes do pedido das peças, na montagem e no firmware |
| [CAD](cad/README.md) | como o esquemático e a placa são gerados, e como se confere cada etapa |
| [Caixa](caixa/README.md) | a proposta de caixa em volta da placa: o gerador, o dry run de 13 regras, a medição em sólidos com 12 regras, o PDF, e os STL e STEP para imprimir |

## O aparelho em blocos

```mermaid
flowchart TB
    subgraph F1["Folha 1 · Energia"]
        USBC["USB-C<br/>HRO TYPE-C-31-M-12"] --> NPM["nPM1300<br/>PMIC e carregador"]
        CELL["LiPo 1S 2000 mAh"] --> GAUGE["MAX17262<br/>medidor, sensor 7 mΩ"]
        GAUGE --> NPM
        PV["6 módulos solares<br/>KXOB25-05X3F"] --> AEM["ADP5091<br/>colheita solar"]
        AEM --> GAUGE
        NPM --> RAILS(("3V0 · 3V3BL<br/>1V8 e SD3V0 sem carga"))
        CELL --> TPS["TPS7A02 1,8 V"] --> VBCKP(("VBCKP"))
    end

    subgraph F2["Folha 2 · MCU"]
        MOD["MinewSemi ME54BS13<br/>nRF54LM20A"]
        SWD["Tag-Connect TC2030-NL<br/>e J202, Cortex de 10 vias"] --- MOD
        PADS["pads do console<br/>uart20"] --- MOD
    end

    subgraph F3["Folha 3 · GNSS"]
        MAXF["u-blox MAX-F10S<br/>L1 + L5 · a 3,0 V, sem tradutor"]
        ANT1["antena de chip L1/L5<br/>Unictron H2UJ4U1H2Q0100"] --- JPRF["JP301<br/>escolhe a antena"]
        UFL["u.FL J302<br/>antena externa"] --- JPRF
        JPRF --- MAXF
    end

    subgraph F4["Folha 4 · Display"]
        FPC["J401 · Molex 503480-1000<br/>sinal das duas telas"] --- PANEL["JDI LPM027M128C<br/>8 cores, com luz"]
        FPC -.- SHARP["ou Sharp LS027B7DH01A<br/>nua ou Azumo 11103-06"]
        BOOST["TPS610997<br/>5 V da Sharp"] -.->|"JP401"| FPC
        BL["J402 e J403 · Molex 503480<br/>luz da JDI e do Azumo"] --- PANEL
    end

    subgraph F5["Folha 5 · Memória e sensores"]
        NOR["MX25R6435F<br/>8 MB"]
        SENS["BMP585 · BMI270<br/>MMC5603NJ · OPT3001"]
    end

    subgraph F6["Folha 6 · Interface"]
        KEYS["3 teclas<br/>XunPu TS-1088R"]
        BUZ["buzzer<br/>Same Sky CPT-12123"]
        RGB["LED RGB<br/>S4-3528RGBTA-A"]
    end

    RAILS --> F2
    RAILS --> F3
    RAILS --> F4
    RAILS --> F5
    RAILS --> F6
    MOD -.->|"spi00"| NOR
    MOD -.->|"i2c23"| SENS
    MOD -.->|"uart21"| MAXF
    MOD -.->|"spi22"| FPC
    MOD -.->|"i2c30"| NPM
    MOD -.->|"GPIO e PWM"| F6
```

## Referências que este esquemático segue

Seguir a referência de projeto quer dizer coisas diferentes para cada
bloco, e vale dizer exatamente qual foi usada em cada caso:

| Bloco | Referência seguida | Onde foi conferida |
|---|---|---|
| Rádio de 2,4 GHz e alimentação do MCU | **módulo ME54BS13**: casamento, antena de PCB e cristais são do módulo, não deste projeto; o que sobra para a placa é o desacoplamento, a zona livre da antena e os pads de USB, SWD e console | ficha MinewSemi ME54BS13 V1.0.0, de 2026-06-23 (pinagem, p. 6 a 9; regras de PCB, 7.2 e 7.3); a pinagem e as cotas do desenho mecânico estão transcritas em [`cad/parts.py`](cad/parts.py) e [`cad/footprints.py`](cad/footprints.py) |
| Caminho de energia | **configuração 1 da lista de referência da Nordic** para o nPM1300 (tabelas 39 e 40 da ficha), com os indutores e capacitores que ela pede | ficha nPM1300 v1.1, conferida em [15](../docs/15-avaliacao-componentes.md#detalhes-para-o-esquemático) |
| Colheita solar | **circuito de aplicação do ADP5091**, no lugar do AEM10900 desde 2026-09-24: os quatro divisores entre `REF` e `AGND` da figura 42, o MPPT da figura 45, os valores da tabela 8 e o indutor de 22 µH que a ficha fixa; o corte térmico, que o ADP5091 não tem, é um comparador externo | ficha ADP5091 Rev. A (D14145-0-5/17(A)), pinagem pela tabela 5 e pela figura 3 |
| Medidor de bateria | **circuito de aplicação do MAX17262** com sensor entre BATT e SYS | ficha Maxim |
| GNSS | **projeto de referência do MAX-F10S**: entrada com SAW, LNA e SAW já dentro do módulo; a placa entrega alimentação limpa, a linha de 50 Ω e a zona livre | ficha MAX-F10S R03, conferida em [15](../docs/15-avaliacao-componentes.md#gnss) |
| Display | fichas das duas telas e do conector: ordem dos 10 pinos, EXTMODE no VDD, VCOM pelo EXTCOMIN, e a tensão de cada tela no `JP401` | JDI LPM027M128C specification ver.02 (sinal em 1.4.1, luz em 1.4.2, desenho na p. 34) e LPM027M128**B** Ver.01; Sharp LCP-2110015A e LD-28305A; Azumo, desenho T7 de 2022-01-10; Molex SD-503480-001 ([06](06-conectores-e-pontos-de-teste.md#j401--display)) |

> [!IMPORTANT]
> **O documento de diretrizes de projeto de hardware do nRF54LM20 da
> Nordic não foi lido nesta sessão.** O que protege o projeto disso é o
> módulo: a parte de radiofrequência, que é onde essas diretrizes mandam,
> vem pronta no ME54BS13, e o que a placa faz em volta dele segue a ficha
> do módulo. Se o dono quiser o chip direto na placa algum dia, essas
> diretrizes passam a ser obrigatórias e este esquemático não serve como
> está. **O que muda com o ME54BS13 é a certificação:** a ficha V0.5.0 não
> traz nenhuma, e a V1.0.0 não foi lida quanto a isso — o BM20C trazia FCC,
> ISED, TELEC e conformidade europeia, e **esse aval não pode ser assumido
> aqui** ([abaixo](#fichas-que-precisam-ser-lidas)).

## Os dry-runs

O esquemático foi escrito e depois **revisado contra si mesmo e contra as
fontes**, duas vezes: em **2026-09-22**, sobre a primeira versão, e em
**2026-09-23**, sobre a versão completa, já com os cálculos novos e os
documentos [06](06-conectores-e-pontos-de-teste.md) e
[07](07-sequencias-e-protecao.md).

### O primeiro, em 2026-09-22

Duas passagens independentes: uma refez todas as contas e
procurou contradição interna, a outra conferiu folha por folha contra
[`docs/13`](../docs/13-placa-nova.md), [`14`](../docs/14-hardware-placa-nova.md),
[`15`](../docs/15-avaliacao-componentes.md), [`19`](../docs/19-lista-de-compras.md)
e o devicetree. Acharam **43 problemas**, sendo **6 graves**.

Vale dizer o que isso significa: quase todos os graves eram **erro de quem
escreveu o esquemático, não falha da especificação**. A especificação já
trazia o arranjo certo e o rascunho não a leu com cuidado suficiente.

| Grave | O que era | Como ficou |
|---|---|---|
| Direção dos canais do tradutor de nível | o rascunho pôs o `RX` num canal que vai do MCU ao receptor e o `RESET_N` num que vai do receptor ao MCU: **saída contra saída nos dois pares**, e o receptor nunca falaria com o MCU. Daí concluiu que "cinco sinais não cabem em quatro canais" e deixou o `EXTINT` sem componente | refeito: o `RESET_N` **não passa pelo tradutor** (dreno aberto, pull-up interno do módulo), e os quatro canais atendem `TX`, `EXTINT`, `RX` e `TIMEPULSE`, dois em cada sentido, como a [especificação](../docs/14-hardware-placa-nova.md#gnss) já dizia |
| Sensor do medidor de bateria | o rascunho criou um resistor externo de 7 mΩ e pinos `CSP`/`CSN` que o CI não tem. Montado assim, a resistência dobra e o medidor erra **toda** corrente | o sensor é **interno** à `MAX17262REWL+T`; a peça inventada saiu |
| `STO_CFG[1]` do AEM10900 | ausente de todos os arquivos. Pino de configuração aberto lê alto, e é ele que decide o limiar de carga da célula ao sol | ao `GND`, com os outros dois no `VINT`: H, L, H, carga até 3,90 V e corte em 3,01 V |
| `OE` do tradutor | não existia em nó nenhum; aberto, as saídas ficam indefinidas na partida | fixo no `VCCA` |
| `CSB` do BMP585 e do BMI270 | condição enunciada em prosa e sem nó: os dois nasceriam em SPI e o barramento não acharia ninguém | na tabela de [pinos de configuração](03-netlist.md#pinos-de-configuração-amarrados-em-cobre) |
| Acionamento do LED RGB | catodo direto no pino do MCU, com o anodo num trilho que chega a 5,5 V | um MOSFET por cor, com 1 kΩ, como a especificação já pedia |

### O segundo, em 2026-09-23

Sobre a versão completa, já com os cálculos novos e os documentos
[06](06-conectores-e-pontos-de-teste.md) e
[07](07-sequencias-e-protecao.md). Achou **65 problemas, 2 graves** — e de
novo quase tudo era erro de quem escreveu.

**Os dois graves foram na mesma peça, o LED RGB, em rodadas diferentes.**
Na primeira, o catodo estava no pino do MCU, cujo anodo chega a 5,5 V com o
cabo; entrou um MOSFET por cor. Na segunda descobriu-se que o **resistor
tinha ficado do lado errado**: o LED é de **anodo comum**, os três dies
dividem um pino, e com o resistor ali ele fica em paralelo com o die, que
passa a ver o `VSYS` nu. O resistor vai entre cada catodo e o seu MOSFET —
e a mesma inversão estava na luz do display.

Dos médios, os que mudaram o desenho: o resistor de série do `MISO` estava
na ponta que **recebe**, onde não amacia borda nenhuma; o divisor do
`DIS_STO_CH`, que é o único intertravamento sem firmware, **não tem
orientação definida em fonte nenhuma**; a derivação da tecla central para o
`SHPHLD` não estava dita como saindo depois do resistor; e a lista de
materiais montava **os dois** caminhos do termistor do colhedor, que é o
caso que mata a carga solar.

E quatro contas estavam erradas, com a pior no calor: dentro da caixa não é
"o carregador mais a perda dos reguladores", é **tudo o que entra pelo cabo
e não vira química na célula** — 1,89 W, que põem a caixa em **45,1 °C** a
25 °C de ambiente (44,7 na caixa do conceito, de 192 cm²; a proposta de
62 × 106 × 17 tem 189; a de 64 × 106 × 18,2, de 2026-10-19, tem 198 cm² e
dá 44,1; a de 68 × 106 × 18,2, de 2026-10-26, tem 207 cm² e dá 43,2; a de
60,2 × 111 × 18, de 2026-12-10, arredondada, tem 181 cm² de envoltória e dá
45,9: [02](02-calculos.md#calor-da-caixa-inteira)), no corte do JEITA ou
acima dele **antes de qualquer sol**. Por isso a carga caiu para 400 mA em
2026-12-10, decisão do dono, no devicetree e sem mudar a placa: 1,39 W, e a
caixa de 2026-12-10 fica em 40,4 °C.

### O que os dry-runs deixaram para trás

Dos 43 do primeiro, os 6 graves foram corrigidos na hora. Dos demais, os que mudavam o
circuito entraram em 2026-09-23 — a proteção das três teclas, os
resistores de série do buzzer e do SPI da flash, os pull-downs das portas
e dos sinais ativos altos, o capacitor de volume do módulo, a topologia do
painel solar, o orçamento do USB e os pontos de teste. O que **não** foi
fechado está na lista logo abaixo, e é de dois tipos: decisão do dono e
ficha por ler.

## Antes de mandar fabricar

Nada aqui é opinião: é o que precisa estar fechado para a placa poder ser
feita. Enquanto houver item aberto nas duas primeiras seções, **o
esquemático não está pronto para virar layout**.

### Decisões que são do dono

- [x] **Ligação da tecla central** — **decidido em 2026-09-26: ao `SHPHLD` e ao P1.27, com o Schottky `D107` isolando o pino do MCU** do nó do PMIC, que sobe até 5,5 V com o cabo. O firmware continua lendo a tecla pelo GPIO ([01](01-esquematico.md#folha-6--interface)).
- [x] **Alimentação do receptor GNSS** — **decidido em 2026-09-26: 3,0 V, no trilho do MCU**, `VIO_SEL` aberto (opção 1 da tabela 35 do manual de integração). O BUCK1 é de ±5 % e o projeto de 1,8 V pede ±2 %; o LDO de ±1 % custava 35 mW na bateria contra 11 mW da opção 1. Saíram o tradutor de nível e o LDO; o BUCK1 fica montado, sem carga ([02](02-calculos.md#o-receptor-no-3v0-e-o-1v8-sem-carga)).
- [x] **Corte térmico da carga solar** — **decidido em 2026-09-26: comparador TLV7031 com o divisor do NTC alimentado pelo painel**, saída em OU de diodos no `DIS_SW`. Só o lado quente; o frio está logo abaixo ([07](07-sequencias-e-protecao.md#o-corte-térmico-da-carga-solar)).
- [ ] **Carga solar abaixo de 0 °C** — o comparador só corta o lado quente, e uma célula de lítio carregada abaixo de zero deposita lítio metálico. Segundo comparador (a outra metade de um TLV7032) com a referência do frio, ou aceitar o risco pelo clima de uso ([01](01-esquematico.md#folha-1--energia)).
- [ ] **Célula de 60 mm numa placa com 58,1 mm entre as duas antenas** — a célula de 36 × 60 não cabe atrás da placa sem entrar 1,9 mm na área da antena GNSS ou na do módulo, que recusam metal; e o display de 61,8 mm cobre 7,2 mm da antena GNSS. Célula de até 58 mm, ou outra caixa ([04](04-pcb-e-caixa.md#as-duas-sombras-display-e-bateria)).
- [x] **Qual painel** — **decidido em 2026-09-23: o JDI LPM027M128C**, peça única de 2,7", 400 × 240, MIP de 8 cores e **com luz frontal integrada**, no lugar do par Sharp LS027B7DH01A + filme Azumo. Sem etapa de laminação, mesma resolução, consumo menor e cor. O que a decisão custa: R$ 776 contra US$ 90,06 do par, **sem canal autorizado e sem garantia**. Em 2026-10-18 a JDI saiu de venda: a decisão D1 manda comprar agora todas as telas do lote, mais duas de reserva, e a placa passou a aceitar também a Sharp, nua ou como o Azumo 11103-06, no mesmo `J401`, com um boost de 5 V para ela ([01](01-esquematico.md#folha-4--display), [19](../docs/19-lista-de-compras.md#display)).
- [x] **Qual antena** — **resolvida no CAD**: a **Unictron H2UJ4U1H2Q0100**, de 5 × 3 mm, no lugar da TE L000670 de 10,75 mm que não cabia na zona reservada. A zona da antena caiu de 40,5 × 14,5 para 15,0 × 9,35 mm e a peça passou a morar **na placa**, e não fora dela ([04](04-pcb-e-caixa.md#zonas-proibidas)).
- [ ] **Fechar a escolha do módulo** — este esquemático e o CAD usam o **MinewSemi ME54BS13**, e desde 2026-10-19 a [lista de compras](../docs/19-lista-de-compras.md#mcu-e-rádio) também, como peça consignada, com o Fanstel BM20C de alternativa. A [avaliação](../docs/15-avaliacao-componentes.md#módulo-do-mcu) guarda a escolha do BM20C de 2026-09-18, com uma nota do estado atual. Confirmar o ME54BS13 como escolha do projeto, com a certificação e o cristal abaixo em aberto, é decisão do dono.

### Fichas que precisam ser lidas

- [x] **Ordem das cinco vias do conector da luz** — **lida na spec ver.02, 1.4.2**: 1 a 4 são os catodos, um por LED, e 5 é o anodo comum, com o pino 1 do lado da fita de sinal ([06](06-conectores-e-pontos-de-teste.md#j402--luz-da-jdi)).
- [x] **Peça do conector de 5 vias** — o `J402` foi a HCTL HC-FPC-05-10-5RLTAG (LCSC C5213728) de 2026-09-25 a 2026-10-18, e é o **Molex 503480-0540** (LCSC C5527934) desde então: o HCTL pedia 3,0 mm de condutor exposto, e a fita da luz tem 2,2 a 2,8.
- [ ] **Domínio de tensão dos pinos digitais do nPM1300** — se for o `VSYS`, o `PMIC_INT` e o I²C da energia não casam com os 3,0 V do MCU ([02](02-calculos.md#pull-ups-do-i²c)).
- [ ] **De que lado do sensor interno ficam o `BATT` e o `SYS` do MAX17262** — trocar os dois inverte o sinal da corrente ([01](01-esquematico.md#folha-1--energia)).
- [ ] **Brown-out e `VSYSPOF` do nPM1300** — a partida suave já está levantada (cerca de 1,2 ms, 360 µs/V), estes dois não ([07](07-sequencias-e-protecao.md)).
- [x] **Pinagem do cabo Tag-Connect TC2030-CTX-NL** — conferida em 2026-09-25 na ficha oficial `TC2030-CTX_1.pdf`: o `nRESET` fica no contato **3** e o `SWO` no **6**. O projeto tinha o reset no 6 e **foi corrigido** ([06](06-conectores-e-pontos-de-teste.md#j201--depuração-swd)).
- [x] **Pad de cada GPIO do módulo** — **levantado**, da ficha ME54BS13 V1.0.0 (p. 6 a 9): os 80 pads estão transcritos em [`cad/parts.py`](cad/parts.py) (`PADS_ME54BS13`), e os 31 pinos desta placa, mais os dois reservados, saem todos neles ([01](01-esquematico.md#folha-2--mcu)).
- [ ] **Espelhamento do mapa de pads do ME54BS13** — a V1.0.0 e a V0.5.0 discordam de qual lado é qual. Conferir **num módulo real** que os `GND` `D0`, `E0` e `F0` ficam do lado do `VDD` (pad 19) antes de mandar fabricar. A placa foi fabricada sem essa prova: o teste de continuidade com o módulo comprado está na [14](14-revisao-da-placa.md#m1--o-mapa-de-pads-do-me54bs13) e decide antes do pedido das peças.
- [ ] **Certificação do ME54BS13** — a ficha V0.5.0 não traz nenhuma e a V1.0.0 não foi lida quanto a isso. O módulo que este esquemático descrevia antes, o Fanstel BM20C, trazia FCC, ISED, TELEC e conformidade europeia; **esse aval não vale para o ME54BS13 até alguém ler a ficha**.
- [ ] **Tolerância do cristal de 32,768 kHz do módulo** — o ANT+ pede ±50 ppm e essa tolerância **não está levantada para o ME54BS13**. Perguntar à MinewSemi, e medir o LFCLK contra o 1 PPS do receptor no protótipo.
- [ ] **Um termistor para o corte térmico, não dois** — o `RT101` da placa é o do comparador; a via 4 do `J102` (`TH_MON`) fica sem montar. Em paralelo dão 5 kΩ e o comparador corta a carga solar com cada NTC a 25,7 °C ([01](01-esquematico.md#folha-1--energia)).
- [x] **Pinagem do TLV7031** — **conferida na revisão de 2026-10-18** (ficha SLVSE13J): o símbolo tinha a pinagem da TLV7031S e foi renumerado para a TLV7031DCKR (1 `OUT`, 2 `V−`, 3 `IN+`, 4 `IN−`, 5 `V+`), com o código C2863637; a alimentação passou ao `VBAT_SYS`, dentro dos 1,6 a 6,5 V da ficha. A faixa de modo comum das entradas não está registrada, e as entradas ficam entre 0 e os 2,07 V do painel em vazio ([07](07-sequencias-e-protecao.md#o-corte-térmico-da-carga-solar)).
- [x] **Indutor do ADP5091** — o `L103` é o **Sunlord SPH252012H220MT** (22 µH, Isat 0,45 A, 1008, LCSC C98385), no land de 1008 desenhado; o AEM10900 e o seu 4,7 µH saíram em 2026-09-24 ([02](02-calculos.md#colheita-solar)).
- [ ] **Os seis pinos do ADP5091 sem nó** — `REF` ganhou nó em 2026-09-26 (os divisores do `TERM` e do `SETSD` penduram nele, figura 42 da ficha, e não no `BAT` como estava); ficam abertos `SETPG`, `SETHYST`, `PGOOD` e `LLD` (saídas e ajustes do `PGOOD`, que ninguém lê) e `BACK_UP` (sem célula primária; `SETBK` ao `AGND` como a ficha manda). Conferir na Rev. A se `SETPG`/`SETHYST` abertos são aceitos ([03](03-netlist.md#pinos-de-configuração-amarrados-em-cobre)).
- [ ] **O que o código do Azumo entrega** — o desenho T7 de 2022-01-10 põe a LS027B7DH01A na lista de peças do 11103-06, um módulo só, e a lista de compras de 2026-09-18 o tratava como filme a laminar sobre uma Sharp à parte. Conferir com a Azumo antes de pedir ([19](../docs/19-lista-de-compras.md#display)).

### O que precisa de bancada

- [ ] **Painel com um módulo tapado** — confirmar que o arranjo em paralelo sem diodo perde pouco ([02](02-calculos.md#série-ou-paralelo)).
- [ ] **Calor do carregador na caixa vedada** — 1,50 W no pior caso põem a junção perto de 73 °C e a caixa inteira de 8 a 16 °C acima do ambiente; o corte por temperatura da célula pode disparar antes do fim da carga, e ao sol isso fica pior ([02](02-calculos.md#calor-do-carregador), [calor da caixa](02-calculos.md#calor-da-caixa-inteira)).
- [ ] **Isolação entre a antena do GNSS e a do rádio** — o S21, não só a geometria ([04](04-pcb-e-caixa.md#as-duas-antenas)).
- [ ] **A luz do Azumo** — o `R410` de 39,2 Ω dá 13 mA com a tensão direta de 2,8 V e 8 mA com 3,0 V, as duas pontas do desenho; a polaridade fica em jumpers (`JP402` e `JP403`, ou `JP404` e `JP405`) porque o desenho T7 e a folha de 2020 se contradizem: teste de diodo antes de montar ([06](06-conectores-e-pontos-de-teste.md#j403--luz-do-azumo-no-verso)). Com a JDI, a luz tem um resistor de 150 Ω por catodo.
- [x] **A dobra das fitas da JDI** — desde 2026-10-26 a caixa põe a placa 0,7 mm à esquerda e a tela 0,7 à direita, com bolso só da JDI: dobrada em C, cada fita alcança saindo do vidro em qualquer altura até 2,2 mm, com a fita mais curta, o reforço mais longo e o jogo da tampa, da placa e do conector ([12, parte 11](12-revisao-da-caixa.md#a-segunda-passada-com-a-placa-fabricada)).
- [ ] **O plugue da bateria no `J102`** — encaixado, o SH sai 2,0 mm da boca e apoia no `R606` e no `R114` (0402). A placa já foi fabricada, e a saída é na montagem. O `R114` só liga a via 2 do `J103`, vazia desde que a caixa leva só os dois painéis da faceta (2026-12-09): pode ficar de fora. Para o `R606`: soldar o cabo da bateria direto nas ilhas do `J102` (recomendado), ou deixar o `R606` de fora com um fio fino da ilha da chave à rede `KEY_R` ([13](13-montagem-da-caixa.md#o-que-ainda-falta)).

### O que falta definir

- [x] **Pilha de camadas do fabricante** — JLCPCB JLC04081H-3313, com impedância controlada e vias em ilha cheias e tampadas (POFV); as larguras saem de [`cad/impedancia.py`](cad/impedancia.py): 0,15 mm para 50 Ω e o par USB de 0,15 mm a 0,2 de vão para 90 Ω ([CAD](cad/README.md#a-pilha-e-o-pedido-de-fabricação)).
- [x] **Arquivos para cotar na JLCPCB** — `cad/make_fab.py` gera o Gerber, a furação, e a BOM e o CPL de cada tela, com o LEIA-ME das opções do pedido, em `fabricacao/` ([CAD](cad/README.md#a-pilha-e-o-pedido-de-fabricação)). Cotar não é fabricar: as escolhas e confirmações desta lista vêm antes do pedido.
- [ ] **Bancada do rádio com a tela** — o RSSI e a taxa do BLE com a tela atualizando, e o USB High-Speed nos dois lados do plugue: os desvios aceitos da `RF9` e do `C210` e as amarrações do USB-C ([09](09-dry-run-da-pcb.md#resultado-de-2026-10-19-com-o-roteamento-fechado)).
- [x] **Atribuição das quatro vias do conector da luz do Azumo** — pelo desenho T7, a fita tem dois pads de 0,80 mm a passo de 1,00 mm, e cada um cobre duas vias do `J403` (1-2 e 3-4); qual par é o anodo fica nos jumpers de polaridade, logo acima ([06](06-conectores-e-pontos-de-teste.md#j403--luz-do-azumo-no-verso)).
- [x] **Redesenhar a área da antena de chip pela figura 5-1 da Unictron** — feito em 2026-10-19: o `C305` e o `C306` deitados na borda, nas pontas do recorte, cada um no fim da faixa de 0,35 mm que vem do pino de terra da antena, com a outra ponta no terra de fora do recorte, e os valores no pino que a figura 8-1 manda ([11](11-revisao-do-esquematico.md#correções-aplicadas)). A sintonia é de bancada.
- [x] **Terminar o roteamento** — fechado em 2026-10-19: o `route.py` faz a placa base e o `acabar.py` fecha o resto, uma ligação de cada vez; o DRC completo dá 0 itens desconectados e 0 erros, sem trilha nem via solta ([CAD](cad/README.md#o-acabamento-uma-ligação-de-cada-vez)).
- [ ] **Códigos da LCSC que faltam** — 48 resistores, seis jumpers de 0 Ω, os LEDs de carga, os conectores `J102` e `J103` e as chaves do LED RGB não têm código no gerador, e o conector SWD `J202` não foi escolhido ([05](05-materiais.md#o-que-ainda-não-tem-código-de-compra)).
- [ ] **Cabo da bateria pronta** — a bateria é de prateleira, do AliExpress (requisito do dono, 2026-10-26), e o dono crimpa a SHR-06V-S-B no cabo dela. O cobre segue a proposta de [06](06-conectores-e-pontos-de-teste.md#j102--bateria) desde 2026-09-26 (1 e 6 `VBAT+`, 2 e 5 `GND`, 3 `NTC_BAT`, 4 reservada); até então tinha 1, 4 e 6 com os outros soltos, e um cabo feito como o documento pedia punha o positivo no `GND`. Falta conferir os fios da bateria que chegar e pôr o B do NTC dela no `thermistor-beta` do devicetree (`thermistor-ohms = <0>` se vier sem NTC).
- [ ] **Ordem das quatro vias do chicote do painel** — a tabela de [J103](06-conectores-e-pontos-de-teste.md#j103--painel-solar) segue a ordem dos pinos do footprint; confirmar o contato 1 na marca da carcaça `ZHR-4` antes de crimpar.

## Verificação

```sh
python tools/docs/mermaid_check.py     # diagramas
python tools/docs/links_check.py       # links e âncoras
python tools/fw/board_check.py         # o mapa de pinos do firmware
python hardware_gnssbike/net_check.py  # a lista de nós contra o devicetree
python tools/docs/solar_harness_drawing.py  # o desenho do chicote solar
python tools/docs/assembly_manual.py        # o manual de montagem (caixa de 2026-10-26; falha com a de hoje)
```

O `net_check.py` é deste esquemático: lê a [lista de nós](03-netlist.md) e
o devicetree da placa e confere **cinco coisas, todas no nível do pino do
MCU** — pino do firmware ausente do esquemático, pino do esquemático que o
firmware não usa, pino em dois nós, pino além do tamanho da porta e nome
de nó repetido.

> [!IMPORTANT]
> **Ele não confere o circuito.** Não vê dois acionadores no mesmo nó, não
> vê entrada flutuando, e não enxerga nada fora das tabelas com coluna
> "Pino do MCU" — de modo que `STO_CFG[1]`, `OE`, `CSB` e `EXTMODE` estão
> fora do alcance dele. Ele imprimiu "esquemático e devicetree batem" com
> três erros elétricos graves dentro, que só a revisão de 2026-09-22
> achou. Passar no `net_check.py` quer dizer que os pinos do MCU batem com
> o firmware, e nada mais.
