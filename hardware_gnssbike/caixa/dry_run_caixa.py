#!/usr/bin/env python3
"""The case's dry run: does everything the case has to have exist, fit and
land where the board needs it? Measured on make_caixa.Caixa - the same
numbers that draw the PDF, the PNG views and the STL - against the board
file, its footprints' courtyards, heights and faces.

The owner asked for it on 2026-09-26: posts, holes, room; the cell, the
solar modules, the board, the USB-C and its door, the light sensor, the
cradle for an external GNSS antenna, the fixings of the side panels when
the lid closes. Every rule prints ok, FALHA or "nao medido", with the
number it measured, and a rule that finds nothing to measure FAILS saying
so - the lesson of the board's own dry run.

Run: python hardware_gnssbike/caixa/dry_run_caixa.py (it reads the placed
board, cad/gnssbike.kicad_pcb, through make_caixa.py in this folder)
Exit code 1 when a rule fails.
"""

from __future__ import annotations

import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import make_caixa as C   # noqa: E402

FOLGA_TAMPA = 0.3        # air between a part's top and the lid's underside
FOLGA_CELULA = 0.3       # air between a back part and the cell
FOLGA_GERAL = 0.5
DIST_PARAFUSO_ANTENA = 8.0
COBERTURA_SOBREPOSICAO = 0.8
# the cradle's lip and the board's top edge: 0,4 since 2026-10-27, when the
# owner moved the cradle 0,5 off the far wall, which leans in over it
FOLGA_BERCO = 0.3


def _cruza(a, b, folga=0.0) -> bool:
    return (a[2] + folga > b[0] and b[2] + folga > a[0]
            and a[3] + folga > b[1] and b[3] + folga > a[1])


def _dentro(a, b, margem=0.0) -> bool:
    """Is rectangle a inside rectangle b by at least `margem`?"""
    return (a[0] >= b[0] + margem - 1e-9 and a[1] >= b[1] + margem - 1e-9
            and a[2] <= b[2] - margem + 1e-9 and a[3] <= b[3] - margem + 1e-9)


def _dist_seg(p, a, b) -> float:
    """Distance from point p to segment a-b, in the (x, z) plane."""
    vx, vy = b[0] - a[0], b[1] - a[1]
    ll = vx * vx + vy * vy
    if ll < 1e-18:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = max(0.0, min(1.0, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / ll))
    return math.hypot(p[0] - (a[0] + t * vx), p[1] - (a[1] + t * vy))


def _x_max_em_z(pol, z) -> float:
    """The largest x where the horizontal line at height z crosses the
    polygon's edges (the polygon is in (x, z)); -inf when it does not."""
    best = -float("inf")
    n = len(pol)
    for k in range(n):
        (x0, z0), (x1, z1) = pol[k], pol[(k + 1) % n]
        if abs(z1 - z0) < 1e-12:
            if abs(z - z0) < 1e-9:
                best = max(best, x0, x1)
            continue
        t = (z - z0) / (z1 - z0)
        if -1e-9 <= t <= 1 + 1e-9:
            best = max(best, x0 + t * (x1 - x0))
    return best


def teto(cx: C.Caixa, r) -> float:
    """The lid's underside over a plan rectangle: the plate's, or lower
    where the keypad's frame (under its sheet, since 2026-12-09) or the
    facet's pockets' floor hangs under it. The frame's light channels come
    down to 0,3 over what is under them by construction, and the solids'
    rules (caixa_cad CC3) measure them."""
    z = C.TAMPA_Z0
    for m in cx.mantas:
        if _cruza(r, m):
            z = min(z, C.Z_QUADRO0)
    if _cruza(r, cx.cobertura_faceta):
        z = min(z, C.T_C + C.FACETA_SOBE - C.COBERTURA_ESP - C.MODULO_BOLSO - C.FACETA_FUNDO)
    return z


class Relatorio:
    def __init__(self):
        self.linhas: list[tuple[str, str, str]] = []

    def ok(self, regra, texto):
        self.linhas.append(("ok", regra, texto))

    def falha(self, regra, texto):
        self.linhas.append(("FALHA", regra, texto))

    def nao_medido(self, regra, texto):
        self.linhas.append(("nao medido", regra, texto))

    def imprimir(self) -> int:
        for estado, regra, texto in self.linhas:
            print(f"  {estado:<10} {regra}: {texto}")
        n_ok = sum(1 for e, _r, _t in self.linhas if e == "ok")
        n_f = sum(1 for e, _r, _t in self.linhas if e == "FALHA")
        n_n = sum(1 for e, _r, _t in self.linhas if e == "nao medido")
        print(f"\n{n_ok} regras medidas e cumpridas, {n_f} violadas, {n_n} nao medidas")
        return 1 if n_f else 0


def regras(cx: C.Caixa, r: Relatorio) -> None:
    pecas = cx.pecas
    frente = {k: v for k, v in pecas.items() if not v["atras"]}
    verso = {k: v for k, v in pecas.items() if v["atras"]}
    if not pecas:
        r.falha("CX0", "nenhuma peca lida da placa: nada para medir")
        return

    # ---- CX1: room under the lid, outside the display: under the plate,
    # its pads and the facet's pockets' floor (since 2026-10-27)
    altos, folgas = [], []
    for ref, p in frente.items():
        cima = C.PLACA_Z1 + p["altura"]
        z = teto(cx, C.caixa_na_caixa(p))
        folgas.append((z - cima, ref))
        if cima > z - FOLGA_TAMPA + 1e-9:
            altos.append(f"{ref} chega a z {cima:.2f} ({p['altura']:g} mm) contra a tampa em {z:.2f}")
    if altos:
        r.falha("CX1", f"{len(altos)} pecas da frente batem na tampa ou ficam a menos de {FOLGA_TAMPA} mm dela: " + "; ".join(altos))
    else:
        menor = min(folgas)
        r.ok("CX1", f"toda peca da frente fica a pelo menos {FOLGA_TAMPA} mm da tampa, das almofadas e do fundo da faceta; "
                    f"a mais perto e {menor[1]}, a {menor[0]:.2f} mm")

    # ---- CX2: the back, over the cell and over the floor
    cel = cx.celula
    ruins = []
    for ref, p in verso.items():
        cx0, cy0, cx1, cy1 = C.caixa_na_caixa(p)
        base = C.PLACA_Z0 - p["altura"]
        if _cruza((cx0, cy0, cx1, cy1), cel):
            if base < C.CELULA_Z1 + FOLGA_CELULA - 1e-9:
                ruins.append(f"{ref} desce a z {base:.2f} sobre a celula, que vai ate {C.CELULA_Z1:g} (folga {FOLGA_CELULA})")
        elif base < C.FUNDO + FOLGA_GERAL - 1e-9:
            ruins.append(f"{ref} desce a z {base:.2f} contra o fundo em {C.FUNDO:g}")
    if ruins:
        r.falha("CX2", f"{len(ruins)} pecas do verso sem folga: " + "; ".join(ruins))
    else:
        r.ok("CX2", f"as {len(verso)} pecas do verso ficam a pelo menos {FOLGA_CELULA} mm da celula ou {FOLGA_GERAL} mm do fundo")

    # ---- CX3: under the display (the board's ME2 seen from the case)
    disp = cx.display
    sob = []
    for ref, p in frente.items():
        if _cruza(C.caixa_na_caixa(p), disp) and C.PLACA_Z1 + p["altura"] > C.DISPLAY_Z0 - FOLGA_TAMPA + 1e-9:
            sob.append(f"{ref} {p['altura']:g} mm")
    # the band under the Azumo's back strip (make_dxf.FAIXA_AZUMO), since
    # 2026-10-18: the module is 2,08 thick and the strip stands 2,53 behind
    # it, so it comes down to 0,59 mm over the board; nothing but pads fits
    AZUMO_ESP, AZUMO_BARRA = 2.08, 2.53
    teto_barra = C.DISPLAY_Z1 - AZUMO_ESP - AZUMO_BARRA
    barra = (C.PLACA_X0, C.PLACA_Y0 + C.MD.FAIXA_AZUMO[0], C.PLACA_X0 + C.PLACA_W,
             C.PLACA_Y0 + C.MD.FAIXA_AZUMO[1])
    for ref, p in frente.items():
        if _cruza(C.caixa_na_caixa(p), barra) and C.PLACA_Z1 + p["altura"] > teto_barra - FOLGA_TAMPA + 1e-9:
            sob.append(f"{ref} {p['altura']:g} mm sob a barra do Azumo")
    if sob:
        r.falha("CX3", f"{len(sob)} pecas sob o display passam do teto: " + "; ".join(sob))
    else:
        r.ok("CX3", f"nenhuma peca sob o display passa de {C.DISPLAY_VAO - FOLGA_TAMPA:.1f} mm, e nenhuma "
                    f"sob a barra do Azumo ({teto_barra - C.PLACA_Z1:.2f} mm sobre a placa)")

    # ---- CX4: keys (items 2 to 4 of 2026-12-09): a TPU cap over each
    # switch, TECLA_DESLOC off it away from the display, in a hole of the lid
    # that the keypad's sheet closes from below, its edge clear of the
    # frame's ridge; a nylon pin from the plunger to the sheet, in a guide of
    # the frame, which stands over the switch
    if not cx.teclas:
        r.falha("CX4", "a placa nao tem tecla nenhuma para a tampa alcancar")
    else:
        erros, margens = [], []
        for (sx, sy), (kx, ky) in zip(cx.teclas, cx.capas):
            if abs(kx - sx) > 0.05 or abs(ky - sy - C.TECLA_DESLOC) > 0.05:
                erros.append(f"capa em ({kx:.1f}; {ky:.1f}) fora do lugar: a chave esta em ({sx:.1f}; {sy:.1f})")
        for furo in cx.furos_teclas:
            nome = tuple(round(v, 1) for v in furo)
            if _cruza(furo, cx.janela, 1.0):
                erros.append(f"furo de tecla {nome} a menos de 1 mm da janela")
            mantas = [m for m in cx.mantas if _dentro(furo, m)]
            if not mantas:
                erros.append(f"furo de tecla {nome} fora da manta do teclado")
            else:
                m = mantas[0]
                margens.append(min(furo[0] - m[0], furo[1] - m[1], m[2] - furo[2], m[3] - furo[3]))
        friso = 0.1 + C.FRISO_LARG + 0.1               # the ridge, 0,1 in from the sheet's edge, and 0,1 past it
        if margens and min(margens) < friso - 1e-9:
            erros.append(f"um furo de tecla fica a {min(margens):.2f} mm da borda da manta, onde o friso do quadro "
                         f"aperta (minimo {friso:.1f})")
        pino = C.Z_MANTA - cx.topo_tecla
        ar = C.Z_QUADRO0 - cx.topo_tecla
        if pino < C.PINO_CABECA_ESP + 1.0 - 1e-9:
            erros.append(f"o pino teria {pino:.2f} mm do embolo a manta, menos que a cabeca ({C.PINO_CABECA_ESP:g}) mais 1,0")
        if ar < 0.3 - 1e-9:
            erros.append(f"o quadro passa {ar:.2f} mm sobre o embolo da chave (minimo 0,3)")
        if erros:
            r.falha("CX4", "; ".join(erros))
        else:
            r.ok("CX4", f"{len(cx.teclas)} capas {C.TECLA_DESLOC:g} alem das chaves, longe do display; furos a mais de 1 mm "
                        f"da janela e dentro da manta, a {min(margens):.2f} mm da borda dela (o friso pede {friso:.1f}); pino de "
                        f"{pino:.2f} do embolo a manta, o quadro {ar:.2f} sobre o embolo")

    # ---- CX5: the window and the glass
    d = cx.display
    j = cx.janela
    margens = (j[0] - d[0], j[1] - d[1], d[2] - j[2], d[3] - j[3])
    # 1,0 is what the display gives on its short sides: 61,8 of glass for
    # 59,8 of viewing area; the window is the viewing area, so the tape's
    # land there is that 1,0 (1,9 on the long sides)
    if min(margens) < 1.0 - 1e-9:
        r.falha("CX5", f"a janela deixa so {min(margens):.2f} mm de vidro em volta para a fita (minimo 1,0, o que o display da nos lados curtos)")
    else:
        r.ok("CX5", f"a janela ({j[2] - j[0]:.2f} x {j[3] - j[1]:.2f}) e a area visivel e deixa {min(margens):.2f} mm de vidro nos lados curtos "
                    f"e {max(margens):.2f} nos longos para a fita; vidro {C.T_C - C.DISPLAY_Z1:.1f} mm abaixo da face da tampa")

    # ---- CX6: USB-C, its opening and its TPU plug
    entra = float("nan")
    j101 = pecas.get("J101")
    if not j101:
        r.falha("CX6", "a placa nao tem J101 para a parede ter entalhe")
    else:
        ux0, ux1, uz0, uz1 = cx.usb
        jx = C.PLACA_X0 + j101["x"]
        fim = C.PLACA_Y0 + j101["caixa"][3]
        parede = C.H_C - cx.secao_dentro((uz0 + uz1) / 2)["ye"]   # the lid's end wall leans in
        erros = []
        if abs((ux0 + ux1) / 2 - jx) > 0.5:
            erros.append(f"entalhe descentrado {abs((ux0 + ux1) / 2 - jx):.2f} mm do J101")
        if uz0 > C.PLACA_Z1 - 0.2 + 1e-9 or uz1 < C.PLACA_Z1 + j101["altura"] + 0.2 - 1e-9:
            erros.append(f"entalhe z {uz0:.1f}-{uz1:.1f} nao cobre o receptaculo z {C.PLACA_Z1:.1f}-{C.PLACA_Z1 + j101['altura']:.2f} com 0,2")
        # how deep a cable's overmold goes into the opening to seat: since
        # 2026-10-26 the opening is the overmold's size, through the wall, and
        # the overmold goes in to the mouth (until then a notch kept it out,
        # and the mouth had to stay within 1,0 of the wall's inside); since
        # 2026-12-10 the board sits FOLGA_PLACA off the end wall, so that the
        # lid's tongue passes J101 by 0,3 on its way down (the seal, item 8).
        # Whether each cable's overmold goes that deep is the bench's (CX13)
        boca = C.PLACA_Y0 + j101["fab"][3]
        entra = max(C.H_C - C.secao_fora(z)["ye"] for z in (uz0, uz1)) - boca
        if fim > parede + 1e-9:
            erros.append(f"o J101 entra {fim - parede:.2f} mm na parede")
        cw, ch = C.USB_CAPA
        if ux1 - ux0 < cw + 0.4 - 1e-9 or uz1 - uz0 < ch + 0.4 - 1e-9:
            erros.append(f"a abertura de {ux1 - ux0:.2f} x {uz1 - uz0:.2f} nao passa a capa de um cabo ({cw:g} x {ch:g}) com 0,2 de cada lado")
        # the overmold's square corner against the opening's round one
        ra = C.R_ABERTURA
        canto = ra - math.hypot(ra - (ux1 - ux0 - cw) / 2, ra - (uz1 - uz0 - ch) / 2)
        if canto < 0.15 - 1e-9:
            erros.append(f"o canto da capa de um cabo fica a {canto:.2f} mm do raio da abertura (minimo 0,15)")
        # the plug, flush with the sloped face since 2026-10-27: its body
        # off the receptacle's body (its fab outline, not its courtyard, which
        # reaches 0,46 mm past the body) and pressed as deep as it can go
        folga_corpo = C.TAMPAO_LIVRE
        if abs(boca - cx.boca_usb) > 1e-9 or folga_corpo < 0.2 - 1e-9:
            erros.append(f"o corpo do tampao chega a {folga_corpo:.2f} mm da boca do J101 (minimo 0,2)")
        fundo = min(C.H_C - C.secao_fora(z)["ye"] - (boca + C.TAMPAO_LIVRE) for z in (uz0, uz1))
        if fundo < 0.5 - 1e-9:
            erros.append(f"o tampao entra so {fundo:.2f} mm na abertura (minimo 0,5)")
        for x, y in C.PARAFUSO_TAMPA:
            if abs(y - C.H_C) < 8.0 and ux0 - C.BOSSA_D / 2 - 0.5 < x < ux1 + C.BOSSA_D / 2 + 0.5:
                erros.append(f"a abertura em x {ux0:.1f}-{ux1:.1f} chega na bossa do parafuso em ({x:g}; {y:g})")
        if erros:
            r.falha("CX6", "; ".join(erros))
        else:
            r.ok("CX6", f"abertura de {ux1 - ux0:g} x {uz1 - uz0:.1f} centrada no J101 (a capa de {cw:g} x {ch:g} passa, "
                        f"{canto:.2f} nos cantos), a boca do J101 {parede - fim:.2f} mm para dentro da parede, a capa de um "
                        f"cabo entrando {entra:.2f} na abertura ate ela; tampao rente a face, corpo a "
                        f"{folga_corpo:.2f} mm da boca e pelo menos {fundo:.2f} dentro da abertura, longe das bossas")

    # ---- CX7: what holds the board
    erros = []
    for x, y in cx.furos_sobre_celula:
        erros.append(f"furo M2 da placa em ({x - C.PLACA_X0:g}; {y - C.PLACA_Y0:g}) sobre a celula, sem bossa")
    apoios = [(x, y, C.BOSSA_PLACA_D / 2) for x, y in cx.bossas_placa] + [(x, y, C.PILAR_D / 2) for x, y in cx.pilares]
    for x, y, raio in apoios:
        quad = (x - raio, y - raio, x + raio, y + raio)
        if _cruza(quad, cx.celula, 0.3):
            erros.append(f"apoio em ({x:.1f}; {y:.1f}) entra na celula")
        for ref, p in verso.items():
            if _cruza(quad, C.caixa_na_caixa(p), 0.3):
                erros.append(f"apoio em ({x:.1f}; {y:.1f}) bate em {ref} no verso")
        placa = (C.PLACA_X0, C.PLACA_Y0, C.PLACA_X0 + C.PLACA_W, C.PLACA_Y0 + C.PLACA_H)
        if not _cruza(quad, placa):
            erros.append(f"apoio em ({x:.1f}; {y:.1f}) fora da placa")
    if len(cx.bossas_placa) < 1:
        erros.append("nenhuma bossa com parafuso segura a placa")
    if erros:
        r.falha("CX7", "; ".join(erros))
    else:
        r.ok("CX7", f"{len(cx.bossas_placa)} bossa(s) M2 e {len(cx.pilares)} pilares sob a placa, fora da celula e das pecas do verso")

    # ---- CX8: the lid's screws
    erros = []
    # each boss its own size: the sealed tower's (TORRE_VEDADA, inside the
    # seal since 2026-12-10) is BOSSA_VEDADA_D
    for (x, y), d in zip(C.PARAFUSO_TAMPA, C.BOSSAS_TAMPA_D):
        quad = (x - d / 2, y - d / 2, x + d / 2, y + d / 2)
        placa = (C.PLACA_X0, C.PLACA_Y0, C.PLACA_X0 + C.PLACA_W, C.PLACA_Y0 + C.PLACA_H)
        for nome, cx_r in (("a placa", placa), ("o display", cx.display), ("a celula", cx.celula)):
            if _cruza(quad, cx_r, FOLGA_GERAL):
                erros.append(f"bossa da tampa em ({x:g}; {y:g}) a menos de {FOLGA_GERAL} de {nome}")
        for ref in ("E301", "U201"):
            p = pecas.get(ref)
            if p:
                ax0, ay0, ax1, ay1 = C.caixa_na_caixa(p)
                dx = max(ax0 - x, 0.0, x - ax1)
                dy = max(ay0 - y, 0.0, y - ay1)
                if math.hypot(dx, dy) < DIST_PARAFUSO_ANTENA:
                    erros.append(f"parafuso em ({x:g}; {y:g}) a {math.hypot(dx, dy):.1f} mm de {ref} (minimo {DIST_PARAFUSO_ANTENA})")
    if erros:
        r.falha("CX8", "; ".join(erros))
    else:
        r.ok("CX8", f"as {len(C.PARAFUSO_TAMPA)} bossas da tampa ficam longe da placa, do display, da celula e a mais de "
                    f"{DIST_PARAFUSO_ANTENA} mm das duas antenas")

    # ---- CX9: windows and holes over the parts that need them. Since
    # 2026-12-09 the LEDs' and the light sensor's windows are translucent TPU
    # in the keypad's sheet, each over a light channel of the frame
    erros = []
    for ref, nome in (("D601", "janela do LED"), ("D103", "janela do LED de carga"),
                      ("D104", "janela do LED de erro da carga"), ("U505", "janela do sensor de luz")):
        p = pecas.get(ref)
        jan = cx.janelas.get(ref)
        if not p:
            erros.append(f"{ref} nao esta na placa")
        elif jan is None:
            erros.append(f"{ref} sem {nome}: esta {'no verso' if p['atras'] else 'sob o display'}")
        else:
            jx, jy, d = jan
            caixa = (jx - d / 2, jy - d / 2, jx + d / 2, jy + d / 2)
            if math.hypot(jx - (C.PLACA_X0 + p["x"]), jy - (C.PLACA_Y0 + p["y"])) > 0.05:
                erros.append(f"{nome} descentrada")
            if _cruza(caixa, cx.janela):
                erros.append(f"{nome} entra na janela do display")
            if not any(_dentro(caixa, m, C.JANELA_MARGEM - 1e-6) for m in cx.mantas):
                erros.append(f"{nome} sem {C.JANELA_MARGEM:g} mm de manta em volta")
    if "U505" in cx.janelas and cx.janelas["U505"][2] < 2.5 - 1e-9:
        erros.append("a janela do sensor de luz tem menos de 2,5 mm")
    ls = pecas.get("LS601")
    if ls:
        cb = C.caixa_na_caixa(ls)
        furos_som = [f for f in cx.furos_fundo if _dentro(f, cb)]
        if ls["atras"] and len(furos_som) < 3:
            erros.append(f"so {len(furos_som)} furo(s) de som sob o buzzer")
        elif not ls["atras"]:
            erros.append("o buzzer esta na frente: os furos de som no fundo nao servem")
    baro = pecas.get("U502")
    if baro:
        cb = C.caixa_na_caixa(baro)
        if baro["atras"] and not any(_dentro(f, cb) for f in cx.furos_fundo):
            erros.append("sem respiro sob o barometro")
        elif not baro["atras"]:
            erros.append("o barometro esta na frente: o respiro no fundo nao serve")
    if erros:
        r.falha("CX9", "; ".join(erros))
    else:
        r.ok("CX9", f"as janelas translucidas de D601, D103, D104 e U505 centradas nas pecas, fora da janela do display, com "
                    f"{C.JANELA_MARGEM:g} mm de manta em volta, a do sensor com {cx.janelas['U505'][2]:g} mm; "
                    "3 furos de som sob o buzzer; respiro sob o barometro")

    # ---- CX10: the solar modules, their pockets, cover and wire passages,
    # measured on the facet's rectangles. Since 2026-12-09 only the facet's
    # two (the owner's item 5): the bevel's four went, and with them their
    # pockets in the slope.
    erros = []
    precisa = (C.MODULO_W + 2 * C.MODULO_FOLGA, C.MODULO_H + 2 * C.MODULO_FOLGA_L)
    if not cx.bolsos_faceta:
        erros.append("sem bolso de modulo para medir")
    # the module's datasheet gives +-0,3: the pocket takes the largest one
    # with 0,1 a side for the print, and its depth the thickest on its tape
    if C.MODULO_FOLGA < C.MODULO_TOL + 0.1 - 1e-9 or C.MODULO_FOLGA_L < C.MODULO_TOL - 1e-9:
        erros.append(f"folga de {C.MODULO_FOLGA:g} ao longo e {C.MODULO_FOLGA_L:g} atraves do modulo, para uma tolerancia de "
                     f"{C.MODULO_TOL:g} (minimo {C.MODULO_TOL + 0.1:.1f} e {C.MODULO_TOL:g})")
    bolso_min = C.MODULO_ESP + C.MODULO_TOL + C.MODULO_FITA + 0.1
    for b in cx.bolsos_faceta:
        if b[2] - b[0] < precisa[0] - 1e-9 or b[3] - b[1] < precisa[1] - 1e-9:
            erros.append(f"bolso da faceta {b[2] - b[0]:.1f} x {b[3] - b[1]:.1f} menor que o modulo com folga {precisa[0]:.1f} x {precisa[1]:.1f}")
        if not _dentro(b, cx.cobertura_faceta, COBERTURA_SOBREPOSICAO):
            erros.append(f"a cobertura da faceta nao sobra {COBERTURA_SOBREPOSICAO} mm em volta de um bolso")
        # one passage under each end pad (the pads are the module's last
        # 2,0 mm at each end), wide enough for the joint to drop into
        for ponta in (b[0] + C.MODULO_FOLGA, b[2] - C.MODULO_FOLGA - 2.0):
            sob = [f for f in cx.furos_fio if _dentro(f, b)
                   and ponta - 1e-6 <= (f[0] + f[2]) / 2 <= ponta + 2.0 + 1e-6]
            if not sob:
                erros.append(f"bolso da faceta sem passagem de fio sob o terminal em x {ponta:.1f}-{ponta + 2.0:.1f}")
            elif min(sob[0][2] - sob[0][0], sob[0][3] - sob[0][1]) < 1.5 - 1e-9:
                erros.append(f"a passagem de fio em x {ponta:.1f} tem {min(sob[0][2] - sob[0][0], sob[0][3] - sob[0][1]):.1f} mm, menos que a solda (1,5)")
    # the facet is the lid's plateau: its pocket goes from its floor to the
    # cover's recess
    fundo_bolso_faceta = C.MODULO_BOLSO
    if fundo_bolso_faceta < bolso_min - 1e-9:
        erros.append(f"o bolso da faceta tem {fundo_bolso_faceta:.2f} de fundo para um modulo de ate {C.MODULO_ESP + C.MODULO_TOL:g} em fita de {C.MODULO_FITA:g}, mais 0,1")
    if C.FACETA_FUNDO < 0.5 - 1e-9:
        erros.append(f"o fundo do bolso da faceta tem {C.FACETA_FUNDO:g} mm (minimo 0,5)")
    if erros:
        r.falha("CX10", "; ".join(erros))
    else:
        r.ok("CX10", f"modulo de {C.MODULO_W:g} x {C.MODULO_H:g} x {C.MODULO_ESP:g} +-{C.MODULO_TOL:g} em fita de {C.MODULO_FITA:g}; "
                     f"faceta: {len(cx.bolsos_faceta)} bolsos de {precisa[0]:.1f} x {precisa[1]:.1f} x {fundo_bolso_faceta:.2f} sobre "
                     f"{C.FACETA_FUNDO:g} de fundo, cobertura sobrando {COBERTURA_SOBREPOSICAO} mm, passagem de solda sob cada terminal")

    # ---- CX11: the lid, a deep cap since 2026-10-27 (until then the bevels
    # sat on the shell's long walls): the parting plane under the bevel's
    # foot, the lid's rim over the whole of the shell's wall, and the lid's
    # inside on the module sides against the glass, the board, the cell, its
    # ribs and the board's supports, at each one's heights (the left side;
    # on the right the bevel's face holds the glass, FOLGA_TELA off it)
    erros = []
    zp = C.Z_PARTICAO
    if not C.FUNDO < zp < C.Z_CINTURA - 1e-9:
        erros.append(f"o plano de particao em z {zp:.2f} nao fica entre o fundo e o pe do chanfro ({C.Z_CINTURA:.2f})")
    aro = cx.secao_dentro(zp)
    if min(aro["xl"], aro["xf"]) < C.PAREDE - 1e-9:
        erros.append(f"a borda da tampa nas laterais tem {min(aro['xl'], aro['xf']):.2f} mm, menos que a parede da concha ({C.PAREDE:g})")
    if aro["ye"] < C.PAREDE_PONTA - 1e-9:
        erros.append(f"a borda da tampa nas pontas tem {aro['ye']:.2f} mm (minimo {C.PAREDE_PONTA:g})")

    def x_dentro(z):
        return cx.secao_dentro(z)["xl"] if z > zp else C.PAREDE
    alvos = [("o vidro do display", cx.display[0], (C.DISPLAY_Z0, C.DISPLAY_Z1)),
             ("a placa", C.PLACA_X0, (C.PLACA_Z0, C.PLACA_Z1)),
             ("a celula", cx.celula[0], (C.CELULA_Z0, C.CELULA_Z1)),
             ("as nervuras da celula", min(x0 for x0, _y0, _x1, _y1 in cx.nervuras), (C.FUNDO, C.FUNDO + 5.0))]
    folgas = []
    for nome, x_lim, (za, zb) in alvos:
        x_in = max(x_dentro(z) for z in (za, zb))
        folgas.append((nome, x_lim - x_in))
        if x_lim - x_in < FOLGA_GERAL - 1e-9:
            erros.append(f"a face de dentro da tampa chega a x {x_in:.2f} e {nome} comeca em {x_lim:.2f} (folga {FOLGA_GERAL})")
    for x, y, raio in [(x, y, C.BOSSA_PLACA_D / 2) for x, y in cx.bossas_placa] + [(x, y, C.PILAR_D / 2) for x, y in cx.pilares]:
        if min(x - raio, C.W_C - x - raio) < x_dentro(C.PLACA_Z0) + FOLGA_GERAL:
            erros.append(f"apoio da placa em ({x:.1f}; {y:.1f}) contra a face de dentro da tampa")
    if erros:
        r.falha("CX11", "; ".join(erros))
    else:
        r.ok("CX11", f"a tampa e uma capa funda ate o plano de particao em z {zp:.2f}, {C.Z_CINTURA - zp:.1f} mm sob o pe do "
                     f"chanfro; a borda dela assenta na parede de {C.PAREDE:g} da concha com {aro['xf']:.2f} a {aro['xl']:.2f} "
                     f"nas laterais e {aro['ye']:.2f} nas pontas; folga da face de dentro: "
                     + ", ".join(f"{n} {f:.2f}" for n, f in folgas))

    # ---- CX12: the external antenna's cradle
    erros = []
    bx0, by0, bx1, by1, bz0, bz1 = cx.berco
    placa = (C.PLACA_X0, C.PLACA_Y0, C.PLACA_X0 + C.PLACA_W, C.PLACA_Y0 + C.PLACA_H)
    if _cruza((bx0, by0, bx1, by1 + 1.0), placa, FOLGA_BERCO):
        erros.append("o berco (com o labio) entra na placa")
    # the lid's far wall leans in over the cradle since 2026-10-27: the
    # patch's back and the ribs keep off it up to their tops
    for nome, y, z in (("as costas da patch", by0 + C.ANT_EXT_FOLGA, bz0 + C.ANT_EXT_H),
                       ("as nervuras", cx.nervuras_berco[0][1], bz1)):
        if y - cx.secao_dentro(z)["ye"] < 0.2 - 1e-9:
            erros.append(f"{nome} ficam a {y - cx.secao_dentro(z)['ye']:.2f} mm da parede de cima da tampa em z {z:.1f}")
    if bz1 > C.TAMPA_Z0 - FOLGA_GERAL:
        erros.append(f"o berco sobe a z {bz1:.1f}, contra a tampa em {C.TAMPA_Z0:g}")
    for x, y in C.PARAFUSO_TAMPA:
        if _cruza((bx0 - 1.0, by0, bx1 + 1.0, by1 + 1.0), (x - C.BOSSA_D / 2, y - C.BOSSA_D / 2, x + C.BOSSA_D / 2, y + C.BOSSA_D / 2), FOLGA_GERAL):
            erros.append(f"o berco bate na bossa do parafuso em ({x:g}; {y:g})")
    j302 = pecas.get("J302")
    if not j302:
        erros.append("a placa nao tem o U.FL J302 para a antena externa")
    else:
        dist = math.hypot((bx0 + bx1) / 2 - (C.PLACA_X0 + j302["x"]), by1 - (C.PLACA_Y0 + j302["y"]))
        if dist > 40.0:
            erros.append(f"o U.FL fica a {dist:.0f} mm do berco: um rabicho de 50 mm nao chega")
    if bx1 - bx0 < C.ANT_EXT_W + 2 * C.ANT_EXT_FOLGA - 1e-9 or by1 - by0 < C.ANT_EXT_ESP + 2 * C.ANT_EXT_FOLGA - 1e-9:
        erros.append("a fenda do berco e menor que a patch com folga")
    if erros:
        r.falha("CX12", "; ".join(erros))
    else:
        r.ok("CX12", f"berco de {bx1 - bx0:.1f} x {by1 - by0:.1f} x {bz1 - bz0:.1f} a {C.BERCO_DESLOC:g} da parede de cima, livre da "
                     f"parede inclinada da tampa, a {C.PLACA_Y0 - by1 - 1.0:.1f} da placa e fora das bossas, "
                     f"U.FL a {dist:.0f} mm")

    # ---- CX13: things that need the bench or a print
    r.nao_medido("CX13", "o aperto da espuma da junta e do friso do quadro na manta, o toque de cada membrana, o tampao do "
                         f"USB-C, se a capa de cada cabo do dono entra os {entra:.1f} mm da abertura ate a boca do J101, o "
                         "macho Garmin no suporte do dono e o encaixe dos parafusos auto-atarraxantes: so os cupons e "
                         "uma prova impressa dizem; o chicote dos dois modulos ate o J103 e a caixa montada em solidos estao "
                         "nas regras do caixa_cad.py")


def main() -> int:
    pecas = C.ler_placa()
    cx = C.Caixa(pecas)
    print(f"caixa {C.W_C:g} x {C.H_C:g} x {C.T_C:g}; placa {C.PLACA_W:g} x {C.PLACA_H:g} em x {C.PLACA_X0:g}-{C.PLACA_X0 + C.PLACA_W:g}, "
          f"y {C.PLACA_Y0:.1f}-{C.PLACA_Y0 + C.PLACA_H:.1f}; {len(pecas)} pecas\n")
    r = Relatorio()
    regras(cx, r)
    return r.imprimir()


if __name__ == "__main__":
    sys.exit(main())
