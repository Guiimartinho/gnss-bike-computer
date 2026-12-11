<div align="center">

# GNSS Bike Computer

**Computador de bordo para ciclismo com GPS: segmentos do Strava em tempo real, percursos, altimetria por fusão de sensores e sensores sem fio. Portado do stravaV10 para Zephyr, do nRF52840 da myStravaB V3 para o nRF54LM20A de uma placa própria com GNSS de banda dupla e painel solar.**

![MCU](https://img.shields.io/badge/MCU-nRF52840%20%7C%20nRF54LM20A-00A9CE)
![SDK](https://img.shields.io/badge/nRF%20Connect%20SDK-v3.3.0-00A9CE)
![RTOS](https://img.shields.io/badge/Zephyr-4.3.99-7929D2)
![Rádio](https://img.shields.io/badge/r%C3%A1dio-BLE%20%2B%20ANT%2B-0082FC)
![Linguagem](https://img.shields.io/badge/C-C11-A8B9CC?logo=c&logoColor=white)
![Testes](https://img.shields.io/badge/testes%20de%20host-1026%20casos-2E7D32)
![CI](https://img.shields.io/badge/CI-desligado-lightgrey)
![Estado](https://img.shields.io/badge/estado-port%20em%20andamento-EF6C00)
![Licença](https://img.shields.io/badge/licen%C3%A7a-CC%20BY--NC%204.0-2E7D32)

<img src="docs/img/vitrine/vitrine.gif" width="360" alt="O aparelho montado, visto de frente, passando pelas 44 telas do firmware: a partida, a busca de satélites, as quatro páginas do CRS, os segmentos, a notificação, o menu, o percurso com o mapa, o radar, o perfil e as subidas, a queda, os treinos, o rolo, o modo de depuração, os ajustes, o alarme, o modo USB, a atualização, a energia e o desligamento">

*O aparelho de frente, com as 44 telas da interface na ordem de um passeio, e a tecla de cada passo afundando antes da tela seguinte. É um render da caixa do gerador, e as telas são o próprio código do firmware desenhado no PC ([`docs/telas`](docs/telas/README.md)): nada foi montado, veja o aviso abaixo. Sai do [`vitrine.py`](hardware_gnssbike/caixa/vitrine.py).*

</div>

O projeto leva para o nRF Connect SDK o **stravaV10**, firmware aberto de Vincent Gollé para a placa **myStravaB V3**: um aparelho em retrato com LCD de memória Sharp, GNSS MediaTek, barômetro, acelerômetro, medidor de bateria, microSD e rádio BLE + ANT+. O código original fica em [`legacy/`](legacy/) como referência de comportamento; o port em C puro sobre Zephyr fica em [`zephyr_app/`](zephyr_app/) e compila para o nRF54LM20 DK, para a placa do projeto (`gnssbike/nrf54lm20a/cpuapp`) e ainda para o nRF52840-DK, que saiu de uso. A próxima placa é própria, com o nRF54LM20A, GNSS de banda dupla, tela colorida e painéis solares na caixa que estendem a autonomia, sem sustentar o aparelho sozinhos; a especificação e a avaliação dos componentes estão em [`docs/`](docs/README.md).

> [!WARNING]
> O port **compila e passa nos testes de host, mas nunca rodou em placa nem nos DKs**. Segmentos, percursos, sensores BLE e ANT+, log no SD e a interface do legacy ainda não funcionam de ponta a ponta. A placa nova foi fabricada e chegou, mas nada foi montado nem medido: das peças, só o módulo ME54BS13 e a tela JDI foram comprados. O estado de cada área está em [docs/10-status-do-port.md](docs/10-status-do-port.md).

## Índice

- [Visão geral](#visão-geral)
- [Placa nova](#placa-nova)
- [Ao lado dos comerciais](#ao-lado-dos-comerciais)
- [Funcionalidades](#funcionalidades)
- [Início rápido](#início-rápido)
- [Estrutura](#estrutura)
- [Documentação](#documentação)
- [Estado e próximos passos](#estado-e-próximos-passos)
- [Créditos e licenças](#créditos-e-licenças)

## Visão geral

```mermaid
flowchart LR
    subgraph DEV["myStravaB V3 · nRF52840"]
        MODEL["modelo<br/>altitude, potência,<br/>segmentos, percurso"]
        VUE["interface<br/>LCD LS027 + 3 botões"]
        LOG["log no microSD"]
    end
    GNSS["GNSS M10578-A3"] -->|NMEA| MODEL
    SENS["BME280 · FXOS8700 · STC3100"] -->|I2C| MODEL
    SENSORS["frequência cardíaca, cadência,<br/>potência, rolo"] -->|"ANT+ / BLE"| MODEL
    PHONE["celular<br/>Komoot, LNS"] -->|BLE| MODEL
    MODEL --> VUE
    MODEL --> LOG
    PC["PC"] <-->|"USB / stravaAP"| DEV
```

## Placa nova

<div align="center">

![A placa roteada em 3D, vista em ângulo: o USB-C na borda de cima, o módulo de rádio à esquerda e o receptor GNSS à direita](docs/img/hardware/gnssbike-3d-angulo.png)

*A placa `gnssbike` roteada, 34 × 95 mm em 4 camadas, como sai na montagem da JDI, gerada por programa a partir dos documentos de `hardware_gnssbike/`.*

</div>

| | |
|---|---|
| ![A frente da placa: na borda esquerda, os dois conectores da tela, o J402 da luz da JDI em cima e o J401 do sinal embaixo; o receptor GNSS no alto, as três teclas no meio, o USB-C e o módulo de rádio embaixo](docs/img/hardware/gnssbike-3d-frente.png) | ![O verso da placa: o buzzer, o conector do painel solar J103 e as ilhas do J403, da luz do Azumo, vazias na montagem da JDI](docs/img/hardware/gnssbike-3d-tras.png) |
| *Frente: os dois conectores da tela, na borda esquerda: o `J402`, da luz da JDI (5 vias), e o `J401`, do sinal (10 vias), que serve às duas telas* | *Verso: o buzzer, o `J103` do painel solar e as ilhas do `J403`, que recebe a luz do Azumo na montagem da Sharp* |

| | | |
|---|---|---|
| ![A caixa de 2026-12-10 vista de frente: a lente sobre a tela, as três teclas com as janelas dos LEDs entre elas, a janela do sensor de luz e a faceta com os dois módulos solares](docs/img/hardware/gnssbike-3d-caixa-frente.png) | ![A caixa aberta, sem a tampa: na concha, a tela deitada sobre a placa, as três teclas, o módulo de rádio e o USB-C com o tampão](docs/img/hardware/gnssbike-3d-caixa-aberta.png) | ![A caixa em vista explodida: a tampa, com a lente, as teclas e a faceta, erguida sobre a concha com a placa e o tampão do USB-C](docs/img/hardware/gnssbike-3d-caixa-explodida.png) |
| *De frente: a caixa proposta, 60,2 × 111 × 18 mm desde 2026-12-10, medida montada em sólidos de CAD* | *Aberta: a tela deitada sobre a placa, na concha* | *Explodida: a tampa com a lente, as teclas e a faceta sobre a concha* |

<div align="center">

![A montagem da caixa animada, em 31 passos: na bancada, a tampa recebe os dois módulos solares, a lente, o teclado e o chicote; na concha entram a célula, a placa e a tela; a tampa vira por cima e os parafusos fecham a caixa](docs/img/hardware/montagem/montagem.gif)

*A montagem da caixa de 2026-12-10, em 31 passos gerados do CAD pelo [`animacao.py`](hardware_gnssbike/caixa/animacao.py); cada passo, com as peças e os materiais, está em [`hardware_gnssbike/13`](hardware_gnssbike/13-montagem-da-caixa.md).*

</div>

A caixa foi desenhada em volta da placa real ([`hardware_gnssbike/caixa/`](hardware_gnssbike/caixa/README.md); as decisões do dono sobre o lado de fora, de 2026-12-09, em [`hardware_gnssbike/12`](hardware_gnssbike/12-revisao-da-caixa.md#as-decisões-dos-11-itens)); a placa, dimensionada pelo circuito e **não** pela caixa, tem 34 × 95 mm em 4 camadas e a entrada para os módulos solares, dos quais a caixa de 2026-12-10 usa só os dois da faceta. A escolha de cada componente, com os números dos datasheets, está em [docs/15-avaliacao-componentes.md](docs/15-avaliacao-componentes.md); a lista de compras, validada peça a peça, em [docs/19-lista-de-compras.md](docs/19-lista-de-compras.md).

A placa saiu de um **arquivo de CAD**, gerado por programa e **roteado por
inteiro** em 2026-10-19: 138 componentes na montagem da JDI (146 na da
Sharp), 118 redes, 2.683 trechos de trilha e 769 vias. O DRC completo dá 0
itens desconectados e 0 erros, e as regras que as fichas dos componentes e a
IPC-2221B impõem, medidas uma a uma, dão 35 cumpridas, 2 com desvio aceito
pelo dono e conferência de bancada, e nenhuma violada
([dry run de 2026-10-19](hardware_gnssbike/09-dry-run-da-pcb.md#resultado-de-2026-10-19-com-o-roteamento-fechado)).
Os arquivos de fábrica da JLCPCB e as listas de compra da Mouser, da LCSC e
da DigiKey saem por script ([19](docs/19-lista-de-compras.md#compra-na-mouser)).
A caixa existe como proposta em volta da placa, medida por um dry run
próprio (12 regras cumpridas, nenhuma violada, 1 ainda sem medida) e
montada em sólidos de CAD (19 regras cumpridas; só a do plugue do `J102`
violada, na placa). A placa foi fabricada pela JLCPCB e chegou, mas nada
foi montado nem impresso, e nenhum componente passou por bancada; a
revisão da placa fabricada está em
[`hardware_gnssbike/14`](hardware_gnssbike/14-revisao-da-placa.md). O
esquemático, a placa, a caixa e como se confere cada etapa estão em
[hardware_gnssbike/](hardware_gnssbike/README.md).

```mermaid
flowchart LR
    MCU["MinewSemi ME54BS13<br/>nRF54LM20A, BLE e ANT+"]
    GNSS2["u-blox MAX-F10S<br/>L1 + L5, 46,8 mW"] -->|UART| MCU
    LCD2["JDI LPM027M128C de 8 cores, com luz,<br/>ou Sharp com a luz do Azumo"] ---|"SPI pelo J401"| MCU
    PWR["nPM1300, ADP5091, MAX17262<br/>USB-C e painel solar"] -.->|I2C| MCU
    SENS2["BMP585, BMI270,<br/>MMC5603NJ, OPT3001"] -->|I2C| MCU
    MEM["flash MX25R6435F<br/>8 MB, soldada"] ---|SPI| MCU
```

| Bloco | Escolha | Por quê |
|---|---|---|
| Carga | nPM1300 no USB-C, ADP5091 no painel, MAX17262 na célula | o painel carrega com o aparelho desligado e corte térmico próprio; o USB bloqueia a carga solar no hardware |
| GNSS | u-blox MAX-F10S, banda dupla L1 + L5, com o MAX-M10N-10B (só L1) no mesmo footprint | 1 m de CEP contra 1,5 m, e o código do L5 contra o multipercurso de prédio e mata. Custa autonomia: o aparelho gasta cerca de 58 mW e dura cerca de 115 h sem sol, e o painel devolve de 23 a 46 min por hora de sol em vez de cobrir o consumo. Com o M10N em LEAP seriam cerca de 21 mW e 310 h (estimativas) |
| Tela | JDI LPM027M128C de 8 cores, **com luz frontal integrada** (escolha do dono em 2026-09-23); de reserva, a Sharp LS027B7DH01A, nua ou como o módulo Azumo 11103-06, que traz a luz | as duas entram pelo mesmo conector de sinal, o `J401` (10 vias, contato dos dois lados), na borda esquerda da placa, e a luz tem conector próprio: o `J402` (5 vias), ao lado dele, na JDI, e o `J403` (4 vias, no verso) no Azumo. A montagem da Sharp leva também o boost de 5 V. O firmware atende as duas pelo mesmo driver, em retrato, com um tema para cada |
| USB e armazenamento | USB-C HRO TYPE-C-31-M-12 e flash MX25R6435F soldada | caixa sem tampas e sem cartão solto na vibração |

## Ao lado dos comerciais

De frente e na mesma escala, o aparelho ao lado dos ciclocomputadores que se vendem hoje. Medidas, telas, baterias e preços são os publicados pelos fabricantes, lidos em 2026-12-10. Os comerciais aparecem como volumes simplificados nas medidas publicadas, porque as fotos dos fabricantes não podem entrar num repositório público; o nosso é a caixa do gerador, ainda não montada nem impressa. A imagem e a tabela saem do mesmo programa, o [`comparativo.py`](hardware_gnssbike/caixa/comparativo.py).

<div align="center">

![Os aparelhos de frente, em escala, em três filas, cada uma aberta pelo GNSS Bike Computer: Garmin Edge 550, Edge Explore 3, Edge 1060 e Edge 1050; Wahoo ELEMNT BOLT 3 e ROAM 3, Hammerhead Karoo e COROS DURA 2 SOLAR; iGPSPORT BSC300T e BiNavi e Bryton Rider S810, cada um com as medidas, o peso, a tela, a bateria e o preço embaixo](docs/img/vitrine/comparativo.png)

</div>

| Aparelho | Ano | L × A × P (mm) | Peso | Tela | Bateria | GNSS | Rádios | Solar | Preço (EUA) |
|---|---|---|---|---|---|---|---|---|---|
| **GNSS Bike Computer** (este projeto) | em projeto | 60,2 × 111 × 18 | não montado | 2,7″ 240 × 400, MIP JDI LPM027M128C, 8 cores, com luz, sem toque | ≈ 113 a 143 h, cálculo para a célula de 2500 mAh ([docs/13](docs/13-placa-nova.md#orçamento-de-energia)), sem medir | L1 + L5 (u-blox MAX-F10S) | ANT+, BLE | sim | só as peças: ≈ US$ 225 ([docs/19](docs/19-lista-de-compras.md#custo), estimativa de 2026-09-23, sem bateria, placa e montagem) |
| [Garmin Edge 550](https://www.garmin.com/en-US/p/1630737/#specs) | 2025 | 54,6 × 92,2 × 16,8 | 110 g | 2,7″ 420 × 600, LCD em cores, sem toque | 12 a 36 h | multibanda | ANT+, BLE, Wi-Fi | não | US$ 499,99 |
| [Garmin Edge Explore 3](https://www.garmin.com/en-US/p/1980980/#specs) | 2026 | 53,8 × 104,5 × 18 | 118,8 g | 3″ 360 × 640, LCD em cores, toque | 16 a 48 h | banda única | ANT+, BLE | não | US$ 399,99 |
| [Garmin Edge 1060](https://www.garmin.com/en-US/p/1967830/#specs) | 2026 | 58,5 × 107 × 16,3 | 142 g | 3,5″ 480 × 800, LCD em cores, toque | 20 a 60 h | multibanda | ANT+, BLE, Wi-Fi | não | US$ 799,99 |
| [Garmin Edge 1050](https://www.garmin.com/en-US/p/1196129/#specs) | 2024 | 60,2 × 118,5 × 16,3 | 161 g | 3,5″ 480 × 800, LCD em cores, toque | 20 a 60 h | multibanda | ANT+, BLE, Wi-Fi | não | US$ 699,99 |
| [Wahoo ELEMNT BOLT 3](https://support.wahoofitness.com/hc/en-us/articles/26243351942290-ELEMNT-BOLT-3-2025-Product-Information) | 2025 | 47 × 83 × 24 | 84 g | 2,3″ 240 × 360, TFT em cores, sem toque | 20 h | multibanda | ANT+, BLE, Wi-Fi | não | US$ 349,99 |
| [Wahoo ELEMNT ROAM 3](https://support.wahoofitness.com/hc/en-us/articles/26243291046034-ELEMNT-ROAM-3-2025-Product-Information) | 2025 | 53 × 96 × 24 | 109 g | 2,8″ 320 × 480, TFT em cores, toque | 25 h | multibanda | ANT+, BLE, Wi-Fi | não | US$ 464,99 |
| [Hammerhead Karoo](https://support.hammerhead.io/hc/en-us/articles/25687624385691-Karoo-Hardware-Specifications) | 2024 | 61,7 × 102,8 × 19,9 | 118,1 g | 3,2″ 480 × 800, LCD transflexivo em cores, toque | 15 a 35 h | multibanda | ANT+, BLE, Wi-Fi | não | US$ 525,00 (a loja da SRAM não abriu para leitura; valor do índice de busca) |
| [COROS DURA 2 SOLAR](https://coros.com/us/dura2solar/specs) | 2026 | 58 × 117 × 17 | 99 g | 3,5″ 336 × 620, MIP Sharp, toque | 70 a 120 h + sol | L1 + L5 | ANT+, BLE, Wi-Fi | sim | US$ 499,00 |
| [iGPSPORT BSC300T](https://www.igpsport.com/product/bsc300t) | n/d | 53 × 82 × 14,1 | 67 g | 2,4″ 240 × 320, transflexiva em cores, toque | 20 h | banda única | ANT+, BLE | não | US$ 109,90 |
| [iGPSPORT BiNavi](https://www.igpsport.com/product/binavi) | 2025 | 60 × 101 × 14,5 | 103 g | 3,5″ 320 × 480, transflexiva em cores, toque | 35 h | L1 + L5 | ANT+, BLE | não | US$ 239,90 |
| [Bryton Rider S810](https://cdn.shopify.com/s/files/1/0875/4508/6234/files/UM_S810_EN.pdf) | 2025 | 57,6 × 102,5 × 15,8 | 116 g | 3,5″, TFT em cores, toque | 50 h | multibanda não declarada | ANT+, BLE | não | n/d (o site da Bryton não abriu para leitura) |

- **Bateria:** o número do fabricante, do uso exigente (multibanda, sensores, luz e mapa) ao econômico; a Garmin só publica esses dois. A nossa é cálculo, nunca medida: o número real sai do PPK2.
- **Peso:** o nosso fica em aberto até a primeira caixa impressa e montada.
- **Preço:** a loja dos EUA, sem promoção. O nosso é só a soma das peças de uma placa, sem a bateria, a placa de circuito, a montagem e a caixa.
- **Onde o nosso fica atrás:** sem Wi-Fi, sem toque e sem mapa de ruas (o percurso é a linha do arquivo), com 240 × 400 pixels em 8 cores, quando a maioria dos comerciais da tabela passa de 320 × 480 em LCD colorido. E, antes de tudo, ele ainda não existe montado: tudo o que é nosso na tabela é projeto.
- **Onde fica à frente, no papel:** banda dupla L1 + L5 junto com painel solar, que na tabela só o COROS DURA 2 SOLAR também tem, e a tela MIP refletiva, que se lê ao sol com a luz apagada.

## Funcionalidades

| Funcionalidade | Legacy | Port |
|---|---|---|
| Segmentos do Strava com avanço contra o recorde | sim | lógica portada, sem carga de dados |
| Percurso com mapa e zoom | sim | parcial, não ligado |
| Altitude por Kalman de 3 estados, subida, inclinação | sim | portado com diferenças |
| Potência estimada | sim | fórmula diferente |
| Sensores ANT+ (FC, velocidade e cadência, rolo FE-C) | sim | a pilha do add-on `sdk-ant` compila com o NCS v3.3.0 (`ANT=1`) e o firmware abre canal escravo; **nenhum canal abre de fato**, porque os perfis ficam fora do repositório e `GNSS_ANT_*_DEV_TYPE` valem 0 |
| BLE (potência, posição do celular, Komoot) | sim | parcial |
| Zonas de potência, suffer score, variabilidade da FC | sim | portados e testados, sem dados reais |
| Log no microSD e download pelo PC | sim | FatFs de verdade, gravado pelo serviço de armazenamento; não testado com cartão |
| USB serial e mass storage | sim | serviço `usb` no build (CDC dos comandos e o disco do ciclista); não testada com cabo |
| Telas em retrato, menu, notificações, botões | sim | LVGL no firmware com driver próprio da tela, 44 quadros testados no PC; nunca vistos num painel |

## Início rápido

**Pré-requisitos** (Windows): nRF Connect SDK v3.3.0 em `C:\ncs` com o toolchain `936afb6332`, SEGGER J-Link, nRF54LM20 DK (o nRF52840-DK ainda compila, mas saiu de uso). Para o ANT, o add-on `sdk-ant` em `C:\ncs\sdk-ant`, depois de aceitar o acordo ANT+ ([07](docs/07-radio-ant-ble.md#ant-no-ncs-v330)). Para os testes de host: MinGW-w64 GCC, CMake e Ninja. Detalhes em [docs/03-ambiente-build.md](docs/03-ambiente-build.md).

Código: [github.com/Guiimartinho/gnss-bike-computer](https://github.com/Guiimartinho/gnss-bike-computer) (`git clone https://github.com/Guiimartinho/gnss-bike-computer.git`).

```sh
# Git Bash, na raiz do repositório
bash tools/fw/fw.sh build          # compila o zephyr_app (sysbuild) para o nRF54LM20 DK
bash tools/fw/fw.sh flash          # grava no DK pelo J-Link
BOARD=gnssbike/nrf54lm20a/cpuapp BUILD_DIR=zephyr_app/build_custom bash tools/fw/fw.sh build   # a placa do projeto
ANT=1 bash tools/fw/fw.sh build pristine   # com a pilha ANT do sdk-ant
bash tools/fw/host_tests.sh        # 61 conjuntos, 1026 casos
python tools/ui/render_screens.py  # desenha os 44 quadros no PC (docs/telas)
python tools/docs/mermaid_check.py # valida os diagramas da documentação
```

No `cmd` ou com duplo clique: `build.bat`, `flash.bat`, `recover.bat`, `serial.bat COMx`.

O CI (`.github/workflows/ci.yml`) está **desligado**: só roda à mão, pela aba Actions do GitHub ([detalhes](docs/03-ambiente-build.md#ci)).

## Estrutura

```mermaid
flowchart TB
    ROOT["gnss_bike_computer/"]
    ROOT --> ZA["zephyr_app/<br/>port Zephyr: src, include, boards, modules, tests/host"]
    ROOT --> LEG["legacy/<br/>stravaV10 original (referência)"]
    ROOT --> LIB["libraries/<br/>bibliotecas do legacy"]
    ROOT --> TOOLS["tools/<br/>fw e docs do projeto · TDD, zpm, MMD, jumper do legacy"]
    ROOT --> HW["hardware/<br/>Eagle da myStravaB V3 (Gerbers da V2)"]
    ROOT --> HWN["hardware_gnssbike/<br/>a placa nova: docs 01 a 12, cad (KiCad e geradores),<br/>esquematico, placa, caixa (PDF, STL, dry run), datasheets,<br/>fabricacao (gerada, fora do git)"]
    ROOT --> DOCS["docs/<br/>documentação numerada, img (telas, hardware), historico"]
    ROOT --> AI["CLAUDE.md · AGENTS.md · .claude/skills/ · .claude/contexto/"]
    ROOT --> BAT["build.bat · flash.bat · recover.bat · serial.bat"]
```

## Documentação

| Documento | Assunto |
|---|---|
| [01 · Visão geral](docs/01-visao-geral.md) | produto, modos, legacy e port |
| [02 · Hardware](docs/02-hardware.md) | placa, pinagem, alimentação, alvo no DK |
| [03 · Ambiente e build](docs/03-ambiente-build.md) | NCS v3.3.0, scripts, gravação, problemas conhecidos |
| [04 · Arquitetura do legacy](docs/04-arquitetura-legacy.md) | tasks, modos, glossário |
| [05 · Arquitetura do port](docs/05-arquitetura-zephyr.md) | threads, fluxo de dados, pilhas, devicetree |
| [06 · Algoritmos](docs/06-algoritmos.md) | fórmulas e constantes, legacy × port |
| [07 · Rádio](docs/07-radio-ant-ble.md) | ANT+, BLE, stravaAP, Komoot |
| [08 · Interface](docs/08-interface.md) | telas, menus, botões |
| [09 · Armazenamento e USB](docs/09-armazenamento-usb.md) | formatos de arquivo, SD, USB |
| [10 · Status do port](docs/10-status-do-port.md) | matriz, correções, defeitos, roteiro, decisões |
| [11 · Qualidade e MISRA](docs/11-qualidade-misra.md) | regras e análise estática |
| [12 · Ferramentas e testes](docs/12-ferramentas-testes.md) | testes de host, simulador do legacy, licenças |
| [13 · Placa nova](docs/13-placa-nova.md) | proposta de hardware da placa própria |
| [14 · Hardware da placa nova](docs/14-hardware-placa-nova.md) | especificação técnica: alimentação, lista de materiais, pinos, PCB |
| [15 · Avaliação dos componentes](docs/15-avaliacao-componentes.md) | escolha de cada componente da placa nova, com números de datasheet |
| [16 · Arquitetura do firmware](docs/16-arquitetura-firmware.md) | arquitetura-alvo e máquinas de estado para a placa nova |
| [17 · Dispositivos BLE e ANT+](docs/17-dispositivos-ble-ant.md) | catálogo de sensores e acessórios, prioridades e limites do rádio |
| [18 · Interface e telas](docs/18-interface-telas.md) | interface LVGL da placa nova: todas as telas, desenhadas e testadas no PC, em 8 cores e em preto e branco |
| [19 · Lista de compras](docs/19-lista-de-compras.md) | peças validadas em duas passagens, trocas, correções de integração, e o pedido dividido entre Mouser, LCSC e DigiKey |
| [Hardware da placa nova](hardware_gnssbike/README.md) | o esquemático folha a folha, os cálculos, a lista de nós, a placa e a caixa, os conectores, o layout e os dois dry runs; o CAD em [`cad/`](hardware_gnssbike/cad/README.md), a caixa em [`caixa/`](hardware_gnssbike/caixa/README.md), os PDF em [`esquematico/`](hardware_gnssbike/esquematico/) e [`placa/`](hardware_gnssbike/placa/) |
| [CHANGELOG](CHANGELOG.md) | histórico de mudanças |

## Estado e próximos passos

- **Feito em 2026-09-18:** build no NCS v3.3.0 com sysbuild; correção de 13 defeitos críticos (estouro de pilha no Kalman, GPS e modelo dentro de ISR, corrupção de memória no log, botões e pinos do GPS invertidos, conflitos de pinos com o DK); testes de host; documentação e contexto para assistentes de IA.
- **Fase 1 do roteiro:** a base da arquitetura nova (serviços com thread própria, eventos no zbus, máquinas de sistema e de modo no SMF, watchdog por serviço, desligamento automático do legacy), feita em 2026-09-19.
- **Novos alvos e rádio:** o port compila para o nRF54LM20 DK, e a pilha ANT do add-on `sdk-ant` v2.1.1 compila sobre o NCS v3.3.0 nos dois DKs (`ANT=1`); nada disso foi testado em placa.
- **Interface:** os 44 quadros em LVGL, testadas no PC, rodam no firmware desde 2026-09-19 com um driver próprio da tela (JDI LPM027M128B em 8 cores ou Sharp em preto e branco, em retrato), teclas com toque longo e a máquina da luz; nunca vistas num painel.
- **Placa nova:** desenho do aparelho, especificação ([14](docs/14-hardware-placa-nova.md)) e avaliação dos componentes ([15](docs/15-avaliacao-componentes.md)). Os testes de bancada da carga dupla, do GNSS (C/N0 por banda e isolamento da antena contra o rádio de 2,4 GHz), da coexistência dos rádios e do display ficam para o protótipo.
- **Hardware da placa nova (2026-09-23 a 10-20):** o esquemático em sete folhas, revisado em 2026-10-18; a placa de 34 × 95 mm colocada por programa e roteada por inteiro em 2026-10-19, que aceita a JDI ou a Sharp; o desenho de montagem, o manual e o chicote solar; os dry runs da placa (as regras das fichas e da IPC-2221 medidas no arquivo) e da caixa (a caixa medida contra a placa); a caixa de 64 × 106 × 18,2 com STL para a primeira prova; os arquivos de fábrica da JLCPCB e as listas de compra. Nada fabricado, nada impresso, nenhum componente na bancada; o que falta antes de mandar fabricar está em [`hardware_gnssbike/README.md`](hardware_gnssbike/README.md#antes-de-mandar-fabricar).
- **Hardware em 2026-12-09 e 12-10:** as placas nuas da JLCPCB chegaram, e das peças o dono comprou só o módulo ME54BS13 e a tela JDI; a revisão da placa fabricada ([`hardware_gnssbike/14`](hardware_gnssbike/14-revisao-da-placa.md)) não achou bloqueio e achou 7 graves, com o que fazer antes do pedido das peças, na montagem e no firmware; a caixa refeita com as 11 decisões do dono sobre o lado de fora, em 60,2 × 111 × 18 mm, passa nas regras em sólidos, e a montagem dela, em 31 passos, está animada no [`hardware_gnssbike/13`](hardware_gnssbike/13-montagem-da-caixa.md). Nada montado, nada impresso.
- **Decidido:** ANT+ e BLE juntos (os equipamentos externos falam ANT+) e placa própria com o nRF54LM20A. Decisões e pendências em [docs/10-status-do-port.md](docs/10-status-do-port.md#decisões-do-dono).
- **Próximo:** o teste de continuidade que prova o mapa de pads no módulo comprado ([`hardware_gnssbike/14`](hardware_gnssbike/14-revisao-da-placa.md#m1--o-mapa-de-pads-do-me54bs13)), o domínio de tensão dos pinos do nPM1300, o cabo e o NTC da bateria, o pedido das peças na LCSC e na DigiKey, as peças de prova da caixa e a montagem da primeira placa; depois, os testes de bancada da placa nova (carga dupla, isolamento entre as antenas, o display sobre a antena GNSS); no firmware, fidelidade dos algoritmos, armazenamento, rádio e interface. Roteiro em [docs/10-status-do-port.md](docs/10-status-do-port.md#roteiro).

## Créditos e licenças

- **stravaV10** e **myStravaB**: Vincent Gollé ([vincent290587/stravaV10](https://github.com/vincent290587/stravaV10)), licenciado sob **Creative Commons Atribuição-NãoComercial 4.0 (CC BY-NC 4.0)**. O port deriva desse código; ver [`legacy/README.md`](legacy/README.md).
- Bibliotecas de terceiros em `libraries/` e `tools/` mantêm suas licenças (BSD, LGPL-2.1, GPL-2.0, Nordic, SEGGER): tabela em [docs/12-ferramentas-testes.md](docs/12-ferramentas-testes.md#bibliotecas-e-licenças).
- O add-on `sdk-ant` e o material ANT+ não fazem parte do repositório: o ANT+ Adopter Agreement proíbe redistribuir ([07](docs/07-radio-ant-ble.md#decisão-ant-e-ble)).
- **Este projeto é CC BY-NC 4.0** ([`LICENSE`](LICENSE), decisão do dono em 2026-09-26): código, hardware e documentação podem ser copiados, estudados, modificados e redistribuídos, com atribuição, e **não podem ser usados comercialmente**. É a mesma licença do stravaV10, do qual o port deriva, e por isso a restrição vale sobre o todo. Não é uma licença "open source" no sentido da OSI, que não admite restrição de uso: é código aberto com uso não comercial. Uso comercial só com autorização por escrito do dono e, para o que vem do stravaV10, do autor dele.
