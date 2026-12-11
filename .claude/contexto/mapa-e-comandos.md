# Mapa do repositório e comandos

Saiu do [`CLAUDE.md`](../../CLAUDE.md) em 2026-10-16 (eram as seções 3 e 4); os comandos do dia a dia continuam lá.

## Mapa do repositório

```mermaid
flowchart TB
    ROOT["gnss_bike_computer/"]
    ROOT --> ZA["zephyr_app/"]
    ZA --> ZS["src/ e include/<br/>app · svc (serviços) · model · rf · ui"]
    ZA --> ZB["boards/gnss/gnssbike/ (a placa do projeto)<br/>boards/&lt;placa&gt;.overlay e .conf<br/>nRF54LM20 DK e nRF52840 DK (fora de uso)"]
    ZA --> ZT["tests/host/<br/>Unity + CTest, shims e falsos<br/>tests/ui/: renderizador de telas"]
    ZA --> ZC["CMakeLists.txt · prj.conf · ant.conf · sysbuild.conf<br/>modules/ant_ncs33_compat · modules/gnss_drivers"]
    ROOT --> LEG["legacy/ · libraries/<br/>stravaV10 original"]
    ROOT --> TOOLS["tools/fw · tools/docs · tools/ui<br/>tools/TDD · TDDW · zpm · MMD · jumper"]
    ROOT --> DOCS["docs/01 a 19 · img (telas, hardware) · historico"]
    ROOT --> HW["hardware/ (Eagle da V3)<br/>hardware_gnssbike/: docs 01 a 10 · cad (KiCad, geradores, dry run da placa)<br/>esquematico e placa (PDF, SVG) · caixa (scripts, PDF, STL, dry run) · datasheets"]
    ROOT --> AI["CLAUDE.md · AGENTS.md · .claude/skills/ · .claude/contexto/"]
    ROOT --> BAT["*.bat da raiz"]
```

## Comandos

| Tarefa | Comando (Git Bash, na raiz) |
|---|---|
| Build incremental / do zero (nRF54LM20 DK, o alvo) | `bash tools/fw/fw.sh build` / `bash tools/fw/fw.sh build pristine` |
| Build para a placa própria | `BOARD=gnssbike/nrf54lm20a/cpuapp BUILD_DIR=zephyr_app/build_custom bash tools/fw/fw.sh build` |
| Conferir o mapa de pinos da placa própria | `python tools/fw/board_check.py` |
| Build para o nRF52840 DK (não é mais usado) | `BOARD=nrf52840dk/nrf52840 bash tools/fw/fw.sh build` |
| Build da placa própria para a tela Sharp | `TELA=sharp BOARD=gnssbike/nrf54lm20a/cpuapp BUILD_DIR=zephyr_app/build_custom bash tools/fw/fw.sh build pristine` |
| Build com ANT (add-on em `C:\ncs\sdk-ant`) | `ANT=1 bash tools/fw/fw.sh build pristine` |
| Chave do MCUboot (fora do repositório) | `~/.gnssbike/mcuboot-ed25519.pem`, ou `MCUBOOT_KEY=<caminho>` antes do build |
| Gravar no DK (apaga tudo / mantém settings) | `bash tools/fw/fw.sh flash` / `bash tools/fw/fw.sh flash keep` |
| Desbloquear chip | `bash tools/fw/fw.sh recover` |
| Placas conectadas | `bash tools/fw/fw.sh devices` |
| Memória e maiores símbolos | `bash tools/fw/fw.sh size` |
| Testes de host | `bash tools/fw/host_tests.sh` (61 conjuntos, 1006 casos) |
| Os mesmos testes no Linux, com ASan, UBSan, Valgrind, cobertura e cppcheck 2.13 | `bash tools/fw/container/remote_check.sh` (servidor e chave em `.claude/local/servidor-linux.env`) |
| Telas da interface no PC (LVGL) | `python tools/ui/render_screens.py` (44 quadros, 2 temas cada, gera `docs/img/telas-lvgl/` e `docs/telas/`) |
| Converter um percurso do Strava para o formato do projeto | `python tools/route_convert.py entrada.gpx saida.RTE` (e `--selftest`) |
| Cadeia da placa nova (ordem e intérpretes nas armadilhas) | `python hardware_gnssbike/cad/make_pcb.py` → `route.py` → `acabar.py` → `"D:/KiCAD/bin/python.exe" hardware_gnssbike/cad/fill_zones.py` → `check_pcb.py --como-esta` → `dry_run_pcb.py` → `make_3d.py` → `make_2d.py` → `montagem.py`; a impedância das linhas na pilha do fabricante: `python hardware_gnssbike/cad/impedancia.py`; os arquivos da JLCPCB (Gerber, furação, BOM e CPL por tela, em `hardware_gnssbike/fabricacao/`, fora do git): `python hardware_gnssbike/cad/make_fab.py`; o pedido na Mouser e as planilhas da LCSC e da DigiKey, para comparar, em `fabricacao/mouser/` (chave em `.claude/local/mouser_api_key`, fora do git); um modelo 3D novo (STEP em `cad/3d/real/`) entra na placa roteada por `python hardware_gnssbike/cad/aplicar_modelos.py`, nunca pelo `make_pcb.py`, que desfaria o roteamento: `python hardware_gnssbike/cad/mouser.py jdi 2`; o pedido na LCSC e na DigiKey, o que o dono compra, em `fabricacao/` (credenciais da DigiKey em `.claude/local/digikey_api.json`, fora do git): `python hardware_gnssbike/cad/lcsc_digikey.py jdi 5 lcsc` |
| Caixa montada em sólidos (CadQuery: 19 regras, os STL, STEP e DXF para imprimir só se todas passarem; cerca de 10 min) | `F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/caixa_cad.py` (o venv do dono com CadQuery 2.8; o `fitz` entra como módulo vazio) |
| Peças de prova do primeiro pedido (mesmo venv: os machos do encaixe, a caixinha da junta e o teclado de TPU, em `hardware_gnssbike/caixa/cupons/`; cerca de 2 min) | `F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/cupons.py` |
| Montagem animada (VTK, mesmo venv: o GIF e um quadro por passo em `docs/img/hardware/montagem/`; `--teste` só alguns quadros em `build/anim/`) | `F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/animacao.py` |
| Vitrine do README (VTK, mesmo venv: as 44 telas no aparelho de frente, `docs/img/vitrine/vitrine.gif`; `--teste`, `--reusar`, `--so-gif`) | `F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/vitrine.py` |
| Comparativo em escala com os comerciais (depois da vitrine; `--tabela` escreve a tabela do README) | `F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I hardware_gnssbike/caixa/comparativo.py` |
| Dry run e desenho da caixa (depois da cadeia da placa) | `python hardware_gnssbike/caixa/dry_run_caixa.py` e `python hardware_gnssbike/caixa/make_caixa.py` (PDF e STL em `caixa/`, vistas em `docs/img/hardware/`) |
| Material da revisão do esquemático (cópia do projeto, netlist, PDF, ERC completo, DRC com paridade, resumos) | `python tools/review/prepare.py` (em `.claude/reviews/<data>-esquematico/`, fora do git) |
| Diagramas e links da documentação | `python tools/docs/mermaid_check.py` e `python tools/docs/links_check.py` |
| Ambiente do NCS no shell | `source tools/fw/ncs_env.sh` |

Equivalentes no `cmd`: `build.bat [pristine]`, `flash.bat [keep]`, `recover.bat`, `serial.bat COMx`. Variáveis: `BUILD_DIR`, `NRF_SERIAL`, `NCS_VERSION`, `NCS_TOOLCHAIN`, `NOPAUSE`.
