# Arquitetura de hardware da placa nova

Especificação técnica preliminar da placa própria do GNSS Bike Computer: decisões, arquitetura, alimentação, componentes principais, barramentos, alocação de pinos, placa de circuito impresso, empilhamento mecânico, regras de layout e bring-up. A pesquisa de mercado e as alternativas estão em [13-placa-nova.md](13-placa-nova.md); a avaliação que escolheu cada componente, em [15-avaliacao-componentes.md](15-avaliacao-componentes.md); o aparelho desenhado, em [Como fica o aparelho](13-placa-nova.md#como-fica-o-aparelho).

> [!IMPORTANT]
> Especificação de conceito, anterior ao esquemático. O **devicetree da placa já existe e compila** (`zephyr_app/boards/gnss/gnssbike/`, alvo `gnssbike/nrf54lm20a/cpuapp`), mas nenhum componente foi montado nem medido. Tensões, correntes e endereços vêm dos datasheets citados em [Referências](#referências); potências médias e autonomia são estimativas de [13](13-placa-nova.md#orçamento-de-energia).

> [!NOTE]
> **Esta especificação é anterior ao esquemático, e o CAD trocou várias
> peças dela**, a maioria em 2026-09-24, quando a placa passou a ser montada
> na JLCPCB com peças da LCSC, e o resto na revisão do esquemático de
> 2026-10-18 ([`hardware_gnssbike/11`](../hardware_gnssbike/11-revisao-do-esquematico.md)).
> O estado das decisões, os componentes principais, os trilhos, os
> barramentos e as ligações fixas abaixo dizem, linha a linha, o que saiu;
> o que a placa monta hoje, peça a peça e com o código da LCSC, está em
> [materiais por folha](../hardware_gnssbike/05-materiais.md). As zonas de
> [Placa de circuito impresso](#placa-de-circuito-impresso), o empilhamento
> mecânico e as regras de layout são os do conceito de 55 × 97 mm; a placa
> de hoje tem 34 × 95 mm ([`hardware_gnssbike/04`](../hardware_gnssbike/04-pcb-e-caixa.md)).
> Onde esta página e o CAD discordam, vale o CAD.

**Nesta página:** [Estado das decisões](#estado-das-decisões) · [Arquitetura](#arquitetura) · [Alimentação](#alimentação) · [Componentes principais](#componentes-principais) · [GNSS](#gnss) · [Barramentos e endereços](#barramentos-e-endereços) · [Alocação de pinos](#alocação-de-pinos) · [Placa de circuito impresso](#placa-de-circuito-impresso) · [Empilhamento mecânico](#empilhamento-mecânico) · [Regras de layout](#regras-de-layout) · [Teste e bring-up](#teste-e-bring-up) · [Pendências](#pendências) · [Referências](#referências)

## Estado das decisões

| Bloco | Escolha | Estado | Como fechar |
|---|---|---|---|
| MCU e rádio | nRF54LM20A no módulo MinewSemi ME54BS13 (antena de PCB); o Fanstel BM20C, que esta especificação escolheu em 2026-09-18, fica de alternativa, com outro footprint | o esquemático e o CAD montam o ME54BS13 desde 2026-09-23, e a [lista de compras](19-lista-de-compras.md#mcu-e-rádio) o compra consignado | certificação e tolerância do cristal de 32,768 kHz (o ANT exige no máximo ±50 ppm), que a ficha não dá; fechar a escolha do módulo é decisão do dono |
| Pilha de rádio | BLE do NCS v3.3.0 e ANT do `sdk-ant` v2.1.1 | decidido | — |
| Display | JDI LPM027M128C (MIP de 8 cores, 3,0 V, luz integrada), a padrão; ou a Sharp LS027B7DH01A (MIP monocromático, 5 V), nua ou como o módulo Azumo 11103-06, no mesmo conector | a JDI decidida em 2026-09-23; as duas telas na placa desde 2026-10-18; a JDI saiu de venda | comprar todas as telas JDI do lote, mais duas de reserva (decisão D1); a dobra das fitas está conferida na caixa para qualquer altura de saída ([12, parte 11](../hardware_gnssbike/12-revisao-da-caixa.md#a-segunda-passada-com-a-placa-fabricada)) |
| Painéis solares | 6 módulos de 3 células de 23 × 8 mm (classe ANYSOLAR KXOB25-05X3F) na frente inclinada e nos chanfros laterais | arranjo decidido | fixação, janela e vedação na mecânica |
| GNSS | u-blox MAX-F10S (L1 + L5, sem modo econômico) no footprint MAX, que aceita também o MAX-M10N-10B (L1, com LEAP) | recomendado ([15](15-avaliacao-componentes.md#gnss)) | protótipo: C/N0 por banda, trajeto, consumo e isolamento da antena; A/B com o M10N no mesmo footprint |
| Carga e medição | nPM1300 (USB e reguladores), ADP5091 (solar, no lugar do AEM10900 desde 2026-09-24), MAX17262 (medidor na célula); o USB bloqueia o solar no hardware, e um comparador corta a carga solar acima de 45 °C | no esquemático; a revisão de 2026-10-18 conferiu a árvore de trilhos ([`hardware_gnssbike/11`](../hardware_gnssbike/11-revisao-do-esquematico.md#o-que-está-certo)) | bancada com o nPM1300 EK, o ADP5091 e o MAX17262 na mesma célula |
| Bateria | LiPo de 1 célula, 2000 mAh, 60 × 36 × 7 mm, com proteção (PCM) e um NTC de 10 kΩ, para o JEITA do nPM1300 (0 a 45 °C); o NTC do corte solar fica na placa, desde 2026-09-26 | recomendado | especificação com o fornecedor do pack (NTC, UN38.3) |
| Sensores | BMP585, BMI270, MMC5603NJ, OPT3001 | no CAD ([19](19-lista-de-compras.md#sensores)); o MMC5603NJ está no lugar do MMC5633NJL desde 2026-09-24, e o LSM6DSV16X e o LIS2MDL saíram por falta de estoque | o footprint do IMU aceita o LSM6DSV16X quando ele voltar |
| Armazenamento | **MX25R6435F** (NOR SPI de 8 MB) no `spi00`, no `3V0` desde 2026-10-18; sem soquete de cartão desde 2026-09-20 | ficha lida e comparada com a Winbond W25Q128JV ([15](15-avaliacao-componentes.md#armazenamento)) | vai consignada na JLCPCB; o FatFs sobre flash já compila e roda no DK, que traz a mesma peça |
| USB | USB-C HRO TYPE-C-31-M-12 (no lugar do Molex 2036150003 desde 2026-09-24), TVS Nexperia PESD24VS1UL no VBUS (desde 2026-10-18) e TPD4E05U06 nos dados e no CC, USB High Speed | no CAD ([19](19-lista-de-compras.md#usb)) | placa de 0,8 mm; a abertura da caixa leva uma porta articulada |

O display é um LCD de memória refletivo (MIP), legível ao sol como o e-paper, e não e-paper: o e-paper colorido leva de 11 a 20 s por quadro em cor e gasta cerca de 144 mJ por atualização, contra menos de 0,2 s e cerca de 30 µJ do MIP, e o aparelho redesenha dados a cada segundo ([13](13-placa-nova.md#display)).

## Arquitetura

```mermaid
flowchart LR
    subgraph PWR["Energia"]
        USBC["USB-C"] --> PMIC["nPM1300<br/>carregador, BUCK1, BUCK2,<br/>chaves de carga, ship mode"]
        PV["6 módulos solares"] --> HARV["ADP5091<br/>MPPT"]
        PMIC --- NODE(("nó da bateria"))
        HARV --- NODE
        PMIC -.->|"VBUSOUT bloqueia a carga solar"| HARV
        NODE --- GAUGE["MAX17262"] --- CELL["LiPo 1S 2000 mAh"]
        NODE --> BCK["TPS7A02 1,8 V<br/>backup do GNSS"]
    end
    subgraph CORE["Módulo ME54BS13"]
        MCU["nRF54LM20A<br/>BLE e ANT+"]
    end
    subgraph GNSSB["GNSS"]
        ANT["antena de chip L1/L5<br/>ou externa pelo u.FL"] --> GMOD["u-blox MAX-F10S<br/>ou MAX-M10N-10B"]
        GMOD --- DIRETO["sem tradutor: receptor a 3,0 V<br/>no mesmo trilho do MCU (2026-09-26)"]
    end
    subgraph HMI["Interface"]
        LCD["JDI LPM027M128C<br/>ou Sharp LS027B7DH01A"]
        KEYS["3 botões"]
        BUZ["buzzer piezo"]
        LED["LED RGB"]
        ALS["OPT3001"]
    end
    subgraph SENS["Sensores"]
        BARO["BMP585"]
        IMU["BMI270"]
        MAG["MMC5603NJ"]
    end
    SD["flash NOR"]
    GMOD ---|"uart21"| MCU
    LCD ---|"spi22"| MCU
    SD ---|"spi00"| MCU
    BARO ---|"i2c23"| MCU
    IMU ---|"i2c23"| MCU
    MAG ---|"i2c23"| MCU
    ALS ---|"i2c23"| MCU
    PMIC -.-|"i2c30"| MCU
    GAUGE -.-|"i2c30"| MCU
    USBC ---|"USB HS"| MCU
    KEYS --> MCU
    MCU --> BUZ
    MCU --> LED
    BCK --> GMOD
```

## Alimentação

### Árvore

```mermaid
flowchart TD
    VBUS["USB-C VBUS 5 V<br/>TVS PESD24VS1UL"] --> PMIC["nPM1300"]
    PMIC -->|"VBUSOUT"| NRFVBUS["VBUS do ME54BS13<br/>detecção e PHY do USB"]
    PMIC -->|"VBUSOUT"| DIV["divisor de 100 kΩ e 180 kΩ"]
    DIV -->|"DIS_SW"| AEM
    CELL["LiPo 1S"] --- GAUGE["MAX17262<br/>sensor de 7 mΩ"]
    GAUGE --- VBAT(("VBAT_SYS<br/>3,0 a 4,2 V"))
    VBAT --- PMIC
    PV["módulos solares"] --> AEM["ADP5091"]
    AEM -->|"BAT"| VBAT
    VBAT --> LDO["TPS7A02 1,8 V"]
    LDO --> VBCKP["V_BCKP do GNSS"]
    VBAT -->|"V+"| CMP["comparador U105<br/>corte acima de 45 °C"]
    CMP -->|"DIS_SW"| AEM
    PMIC -->|"BUCK2 3,0 V"| R3V0["3V0: ME54BS13, display, sensores,<br/>flash NOR e, por ferrite, o GNSS"]
    PMIC -->|"BUCK1 1,8 V"| R1V8["1V8: montado, sem carga<br/>desde 2026-09-26; o firmware o desliga"]
    R3V0 --> LSW["chave LDSW1 do nPM1300"]
    LSW --> RSD["SD3V0: sem carga<br/>desde 2026-10-18"]
    PMIC -->|"VSYS"| LDO2["LDSW2 do nPM1300<br/>como LDO de 3,3 V"]
    LDO2 --> RBL["3V3BL: luz da JDI ou do Azumo<br/>N-MOSFET com PWM"]
    PMIC -->|"VSYS"| RLED["anodos do LED RGB<br/>e dos LEDs de carga e de erro"]
    R3V0 --> CP["TPS610997 5 V<br/>só para a Sharp"]
```

| Trilho | Fonte | Tensão | Limite da fonte | Cargas | Observação |
|---|---|---|---|---|---|
| VBUS | USB-C | 4,0 a 5,5 V (o nPM1300 tolera 22 V em transitório) | limite de entrada do nPM1300, de 100 mA a 1,5 A | nPM1300; pela saída VBUSOUT, o VBUS do ME54BS13 e o divisor do `DIS_SW` do ADP5091 (era o DIS_STO_CH do AEM10900) | o USB do nRF54LM20A exige 5 V no pino VBUS além do VDD; a VBUSOUT tem proteção contra sobretensão e subtensão |
| VBAT | célula, através do MAX17262 | 3,0 a 4,2 V | proteção do pack | VBAT do nPM1300, BAT e SYS do ADP5091 (era o STO do AEM10900), entrada do TPS7A02 e, desde 2026-10-18, o V+ do comparador `U105` | nenhuma carga da aplicação direto no VBAT: o datasheet do nPM1300 proíbe |
| VSYS | saída do power path do nPM1300 | VBAT; com USB, a tensão do VBUS, até 5,5 V (o limitador de entrada não regula o VSYS) | limite de entrada do VBUS | BUCK1, BUCK2, LDSW2, anodos do LED RGB e do LED de carga | nenhuma fonte externa no VSYS: o datasheet proíbe |
| 3V0 | BUCK2 do nPM1300 | 3,0 V | 200 mA | ME54BS13, display (VDD e VDDA da JDI, ou a entrada do boost de 5 V da Sharp), sensores, buzzer, a flash NOR (desde 2026-10-18), entrada da LDSW1 e, **desde 2026-09-26, VCC e V_IO do módulo GNSS** pelo jumper JP103 e um ferrite de 150 mΩ com 10 µF (nós `3V0_BLOCO` e `3V0_GNSS`) | tensão de partida pelo RVSET2 de 150 kΩ (tolerância de 5 % no máximo): a tabela do VSET1 não tem 3,0 V, a do VSET2 tem (tabelas 18 e 19 do datasheet); o MCU depende dele para ligar; com o receptor, 47 mA em regime e 123 mA no pico de partida ([02](../hardware_gnssbike/02-calculos.md#corrente-de-cada-trilho)); a rampa do V_IO fica entre 25 e 35.000 µs/V e a partida suave do buck cumpre |
| 1V8 | BUCK1 do nPM1300 | 1,8 V | 200 mA | **nada, desde 2026-09-26**: o receptor passou ao 3V0 (opção 1 da tabela 35 do manual de integração, VIO_SEL aberto), porque o BUCK1 é de ±5 % e o projeto de 1,8 V pede ±2 % | montado como na configuração 1 do nPM1300 (indutor, capacitores e RVSET1 de 47 kΩ ficam: nenhum VSET pode ficar aberto); o firmware o desliga |
| SD3V0 | chave LDSW1 do nPM1300, a partir do 3V0 | 3,0 V | 100 mA | **nada, desde 2026-10-18**: a flash passou ao 3V0 | só o `TP107`, e o devicetree deixa a chave desligada. Até 2026-10-18 a flash ficava aqui, e com a chave aberta o chip select punha 3,0 V numa flash sem alimentação ([`hardware_gnssbike/01`](../hardware_gnssbike/01-esquematico.md#folha-5--memória-e-sensores)) |
| 3V3BL | LDSW2 do nPM1300 como LDO, a partir do VSYS | 3,3 V | 50 mA | luz do display: 16 mA na JDI (um resistor de 150 Ω por catodo), de 8 a 13 mA no Azumo (39,2 Ω) | ligado só com a luz acesa; entrada de 2,6 V ao VSYS; com o VBAT abaixo de cerca de 3,4 V o LDO sai de regulação e a luz enfraquece; a corrente depende da tensão do LED, medida na amostra |
| VBCKP | TPS7A02, a partir do VBAT | 1,8 V | 200 mA, 25 nA de consumo próprio | V_BCKP do GNSS (28 µA em backup de hardware no F10S) | mantém efemérides e relógio do GNSS em ship mode, para partidas a quente |
| 5V0 | TI TPS610997, boost a partir do 3V0 do bloco do display, com o EN no P3.07 | 5,0 V (4,90 a 5,10) | — | VDD e VDDA da Sharp LS027B7DH01A, pelo `JP401` na posição do `5V0` | desde 2026-10-18, montado em toda placa; só o firmware da Sharp o liga, e desligado ele desconecta a saída; o JDI tem máximo absoluto de 3,6 V e queima com 5 V. O REG710 de antes dava 4,7 V no mínimo, abaixo dos 4,8 V da Sharp ([`hardware_gnssbike/06`](../hardware_gnssbike/06-conectores-e-pontos-de-teste.md#jp401--tensão-do-display)) |

Pico estimado no 3V0: rádio a +8 dBm (10,9 mA), CPU (2,6 mA), sensores (cerca de 1 mA), buzzer e o armazenamento (os 100 mA da LDSW1, que eram o limite para o cartão; a flash, no 3V0 desde 2026-10-18, gasta 3,1 mA apagando um setor), perto de 120 mA contra os 200 mA do BUCK2. A luz do display (até 16 mA) sai da LDSW2, e o LED RGB (até 6 mA), do VSYS. No 1V8, o MAX-F10S consome 21 mA de VCC e 3 mA de V_IO na aquisição e 16 mais 3 mA em rastreio, medidos a 3,0 V (26 mA no total a 1,8 V); o MAX-M10N-10B, até 16 mA de VCC e 3,7 mA de V_IO na aquisição. Os dois podem puxar até 100 mA de pico na partida, segundo as fichas.

### Carga

| Caminho | Parâmetros | Origem |
|---|---|---|
| USB (nPM1300) | 400 mA de carga desde 2026-12-10 (0,2C da célula de 2000 mAh; eram 600 mA, 0,3C, até a conta do [calor da caixa](../hardware_gnssbike/02-calculos.md#calor-da-caixa-inteira) passar do corte do JEITA; o chip vai de 32 a 800 mA, e a placa está dimensionada para 600); término em 4,20 V, ou 4,10 V para vida longa; JEITA com o NTC do pack: carga só de 0 a 45 °C desde 2026-10-18 (o devicetree deixava o limite quente nos 60 °C dos registradores); CC1 e CC2 ligados direto ao conector, com os resistores Rd internos do nPM1300 | datasheet do nPM1300 |
| Solar (ADP5091, desde 2026-09-24) | MPPT a 81 % da tensão em aberto pelo divisor de 18 MΩ e 4,3 MΩ; boost com o indutor de 22 µH que a ficha fixa (Sunlord SPH252012H220MT, Isat 0,45 A); fim de carga em 3,93 V nominais pelo divisor do `TERM` (4,19 V no pior caso da referência interna) e corte de descarga em 3,00 V pelo do `SETSD`; sem I²C e sem entrada de temperatura: o corte acima de 45 °C é o comparador `U105`, no `VBAT_SYS`, com o NTC `RT101` na placa; carga bloqueada pelo `DIS_SW` enquanto houver VBUS. Até 2026-09-24 era o AEM10900, com MPPT a 80 %, indutor de 4,7 µH, limiar de 3,90 V pelos pinos e NTC próprio | ficha do ADP5091 Rev. A e [`hardware_gnssbike/01`](../hardware_gnssbike/01-esquematico.md#folha-1--energia) |
| Medição (MAX17262) | corrente líquida de todas as fontes, inclusive a do painel com a placa desligada, pelo sensor de 7 mΩ entre BATT e SYS (1,7 A contínuos); 5,2 µA em hibernação; temperatura pelo sensor interno (TH no BATT) | datasheet do MAX17262 |

### Estados de energia

| Estado | O que fica ligado | Consumo na célula | Entrada | Saída |
|---|---|---|---|---|
| Desligado (ship mode) | MAX17262 em hibernação, TPS7A02 e o backup do GNSS; o colhedor continua carregando com sol, sozinho (o ADP5091 até 3,93 V nominais; era o AEM10900, até 3,90 V), com o comparador do corte térmico no `VBAT_SYS` | cerca de 34 µA (370 nA do nPM1300, 5,2 µA do MAX17262, cerca de 0,2 µA do AEM10900 — o do ADP5091 não foi conferido —, 315 nA do comparador, 25 nA do TPS7A02 e 28 µA do backup do MAX-F10S, valor da ficha a 3,3 V; 34 µA com o MAX-M10N); sem o backup do GNSS, cerca de 6 µA | `UBX-RXM-PMREQ` ao GNSS e `regulator_parent_ship_mode()` pelo `power_scheduler` ou pelo menu | botão no pino SHPHLD ou VBUS |
| Ligado | todos os trilhos | cerca de 58 mW no uso típico (estimativa de [13](13-placa-nova.md#orçamento-de-energia)) | — | — |
| Ligado com USB | todos os trilhos, carga pelo nPM1300 | — | VBUS | o nPM1300 não entra em ship mode com VBUS presente: o firmware desliga os trilhos e põe o MCU em System OFF, de onde a tecla central e a saída do cabo o acordam ([16](16-arquitetura-firmware.md#sistema-e-energia)) |

## Componentes principais

| Função | Peça | Encapsulamento | Dados principais | Driver no NCS v3.3.0 | Estado |
|---|---|---|---|---|---|
| MCU e rádio | Fanstel BM20C (nRF54LM20A) | módulo LGA de 10,0 × 16,2 × 2,0 mm (tabela e desenho da ficha Draft 0.99 e biblioteca Eagle da Fanstel; o texto da ficha e a página ainda dizem 14,8 mm); 90 pads redondos com passo de 0,889 mm e 10 na borda | Cortex-M33 de 128 MHz, 2036 KB de RRAM e 512 KB de RAM; 66 GPIO; USB High Speed (D− em G6, D+ em G7, VBUS de 4,4 a 5,5 V em H7); cristal de 32 MHz com ±20 ppm e de 32,768 kHz sem tolerância na ficha; FCC ID X8WBM20C, ISED 4100A-BM20C, TELEC R201-260622 e conformidade europeia | NCS e `sdk-ant` | conferido; no máximo 2 refusões, com o lado do módulo por último; sem estoque na DigiKey até 12/11/2026; **o CAD monta o MinewSemi ME54BS13** desde 2026-09-23 (16,5 × 12,0 × 2,4 mm, 80 pads, antena de PCB), e o BM20C fica de alternativa, com outro footprint |
| Display | Sharp LS027B7DH01A | 62,8 × 42,82 × 1,625 mm, FPC de 10 vias | monocromático, 400 × 240; VDD e VDDA de 5 V; entradas de 3,0 V (VIH a partir de 2,7 V); 50 µW parado e 175 µW a 1 quadro/s | o driver do port e o driver próprio da interface ([18](18-interface-telas.md#framework)) | validado; a tela da lista de compras; desde 2026-10-18 é a **tela alternativa**, no mesmo `J401` da JDI, com os 5 V do TPS610997 e o `JP401` na posição do `5V0` |
| Luz frontal | Azumo 11103-06_A1 | filme de 0,05 mm laminado sobre a tela, com um LED e cauda de 4 vias | 10 mA típicos, 25 mA no máximo | PWM | validado; confirmar com a Azumo o uso sobre a 01A; desde 2026-10-18 entra como o Azumo 11103-06, a Sharp com luz frontal num módulo só (desenho T7), com a luz no `J403` e o `R410` de 39,2 Ω; conferir com a Azumo o que o código entrega |
| Display alternativo | JDI LPM027M128C | 61,8 × 40,08 × 1,39 mm, FPC de 10 vias na mesma ordem | 400 × 240, 8 cores, 3,0 V, SPI até 2 MHz, 5 µW parado e 30 µW a 1 quadro/s; luz de 16 mA a 2,67 V | driver próprio ([18](18-interface-telas.md#framework)) | sem canal autorizado de compra; previsto no mesmo conector; **é a tela padrão desde 2026-09-23** e saiu de venda; a decisão D1 manda comprar todas as do lote, mais duas de reserva |
| Conector do display | Hirose FH28-10S-0.5SH(05) | FPC de 10 vias, passo de 0,5 mm, contato por baixo, 2,55 mm de altura | citado na ficha do JDI e na ficha atual da Sharp (tabela 8-2-1); com a FPC dobrada, um de contato duplo (Hirose FH34SRJ-10S-0.5SH(50)) | — | validado; **saiu**: o Hirose FH12 em 2026-09-24 e, em 2026-10-18, o **Molex 503480-1000**, de contato dos dois lados, que serve às duas telas |
| Conector do filme de luz | Molex 5034800440 | FPC de 4 vias, passo de 0,5 mm | a Azumo indica a série 503480 | — | validado; é o `J403` desde 2026-10-18 (Molex 503480-0440, a mesma peça), no verso; a luz da JDI tem o seu, o `J402` (Molex 503480-0540) |
| Bomba de carga de 5 V | TI REG710NA-5/3K (a mesma da V3) | SOT-23-6 | 30 mA, 65 µA parado; 0,22 µF de bombeamento e 10 µF na entrada e na saída, como na V3; EN num pino do MCU | — | validado; **saiu em 2026-10-18**: dá 4,7 V no mínimo, abaixo dos 4,8 V da Sharp; os 5 V vêm de um boost TI TPS610997 (`U402`), com o `EN` no P3.07 |
| GNSS | u-blox MAX-F10S (o MAX-M10N-10B no mesmo footprint) | LCC de 10,1 × 9,7 × 2,5 mm | L1 **e L5**: GPS, Galileo, BeiDou, QZSS, NavIC e SBAS; 46,8 mW a 1,8 V em rastreio (16 mA no VCC e 3 mA no V_IO a 3,0 V), sem modo econômico; SAW, LNA e SAW, com figura de ruído de 3,5 dB em L1 e 3,0 dB em L5; ROM; MSL 4; ver [GNSS](#gnss) | driver próprio do port, `u-blox,max-f10` | recomendado |
| Antena GNSS | TE L000670-01 (protótipo) | chip de 14 × 10,75 × 1 mm, na borda | L1 e L5 numa alimentação: 66 % e 56 % de eficiência num plano de 90 × 41 mm; a eficiência cai com planos menores (gráfico da ficha), e a placa tem 55 mm de largura | — | recomendado para o protótipo; medir na placa de avaliação L000670-80; **saiu em 2026-09-24**: estoque zero na LCSC e área livre mais larga que a placa; no CAD, a Unictron H2UJ4U1H2Q0100, ou externa pelo u.FL `J302` |
| Tradutor de nível | TI TXU0204 | VQFN-14 de 3,0 × 2,5 mm | **saiu em 2026-09-26**: com o receptor a 3,0 V, no trilho do MCU, não há domínio a traduzir | — | retirado |
| PMIC | Nordic nPM1300 | QFN32 de 5 × 5 mm | carregador de 32 a 800 mA, 2 bucks de 200 mA, 2 LDO de 50 mA ou chaves de 100 mA, ship mode de 370 nA, VBUSOUT, detecção USB-C | `nordic,npm1300*` | recomendado |
| Indutores dos bucks | Murata DFE201610E-2R2M=P2 (ou TDK TFM201610ALM-2R2MTAA), 2,2 µH | 2,0 × 1,6 × 1,0 mm (0806) | 140 mΩ e 2,4 A de saturação; a lista de referência do nPM1300 pede DCR abaixo de 400 mΩ e mais de 350 mA de saturação | — | validado |
| LED de carga | Kingbright APT1608SURCK no LED1 do nPM1300, anodo no VSYS | 0603 | 5 mA, 1,82 V; o LED1 sai de fábrica como indicador de carga e acende sem firmware | — | validado; são dois desde 2026-09-23 (`LED1` carga e `LED0` erro), na fileira das teclas desde 2026-10-18, cada um com a sua janela |
| Medidor de carga | Analog Devices MAX17262 | WLP de 9 pinos, 1,5 × 1,5 mm, passo de 0,4 mm | sensor interno de 7 mΩ entre BATT e SYS, 1,7 A contínuos, ModelGauge m5 EZ, 5,2 µA em hibernação | `maxim,max17262` | recomendado |
| Carregador solar | e-peas AEM10900 (10AEM10900C0002) | QFN28 de 4 × 4 × 0,8 mm | MPPT de 120 mV a 2,73 V, partida a frio com 250 mV, entrada máxima de 65,5 mA com 6,8 µH e de 175,5 mA com 3,3 µH (tabela 6), I2C, NTC, medidor de energia | não há | recomendado; fora da DigiKey (Mouser ou e-peas); validar a carga dupla; **saiu em 2026-09-24**: a linha e-peas estava sem estoque na LCSC; no CAD, o Analog Devices ADP5091, sem I²C e sem NTC |
| Indutor do harvester | TDK VLS252012HBX-4R7M-1 (4,7 µH); o VLS252012HBX-6R8M-1 (6,8 µH) para a bancada | 2,5 × 2,0 × 1,2 mm | 1,4 A de saturação e 240 mΩ (o de 6,8 µH: 0,94 A e 372 mΩ); o datasheet pede pico de pelo menos 1 A com 3,3 µH, e menos com indutância maior | — | validado; saiu com o AEM10900; o do ADP5091 é o Sunlord SPH252012H220MT, de 22 µH |
| Módulos solares | ANYSOLAR KXOB25-05X3F (6 unidades) | 23 × 8 × 1,8 mm | 3 células, 2,07 V em aberto, 30,7 mW e 18,4 mA a 1 sol | — | recomendado |
| Bateria | LiPo de 1 célula, 2000 mAh | 60 × 36 × 7 mm | proteção (PCM), dois NTC de 10 kΩ (B3380), um para o nPM1300 e outro para o AEM10900 | — | a especificar com o fornecedor; desde 2026-09-26 o pack leva um NTC só, para o JEITA do nPM1300, e o do corte solar é o `RT101`, na placa |
| LDO do backup do GNSS | TI TPS7A0218PDQNR (1,8 V) | X2SON de 1 × 1 mm | 25 nA de consumo próprio, 1,5 a 6,0 V de entrada, 200 mA; 1 µF na entrada e na saída (pelo menos 0,5 µF efetivos); EN ligado ao IN | — | validado |
| Barômetro | Bosch BMP585 | LGA de 3,25 × 3,25 × 1,96 mm | ruído abaixo de 0,1 Pa RMS, ±0,5 Pa/K, 1,3 µA a 1 Hz, tampa metálica | `bosch,bmp581` (chip ID 0x51 aceito, não testado) | recomendado |
| IMU | Bosch BMI270 (o footprint aceita o ST LSM6DSV16X) | LGA-14 de 2,5 × 3,0 × 0,83 mm | acelerômetro e giroscópio, despertar por movimento; 685 µA com os dois ligados e 10 µA só com o acelerômetro em baixo consumo; sem a fusão interna do LSM6DSV16X | `bosch,bmi270` (gatilhos de dado pronto e de movimento) | validado; o LSM6DSV16X está sem estoque |
| Magnetômetro | Memsic MMC5633NJL | WLP de 0,85 × 0,85 × 0,4 mm | I2C em 0x30 e I3C; o endereço 0x7E no barramento o põe em I3C até faltar energia | `memsic,mmc56x3` (o ID 0x10 do registrador 0x39 confere) | validado; montagem por estêncil e forno, como o MAX17262; saiu em 2026-09-24 (a LCSC não o tem); no CAD, o MMC5603NJ, com o mesmo endereço e o mesmo ID |
| Luz ambiente | TI OPT3001 | USON de 2,0 × 2,0 × 0,65 mm | 0,01 a 83 mil lux, 1,8 µA, 1,6 a 3,6 V | `ti,opt3001` | recomendado |
| microSD (protótipo) | Hirose DM3AT-SF-PEJM5 | soquete de 1,68 mm de altura | push-push com detecção de cartão; o DM3CS-SF, com tampa e dobradiça, se a vibração pedir | `zephyr,sdhc-spi-slot` | validado para o protótipo; **saiu em 2026-09-20**: a placa não tem soquete |
| Armazenamento soldado | **Macronix MX25R6435F** (NOR SPI de 8 MB) | 8-WSON, 8-SOP 200 mil ou 8-USON | 1,65 a 3,6 V; 2,2 mA lendo a 33 MHz, 3,1 mA apagando (58 ms o setor de 4 KB), **7 nA em deep power-down**; 100 mil ciclos; −40 a 85 °C (ficha rev. 1.6) | `jedec,spi-nor` com `zephyr,flash-disk` e FatFs, a mesma peça do nRF54LM20 DK, com `mxicy,mx25r-power-mode` | escolhida em 2026-09-20 ([15](15-avaliacao-componentes.md#armazenamento)); alternativa pino a pino: Winbond W25Q128JV de 16 MB; no `3V0` desde 2026-10-18 |
| USB-C | Molex 2036150003 (alternativa Amphenol 12402484E512A) | receptáculo IPX8, SMT, 16 pinos | USB 2.0; anel de vedação de silicone incluso, que passa da borda da placa (a borda fica 2,73 mm atrás da frente do conector); furo de 9,54 × 3,76 mm em parede de pelo menos 1,2 mm; placa recomendada de 0,8 mm | — | validado; **saiu em 2026-09-24**: no CAD, o HRO TYPE-C-31-M-12 |
| ESD | TI ESD761DPYR no VBUS e TPD4E05U06DQAR nos dados e no CC | X1SON de 1,0 × 0,6 mm e USON-10 de 2,5 × 1,0 mm | VBUS: não conduz até ±24 V, 1,1 pF; dados e CC: 0,5 pF e ±12 kV | — | validado; o ESD751, da mesma família em SOD-523, está sem estoque até 27/11/2026; o TPD4E05U06 continua; no VBUS, o ESD761 saiu em 2026-09-24 e o lugar é do Nexperia PESD24VS1UL, de 24 V de trabalho, desde 2026-10-18 |
| Buzzer | Same Sky CPT-1117-83-SMT-TR | 11 × 9 × 1,7 mm | piezo de 4,1 kHz, 83 dB a 10 cm com 5 Vpp; em ponte por dois PWM em alta corrente (6 Vpp) | PWM | validado; saiu em 2026-09-24; no CAD, o Same Sky CPT-12123-81-SMT-TR desde 2026-10-18 |
| LED | Kingbright APTF1616SEEZGKQBKC (RGB, anodo comum) | 1,6 × 1,6 × 0,9 mm | anodo no VSYS, um N-MOSFET e um resistor de 1 kΩ por cor; a 2 mA, 1,83 V no vermelho e 2,66 V no verde e no azul | `pwm-leds` | validado; saiu em 2026-09-24; no CAD, o TUOZHAN S4-3528RGBTA-A, com os resistores a recalcular |
| Botões | Omron B3S-1002P (alternativa E-Switch TL3780AF240QG) | 6 × 6 × 4,3 mm | IP67; o central vai só ao SHPHLD do nPM1300, os outros dois a pinos do MCU com despertar | GPIO e eventos do nPM1300 | validado; o acabamento sai da mecânica; saiu em 2026-09-24; no CAD, a XunPu TS-1088R-02026; o central vai ao SHPHLD e ao P1.27, pelo `D107` (2026-09-26) |
| Luz do display | Diodes DMG1012T-7 e resistor de 39 Ω, pela LDSW2 em 3,3 V | SOT-523 | 10 mA no filme da Sharp e 16 mA no JDI, com PWM; 0,5 Ω com 2,5 V na porta | PWM | validado; resistor ajustado na amostra; o resistor virou um de 150 Ω por catodo da JDI em 2026-09-26, e o Azumo tem o `R410` de 39,2 Ω |
| Conector da bateria | JST GH de 6 vias (SM06B-GHS-TB; cabo GHR-06V-S com terminais SSHL-002T-P0.2) | passo 1,25 mm, 4,25 mm de altura | VBAT e GND em dois contatos cada (1 A por contato) e os dois NTC; trava positiva, que o JST SH não tem | — | validado; ao lado da célula, fora da área dela; saiu em 2026-09-26: o GH de 4,25 mm não cabe sob a tampa; no CAD, o JST SH SM06B-SRSS-TB, na frente |

## GNSS

Os números desta seção vêm da ficha do **MAX-F10S**, UBXDOC-963802114-12732 R03 (tabelas 2, 12, 13, 15, 16 e 17), e da descrição de interface do F10 SPG 6.00, UBX-23002975 R02.

- **Módulo:** u-blox MAX-F10S, L1 e L5 ao mesmo tempo, sempre em potência plena: a firmware do F10 não tem o grupo `CFG-PM`, ou seja, não existe LEAP nem economia de rastreio, e a peça não faz banda única. O MAX-M10N-10B (só L1, com LEAP) é pino a pino e fica como alternativa econômica ([15](15-avaliacao-componentes.md#gnss)).
- **Footprint único:** o MAX-F10S, o MAX-M10N e o MAX-M10S têm a mesma pinagem de alimentação, UART, RESET_N, EXTINT, TIMEPULSE, VIO_SEL e RF_IN (tabela 10 de cada ficha). Os pinos 16 e 17 do F10S são SDA e SCL, mas a seção 5 da ficha diz que o receptor só se comunica pela UART; no M10N eles são reservados. A placa não usa nenhum dos dois.
- **Alimentação:** VCC de 1,76 a 3,6 V; V_IO nunca acima do VCC; com VIO_SEL em GND o V_IO é de 1,76 a 1,98 V, aberto é de 2,7 a 3,6 V (manual de integração UBXDOC-963802114-12892, 4.1.2 e tabela 35). **Desde 2026-09-26 a placa usa VCC e V_IO em 3,0 V, pelo BUCK2, com o VIO_SEL aberto** (opção 1 da tabela 35), sem tradutor de nível. Até esse dia era 1,8 V pelo BUCK1, porque o F10S gasta 46,8 mW a 1,8 V contra 57 mW a 3,0 V (o M10N em LEAP, 13,7 contra 16,8 mW); o que decidiu foi a tolerância: o BUCK1 é de ±5 % e a tabela 35 pede 1,8 V ±2 % para esse projeto, e um LDO de ±1 % do 3V0 custaria 35 mW na bateria contra os 11 mW da opção 1 ([02](../hardware_gnssbike/02-calculos.md#o-receptor-no-3v0-e-o-1v8-sem-carga)). A rampa do V_IO fica entre 25 e 35.000 µs/V (máximo absoluto, tabela 12).
- **Corrente:** no 3V0, 19 mA em rastreio e 24 mA na aquisição (16 e 21 mA no VCC mais 3 mA no V_IO, tabelas 15 e 16), contra 7,6 mA do M10N em LEAP; pico de até 100 mA na partida, nos dois, dentro dos 200 mA do BUCK2. Com o receptor no 1V8, até 2026-09-26, eram 26 e 34 mA.
- **Desligar:** com V_IO em 1,8 V e o backup alimentado, a ficha pede desligar o V_IO 100 ms antes do VCC ou mandar `UBX-RXM-PMREQ` antes (seção 4.2 da ficha do F10S, com o mesmo texto da do M10N). Desde 2026-09-26 os dois saem do BUCK2, que também alimenta o MCU e não se corta com o aparelho ligado: o `vcc-supply` do receptor aponta para ele, o `regulator_disable()` do driver no standby não faz nada, e o receptor só dorme por software (`UBX-RXM-PMREQ`, com backup e force, acordando pela linha RX; 46 µA no V_IO). O firmware manda o `UBX-RXM-PMREQ` antes de entrar em ship mode ([05](05-arquitetura-zephyr.md#receptor-gnss)).
- **Configuração:** por `UBX-CFG-VALSET` nas camadas RAM e BBR, porque o standby por software apaga a RAM do receptor, inclusive a configuração; com o V_BCKP segurando a BBR, ele volta configurado. As chaves da UART, da taxa, do modelo dinâmico e da saída de mensagens têm os mesmos IDs nas duas firmwares. **Sem `CFG-PM`:** no F10S não há modo de energia para configurar. O grupo `CFG-SIGNAL` ganha `GPS_L5_ENA`, `GAL_E5A_ENA`, `BDS_B2A_ENA`, `QZSS_L5_ENA` e o NavIC, e toda escrita nele reinicia o subsistema GNSS: o driver manda as nove chaves num quadro só e espera 0,5 s depois do reconhecimento (seção 4.9.20).
- **Sinais:** RXD e EXTINT do MCU para o módulo; TXD e TIMEPULSE do módulo para o MCU, de pino a pino, no mesmo domínio de 3,0 V. O RESET_N (ativo baixo, pelo menos 1 ms) vem de um pino do MCU em dreno aberto, que só puxa para baixo; o pull-up é interno ao módulo. O TIMEPULSE divide o pino com o SAFEBOOT_N por 1 kΩ interno, e o módulo entra em safeboot se o pino estiver baixo na partida: nada de pull-down externo nessa linha. Sem LEAP, o TIMEPULSE do F10S não tem a limitação da SPG 5.30 e serve para medir o LFCLK do módulo.
- **Backup:** V_BCKP de 1,65 a 3,6 V; **28 µA** em backup de hardware (tabela 17, V_BCKP em 3,3 V) e cerca de 3 µA em operação normal, pelo TPS7A02. Em standby de software, 46 µA no V_IO a 3,3 V e 120 nA no VCC. Sem flash no módulo, as efémerides só sobrevivem na BBR: o V_BCKP deixa de ser conforto e vira o que segura a partida a quente.
- **Entrada de RF:** o MAX-F10S tem SAW, LNA e SAW internos e dispensa filtro externo, com figura de ruído de 3,5 dB em L1 e 3,0 dB em L5 (tabela 13); um MAX-M10S ou um MAX-M10N-00B (LNA antes do SAW) pediria um SAW externo. **Atenção:** a tabela 12 do F10S dá um único máximo absoluto de **0 dBm** no RF_IN, sem a exceção de +15 dBm fora da banda que a ficha do M10N-10B traz. Com o BLE e o ANT+ a +8 dBm a centímetros da antena, quem tem de manter o nível abaixo de 0 dBm é o isolamento entre as duas antenas: meça o S21 em 2,44 GHz no protótipo **antes de ligar o rádio na potência cheia**, e se ficar apertado, baixe a potência de transmissão ou ponha um filtro de rejeição de 2,4 GHz na entrada. O bloqueio (queda de C/N0 com o rádio transmitindo) se mede junto.
- **Antena:** **no CAD, desde 2026-09-24, a antena de chip Unictron H2UJ4U1H2Q0100** (5,0 × 3,0 × 0,5 mm) na borda de cima, ou uma externa pelo u.FL `J302`, escolhidas pelo `JP301`; a TE saiu por estoque zero na LCSC e área livre mais larga que a placa ([`hardware_gnssbike/01`](../hardware_gnssbike/01-esquematico.md#folha-3--gnss)). O que esta especificação previa: a TE L000670 na borda de cima da placa, com área livre em todas as camadas e rede de casamento em π. Com o F10S, L5 deixa de ser opção: a antena precisa casar nas duas bandas desde o protótipo, e a eficiência dela em L5 é de 56 % contra 66 % em L1 num plano de 90 × 41 mm, enquanto a placa tem 55 mm. Numa segunda versão, elementos de L1 e L5 na parede da caixa com contatos de mola e um diplexador na RF_IN, como no [desenho](13-placa-nova.md#como-fica-o-aparelho) e nos produtos do mercado ([13](13-placa-nova.md#antena-gnss-dentro-da-caixa)).
- **Caracterização no protótipo:** o F10S na caixa real, com C/N0 **por banda**, ruído na banda (`UBX-MON-SPAN`), partida a frio e a quente, trajeto em cidade e em mata contra uma referência, e consumo no PPK2. O MAX-M10N-10B entra no mesmo footprint para o A/B de autonomia contra precisão, que é o que decide se a troca se paga.

## Barramentos e endereços

| Barramento | Instância | Velocidade | Nível | Dispositivos (endereço de 7 bits) | Observação |
|---|---|---|---|---|---|
| I2C dos sensores | `i2c23` | 400 kHz | 3,0 V, pull-ups de 4,7 kΩ | BMP585 0x47 (SDO no VDDIO; 0x46 com SDO em GND), BMI270 0x68 (SDO em GND; um LSM6DSV16X no mesmo footprint responde em 0x6A), MMC5603NJ 0x30 (fixo; era o MMC5633NJL), OPT3001 0x44 (ADDR em GND) | sem conflito; o firmware nunca varre o barramento, porque o endereço 0x7E põe o MMC5603NJ em I3C |
| I2C de energia | `i2c30` | até 400 kHz | 3,0 V | nPM1300 0x6B (fixo), MAX17262 0x36 (fixo); até 2026-09-24, o AEM10900 em 0x41 (o ADP5091 que o substituiu não tem I²C) | sem conflito; o devicetree ainda declara o AEM10900 em 0x41, peça que saiu: tirar o nó e o driver é trabalho de firmware ([10](10-status-do-port.md#defeitos-abertos)) |
| SPI do armazenamento | `spi00` | 8 MHz | 3,0 V | só a flash NOR MX25R6435F, num chip select (P2.05) | o devicetree fixa `spi-max-frequency = <8000000>`, que é o que a MX25R6435F aceita no modo de baixo consumo; o soquete de cartão saiu da placa em 2026-09-20 |
| SPI do display | `spi22` | 2 MHz (máximo do display) | 3,0 V | Sharp LS027B7DH01A ou JDI LPM027M128C | CS ativo alto |
| UART do GNSS | `uart21` | 9600 baud desde 2026-10-18: é como o MAX-F10S sai de fábrica, e os 38400 que esta linha dava são o padrão da firmware do M10 (manual de integração UBXDOC-963802114-12892, p. 12 e 22; achado G13 da [revisão](../hardware_gnssbike/11-revisao-do-esquematico.md#graves)). O driver desliga o NMEA e pede um `UBX-NAV-PVT` e um `UBX-NAV-SAT` por segundo: cerca de 600 B com 40 satélites à vista, dois terços dos 960 B/s da linha. A banda dupla não muda a conta: o `UBX-NAV-SAT` tem 8 + 12 bytes **por satélite**, não por sinal (seção 3.14.13.1) | 3,0 V nos dois lados | u-blox MAX | direto, sem tradutor, desde 2026-09-26 |
| USB | USBHS | 480 Mbit/s | par diferencial de 90 Ω | USB-C | VBUS do nRF pela VBUSOUT do nPM1300 |
| PWM | `pwm20` a `pwm22` | — | 3,0 V | luz do display, EXTCOMIN, LED RGB (3), buzzer (2) | — |

## Ligações fixas dos CIs

Pinos de configuração e ligações que a validação ([19](19-lista-de-compras.md#correções-de-integração)) conferiu nas fichas.

| CI | Pino | Ligação | Por quê |
|---|---|---|---|
| nPM1300 | VSET1 | 47 kΩ ao GND (5 % no máximo) | BUCK1 parte em 1,8 V (tabela 18) |
| nPM1300 | VSET2 | 150 kΩ ao GND (5 % no máximo) | BUCK2 parte em 3,0 V (tabela 19); nenhum VSET pode ficar aberto |
| nPM1300 | LSIN1 e LSOUT1 | entrada no 3V0, saída no SD3V0, que só tem o `TP107` | sem carga desde 2026-10-18: a flash passou ao 3V0 |
| nPM1300 | LSIN2 e LSOUT2 | entrada no VSYS, saída no 3V3BL | LDO de 3,3 V da luz do display |
| nPM1300 | SHPHLD | botão central ao GND, sem outra ligação | pull-up interno de 50 kΩ; o MCU sabe do botão pelo GPIO3; mais de 10 s pressionado religa o sistema |
| nPM1300 | GPIO3 | interrupção para o MCU | eventos do botão, do carregador e do VBUS |
| nPM1300 | CC1 e CC2 | direto ao conector, com o TPD4E05U06 | Rd interno |
| nPM1300 | NTC | NTC do pack | JEITA: carga de 0 a 45 °C desde 2026-10-18 |
| nPM1300 | LED1 | catodo do LED de carga, anodo no VSYS | acende carregando, sem firmware |
| nPM1300 | VBUSOUT | VBUS do ME54BS13 (pad 9) e o divisor do `DIS_SW` do ADP5091 | detecção e PHY do USB; o USB bloqueia a carga solar |
| AEM10900 | STO_CFG[2], STO_CFG[1], STO_CFG[0] | VINT, GND, VINT | carga até 3,90 V e corte em 3,01 V |
| AEM10900 | R_MPP[2:0] e T_MPP[1:0] | VINT | MPPT a 80 % da tensão em aberto e tempo padrão |
| AEM10900 | KEEP_ALIVE | VINT | mantém a configuração por I2C |
| AEM10900 | I2C_ADDR | I2C_VDD | endereço 0x41 |
| AEM10900 | DIS_STO_CH | VBUSOUT por 100 kΩ, com 1 MΩ ao GND | o USB presente bloqueia a carga solar |
| AEM10900 | TH_REF e TH_MON | RDIV de 22 kΩ e o NTC na face de trás, sob a célula | corte fora de 0 a 45 °C |
| MAX17262 | TH | BATT | temperatura pelo sensor interno; o firmware grava ETHRM = 0 |
| MAX17262 | REG | 0,47 µF ao GND | regulador interno de 1,8 V, sem carga |
| MAX17262 | ALRT | ao GND, como a ficha pede quando o alerta não é usado | dreno aberto; nenhum pino do MCU lê o alerta, e a bola do meio do WLP vai à bola de GND vizinha por uma ponte de 0,1 mm (até 2026-10-19, pull-up de 10 kΩ) |
| MAX-F10S | VIO_SEL | **aberto** | V_IO de 2,7 a 3,6 V (opção 1 da tabela 35 do manual de integração); no GND o máximo absoluto do V_IO cai para 1,98 V e o 3V0 queima o módulo |
| MAX-F10S | TIMEPULSE (SAFEBOOT_N) | sem pull-down | nível baixo na partida põe o módulo em safeboot |
| MAX-F10S | RESET_N | pino do MCU em dreno aberto | pull-up interno do módulo |
| MAX-F10S | V_BCKP | saída do TPS7A02 | efemérides, relógio e as órbitas do AssistNow Autonomous em ship mode; sem flash no módulo, é o que segura a partida a quente |
| TPS7A02 | EN | IN | sempre ligado |
| BMI270 ou LSM6DSV16X | 1 (SDO ou SA0) | GND | 0x68 no BMI270, 0x6A no LSM6DSV16X |
| BMI270 ou LSM6DSV16X | 2 e 3 | VDDIO | a Bosch proíbe GND |
| BMI270 ou LSM6DSV16X | 10 e 11 | abertos | as duas fichas aceitam |
| BMI270 ou LSM6DSV16X | 12 (CS) | VDDIO | I2C |
| BMP585 | CSB | VDDIO | com o CSB baixo na partida, o I2C fica desligado até o próximo reset de energia |
| BMP585 | SDO | VDDIO | endereço 0x47 |
| MMC5603NJ | VDD | 4,7 µF junto do pino | a ficha Rev. B pede pelo menos 2,2 µF |
| OPT3001 | ADDR | GND | endereço 0x44 |
| OPT3001 | INT | pull-up de 10 kΩ, para o MCU | dreno aberto |
| MX25R6435F | WP e HOLD | pull-up de 47 kΩ ao 3V0 | o `CS#` tem pull-up de 100 kΩ ao mesmo 3V0; até 2026-10-18 os três iam ao SD3V0, e antes de 2026-09-20 os dois resistores eram o DAT1 e o DAT2 do microSD |
| Sharp ou JDI | EXTMODE | VDD da tela | VCOM pelo EXTCOMIN |
| TPS610997 | EN | P3.07, com pull-down de 100 kΩ | só o firmware da Sharp liga o boost (era o EN do REG710) |
| ME54BS13 | pads 7, 8 e 9 | D−, D+ e VBUSOUT | USB High Speed (no BM20C eram G6, G7 e H7) |

As linhas do AEM10900 ficam como registro: o ADP5091 que o substituiu em 2026-09-24 configura tudo por resistor — os divisores do MPPT, do `TERM` e do `SETSD`, o `MINOP` e o `VID` — e o corte térmico é o comparador `U105` ([`hardware_gnssbike/01`](../hardware_gnssbike/01-esquematico.md#folha-1--energia)). E a flash fica no 3V0 desde 2026-10-18, sempre ligada, em deep power-down quando parada: o cuidado de manter os pinos do `spi00` baixos com o trilho desligado, que valia para o SD3V0, deixou de ser preciso.

## Alocação de pinos

Esta tabela **não é mais uma proposta**: é o que o devicetree da placa declara, em [`zephyr_app/boards/gnss/gnssbike/`](../zephyr_app/boards/gnss/gnssbike/) (o mapa dos pinos está em `gnssbike-pinctrl.dtsi` e o resto em `gnssbike_nrf54lm20a_cpuapp.dts`). O alvo `gnssbike/nrf54lm20a/cpuapp` compila; `python tools/fw/board_check.py` confere o mapa a cada mudança. **Falta uma conferência contra o BM20C**, e ela é mais estreita do que parece: a ficha Draft 0.99 do módulo, conferida na validação da [lista de compras](19-lista-de-compras.md), diz que ele expõe **64 GPIO** — todos os 66 do chip menos P1.20 e P1.21, que ficam com o cristal de 32,768 kHz ([15](15-avaliacao-componentes.md#módulo-do-mcu)). Os 31 pinos desta tabela estão todos fora desse par, de modo que **o mapa cabe no módulo**. O que ainda não foi levantado aqui é em qual pad LGA cada GPIO sai, que é o que o layout precisa para rotear — não o esquemático, que liga por nome de sinal.

> [!NOTE]
> O módulo do CAD é o MinewSemi ME54BS13, e não o BM20C: os 31 pinos desta
> tabela saem nos pads da ficha V1.0.0 dele, transcritos em
> `PADS_ME54BS13` de [`cad/parts.py`](../hardware_gnssbike/cad/parts.py),
> e a revisão de 2026-10-18 conferiu o mapa de 80 pads
> ([`hardware_gnssbike/01`](../hardware_gnssbike/01-esquematico.md#folha-2--mcu)).
> A conferência contra o BM20C fica como registro.

| Função | Sinais | Periférico | Pino |
|---|---|---|---|
| Armazenamento | SCK, MOSI, MISO, CS da flash NOR | `spi00` e GPIO | SCK P2.01, MOSI P2.02, MISO P2.04, CS P2.05 |
| Display | SCK, MOSI, CS, DISP, EXTCOMIN, EN do REG710 | `spi22` e GPIO | SCK P3.03, MOSI P3.00, CS P3.02, DISP P3.05, EXTCOMIN P3.06, EN P3.07 |
| Display | luz frontal | `pwm20` | P3.08 |
| GNSS | TXD, RXD, RESET_N (o OE do tradutor fica fixo no VCCA) | `uart21` e GPIO | TX P1.04, RX P1.05, RESET_N P1.06 |
| GNSS | EXTINT e TIMEPULSE, ligados na placa e **reservados** | — | EXTINT P1.08, TIMEPULSE P1.09 |
| Sensores | SDA, SCL, INT do IMU, INT do barômetro | `i2c23` e GPIO | SDA P1.29, SCL P1.03, INT do BMI270 P1.10, INT do BMP585 P1.12 |
| Energia | SDA, SCL, interrupção do nPM1300 (GPIO3); o bloqueio da carga solar vem do VBUSOUT, sem pino do MCU | `i2c30` e GPIO | SDA P0.02, SCL P0.03, interrupção P0.00 |
| Botões | 3 entradas; o central também chega ao SHPHLD do nPM1300, que é o que liga o aparelho fora do ship mode | GPIO | esquerda P1.26, centro P1.27, direita P1.30 |
| LED RGB | 3 canais | `pwm22` | P1.16, P1.19, P1.22 |
| Buzzer | 2 canais em contrafase | `pwm21` | P1.25, P1.28 |
| Console | TX, RX em dois pads de teste | `uart20` | TX P1.00, RX P1.31 |
| Dedicados | USB (D+, D−, VBUS), SWD, cristais internos do módulo | — | — |

Total: **31 GPIO** dos 66 do chip, mais os dois reservados do GNSS. Sobram 31 livres, 12 deles pinos de clock; P1.20 e P1.21 ficam com o cristal de 32,768 kHz e P1.01 e P1.02 com os pads do NFC, que saem do reset sem GPIO.

### O que mudou do plano para a placa

Escrever o devicetree derrubou parte do plano anterior desta seção, que repetia os pinos do **nRF54LM20 DK**. Vale registrar, porque nenhum destes problemas aparecia no papel:

| Plano anterior | Placa | Por quê |
|---|---|---|
| console no `uart30`, com o I²C da energia no `i2c30` | console no `uart20` (P1.00 e P1.31) | **cada bloco serial do nRF54LM20A tem um periférico só**; `uart30` e `i2c30` são o mesmo bloco, e o silício recusa |
| I²C da energia com SDA P1.11 e SCL P1.14 | SDA P0.02 e SCL P0.03 | o bloco 30 mora na porta P0; P0.03 é pino de clock, como o SCL exige |
| interrupção do nPM1300 em P0.04 | P0.00 | — |
| EXTINT do GNSS em P1.07 e TIMEPULSE em P1.13 | P1.08 e P1.09 | P1.07 e P1.13 são pinos de clock: gastá-los com sinais que não precisam deles tira do `i2c` e do `spi` a única coisa que eles podem usar |
| botões em P1.26, P1.09 e P1.08 | P1.26, P1.27 e P1.30 | P1.08 e P1.09 passaram a ser o EXTINT e o TIMEPULSE: o plano tinha os dois no mesmo pino |
| INT1 do IMU em P3.04, mais um INT2 | INT do BMI270 em P1.10, INT do BMP585 em P1.12 | o driver usa uma interrupção só por peça, e P3.04 é pino de clock |
| microSD com CS em P2.03 e detecção de cartão | não existem | o soquete saiu em 2026-09-20; P2.03 fica livre para um overlay de protótipo |
| ALRT do MAX17262 | sem pino | o driver não usa a linha; um pino que a firmware não alcança não entra no devicetree. O IRQ do AEM10900 saiu com a peça, em 2026-09-24: o ADP5091 não tem linha ao MCU |
| EN do REG710 e luz do display sem pino | P3.07 e P3.08 | — |

Duas regras de pino do nRF54LM20A (ficha 4539_001 v1.0) mandam no mapa:

1. **Pinos de clock.** O SCL do TWIM e o SCK do SPIM só funcionam nos pinos de clock (tabela 79): P0.03, P0.04, P0.06, P0.07, P1.03, P1.04, P1.07, P1.13, P1.14, P1.17, P1.18, P1.23, P1.24, P2.01, P2.06, P3.03 e P3.04. O dado do mesmo periférico fica num pino vizinho, para os atrasos internos baterem. As amostras da Nordic para o nPM1300 EK põem o SCL em P1.12, que não é pino de clock.
2. **Pads do NFC.** P1.01 (NFC1) e P1.02 (NFC2) saem do reset como pinos de antena NFC, com a função de GPIO desligada (tabela 78 e registrador `PADCONFIG` do NFCT, que vale 1 no reset). O Zephyr só os libera com `nfct-pins-as-gpios` no nó `uicr`, e aí não há NFC. O mapa deixa os dois de fora, então a antena NFC continua possível.

## Placa de circuito impresso

- **Contorno:** **34 × 95 mm** (90 até 2026-09-26: os 5 mm a mais vieram das teclas espalhadas na largura do display, que a área da antena do módulo de rádio só deixa passar com o módulo 5 mm mais baixo), cantos com raio de 4 mm. O tamanho sai do **circuito**, não da caixa: quem manda é a 7.2 da ficha do ME54BS13, que pede 50 mm entre os dois módulos de rádio desta placa. A conta está em [`hardware_gnssbike/04-pcb-e-caixa.md`](../hardware_gnssbike/04-pcb-e-caixa.md#de-onde-saem-os-34--90). A caixa de 62 × 106 mm (104 no conceito; 2 mm a mais para o berço da antena GNSS externa) segue tendo o tamanho que o display, a bateria e a mão pedem, e a placa cabe nela com folga de sobra. Origem no canto de cima à esquerda, com a placa vista pela frente.
- **Espessura e camadas:** 0,8 mm, 4 camadas, controle de impedância; o desenho do receptáculo USB-C da Molex recomenda 0,8 mm.

| Camada | Uso |
|---|---|
| L1 (frente) | componentes da face do display, sinais rápidos curtos, rede em π da antena GNSS |
| L2 | GND sólido, referência de L1 e L3 |
| L3 | 3V0 e 1V8 em áreas, sinais lentos |
| L4 (trás) | componentes da face da bateria, sinais |

As espessuras de dielétrico saem com o fabricante para 90 Ω diferencial no USB e 50 Ω na RF_IN do GNSS.

- **Zonas** (posições do [desenho](13-placa-nova.md#como-fica-o-aparelho), a fechar no layout):

| Zona | x (mm) | y (mm) | Conteúdo | Restrição |
|---|---|---|---|---|
| Antena GNSS | 0 a 55 | 0 a 8 | TE L000670 na borda de cima (protótipo) ou os contatos dos elementos na parede | sem cobre sob a antena em todas as camadas; nada metálico mais alto que 3 mm num raio de 10 mm |
| GNSS | 20 a 35 | 2 a 16 | módulo MAX e filtro do 1V8 | sob o display: altura até 3,0 mm (o módulo tem 2,7 mm no máximo, cota C da ficha; o teto era 2,6 até 2026-09-26) |
| LED | 50 a 53 | 0 a 3 | LED RGB sob o furo de luz | trilhas curtas, fora da área livre da antena |
| IMU e magnetômetro | 8 a 15 | 20 a 23 | BMI270 e MMC5633NJL | longe de correntes altas e de ímãs |
| FPC do display | 3,7 a 7,1 | 29,5 a 39,5 | Hirose FH28 na borda esquerda | longe das antenas |
| Buzzer | 10,5 a 21,5 | 46,5 a 55,5 | piezo, com saída de som na caixa | — |
| Energia | 16 a 38 | 67 a 90 | nPM1300, AEM10900, MAX17262, indutores, conectores da bateria e dos painéis | cobre largo nos caminhos de corrente |
| Armazenamento | 0 a 14 | 67 a 83 | soquete do microSD com a boca na borda esquerda (só no protótipo) e a flash NOR | — |
| Barômetro | 4,5 a 8 | 83 a 86,5 | BMP585 na face de trás, junto do respiro | fora da sombra da bateria |
| BM20C | 45 a 55 | 71,5 a 91 | módulo de 10,0 × 16,2 mm na borda direita; os últimos 5,5 mm são a área da antena (y 82 a 88), com área livre até y 91 | ficha da Fanstel (p. 17): a área da antena fica fora da placa ou numa região sem terra e sem trilhas em todas as camadas, com cerca de 5 mm livres para o lado; o módulo nunca no meio da placa; metal externo a pelo menos 30 mm para o melhor alcance, o que a bateria, o botão da direita e o parafuso de baixo não cumprem: medir o alcance no protótipo |
| Botões | 8 a 47 | 88 a 95 | 3 chaves táteis (centros em x 12,5, 27,5 e 42,5, y 91,5) | — |
| USB-C | 23 a 32 | 94 a 97 | receptáculo IPX8 na borda de baixo, com o anel contra a parede | TVS junto do conector |
| Luz ambiente | 0,4 a 2,4 | 88 a 90 | OPT3001 sob a janela de baixo | — |

- **Faces:** na face da frente, sob o display, só peças de até 3,0 mm (2,6 até 2026-09-26; o receptor tem 2,7 no máximo) e, fora dele, até 3,9 (a tampa da caixa fica a 4,2 da face da placa); na face de trás, na área da bateria (y 9,9 a 69,9 da placa de hoje), só peças de até 1,2 mm, com fita isolante sobre elas.
- **Fixação:** 2 furos M2, em (3,2; 7,0) e (14,4; 91,7) da placa de hoje, com bossa na caixa nos dois (nenhum sobre a célula) e quatro pilares nos cantos; a conta de [02](../hardware_gnssbike/02-calculos.md#quantos-parafusos-a-placa-precisa).
- **Conectores:** display (FPC de 10 vias) na borda esquerda, com o do filme de luz (4 vias) ao lado; bateria (JST SH de 6 vias, `J102`) **na frente**, em pé entre o SWD e o USB-C; painéis em três grupos (frente, esquerda, direita) num JST ZH de 4 vias (`J103`) **no verso**, em pé na borda esquerda; USB-C na borda de baixo; a memória é soldada (sem microSD).

## Empilhamento mecânico

Da frente para trás, na área do display:

| Camada | Espessura (mm) | Observação |
|---|---|---|
| Parede da frente e janela | 1,2 | policarbonato ou vidro sobre o display |
| Display Sharp com o filme de luz | 1,68 | 1,625 mm da tela e 0,05 mm do filme, mais o adesivo; o JDI tem 1,39 mm |
| Espuma e folga | 0,5 | — |
| Componentes da face da frente | até 2,6 | o módulo GNSS tem 2,5 mm |
| PCB | 0,8 | 4 camadas |
| Componentes da face de trás | até 1,2 | fora da área da bateria, até 2,0 mm |
| Bateria | 7,6 | 7,0 mm e cerca de 8 % de folga para inchaço |
| Parede de trás | 1,5 | o engate de quarto de volta soma 3 mm por fora |
| **Total** | **17,1** | a caixa tem 19 mm: sobram cerca de 1,9 mm para tolerâncias e para os chanfros com painéis |

## Regras de layout

1. **Antena GNSS:** área livre em todas as camadas, rede em π junto ao ponto de alimentação e sintonia com VNA na caixa final; bateria, soquete microSD, parafusos e painéis fora do caminho entre a antena e o céu ([13](13-placa-nova.md#regras-de-projeto)).
2. **Rádio de 2,4 GHz:** o BM20C na borda, no canto oposto ao GNSS, com a área da antena (os últimos 5,5 mm do módulo) fora da placa ou sem cobre em todas as camadas; medir o S21 entre as duas antenas no protótipo.
3. **Clocks e ruído:** a flash NOR a 8 MHz; linhas do display, do cartão e do USB em camada interna entre planos de terra e longe da zona do GNSS. Clocks até cerca de 2 MHz, como o SPI do display, têm harmônicos dentro de L1 e L5: bordas lentas (resistor em série), trilhas curtas e o FPC do display pela esquerda.
4. **Fontes chaveadas:** laços dos bucks do nPM1300 e do boost do AEM10900 curtos, indutores junto dos pinos, no lado oposto e na diagonal da antena GNSS; ripple do 1V8 abaixo de 50 mV no módulo GNSS.
5. **USB:** D+ e D− como par diferencial de 90 Ω, curto, sem vias se possível; TVS junto do conector.
6. **Bateria e temperatura:** NTC do pack no nPM1300 e segundo NTC colado na célula para o AEM10900; célula longe dos painéis e do carregador, porque a caixa ao sol passa de 45 °C.
7. **Vedação:** respiro com membrana para o barômetro; USB-C IPX8, vedado no corpo e por anel na parede; microSD com tampa só no protótipo; botões selados.
8. **Montagem:** BM20C (LGA), MAX17262 e MMC5633NJL (WLP) pedem estêncil e forno; com o BM20C, no máximo duas passagens pelo forno, com o lado do módulo por último; o MAX-F10S é MSL 4 (o MAX-M10N-10B também) e o BMP585, MSL 3.

## Teste e bring-up

- **Pontos de teste:** VBUS, VBAT, VSYS, 3V0, 1V8, SD3V0, 3V3BL, 5V0, VBCKP e GND, com jumper de 0 Ω em série nos trilhos de cada bloco (módulo, GNSS, display, sensores, armazenamento) para medir corrente com o PPK2.
- **Depuração:** SWD (SWDIO em J3, SWDCLK em K3, reset em G2, VDD e GND) num footprint Tag-Connect TC2030-NL, para o cabo TC2030-CTX-NL (conector Cortex de 10 vias do J-Link) preso pelo TC2030-CLIP, **e**, desde 2026-09-26 a pedido do dono, num conector Cortex Debug de 10 vias (`J202`, 2 × 5 a 1,27 mm, SMD) nas mesmas redes, onde o adaptador de 9 vias do J-Link encaixa sem clipe ([hardware_gnssbike/06](../hardware_gnssbike/06-conectores-e-pontos-de-teste.md#j202--depuração-swd-o-conector)); console no `uart20` (P1.00 e P1.31), em dois pads.

```mermaid
flowchart LR
    A["1 · energia<br/>BUCK2 3,0 V e BUCK1 1,8 V<br/>pelos RVSET"] --> B["2 · MCU<br/>SWD, LED"]
    B --> C["3 · I2C de energia<br/>nPM1300 e MAX17262<br/>(o ADP5091 não tem I2C)"]
    C --> D["4 · display"]
    D --> E["5 · sensores"]
    E --> F["6 · GNSS<br/>UART, TIMEPULSE, C/N0"]
    F --> G["7 · armazenamento e USB"]
    G --> H["8 · BLE e ANT+"]
    H --> I["9 · carga solar e dupla<br/>PPK2 e temperatura"]
    I --> J["10 · consumo por trilho<br/>e estados de energia"]
```

## Pendências

| Pendência | Como fechar |
|---|---|
| **Tolerância do cristal de 32,768 kHz do ME54BS13** | O cristal **existe, dentro do módulo** — e é por isso que ele não aparece no esquemático nem na placa: os pinos P1.20 e P1.21 do nRF54LM20A, que são o LFXO, **não são expostos** pelo módulo, o que só faz sentido com um cristal ligado a eles lá dentro. O que falta é a **tolerância**: a ficha V1.0.0 do ME54BS13 **não menciona cristal uma única vez**, e o ANT+ exige no máximo **±50 ppm** (o RC interno do nRF54 é ±250 ppm e não serve). Fechar: pedir o número à MinewSemi, e medir o LFCLK contra o 1 PPS do GNSS no protótipo |
| Módulo GNSS | caracterizar o MAX-F10S no protótipo (C/N0 por banda, `UBX-MON-SPAN`, consumo real) e fazer o A/B com o MAX-M10N-10B; medir o S21 entre as antenas antes de ligar o rádio na potência cheia, porque a ficha do F10S dá 0 dBm no RF_IN sem exceção fora da banda ([13](13-placa-nova.md#impacto-no-firmware)) |
| Carga dupla | nPM1300 e ADP5091 (era o AEM10900) na mesma célula, em bancada: bloqueio pelo VBUSOUT, fim de carga, medição, temperatura, corrente de pico do painel ([15](15-avaliacao-componentes.md#bancada-antes-do-layout)) |
| Display | a JDI saiu de venda: comprar todas as telas do lote, mais duas de reserva (decisão D1); a dobra das fitas está conferida na caixa; com o Azumo, a polaridade do LED por teste de diodo e conferir com a Azumo o que o código 11103-06 entrega ([19](19-lista-de-compras.md#antes-de-fechar-o-pedido)) |
| Antena GNSS de parede | fornecedor de antena sob medida para a segunda versão |
| Bateria | pronta, do AliExpress: 705050 (2500 mAh) com proteção e NTC (3 fios, ou um NTC avulso colado nela); o B do NTC vai no devicetree |
| Mecânica | caixa, janela dos painéis, vedação, fixação da placa e dos painéis |
| Estoque | resolvido na [lista de compras](19-lista-de-compras.md#trocas) (BMI270 e, desde 2026-09-24, MMC5603NJ); a lista inteira é conferida de novo no dia do pedido, e faltam códigos da LCSC em 48 resistores |
| Colhedor solar | o AEM10900 saiu em 2026-09-24; o ADP5091 tem código na LCSC (C579259), com preço e estoque não conferidos ([19](19-lista-de-compras.md#energia)) |
| Armazenamento | MX25R6435F: conferir na bancada o consumo de apagamento no modo de baixo consumo e o tempo de saída do deep power down, com o `zephyr,flash-disk` montado em `/SD:` |
| USB-C | o Molex saiu em 2026-09-24; com o HRO TYPE-C-31-M-12, a placa continua em 0,8 mm no CAD, e a abertura da caixa leva uma porta articulada |

## Referências

- [13-placa-nova.md](13-placa-nova.md): pesquisa, alternativas e fontes de cada bloco.
- [15-avaliacao-componentes.md](15-avaliacao-componentes.md): avaliação e escolha de cada componente, com as fontes conferidas.
- [19-lista-de-compras.md](19-lista-de-compras.md): as duas passagens de validação, as trocas e a lista de compras.
- Conferidos na validação: Fanstel, BM20C Product Specifications Draft 0.99 (pinagem, p. 11; montagem, p. 17) e biblioteca Eagle BM20C-V7; u-blox, MAX-M10N-10B Data sheet R05 (UBXDOC-304424225-18248, tabelas 12, 13, 15 e 16), hoje a alternativa; Nordic, nPM1300 Product Specification v1.1 (tabelas 18 e 19 do VSET, 23 e 24 da LDSW, 33 do ship mode e registrador LPRESETCONFIG); Bosch, BMI270 (BST-BMI270-DS000-08, tabela 22) e BMP585 (interface pelo CSB); ST, LSM6DSV16X (tabela 2); Memsic, MMC5633NJL Rev A (mapa de registradores e I3C); TI, TPS7A02 e ESD761; JST, catálogos SH e GH.
- Conferidos para esta especificação: u-blox MAX-F10S Data sheet R03, UBXDOC-963802114-12732 (pinagem da tabela 10, máximos absolutos da tabela 12 — rampa do V_IO e os 0 dBm do RF_IN —, figura de ruído da tabela 13, correntes das tabelas 15 e 16 e backup da tabela 17) e u-blox F10 SPG 6.00 Interface description, UBX-23002975 R02 (grupos de configuração sem o `CFG-PM`, chaves de `CFG-SIGNAL` da tabela 46 e o reinicio do subsistema na seção 4.9.20); MAX-M10N-00B Data sheet R05 (pinos 16 e 17 reservados); Nordic nRF54LM20A/B Datasheet v1.0 (USBREG: VBUS de 5 V e VDD para o USB) e nPM1300 Product Specification v1.1 (VBUSOUT, CC1 e CC2 com Rd interno, VSET1 e VSET2, chaves de 100 mA, "VSYS must not be supplied from an external source"); e-peas AEM10900 (endereço 0x40 ou 0x41, corrente de entrada); TI [TXU0204](https://www.ti.com/product/TXU0204), [TPS7A02](https://www.ti.com/product/TPS7A02) e [OPT3001](https://www.ti.com/product/OPT3001).
- NCS v3.3.0: `zephyr/drivers/sensor/bosch/bmp581/bmp581.h` (endereços 0x46 e 0x47 da família BMP5) e os exemplos com `lis2mdl@1e`, `opt3001@44`, `npm1300@6b`, `max17262@36` e `lsm6dsv16x@6b`.
