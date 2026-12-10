# Avaliação dos componentes da placa nova

Avaliação de engenharia, bloco a bloco, dos componentes principais da placa nova. Para cada bloco: o que ele precisa atender, os candidatos comparados com números de datasheet, os riscos, a escolha e os detalhes que o esquemático precisa. A especificação que resulta daqui está em [14-hardware-placa-nova.md](14-hardware-placa-nova.md); a pesquisa de mercado e as fontes de cada bloco, em [13-placa-nova.md](13-placa-nova.md).

> [!IMPORTANT]
> Avaliação feita sobre datasheets e notas de aplicação, sem bancada: nenhum componente foi montado nem medido. Cada escolha diz qual medida a confirma. Preço e estoque são da DigiKey em 2026-09-18 e mudam rápido.

> [!NOTE]
> A [lista de compras](19-lista-de-compras.md) validou cada peça em duas passagens, compra e integração, e o texto abaixo já traz o que mudou: o BMI270 e o MMC5633NJL entram no lugar do LSM6DSV16X e do LIS2MDL, sem estoque; o BUCK2 dá os 3,0 V e o BUCK1, os 1,8 V, pela tabela dos resistores de VSET; o indutor do AEM10900 passa a 4,7 µH; o ESD761, o NTC da TDK, o JST GH e o receptáculo da Molex substituem o ESD751, o NTC da Murata, o JST SH e o Amphenol.
>
> **A tela voltou a ser o JDI em 2026-09-23**, por decisão do dono: o
> **LPM027M128C**, peça única com luz frontal integrada, no lugar do par
> Sharp LS027B7DH01A + filme Azumo que a lista tinha adotado. A Sharp segue
> como plano B ([Display](#display)).

> [!NOTE]
> **Depois desta avaliação, o CAD trocou várias escolhas**, a maioria em
> 2026-09-24, quando a placa passou a ser montada na JLCPCB com peças da
> LCSC, e o resto na revisão do esquemático de 2026-10-18
> ([11](../hardware_gnssbike/11-revisao-do-esquematico.md)). O texto abaixo
> guarda a avaliação como foi feita; o que a placa monta hoje, peça a peça,
> está em [materiais por folha](../hardware_gnssbike/05-materiais.md).
>
> | Bloco | Escolha desta avaliação | No CAD em 2026-10-19 | Desde |
> |---|---|---|---|
> | Carga pelo painel | e-peas AEM10900, indutor de 4,7 µH | Analog Devices ADP5091, indutor Sunlord de 22 µH; o corte térmico é um comparador TLV7031 alimentado pelo `VBAT_SYS` | 2026-09-24; o comparador em 2026-09-26, no `VBAT_SYS` em 2026-10-18 |
> | MCU | Fanstel BM20C | MinewSemi ME54BS13 (o BM20C fica de alternativa, com outro footprint) | 2026-09-23 |
> | Display | JDI LPM027M128C, com a Sharp no plano B | a JDI ou a Sharp LS027B7DH01A, nua ou como o Azumo 11103-06, no mesmo Molex 503480-1000, com um boost TPS610997 para os 5 V da Sharp; a JDI saiu de venda | 2026-10-18 |
> | Antena GNSS | TE L000670 | Unictron H2UJ4U1H2Q0100 na borda de cima, ou uma externa pelo u.FL `J302` | 2026-09-24 |
> | Magnetômetro | Memsic MMC5633NJL | Memsic MMC5603NJ, mesmo endereço e mesmo ID | 2026-09-24 |
> | Armazenamento | NOR soldada atrás da `LDSW1`, microSD no protótipo | MX25R6435F no `3V0`, em deep power-down, sem soquete | 2026-10-18 |
> | USB-C | Molex 2036150003 | HRO TYPE-C-31-M-12 | 2026-09-24 |
> | Proteção do VBUS | TI ESD761 | Nexperia PESD24VS1UL, 24 V de trabalho (o TI TPD1E05U06, de 5,5 V, esteve no lugar de 2026-09-24 a 2026-10-18) | 2026-10-18 |
> | Bateria | dois NTC na célula | um NTC no pack, para o JEITA de 0 a 45 °C, e o NTC do corte solar na placa (`RT101`) | 2026-09-26; o JEITA em 2026-10-18 |
> | Teclas | Omron B3S-1002P | XunPu TS-1088R-02026 | 2026-09-24 |
> | LED RGB | Kingbright APTF1616SEEZGKQBKC | TUOZHAN S4-3528RGBTA-A | 2026-09-24 |
> | Buzzer | Same Sky CPT-1117-83-SMT-TR | Same Sky CPT-12123-81-SMT-TR (o Murata PKLCS1212E4001-R1 esteve no lugar de 2026-09-24 a 2026-10-18) | 2026-10-18 |
> | Luz do display | um resistor de 39 Ω | um de 150 Ω por catodo da JDI, e 39,2 Ω para a luz do Azumo | 2026-09-26; o Azumo em 2026-10-18 |
> | Conector da bateria | JST GH de 6 vias | JST SH SM06B-SRSS-TB, que cabe sob a tampa | 2026-09-26 |

**Nesta página:** [Resumo](#resumo) · [Critérios](#critérios) · [Carga: USB-C e painel solar](#carga-usb-c-e-painel-solar) · [GNSS](#gnss) · [Módulo do MCU](#módulo-do-mcu) · [Display](#display) · [Antena GNSS](#antena-gnss) · [Sensores](#sensores) · [Armazenamento](#armazenamento) · [USB-C e proteção](#usb-c-e-proteção) · [Bateria](#bateria) · [Tradutor de nível e backup do GNSS](#tradutor-de-nível-e-backup-do-gnss) · [Interface](#interface) · [Bancada antes do layout](#bancada-antes-do-layout) · [Referências](#referências)

## Resumo

| Bloco | Escolha | Por quê | Plano B |
|---|---|---|---|
| Carga pelo USB-C | Nordic nPM1300 (QFN32) | carregador de 32 a 800 mA com power path, CC sem resistor externo, 2 bucks, 2 chaves, ship mode de 370 nA e driver no NCS v3.3.0 | nenhum candidato junta tudo isso com driver |
| Carga pelo painel | e-peas AEM10900 (QFN28), indutor de 4,7 µH — **no CAD desde 2026-09-24: Analog Devices ADP5091**, com indutor de 22 µH | o único avaliado com MPPT na faixa das strings de 3 células, cerca de 90 % de rendimento a 1,5–1,7 V e corte térmico sem MCU | nenhum com corte térmico e 80 mA; o BQ25798 pediria strings de 7 células ou mais |
| Convivência das cargas | o USB bloqueia o solar no hardware (DIS_STO_CH pelo VBUSOUT; com o ADP5091, o `DIS_SW`) | os dois carregadores nunca trabalham juntos | bloqueio por registrador, pelo firmware |
| Medição | Analog Devices MAX17262 | vê as duas fontes, também com o aparelho desligado | nRF Fuel Gauge corrigido pelo APM (perde a carga em ship mode) |
| GNSS | u-blox MAX-F10S, L1 + L5 | 1 m de CEP contra 1,5 m, no mesmo encapsulamento MAX e com o mesmo driver UBX; é o multibanda que menos consome (46,8 mW contra 59 do LC79H e 79 do LC29H). Custa autonomia: o aparelho vai a cerca de 58 mW e dura cerca de 115 h, contra 21 mW e 310 h do MAX-M10N-10B em LEAP | MAX-M10N-10B no mesmo footprint |
| MCU | Fanstel BM20C (nRF54LM20A) — **o CAD monta o MinewSemi ME54BS13** ([Módulo do MCU](#módulo-do-mcu)) | módulo certificado, 64 GPIO, antena e cristais inclusos; o QFN52 não tem pinos suficientes | chip em CSP98 com antena própria |
| Display | **JDI LPM027M128C**, MIP de 8 cores com luz frontal integrada (decidido em 2026-09-23) | peça única: sem etapa de laminação, mesma resolução, 30 µW a 1 quadro/s contra 175 µW da Sharp, e cor. Custa R$ 776 contra US$ 90,06 do par, **sem canal autorizado e sem garantia** | Sharp LS027B7DH01A, nua ou como o Azumo 11103-06, no mesmo conector: **desde 2026-10-18 a placa aceita as duas telas**, e a JDI saiu de venda |
| Antena GNSS | TE L000670 no protótipo — **no CAD desde 2026-09-24: Unictron H2UJ4U1H2Q0100**, com o u.FL `J302` de alternativa | L1 e L5 numa alimentação só: o F10S precisa das duas bandas, e ela ainda serve ao M10N do A/B | elementos de parede sob medida |
| Barômetro | Bosch BMP585 | robusto a água e produtos químicos (15 bar sem efeito, pela ficha), 1,3 µA a 1 Hz, ±0,5 Pa/K | ST LPS28DFW |
| IMU e magnetômetro | Bosch BMI270 e Memsic MMC5633NJL — **no CAD, o MMC5603NJ** desde 2026-09-24 | em estoque, com driver no NCS v3.3.0 e despertar por movimento; o footprint do IMU aceita o ST LSM6DSV16X | ST LSM6DSV16X e LIS2MDL, quando voltarem ao estoque |
| Luz ambiente | TI OPT3001 | resposta do olho humano, 1,8 µA | Vishay VEML7700 |
| Armazenamento | **flash NOR SPI soldada** (microSD só no protótipo; no CAD não há soquete, e a flash fica no `3V0` desde 2026-10-18) | preço: o SD NAND de 1 Gbyte sai por mais que o resto do armazenamento vale, e o aparelho usa dezenas de megabytes, não gigabytes | SD NAND XTX; microSD em soquete com tampa |
| USB-C | receptáculo IPX8 Molex 2036150003 — **no CAD desde 2026-09-24: HRO TYPE-C-31-M-12** | dispensa a tampa de borracha; o desenho confirma o anel de vedação | Amphenol 12402484E512A, depois do desenho; GCT USB4105-GF-A com tampa |
| Proteção do USB | TI ESD761 no VBUS, TI TPD4E05U06 no D+, D−, CC1 e CC2 — **no VBUS, desde 2026-10-18, o Nexperia PESD24VS1UL** | o TVS do VBUS não conduz até 24 V e preserva os 22 V do nPM1300 | TI TVS2200 no VBUS |
| Bateria | LiPo de 1 célula, 2000 mAh, com PCM e 2 NTC (desde 2026-09-26, um NTC no pack e o do corte solar na placa) | 60 × 36 × 7 mm; o PCM é obrigatório (o nPM1300 não tem UVLO) | 2500 mAh se a caixa crescer |
| Backup do GNSS | TI TPS7A02 | 25 nA no backup | — |
| Tradutor de nível | **nenhum, desde 2026-09-26**: o receptor passou a 3,0 V, no trilho do MCU (opção 1 da tabela 35 do manual de integração) | o BUCK1 é de ±5 % e o projeto de 1,8 V pede ±2 %; o LDO de ±1 % custava 35 mW na bateria, a opção 1 custa 11 | TI TXU0204 com o receptor a 1,8 V, o que era |

## Critérios

1. **Energia no uso típico.** O GNSS domina o [orçamento de energia](13-placa-nova.md#orçamento-de-energia): cada miliwatt economizado nele vale mais que em qualquer outro bloco e decide se o painel sustenta o aparelho num pedal de sol.
2. **Funcionar desligado e ao sol.** O painel carrega com o MCU em ship mode, então toda proteção da célula precisa funcionar sem firmware.
3. **Driver no NCS v3.3.0**, ou um esforço conhecido para escrever um.
4. **Montagem do protótipo:** QFN, LGA e módulos com castelação antes de WLCSP de passo fino.
5. **Compra:** estoque em distribuidor autorizado, datasheet público e ciclo de vida ativo.
6. **Robustez:** chuva, vibração e a faixa de 0 a 60 °C da caixa ao sol.
7. **Risco técnico:** comportamento não documentado conta contra e vira item de [bancada](#bancada-antes-do-layout).

## Carga: USB-C e painel solar

> [!NOTE]
> O colhedor que esta seção escolhe, o AEM10900, saiu do CAD em
> 2026-09-24: a linha e-peas inteira estava com estoque zero na LCSC. O
> ADP5091 que o substituiu não tem I²C nem entrada de temperatura, e o
> corte térmico virou um comparador externo, alimentado pelo `VBAT_SYS`
> desde 2026-10-18; o bloqueio pelo USB é o mesmo, no `DIS_SW`
> ([01](../hardware_gnssbike/01-esquematico.md#folha-1--energia)). O JEITA
> do nPM1300 só carrega de 0 a 45 °C desde 2026-10-18.

### Requisitos

| Requisito | Valor | Origem |
|---|---|---|
| Entrada USB | USB-C de 5 V como sink, sem USB PD; capacidade da fonte lida pelo CC (padrão, 1,5 A ou 3 A) | [14](14-hardware-placa-nova.md#alimentação) |
| Carga pelo USB | 2000 mAh em cerca de 5 h (400 mA, 0,2C, desde 2026-12-10; eram 600 mA, 0,3C), JEITA, fim de carga em 4,20 V (ou 4,10 V para vida longa) | [14](14-hardware-placa-nova.md#carga) |
| Painel | 6 módulos ANYSOLAR KXOB25-05X3F em paralelo, em 3 faces com orientações diferentes. Cada módulo é uma string de 3 células: 2,07 V em aberto a 25 °C (cerca de 2,30 V a −20 °C) e 1,67 V com 18,4 mA no ponto de máxima potência a 1 sol | [13](13-placa-nova.md#painel-solar) |
| Corrente do painel | pico de cerca de 80 a 88 mA ao meio-dia, com o aparelho na horizontal; de 1 a 30 mA na maior parte do tempo | cálculo abaixo |
| Carga desligado | o painel carrega com o aparelho em ship mode; o corte térmico não pode depender do MCU, porque a caixa ao sol passa de 45 °C | [13](13-placa-nova.md#dois-carregadores-na-mesma-célula) |
| Medição | estado de carga com as duas fontes, inclusive o que o painel põe com o aparelho desligado | — |

Pico do painel: com o sol a pino e o aparelho na horizontal, os 2 módulos da face da frente (inclinada cerca de 10°, pelo [desenho](13-placa-nova.md#como-fica-o-aparelho)) dão 2 × 18,4 × cos 10° ≈ 36 mA, e os 4 dos chanfros de 45° dão 4 × 18,4 × cos 45° ≈ 52 mA: cerca de 88 mA antes das perdas da janela. Com o sol de lado, um chanfro recebe o sol de frente e o outro só luz difusa, e o total cai para 65 a 72 mA. As 3 faces nunca recebem o sol de frente ao mesmo tempo, então os 110 mA da soma dos 6 módulos nunca acontecem.

### Topologias comparadas

| Topologia | Como funciona | Veredito |
|---|---|---|
| **A. nPM1300 + AEM10900 + MAX17262** | cada fonte com o seu carregador, os dois no nó da bateria; o medidor fica entre esse nó e a célula | **escolhida** |
| B. TI BQ25798 sozinho | um carregador buck-boost com duas entradas e MPPT | descartada. A entrada começa em 3,6 V, o que pede strings de 7 células ou mais em série; a 65 °C, a tensão de máxima potência de 7 células cai para cerca de 3,4 V (−1,74 mV/K por célula) e o carregador para no sol forte. Uma string em série atravessaria faces com sol diferente e ficaria presa à célula mais escura. Consome 17 µA só com a bateria, não tem reguladores nem driver no NCS, e o rendimento com poucos miliwatts não é publicado |
| C. Painel direto no VBUS do nPM1300 | sem harvester | descartada. O VBUS pede de 4,0 a 5,5 V, e o nPM1300 só limita a corrente (100 mA até o firmware mudar) e desliga o SYSREG abaixo do VBUSMIN: sem regulação da tensão de entrada não há MPPT. O carregador é linear, com cerca de 75 % de rendimento de 5 V para 3,7 V |
| D. Harvester no VSYS do nPM1300 | o solar alimentaria o sistema | descartada. O datasheet proíbe ("VSYS must not be supplied from an external source"), e nada carregaria com o aparelho desligado |
| E. A, com outro harvester | BQ25570, ADP5091, MAX20361, AEM10330, AEM10941 | ver [Harvester](#harvester) |
| F. A, sem o MAX17262 | o nRF Fuel Gauge do nPM1300, corrigido pela energia que o APM do AEM10900 informa | descartada. O nRF Fuel Gauge só vê a corrente que passa pelo nPM1300; a correção pede o fator α do APM (a e-peas fornece sob pedido) e perde tudo o que o painel carrega em ship mode. O MAX17262 custa 5,2 µA e um CI |

### Harvester

O corte térmico autônomo é eliminatório: com o aparelho desligado ao sol, só o harvester decide se carrega uma LiPo a 50 °C.

| CI | Entrada (MPPT) | Partida a frio | Corrente de entrada | Corte térmico sem MCU | Encapsulamento | Veredito |
|---|---|---|---|---|---|---|
| **e-peas AEM10900** | 0,12 a 2,73 V (circuito aberto até 3,0 V) | 250 mV, 2,47 µW | 65,5 mA com 6,8 µH e 175,5 mA com 3,3 µH (tabela 6; a fórmula da seção 6.7.2 dá 85 mA com 6,8 µH) | sim (0 e 45 °C por padrão) | QFN28 de 4 × 4 mm | **escolhido** |
| e-peas AEM10941 | 50 mV a 4,5 V | 380 mV, 3 µW | 110 mA | não listado | QFN | sem corte térmico confirmado; os 2 LDOs internos não servem aqui |
| e-peas AEM10330 | 0,1 a 4,5 V | 275 mV, 3 µW | curva publicada até 50 mA | não (só o bloqueio externo EN_STO_CH) | QFN | sem corte térmico |
| TI BQ25570 | 0,1 a 5,1 V depois da partida | 600 mV | 100 mA | não | QFN | sem corte térmico; limiares por resistores |
| ADI ADP5091 | 0,08 a 3,3 V | 380 mV | 6 µW a 600 mW | não confirmado | LFCSP | corte térmico não confirmado |
| ADI MAX20361 | não confirmada | 225 mV | 15 µW a mais de 300 mW | sim (0 e 45 °C) | WLP de 1,63 × 1,23 mm | difícil de montar no protótipo; faixa de entrada não confirmada |

Por que o AEM10900:

- **Faixa certa para strings de 3 células:** MPPT até 2,73 V e circuito aberto até 3,0 V cobrem os 2,30 V das 3 células a −20 °C com folga; 4 células chegariam a 2,97 V a −5 °C, no limite.
- **Rendimento publicado:** a figura 4 do datasheet (com 6,8 µH) dá cerca de 87 a 91 % com 1,5 a 1,7 V na entrada, de 0,1 a 10 mA, com a bateria de 2,85 a 4,5 V.
- **Tudo sem firmware:** limiares de carga pelos pinos, corte térmico por NTC, bloqueio da carga pelo pino DIS_STO_CH, keep-alive pela bateria (162 a 242 nA).
- **Com firmware, se quiser:** I2C para limiares, medidor de energia (APM) e interrupção. Não há driver no Zephyr; são poucos registradores.

### Medição da carga

O nRF Fuel Gauge da Nordic roda no MCU e usa a corrente que o nPM1300 mede no próprio caminho da bateria. A corrente do AEM10900 entra na célula por fora desse caminho, e em ship mode ninguém mede nada. O MAX17262 fica em série com a célula e vê a corrente líquida de todas as fontes, também com o aparelho desligado, com o algoritmo ModelGauge m5 EZ, que dispensa a caracterização da célula.

| Item | Valor (ficha da Maxim) |
|---|---|
| Encapsulamento | WLP de 9 pinos, 1,5 × 1,5 mm, passo de 0,4 mm (a DigiKey lista o MAX17262REWL+T, ativo); não há versão com terminais, então a montagem é por estêncil e forno |
| Ligação | BATT no positivo da célula (depois do PCM), com 0,1 µF; SYS no nó da bateria (VBAT do nPM1300 e STO do AEM10900); o sensor de 7 mΩ fica entre os dois pinos |
| Corrente | 1,7 A contínuos, 2,4 A com 10 % de uso e 3,1 A em pulsos de 250 ms: sobra para os 400 mA de carga (600 até 2026-12-10) e os picos de descarga |
| Consumo | 5,2 µA em hibernação (12 µA no máximo), 16 µA ativo, 0,5 µA desligado |
| Medição de tensão | erro de ±7,5 mV a 25 °C (±20 mV de −40 a 85 °C) |
| Temperatura | TH no BATT, usando o sensor interno de ±1 °C: os dois NTC da célula já estão ocupados; o CI fica junto do conector da bateria. A configuração de fábrica (0x2210) liga o ETHRM, e o firmware grava ETHRM = 0 com TSel = 0 |
| Outros pinos | REG (1,8 V interno) com 0,47 µF, sem carga externa; ALRT ao GND, como a ficha pede quando o alerta não é usado (até 2026-10-19, dreno aberto com pull-up) |
| I2C | 0x36; binding `maxim,max17262`, que pede capacidade, tensões de projeto, de carga e de vazio, e a corrente de carga |

### Convivência das duas cargas

1. **USB presente bloqueia o solar no hardware.** O pino DIS_STO_CH do AEM10900 recebe o VBUSOUT do nPM1300 por um divisor de 100 kΩ e 1 MΩ: cerca de 4,5 V com 5 V no VBUS, abaixo dos 5,5 V do máximo absoluto do pino. O VBUSOUT só existe com VBUS válido e já desliga acima de 5,5 V. O AEM10900 lê o pino a cada 1 s, e o pino vale mesmo com a configuração por I2C. Assim o nPM1300 nunca carrega junto com outro carregador, e a detecção de fim de carga funciona como a Nordic especifica. O MCU deixa de gastar um pino nisso.
2. **Sem USB, só o AEM10900 carrega**, até 3,90 V pelos pinos (STO_CFG = H, L, H, o perfil "Li-ion long life"). Parada ao sol, a célula fica longe dos 4,2 V, que envelhecem a LiPo no calor. Com o aparelho ligado e a célula fria, o firmware pode subir o limiar para cerca de 4,05 V por I2C.
3. **Dois NTC na célula:** o do pack no nPM1300, com JEITA de 0, 10, 45 e 60 °C, e um segundo no AEM10900, com corte em 0 e 45 °C.
4. **Proteção do pack (PCM) obrigatória:** o nPM1300 não tem proteção contra descarga profunda ("An undervoltage lockout circuit is not included on the device and must be set up on the battery pack").

```mermaid
stateDiagram-v2
    [*] --> Solar
    Solar --> USB: VBUS válido
    USB --> Solar: VBUS some
    note right of Solar
        só o AEM10900 carrega
        até 3,90 V pelos pinos
        corte fora de 0 a 45 °C
    end note
    note right of USB
        DIS_STO_CH alto pelo VBUSOUT
        só o nPM1300 carrega, até 4,20 V
        JEITA pelo NTC do pack
    end note
```

### Bloco escolhido

```mermaid
flowchart LR
    USBC["USB-C<br/>VBUS, CC1, CC2"] --> PROT["TVS no VBUS<br/>ESD no CC e no D+ e D−"]
    PROT --> NPM["nPM1300 QFN32<br/>carregador linear de 32 a 800 mA<br/>BUCK2 3,0 V, BUCK1 1,8 V"]
    NPM -->|"VBUSOUT"| DIV["divisor<br/>100 kΩ e 1 MΩ"]
    DIV -->|"DIS_STO_CH"| AEM
    PV["6 módulos de 3 células<br/>em paralelo"] --> AEM["AEM10900 QFN28<br/>MPPT a 80 %, indutor de 4,7 µH"]
    NPM ---|"VBAT"| NODE(("nó da bateria"))
    AEM ---|"STO"| NODE
    NODE --- FG["MAX17262<br/>sensor interno"]
    FG --- CELL["LiPo 1S 2000 mAh<br/>PCM e 2 NTC"]
    CELL -.-|"NTC 1"| NPM
    CELL -.-|"NTC 2"| AEM
```

### Detalhes para o esquemático

**nPM1300**

- QFN32 de 5 × 5 mm. O WLCSP é sensível à luz, segundo o datasheet, e a caixa tem janelas.
- VBUS com capacitor de 10 µF e 25 V (o CI tolera 22 V em transitório) e a proteção de [USB-C e proteção](#usb-c-e-proteção). CC1 e CC2 direto no conector: o Rd de 5,1 kΩ é interno.
- VBUSOUT com o capacitor de desacoplamento; alimenta o VBUS do BM20C e o divisor do DIS_STO_CH.
- BUCK2 em 3,0 V (RVSET2 de 150 kΩ) e BUCK1 em 1,8 V (RVSET1 de 47 kΩ), resistores de 5 % no máximo: a tabela do VSET1 vai de 1,0 a 2,7 V e não tem 3,0 V, e a do VSET2 vai de 1,8 a 3,3 V (tabelas 18 e 19); é a configuração 1 da referência da Nordic (tabela 39), e nenhum VSET pode ficar aberto. Indutores de 2,2 µH com DCR abaixo de 400 mΩ, em 0806, como na lista de referência (tabela 40): Murata DFE201610E-2R2M=P2, com 140 mΩ. A lista de referência tem ainda dois de 1,0 µF e 10 V, nove de 10 µF e 25 V, um de 2,2 µF e 16 V e um de 100 nF.
- LDSW1 como chave do armazenamento (100 mA), com entrada no 3V0; LDSW2 como LDO de 3,3 V com entrada no VSYS, para a luz do display (até 50 mA; entrada de 2,6 V ao VSYS; tabelas 23 e 24).
- NTC do pack no pino NTC; botão de ligar só no SHPHLD, que tem pull-up interno de 50 kΩ; GPIO3 como interrupção para o MCU, que recebe os eventos `NPM13XX_EVENT_SHIPHOLD_PRESS` e `RELEASE`. Segurar o botão mais de 10 s religa o sistema inteiro (reset por toque longo, ligado de fábrica e desligável pelo registrador LPRESETCONFIG).
- **LED de carga sem firmware:** o LED1 do nPM1300 sai de fábrica como indicador de carga (registrador `LEDDRV1MODESEL` = 1) e o LED0 como indicador de erro do carregador (`LEDDRV0MODESEL` = 0). Cada um afunda 5 mA; com o anodo no VSYS, o LED de carga acende com o aparelho desligado.
- **Firmware:** o limite do VBUS começa em 100 mA e volta a 100 mA a cada reconexão; depois da detecção pelo CC, o firmware sobe para 500 mA, 1,5 A ou 3 A. Carga de 400 mA desde 2026-12-10 (eram 600), limite de descarga alto (1 A).
- **Calor:** o carregador é linear e dissipa (VBUS − VBAT) × ICHG, de 0,5 a 0,7 W na fase de corrente constante a 400 mA (de 0,7 a 1,0 W a 600 mA, até 2026-12-10). A regulação térmica do CI reduz a corrente se precisar; a temperatura da célula se mede na bancada.

**AEM10900**

- QFN28 de 4 × 4 mm. O WLCSP16 só tem o R_MPP[0] e perde o T_MPP e o ZMPP.
- **Indutor de 4,7 µH:** TDK VLS252012HBX-4R7M-1 (2,5 × 2,0 × 1,2 mm, 1,4 A de saturação, 240 mΩ). No modo de alta potência, que vem ligado, a tabela 6 do datasheet dá 65,5 mA de entrada máxima com 6,8 µH e 175,5 mA com 3,3 µH, e a fórmula da seção 6.7.2 (579 / L) dá 85 mA com 6,8 µH. Os dois números não batem, e o pico estimado do arranjo é de 88 mA: com 4,7 µH, a entrada vai de 95 mA (escalando a tabela) a 123 mA (pela fórmula). O de 6,8 µH (VLS252012HBX-6R8M-1), o valor das curvas de rendimento publicadas, fica para a comparação na bancada; o datasheet pede pico de pelo menos 1 A com 3,3 µH, e menos com indutância maior. A dúvida da tabela vai para a e-peas.
- CSRC e CINT de 22 µF, 0402 e 6,3 V: a lista mínima do datasheet pede o Murata GRM158R60J226ME01, sem estoque, e a [lista de compras](19-lista-de-compras.md#passivos) usa o Samsung CL05A226MQ5N6J8. No CSTO, 22 µF de 10 V em 0603 dá cerca de 9 µF com 4 V aplicados, acima dos 5 µF efetivos que o datasheet pede com a bateria num conector.
- R_MPP[2:0] no VINT (abertos também leem alto): 80 %, a razão do silício monocristalino (1,67 V / 2,07 V = 0,81).
- T_MPP[1:0] no VINT (padrão); o tempo entre medidas do MPP se ajusta na bancada, pedalando sob árvores.
- STO_CFG[2:0] = H, L, H (STO_CFG[2] e STO_CFG[0] no VINT, STO_CFG[1] no GND): 3,90 V de carga e 3,01 V de descarga.
- KEEP_ALIVE no VINT; I2C_ADDR no I2C_VDD (endereço 0x41); I2C_VDD no 3V0; IRQ para o MCU; ST_STO num ponto de teste.
- TH_REF e TH_MON com NTC de 10 kΩ e B3380 e RDIV de 22 kΩ 1 %, os valores dos limites padrão de 0 e 45 °C. O NTC vem do pack (segundo NTC, pelo conector) ou é um TDK NTCG103JF103FT1 na face de trás da placa, sob a célula; o Murata NCP15XH103J03RC da lista do datasheet não é mais recomendado para projetos novos.
- **Layout:** nó SWDCDC curto e sem plano embaixo, indutor e capacitores junto dos pinos, nó TH_REF com pouca capacitância (seção 13 do datasheet).
- **Firmware:** esperar o IRQ subir, gravar os registradores e validar com `CTRL.UPDATE`. Os registradores partem dos valores de fábrica, não dos pinos (o VOVCH de fábrica é 4,1 V), então o firmware grava todos antes de validar, mantendo TMONEN, HPEN e KEEPALEN em 1. Com o keep-alive, a configuração por I2C continua valendo com o 3V0 desligado, até a bateria cair abaixo do limiar de descarga sem luz no painel. Por isso, antes do ship mode, o firmware volta o limiar para 3,90 V ou devolve o controle aos pinos (`CTRL.UPDATE` = 0).

## GNSS

### Requisitos

- **Precisão** em estrada, na cidade e sob árvores: os segmentos do Strava são a razão de ser do legacy.
- **Consumo:** o GNSS é o maior bloco do orçamento.
- **Partida rápida sem celular:** o equivalente do EPO do legacy.
- **Convivência com o rádio de 2,4 GHz** do nRF54LM20A, que transmite até +8 dBm na mesma placa.
- **Footprint e driver.**

### Candidatos

Rastreio contínuo a 1 Hz, GPS + Galileo + BeiDou (o padrão de cada módulo), com os números das fichas. Os do M10N vêm da ficha do MAX-M10N-10B (R05, UBXDOC-304424225-18248), que dá figura de ruído de 3 dB contra 1,5 dB do 00B, por causa do SAW na frente do LNA; os do F10S, da UBXDOC-963802114-12732 R03 (tabelas 2, 15, 16 e 17).

| | **u-blox MAX-F10S** | u-blox MAX-M10N-10B | u-blox MAX-M10S | Quectel LC76G(PA) | Quectel LC29H(AA) | Quectel LC79H(AL) |
|---|---|---|---|---|---|---|
| Bandas | **L1 + L5** | L1 | L1 | L1 | L1 + L5 | L1 + L5 |
| Sistemas | GPS, Galileo, BeiDou, QZSS, NavIC e SBAS; sem GLONASS | GPS, Galileo, BeiDou, QZSS e SBAS; sem GLONASS | GPS, Galileo, BeiDou, GLONASS, QZSS e SBAS | GPS, GLONASS, Galileo, BeiDou e QZSS | GPS, GLONASS, Galileo, BeiDou, QZSS e SBAS | GPS, GLONASS (L1), Galileo, BeiDou, QZSS e NavIC |
| Consumo em rastreio | 26 mA a 1,8 V (46,8 mW); 19 mA a 3,0 V (57 mW) | LEAP: 7,6 mA a 1,8 V (13,7 mW); potência plena: 15,2 mA (27,4 mW) | 15,2 mA a 1,8 V (27 mW) | 10 mA a 3,3 V (33 mW); modo ALP: 5,5 mA (18 mW) | 24 mA a 3,3 V (79 mW) | 33 mA a 1,8 V (59 mW) |
| Modo econômico | nenhum: a ficha do F10 não tem o grupo `CFG-PM` | LEAP, com 1,5 m de CEP | rastreio cíclico | ALP | citado sem número na ficha | não levantado |
| CEP em céu aberto | **1 m** | 1,5 m | 1,5 m | 1,5 m | 1 m | 1 m |
| Sensibilidade de rastreio | −167 dBm | −167 dBm; −159 dBm em LEAP | não levantada | −166 dBm | −165 dBm | não levantada |
| Backup de hardware | 28 µA | 34 µA | 28 µA | não levantado | 25 µA | não levantado |
| Entrada de RF | SAW, LNA e SAW | SAW, LNA e SAW | LNA e SAW (pede SAW externo) | LNA com cancelador de interferência | não levantada | LNA e SAW |
| Firmware | ROM; AssistNow Offline e Autonomous, só de L1 | flash, atualizável; AssistNow Live Orbits vitalício | ROM | EASY e EPO | não levantado | não levantado |
| Encapsulamento | **MAX, 10,1 × 9,7 × 2,5 mm** | MAX, o mesmo | MAX | L76, 10,1 × 9,7 × 2,4 mm | 16,0 × 12,2 × 2,5 mm | L76 (pinagem igual à do LC76G não confirmada) |
| Protocolo e driver | UBX; driver próprio do port (`u-blox,max-f10`) | UBX; o mesmo driver | UBX | NMEA; `quectel,lc76g` no NCS v3.3.0 | NMEA com `PQTM` próprio; driver novo | não levantado |
| Preço (DigiKey) | US$ 13,14 | US$ 14,52 | US$ 11,42 | US$ 9,72 | não levantado | US$ 14,09 |

```mermaid
xychart-beta
    title "GNSS em rastreio contínuo a 1 Hz (mW)"
    x-axis ["M10N LEAP", "M10N plena", "M10S", "LC76G", "F10S", "LC79H", "LC29H"]
    y-axis "mW" 0 --> 80
    bar [13.7, 27.4, 27, 33, 46.8, 59, 79]
```

Entre os de banda dupla — F10S, LC29H(AA) e LC79H(AL) — o F10S é o que menos consome, o menor, o único no encapsulamento que a placa já tem e o único que fala o protocolo que o firmware já implementa.

### Efeito no aparelho

Resto do aparelho no uso típico do [orçamento](13-placa-nova.md#orçamento-de-energia): 5,5 mW (MCU e rádios, display, sensores e armazenamento, PMIC), com o **JDI**, que é a tela decidida; no plano B, a Sharp com o REG710 somaria cerca de 0,2 mW. Reguladores a cerca de 90 % e 90 % dos 7,4 Wh da célula de 2000 mAh utilizáveis.

| GNSS | Aparelho, na bateria | Autonomia sem sol | Pedal de sol com os painéis do desenho (22 a 44 mW) |
|---|---|---|---|
| MAX-M10N-10B em LEAP (13,7 mW), a alternativa | cerca de 21 mW | cerca de 310 h | o painel cobre o consumo e a bateria carrega enquanto se pedala |
| MAX-M10N-10B em potência plena (27,4 mW) | cerca de 37 mW | cerca de 180 h | devolve de 36 a 72 min por hora |
| **MAX-F10S (46,8 mW), o escolhido** | cerca de 58 mW | cerca de 115 h | devolve de 23 a 46 min por hora |

### Banda dupla vale o consumo?

- **A favor:** o L5 tem código 10 vezes mais rápido e resiste melhor ao multipercurso de prédios e árvores; a u-blox fala em precisão de metro em ambiente urbano, e a ficha do F10S dá 1 m de CEP contra 1,5 m do M10.
- **Contra:**
  - O MAX-F10S gasta 3,5 vezes o M10N em LEAP e não tem modo só L1 ("Single-band operation is not supported. Both L1 and L5 signals must be enabled or disabled", seção 1.3 da ficha) nem modo econômico nenhum: a descrição de interface do F10 (UBX-23002975 R02, seção 4.8) não tem o grupo `CFG-PM`.
  - O GPS L5 ainda é pré-operacional e a ficha o deixa fora da solução por padrão; o ganho vem do Galileo E5a, do BeiDou B2a e do QZSS.
  - Numa caixa pequena, o L5 é o ponto fraco da antena: a TE L000670 tem 56 % de eficiência em L5 contra 66 % em L1, num plano de 90 × 41 mm, sem LCD nem bateria. A placa tem 55 mm de largura.
  - O AssistNow do F10S só cobre os sinais de L1, e o módulo é ROM: não tem o AssistNow Live Orbits vitalício do M10N, que é de flash.
- **No mercado:** Garmin, COROS e Wahoo têm banda dupla, mas a Garmin a oferece como modo à parte, que "roughly halves your battery" segundo o DC Rainmaker.

### Escolha: MAX-F10S

> [!NOTE]
> Esta seção foi refeita em 2026-09-20. A avaliação de 2026-09-19 escolhia o MAX-M10N-10B pela energia; o dono decidiu pela banda dupla ("aceito mudar para pegarmos um que nos atenda, consuma pouco e melhore a precisão e caiba na case e na PCB"). O M10N continua válido no mesmo footprint e é a peça do teste A/B.

O F10S é, entre os multibanda avaliados, o que menos consome (46,8 mW contra 59 do LC79H(AL) e 79 do LC29H(AA) a 3,3 V), o único no mesmo encapsulamento da placa e o único que não pede driver novo.

1. **Cabe sem mexer em nada.** Encapsulamento MAX de 10,1 × 9,7 × 2,5 mm, pino a pino com o M10N-10B na alimentação, na UART, no RESET_N, no EXTINT, no TIMEPULSE e no RF_IN. A antena TE L000670 do protótipo já é de L1 e L5, escolhida para este A/B. Layout, empilhamento e caixa não mudam.
2. **Precisão:** 1 m de CEP contra 1,5 m, sensibilidade de rastreio de −167 dBm, partida a frio em 28 s e a quente em 1 s. O código do L5 é dez vezes mais rápido que o do L1, que é o que ataca o multipercurso de prédio e de mata — o pior caso do legacy.
3. **Firmware:** o driver do port (`u-blox,max-f10`, no mesmo arquivo do M10) já falava UBX; as chaves da UART, da taxa, do modelo dinâmico e da saída de mensagens têm os mesmos IDs nas duas firmwares. Muda o grupo `CFG-SIGNAL`, que ganha L5 e NavIC, e some o `CFG-PM`.
4. **Rádio na mesma placa:** entrada com SAW, LNA e SAW, como o 10B — obrigatória com o BLE a +8 dBm do nRF54LM20A a centímetros da antena.
5. **Preço:** US$ 13,14 contra US$ 14,52 do M10N (DigiKey, 2026-09-18).

**O que custa, sem maquiagem:**

- **Energia.** O aparelho passa de cerca de 21 mW para cerca de 58 mW, e a autonomia sem sol cai de cerca de 310 h para cerca de 115 h. O painel deixa de cobrir o consumo num pedal de sol e passa a devolver de 23 a 46 min por hora ([Efeito no aparelho](#efeito-no-aparelho)).
- **Não dá para economizar desligando o L5:** a peça não faz banda única.
- **Sem modo econômico de rastreio.** O que sobra é o standby por software (`UBX-RXM-PMREQ`), que o firmware já usa entre modos, e o backup de hardware de 28 µA.
- **ROM, sem flash:** perde o AssistNow Live Orbits vitalício; ficam o AssistNow Offline e o Autonomous, e só de L1.
- **GPS L5 pré-operacional:** os satélites ainda transmitem como não saudáveis e ficam fora da solução. O ganho de hoje é Galileo E5a, BeiDou B2a e QZSS L5.

O **MAX-M10N-10B** fica como a peça do teste A/B no mesmo footprint, e como saída se a bancada mostrar que a autonomia importa mais que o metro de precisão: 13,7 mW em LEAP a 1,8 V, 1,5 m de CEP, firmware de flash com AssistNow Live Orbits vitalício. O firmware aceita os dois pelo devicetree, sem recompilar nada além do overlay.

O LC76G(PA) e o LC29H(AA) ficam de fora. O LC76G(PA) é de banda única, tem driver no NCS v3.3.0, GLONASS e EPO, mas gasta 33 mW (18 mW em ALP), tem outro footprint e não especifica imunidade ao rádio de 2,4 GHz. O LC29H(AA) é de banda dupla e 1 m de CEP, mas gasta 79 mW a 3,3 V, mede 16,0 × 12,2 mm e fala NMEA com comandos proprietários `PQTM`, ou seja, driver novo.

Não avaliado: o ST Teseo-LIV4F, da mesma classe de tamanho. A busca do dia se esgotou e o site da ST não respondeu; fica como segundo candidato se o A/B da bancada decepcionar.

### Detalhes para o esquemático

Valem para o MAX-F10S e para o MAX-M10N-10B: as duas peças têm a mesma pinagem e as mesmas faixas de tensão. Onde o número muda, os dois estão na linha.

- **Alimentação:** VCC e V_IO em **3,0 V pelo BUCK2, com o VIO_SEL aberto** (decisão do dono em 2026-09-26; opção 1 da tabela 35 do manual de integração UBXDOC-963802114-12892, V_IO de 2,7 a 3,6 V), sem tradutor de nível. A 3,0 V o F10S gasta 57 mW em rastreio contra 46,8 mW a 1,8 V (o M10N em LEAP, 16,8 contra 13,7 mW): o arranjo de 1,8 V pelo BUCK1 caiu porque o buck é de ±5 % e a tabela 35 pede ±2 % para o projeto de 1,8 V, e a alternativa com LDO de ±1 % do 3V0 custava 35 mW na bateria contra 11 mW da opção 1 ([02](../hardware_gnssbike/02-calculos.md#o-receptor-no-3v0-e-o-1v8-sem-carga)).
- **Corrente do BUCK1:** o F10S puxa 26 mA em rastreio e 34 mA na aquisição, contra 7,6 mA do M10N em LEAP, e os dois podem puxar 100 mA de pico na partida (nota das tabelas 15 e 16). O BUCK1 entrega 200 mA: cabe, mas o trilho deixa de ser desprezível no orçamento ([Efeito no aparelho](#efeito-no-aparelho)).
- **Subida do V_IO:** a ficha limita a rampa entre 25 µs/V e 35.000 µs/V (tabela 12), de 45 µs a 63 ms para 1,8 V; uma rampa fora disso pode danificar o módulo. O buck do nPM1300 parte em cerca de 1,2 ms (3,3 V com 10 µF, na ficha), perto de 360 µs/V, dentro da faixa; confirme com o osciloscópio.
- **Ripple:** a carga do BUCK1 sobe de 7,6 mA (M10N em LEAP) para 26 mA. Em modo automático o buck do nPM1300 vai do histerético, com até 50 mVpp, ao PWM, com cerca de 5 mVpp; **em que corrente ele troca não foi levantado na ficha**, e nada foi medido. O filtro LC junto do módulo (ferrite e 10 µF) continua obrigatório no esquemático, e forçar o BUCK1 em PWM segue como saída se o ripple atrapalhar o C/N0.
- **Desligar com o backup ligado:** com V_IO em 1,8 V e V_BCKP alimentado, a ficha pede desligar o V_IO 100 ms antes do VCC ou mandar `UBX-RXM-PMREQ` antes de cortar os dois. Como VCC e V_IO saem do mesmo BUCK1, o firmware manda o `UBX-RXM-PMREQ` antes de desligar o trilho ou de entrar em ship mode.
- **Backup:** V_BCKP de 1,65 a 3,6 V pelo TPS7A02; **28 µA** em backup de hardware no F10S (tabela 17, com V_BCKP em 3,3 V), contra 34 µA do M10N-10B. Em standby de software, 46 µA no V_IO a 3,3 V e 120 nA no VCC.
- **TIMEPULSE:** divide o pino com o SAFEBOOT_N por 1 kΩ interno, e o módulo entra em safeboot se o pino estiver baixo na partida. Um resistor externo para o GND venceria o pull-up do módulo (6 a 72 kΩ): não coloque nenhum, e o pino do MCU fica em entrada até o receptor subir.
- **Potência na entrada de RF:** a ficha do 10B dá máximo absoluto de 0 dBm dentro da banda e +15 dBm fora dela (tabela 12). O BLE e o ANT+ a +8 dBm, em 2,4 GHz, ficam fora da banda e não danificam a entrada nem com isolação nenhuma; o risco é o bloqueio. Meça o S21 em 2,44 GHz e o C/N0 com o rádio transmitindo no protótipo, e limite a potência de transmissão se o C/N0 cair.
- **Antena:** com o F10S, o L5 também precisa casar. A TE L000670 cobre L1 e L5 com uma alimentação só, mas tem 56 % de eficiência em L5 contra 66 % em L1 num plano de 90 × 41 mm, e a placa tem 55 mm. Meça o C/N0 por banda na caixa real.

### Firmware

- Protocolo UBX por `CFG-VALSET`, com o driver próprio do port (`zephyr_app/modules/gnss_drivers/drivers/gnss/`, compatíveis `u-blox,max-f10` e `u-blox,max-m10`); os comandos PMTK do legacy mudam de nome ([13](13-placa-nova.md#impacto-no-firmware)).
- **Sinais do F10:** o grupo `CFG-SIGNAL` ganha `GPS_L5_ENA`, `GAL_E5A_ENA`, `BDS_B2A_ENA`, `QZSS_L5_ENA` e o NavIC (descrição de interface UBX-23002975 R02, tabela 46). Toda mudança nesse grupo **reinicia o subsistema GNSS**: o driver manda todas as chaves num `UBX-CFG-VALSET` só e espera 0,5 s depois do reconhecimento, como a seção 4.9.20 pede.
- **Sem `CFG-PM` no F10:** não existe LEAP nem PSMOO. O que economiza é o standby de software (`UBX-RXM-PMREQ`) entre os modos, que o `gnss_power.c` já faz; a máquina de energia recebe `has_leap = false` e nunca pede um modo que a peça não tem ([16](16-arquitetura-firmware.md#gnss)).
- Limitações do LEAP na SPG 5.30, que valem só para o M10N (nota de versão, seção 6): o TIMEPULSE pode falhar com o LEAP ligado, a gravação do AssistNow Live Orbits na flash pode falhar (desligar o LEAP antes de enviar os dados) e o odômetro do módulo fica impreciso (o aparelho calcula a distância por conta própria). Outra limitação aumenta o consumo depois de cerca de 49 dias sem reinício; o aparelho religa o módulo a cada uso, então isso não aparece no uso normal.

## Módulo do MCU

O MCU está decidido (nRF54LM20A); a escolha aqui é como montá-lo.

> [!NOTE]
> **O esquemático e o CAD montam o MinewSemi ME54BS13** desde o primeiro
> desenho, de 2026-09-23: 16,5 × 12,0 × 2,4 mm, 80 pads e antena de PCB
> ([01](../hardware_gnssbike/01-esquematico.md#folha-2--mcu)). A
> [lista de compras](19-lista-de-compras.md#mcu-e-rádio) o segue desde
> 2026-10-19, como peça consignada na JLCPCB, com o BM20C de alternativa,
> que pede outro footprint. A escolha abaixo é a desta avaliação, de
> 2026-09-18; fechar o ME54BS13 como escolha do projeto, com a certificação
> e o cristal de 32,768 kHz ainda por confirmar, é decisão do dono
> ([hardware](../hardware_gnssbike/README.md#decisões-que-são-do-dono)).

| Opção | Dados | Veredito |
|---|---|---|
| **Fanstel BM20C** | nRF54LM20A (ou B) em 10,0 × 16,2 × 2 mm (a página e o texto da ficha dizem 14,8 mm; a tabela, o desenho e a biblioteca da Fanstel, 16,2 mm), antena em chip, cristais de 32 MHz e de 32,768 kHz integrados; a página da Fanstel cita 90 pinos LGA e 66 GPIO, e a pinagem da ficha, 64 (o cristal de 32,768 kHz ocupa P1.20 e P1.21); FCC ID X8WBM20C, ISED 4100A-BM20C e TELEC R201-260622, conforme na Europa e na Austrália e Nova Zelândia; produção prevista para 09/2026; US$ 6,50 (US$ 5,94 no lote de mil) | **escolhido** |
| Outras variantes da Fanstel | BM20M com antena de PCB (10 × 14 mm), BM20E com conector u.FL, BM20NE e BM20XE (10 × 24 mm) | o BM20E serve se a antena de 2,4 GHz precisar sair do canto da placa |
| Chip na placa, CSP98 | 66 GPIO, mas antena, casamento e certificação ficam por conta do projeto | só com volume que pague a certificação |
| Chip na placa, QFN52 | 32 GPIO, menos que os 35 a 37 da [alocação](14-hardware-placa-nova.md#alocação-de-pinos) | não cabe |
| Outros módulos com o nRF54LM20A | não confirmados na pesquisa | reavaliar antes da compra |

O BM20C tem pinos LGA, não castelados: a montagem é por estêncil e forno, como a do MAX17262. A ficha Draft 0.99 (setembro de 2026) respondeu quase tudo o que o layout precisava:

1. **USB:** D− em G6, D+ em G7 e VBUS de 4,4 a 5,5 V em H7. O aparelho mantém o CDC e o MSC do legacy.
2. **Cristal de 32,768 kHz:** integrado, mas a ficha não dá a tolerância; o ANT exige no máximo ±50 ppm. Pergunta à Fanstel e medida do LFCLK contra o 1 PPS do GNSS no protótipo.
3. **Antena e footprint:** os últimos 5,5 mm do módulo são a área da antena, fora da placa ou sem terra e sem trilhas em todas as camadas; o módulo fica na borda, nunca no meio da placa; metal externo a 30 mm para o melhor alcance; no máximo duas passagens pelo forno. A biblioteca Eagle da Fanstel tem o LGA.
4. **Variante do chip:** o `sdk-ant` e o port compilam para o nRF54LM20A; as placas de avaliação da Fanstel usam o nRF54LM20B.

## Display

> [!NOTE]
> **Desde 2026-10-18 a placa aceita as duas telas** no mesmo conector de
> sinal, um Molex 503480-1000 de contato dos dois lados: a JDI
> LPM027M128C, que continua sendo a padrão e saiu de venda, ou a Sharp
> LS027B7DH01A, nua ou como o módulo Azumo 11103-06, com os 5 V de um boost
> TPS610997 e um `JP401` de três pads que escolhe a tensão. A luz da JDI vai
> num Molex 503480-0540 e a do Azumo, num 503480-0440 no verso
> ([revisão](../hardware_gnssbike/11-revisao-do-esquematico.md#as-duas-telas-na-mesma-placa),
> [01](../hardware_gnssbike/01-esquematico.md#folha-4--display)).

> [!IMPORTANT]
> **Decidido pelo dono em 2026-09-23: o JDI LPM027M128C.** Peça única,
> 2,7", 400 × 240, MIP de 8 cores, **com luz frontal integrada**, no lugar
> do par Sharp LS027B7DH01A + filme Azumo 11103-06_A1 que a validação de
> compra tinha adotado. O motivo é montagem e consumo: **sem etapa de
> laminação**, mesma resolução (a interface não muda), 30 µW a 1 quadro/s
> contra 175 µW e cor. O preço é o da coluna de compra abaixo — **nenhum
> canal autorizado**, R$ 776 num anúncio de revendedor
> ([link](https://pt.aliexpress.com/item/1005011938384752.html)), **sem
> garantia**. A Sharp continua sendo o **plano B**, no mesmo conector.
>
> **E a ligação da luz deixou de ser pendência**, em 2026-09-23. O FPC de
> 10 vias que as duas telas compartilham realmente **não tem par para o
> LED**: a ficha do C dá **duas interfaces**, as duas com passo de 0,5 mm e
> tipo ZIF — as **10 vias de sinal** e um FPC de **5 vias só para a luz**.
> Quem publica é a Switch Science, que vendia o módulo, citando a
> `3LPM027M128C specification ver.02`; os dois PDF da JDI respondem 404.
> Restam a **ordem das cinco vias** — anodo, catodo e as que não se usam —,
> que não está em fonte nenhuma, e a **peça do conector de 5 vias**; nenhuma
> das duas trava o layout, porque posicionar não depende da ordem, só o
> roteamento depende
> ([J402](../hardware_gnssbike/06-conectores-e-pontos-de-teste.md#j402--luz-da-jdi),
> [esquemático, folha 4](../hardware_gnssbike/01-esquematico.md#folha-4--display)).

| | JDI LPM027M128C | Sharp LS027B7DH01 |
|---|---|---|
| Tela | MIP refletivo de 8 cores, 2,7", 400 × 240, área ativa de 58,8 × 35,28 mm | MIP refletivo monocromático, 2,7", 400 × 240, área ativa de 58,8 × 35,28 mm |
| Contorno | 61,8 × 40,08 × 1,39 mm (a versão C, com luz, é mais grossa: medir) | 62,8 × 42,82 × 1,625 mm na LS027B7DH01A |
| Alimentação | VDD e VDDA de 3,0 V (máximo absoluto de 3,6 V) | VDD e VDDA de 4,8 a 5,5 V |
| Entradas | VIH de 3,0 V | VIH de 2,70 a 3,00 V: aceita a lógica de 3,0 V |
| Consumo | 5 µW parado, 30 µW a 1 quadro/s, 180 µW a 10 quadros/s | 50 µW parado, 175 µW a 1 quadro/s |
| Luz | **16 mA a 2,67 V, integrada** na versão C, num FPC próprio de 5 vias; o `R_BL` de 39 Ω fecha pela ficha | não tem; o filme frontal Azumo 11103-06_A1 (0,05 mm, um LED de 10 mA) é laminado sobre a tela |
| FPC | **duas interfaces**, pela `3LPM027M128C specification ver.02`: 10 vias de sinal, passo de 0,5 mm, conector indicado Hirose FH28-10S-0.5SH(05), e **5 vias só para a luz**, também com passo de 0,5 mm e tipo ZIF — os 10 pinos de sinal não têm par de LED. Falta a **ordem das cinco vias** ([J402](../hardware_gnssbike/06-conectores-e-pontos-de-teste.md#j402--luz-da-jdi)) | 10 vias, passo de 0,5 mm, **na mesma ordem**; a ficha atual (LD-28305A, tabela 8-2-1) indica o Hirose FH28-10S-0.5SH, com contato por baixo, e três de contato duplo; a antiga indicava SMK CFP-4610-0150F ou Molex 51441-1093; a luz tem cauda própria de 4 vias, no Molex 5034800440 |
| Compra | **sem canal autorizado e sem garantia**: a JDI não lista mais MIP, a Switch Science encerrou as vendas, a DigiKey marca como obsoletos os módulos da Azumo com esse painel e a Data Modul não tem JDI. O anúncio escolhido em 2026-09-23 é de **R$ 776** | LS027B7DH01A na DigiKey, com 3.180 em estoque; a LS027B7DH01 sem A está sem estoque |
| Firmware | o `jdi,lpm013m126` do Zephyr aceita até 255 px por eixo e precisa de mudanças; o **driver próprio do port já aceita `jdi,lpm027m128c`**, em 3 bits, e a placa o declara | o port já desenha nele, em 1 bit |
| Custo na placa | R$ 776, cerca de **US$ 144** a R$ 5,40 por dólar | US$ 23,61 + US$ 66,45 = **US$ 90,06**, mais o REG710 e o conector do filme |

### A luz da tela, procurada em 2026-09-23

O dono pediu uma tela com luz por até R$ 509. A busca achou uma coisa que
muda a pergunta, e três fatos de mercado.

**Estas telas não aceitam backlight.** São MIP **refletivas**: luz atrás
do painel não ilumina nada, porque o refletor está no caminho. O que elas
usam é **luz frontal** — um guia de luz transparente laminado sobre o
vidro e aceso pela borda. É óptica especializada, e é por isso que o filme
custa o que custa: não é sobrepreço, é outra categoria de componente. A
única forma de a luz sair barata é vir integrada de fábrica, que é o que o
LPM027M128**C** tem e o **B** não.

| Achado | Detalhe |
|---|---|
| **O filme escolhido é o mais barato da família Azumo** | `11103-06_A1` a US$ 66,45 (10 un.); o `11103-03_A1` custa US$ 78,47 e o RGB `13290-03_A1`, US$ 95,18. O `12336-01_A1`, kit com a tela, US$ 197,08. Não há economia do lado da Azumo |
| **Existiu um filme feito para o JDI B** | Azumo `12380-06_T3`, "Optical Film 2.7" JDI LPM027M128B Display", **obsoleto** na DigiKey ("no longer manufactured"). Seria a saída para quem já tem o B |
| **O LPM027M128C existe no AliExpress** | quatro anúncios, de **R$ 324,63** a R$ 2.483,40. **Dois deles nomeiam B e C no mesmo título**, e o B não tem luz: comprar do anúncio errado é receber exatamente o problema. O de R$ 1.324,48 é o único que diz **WLED** com todas as letras |
| **O painel Sharp sai mais barato no AliExpress** | R$ 113,69 a R$ 270,99, contra os US$ 29,29 da DigiKey na unidade. Não resolve a luz, mas é dinheiro |

**Conclusão desta busca:** dentro de R$ 509 não havia nada melhor do que o
que a lista escolhia. A Sharp com o filme Azumo dá cerca de **R$ 486** por
placa (a R$ 5,40 por dólar — ajuste pela cotação do dia), o que cabe no
teto. O único candidato mais barato era o anúncio de R$ 324,63, e ele é
cara ou coroa justamente na característica que se está comprando.

> [!NOTE]
> **O dono decidiu por cima disso no mesmo dia**, e passando do teto: o
> **LPM027M128C** por **R$ 776**
> ([link](https://pt.aliexpress.com/item/1005011938384752.html)), num
> anúncio que não é o de R$ 324,63. A troca vale a pena por montagem e
> consumo, não por preço — **são US$ 54 a mais por placa**
> ([19 · Custo](19-lista-de-compras.md#custo)) —, e a ressalva desta seção
> continua de pé: **sem canal autorizado, sem procedência e sem garantia**,
> e com anúncios que confundem o B e o C. Peça amostra e confira qual chegou
> antes de fechar o layout.

> [!NOTE]
> **Esta varredura foi parcial.** O orçamento de busca da sessão acabou e
> só houve acesso por URL direta; a busca do AliExpress respondeu uma vez e
> depois passou a devolver produto aleatório. Não foram olhados Taobao,
> 1688, eBay, Alibaba nem revendedor de excedente, que é onde painel MIP
> costuma aparecer barato. Nenhum anúncio individual foi aberto: não se
> sabe vendedor, quantidade, avaliação, nem se a peça é nova ou recuperada.

A cor e o consumo fazem do JDI a melhor tela, e **a decisão de 2026-09-23 pagou o preço de compra para tê-la**. Nenhuma MIP colorida de 2 a 3,5" com SPI e 3,0 V está à venda por canal autorizado: as coloridas da Sharp (LS021B7DD02 e LS035Q7DD01) têm interface paralela de 6 bits e pedem 3,2 V e 5 V. A placa segue desenhada para as duas telas no mesmo conector:

- **Pinagem:** conferida nas duas fichas, a ordem dos 10 pinos é a mesma (SCLK, SI, SCS, EXTCOMIN, DISP, VDDA, VDD, EXTMODE, VSS, VSSA). **Nenhum desses dez é o LED da luz** — na Sharp ele vinha na cauda do filme e no C vem num **FPC próprio de 5 vias**, com passo de 0,5 mm, pela ficha do C encontrada em 2026-09-23; falta só a ordem dessas cinco vias ([J402](../hardware_gnssbike/06-conectores-e-pontos-de-teste.md#j402--luz-da-jdi)).
- **Alimentação:** 3,0 V do BUCK2, direto do `JP401` com o 0 Ω na posição do 3,0 V. Os 5 V da bomba de carga **não são montados**: o footprint do TI REG710, que a V3 usa para o LS027 ([02](02-hardware.md)), fica na placa vazio, e com ele o trilho de 5 V e o `DISP_PWR_EN` (P3.07), que volta a ficar livre. O EXTMODE vai ao VDD do display, qualquer que seja a tensão, e a inversão do VCOM vem do PWM no EXTCOMIN; na V3 o EXTMODE fica em GND e o VCOM se inverte pelo SPI ([02](02-hardware.md)), o que o driver precisa acompanhar. **Um JDI com 5 V queima**: o `JP401` tem uma posição só populada e o pad do meio é um só, de modo que a montagem não consegue pôr os dois trilhos no painel.
- **COM a 120 Hz:** o driver aceita até 140 Hz no JDI e só 20 Hz na Sharp, e a interface pede 120 Hz com a luz acesa. Com o JDI declarado, o pedido passa; com a Sharp, ele era recusado e o COM ficava em 1 Hz ([10](10-status-do-port.md)).
- **Conector:** o Hirose FH28-10S-0.5SH(05), com contato por baixo, aparece nas duas fichas; se a FPC for dobrada na montagem, um de contato duplo (Hirose FH34SRJ-10S-0.5SH(50)) serve à Sharp, e a amostra do JDI confirma.
- **Caixa:** a janela e o apoio seguem o contorno maior, o do Sharp.
- **Compra do JDI:** só amostras de revendedores, sem garantia — e é o que a decisão do dono aceitou ([19](19-lista-de-compras.md#antes-de-fechar-o-pedido)).

O TFT transflectivo (ST7789, com driver no Zephyr) redesenha a tela o tempo todo e gasta cerca de 20 mW sem a luz: somaria um terço ao consumo do aparelho com o F10S, e o dobraria com o M10N em LEAP. Por isso fica fora.

## Antena GNSS

> [!NOTE]
> A TE L000670 saiu do CAD em 2026-09-24: estoque zero na LCSC e área livre
> de 40,5 × 14,5 mm, mais larga que a placa. A antena de hoje é a Unictron
> H2UJ4U1H2Q0100, de chip, com 5,0 × 3,0 × 0,5 mm, soldada na borda de
> cima, com o u.FL `J302` para uma antena externa e o `JP301` escolhendo
> uma das duas ([01](../hardware_gnssbike/01-esquematico.md#folha-3--gnss)).

- **Protótipo:** TE L000670, antena de chip de 14 × 10,75 × 1 mm na borda de cima, com L1 e L5 numa alimentação só (66 % e 56 % de eficiência num plano de 90 × 41 mm). Serve ao M10N e ao F10S e mantém o teste A/B possível.
- **Uma antena só de L1** renderia um pouco mais com o M10N, mas não serve ao F10S, que é a peça escolhida e não faz banda única. Fora de cogitação.
- **Rede em π** junto da alimentação, com sintonia por VNA dentro da caixa final; área livre em todas as camadas e nada metálico perto, como em [14](14-hardware-placa-nova.md#regras-de-layout).
- **Segunda versão:** elementos de L1 e L5 na parede da caixa, com contatos de mola, como fazem Garmin, COROS e Wahoo ([13](13-placa-nova.md#antena-gnss-dentro-da-caixa)).

## Sensores

O que o legacy usa, conferido no código: o acelerômetro do FXOS8700 dá a inclinação (`legacy/source/model/Attitude.cpp:173`), a rugosidade da estrada (`legacy/source/model/Attitude.cpp:264`) e o despertar por movimento (`legacy/source/sensors/fxos.cpp:449-519`); o magnetômetro dá o rumo da tela de percurso (`legacy/source/vue/VueCRS.cpp:271-305`), com calibração pelo menu (`legacy/source/vue/Menuable.cpp:241`); o VEML6075 dá o nível de luz (`legacy/source/Model.cpp:92-93`); o BME280 é lido a cada 100 ms (`legacy/source/parameters.h:54`). A umidade do BME280 não é usada fora do driver. A NXP lista o FXOS8700 como "No Longer Manufactured".

| Função | Escolha | Por quê | Plano B |
|---|---|---|---|
| Barômetro | Bosch BMP585 (LGA de tampa metálica, 3,25 × 3,25 × 1,96 mm) | a ficha declara robustez a meios: nenhum efeito depois de armazenamento a 15 bar e nenhuma falha com produtos químicos domésticos (água sanitária, vinagre, acetona, repelente); ruído abaixo de 0,1 Pa RMS; ±0,5 Pa/K; 1,3 µA a 1 Hz. Driver `bosch,bmp581`, que aceita o chip ID 0x51 (não testado com o BMP585) | ST LPS28DFW (10 ATM, driver próprio, mais caro e mais ruidoso, segundo a pesquisa de [13](13-placa-nova.md#sensores)) |
| Umidade | nenhuma | o legacy não usa | — |
| IMU | Bosch BMI270 (LGA-14 de 2,5 × 3,0 mm) | acelerômetro e giroscópio, despertar por movimento (gatilho `SENSOR_TRIG_MOTION` do driver `bosch,bmi270`), 54 mil em estoque; o footprint aceita o ST LSM6DSV16X, sem estoque, que traz a fusão interna (vetor de gravidade) | ST LSM6DSV16X no mesmo footprint, quando voltar |
| Magnetômetro | Memsic MMC5633NJL (WLP de 0,85 × 0,85 mm) | driver `memsic,mmc56x3`, cujo ID (0x10 no registrador 0x39) e mapa de registradores conferem com a ficha; montagem por estêncil e forno, como o MAX17262; o LIS2MDL está sem estoque | Memsic MMC5603NJ (WLP de 0,8 × 0,8 mm, 759 em estoque) |
| Luz ambiente | TI OPT3001 (USON de 2 × 2 mm) | resposta do olho humano, 1,8 µA, driver `ti,opt3001`; faz o papel do VEML6075 do legacy | Vishay VEML7700 |

- **O IMU pesa quando o GNSS é econômico.** Com acelerômetro e giroscópio ligados, o BMI270 consome 685 µA (970 µA em alto desempenho), cerca de 2 mW a 3,0 V: cerca de 3 % do aparelho com o F10S, mas 10 % com o M10N em LEAP. O acelerômetro sozinho em baixo consumo gasta 10 µA a 25 Hz. O firmware liga o giroscópio só quando precisa (tela de percurso, inclinação sob aceleração).
- **Sem fusão interna:** a inclinação sai do acelerômetro, como no legacy, com o filtro no firmware; o LSM6DSV16X no mesmo footprint devolveria o vetor de gravidade pronto.
- **Estoque:** o LSM6DSV16X e o LIS2MDL, e todas as IMUs da ST, estavam sem estoque na DigiKey em 2026-09-18; a [lista de compras](19-lista-de-compras.md#sensores) trocou os dois.
- **Posição:** barômetro atrás de um respiro com membrana e fora da sombra da bateria; magnetômetro longe do buzzer, dos indutores e das trilhas de corrente da carga.

## Armazenamento

O legacy grava segmentos, percursos, logs e EPO em FatFs sobre SD (V3) ou flash NOR (V1 e V2), e expõe o sistema de arquivos pelo USB em modo MSC (`$DWN,16`); ver [09](09-armazenamento-usb.md). O cartão não precisa sair do aparelho para o usuário chegar aos arquivos.

| Opção | Dados (fichas e páginas dos fabricantes) | A favor | Contra |
|---|---|---|---|
| microSD, Hirose DM3AT-SF-PEJM5 | push-push, 1,68 mm de altura, chave de detecção, 10 mil ciclos | cartão de qualquer tamanho; sai para ler no PC durante o desenvolvimento | pede tampa e vedação na caixa; contato de mola sob vibração |
| microSD, Hirose DM3CS-SF | tampa metálica com dobradiça, push-pull, 1,83 mm, chave de detecção, 5 mil ciclos | o cartão não salta com impacto | mais alto; a tampa pede espaço |
| **SD NAND soldado, XTX XTSDG08GWSIGA** (há de 1, 2 e 4 Gbit) | SLC de 8 Gbit (1 Gbyte), 2,7 a 3,6 V, WSON8 de 8 × 6 mm; SD 2.0 com modo SPI de 1 bit, 50 MHz; 100 mil ciclos de gravação; −40 a 85 °C; 130 µA parado (até 2,5 mA) e 32 mA lendo ou gravando (até 75 mA) | o mesmo protocolo do cartão, então o mesmo `zephyr,sdhc-spi-slot` e o mesmo FatFs; sem fenda na caixa e sem contato de mola; SLC aguenta muito mais gravações que um cartão comum | sem estoque na DigiKey; o consumo parado pede a chave LDSW1, que a placa já tem |
| SD NAND da CS (Longsys) | CSNP4GCR01-BPW (4 Gbit, SLC, LGA-8 de 6 × 8 mm), compatível com SPI e SD segundo o distribuidor | — | tensão não confirmada; ficha só sob pedido |
| Flash NOR soldada (W25Q256JV ou W25Q512JV) | 32 a 64 Mbytes | o legacy já roda FatFs em NOR | pouca capacidade; outro driver (`jedec,spi-nor`) |

Escolha:

- **Decisão do dono em 2026-09-20:** sai o SD NAND, entra **flash NOR SPI soldada**. O SD NAND de 1 Gbyte custa mais que todo o armazenamento do aparelho vale, e o aparelho não precisa de 1 Gbyte.

#### Quanto o aparelho guarda, medido

| O que | Tamanho | De onde vem o número |
|---|---|---|
| 138 segmentos reais | **0,44 MB** (maior: 52 KB) | os arquivos de `tools/TDD/DB`, medidos |
| 2 percursos reais | 0,05 MB | idem |
| Log de um pedal de 10 h | **1,9 MB** | `sd_logger` grava uma linha de ~120 B a cada 15 m; a 25 km/h dá 56 B/s |

Ou seja, **8 MB dão os segmentos, os percursos e cerca de 35 pedais de 10 h**; 16 MB, o dobro. A estimativa anterior de 7 MB só de segmentos estava errada por 16 vezes.

#### As duas candidatas, pelas fichas

| | **Macronix MX25R6435F** (rev. 1.6, 2022-08-08) | **Winbond W25Q128JV** (rev. I, 2021-08-23) |
|---|---|---|
| Capacidade | 64 Mbit = **8 MB** | 128 Mbit = **16 MB** |
| VCC | **1,65 a 3,6 V** | 2,7 a 3,6 V (3,0 a 3,6 V acima de 104 MHz) |
| Parado (standby) | 5 µA típico, 24 µA máx. | 10 µA típico, 60 µA máx. |
| **Deep power-down** | **0,007 µA típico, 0,35 µA máx.** | 1 µA típico, 20 µA máx. |
| Leitura | 2,2 mA a 33 MHz | 8 mA a 50 MHz |
| Gravar página | 3,5 mA típico, 6 máx. | 20 mA típico, 25 máx. |
| Apagar setor de 4 KB | 3,1 mA, 58 ms típico (240 ms máx.) | 20 mA, 45 ms típico (400 ms máx.) |
| **Energia por setor apagado** | **0,18 mA·s** | 0,90 mA·s (5 vezes mais) |
| Parado um ano | 0,06 mAh típico, 3,1 mAh no pior caso | 8,8 mAh típico, 175 mAh no pior caso |
| Ciclos e organização | 100 mil ciclos, setor de 4 KB, blocos de 32 e 64 KB | 100 mil ciclos, setor de 4 KB, blocos de 32 e 64 KB |
| Temperatura | industrial −40 a 85 °C | industrial −40 a 85 °C (há versão até 105 °C) |
| Encapsulamento | 8-SOP 200 mil, **8-WSON**, 8-USON 4 × 4 e 4 × 3, WLCSP | 8-SOP 208 mil, **8-WSON 6 × 5 e 8 × 6**, SOIC-16, TFBGA, WLCSP |
| Endereço | 3 bytes | 3 bytes |
| Firmware | `jedec,spi-nor` **com suporte próprio**: `mxicy,mx25r-power-mode` (modo de baixo consumo) e a saída do deep power-down por pulsos de CS | `jedec,spi-nor` comum |

- **Escolhida: Macronix MX25R6435F, 8 MB.** Os 8 MB cobrem o uso medido com folga; gasta **cinco vezes menos energia por setor apagado** e fica em nanoampères desligada, o que importa num aparelho a bateria; aceita de 1,65 a 3,6 V, então serve ao trilho de 3,0 V da placa e sobreviveria a um trilho menor; e é **a mesma peça que o nRF54LM20 DK traz**, de modo que o que se depura na bancada é o que vai na placa. O Zephyr ainda tem tratamento específico para ela.
- **Alternativa pino a pino: Winbond W25Q128JV, 16 MB**, no mesmo SOIC-8 ou WSON-8. Se um dia o log passar a gravar por segundo, ou se a peça da Macronix sumir, a placa aceita as duas sem mudar nada além do `jedec-id` no devicetree. O preço é a favor dela; o consumo, contra.
- **A confirmar antes da compra:** preço e estoque das duas no canal escolhido (não deu para conferir hoje: o orçamento de buscas da sessão acabou) e o pico de corrente do apagamento contra os 100 mA da chave LDSW1 — as duas ficam bem abaixo disso.
- **Protótipo:** a flash soldada e o soquete microSD no mesmo `spi00`, com chip select separado; o cartão serve ao desenvolvimento e sai no produto.
- **Firmware:** a pilha muda de SD para flash: FatFs sobre um `zephyr,flash-disk` na partição da NOR, com o mesmo ponto de montagem `/SD:` e o mesmo disco indo ao PC pelo USB. Compila e roda com o MX25R6435F do DK ([09](09-armazenamento-usb.md)). Uma peça acima de 16 MB precisaria de endereço de 4 bytes, que o driver resolve pelo SFDP (`CONFIG_SPI_NOR_SFDP_RUNTIME`, já ligado) — nenhuma das duas escolhidas precisa.

## USB-C e proteção

> [!NOTE]
> No CAD, o receptáculo é o HRO TYPE-C-31-M-12 desde 2026-09-24, e o TVS
> do VBUS é o Nexperia PESD24VS1UL desde 2026-10-18. Entre as duas datas o
> lugar dele foi do TI TPD1E05U06, de 5,5 V de trabalho, o mesmo tipo de
> peça que a tabela abaixo manda não usar no VBUS; a revisão do esquemático
> o achou (G5) e o dono escolheu voltar a um TVS de 24 V
> ([07](../hardware_gnssbike/07-sequencias-e-protecao.md#o-tvs-do-vbus)).

| Item | Escolha | Detalhe |
|---|---|---|
| Conector | receptáculo USB-C IPX8: Molex 2036150003 (16 pinos, IPX8, SMT em ângulo reto; o desenho confirma o anel de vedação de silicone e recomenda placa de 0,8 mm) ou Amphenol 12402484E512A (USB 2.0, montagem sobre a placa, SMT, 5 A e 20 V; o desenho não abriu) | na série da Amphenol, silicone líquido colado à carcaça veda o corpo e um anel veda contra a parede da caixa: o aparelho dispensa a tampa de borracha. O GCT USB4105-GF-A da especificação anterior não tem grau de proteção (3,31 mm de altura, 20 mil ciclos) e pediria tampa. Altura e furo na parede saem do desenho de cada fabricante |
| VBUS | TI ESD761 (X1SON de 1,0 × 0,6 mm; o ESD751, da mesma família em SOD-523, está sem estoque até 27/11/2026) | TVS feito para o VBUS de USB PD: não conduz até ±24 V, então sobrevive a um carregador defeituoso de 9 a 20 V, que o nPM1300 aguenta (22 V) e isola pela proteção de sobretensão; 1,1 pF. O TVS fica junto do conector e corta o pico rápido de uma descarga; o capacitor de 10 µF e 25 V junto do nPM1300 absorve a carga |
| Alternativa no VBUS | TI TVS2200 (WSON-6 de 2 × 2 mm) | 22 V de standoff e grampo de 28 V a 40 A: aguenta surto, mas é maior, tem 105 pF e um limite de velocidade de subida (2,5 V/µs a 27 °C) que pede conferência no hot plug |
| Não usar no VBUS | TI TPD1E10B06 | standoff de 5,5 V (ruptura a partir de 6 V): conduziria com um carregador de 9 a 20 V e queimaria, jogando fora os 22 V que o nPM1300 aguenta |
| D+, D−, CC1 e CC2 | TI TPD4E05U06 (USON-10 de 2,5 × 1,0 mm) | 4 canais, 0,5 pF, ±12 kV por contato, standoff de 5,5 V. Um CC em curto com o VBUS de 5 V fica dentro do máximo de 5,5 V dos pinos CC do nPM1300; um curto com 20 V (fonte fora da norma) não é coberto. O TPD4S311 cobre até 24 V, mas é DSBGA de 1,69 × 1,69 mm e não protege o VBUS |

## Bateria

- **LiPo de 1 célula, 2000 mAh, 60 × 36 × 7 mm**, com proteção (PCM) contra sobretensão, subtensão, sobrecorrente e curto: o nPM1300 não tem UVLO de bateria.
- **Dois NTC de 10 kΩ e B3380 no pack**, um para o nPM1300 e outro para o AEM10900, num JST GH de 6 vias (VBAT e GND em dois contatos cada); ou o NTC de 3 fios do pack e um segundo NTC na face de trás da placa, sob a célula. Os limites padrão do AEM10900 (0 e 45 °C) supõem o B3380 com 22 kΩ.
- **Faixas:** carga de 0 a 45 °C e descarga de −20 a 60 °C, a conferir na ficha da célula escolhida; UN38.3 para transporte.
- **Vida longa ao sol:** o painel carrega só até 3,90 V com o aparelho desligado ([Convivência das duas cargas](#convivência-das-duas-cargas)); a carga completa, até 4,20 V, vem do USB.

## Tradutor de nível e backup do GNSS

O nRF54LM20A tem um só VDD, de 1,7 a 3,6 V, para todos os pinos (não há domínio de I/O separado). Com o MCU em 3,0 V por causa do display e o GNSS em 1,8 V, os sinais da UART passam por um tradutor.

| Item | Escolha | Detalhe |
|---|---|---|
| Tradutor | nenhum desde 2026-09-26 | o TI TXU0204 (4 canais de direção fixa, 2 em cada sentido) existia para o receptor a 1,8 V; a 3,0 V o receptor está no domínio do MCU |
| Isolação | Ioff-float | com qualquer VCC abaixo de 100 mV, as saídas ficam em alta impedância: com o BUCK1 desligado, o tradutor não alimenta o GNSS pelos pinos, o que a ficha do módulo proíbe em backup de hardware |
| Pull-downs | 5 MΩ internos em cada entrada | fracos demais para vencer os pull-ups do módulo (6 a 72 kΩ): o TIMEPULSE, que divide o pino com o SAFEBOOT_N, continua alto na partida |
| Encapsulamento | VQFN-14 de 3,0 × 2,5 mm no protótipo | há também UQFN-12 de 2,0 × 1,7 mm, X2SON-12 de 1,7 × 1,0 mm e TSSOP-14 |
| Ligação | lado A no 3V0 e lado B no 1V8 | RXD e EXTINT de A para B; TXD e TIMEPULSE de B para A. O OE pode ficar fixo no VCCA, porque o Ioff-float já isola o módulo desligado, e o MCU ganha um pino. O RESET_N não passa pelo tradutor: pino do MCU em dreno aberto, com o pull-up de 7 a 13 kΩ do próprio módulo |
| Backup | TI TPS7A02 de 1,8 V | 25 nA de consumo próprio, entrada de 1,5 a 6,0 V: liga o V_BCKP ao VBAT sem custo. O backup do módulo gasta de 28 a 34 µA (fichas, a 3,3 V), cerca de 25 mAh por mês com o aparelho desligado |

**A escolhida, desde 2026-09-26:** o GNSS inteiro em 3,0 V pelo BUCK2 (VIO_SEL aberto), sem tradutor. Custa 10 mW no receptor com o F10S (11 na bateria; 3 mW com o M10N em LEAP) e deixa o BUCK1 sem carga; em compensação, a tabela 35 não impõe ordem de desligamento entre VCC e V_IO à opção 1 (o driver manda o `UBX-RXM-PMREQ` antes de cortar mesmo assim). O que decidiu foi a tolerância do BUCK1, ±5 % contra os ±2 % que a tabela 35 pede a 1,8 V ([02](../hardware_gnssbike/02-calculos.md#o-receptor-no-3v0-e-o-1v8-sem-carga)).

## Interface

> [!NOTE]
> No CAD, desde 2026-09-24, as teclas são XunPu TS-1088R-02026 e o LED RGB
> é o TUOZHAN S4-3528RGBTA-A, que pede resistores novos; o buzzer é o Same
> Sky CPT-12123-81-SMT-TR desde 2026-10-18; e a luz da JDI tem um resistor
> de 150 Ω por catodo desde 2026-09-26
> ([05](../hardware_gnssbike/05-materiais.md#folha-6--interface)).

| Item | Escolha | Detalhe |
|---|---|---|
| Botão de ligar | chave no SHPHLD do nPM1300 | o nPM1300 acorda do ship mode pelo SHPHLD e avisa o MCU pelo GPIO3, configurado como saída de interrupção; é o arranjo da amostra `npm13xx_one_button` do NCS, que também cobre o nRF54LM20 DK |
| Os três botões | Omron B3S-1002P, IP67 pela ficha (6 × 6 × 4,3 mm); alternativa E-Switch TL3780AF240QG, IP67 e 0,6 mm de altura | as chaves comuns avaliadas (TL3340, EVP-AA, B3FS) não têm grau IP; o acabamento sai do projeto mecânico |
| LED de carga | Kingbright APT1608SURCK (0603) no LED1 do nPM1300, anodo no VSYS | acende carregando sem firmware (o LED1 sai de fábrica como indicador de carga); 5 mA de corrente constante, sem resistor |
| LED RGB | Kingbright APTF1616SEEZGKQBKC (anodo comum, 1,6 × 1,6 mm), 3 canais PWM do MCU, com um DMG1012T-7 em cada catodo e o anodo no VSYS | o verde e o azul de InGaN têm pouca folga para o resistor em 3,0 V; o WS2812B da V3 pede 5 V, e o port troca o `neopixel.c` pelos `pwm-leds` |
| Buzzer | piezo Same Sky CPT-1117-83-SMT-TR (11 × 9 mm) | dois PWM em contrafase dobram a excursão sobre o piezo |
| Luz do display | DMG1012T-7 com PWM, resistor de 39 Ω, alimentação pela LDSW2 em 3,3 V | 16 mA a 2,67 V na ficha do JDI, que é a tela decidida, e 10 mA no filme da Sharp do plano B. Com 3,0 V sobrariam só 0,33 V para o resistor; os 3,3 V da LDSW2, tirados do VSYS, dão 0,63 V. Com o JDI os 39 Ω fecham pela ficha; com o filme, o valor sai da medida da amostra. Os dois fios chegam ao painel do C por um **FPC próprio de 5 vias**, com passo de 0,5 mm, separado das 10 vias de sinal; falta a ordem dessas vias ([J402](../hardware_gnssbike/06-conectores-e-pontos-de-teste.md#j402--luz-da-jdi)) |

## Bancada antes do layout

Cada item confirma uma escolha deste documento; o que falhar volta para a avaliação.

| Teste | Montagem | O que medir | Confirma |
|---|---|---|---|
| Carga dupla | placa de avaliação do nPM1300, placa de avaliação do AEM10900 e o MAX17262 na célula escolhida, com lâmpada ou sol | carga pelo USB a 400 mA (temperatura do CI e da célula); bloqueio do solar pelo VBUSOUT; limiar de 3,90 V pelos pinos; corte térmico dos dois NTC (soprador e freezer); estado de carga do MAX17262 contra um contador de coulombs; consumo em ship mode | [Carga](#carga-usb-c-e-painel-solar) |
| Painel no modelo da caixa | os 6 módulos na caixa impressa, ao meio-dia e sob árvores | corrente de pico com 4,7 e 6,8 µH (a ficha dá 65,5 ou 85 mA com 6,8 µH); tempo do MPPT pedalando na sombra variável | indutor e T_MPP |
| GNSS | placas de avaliação do MAX-M10N-10B e do MAX-F10S, com a TE L000670 num plano do tamanho da placa | C/N0, `UBX-MON-SPAN`, partida a frio e a quente, trajeto em cidade e em mata contra uma referência, LEAP contra potência plena, consumo no PPK2 | [GNSS](#gnss) |
| Coexistência | as duas antenas nas posições do desenho | S21 entre a antena de 2,4 GHz e a do GNSS em 2,44 GHz; C/N0 com BLE e ANT+ transmitindo | limite de potência do rádio |
| Display | **amostras do JDI LPM027M128C**, a tela decidida, e a Sharp LS027B7DH01A com o filme da Azumo como plano B, no mesmo conector | **a ordem das cinco vias da luz** (anodo, catodo e as que não se usam: é o único dado que a ficha não dá), brilho e corrente dela, espessura do painel com a luz, lado do contato do FPC, e o driver em 8 cores; no plano B, a tensão direta do filme e o driver em 1 bit | [Display](#display) |
| Sensores | a primeira placa, ou placas de avaliação do BMP585 e do BMI270 | BMP585 no driver `bosch,bmp581` (chip ID 0x51); despertar por movimento do BMI270 com a configuração `base`; MMC5633NJL no `memsic,mmc56x3` | [Sensores](#sensores) |
| Consumo total | primeira placa | corrente por trilho com o PPK2, nos estados de [14](14-hardware-placa-nova.md#estados-de-energia) | o orçamento de energia |

## Referências

Conferidos para esta avaliação (seções e tabelas citadas no texto):

- Nordic, nPM1300 Product Specification v1.1 (4490_483): SYSREG, VBUSOUT e detecção pelo CC (6.1), carregador e power path (6.2), buck e indutores (6.3), valores de fábrica dos LEDs (6.5) e lista de materiais de referência (9.3).
- e-peas, AEM1090x datasheet v2.4.0: pinos (tabelas 1 e 2), máximos absolutos (3.1), características elétricas (3.4), rendimento (3.6.1), APM, alta potência e keep-alive (5.4 a 5.6), configuração por pinos e por I2C (6.1 a 6.7), registrador PWR (9.6), lista mínima (12) e layout (13).
- u-blox, MAX-M10N-00B Data sheet R05 (UBXDOC-963802114-13143): variantes (tabela 1), desempenho (tabelas 2 e 3), pinos (tabela 11), máximos absolutos (tabela 12) e correntes (tabelas 15 a 17).
- u-blox, MAX-F10S Data sheet R03 (UBXDOC-963802114-12732): L5 pré-operacional (1.1), sinais e "single-band operation is not supported" (1.3), desempenho (tabelas 2 e 3), máximos absolutos (tabela 12), E/S digital (tabela 14) e correntes (tabelas 15 a 17).
- u-blox, M10 firmware SPG 5.30 Release note (UBXDOC-304424225-20393): LEAP (3.2.2) e limitações conhecidas (6).
- Quectel, LC76G Series GNSS Specification V1.1: sensibilidade e consumo das variantes PA e PB.
- JDI, LPM027M128B Specification Ver.01 (2017-12-15), e Sharp, LS027B7DH01: pinagem, alimentação, entradas e conectores indicados. Da **`3LPM027M128C specification ver.02`**, a ficha da tela decidida, vale o que a [Switch Science](https://international.switch-science.com/catalog/5395/) publica citando-a: FPC de 10 vias de sinal **e FPC de 5 vias só para a luz**, os dois com passo de 0,5 mm e tipo ZIF, alimentação de 3,0 V, luz de 2,67 V e 16 mA, painel de 5 µW parado, 30 µW a 1 quadro/s e 180 µW a 10 quadros/s. Os dois PDF da JDI respondem 404 e o arquivo histórico está bloqueado neste ambiente, de modo que **a ordem das cinco vias da luz continua sem fonte**.
- ST, LSM6DSV16X datasheet: consumo por modo (tabela 4) e pinos (tabela 2); Bosch, BMI270 (BST-BMI270-DS000-08): consumo e pinos (tabela 22); Memsic, MMC5633NJL Rev A: mapa de registradores e I3C.
- u-blox, MAX-M10N-10B Data sheet R05 (UBXDOC-304424225-18248): máximos absolutos (tabela 12), figura de ruído e correntes (tabelas 13, 15 e 16).
- Fanstel, BM20C Product Specifications Draft 0.99: pinagem (p. 11) e montagem (p. 17); Azumo, 2.7" Front Light Panel 11103-xx; Sharp, LS027B7DH01A (LD-28305A); Molex, desenho do 2036150003.
- [19-lista-de-compras.md](19-lista-de-compras.md): a validação em duas passagens e as fontes de cada peça da lista.
- TI, TXU0204 (SCES936A): direção dos canais, Ioff-float e pull-downs de 5 MΩ.
- Maxim, MAX17262 datasheet (espelho da MikroE): pinos, máximos absolutos, correntes de alimentação e resistor de medição.
- TI: TPD1E10B06 (SLLSEB1G), TVS2200 (SLVSED5C), ESD751 e ESD761 (SLVSH10C) e TPDxE05U06 (SLVSBO7O); páginas do TPD1S514 e do TPD4S311.
- Amphenol, folheto "Waterproof USB Type C"; GCT, desenho do USB4105 (rev. B4); DigiKey, fichas dos receptáculos da Molex e da Amphenol e do MAX17262REWL+T.
- XTX, ficha do SD NAND (rev. 1.0, 2026-03-25) e a lista de produtos; páginas da Longsto (CS) e da MK sobre SD NAND.
- Macronix, ficha do **MX25R6435F** (P/N PM2138, rev. 1.6, 2022-08-08) e Winbond, ficha do **W25Q128JV** (rev. I, 2021-08-23), lidas para a tabela do armazenamento.
- Hirose, catálogo da série DM3; GCT, desenhos do MEM2067, MEM2075 e MEM2052.
- Fanstel, página do BM20C (nRF54LM20A e nRF54LM20B).
- Código do legacy citado em [Sensores](#sensores), e o NCS v3.3.0 local: amostra `nrf/samples/pmic/native/npm13xx_one_button` e binding `zephyr/dts/bindings/sensor/maxim,max17262.yaml`.
- [13-placa-nova.md](13-placa-nova.md#fontes): as fontes da pesquisa de mercado (preços, estoque, produtos comerciais, antenas, painéis).
