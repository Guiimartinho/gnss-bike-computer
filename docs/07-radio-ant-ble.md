# Rádio: ANT+ e BLE

Como o stravaV10 original usa ANT+ e BLE, o que é o stravaAP, como o port Zephyr trocou os sensores ANT+ por clientes BLE, a decisão de manter ANT+ e BLE e o que falta para o rádio funcionar. O catálogo de todos os dispositivos BLE e ANT+ que o aparelho pode aceitar, com prioridades, está em [17-dispositivos-ble-ant.md](17-dispositivos-ble-ant.md).

**Nesta página:** [Topologia](#topologia) · [ANT+ no legacy](#ant-no-legacy) · [BLE no legacy](#ble-no-legacy) · [stravaAP e comandos](#stravaap-e-comandos) · [Komoot](#komoot) · [Rádio no port](#rádio-no-port) · [A posição do aparelho para o celular](#a-posição-do-aparelho-para-o-celular) · [O controle do rolo pelo FTMS](#o-controle-do-rolo-pelo-ftms) · [Decisão: ANT+ e BLE](#decisão-ant-e-ble) · [Atualização por BLE (DFU)](#atualização-por-ble-dfu) · [O que falta](#o-que-falta)

## Topologia

```mermaid
flowchart LR
    subgraph LEG["legacy (S340)"]
        V10["stravaV10<br/>BLE só central, 2 links"]
    end
    HRM["cinta ANT+ HRM"] -->|ANT+| V10
    BSC["sensor ANT+<br/>velocidade e cadência"] -->|ANT+| V10
    FEC["rolo ANT+ FE-C"] -->|ANT+| V10
    AP["stravaAP<br/>dongle PCA10059"] <-->|"BLE NUS"| V10
    PC["PC<br/>tools/zpm"] <-->|"USB CDC"| AP
    PHONE["celular<br/>Komoot, LNS"] <-->|BLE| V10
    PM["medidor de potência<br/>BLE CPS"] -->|BLE| V10
```

## ANT+ no legacy

Pilha do SoftDevice S340; eventos pelo `app_scheduler` (fora de ISR). Rede `ANTPLUS_NETWORK_NUMBER 0`; a chave de rede ANT+ vem do `ant_key_manager` do nRF5 SDK e **não está no repositório**.

| Canal | Uso | Device type | Número padrão |
|---|---|---|---|
| 0 | busca em background (pareamento) | curinga; troca para HRM, BSC ou FE-C na busca | 0 |
| 1 | BSC combinado (velocidade + cadência) | 0x79 | 15568, depois o salvo nas configurações |
| 2 | HRM | 0x78 (perfil) | 17334, depois o salvo |
| 3 | FE-C, aberto só ao entrar no modo FEC | 0x11 (perfil) | 15568 (Tacx do autor), depois o salvo |
| 4 | "glasses" (display remoto) | — | desativado: só 4 canais alocados |

- **HRM** (`legacy/rf/hrm.c`): BPM e intervalo RR em ms a cada batimento; até 5 reaberturas do canal.
- **BSC** (`legacy/rf/bsc.c`): só o sensor combinado; o firmware usa só a cadência.
- **FE-C** (`legacy/rf/fec.c`): lê as páginas 16 (tempo decorrido) e 25 (potência); o controle ERG/SIM (páginas 49/51) existe mas **nunca é enviado**.
- **Pareamento** (`legacy/rf/ant_device_manager.cpp`): o menu inicia a busca, lista até 7 sensores com ID e RSSI e grava o escolhido na FRAM.
- **Coexistência** com o BLE: prioridade de busca mínima e o bit de coexistência de busca de alta prioridade desligado (`legacy/rf/ant.c:297-313`); o scan BLE usa 5 ms a cada 200 ms.

## BLE no legacy

`legacy/rf/ble_api6.c` (o `ble_api5.c` é antigo e não compila com o resto). Só **central**, 2 links, MTU 247, sem pareamento (rejeita com `PAIRING_NOT_SUPP`).

| Serviço cliente | UUID | Uso |
|---|---|---|
| NUS | `6E400001-B5A3-F393-E0A9-E50E24DCCA9E` | ponte com o stravaAP: comandos e transferência de arquivos |
| LNS | 0x1819 | posição do celular para o Locator e host aiding do GPS |
| Cycling Power | 0x1818 | potência e vetor de torque (gráfico polar na tela FEC) |
| Komoot | `71C1E128-D92F-4FA8-A2B2-0F171DB3436C` | navegação curva a curva |

Scan ativo (200 ms / 5 ms) por 3 minutos com filtros "OU": nome `stravaAP`, CPS, LNS ou Komoot; conecta no primeiro que casar. Os clientes LNS, CPS e Komoot eram submódulos do autor (`libraries/ble_services`, vazio nesta cópia).

## stravaAP e comandos

O stravaAP (`legacy/AP/`) é um firmware para o dongle nRF52840 PCA10059 (S140 7.0.1, SDK 16): **ponte USB CDC ↔ BLE NUS**, periférico que anuncia "stravaAP". Os mesmos comandos também entram pela USB CDC do próprio aparelho.

```mermaid
sequenceDiagram
    participant PC as PC (tools/zpm)
    participant AP as stravaAP
    participant V as stravaV10
    PC->>AP: $QRY,1,EMPTY.TXT (serial)
    AP->>V: notificação NUS
    V->>V: VParser → lista os @DDMMYY.txt do SD
    V-->>AP: nomes concatenados, \r\n no fim
    AP-->>PC: serial
    PC->>AP: $QRY,2,@180926.txt
    AP->>V: NUS
    V-->>AP: conteúdo em blocos de 244 B, sem marcador de fim
    AP-->>PC: getGPX.js grava o CSV e gpx_convert.js gera o GPX
```

| Comando | Efeito |
|---|---|
| `$LOC,secj,lat×1e7,lon×1e7,ele×100,v_cm/s` | posição simulada (fonte SIM, prioridade máxima); usado pelo `LNS.js` com o Zwift. Vale só com os cinco termos, nenhum vazio (`libraries/VParser/VParser.cpp:148-163`), e só move o ciclista no modo Zwift; o `secj` é o tempo de pedal do Zwift, somado à última hora do receptor ([06](06-algoritmos.md#a-posição-do-pc-no-zwift)) |
| `$DWN,n` | 12 teste de hardfault, 13 formata, 14 teste de memória, 15 `mkfs`, 16 modo MSC, 17 DFU (não implementado), 18 calibra o magnetômetro |
| `$QRY,tipo,arquivo` | 1 lista os logs, 2 envia um arquivo, 3 apaga |

Sem autenticação: qualquer periférico chamado "stravaAP" pode formatar a memória. O `LNS.js` depende do tráfego do Zwift, criptografado desde 2022.

**No port, desde 2026-09-20** (`src/model/cmd_parser.c`, com `test_cmd_parser`, e `src/svc/radio/radio_svc.c`): o leitor das sentenças é um módulo puro que recebe os caracteres do NUS e entrega o comando pronto. O que cada um faz:

| Sentença | No port |
|---|---|
| `$LOC` | publica a posição como **simulada**; o modelo a prefere ao receptor por 6 s, que é a prioridade SIM > GPS do legacy |
| `$HRM`, `$CAD` | entram como um sensor externo, iguais aos do BLE |
| `$BTN` | aperta uma tecla, para testar a interface do PC |
| `$ANCS`, `$DBG` | viram notificação na tela |
| `$DWN` | **só 16 (modo USB) e 18 (calibrar a bússola)**; formatar (13), `mkfs` (15), o teste de hardfault (12) e o de memória (14) são recusados e avisados na tela: esses só saem do menu, onde o ciclista confirma |
| `$QRY` | **responde desde 2026-09-22** (`src/model/qry.c`, com `test_qry`, e `src/app/app_cmd.c`): `1` lista os arquivos da raiz com o tamanho; `2` é **recusado de propósito**, com `ERR,USESMP`, porque o mcumgr sobre SMP já baixa melhor, com deslocamento, soma de verificação e retomada ([Arquivos pelo telefone](09-armazenamento-usb.md#arquivos-pelo-telefone)); `3` apaga, mas passando pela política de `model/file_policy.h`, que só deixa escrever percurso e segmento — logo **uma atividade não pode ser apagada pela serial** |

## Komoot

- O celular com o app Komoot é periférico; o aparelho conecta, recebe notificação e lê a característica de navegação, dentro do serviço de base `71C1E128-D92F-4FA8-A2B2-0F171DB3436C`.

> [!WARNING]
> **O UUID da característica de navegação está em dúvida.** Este documento vinha registrando `503DD605-9BCB-4F6E-B235-270A57483026`, "segundo a documentação do Komoot BLE Connect", e o código usa `503DD605-9BCB-4F6E-B235-FAFABE2A35ED` (`zephyr_app/src/rf/ble_komoot_client.c:37`). Os 96 bits da frente são iguais e os 48 finais não. **Não foi possível decidir aqui qual está certo:** o legacy não resolve, porque os UUID dele ficam no submódulo `libraries/ble_services`, que não está neste repositório, e a especificação do Komoot não foi consultada. Se o errado for o do código, o aparelho conecta no celular, descobre o serviço e **nunca acha a característica**, de modo que a navegação some sem erro nenhum. Conferir contra a documentação do Komoot, ou contra um celular, antes de confiar na tela de navegação.
- Pacote: identificador (4 B), direção (1 B), distância (4 B, little endian), nome da rua (UTF-8).
- O legacy mostra "Next turn" e um ícone de 110 × 110 (30 bitmaps em `libraries/komoot/komoot_icons.h`, códigos 1 a 30 mapeados em `komoot_nav.c`).

## Rádio no port

| Arquivo | Papel | Estado |
|---|---|---|
| `rf/ble/ble_manager.c` | periférico (advertising com BAS, DIS e LNS) e central (HRS 0x180D, CSC 0x1816, FTMS 0x1826) | **corrigido em 2026-09-20**: a varredura começa de verdade (`ble_manager.c:662`) e a referência que o `bt_conn_le_create()` devolve é solta (`:291`), então o pool de quatro conexões não esgota mais. Falta classificar as conexões por papel |
| `rf/ble/ble_nus.c` | **servidor** NUS | papel invertido em relação ao legacy; o RX **chega ao firmware**: `ble_nus_register_callback()` (`ble_nus.c:163-169`) é registrado pelo serviço de rádio (`radio_svc.c:317-318`), que passa os bytes ao `cmd_parser` e o comando pronto ao `app_cmd_handle()` |
| `rf/ble/ble_lns.c` | **servidor** LNS | desde 2026-12-10, LN Feature, Location and Speed a cada época do receptor e Position Quality lida, com os campos em `model/lns_build.c` ([abaixo](#a-posição-do-aparelho-para-o-celular)); não testado com celular |
| `rf/ble_hrs_client.c` | cliente de frequência cardíaca | inscrição corrigida (`ble_hrs_client.c:169-171`: `BT_GATT_AUTO_DISCOVER_CCC_HANDLE` com `end_handle` e `disc_params`); ainda só o 1º RR de cada notificação |
| `rf/ble_bsc_client.c` | cliente CSC | mesma correção na inscrição; a conta da velocidade saiu para `src/model/csc_calc.c`, com `test_csc_calc` (13 casos), e o fator 3600 foi resolvido lá |
| `rf/ble_fec_client.c` | cliente FTMS (substitui o FE-C) | mesma correção na inscrição; a leitura dos campos saiu para `src/model/ftms_parse.c`, com `test_ftms_parse` (10 casos); desde 2026-12-11 liga as indicações do control point, pede o controle e manda um comando por vez pela system work queue, com a máquina em `src/model/ftms_ctrl.c` e `test_ftms_ctrl` (24 casos) ([abaixo](#o-controle-do-rolo-pelo-ftms)); não testado com rolo |
| `rf/ble_komoot_client.c` | cliente Komoot | UUID de característica, layout e papel errados |
| `rf/ant/ant.c`, `include/rf/ant.h` | `rf_ant_init()`: sobe a pilha ANT e grava a chave ANT+, antes do BLE (só com `ANT=1`) | compila; não testado em placa |
| `rf/ant/ant_channel.c`, `ant_sensors.c` | canal escravo com busca limitada a 30 s e travamento no número de série do sensor; `ant_sensors.c` liga os canais aos dados do modelo | compila; **nenhum canal abre de fato**, ver abaixo |

- Os dados dos sensores BLE **chegam ao modelo**: o serviço de rádio publica em `chan_ext_sensor` e o `model_svc.c` os consome (`:589`), alimentando as zonas de RR (`:604`) e de potência (`:615`, `:625`), o suffer score e o log.
- `CONFIG_BT_MAX_CONN=4` dá 1 conexão periférica e 3 centrais no SoftDevice Controller: exatamente o que o código tenta (1 celular, HRS, CSC, FTMS), sem folga.
- APIs conferidas no Zephyr 4.3: `bt_le_scan_start` (o `timeout = 30` vale 300 ms, não 30 s), `BT_LE_ADV_OPT_CONN` (o advertising para ao conectar), `BT_CONN_CB_DEFINE` sem `recycled`.
- `CONFIG_BT_SMP` e `CONFIG_BT_BONDABLE` estão ligados desde 2026-09-22 (`prj.conf:204-205`), para o ANCS do iPhone, mas nenhum servidor pede enlace cifrado: o NUS e o LNS servem quem conectar, e o endereço é fixo.
- Do lado central, um sensor que responde a uma requisição GATT com erro de autenticação ou de cifra é pareado pelo próprio stack (`CONFIG_BT_ATT_RETRY_ON_SEC_ERR`, ligado no `.config`) e fica enlaçado (`CONFIG_BT_BONDABLE`), e a inscrição de um par enlaçado sobrevive ao link. Os clientes se inscrevem de novo a cada link com os mesmos parâmetros, e até 2026-12-11 o `bt_gatt_subscribe()` voltava `-EALREADY` (NCS v3.3.0 `gatt.c:5536-5542`) depois de o cliente sobrescrever a inscrição viva. Agora todas as inscrições dos clientes levam `BT_GATT_SUBSCRIBE_FLAG_VOLATILE`: o stack as solta com o link, e cada link faz a sua. Não testado com sensor.
- Nada disso foi testado com sensor nenhum, nem com celular: é build verificado e teste de host.

> [!WARNING]
> **Nenhum canal ANT+ abre de fato.** `ant_ch_open()` (`src/rf/ant/ant_channel.c:55-71`) recusa com `-ENOTSUP` quando o tipo de dispositivo é zero, e os quatro valores são zero de fábrica: `CONFIG_GNSS_ANT_RADAR_DEV_TYPE`, `..._POWER_DEV_TYPE`, `..._HRM_DEV_TYPE` e `..._BSC_DEV_TYPE` (`zephyr_app/Kconfig:80`, `:105`, `:130`, `:154`). Os arquivos que dariam as páginas de cada perfil — `radar_pages.c`, `power_pages.c` e `sensor_pages.c` — **não existem neste repositório nem na máquina do dono**: os perfis de dispositivo ANT+ caem na cláusula (c) do ANT+ Adopter Agreement, que proíbe distribuir, e este repositório é público ([Decisão: ANT+ e BLE](#decisão-ant-e-ble)). O que está aqui é a moldura: canal escravo, busca limitada a 30 s (`ANT_SEARCH_S`), travamento no número de série do sensor e a ligação com o modelo. Com os tipos em zero, tudo segue pelo Bluetooth e nada se perde no build.

## A posição do aparelho para o celular

Desde 2026-12-10 o aparelho oferece o serviço Location and Navigation (0x1819) como **servidor**, com o receptor dele: um celular, ou qualquer cliente do serviço, acompanha a posição do aparelho. O legacy só era cliente do serviço do celular (`legacy/rf/ble_api5.c:539-600`), então o servidor segue a especificação LNS 1.0 e as definições de campo do GATT Specification Supplement, conferidas nas fontes do Bluetooth SIG.

| Característica | Na especificação (tabela 3.1) | No aparelho |
|---|---|---|
| LN Feature (0x2A6A) | obrigatória, leitura | `0x0010841D`: velocidade, posição, altitude, rumo, satélites na solução, HDOP e situação da posição, o mesmo valor pela vida do aparelho |
| Location and Speed (0x2A67) | obrigatória, notificação | uma por época do receptor, 1 Hz. Com fix, 17 bytes: velocidade em cm/s, latitude e longitude em 1e-7 grau, altitude em cm, rumo em centésimos de grau e situação "posição ok". Sem fix, só os sinalizadores, com a situação "sem posição" |
| Position Quality (0x2A69) | opcional, só leitura (a notificação é excluída) | montada na leitura: satélites, HDOP em passos de 0,2 e situação; "sem posição" quando o receptor está calado há mais de 2,5 s |
| LN Control Point, Navigation | opcionais | não oferecidas: nenhum recurso declarado precisa delas |

- **Só o receptor.** A posição que veio do celular (`phone`) voltaria para ele, e a do PC (`$LOC`, `sim`) não foi medida pelo aparelho: as duas ficam de fora (`lns_fix_is_own()`).
- **Uma notificação basta.** Com o MTU padrão cabem 20 bytes, e a especificação manda o que não cabe numa notificação seguinte (3.2.1). Os 17 bytes cabem sempre; a hora UTC e a distância ficam de fora, com os bits delas zerados no LN Feature.
- **Sinalizador só com o recurso.** A especificação proíbe um sinalizador cujo bit no LN Feature seja 0 (3.2.1.1 e 3.3.1.1), e o `test_no_flag_without_its_feature` confere os dois valores.
- **A época atrasada não sai.** A época chega ao rádio por um ouvinte do `chan_gnss_fix`, que só a põe na caixa de entrada quando ela tem mais de 4 vagas livres: o desligamento e o modo nunca esperam atrás de posição. Ela só é enviada com até 2,5 s (`LNS_FIX_MAX_AGE_MS`), e um envio que falha é descartado, como a especificação pede para estes dados (3.6).
- **Ninguém espera o celular.** A posição, a bateria e as respostas do NUS saem do workqueue do sistema, por `rf/ble_tx.c`, uma notificação do aparelho no ar por vez. No NCS v3.3.0, fora dele a pilha espera um buffer do ATT com `K_FOREVER` (`att.c:816-827`): até 2026-12-11, com o celular fora de alcance, os três buffers ficavam presos até o fim da conexão, até 20 s em alguns celulares, e a thread `radio` parada passava dos 4 s do watchdog, que reiniciava o aparelho no meio do passeio. A posição que acha a anterior ainda no ar é trocada pela nova; as respostas do NUS guardam a ordem num anel de 1 KB, e quem manda espera espaço até 3 s, alimentando o próprio watchdog (`app_wdt_feed_self()`); a listagem do `$QRY` para na primeira linha que não sai. Uma notificação no ar, mais a rara da bateria, deixa um buffer para o que o aparelho pede como central.
- **O anúncio** passa a listar o 0x1819 junto do BAS e do DIS: o tipo de campo é a lista completa de UUIDs de 16 bits, e o LNS faltava nela.
- **Antes de 2026-12-10** o serviço não tinha LN Feature, que é obrigatória. A Position Quality era notificável, o que a especificação exclui, não tinha função de leitura e marcava "satélites à vista" e "tempo até o primeiro fix" onde mandava HDOP e VDOP. E nada chamava a função que mandava a posição.
- **Quem lê é qualquer um.** O serviço não pede pareamento, como a especificação permite: a posição vai para o aparelho que conectar e se inscrever. Exigir enlace cifrado é decisão do item 4 de [O que falta](#o-que-falta), junto com o NUS.

Os campos ficam em `model/lns_build.c`, com o `test_lns_build` (22 casos), que confere os bytes contra valores calculados à parte, pela tabela do suplemento, e contra o leitor do próprio port (`model/lns_parse.c`). **Não testado com celular** nem na placa.

```mermaid
sequenceDiagram
    participant G as thread gnss
    participant L as ouvinte do rádio
    participant R as thread radio
    participant B as pilha BLE
    participant C as celular
    G->>L: chan_gnss_fix, 1 Hz
    Note over L: só a do receptor, e com mais de 4 vagas livres
    L->>R: caixa de entrada
    R->>R: guarda a época para a Position Quality
    R->>B: Location and Speed, se o celular pediu e a época tem até 2,5 s
    B->>C: notificação de até 17 bytes
    C->>B: lê a Position Quality
    B->>C: satélites, HDOP e situação da última época
```

## O controle do rolo pelo FTMS

O cliente FTMS (`zephyr_app/src/rf/ble_fec_client.c`) manda ao rolo o alvo de potência do treino, o ERG. Todo procedimento do control point, menos o Request Control, exige o controle do rolo (FTMS 1.0, seção 4.16.2), que vale até o link cair, o rolo avisar que o perdeu ou o cliente mandar Reset (4.16.2.1). Uma escrita com as indicações do control point desligadas volta com o erro ATT 0xFD, e uma escrita durante outro procedimento volta com "Procedure Already In Progress" (4.16.3). O procedimento começa com a resposta da escrita e termina com a indicação do Response Code: 0x80, o op code pedido e o resultado (4.16.4 e 4.16.2.22).

Até 2026-12-11 o cliente não fazia nada disso. Não ligava as indicações nem pedia o controle, então um rolo que segue a especificação recusava todo alvo de potência; escrevia da thread do modelo, onde o stack espera buffer ATT com `K_FOREVER` (NCS v3.3.0, `zephyr/subsys/bluetooth/host/att.c:817-826`); e reescrevia os parâmetros de uma escrita ainda pendente, que o `bt_gatt_write()` usa até o callback. O `ble_fec_client_start()`, que ninguém chama, mandava o Start or Resume com um octeto a mais (o op code 0x07 não tem parâmetro, tabela 4.15).

| Regra | Como |
|---|---|
| Quem escreve | a system work queue (`ctrl_work`), onde o stack não espera buffer (`att.c:817-826` e `att.c:3992-4014`); quem chama só deixa o comando mais novo, sem esperar o rádio |
| Ordem | inscrição nos dados, indicações do control point, Request Control enquanto falta o controle, um procedimento por vez |
| Fim de um procedimento | o Response Code dele, ou 3 s sem resposta (`CTRL_ANSWER_MS`) |
| Recusa | do controle, da escrita (erro ATT) ou de um procedimento por falta de controle (resultado 0x05): a próxima tentativa espera 5 s (`CTRL_REFUSED_MS`), e o 0x05 faz pedir o controle de novo |
| Link novo | a última configuração (alvo de potência, simulação ou resistência) vai de novo, depois do controle, porque o modelo só manda o alvo quando ele muda |
| Alvo de 0 W | larga o rolo: não volta num link novo nem pede o controle; com o controle na mão, vai na hora e tira a carga do ERG |
| Onde | a máquina é `zephyr_app/src/model/ftms_ctrl.c`, pura e testada no PC (`test_ftms_ctrl`, 24 casos, com as 10 mutações das regras mortas); o cliente BLE só a guarda sob uma trava, faz as chamadas GATT que ela pede e loga |
| Rolo pareado | as duas inscrições levam `BT_GATT_SUBSCRIBE_FLAG_VOLATILE` e são refeitas a cada link; sem a flag, a inscrição de um rolo pareado sobrevive ao link, e o próximo `bt_gatt_subscribe()` com os mesmos parâmetros volta `-EALREADY` (`gatt.c:5536-5542`) |

```mermaid
sequenceDiagram
    participant M as modelo
    participant W as system work queue
    participant R as rolo FTMS
    M->>W: alvo de potência, ble_fec_client_set_target_power()
    Note over W,R: depois da descoberta e da inscrição nos dados
    W->>R: CCC do control point em indicação
    R-->>W: resposta da escrita
    W->>R: Request Control, op code 0x00
    R-->>W: resposta da escrita
    R-->>W: indicação 0x80 0x00 0x01, Success
    W->>R: Set Target Power, op code 0x05 e sint16 em W
    R-->>W: resposta da escrita
    R-->>W: indicação 0x80 0x05 e o resultado
```

O rolo que avisa a perda do controle pela característica Fitness Machine Status (0x2ADA, seção 4.17) não é ouvido: o cliente só descobre na ordem seguinte, pelo resultado 0x05. **Não testado com rolo nenhum.**

A resistência vai em décimos do nível do próprio rolo, como o FTMS 1.0 manda (UINT8 com resolução de 0,1, até 25,5, tabela 4.15). Até 2026-12-11 `ble_fec_client_set_resistance()` tomava de 0 a 100 e mandava `level * 10`, que acima de 25 estourava o octeto. A faixa que o rolo aceita (Supported Resistance Level Range, 0x2AD6) não é lida, e ninguém chama a resistência nem a inclinação por enquanto: o treino só manda o alvo de potência.

## Decisão: ANT+ e BLE

Decidido em 2026-09-18: o aparelho mantém **ANT+ e BLE juntos**, porque os sensores e equipamentos externos (cinta, sensor de velocidade e cadência, rolo) falam ANT+. O caminho é o add-on **ANT for nRF Connect SDK** (`sdk-ant`), da Garmin/ANT com a Nordic.

| Item | Situação conferida em 2026-09-18 |
|---|---|
| Versão atual | `sdk-ant` v2.1.1, acoplada ao **sdk-nrf v3.2.4**; o v3.3.0 instalado não consta da tabela de compatibilidade e a documentação desaconselha usar as bibliotecas ANT com outra revisão; o port a usa no NCS v3.3.0 por decisão do dono ([ANT no NCS v3.3.0](#ant-no-ncs-v330)) |
| SoCs | nRF52832, nRF52840, nRF5340, nRF54L05, nRF54L10, nRF54L15, nRF54LM20 |
| Acesso | o repositório é público, mas o uso exige **aceitar dois acordos**: o ANT+ Adopter Agreement ([página](https://developer.garmin.com/ant-program/licensing/adopter-agreement/), botão "Accept & Download the ANT+ Adopter Agreement") e o ANT License Agreement do add-on ([página do add-on](https://developer.garmin.com/ant-program/nrf-connect-sdk/), botão "Accept & Download the ANT License Agreement"); produto comercial exige a licença comercial ([formulário](https://www.garmin.com/forms/licenserequest-antstacks-softdevices/), US$ 0,08 por unidade, mínimo de US$ 800 por semestre) |
| ANT+ Adopter Agreement | versão 20250103 ([PDF](https://developer.garmin.com/downloads/ant/ANT+_Adopter_Agreement.pdf)); aceito por pessoa física, vale só para uso pessoal e não se transfere. Cláusula (c): os ANT+ Documents (os perfis de dispositivo) e as ANT+ Design Tools não podem ser distribuídos a ninguém fora da organização, então **nada deles entra neste repositório, que é público**. Cláusula (a): o produto segue os requisitos mínimos de interoperabilidade dos perfis. Cláusula (e): a marca e o logo ANT+ só aparecem num produto vendido ou público se ele cumprir esses requisitos, testados por você |
| Programas ANT+ | o programa de membros ANT+ e a certificação de produtos ANT+, com o suporte de engenharia, **terminaram em 2025-06-30** (aviso na [página de downloads](https://developer.garmin.com/ant-program/downloads/)); a página não diz o que os substitui |
| Downloads | depois do aceite, a [página de downloads](https://developer.garmin.com/ant-program/downloads/) oferece as ferramentas de PC (ANTware II, testes IQC), o SimulANT+ (simula sensores ANT+ no PC, com um adaptador ANT USB), as ANT Libraries, os projetos de referência embarcados ANT e ANT+ (potência, velocidade e cadência, cinta, passo, balança) e o ANT-FS; software com o logo ANT+ segue a ANT+ Shared Source License, e o software aberto, a Apache 2.0 ou a licença do FIT |
| Instalação | no port, clone da tag em `C:\ncs\sdk-ant` e build com `ANT=1` ([ANT no NCS v3.3.0](#ant-no-ncs-v330)); o caminho do [guia](https://ant-nrfconnect.github.io/doc/getting_started.html) (`west init -m https://github.com/ant-nrfconnect/sdk-ant --mr main` + `west update`, ou o [índice de add-ons](https://nrfconnect.github.io/ncs-app-index/) do VS Code, "ANT Wireless SDK") monta um workspace com o sdk-nrf v3.2.4 |
| Relógio | a pilha ANT exige o relógio de baixa frequência de 32,768 kHz com no máximo ±50 ppm, ou seja, cristal (o X2 dos DKs), segundo a [compatibilidade](https://ant-nrfconnect.github.io/doc/compatibility.html); os dois alvos do port já compilam com `CONFIG_CLOCK_CONTROL_NRF_K32SRC_XTAL=y` e `CONFIG_CLOCK_CONTROL_NRF_K32SRC_50PPM=y`, e a V3 tem o cristal Y3 |
| Kconfig | `CONFIG_ANT` e `CONFIG_BT` juntos; `CONFIG_ANT_EVALUATION_KEY=y` para desenvolvimento não comercial; `CONFIG_ANT_LICENSE_KEY` para produto (licença comercial obrigatória antes de vender); no nRF5340, `CONFIG_ANT_LIBRARY_CORE` e imagens de rede pelo sysbuild |
| Exemplos | HRM, BSC e potência; **sem FE-C**: o perfil do rolo precisa ser escrito a partir do legacy (`legacy/rf/fec.c`) |
| Conexões | ANT e BLE dividem o rádio: `CONFIG_BT_MAX_CONN` pode precisar cair |

Próximos passos, na fase 4 do roteiro: portar HRM, BSC e FE-C sobre a API do add-on (o port já compila com ele no NCS v3.3.0, ver abaixo), com a busca em background e o pareamento do `ant_device_manager` do legacy. O BLE continua para o celular (Komoot, LNS), o medidor de potência e os comandos.

Alternativas descartadas: só BLE (os equipamentos externos são ANT+), SoftDevice S340 com Zephyr e ANT sobre rádio bruto (inviáveis).

## ANT no NCS v3.3.0

Decidido pelo dono em 2026-09-18: o ANT roda sobre o **NCS v3.3.0**, o mesmo SDK do resto do port, e não sobre o sdk-nrf v3.2.4 para o qual o `sdk-ant` v2.1.1 foi feito. Instalado e verificado por build na mesma data; **não testado em placa** (não há DK).

```mermaid
flowchart LR
    ANT1["fw.sh ou build.bat<br/>com ANT=1"] --> MODS["módulos extras do Zephyr<br/>sdk-ant e ant_ncs33_compat"]
    ANT1 --> CONF["ant.conf na imagem do app<br/>ANT, chave de avaliação,<br/>gerenciador de chaves"]
    MODS --> WEST["west build com sysbuild<br/>NCS v3.3.0"]
    CONF --> WEST
    WEST --> FW["zephyr_app com a libant.a<br/>rf_ant_init antes do BLE"]
```

| Item | Situação |
|---|---|
| Instalação | `git clone --branch v2.1.1 https://github.com/ant-nrfconnect/sdk-ant C:\ncs\sdk-ant` (5,2 MB), sem `west update`: o manifesto do add-on só traz o sdk-nrf v3.2.4, que o port não usa. O add-on fica fora do repositório (a licença dele não permite redistribuir) e fora do NCS v3.3.0, que não muda |
| Build | `ANT=1 bash tools/fw/fw.sh build pristine`, ou `set ANT=1` antes do `build.bat`: o add-on e `zephyr_app/modules/ant_ncs33_compat` entram como módulos extras do Zephyr, e `zephyr_app/ant.conf` liga o ANT só na imagem do app; `SDK_ANT_DIR` troca o caminho do add-on |
| Incompatibilidade | o add-on testa `SOC_SERIES_NRF52X` (pasta da `libant.a` do nRF52) e `SOC_SERIES_NRF54LX` (pasta do nRF54L e nomes `SWI0x_IRQn` das interrupções de software), que o NCS v3.3.0 deixou obsoletos e não liga mais: sem eles o caminho da biblioteca sai `lib/soft-float/libant.a` e o link falha. O `ant_ncs33_compat` os religa a partir dos símbolos do SoC (condicionar pela série daria laço de dependência no Kconfig), e o build mostra um aviso esperado, "Deprecated symbol ... is enabled" |
| Nome | o add-on já define `ant_stack_init()` na API da pilha: a função do port que substitui a do legacy chama `rf_ant_init()` (`src/rf/ant/ant.c`) |
| Interfaces binárias | a `libant.a` vem compilada e chama 4 funções do MPSL (relógio de alta frequência e criptografia ECB), 4 do nrfx (`nrfx_gppi_conn_*`), o `SystemCoreClock` e símbolos internos do MPSL; os headers dessas funções são idênticos no v3.2.4 e no v3.3.0 e o link fecha, o que não prova o comportamento em tempo de execução |
| Chave de rede ANT+ | vem do `ant_key_manager` do add-on (`ant_plus_key_set()`); nunca entra no repositório |
| Relógio | cristal de 32,768 kHz a 50 ppm, já configurado nos dois alvos |

Builds verificados em 2026-09-18 com o NCS v3.3.0 e a chave de avaliação (FLASH / RAM):

| Build | nRF52840 DK | nRF54LM20 DK |
|---|---|---|
| exemplo `hrm_rx` (HRM) | 99.196 B / 25.216 B | 96 KB / 24.616 B |
| exemplo `ble_ant_app_hrm` (BLE e ANT juntos) | 211.500 B / 44.520 B | 210.088 B / 44.360 B |
| exemplo `bsc_rx` (velocidade e cadência) | 100.200 B / 25.280 B | 99.292 B / 24.688 B |
| exemplo `bpwr_rx` (potência) | 103.812 B / 25.344 B | 102.552 B / 24.752 B |
| exemplo `ant_bgnd_scan` (busca em background) | 99.304 B / 25.152 B | 98.400 B / 24.584 B |
| **port com `ANT=1`** | 324.912 B / 121.536 B (+28.592 / +4.608) | 328.408 B / 122.248 B (+29.940 / +4.592) |

O build padrão, sem `ANT`, continua idêntico byte a byte ao anterior.

### Mapa de integração

| Recurso | Legacy | `sdk-ant` v2.1.1 | No port | Quando |
|---|---|---|---|---|
| Pilha ANT e chave ANT+ | `ant_stack_init()` (`legacy/rf/ant.c:139-146`) | `ant_init()` e `ant_plus_key_set()` | **feito**: `rf_ant_init()` antes do BLE, com `ANT=1` | 2026-09-18 |
| Cinta de frequência cardíaca (HRM) | canal 2, `legacy/rf/hrm.c` | perfil `ant_hrm` e exemplo `hrm_rx` | portar o `hrm.c`: as funções do nRF5 SDK que ele usa existem no add-on | fase 4 |
| Velocidade e cadência (BSC) | canal 1, sensor combinado, `legacy/rf/bsc.c` | perfil `ant_bsc` e exemplo `bsc_rx` | portar o `bsc.c` | fase 4 |
| Rolo (FE-C) | canal 3, `legacy/rf/fec.c` (páginas 16 e 25; 49 e 51 nunca enviadas) | **não existe** | portar o `fec.c` do legacy sobre `ant_channel_config` e `ant_common`; o controle ERG e SIM seria novo | fase 4 |
| Busca e pareamento | canal 0 curinga, `legacy/rf/ant_device_manager.cpp` (até 7 sensores com RSSI) | exemplo `ant_bgnd_scan` e `ant_search_config` | portar o `ant_device_manager` | fase 4 |
| Convivência com o BLE | prioridade de busca e coexistência (`legacy/rf/ant.c:297-313`) | `ant_search_channel_priority_set()`, `ant_coex_config_set()` e o exemplo `ble_ant_app_hrm` | os mesmos ajustes | fase 4 |
| Potência ANT+ (BPWR) | não usa: lê potência pelo BLE CPS | perfil `ant_bpwr` e exemplo `bpwr_rx` | novo: medidores de potência ANT+ | fase 4, opcional |
| Páginas comuns (bateria do sensor, fabricante) | parcial no FE-C | `ant_common` (`ant_request_controller`) | novo: bateria dos sensores na tela | fase 4, opcional |
| "Glasses" (tela remota) | canal 4, desligado | transmissão (exemplo `ant_broadcast_tx`) | opcional | futuro |
| Criptografia, burst, ANT-FS | não usa | `ant_encryption` e o exemplo `ant_advanced_burst`; o ANT-FS fica nos downloads da Garmin, fora do add-on | não previsto | — |
| Outros perfis de ciclismo (radar, luzes, câmbio eletrônico, e-bike, controle remoto, temperatura) | não usa | não existem no add-on | exigem os documentos de perfil ANT+ (acordo do dono; nada deles entra no repositório) | futuro |

API: as 12 funções `sd_ant_*` que o legacy chama (em `ant.c`, `hrm.c`, `bsc.c` e `fec.c`) existem no add-on como `ant_*` (`include/ant_interface.h`), uma para uma. Dos 21 identificadores de perfis e bibliotecas do nRF5 SDK que o legacy usa, os únicos ausentes no add-on (`ant_search_start`, `ant_search_end` e os dois `*_evt_handler`) são funções do próprio legacy: o port dos perfis pode seguir o legacy linha a linha.

## Atualização por BLE (DFU)

O legacy não atualizava pelo ar: o firmware entrava pelo J-Link ou pelo cartão. O port ganha atualização por Bluetooth com as peças oficiais do NCS v3.3.0 — **MCUboot** pelo sysbuild e **mcumgr SMP sobre BLE** — controladas por um módulo próprio (`zephyr_app/src/rf/dfu.c`) e pela máquina pura de `src/model/dfu_state.c`. O aplicativo do telefone não é deste projeto: qualquer cliente SMP serve (o nRF Connect Device Manager, da Nordic, é o de referência).

```mermaid
sequenceDiagram
    participant App as Aplicativo (SMP)
    participant SMP as mcumgr no aparelho
    participant DFU as src/rf/dfu.c
    participant UI as tela
    participant MB as MCUboot
    App->>SMP: image upload (pedaços)
    SMP->>DFU: DFU_STARTED
    DFU->>UI: fase e porcentagem (chan_dfu)
    loop cada pedaço
        SMP->>DFU: DFU_CHUNK (pode recusar)
        DFU-->>SMP: recusa se em atividade ou bateria fraca
        DFU->>UI: porcentagem nova
    end
    SMP->>DFU: DFU_PENDING (imagem marcada)
    App->>SMP: reset
    SMP->>MB: reinicia
    MB->>MB: troca os slots e inicia a imagem nova
    DFU->>DFU: boot_write_img_confirmed() quando os serviços sobem
```

| Peça | Escolha | Onde |
|---|---|---|
| Bootloader | MCUboot pelo sysbuild, modo `swap_using_offset` (padrão do NCS 3.3) | `zephyr_app/Kconfig.sysbuild` |
| Alvo | **só o nRF54LM20A**: slots de 920 KB contra os ~525 KB do firmware. No nRF52840 o slot tem 481 KB contra 480 KB de firmware, e nada caberia | `Kconfig.sysbuild` (`default BOOTLOADER_MCUBOOT if BOARD_NRF54LM20DK`) |
| Partições | as padrão do SoC: MCUboot 64 KB, `slot0` e `slot1` de 920 KB, `storage` de 36 KB | `zephyr/dts/vendor/nordic/nrf54lm20_a_b_cpuapp_partition.dtsi` |
| Setores por imagem | 256 fixos (a RRAM apaga em 4096 B; 920 KB dão 230 setores) | `zephyr_app/sysbuild/mcuboot.conf` |
| Transporte | SMP sobre BLE com remontagem, MTU de 498 B e buffer de 2475 B, como o exemplo `smp_svr` | `boards/nrf54lm20dk_nrf54lm20a_cpuapp.conf` |
| Confirmação | `boot_write_img_confirmed()` quando os serviços sobem: imagem que não inicia volta sozinha no reset seguinte | `src/rf/dfu.c` |
| Assinatura | ED25519 com a **chave do projeto**, desde 2026-12-10: fora deste repositório, em `~/.gnssbike/mcuboot-ed25519.pem` ou onde `MCUBOOT_KEY` disser, passada como `SB_CONFIG_BOOT_SIGNATURE_KEY_FILE` só aos alvos com MCUboot | `tools/fw/fw.sh`, `build.bat`; ver o aviso abaixo |

> [!IMPORTANT]
> A chave do projeto fica só no PC do dono, fora deste repositório, que é público. O MCUboot leva a parte pública dela e só aceita imagem assinada com ela. **Guarde uma cópia de segurança fora do PC:** sem a chave, nenhuma atualização por BLE entra mais, e o aparelho só volta a aceitar imagem nova com o MCUboot gravado de novo pelo J-Link, já com uma chave nova. Num PC novo, copie a mesma chave para `~/.gnssbike/`: gerar outra dá no mesmo que perder a antiga. Sem a chave no caminho, o build avisa e usa a chave de desenvolvimento do NCS, que é pública: um MCUboot montado assim aceita firmware de qualquer um ao alcance do Bluetooth, e uma imagem assinada assim não entra num aparelho com o MCUboot do projeto.

**Regras do aparelho durante a atualização** (`src/model/dfu_state.c`, testadas em `test_dfu_state`):

- **Em atividade, não atualiza.** Um reset no meio de um passeio perde o que não foi gravado; o alvo recusa o pedaço com `MGMT_ERR_EACCESSDENIED` e avisa na tela.
- **Bateria abaixo de 30 % e fora do carregador, não atualiza.** Com o USB ligado, qualquer carga serve.
- A tela de atualização (`docs/telas/28_atualizacao_cor.png`) toma a frente enquanto a imagem chega, mostra a porcentagem e volta para as páginas quando acaba.
- O log da atividade fecha o arquivo a cada ponto (`sd_logger`), então o reset do mcumgr não perde dados no cartão.

Nada disso foi testado em placa: não há hardware ainda.

## O que falta

1. **Feito em 2026-09-20:** o serviço de rádio inicia o anúncio e a varredura; a inscrição leva `disc_params` e `end_handle` (descoberta automática do CCC); o `bt_conn_unref` depois do create. **Falta:** classificar conexões por papel e tratar sensores com vários serviços.
2. **Feito:** a velocidade CSC saiu para `model/csc_calc.c` e as flags do FTMS para `model/ftms_parse.c`, os dois com teste de host, e os dados chegam ao modelo pelo `chan_ext_sensor` (zonas, suffer score, log). **Falta:** os RR seguintes ao primeiro de cada notificação da cinta.
3. **Importante:** os perfis ANT+ pelo `sdk-ant` (HRM, BSC, FE-C, busca em background), que não podem entrar neste repositório; pareamento com lista de sensores ANT+ e BLE e identificadores salvos (número do dispositivo ANT, `bt_addr_le_t`).
4. **Segurança e consumo:** LESC com passkey no display, lista de permitidos, comandos destrutivos protegidos, e a posição do LNS só para o celular pareado (hoje vai para quem conectar e se inscrever); intervalos de conexão de 100 a 500 ms e scan de baixo ciclo.

Saíram desta lista em 2026-09-22, porque estão feitos: o canal de comandos (`$LOC`, `$DWN`, `$QRY`) por NUS e USB (`src/model/cmd_parser.c`, `src/app/app_cmd.c` e `src/svc/usb/usb_svc.c`) e os clientes de celular e de potência — `src/rf/ble_lns_client.c`, `src/rf/ble_cps_client.c` e `src/rf/ble_komoot_client.c` com `src/model/komoot_turn.c`. Nada disso foi testado com sensor, celular ou cabo.

## Referências

- ANT for nRF Connect SDK: [documentação](https://ant-nrfconnect.github.io/), [compatibilidade](https://ant-nrfconnect.github.io/doc/compatibility.html), [licença](https://developer.garmin.com/ant-program/nrf-connect-sdk/).
- Komoot BLE Connect: [documentação (fork)](https://github.com/palto42/BLEConnect).
- Submódulos do autor que faltam nesta cópia: [vincent290587/ble_services](https://github.com/vincent290587/ble_services), [vincent290587/ant_profiles](https://github.com/vincent290587/ant_profiles).
