# Algoritmos

Os cálculos do stravaV10 original, com fórmulas, constantes e a origem no código, lado a lado com o que o port faz hoje. Diferença não documentada aqui é defeito: corrija o código ou registre a decisão nesta página. Testes de fidelidade ficam em `zephyr_app/tests/host/` (skill `fw-testes`).

**Nesta página:** [Distância](#distância) · [Vetores e posição relativa](#vetores-e-posição-relativa) · [Segmentos](#segmentos) · [Mapa e zoom](#mapa-e-zoom) · [Altitude: Kalman de 3 estados](#altitude-kalman-de-3-estados) · [Barômetro e drift](#barômetro-e-drift) · [Potência estimada](#potência-estimada) · [Distância acumulada e log](#distância-acumulada-e-log) · [Cronômetro, pausa automática e voltas](#cronômetro-pausa-automática-e-voltas) · [Subidas do percurso (ClimbPro)](#subidas-do-percurso-climbpro) · [Alarme da bicicleta e detecção de queda](#alarme-da-bicicleta-e-detecção-de-queda) · [Zonas](#zonas) · [Fontes de posição](#fontes-de-posição) · [Bateria](#bateria)

## Distância

| | Legacy (`libraries/utils/utils.h:36-48`) | Port (`zephyr_app/src/model/vecteur.c`, desde 2026-09-19) |
|---|---|---|
| Fórmula | equiretangular: `d = 2R·√((Δφ/2)² + ½(1 + cos(φ1+φ2))·(Δλ/2)²)` | a mesma |
| Raio | 6.371.008 m | o mesmo |
| Custo | 1 cosseno e 1 raiz | o mesmo |

O port usava haversine com 6.371.000 m em dois lugares (diferença abaixo de 0,5 % em trechos de 5 km, mas 4 senos e cossenos, 2 raízes e um `atan2f`): no `locator.c`, que saiu em 2026-09-21, e no `parcours.c`, que media o percurso com uma fórmula e um raio diferentes dos da distância pedalada — num percurso de 100 km o progresso e o total discordavam em até 500 m. Hoje existe **uma** implementação, `distance_between()` do `vecteur.c`, e todo mundo a chama. Latitude e longitude são `float` nos dois firmwares: cerca de 0,4 m de resolução em latitudes médias.

**Acúmulo** (`legacy/source/model/Attitude.cpp:431-490`, port em `src/model/distance.c` com `test_distance`): soma a distância entre posições **brutas**, qualquer que seja a velocidade; enquanto não começou, o primeiro salto acima de 25 m joga o total fora (a posição anterior à primeira é (0, 0)) e liga a contagem; daí em diante, cada 15 m é um instantâneo, que salva o ponto e o estado para a recuperação de falha. Com épocas de 8 m (30 km/h a 1 Hz) o instantâneo sai a cada duas épocas, isto é, a cada 16 m: a regra pede **mais** de 15 m desde o último.

## Vetores e posição relativa

- `Vecteur(P1, P2)`: `x` = distância leste-oeste, `y` = norte-sul, com sinal pela direção (`legacy/source/routes/Vecteur.cpp:36-52`). Produto escalar só em x e y; normalização ignora vetores menores que 1 mm.
- O `Vecteur::project()` do legacy multiplica componente a componente e **não é usado**; o `vecteur_project()` do port faz projeção de verdade e também não é usado.
- **Posição relativa** (`ListePoints::updateRelativePosition`, `legacy/source/routes/ListePoints.cpp:239-331`; port em `liste_points.c:296-356` e `vecteur.c:222-282`, fórmula fiel):
  1. Menos de 5 pontos: nada.
  2. P1 = ponto mais próximo, P2 = segundo mais próximo.
  3. Se `d(P1) > 50 m` ou `d(P2)² ≥ d(P1P2)² + d(P1)²` (fora do "triângulo"): `pos = (0, 0, P1.alt, P1.t)`.
  4. Senão: `x = P1P·P1P2/|P1P2|`, `y = P1P·orto/|orto|` com `orto = (P1P2.y, −P1P2.x)`, e altitude e tempo interpolados: `z = P1.alt + (P2.alt − P1.alt)·x/|P1P2|`, `t = P1.t + (P2.t − P1.t)·x/|P1P2|`.

## Segmentos

Constantes (`legacy/source/routes/Segment.h:21-38`): `DIST_ACT` 50 m, `MARGE_ACT` 1,5, `PSCAL_LIM` 0, `DIST_ALLOC` 300 m, `MARGE_DESACT` 2,0; estados `SEG_OFF` 0, `SEG_START` 1, `SEG_ON` 2, `SEG_FIN` −5.

```mermaid
stateDiagram-v2
    [*] --> OFF
    OFF --> START: testActivation
    START --> ON: ciclo seguinte
    ON --> OFF: desvio lateral acima de 75 m
    ON --> FIN: testDesactivation
    FIN --> OFF: depois de 5 ciclos
    note right of ON
        avance = (t_interp − t_primeiro) − t_decorrido
        positivo = à frente do recorde
    end note
```

- **Ativação** (`Segment.cpp:253-308`): posição atual a no máximo 50 m do 1º ponto; vetor de movimento (histórico[1] → histórico[0]) e vetor do segmento (ponto 1 → ponto 2) normalizados com produto escalar maior que 0; e `d(P2)² < d(P1)² + d(P1P2)²` (o ciclista já passou da perpendicular ao início).
- **Término** (`Segment.cpp:315-351`): com P1 = penúltimo e P2 = último ponto, `d(P2) ≤ 50 m`, `d(P1)² > d(P2)² + d(P1P2)²` e `d(P1) < 50` ou `d(P2) < 50`.
- **Desempenho** (`majPerformance`, `Segment.cpp:357-460`): `_monCur = t − _monStart`, `_monAvance = (t_interp − t_primeiro) − _monCur`, `_monPDist = índice_P1/tamanho`, `_monPElev = (z_interp − alt_atual)/elev_total` quando a subida total passa de 5 m.
- **Alocação** (`sd_functions.cpp:518-598`): carrega um segmento quando o ciclista chega a 300 m do início (posição codificada no nome do arquivo), libera quando se afasta; um segmento ativo a mais de 600 m da polilinha volta a OFF.
- **Prioridade na tela** (`getScore`): FIN 10, ON 3 a 9 conforme o avanço, START 2, OFF 1.

| Item | Legacy | Port |
|---|---|---|
| fórmulas de ativação, término e posição relativa | — | fiéis (`vecteur.c`) |
| ordem do histórico | índice 0 = mais recente | igual desde 2026-09-19 |
| janela do histórico | `push_front` e `pop_back` em `ajouteFinIso` | igual desde 2026-09-19 (antes a lista congelava ao chegar ao máximo) |
| pontos do segmento | limitados pelo heap, ordem do arquivo | pool de 3 vagas de `CONFIG_GNSS_SEGMENT_POINTS` pontos (768 nas duas placas, 256 sem a opção), ordem do arquivo |
| segmento maior que o slot | carrega inteiro até a memória acabar | dividido pela metade a cada vez que o slot enche (`liste_decimate()`), início e fim preservados |
| segmentos carregados ao mesmo tempo | quantos couberem no heap | 3; o quarto espera um slot livre |
| `DIST_ALLOC` / `MARGE_DESACT` | 300 m / 2,0 sobre a polilinha | 300 m / 2,0 sobre o 1º ponto |
| `HISTO_POINT_SIZE` | 20 | 20 desde 2026-09-19 (era 15) |
| FIN | 5 ciclos, mostrado na tela | 16 ciclos, `segment_get_best` ignora FIN |
| `pct_elev` | `(z_interp − alt_atual)/Δalt` | `(z_interp − alt_inicial)/ganho` |
| recorde do ciclista | não grava nada: o arquivo é só a referência | o esforço mais rápido vira a referência, no mesmo arquivo ([O recorde](#o-recorde-só-no-port)) |

A distância ao segmento mais próximo (`segment_get_nearest_distance()`) e a lista de segmentos vizinhos (`segment_get_nearby()`) saem da posição codificada no **nome** do arquivo, então valem para os segmentos que ainda não foram abertos — é o que o legacy faz no alocador (`sd_functions.cpp:547-556`).

### O recorde (só no port)

O legacy só lê o segmento: o arquivo, gerado no PC, traz a referência, e o ciclista é comparado com ela até alguém gerar o arquivo de novo. Desde 2026-12-10 o port guarda o esforço do ciclista e, quando ele é mais rápido, o esforço vira a referência do próximo, no mesmo arquivo e no formato do legacy (`src/model/segment_record.c`, `test_segment_record` e `test_segment`).

- **Os tempos de cada ponto:** a cada época o legacy calcula o tempo de referência na posição do ciclista e o tempo dele desde a largada, e o avanço é a diferença (`Segment.cpp:418-419`). O port guarda os dois como um par; um ponto da referência cujo tempo fica entre dois pares ganha o tempo do ciclista interpolado entre eles. Um par que volta em qualquer dos dois relógios, como num passo atrás do GPS, fica de fora. O último ponto recebe o tempo de chegada do legacy (`Segment.cpp:445-447`), os pontos que nenhum par alcançou são interpolados até ele, e nenhum tempo volta atrás.
- **O que vale como recorde:** mais rápido que a referência e não menos que a metade dela (`SEG_RECORD_MIN_RATIO`). Um salto do GPS que corta um trecho dá um tempo muito abaixo da referência, e um recorde errado ficaria como alvo de todos os pedais seguintes; um salto que corte menos que a metade passa, como passa no avanço que o legacy mostra.
- **O arquivo:** a linha `<Name>` do arquivo antigo e os pontos que o aparelho usa (os da vaga, até `CONFIG_GNSS_SEGMENT_POINTS`, 768 nas duas placas), com o tempo do ciclista, em `lat ; lon ; rtime ; alt` e CRLF, como os arquivos de `tools/TDD/DB`. A referência na memória muda junto, para quem repete a subida. Um segmento apagado durante o pedal, pelo telefone por exemplo, não volta: sem o arquivo, o recorde não é gravado.
- **A gravação:** na thread do modelo, logo depois da época da chegada, em blocos de 512 B. Um setor inteiro o FatFs escreve direto no disco e deixa a FAT na sua janela única até fechar o arquivo (`FF_FS_TINY`); linha a linha, a janela trocaria a FAT pelos dados a cada cluster novo, e o flash-disk apagaria as duas páginas de 4 KB a cada vez: pela conta, umas quatro vezes mais apagamentos. Entre dois blocos o modelo alimenta o watchdog e pergunta se o cartão fica (`segment_set_progress()`).
- **O cartão segurado:** o modelo segura o cartão durante a gravação e a leitura que repara (`storage_card_take()`); quando o cartão vai para o PC ou o aparelho desliga, o armazenamento avisa, o diário para no bloco seguinte e é apagado, o modelo devolve o cartão, e só então o volume é desmontado ([09](09-armazenamento-usb.md#o-cartão-segurado)). O recorde que parou se perde; a referência antiga fica. O arquivo do segmento, se já começou a ser escrito de novo, é terminado antes de devolver o cartão: o PC não recebe um arquivo pela metade ao lado do diário.
- **O diário:** o recorde é gravado duas vezes. Primeiro inteiro num diário, sob um nome que não é de segmento (o `#` vira `~`, `segment_file_temp_name()`), com a linha `~END` por último, e fechado; depois por cima do arquivo do segmento; e só então o diário é apagado. Na leitura seguinte do cartão, um diário sem o `~END` foi cortado antes de ficar inteiro e é apagado, e o arquivo, que ainda não tinha sido tocado, guarda a referência antiga. Um diário inteiro foi cortado enquanto o arquivo era escrito de novo, ou logo depois, e o arquivo é escrito outra vez a partir dele. Um diário inteiro cujo segmento sumiu foi apagado no meio tempo, pelo telefone ou pelo PC, e vai embora sem trazer o segmento de volta. Um diário que não se lê fica para a leitura seguinte, porque pode ser a única cópia do recorde.
- **Sem rename (desde 2026-12-11):** até então o arquivo novo era renomeado por cima do antigo. O `fatfs_rename()` do Zephyr apaga o antigo, e o `f_rename()` do FatFs R0.16 registra o nome novo antes de apagar o temporário; o próprio `ff.c` chama esse trecho de seção crítica, em que um corte deixa uma ligação cruzada. Com mais de 128 entradas na raiz, o que os 138 segmentos de `tools/TDD/DB` já passam, as duas entradas caem em páginas de 4 KB diferentes da flash, e um corte entre as duas gravações deixava os dois nomes na mesma cadeia de clusters. A leitura seguinte apagava o temporário e, com ele, liberava os clusters do recorde, que outro arquivo podia ocupar; a referência antiga já tinha sido apagada. Gravar duas vezes custa o dobro do tempo e do desgaste de um recorde, e o firmware não tem mais nenhum rename.

```mermaid
flowchart TD
    FIN["segmento terminado"] --> FAST{"mais rápido que a referência<br/>e não abaixo da metade?"}
    FAST -- não --> KEEP["a referência fica"]
    FAST -- sim --> JRN["grava tudo no diário LLLLL~OO.OOO,<br/>com ~END por último, e fecha"]
    JRN -- "falha ou cartão saindo" --> DROP["apaga o diário:<br/>a referência antiga fica"]
    JRN --> FILE["grava tudo de novo<br/>em LLLLL#OO.OOO"]
    FILE --> DEL["apaga o diário"]
    DEL --> RAM["a referência da memória<br/>vira o recorde"]
    CUT["leitura do cartão<br/>depois de um corte"] --> WHOLE{"o diário termina<br/>em ~END?"}
    WHOLE -- não --> DROP2["apaga o diário:<br/>o arquivo não foi tocado"]
    WHOLE -- sim --> HAS{"LLLLL#OO.OOO existe?"}
    HAS -- sim --> AGAIN["grava o arquivo de novo<br/>a partir do diário e apaga o diário"]
    HAS -- não --> GONE["apaga o diário:<br/>o segmento foi apagado"]
```

## Mapa e zoom

O que a tela desenha do percurso e dos segmentos sai do modelo já projetado, em **por mil da janela**, com o ciclista no meio (500, 500). O módulo puro `src/model/map_project.c` faz a conta, com `test_map_project` (8 casos).

| Item | Legacy (`display/Zoom.cpp`) | Port |
|---|---|---|
| meia-janela | `nível² × 250 / 10²` m, com 100 níveis e o padrão no nível 10 (250 m) | cinco passos: 100, 250, 500, 1.000 e 2.500 m; o nível 2 é o padrão do legacy |
| vertical | `h_zoom × altura / largura` da janela | igual: a projeção recebe a forma da janela (240 × 107, 2.243 ‰) e mantém o metro do mesmo tamanho nos dois eixos |
| distância | equiretangular de `utils.h` | igual (`distance_between()`) |
| pontos na tela | todos | no máximo 160 do percurso e 64 do segmento, percorridos com passo (`map_stride()`) |
| barra de escala | não tinha | número redondo que ocupa no máximo metade da largura |

## Altitude: Kalman de 3 estados

Estado `X = [h, α_bar, α0]`: elevação, pitch medido e offset de montagem do acelerômetro. Observações `Z = [altitude do barômetro, pitch do FXOS]`. Legacy em `legacy/source/model/Attitude.cpp:113-288` e `libraries/kalman/`; port em `zephyr_app/src/model/kalman_altitude.c` e `udmatrix.c`.

| Item | Legacy | Port |
|---|---|---|
| Transição | `A = [[1, dl, −dl], [0, 1, 0], [0, 0, 1]]`, `dl = v·Δt` | igual |
| Q | `diag(0.03, 0.10, 0.0002)` | igual |
| R | `diag(1000, 600)` | igual |
| P0 | 900 em **todos** os 9 elementos (`matP.ones(900)`) | igual desde 2026-09-19 (o `udmat_ones` gerava identidade) |
| Limite de P⁻ | `fabs(x) < min → +min`, `fabs(x) > max → +max`, em [1e-15, 1e12] | igual desde 2026-09-19 (comparava o valor com sinal e transformava todo negativo em +1e-15, zerando as covariâncias cruzadas: **α0 nunca era estimado**) |
| `P⁻ = A·P·Aᵀ + Q` | soma matricial | igual desde 2026-09-19; o `udmat_add()` do port zerava o destino antes de ler a entrada e, como a soma escreve no próprio `P⁻`, a predição virava só `Q` e o filtro quase não se movia |
| Velocidade mínima | 1,5 m/s | igual |
| Taxa | uma vez por localização (1 Hz), barômetro médio de 1 s (`FILTRE_NB` = 10) | igual desde 2026-09-19 (rodava a cada amostra do barômetro, 10 Hz, com a pressão instantânea) |
| Pitch | `−atan2f(Ay, −Az)` da média de 50 amostras (eixos da V11) | média de 50 amostras a 50 Hz, pelas equações do AN4248 nos eixos da placa ([Inclinação, rumo e rugosidade](#inclinação-rumo-e-rugosidade)) |
| Saídas | `slope = α_bar − α0`; com mais de 60 pontos: `att.slope = 100·slope`, `vit_asc = slope·v` | igual, mas o contador de pontos avançava por sentença NMEA (corrigido: agora por época) |

## Barômetro e drift

- **Altitude** (`libraries/AltiBaro/AltiBaro.cpp:254-272`): `h = 44330·(1 − (P/P0)^0,1903) − correção`, média de 10 amostras (1 s).
- **Referência ao nível do mar** (`:284-305`): `P0 = P / (1 − h_GPS/44330)^5,255`, calculada depois de 15 pontos GPS.
- **Drift** (`Attitude.cpp:306-339`): a cada fix GPS ou LNS, `alt_div = τ·alt_div + (1 − τ)·(h_baro_corrigida − h_GPS)` com `τ = 800/801`, e a correção vira `alt_div`. Como a entrada já vem corrigida, a correção converge para metade do drift real, com constante de cerca de 400 amostras. O port reproduz isso em `attitude.c:225-235`.
- **Subida** (`:342-356`): histerese de 2 m (`CLIMB_ELEVATION_HYSTERESIS_M`); o port usa os mesmos 2 m.
- Configuração do BME280 no legacy: pressão ×16, temperatura ×1, umidade desligada, IIR ×16, standby 62,5 ms (~10 Hz). O driver nativo do Zephyr está em pressão ×16, temperatura ×2, umidade ×16, IIR ×4, standby 1000 ms (~1 Hz).

## Potência estimada

| | Legacy (`Attitude.cpp:556-575`) | Port (`power_estimate.c`, desde 2026-09-19) |
|---|---|---|
| Fórmula | `P = 1,025·[9,81·W·v_z + 0,004·9,81·W·v + 0,204·v³]` | a mesma |
| Massa | só o ciclista (padrão 79 kg) | a mesma (`DEFAULT_WEIGHT` passou a 790, 79,0 kg) |
| Negativo | permitido (`SAtt.pwr` é `int16_t`) | permitido; satura em ±32.767 em vez de dar a volta |
| Velocidade usada | a da posição **anterior**: o legacy chama `computePower()` antes de atualizar `m_speed_ms` (`Attitude.cpp:509-524`) | a mesma, e o filtro de altitude também recebe a anterior |
| 30 km/h no plano | ≈ 147 W | ≈ 147 W |
| 12 km/h a 5 % | ≈ 151 W | ≈ 151 W |

`0,204·v³` equivale a CdA ≈ 0,333 m² com ρ = 1,225. O oráculo do `test_power_estimate` é a transcrição da função do legacy em `tests/host/support/legacy_ref.h`; a fórmula antiga do port (rolamento 0,005, CdA 0,15, massa com 10 kg de bicicleta) dava 88 W a 30 km/h no plano e saiu em 2026-09-19.

## Distância acumulada e log

- Legacy (`Attitude::computeDistance`, `Attitude.cpp:431-490`): soma a distância entre posições brutas; descarta os primeiros 25 m; a cada 15 m guarda um snapshot e, com 5 snapshots, grava no SD e atualiza o estado salvo para FDIR (CRC-8).
- Port: igual ao legacy desde 2026-09-19 (`distance.c`): posições brutas, sem porta de velocidade, com o descarte dos primeiros 25 m e o instantâneo a cada 15 m, que agora é quem salva o estado da recuperação de falha (antes era a cada segundo). O `sd_logger` mantém os mesmos 15 m e lotes de 5 do legacy.

## Cronômetro, pausa automática e voltas

O legacy não tem nada disso: grava do momento em que liga até desligar, sem início, sem pausa e sem volta (`legacy/source/sd/sd_functions.cpp:605`). O port acrescenta em `model/activity.c`, porque é o que um arquivo FIT carrega e o que o mercado faz.

| Grandeza | Legacy | Port |
|---|---|---|
| Segundo ativo (`att.nbsec_act`) | `if (loc_.speed > 7.f)` (`Attitude.cpp:509`) | **igual**, corrigido em 2026-09-21: o port tinha 7 km/h escritos como `MOVING_SPEED_THRESHOLD 2.0f`, o que contava caminhada e giro solto e punha a média da página 1 do CRS acima da do legacy |
| Tempo em movimento | não existe | o cronômetro para depois de 3 s abaixo de 1,5 km/h e volta acima de 3 km/h (`ACTIVITY_PAUSE_KMH`, `ACTIVITY_RESUME_KMH`, `ACTIVITY_PAUSE_HOLD_MS`). Um buraco do receptor chega como um passo só: o relógio o conta inteiro, e o cronômetro e o trabalho, até 30 s dele (`ACTIVITY_STEP_MAX_MS`, a janela das métricas de potência); o legacy não conta nada dele, um segundo por posição acima de 7 km/h (`Attitude.cpp:509`). Até 2026-12-11 o buraco entrava inteiro: dez minutos num túnel eram dez minutos em movimento e de trabalho, e 2 kW por 36 min estouravam os watts-milissegundos de 32 bits |
| Média | `dist * 3,6 / nbsec_act` na página 1 (`afficheScreen1`) | a página 1 **não muda**; a página de voltas traz a média sobre o tempo em movimento, que é a que vai no FIT |
| Volta | não existe | por distância (`CONFIG_GNSS_AUTOLAP_M`, 5 km de fábrica) e pela tecla esquerda longa |
| Descida | não existe | acumulada da altitude filtrada, com a mesma banda morta de 2 m da subida de `attitude.c`, para que as duas concordem sobre o que é ruído |
| Energia | não existe | os watt-segundos em quilojoules: para um ciclista o número de kJ de trabalho é o de kcal de comida, dentro de um por cento |
| Distância e subida do passeio | `att.dist` e `att.climb`, do boot ao desligamento | o que a distância e a subida do modelo crescem desde a primeira amostra do passeio: começam em zero, e o que um crash devolve ao modelo não entra ([FDIR](#recuperação-de-falha-fdir)) |

Os dois limiares são separados de propósito. Os 7 km/h dizem se o ciclista está pedalando para valer, e uma subida a 6 km/h ainda é pedalar; a pausa só precisa distinguir bicicleta parada de bicicleta andando. Os três segundos de espera antes de parar o cronômetro contam como tempo em movimento, porque foram pedalados até onde o aparelho sabia.

**Os totais do arquivo que ficou aberto.** Quando um corte de energia deixa o FIT aberto, a montagem seguinte o fecha ([09](09-armazenamento-usb.md#arquivo-da-atividade-em-fit)) e refaz os totais a partir dos pontos gravados, com as regras do modelo (`src/model/fit_repair.c`): o cronômetro pelas marcas de parada e de partida; as médias e as máximas só com ele andando; a energia em kJ; a subida e a descida com a banda morta de 2 m da subida de `attitude.c` (`src/model/attitude.c:261-265`) e da descida de `activity.c` (`src/model/activity.c:148-154`). Os números só diferem dos do modelo no que o arquivo não guarda: a altitude vai em passos de 0,2 m, e uma subida que o modelo conta como 97,5 m, de 200,5 m a 298 m, sai 97,4 m do arquivo, porque 200,5 m fica gravado como 200,6 m; a distância vai em centímetros e a velocidade em mm/s. O legacy não grava FIT e não tem nada disso.

## Subidas do percurso (ClimbPro)

O legacy mostra o percurso inteiro e a subida total, e nada sobre a subida em que o ciclista está (`legacy/source/vue/VuePRC.cpp`). Numa estrada de montanha o perfil do percurso é uma linha reta com um calombo, e o que serve é o calombo ocupando a tela. `model/climb.c` acha as subidas uma vez, quando o percurso abre, e a cada época só diz onde o ciclista está na que vem.

| Regra | Valor | Porquê |
|---|---|---|
| Uma subida abre quando a altitude sobe | `CLIMB_HYST_M`, 10 m, acima de um ponto baixo | abaixo disso é ruído do arquivo, não morro |
| E fecha quando desce o mesmo | 10 m abaixo do topo | idem, na descida |
| O ponto baixo acompanha o plano | comparação `<=`, não `<` | senão uma subida depois de 2 km de vale seria dita começar onde o vale começou |
| Duas subidas viram uma quando o vão é curto e raso | até `CLIMB_MERGE_M` (1 km) e menos de um terço do ganho | um falso plano no meio de um colo não são duas subidas |
| Conta como subida a partir de | 500 m, 30 m de ganho e 3 % de média | uma ponte não é subida |
| Categoria | pelo ganho: 80 m é quarta, 160 terceira, 320 segunda, 640 primeira, 800 fora de categoria | é a escala que o ciclismo usa, e a que o Strava aplica |

O percurso é varrido **afinado**: um percurso de 100 km vira 512 amostras, a cerca de 200 m uma da outra, o que basta para uma subida que precisa ter 500 m para contar e custa 4 KB em vez dos 32 KB do percurso inteiro. A distância, essa, segue ponto a ponto, para o afinamento não cortar curva.

O que o ciclista vê: a subida em curso com o que falta de distância e de altimetria, a inclinação média do que resta e a dos próximos 200 m (`CLIMB_AHEAD_M`), e o perfil **da subida** colorido pela inclinação. A tela sobe sozinha ao pé da subida e devolve o mapa no topo, que é o ponto do recurso.

## Alarme da bicicleta e detecção de queda

> [!WARNING]
> **Não é equipamento de segurança.** É uma conveniência, como a de um Garmin, e falha nos dois sentidos: uma queda em que a bicicleta continua andando, ou em que o aparelho se solta do guidão, não é detectada, e um meio-fio pego com força parece uma. Ninguém deve pedalar diferente porque está ligado, e ninguém deve contar com ele para ser socorrido. O alarme é igualmente fraco: um ladrão que leva a bicicleta inteira dispara, um que corta o cadeado devagar pode não disparar.

Nada disso existe no legacy. `model/incident.c` roda duas máquinas sobre a mesma entrada, porque as duas perguntam a mesma coisa — a bicicleta está se movendo, e quanto ela foi sacudida.

| Grandeza | Valor | Porquê |
|---|---|---|
| Pico que abre a questão | `INCIDENT_CRASH_G`, 6 g | abaixo disso é buraco de rua |
| Quieto | desvio de 1 g abaixo de `INCIDENT_CRASH_STILL_G` (0,10) | é o aparelho parado, não o guidão vibrando |
| Parado | abaixo de `INCIDENT_CRASH_STOPPED_KMH` (3 km/h) | bicicleta que segue rolando não caiu |
| Quieto e parado por | `INCIDENT_CRASH_STILL_MS`, 8 s | um segundo é o susto; oito é não estar levantando |
| Contagem para cancelar | `INCIDENT_CRASH_COUNT_MS`, 30 s | o ciclista sempre pode dizer que está bem |
| Janela do pico | `INCIDENT_CRASH_WINDOW_MS`, 15 s | passou disso sem parar, não foi queda |
| Movimento que dispara o alarme | `INCIDENT_ALARM_G`, 0,15 g, por 1 s | menos que isso é vento |
| Espera depois de armar | `INCIDENT_ARM_SETTLE_MS`, 5 s | o ciclista ainda está mexendo no cadeado |

A queda precisa das **três** condições em sequência, porque cada uma sozinha é fato corriqueiro: pico, bicicleta parada, aparelho quieto. Só então a contagem começa, e qualquer tecla cancela. Quem está bem sempre cancela; quem não consegue é o caso para o qual isso existe.

O pico vem do serviço de sensores, que acompanha o **maior** módulo da aceleração a 50 Hz e o publica uma vez por segundo: um impacto dura cerca de um décimo de segundo e a média de um segundo o enterraria.

## Zonas

| Módulo | Regras (legacy) | Port |
|---|---|---|
| Potência (`PowerZone.cpp`) | 7 zonas com limites × FTP: −100, 0,55, 0,75, 0,90, 1,05, 1,20, 1,50, 100; só 50 a 1950 W; a primeira amostra só inicia o relógio; alimentado só em FEC, com a potência do rolo a cada dado (`BoucleFEC.cpp:75`) | `power_zone.c` fiel (`test_power_zone`), alimentado da mesma forma; FTP das configurações (200 W sem elas) |
| Suffer score (`SufferScore.cpp`) | FC em (80,120], (120,144], (144,165], (165,176], >176; 16, 33, 72, 85 e 95 pontos por hora; alimentado a cada volta do laço, em todos os modos, com a FC que houver (`Model.cpp:377`, ~50 ms) | `suffer_score.c` fiel (`test_suffer_score`); alimentado a cada 1 s com a FC do momento, 0 com a cinta perdida ou sem dado há 5 s |
| RR (`RRZone.cpp`) | limites de FC −1000, 70, 108, 143, 161, 178, 1000; RMSSD de 20 intervalos por zona; `addRRData` a cada volta do laço, que repete o último RR até o batimento seguinte (`Model.cpp:378`) | `rr_zone.c` fiel, alimentado a cada dado da cinta com RR: cada intervalo entra uma vez |

## Inclinação, rumo e rugosidade

Legacy: `legacy/source/sensors/fxos.cpp`. Port: `zephyr_app/src/svc/sensors/tilt.c`, no serviço de sensores, testado por `test_tilt`.

| Item | Legacy | Port |
|---|---|---|
| Amostragem | FXOS8700 em modo híbrido a 50 Hz (`fxos.cpp:600`), ±4 g (`:484`) | acelerômetro pela API de sensores do Zephyr a 50 Hz, em m/s² |
| Janela | média de 50 amostras, 1 s (`MAX_ACCEL_AVG_COUNT`, `:72`, `:741-758`) | igual |
| Rugosidade | desvio médio absoluto de cada eixo na janela, em contagens (`:761-766`) | igual, convertida para contagens de ±4 g (2048 por g) para os números da tela baterem com os do legacy; o quarto valor, do barômetro (`baro.getRoughness()`), ainda não foi portado |
| Inclinação e rolagem | `atan2f` sobre os eixos da V11 | equações do AN4248 da Freescale sobre os eixos da placa (X à frente, Y à esquerda, Z para cima); na placa nova, o BMI270 já está nesses eixos e o MMC5603NJ fica 90° girado dele: o `mag-axes` e o `mag-flip` do nó `zephyr,user` da placa dizem a troca, e o `tilt_axes_map` leva a leitura aos eixos do corpo (X = −Y do sensor, Y = X do sensor) antes do rumo; conferido nas fichas e no cobre em 2026-12-09, não testado na placa |
| Rumo | magnetômetro médio menos os offsets da calibração (`:776-777`), `atan2f` sem compensação da inclinação (`:815-821`) | AN4248, eq. 22, com a inclinação e a rolagem da janela, sobre o magnetômetro menos os offsets da [calibração](#calibração-da-bússola), nos três eixos |

### Calibração da bússola

Legacy: `legacy/source/sensors/fxos.cpp:245-341`, com a carga no boot em `:685-705` e o uso em `:776-778`. Port: `zephyr_app/src/model/mag_cal.c`, que a thread de sensores (`src/svc/sensors/sensors_svc.c`) alimenta, testado por `test_mag_cal`, desde 2026-12-10. Não testado na placa.

O ferro perto do magnetômetro (bateria, parafusos, buzzer) soma um campo que gira junto com o aparelho e puxa o rumo para ele: o offset de ferro duro. O ciclista pede a calibração no menu Ajustes (Calibrar bússola) ou com `$DWN,18` e gira o aparelho em todas as direções por um minuto. A cada segundo, a calibração guarda a menor e a maior leitura de cada eixo; o meio das duas é o offset do eixo.

```mermaid
stateDiagram-v2
    [*] --> Parada
    Parada --> Girando: menu ou $DWN,18
    Girando --> Girando: leituras 1 a 60, ou um pedido novo, que recomeça
    Girando --> Passou: leitura 61, os três eixos varreram mais de 10 µT
    Girando --> Falhou: leitura 61, algum eixo varreu 10 µT ou menos
    Passou --> Parada: offsets em vigor na hora e gravados pelo modelo
    Falhou --> Parada: os offsets de antes continuam
```

| Item | Legacy | Port |
|---|---|---|
| Pedido | `$DWN,18` (`legacy/source/model/Model.cpp:198-199`) | o mesmo `$DWN,18` (`src/app/app_cmd.c`) e o menu Ajustes, Calibrar bússola; a thread de sensores recebe `APP_CMD_CALIB_COMPASS` |
| Começo | a menor e a maior valem a última leitura (`fxos.cpp:330-336`) | igual; sem leitura anterior, valem a primeira do ciclo |
| Fim | na 61ª leitura: `FXOS_MEAS_CAL_LIM_IDX` vale 60 (`legacy/source/parameters.h:31`) e o teste é `> 60` (`fxos.cpp:279`) | igual, uma leitura por segundo |
| Critério | cada eixo varre mais de 100 contagens de 0,1 µT, 10 µT (`:280`) | igual; a API de sensores do Zephyr dá gauss, e um gauss são 1000 contagens |
| Offset | `(max + min) / 2` em contagens, com divisão inteira (`:273-275`) | o mesmo meio, arredondado à contagem mais próxima |
| Durante o ciclo | os offsets mudam a cada leitura, e um ciclo que falha os deixa mudados (`:273-275`, `:307-321`) | o rumo usa os offsets em vigor até um ciclo passar; um ciclo que falha não muda nada |
| Gravação | o campo `mag_cal` das configurações, com `is_present` em `0xCF` (`:293-300`) | o mesmo campo (`mag_cal_t`), com o marcador `MAG_CAL_PRESENT_ID` em `0xCAFE`, gravado pela thread do modelo, a única que escreve as configurações, quando chega o canal `chan_mag_cal`; o marcador diferente não pesa, porque o port não lê as configurações gravadas pelo legacy |
| Boot sem calibração gravada | calibra sozinho, com a menor e a maior em 0 (`:105-115`, `:694-700`) | espera o pedido |
| Uso | subtrai X e Y (`:776-778`) | subtrai os três eixos, nos eixos do próprio sensor, antes do mapa de montagem: o rumo compensado pelo AN4248 usa Z |
| Avisos | "Calibrating magnetometer..." por 4 s (`:340`); "MG cal OK" ou "MG cal ERROR" com a varredura em contagens, por 8 s (`:288-290`, `:313-315`) | "Gire em todas as direções" por 4 s; "Calibrada" ou "Falhou: gire mais" com a varredura em µT, por 8 s, com o sinal de sucesso ou de falha; sem magnetômetro, "Sem magnetômetro" |
| Ferro doce (a escala de cada eixo) | não mede | não mede |

O boot não calibra sozinho porque o começo em 0 do legacy erra: um eixo que fica sempre do mesmo lado do zero ganha metade do próprio campo como offset, e a sua varredura passa sem giro nenhum (um eixo parado em 40 µT varre de 0 a 40). Com o aparelho parado na mesa, o legacy pode gravar esse offset errado. Pedida pelo ciclista, a calibração começa na leitura de verdade e só conta o giro que ele fizer.

## Fontes de posição

Legacy (`legacy/source/model/Locator.cpp:111-134`): a simulada (`$LOC`) vence e bloqueia as outras por 2 s; o GPS vence e bloqueia por 1,5 s; o LNS (celular via BLE) só é aceito sem fix no pino FIX (`legacy/source/sensors/GPSMGMT.cpp`, `isFix()`). Só uma posição válida do GPS conta: uma época sem fix não renova o `gps_loc` (`Locator.cpp:320-339`). Depois de 5 posições LNS seguidas, envia host aiding (`$PMTK741`) ao GPS (`Locator.cpp:215-217`, `GPSMGMT.cpp:441-479`).

O port tem o árbitro em `src/model/loc_arbiter.c`, e ele **é chamado**: o serviço do modelo alimenta a fonte e escolhe a cada época (`on_fix()` em `src/svc/model/model_svc.c`, com `loc_arbiter_init()` na partida e em cada pedal novo). O `loc_source.c` que este documento citava foi apagado em 2026-09-21, junto com o `locator.c` ([05](05-arquitetura-zephyr.md#módulos)). A fonte do celular chega ao árbitro: `src/rf/ble_lns_client.c` recebe a notificação do LNS e `src/model/lns_parse.c` a interpreta. Não testado com celular nenhum.

Até 2026-12-10 o port alimentava o árbitro com toda época do receptor, com ou sem fix, e passava como fix do receptor o da última posição tomada. Com o receptor ligado e procurando, cada época bloqueava o celular por 1,5 s, e o celular nunca entrava; com o receptor calado, a primeira posição do celular entrava e, como ela tem fix, recusava as seguintes. Corrigido como o legacy:

| O quê | Legacy | Port |
|---|---|---|
| Época do receptor | só a posição válida renova o `gps_loc` (`Locator.cpp:320-339`) | `loc_arbiter_receiver()`: só a época com fix entra como posição |
| Fix do receptor | o pino FIX (`GPSMGMT.cpp`, `isFix()`) | a última época do receptor, por até 6 s (`LOC_ARB_RX_FIX_MS`, `loc_arbiter_rx_fix()`) |
| Estado na barra e na tela do GNSS | o do receptor (`Locator::displayGPS2()`, `Locator.cpp:409-427`) | o da última época do receptor, ou do PC no Zwift; a posição do celular não entra ali |
| Troca para a tela do GNSS | `getLastUpdateAge()` passa de 6 s: a posição mais nova das três fontes, mesmo a recusada (`Locator.cpp:157-163`, `legacy/source/vue/VueCRS.cpp:28`, `VuePRC.cpp:33-34`) | `loc_arbiter_last_age()` passa de 6 s (`src/ui/ui_core.c`); antes, a tela trocava na primeira época sem fix |
| Posição no mapa e gravação | a da fonte escolhida | a última posição tomada, de qualquer fonte, enquanto tem até 6 s; antes, o mapa perdia o ciclista na primeira época sem fix |

**Diferença registrada:** a placa não tem o pino FIX. A última época do receptor faz o papel dele por 6 s, a mesma janela em que a barra de status mostra o fix: um receptor que se cala com fix recusa o celular por 6 s, e não até a máquina de energia agir (10 s para mandar a configuração de novo, 30 s para o RESET_N).

### A posição do celular para o receptor

O legacy manda ao receptor a posição do celular quando toma a quinta seguida, e o port faz o mesmo desde 2026-12-10:

| O quê | Legacy | Port |
|---|---|---|
| Quando | `if (5 == ++m_nb_nrf_pos)` a cada posição do celular tomada (`Locator.cpp:215-217`); uma posição do receptor zera a conta (`Locator.cpp:234`), e uma do PC, ou nenhuma, a deixa como está | `loc_arbiter_pick()` conta e `loc_arbiter_aid_due()` diz se a última escolha foi a quinta (`src/model/loc_arbiter.c`); o modelo publica a posição no `chan_gnss_aid` |
| Mensagem | `$PMTK741` com latitude, longitude, altitude, data e hora do celular (`GPSMGMT.cpp:441-479`) | `UBX-MGA-INI-POS_LLH` com latitude, longitude e altura do celular e 10 km de precisão (`ublox_m10_aid_position()`), só ao receptor acordado e configurado |
| Aviso | "EPO: Host aiding sent" por 5 s, ao mandar (`GPSMGMT.cpp:478`) | "Posicao do celular enviada" por 5 s, quando o receptor responde `UBX-MGA-ACK-DATA0` dizendo que usou |

**Diferenças registradas:**

- A hora do celular não vai. O MediaTek pedia a posição e a hora na mesma sentença; o F10 guarda a hora no RTC, que o `V_BCKP` segura a partir da bateria ([14](14-hardware-placa-nova.md)), e a hora do host serve ao receptor sem RTC (manual de integração 3.10.2) e às órbitas do AssistNow Offline (3.12.3.2), que o port não tem. Só com a bateria a zero o receptor perde a hora, e com ela as efemérides; e com o relógio do celular errado, uma hora dada com precisão de segundos faria o receptor ir pior do que sem ela (ficha do F10, 3.12.8.3).
- A precisão vai em 10 km. O celular dá uma posição bem melhor, mas a altura pode faltar e ir como 0 m, como no legacy, em estradas que passam de 5 km de altitude; e uma posição fora da precisão dada também faria o receptor ir pior (ficha, 3.12.8.2). Para achar os satélites, o receptor não perde nada: visto de 10 km ao lado, um satélite a 20 000 km de altura fica no mesmo lugar do céu a poucos centésimos de grau.
- O aviso espera a resposta do receptor (`CFG-NAVSPG-ACKAIDING` ligado na configuração); o legacy avisava ao mandar, sem esperar resposta.
- A conta para em 65 535. O `uint16_t` do legacy dá a volta e mandaria a posição de novo depois de mais 65 536 posições do celular, umas 18 h a uma por segundo.
- Só o F10 recebe a posição. O M10N do mesmo encaixe espera a sua ficha ser conferida, como no AssistNow Autonomous.

Não testado na placa nem com celular.

### A posição do PC no Zwift

No Zwift o legacy roda o laço do CRS com a posição do PC (`legacy/source/model/BoucleZwift.h:38-40`), e o port faz o mesmo desde 2026-12-10:

| O quê | Legacy | Port |
|---|---|---|
| Sentença | `$LOC` volta só no quinto termo (`libraries/VParser/VParser.cpp:148-163`); o checksum é somado e nunca conferido | `src/model/cmd_parser.c`: os cinco termos, nenhum vazio, sem conferir o checksum |
| Hora | a última hora do GPS mais o `secj` do `$LOC`, na data do GPS (`legacy/source/Model.cpp:133-135`); passa de 86400 depois da meia-noite | `on_fix()` em `src/svc/model/model_svc.c`, com a hora do receptor guardada à parte; o FIT aceita o `secj` acima de 86400 |
| Fonte | no Zwift só a do PC; fora dele a do PC é ignorada (`legacy/source/model/BoucleCRS.cpp:80-98`) | o mesmo, depois do árbitro, que ainda dá 2 s de prioridade à do PC |
| Ponto | `addNewSIMPoint()`: velocidade vertical = altitude − altitude anterior, altitude tomada como exata, sem barômetro nem Kalman, subida com a histerese (`legacy/source/model/Attitude.cpp:538-550`, `filterElevation()`) | `attitude_update_sim()` em `src/model/attitude.c`, com a distância, o tempo ativo, a potência e o retrato do FDIR do receptor |
| Pedal | `attitude.reset()` ao entrar e ao sair (`legacy/source/model/BoucleZwift.h:23-36`) | a máquina de modos pede um pedal novo nas duas pontas: fecha a atividade e o FIT, zera a atitude, a atividade, os números da sessão e o treino ([16](16-arquitetura-firmware.md#modo)) |
| Tela e desligamento | páginas do CRS (`legacy/source/vue/Menuable.cpp:41`); cada ponto do PC reinicia os 15 min (`legacy/source/model/BoucleCRS.cpp:197`) | `src/ui/ui_core.c` e `src/svc/power/sys_fsm.c` |

**Diferenças registradas:**

- Um termo vazio joga a posição fora. O legacy guardava nele o valor da sentença anterior; com a memória zerada a cada sentença, o port poria a latitude em zero ou a altitude no nível do mar.
- O primeiro ponto depois do reset tem velocidade vertical zero. O legacy dava a altitude inteira (a anterior era zero) por uma época; a potência dele não usava esse ponto, mas a tela mostrava a velocidade vertical.
- O reset da atitude deixa o registro da última falha. A função do port o apagava, o que não fazia mal enquanto ninguém a chamava; o legacy não mexe no `m_app_error`.
- O registro em texto de 15 m recomeça quando a distância volta: o do legacy morava na atitude e voltava com ela (`m_last_save_dist`); o do port mora no armazenamento e guardava a distância do pedal anterior.
- O treino não manda no rolo no Zwift: no legacy não há treino, e no Zwift quem comanda o rolo é o PC.

Não testado com PC: o `LNS.js` depende do tráfego do Zwift, criptografado desde 2022 ([12](12-ferramentas-testes.md)).

### Do MAX-F10S (placa nova)

- Uma época por segundo em `UBX-NAV-PVT`: posição em 1e-7 grau, altitude sobre o nível do mar em mm, velocidade 2D em mm/s, rumo em 1e-5 grau e `numSV`. O port converte para as unidades do Zephyr (nanograus, mm, mm/s, milésimos de grau) no driver, e o serviço para as do modelo.
- **Diferença registrada:** o `hdop` publicado é o **pDOP** do `UBX-NAV-PVT` (escala 0,01, multiplicado por 10 para os milésimos da API do Zephyr). O legacy lia o HDOP do `$GPGSA` (`legacy/source/model/Locator.cpp:24`) e não o usava em conta nenhuma; aqui ele só alimenta o serviço de localização do BLE. O horizontal exato pediria o `UBX-NAV-DOP`, uma mensagem a mais por época.
- A hora só sai do receptor quando `valid` traz data **e** hora (bits 0 e 1); sem isso o campo de hora vai zerado e o modelo não usa.
- O fix vale quando `gnssFixOK` está ligado, `invalidLlh` desligado e o tipo é 2D ou 3D; morto por estimativa (`dead reckoning`) vira "fix estimado" e não conta como posição válida no serviço.
- **Banda dupla.** O F10S recebe L1 e L5 ao mesmo tempo e não faz banda única. A precisão de referência passa de 1,5 m para 1 m de CEP, e o ganho vem do código do L5, dez vezes mais rápido, contra o multipercurso.
- **GPS L5 pré-operacional.** A constelação GPS ainda transmite o L5 marcado como não saudável, e o receptor o deixa fora da solução por padrão (ficha do MAX-F10S, 1.1). Esses satélites **aparecem** no `UBX-NAV-SAT`, para a tela de satélites, mas não entram no `numSV` do `UBX-NAV-PVT`, que conta só os usados na solução: a tela pode mostrar mais pontos do que o número de satélites do fix. O ganho de banda dupla hoje vem de Galileo E5a, BeiDou B2a e QZSS L5, todos operacionais.
- O `UBX-NAV-SAT` traz 8 + 12 bytes **por satélite**, não por sinal (UBX-23002975 R02, 3.14.13.1): a banda dupla não dobra a mensagem.
- O `psmState` do `UBX-NAV-PVT` só tem significado no M10, que tem o LEAP; no F10S ele fica sempre em "power save off".

## Recuperação de falha (FDIR)

`legacy/source/model/Attitude.cpp:393-417` e `:480-481`; port em `crash_recovery.c` e `attitude.c` (`test_crash_recovery`).

| Passo | Legacy | Port |
|---|---|---|
| Gravar | a cada 15 m, copia `att` inteira e calcula CRC-8 | igual (o instantâneo da distância manda), com posição, data, distância, subida, pontos, segundos ativos e recorde |
| Restaurar | ao inicializar a referência do nível do mar (depois de 15 pontos), se o CRC bate **e** a data é a mesma | igual |
| Uma vez | zera o CRC depois de restaurar | zera o bloco e marca 0xFF no CRC (o CRC-8 de um bloco de zeros é zero) |
| Avisar | notificação "FDIR / Attitude restored" | `app_notify("FDIR", "Atitude restaurada", ...)` pelo serviço do modelo |
| O passeio novo | não existe: o log de texto do dia segue com os números restaurados | a tela e o log de texto seguem como no legacy; o passeio que começou no boot, com as voltas, o FIT, o treino e os alertas, não conta o que volta: no aviso do FDIR, o serviço do modelo chama `activity_rebase()` e a atividade passa a contar a partir da distância e da subida restauradas (`src/svc/model/model_svc.c`, `on_fix()`). O arquivo do passeio cortado foi fechado na montagem ([09](09-armazenamento-usb.md#arquivo-da-atividade-em-fit)). Até 2026-12-11 o salto entrava: um passeio retomado aos 25 km fechava uma volta automática de 25 km num segundo, e os pontos do FIT pulavam 25 km. No mesmo dia, o treino passou a medir os passos na distância do passeio também na partida e no que falta na tela: até então `APP_CMD_WORKOUT_START` guardava a distância do modelo (`attitude_get_distance()`), e o passo por distância, que corre na do passeio, ficava 25 km atrás e não terminava |
| Causa do reset | não lê: nada em `legacy/` nem em `libraries/` toca o `RESETREAS` | `hwinfo` lido uma vez no boot, pelo `main()`, e guardado: a leitura limpa o registrador. Até 2026-12-10 o `attitude_init()` lia de novo, guardava um power-on no lugar da causa verdadeira e contava o boot duas vezes |

## Bateria

- Legacy (`libraries/utils/utils.c:290-312`, `percentageBatt`): compensa a queda na resistência interna (0,273 Ω) e usa um polinômio cúbico entre 3,78 e 4,2 V e `10^−11,4·V^22,315` entre 3,2 e 3,78 V.
- Port (placa nova): a carga é o `RepSOC` do MAX17262 (ModelGauge m5 EZ: modelo da célula mais contagem de carga), lido pela API de fuel gauge do Zephyr com o driver próprio de `zephyr_app/modules/gnss_drivers` (as unidades da ficha, tabela 2, em `max17262_regs.h`, com `test_max17262`). O medidor declara 0 % na tensão de vazio (`VEmpty`, 3,3 V, o valor de fábrica). Sem medidor (o alvo da V3, cujo STC3100 não tem driver no Zephyr), a tela não mostra bateria.
- Bateria fraca e crítica (`src/svc/power/battery.c`, `test_battery`), novas: o legacy não tem regra de bateria baixa. Uma notificação ao chegar a 10 % descarregando, outra só depois de subir a 15 %; a 0 % descarregando, a máquina de sistema grava e desliga. Carregando (VBUS ou corrente média positiva, como a do painel), nunca é crítica.
- STC3100 (os dois): V = raw·2,44 mV, I = raw·11,77 µV/Rs, Q = raw·6,7 µVh/Rs, T = raw·0,125 °C, com Rs = 100 mΩ no código. O esquema da V3 mostra R15 = 20 mΩ: se for esse o valor montado, corrente e carga ficam 5 vezes menores que o real.

## Formatação dos números

Legacy: `legacy/source/vue/Screenutils.cpp` (`_fmkstr`, `_secjmkstr`) e `legacy/source/vue/Vue.cpp` (`cadran`, `cadranH`). Port, na interface nova: `zephyr_app/src/ui/ui_fmt.c`, testado por `test_ui_fmt` contra a transcrição do legacy em `zephyr_app/tests/host/support/legacy_ref.h`.

| Regra | Legacy | Port |
|---|---|---|
| Casas decimais | truncadas dígito a dígito em `float`: 0,21 vira `0.20` e 23,4 vira `23.39` | igual |
| Separador decimal | ponto | igual |
| Valor absoluto acima de 100000 | `---` | igual |
| Negativo entre −1 e 0 | o sinal fica (`-0.5`) | igual |
| NaN | `(int)NaN`, comportamento indefinido em C | `---` |
| Hora do dia ou tempo decorrido | `HH:MM:SS`; de 24 h em diante, ` --:--:--`, com um espaço na frente | igual, mas `--:--:--` sem o espaço |
| Texto do `cadran` | `---` acima de 6 caracteres | igual |
| Texto do `cadranH` | `-----` acima de 9 caracteres | igual |
