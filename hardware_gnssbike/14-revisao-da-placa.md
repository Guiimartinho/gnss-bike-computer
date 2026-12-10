# Revisão da placa fabricada (2026-12-09)

Esta é a segunda revisão da placa nova. Ela foi feita sobre a placa que a JLCPCB já fabricou: as placas nuas chegaram, nada foi soldado, e o dono só comprou o módulo ME54BS13 e a tela JDI LPM027M128C. A [primeira revisão](11-revisao-do-esquematico.md) perguntava se o esquemático estava certo antes da fábrica. Esta pergunta o que ainda dá para fazer com o cobre pronto: no pedido da LCSC e da DigiKey, na montagem e no firmware. Também diz o que fica para a próxima versão da placa.

**Nesta página:** [resposta curta](#resposta-curta) · [como foi feita](#como-foi-feita) · [os graves](#os-graves) · [antes do pedido](#antes-do-pedido) · [na montagem](#na-montagem) · [no firmware](#no-firmware) · [na próxima revisão](#na-próxima-revisão) · [o que está certo](#o-que-está-certo) · [a primeira revisão no cobre](#a-primeira-revisão-no-cobre) · [todos os achados](#todos-os-achados)

## Resposta curta

> [!IMPORTANT]
> **Nenhum bloqueio e sete graves.** O do magnetômetro girado já foi corrigido no firmware. Os outros seis pedem uma ação do dono antes do pedido das peças ou na montagem, e nenhum obriga a refazer a placa. Só um ainda pode virar bloqueio, o mapa de pads do ME54BS13, e um teste de continuidade com o módulo comprado resolve em um minuto ([M1](#m1--o-mapa-de-pads-do-me54bs13)).

| Pergunta | Resposta |
|---|---|
| A placa fabricada serve? | Pelo que se confere sem soldar, sim. Os arquivos que a JLCPCB recebeu são a placa revisada: os Gerbers e a furação gerados de novo do `.kicad_pcb` batem com o zip enviado. O DRC não tem erro nem ligação faltando, e a ligação pad a pad é a do esquemático. Falta provar o mapa de pads do módulo. |
| O pedido pode sair como está? | Não. O `U501` não se compra hoje na DigiKey, e faltam as contrapartes do `J102` e do `J103`. As planilhas ainda compram seis módulos solares por placa e não têm peça de reserva, e o código da LCSC do `L103` não existe mais. A lista do que mudar está em [antes do pedido](#antes-do-pedido); as reservas e as peças da Sharp são decisões do dono. |
| A montagem muda? | Muda, e o principal é: um 10 µF a mais no verso, junto do `PVDD` do nPM1300; a saída para a bateria no `J102`; parafuso ou arruela de nylon no `H2`; a marca do lado do furo do buzzer; o estêncil cortado pelas regras do módulo; e a ordem das duas faces ([na montagem](#na-montagem)). |
| E o firmware? | O magnetômetro e o AEM10900 que a placa não tem foram corrigidos em 2026-12-09 (514dc5b e ed2abb2). Sobram duas conferências de bancada, uma regra para o `JP103` e um nome por trocar ([no firmware](#no-firmware)). |

| Área | Bloqueio | Grave | Menor | Informativo |
|---|---|---|---|---|
| Energia (E) | 0 | 1 | 6 | 3 |
| MCU e GNSS (M) | 0 | 1 | 9 | 4 |
| Tela, sensores e interface (T) | 0 | 1 | 1 | 4 |
| Placa: fabricação, layout e montagem (P) | 0 | 2 | 3 | 4 |
| Compras (C) | 0 | 2 | 5 | 3 |
| **Total** | **0** | **7** | **24** | **18** |

Alguns achados aparecem em duas áreas: os módulos solares em `E7` e `C3`, e o furo `H2` em `M8` e `P4`. Nas listas abaixo, cada um aparece uma vez só.

## Como foi feita

Cinco revisores, um por área, leram o mesmo material: a lista de nós e o PDF do esquemático exportados do KiCad, o ERC, o DRC, o `.kicad_pcb` (medido pelo `pcbnew`), os Gerbers enviados à JLCPCB, as fichas dos componentes e as planilhas de compra. Cada achado traz a prova no esquemático e na fonte: a ficha e a página, a linha do gerador ou a posição no cobre. Os sete graves foram conferidos de novo na fonte antes de entrar aqui. Os menores e os informativos estão como os revisores os deram. O material da rodada fica em `.claude/reviews/2026-12-09-placa/`, fora do git, e os achados vão numerados por área na ordem de gravidade ([todos os achados](#todos-os-achados)).

```mermaid
flowchart LR
    MAT["material da rodada<br/>lista de nós, ERC, DRC,<br/>kicad_pcb, Gerbers,<br/>fichas, planilhas"]
    MAT --> EN["energia"]
    MAT --> MCU["MCU e GNSS"]
    MAT --> TSI["tela, sensores<br/>e interface"]
    MAT --> PL["placa: fabricação,<br/>layout e montagem"]
    MAT --> CO["compras"]
    EN --> ACH["49 achados<br/>0 bloqueio, 7 graves"]
    MCU --> ACH
    TSI --> ACH
    PL --> ACH
    CO --> ACH
    ACH --> VER["graves conferidos<br/>de novo na fonte"]
    VER --> DOC["este documento"]
```

O que as ferramentas do KiCad dizem, e como ler cada número:

| Verificação | Resultado | Leitura |
|---|---|---|
| ERC | 398 itens: 370 avisos de símbolo de biblioteca, 23 outros avisos e 5 erros | os 5 erros são de tipo de pino, com duas saídas de alimentação na mesma rede: o `SYS` e o `BAT` do ADP5091, o `REG_OUT` e o `REG_FB`, o `SYS` do MAX17262 no mesmo nó, e uma bandeira de alimentação no `ALRT`. As ligações são as do projeto, e nenhum revisor as apontou como defeito |
| DRC | 25 avisos, 0 erro, 0 desconectado | 23 avisos de footprint de biblioteca e 2 de serigrafia perto da borda |
| Paridade do KiCad | 224 diferenças | 199 são só de nome de rede: o caminho da folha (`/1 Energia/SRC` contra `SRC`) ou o nome automático (`Net-(U102-REG)` contra `REG_GAUGE`). Outras 15 são de atributo (pontos de teste e o `J201` fora da lista de materiais), 8 são peças fora da placa (os seis módulos solares e as duas telas) e 2 são os furos |
| Paridade pad a pad | 0 rede dividida, 0 rede juntada | compara quais pinos dividem uma rede, sem olhar o nome. Os pads que a placa tem a mais (mecânicos, janelas de pasta e os pads sem uso do módulo) não têm rede |
| Gerber × `.kicad_pcb` | iguais | os Gerbers e a furação gerados de novo batem com o zip enviado à JLCPCB (conferido pelo revisor da placa) |

## Os graves

### M1 · O mapa de pads do ME54BS13

O land do `U201` segue pad por pad o mapa *Top View* da ficha V1.0.0 (`PADS_ME54BS13` em [`cad/parts.py`](cad/parts.py)). A ficha V0.5.0 desenha o espelho exato. A foto da placa de avaliação da MinewSemi favorece a V1.0.0, com o ponto do pino 1 no canto de cima à esquerda e a antena para cima, mas a foto não prova nada. Se a V0.5.0 estivesse certa, o VDD, o GND e todo GPIO cairiam no pad errado, e esta placa não aceitaria o módulo. É o `docs-k1` da primeira revisão, que segue aberto.

**Agora, antes do pedido:** segure o módulo comprado com a blindagem para cima e a ponta da antena para longe de você, e bipe a blindagem contra os pads castelados. Pela V1.0.0, que é a desta placa, dão GND estes pads, contados de cima:

- do lado esquerdo, o 1º, o 3º e o 10º;
- do lado direito, o primeiro e o último.

O 2º do lado direito é o VDD, e o 3º é um GPIO (pino 18). A V0.5.0 prevê o mesmo com os lados trocados.

O 3º pad de cima decide. Se ele bipa do lado esquerdo, o footprint está certo. Se bipa do lado direito, o footprint está espelhado, e o pedido para. Registre o resultado no `parts.py` e aqui.

### E1 · O PVDD do nPM1300 sem capacitor junto do pino

O `C107` ficou a 4,3 mm do pino 4 (`PVDD`) em linha reta, como o G4 da primeira revisão pedia, mas o roteador o ligou pelo outro lado da rede. O pad do pino 4 só tem uma trilha de 0,15 mm até uma via em (38,95; 71,2). Dessa via, o `VSYS` desce para o verso e corre até x = 33,25 antes de voltar. Conferido de novo no cobre, com as coordenadas da placa no KiCad, em mm:

- o `C107` chega ao pino por 23,7 mm e 4 vias;
- o `C103`, por 21,8 mm;
- o próprio pino `VSYS` do nPM1300 (pino 20), por 24,8 mm;
- nenhuma camada tem plano de `VSYS`.

Com o USB ligado, o `VSYS` fica perto de 5,0 a 5,25 V, e o máximo absoluto do `PVDD` é 5,5 V (ficha do nPM1300, PS v1.1, tabela 5). A corrente pulsada da entrada dos dois bucks atravessa essa trilha antes de achar um capacitor. O pico no pino pode passar do máximo absoluto, e a ondulação nas saídas e a emissão perto da antena pioram. É estimativa: não foi testado na placa, e o pico depende de bordas que a ficha não dá.

**Nesta placa:** soldar no verso um 10 µF X5R 0603 de 25 V (o mesmo `TMK107BBJ106MA-T`, C386081, de 0,8 mm de altura).

- Um terminal vai na via do `PVDD` em (38,95; 71,2), ou na trilha de `VSYS` que sai dela pelo verso.
- O outro vai no terra do verso logo ao lado, perto de (38,6; 71,8).
- Raspe a máscara nos dois pontos.

O verso da placa fica 1,1 mm acima da célula mais grossa que o pedido admite (`CELULA_TETO` da caixa). O 0603 cabe, mas ele não está no modelo da caixa: confira com a célula comprada. Antes do primeiro USB, meça o `PVDD` nessa via com osciloscópio (ponta com mola de terra curta) e o `3V0` com carga.

**Na próxima revisão:** ligar o `PVDD` ao `VSYS` na face de cima, por trilha curta e larga, com o `C107` colado ao pino 4 e o terra dele direto nos `PVSS`, como na figura 54 da ficha. O `check_pcb.py` também deve medir o caminho de cobre até o pino, e não só a distância em linha reta.

### P2 · O plugue da bateria no J102

O cobre e as regras da caixa confirmam: este é o item 7 e a regra CC5 da [12](12-revisao-da-caixa.md#11--a-caixa-montada-em-sólidos), a única regra que a caixa de 2026-12-10 viola, e ela é da placa. Encaixado, o plugue JST SH sai 2,0 mm da boca do `J102`. Debaixo dele ficam o `R606` (100 Ω da tecla direita) e, com a carcaça SHR-06V-S-B, de 9,0 mm com as abas, também o `R114`. O plugue para cerca de 1,1 mm antes de assentar, com contato parcial na linha da bateria, que piora com a vibração da bicicleta. Forçado, ele entorta sobre um 0402, que pode trincar, e a tecla direita para.

**Nesta placa**, há duas saídas:

1. **A recomendada pela [12](12-revisao-da-caixa.md):** sem conector, os fios da célula soldados nas ilhas do `J102`, com alívio de tração: VBAT nas vias 1 e 6, GND na 2 e na 5, NTC na 3.
2. **Manter o conector**, com duas mudanças:
   - a carcaça SHR-06V-S, a mesma sem as abas (7,0 mm), que não alcança o `R114`;
   - o `R606` fora da placa, com um fio do pad 2 dele (`KEY_R_SW`, em (33,49; 104,0), fora do plugue) até a via do `KEY_R` em (41,65; 101,05), com a máscara raspada. O resistor de 100 Ω pode ir no fio.

Com só os painéis da faceta, o `R114` liga a via 2 do `J103`, que fica vazia, e pode ficar fora da montagem de qualquer jeito ([13](13-montagem-da-caixa.md#o-chicote-dos-painéis)). **Na próxima revisão:** 2,5 × 10 mm livres de peça na frente da boca do `J102`.

### P1 · O painel da direita sobre a antena do módulo

Na caixa, o módulo KXOB25 da direita da faceta fica sobre a ponta da antena do ME54BS13, e o fio `−` dele passa por ali ([13](13-montagem-da-caixa.md#o-chicote-dos-painéis)). A ficha do módulo (V1.0.0, p. 12) pede a antena sem cobre, sem componente e sem metal por cima, e 3 a 5 mm sem sinal em volta. Na caixa que o revisor mediu, o painel ficava cerca de 2 mm acima da antena. Silício com contatos metalizados tão perto pode desafinar a antena de 2,4 GHz e bloquear o lado de cima, e o alcance do BLE e do ANT+ cai numa medida que ninguém fez. A culpa não é da placa, e sim da caixa, que ainda não foi impressa.

**Antes de fechar a caixa:** com a placa montada e anunciando, registre o RSSI num telefone ou no DK a 3 m, em quatro orientações, com e sem um KXOB25 preso com fita 2 mm acima da ponta da antena. O módulo da direita só entra se a perda for aceitável. Se não for, a caixa fica com um painel só, ou a faceta muda: nada condutor a menos de 5 mm da ponta da antena, o que, pela conta do revisor, quer dizer nada em x ≥ 49,3 entre y 96,5 e 118,5 da placa. **Na caixa:** pôr os módulos e o chicote na regra da antena do dry run.

### T1 · O magnetômetro girado 90°

No cobre, o `U503` (BMI270) e o `U504` (MMC5603NJ) estão na face de cima, a 0°, com o pino 1 em cima à esquerda. Pelas vistas de cima das fichas, o eixo X do magnetômetro é o eixo Y do acelerômetro, girado 90° em torno de Z. O firmware passava os eixos crus do magnetômetro ao rumo compensado. A bússola da tela de percurso apontaria 90° errado, e a compensação de inclinação usaria os eixos errados.

**Corrigido em 2026-12-09** (514dc5b):

- o devicetree da placa diz como o magnetômetro está montado (`mag-axes` e `mag-flip` no nó `zephyr,user`);
- o `tilt_axes_map()` leva as leituras ao referencial do corpo;
- um teste de host cobre o mapa.

Falta a bancada, não testado na placa: com a unidade nivelada e apontada para o norte magnético, o rumo deve ler perto de 0°; para o leste, perto de 90°.

### C1 · O U501 sem estoque na DigiKey

A planilha da DigiKey compra o `U501` (MX25R6435FM2IL0, 1092-1200-ND), porque o `mpn.DIGIKEY` força essa loja ([`cad/mpn.py`](cad/mpn.py), linha 131). Em 2026-12-09, pela leitura do revisor, a DigiKey dava estoque 0, sem aceitar encomenda. Toda variante SOP-8 de 208 mil também estava zerada, e o WLCSP, que tinha estoque, não assenta no land SOIC-8. Sem o `U501` a placa não grava percursos, mas nada se estraga, e a peça pode entrar depois.

**Antes do pedido:** comprar o `U501` na LCSC (C2802844, o mesmo MX25R6435FM2IL0; confira o estoque no dia). Tire a peça do `mpn.DIGIKEY` e rode o `lcsc_digikey.py` de novo. Se a LCSC também estiver sem estoque, sirva um SOP-8 de 208 mil pino a pino da lista da [19](../docs/19-lista-de-compras.md) (Renesas AT25SF641B-SPB-T ou GigaDevice GD25WQ64ESIGR), com a mudança de devicetree que ela descreve. O estoque desses dois não foi conferido.

### C2 · As contrapartes do J102 e do J103

Nenhuma planilha traz a carcaça e os contatos do `J102` (JST SH) nem os do `J103` (JST ZH). O `lcsc_digikey.py` só acrescenta à lista de materiais as linhas do `mpn.FORA_DA_PLACA`, e ela só tem os módulos solares e as telas ([`cad/mpn.py`](cad/mpn.py), linha 158). Sem essas peças, a célula e os painéis não se ligam à placa. O contato do SH (SSH-003T-P0.2-H) só aceita fio de AWG 32 a 28, com isolação de 0,4 a 0,8 mm, e pede o alicate da JST. O fio de uma célula comum costuma ser mais grosso; isso não foi conferido, porque o pack ainda não foi comprado.

**Antes do pedido**, por placa, mais o jogo de uma placa de reserva (códigos da DigiKey lidos pelo revisor em 2026-12-09):

| Para | Peça | DigiKey | Nota |
|---|---|---|---|
| `J103` (painéis) | carcaça ZHR-4 | | o [13](13-montagem-da-caixa.md#o-chicote-dos-painéis) usa as vias 1 e 4 |
| `J103` | 2 cabos ASZHSZH28K152 (152 mm, AWG 28, crimpados nas duas pontas) | 455-3079-ND | cortados ao meio, dão 4 rabichos para emendar ao chicote |
| `J102` (bateria), só se ficar o conector | carcaça SHR-06V-S, sem as abas ([P2](#p2--o-plugue-da-bateria-no-j102)) | | |
| `J102`, idem | 3 cabos ASSHSSH28K152 (152 mm, AWG 28) | 455-3076-ND | 6 rabichos para as 5 vias, emendados aos fios da célula com termorretrátil |

Quem tiver o alicate da JST pode trocar os cabos pelos contatos soltos (SSH-003T-P0.2-H e SZH-002T-P0.5).

## Antes do pedido

A ordem é esta: primeiro o que pode parar o pedido, depois o que muda as planilhas, e por fim o que o dono decide.

```mermaid
flowchart TD
    K1["M1: bipar o módulo comprado"] --> OK{"o 3º pad de cima<br/>dá GND do lado esquerdo?"}
    OK -- não --> PARA["footprint espelhado:<br/>o pedido para"]
    OK -- sim --> TELA["T5: a JDI deitada na placa nua,<br/>fitas dobradas"]
    TELA --> LISTAS["planilhas: U501, contrapartes,<br/>módulos solares, L103"]
    LISTAS --> DONO["decisões do dono:<br/>reservas, peças da Sharp,<br/>quantas placas"]
    DONO --> EXTRA["fora das planilhas: cabo de gravação,<br/>parafusos, estêncil, NTC, kit de RF"]
    EXTRA --> PEDE["pedido da LCSC e da DigiKey"]
```

- [ ] **O mapa de pads do módulo** ([M1](#m1--o-mapa-de-pads-do-me54bs13)).
- [ ] **A tela na placa nua** (`T5`): deite a JDI na placa nua, na posição da caixa, e dobre as duas fitas para trás do painel. Confira três coisas:
  - os contatos passam a boca dos conectores (x = 26,27) pelos 2 mm que o conector pede, sem puxar a dobra;
  - o SCLK (via 1 da fita) fica do lado de y maior do `J401`;
  - o anodo da luz (via 5) fica no pad 1 do `J402`.

  Se uma fita não alcança, achar isso agora não custa nada.
- [ ] **O `U501` na LCSC** ([C1](#c1--o-u501-sem-estoque-na-digikey)).
- [ ] **As contrapartes do `J102` e do `J103`** ([C2](#c2--as-contrapartes-do-j102-e-do-j103)).
- [ ] **Dois módulos solares por placa, não seis** (`C3`, `E7`): com cinco placas, são 10 (ou 11, com um de reserva) em vez de 30, cerca de US$ 50 a menos. O degrau de 10 da DigiKey deixa 10 peças mais baratas que 9 avulsas. O `FORA_DA_PLACA` ainda conta 6 por placa ([`cad/mpn.py`](cad/mpn.py), linha 159), e o `PV103` a `PV106` seguem no esquemático.
- [ ] **O `L103`** (`C4`): o código da LCSC (C98385) não existe mais. A linha já vai à DigiKey, mas o Sunlord SPH252012H220MT (3442-SPH252012H220MTCT-ND) tem pouco estoque. A alternativa verificada para a mesma ilha é o Murata LQH2HPZ220MJRL (490-LQH2HPZ220MJRLCT-ND).
- [ ] **Reservas** (`C5`): as planilhas não compram reserva de CI nem de discreto pequeno, ao contrário do que a [19](../docs/19-lista-de-compras.md) promete, e a placa vai ser montada à mão. A proposta do revisor é esta:
  - 1 de reserva por linha de CI, diodo, LED e conector;
  - 2 onde a peça custa menos de US$ 1;
  - 1 por conector de fita (`J401`, `J402`).

  Nos caros (`U301`, `U102`, `U502`, `U503`), o dono decide.
- [ ] **As peças da Sharp** (`C7`): a 19 ainda manda montar as peças da Sharp em toda placa e traz instruções de pedido vencidas. Para a JDI, siga as planilhas e não compre essas peças. Se o dono quiser a placa pronta para a Sharp, some `U402`, `L401`, `C405` a `C407`, `J403`, `R410`, `JP402` e `JP403`.
- [ ] **Preço** (`C8`): o `U301`, o `U102` e o `LS601` saem mais baratos na DigiKey. A partir de 8 peças, 10 do `U102` e do nPM1300 custam menos que 8 ou 9. O `U103` e o `U104` têm estoque curto na LCSC, com a DigiKey de reserva.
- [ ] **O que nenhuma planilha traz** (`C9`):
  - o cabo de gravação TC2030-CTX-NL (Tag-Connect), ou o conector do `J202`;
  - os parafusos M2 da caixa;
  - o estêncil das duas faces (JLCPCB);
  - um NTC de fio, se o pack tiver só dois fios. Prefira um pack de três fios, com o NTC no negativo; o NTC de fio da Murata está obsoleto, e o substituto fica por escolher.
- [ ] **O kit de sintonia do GNSS** (`M5`): o `C301` na classe de ±0,05 pF da mesma série, se a LCSC ou a DigiKey tiver (não conferido), e alguns C0G 0402 de RF entre 0,5 e 8,2 pF para a bancada. Os 0402 cabem nas ilhas `R_0402` do `C305` e do `C306`.
- [ ] **A antena externa do GNSS** (`P9`): se for comprar uma para o u.FL, ela tem de ser passiva. O `VCC_RF` não chega ao conector, e não há polarização.
- [ ] **O pedido da JLCPCB** (`P6`): os arquivos não registram se o pedido levou POFV, ENIG e impedância controlada. Confira na página do pedido e guarde uma cópia junto dos arquivos de fabricação.

## Na montagem

A ordem vale para a montagem à mão, com estêncil e placa quente ou forno. O estêncil da face de cima serve para os dois módulos, os 0402, o WLP de 0,4 mm e o u.FL. Por isso a espessura é 0,12 mm, o meio-termo entre esses limites.

```mermaid
flowchart TD
    NUA["placa nua: POFV com lupa,<br/>marca do furo do buzzer"] --> EST["estêncil de 0,12 mm na face de cima,<br/>janelas do módulo pelas regras da MinewSemi,<br/>pads não montados fitados"]
    EST --> TOPO["face de cima numa passada só,<br/>SAC305 com pico de 245 °C,<br/>os dois módulos juntos"]
    TOPO --> VERSO["as seis peças do verso a ferro,<br/>sem ar quente no U201 e no U301"]
    VERSO --> EXTRA["10 µF no PVDD<br/>e a saída do J102"]
    EXTRA --> LAVA["lavar a área do ADP5091,<br/>secar, medir o TERM"]
    LAVA --> MEDE["antes de ligar:<br/>3V0, 3V0_SENS e DISP_VDD ao GND"]
    MEDE --> LIGA["primeira energização: PVDD,<br/>ondulação do 3V0 e do 3V3BL,<br/>temperatura do U101"]
    LIGA --> SWD["gravação pelo TC2030:<br/>máscara conferida, pinos-guia assentados"]
    SWD --> RF["bancada de rádio e sintonia<br/>da antena do GNSS na caixa"]
```

| Quando | O que fazer | Achado |
|---|---|---|
| Placa nua | Confira com lupa que as vias nas ilhas vieram cheias e tampadas (POFV): a ilha é plana e dourada, sem furo. Olhe os pads 2, 3, 5, 6 e 9 do `U301`, o `U201`, o `J302` e o pad central do `U101`. Se aparecer furo, estanhe o pad antes, para tampar e nivelar | `M12`, `P3` |
| Placa nua | O `LS601` entra dos dois jeitos: marque com caneta o lado do furo de som. O revisor sugere +y, para a ponta do USB-C e longe da célula. Os furos de som da caixa ficam no fundo, sob o buzzer | `P5` |
| Estêncil | Use 0,12 mm na face de cima e um estêncil próprio para o verso. Nas janelas do `U201`, siga as regras da MinewSemi: castelados de 1,0 a 1,3 mm além da borda do módulo e LGA de 0,6 mm. Fite as janelas dos pads não montados ([C6](#todos-os-achados)). No `U102` (MAX17262, WLP de 0,4 mm), só fluxo, com a janela dele fitada: as esferas já trazem a solda. O `U504` pode ir do mesmo jeito | `M3`, `P3`, `E8`, `T6` |
| Face de cima | Tudo numa passada só, em placa quente ou forno, com SAC305 e pico de 245 °C, os dois módulos juntos. Posicione primeiro os CIs de passo fino. O MAX-F10S é MSL 4: abra o saco na hora ou asse pela J-STD-033 | `M13`, `P3` |
| Verso | As seis peças do verso vão a ferro. Quatro ficam sob juntas da face de cima (o `LS601` sob o `U201`, o `RT101` sob o `U103`), e ar quente ali refunde o módulo de cabeça para baixo. Nada de ar quente no `U201` e no `U301`. Solde o BMP585 (`U502`) plano, com o mínimo de retrabalho; asse se o saco ficou aberto mais de 168 h | `P3`, `M13`, `T2` |
| Verso | O 10 µF do `PVDD` ([E1](#e1--o-pvdd-do-npm1300-sem-capacitor-junto-do-pino)) | `E1` |
| `J102` | A saída escolhida em [P2](#p2--o-plugue-da-bateria-no-j102) | `P2` |
| Limpeza | Use fluxo lavável. Lave a área do `U103` (ADP5091) com álcool isopropílico e depois com água deionizada, e seque bem: a rede dele tem nós de megaohms com terra a menos de 0,35 mm, e resíduo úmido vira fuga que sobe o fim de carga solar. Meça o `TERM` com a placa seca antes de deixar o sol carregar a célula; se ficar estável, aplique verniz sobre o `U103` e os resistores | `E4` |
| Antes de ligar | Meça `3V0`, `3V0_SENS` e `DISP_VDD` ao GND. Mantenha o `JP103` fechado: com ele aberto, o MCU alimenta o MAX-F10S desligado pela linha da UART. Para medir a corrente do GNSS, ligue o amperímetro no `JP103` com a placa desligada | `T6`, `M9` |
| Primeira energização | Meça o `PVDD` na via, com osciloscópio, antes do primeiro USB. Meça a ondulação do `3V0` junto do `L102` e a do `3V3BL` com a luz acesa; se o LDSW2 oscilar, ponha um 10 µF 0402 no verso, na primeira via do `3V3BL` junto do pino 31. Meça a temperatura do `U101` na primeira carga, com a caixa fechada. Não suba a carga acima de 600 mA nem o limite do VBUS acima de 500 mA sem refazer a conta das trilhas | `E1`, `E6`, `E10` |
| Gravação | Antes de encostar o TC2030, olhe com lupa a máscara entre os pads 1 e 3 e em volta da via do `SWDCLK`: o `SWDIO` passa a 0,15 mm dos pads 1 e 3. Se a máscara estiver ferida, cubra a trilha e a via (não os pads) com máscara UV. Grave sempre com os três pinos-guia assentados | `M6` |
| Parafusos | No `H2`, ponha parafuso de nylon ou, ao menos, arruela de nylon sob a cabeça. O M2 fica a 4,3 mm do corpo do módulo, e a MinewSemi pede 5 mm; a cabeça aperta a máscara sobre uma via do `3V0`, uma do `RGB_G` e a trilha do `KEY_L_SW`. O autoatarraxante do [13](13-montagem-da-caixa.md#peças-e-materiais) abre rosca na bossa; um de nylon precisa de rosca feita com macho M2. A arruela resolve a máscara, não a distância | `M8`, `P4` |
| Painéis | Monte o chicote em paralelo e confira a polaridade no multímetro antes de crimpar: em série, os dois módulos danificariam o `U103` | `E9` |
| Bancada de rádio | Meça o RSSI e a perda de pacotes do BLE e do ANT+ contra o nRF54LM20 DK, à mesma distância, com a tela atualizando e parada. Meça também o RSSI com e sem um KXOB25 sobre a antena ([P1](#p1--o-painel-da-direita-sobre-a-antena-do-módulo)). Se aparecer espúrio do BUCK2, ponha uma ferrite no `JP102` e um 0402 do pad 1 dele ao GND do `C210` | `M7`, `M2`, `P1` |
| Antena do GNSS | Sintonize a `E301` dentro da caixa fechada, com a tela montada (`docs-k24`). Com os dois pares do `JP301` e o `L301` levantado, o `J302` vê a rede da antena, para uma varredura no VNA em 1176 e 1575 MHz. Depois volte o `L301` com o valor escolhido e confira pelo C/N0 do receptor (`UBX-NAV-SAT`) contra uma antena externa no u.FL | `M14`, `M5`, `P8` |
| Altitude | Zere a altitude absoluta pelo GNSS ou por uma cota conhecida: trilhas e máscara sob o BMP585 podem dar um desvio de pressão | `T2` |

## No firmware

| O quê | Estado |
|---|---|
| O magnetômetro girado 90° ([T1](#t1--o-magnetômetro-girado-90)) | corrigido em 2026-12-09 (514dc5b); a bancada confere o rumo (não testado na placa) |
| O AEM10900 que a placa não tem (`M10`) | corrigido em 2026-12-09 (ed2abb2): o devicetree da placa não o declara mais, e o cabeçalho dele cita o ME54BS13 |
| O VBUS do módulo realimentado pelo `D106` e pelo `R104` (`M4`, `me54bs13-a1`) | A presença do USB que a aplicação usa já vem do nPM1300 (`msg.u.power.vbus`, em [`radio_svc.c`](../zephyr_app/src/svc/radio/radio_svc.c)). Sobram a pilha USB do Zephyr e o despertar do System OFF, que olham o VBUS do próprio nRF. Conferir na bancada, sem cabo, com a caixa quente e a célula cheia (não testado na placa) |
| O `JP103` aberto (`M9`) | não rode o firmware assim; para subir a placa sem o GNSS, compile com a `uart21` desligada, para os pinos do GNSS ficarem como entradas |
| O nome do magnetômetro (`T3`, `mmc5603nj-a5`) | A peça na placa e no pedido é o MMC5603NJ (C404328), e o footprint, o endereço e o driver `memsic,mmc56x3` servem a ela. Só os nomes ainda dizem MMC5633NJL: o rótulo `mmc5633` do nó, o alias `mag0` e os comentários do devicetree |

## Na próxima revisão

Nada disto muda a placa fabricada. Fica para quando houver uma nova versão.

| Área | Mudança | Achado |
|---|---|---|
| Energia | `PVDD` ligado ao `VSYS` pela face de cima, com o `C107` colado ao pino 4; o `check_pcb.py` medindo o caminho de cobre | `E1` |
| Energia | `C110` direto no pino 22 (`VBUSOUT`); `C120` entre os pinos 16 e 17 e o `PGND` do ADP5091; `C122` colado ao bump A2 do MAX17262; `C105`, `C108` e `C129` colados ao pino que desacoplam | `E2`, `E3`, `E5`, `E6` |
| Energia | resistores do ADP5091 colados aos pinos, sem via e sem passar pelo In2, e área sem cobre em volta do `C119` | `E4` |
| Energia | trilhas de potência na largura da netclass (0,4 mm) no `VBUS`, no `VBAT_CELULA`, no `VBAT` e no `VBAT_SYS` | `E10` |
| Energia | o `J103` com três vias (dois `+` e um `−`); os divisores do corte térmico fora do `SRC`, ou chaveados, para devolver o piso de luz | `E9` |
| Energia | um diodo-OR de verdade no VBUS do módulo | `M4` |
| MCU | um 0402 do `3V0` ao GND a menos de 1 mm do `JP102` | `M2` |
| MCU | resistores de cerca de 1 kΩ em série nas linhas do MCU ao GNSS, ou a regra do `JP103` na serigrafia | `M9` |
| MCU | as trilhas a 4 mm da faixa da antena do módulo, a área livre de 4 mm ao lado dele, e a regra `RF3` conferindo trilhas e zonas | `M7` |
| MCU | o `H2` a 5 mm do módulo, sem cobre a 2,2 mm do centro na face da cabeça | `M8`, `P4` |
| MCU | os pads do TC2030 saindo para longe da outra fileira, com vias a 0,51 mm ou mais de todo pad | `M6` |
| GNSS | a geometria de referência da Unictron, sem espelho; cerca de vias a cada 1,5 a 2 mm na borda da janela; footprint de capacitor no `C305` e no `C306`; pads para polarizar uma antena ativa no u.FL | `M14`, `P8`, `M5`, `P9` |
| GNSS | manter a nota de POFV no pedido, ou tirar as vias das ilhas | `M12` |
| Sensores | o `U504` girado −90°, com o X para a ponta do GNSS como o BMI270, ou os eixos dos dois desenhados na F.Fab | `T1` |
| Sensores | nada de trilha, via ou máscara sob o corpo do BMP585 | `T2` |
| Tela | o contorno das fitas e a linha de dobra na F.Fab | `T5` |
| Montagem | uma seta na B.SilkS do lado do furo do buzzer; 2,5 × 10 mm livres na frente do `J102`; uma camada de pasta só da JDI | `P5`, `P2`, `T6` |

O [08](08-layout.md) já diz, desde esta revisão, que a via na ilha não fica só no pad do nPM1300: são 94 vias em ilhas de SMD, contadas pela regra `FA1` do dry run (`P7`).

## O que está certo

- **Os arquivos da fábrica são a placa:** os Gerbers e a furação gerados de novo do `.kicad_pcb` batem com o zip enviado à JLCPCB (`P6`).
- **A ligação é a do esquemático:** pad a pad, nenhuma rede se divide nem se junta; conferido aqui.
- **Os lands de passo fino e de terminal por baixo** conferem com as fichas (`P7`):
  - o MAX-F10S, pela figura 25 da u-blox;
  - o BMI270;
  - o nPM1300, com pad exposto de 3,45 mm, contra 3,4 a 3,6 da ficha;
  - o ADP5091;
  - o JST SH e o ZH;
  - o buzzer da Same Sky.
- **RF:** as duas áreas livres das antenas não têm cobre em nenhuma das quatro camadas, e o In1 é terra inteiro (`P8`).
- **Energia:**
  - o ADP5091 tem o `C115` a 1,3 mm do VIN, nó SW de 1,8 mm e área sem plano sob o SW;
  - o nPM1300 tem 11 vias cheias e tampadas no pad central (contadas aqui) e pasta em 9 janelas;
  - as trilhas de potência de 0,25 mm bastam para 600 mA de carga e 500 mA do VBUS (`E10`).
- **Compras:** linha a linha, todo código das planilhas é a peça que o footprint e o valor pedem, e as correções de compra da primeira revisão estão no pedido (`C10`).
- **O magnetômetro do pedido**, o MMC5603NJ, serve ao footprint, ao endereço e ao driver (`T3`).

## A primeira revisão no cobre

A [11](11-revisao-do-esquematico.md) corrigiu os 6 bloqueios e os graves no gerador antes da fábrica. Os revisores conferiram cada correção da sua área no cobre fabricado:

| Item da 11 | O que pedia | No cobre |
|---|---|---|
| B1 | land do BMP585 pela ficha | chegou |
| B2 | LED RGB com os pads certos | chegou |
| B3, D4 | TLV7031DCKR renumerado | chegou: pads 1 `OUT`, 2 `GND`, 3 `NTC_SOLAR`, 4 `REF_TERM`, 5 `VBAT_SYS` |
| B4 | `JP301` com a rede comum no pad do meio | chegou (`max-f10s-a1`) |
| B5, B6 | conectores das telas onde as fitas chegam | chegou |
| G1 | OPT3001 com o pad térmico | chegou |
| G2 | `L101` e `L102` no land da Murata | chegou |
| G3 | comparador do corte térmico no `VBAT_SYS` | chegou |
| G4 | `C107` junto do `PVDD`; `C108` no `3V3BL` | **o `C107` não chegou:** está perto, mas a trilha dá a volta ([E1](#e1--o-pvdd-do-npm1300-sem-capacitor-junto-do-pino)); o `C108` chegou, a 6,8 mm de cobre |
| G5, D2 | TVS PESD24VS1UL no VBUS | chegou |
| G6 | memória no `3V0` | chegou |
| G7 | marca de pino 1 | chegou |
| G8, D3 | LEDs de carga fora da tela | chegou |
| G9 | TVS junto dos conectores | chegou: o `D101` a 3,8 mm do `J101` pelo cobre, o `D105` a cerca de 7 mm do `J103` |
| G10 | USB-C na linha de borda da HRO | chegou |
| G12 | JEITA a 45 °C | chegou (devicetree) |
| G13 | UART do GNSS a 9.600 Bd | chegou (firmware, `max-f10s-a3`) |

O G11, a espessura da tela, é da caixa e está na [12](12-revisao-da-caixa.md).

## Todos os achados

Os achados estão numerados por área, na ordem de gravidade. Os da primeira revisão que voltam aqui levam também o código da 11.

| Id | Gravidade | Achado | Onde está tratado |
|---|---|---|---|
| E1 | grave | `PVDD` do nPM1300 sem capacitor junto do pino | [E1](#e1--o-pvdd-do-npm1300-sem-capacitor-junto-do-pino) |
| E2 | menor | `C110` do `VBUSOUT` a 38,3 mm de cobre do pino | próxima revisão; nesta placa, um 1 µF se o transitório aparecer |
| E3 | menor | `C120` a 18 mm do ADP5091 (o `C116` faz o papel) | próxima revisão |
| E4 | menor | rede de alta impedância do ADP5091 perto do terra | montagem (limpeza) |
| E5 | menor | `C122` a 7,6 mm de cobre do MAX17262 | próxima revisão |
| E6 | menor | capacitores de saída do BUCK2, do LDSW2 e do VDDIO longe | montagem (medidas) |
| E7 | menor | 30 módulos solares no pedido, com dois por placa | antes do pedido (`C3`) |
| E8 | info | montagem do MAX17262 (WLP de 0,4 mm) | montagem (estêncil) |
| E9 | info | dois módulos só em paralelo | montagem (painéis) |
| E10 | info | trilhas de potência de 0,25 mm bastam | montagem (limites) |
| M1 | grave | mapa de pads do ME54BS13 (`docs-k1`) | [M1](#m1--o-mapa-de-pads-do-me54bs13) |
| M2 | menor | "pi" da alimentação do módulo sem capacitor de entrada (`me54bs13-a2`) | bancada de rádio |
| M3 | menor | pasta do `U201` igual ao cobre (`me54bs13-a3`) | montagem (estêncil) |
| M4 | menor | VBUS do módulo realimentado (`me54bs13-a1`) | firmware |
| M5 | menor | `C301` de ±0,1 pF; `C305` e `C306` em ilha de resistor (`max-f10s-a6`) | antes do pedido (kit de RF) |
| M6 | menor | `SWDIO` e via do `SWDCLK` dentro do TC2030 | montagem (gravação) |
| M7 | menor | trilhas dentro da área livre da antena do módulo | bancada de rádio |
| M8 | menor | `H2` a 4,3 mm do módulo | montagem (parafusos) |
| M9 | menor | com o `JP103` aberto, o MCU alimenta o GNSS pela UART | firmware e montagem |
| M10 | menor | AEM10900 no devicetree da placa | corrigido (ed2abb2) |
| M11 | info | correções da primeira revisão no GNSS chegaram (`max-f10s-a1` a `a5`, `a8`) | [primeira revisão no cobre](#a-primeira-revisão-no-cobre) |
| M12 | info | vias nas ilhas dependem do POFV | montagem (placa nua) |
| M13 | info | montagem do `U201` e do `U301` | montagem (face de cima) |
| M14 | info | antena de chip espelhada; valores só de partida | bancada (sintonia) |
| T1 | grave | magnetômetro girado 90° | [T1](#t1--o-magnetômetro-girado-90), corrigido (514dc5b) |
| T2 | menor | trilhas, via e máscara sob o BMP585 | montagem e altitude |
| T3 | info | o magnetômetro é o MMC5603NJ; só os nomes dizem MMC5633NJL | firmware |
| T4 | info | correções da primeira revisão nos sensores e na tela chegaram | [primeira revisão no cobre](#a-primeira-revisão-no-cobre) |
| T5 | info | alcance e dobra das fitas só no papel | antes do pedido |
| T6 | info | montagem com estêncil nas duas faces | montagem |
| P1 | grave | painel da direita sobre a antena do módulo | [P1](#p1--o-painel-da-direita-sobre-a-antena-do-módulo) |
| P2 | grave | plugue da bateria sobre o `R606` e o `R114` | [P2](#p2--o-plugue-da-bateria-no-j102) |
| P3 | menor | ordem da montagem à mão e estêncil de 0,12 mm | montagem |
| P4 | menor | cabeça do parafuso do `H2` sobre a máscara de três redes | montagem (parafusos) |
| P5 | menor | nada marca o lado do furo do buzzer | montagem (placa nua) |
| P6 | info | os arquivos da fábrica são a placa | antes do pedido (POFV, ENIG, impedância) |
| P7 | info | lands conferidos; o 08 subestimava a via na ilha | o 08, corrigido nesta revisão |
| P8 | info | áreas das antenas livres; falhas na cerca de vias; tela sobre a janela do GNSS (`docs-k25`) | bancada (sintonia) |
| P9 | info | o u.FL só serve a antena passiva | antes do pedido |
| C1 | grave | `U501` sem estoque na DigiKey | [C1](#c1--o-u501-sem-estoque-na-digikey) |
| C2 | grave | contrapartes do `J102` e do `J103` fora do pedido | [C2](#c2--as-contrapartes-do-j102-e-do-j103) |
| C3 | menor | dois módulos solares por placa | antes do pedido |
| C4 | menor | código da LCSC do `L103` morto | antes do pedido |
| C5 | menor | sem reservas | antes do pedido |
| C6 | menor | falta a lista do que não se monta: 13 posições vazias (`C302`, `J202`, `JP404` e `JP405` nas duas montagens; `U402`, `L401`, `C405` a `C407`, `J403`, `R410`, `JP402` e `JP403` na da JDI), o `JP301` nos pads 2 e 3 e o `JP401` nos pads 1 e 2; o LEIA-ME do `make_fab.py` cita só as 4 comuns | montagem (estêncil) e na bancada |
| C7 | menor | a 19 diverge das planilhas | antes do pedido |
| C8 | info | preço e estoque | antes do pedido |
| C9 | info | o que nenhuma planilha traz | antes do pedido |
| C10 | info | todo código das planilhas confere | [o que está certo](#o-que-está-certo) |
