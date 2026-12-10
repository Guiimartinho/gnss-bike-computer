#!/usr/bin/env python3
"""Test coupons for the first print order (part 13 of 12-revisao-da-caixa.md).

On 2026-12-09 the owner decided the case's outside in eleven items, and the
first order to his print supplier is a test order: small parts that answer,
in the owner's hands and in his own bike mount, what no drawing can. This
file draws them, checks them and writes them to cupons/:

  - the Garmin male, in 12 sizes (item 10): the tips 28,0 / 28,3 / 28,6 mm
    across and the tabs 1,4 / 1,5 / 1,6 / 1,75 thick. The owner has a mount
    and no caliper, so the size is chosen by fit: the coupon that turns in
    with a firm click and does not rattle. Printed in PA11 and in PA12, the
    male's axis along the machine's Z, as the case will be;
  - the parting-line seal (items 8 and 9): a small shell and lid with the
    case's tongue and groove, the hard stop, a ring of closed-cell silicone
    foam and the four screws from below into bosses: three stay outside the
    seal, in walled pockets, and one, as the case's by the USB-C, inside it,
    with a sealing screw (an O-ring under its head). Dunked with a tissue
    inside;
  - the keypad (items 2, 3 and 4): a second lid for the same shell, with the
    case's keys, LED windows and light-sensor window where the board has them
    and the 1,35 mm land the display leaves on one side; the keypad in TPU of
    two colours (black body, translucent windows), clamped from inside by a
    nylon frame with a ridge, and a nylon pin under each key. Each key has a
    different web (0,6 / 0,8 / 1,0 mm) so the owner can feel which one to
    keep, then dunk it.

Run:  F:/3.ProShark/1.Projects/proshark-tag/.venv-cad/Scripts/python.exe -I
      hardware_gnssbike/caixa/cupons.py   (CadQuery 2.x; about a minute)
Out:  hardware_gnssbike/caixa/cupons/: the STL of each part, the
      foam ring as DXF, and the checks printed; exit 1 if one fails.
"""

from __future__ import annotations

import math
import pathlib
import sys
import types

sys.modules.setdefault("fitz", types.ModuleType("fitz"))

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq  # noqa: E402

import caixa_cad as K  # noqa: E402
import make_caixa as C  # noqa: E402

OUT = HERE / "cupons"
FONTE = "Arial"

# ------------------------------------------------------------ Garmin male
# The two open sources with dimensions (part 12 of the review): chadkirby's
# reference male, a body of 24,9 x 3,0 with two tabs 1,5 x 11 and 28,6 from
# tip to tip; gazhay's, tips at 28 and tabs 1,75. Garmin publishes nothing.
# The coupons keep the body's 3,0 below the case's floor, so a thicker tab
# leaves a narrower gap under it for the mount's lip (3,0 less the tab).
# The tab's width is 10,5 between parallel sides, under chadkirby's 11 by
# more than the powder's +-0,3, so that it enters a mount cut for 11.
GARMIN_PONTAS = (28.0, 28.3, 28.6)
GARMIN_ABAS = (1.4, 1.5, 1.6, 1.75)
GARMIN_PESCOCO, GARMIN_ALTURA, GARMIN_ABA_LARG = 24.9, 3.0, 10.5
GARMIN_RAIO_ABA = 0.5            # the tabs' corners, which lead them under the lip
DISCO_D, DISCO_ESP, DISCO_RAIO = 38.0, 3.0, 1.0
TEXTO_PROF = 0.4                 # engraved labels: 0,4 deep reads in powder

# ------------------------------------------------------- the parting seal
# Item 8: a ring of closed-cell silicone foam 3,2 mm thick (a sheet of 1/8
# in), cut 2,0 wide, sits in a groove of the shell and a tongue of the lid
# squeezes it until the lid lands on the shell's outer edge, nylon on nylon
# (the hard stop): the squeeze is drawn, not torqued. 30 % nominal, inside
# the 25 to 35 % Rogers gives for such foam, and inside 10 to 50 % with the
# groove's depth and the tongue's height at their MJF tolerance along z.
# Item 9: the four screws come in from below, as in the case, into bosses
# hanging from the lid; each boss goes down a walled pocket of the shell
# (a tower). Three open only outside the seal, so their screws need no seal
# of their own, and the groove's path swings in round each, 1,0 of wall
# from the pocket; the fourth, TORRE_VEDADA, stands inside the seal as the
# case's by the USB-C does (since 2026-12-10), and its screw is a sealing
# one. The seal's sizes and its path are the case's own (make_caixa.py,
# caixa_cad.caminho_junta), so that the coupon answers for the case; until
# 2026-12-10 they were copies, and the foam had stayed at 1,6 in a groove
# of 2,4.
CUPOM_W, CUPOM_H, CUPOM_R = 76.0, 50.0, 10.0     # plan, as the case's corners
CUPOM_PAREDE, CUPOM_FUNDO = 2.0, 1.5
ESPUMA_ESP, ESPUMA_LARG = C.ESPUMA_JUNTA_ESP, C.ESPUMA_JUNTA_LARG
CANAL_LARG, CANAL_PROF, RESSALTO_LARG = C.CANAL_LARG, C.CANAL_PROF, C.RESSALTO_LARG
APERTO, RESSALTO_ALT = C.APERTO, C.RESSALTO_ALT
CANAL_CENTRO, CANAL_PAREDE = C.CANAL_CENTRO, C.CANAL_PAREDE
BORDA_INTERNA_BAIXA, DEGRAU_TAMPA, TORRE_PAREDE = C.BORDA_INTERNA_BAIXA, C.DEGRAU_TAMPA, C.TORRE_PAREDE
TORRE_VEDADA = 0                                 # the (-, -) corner's, inside the seal
# heights: the coupon's own frame, z = 0 on the shell's floor
Z_PARTICAO, Z_FACE = 7.0, 12.5
TAMPA_PLACA = 1.65                               # the case's plate with the lens: face ~18,0

# ------------------------------------------------------------ the keypad
# What the redesign will put in the case, at the board's real positions: a
# hole in the lid for each key cap, 0,3 round it; the cap 4,6 x 3,5, its
# middle 0,5 below the switch's, away from the display, so that the hole
# starts 1,35 from the display's pocket; the LED windows of D103, D104 and
# D601 and the light sensor's, in translucent TPU, flush with the face; a
# sheet of TPU 1,0 thick under the lid, its bottom flat (it prints on the
# bed, every wall upright, no support), thinned from the top round each cap
# to the web, which the cap tilts on (its display side is a hinge: the land
# there is the frame's ridge); a nylon frame under the sheet, screwed to the
# lid, whose ridge squeezes the sheet's edge against the lid; a nylon pin
# under each key, which floats in the frame between the sheet and the
# switch, so that a stack off by +-0,24 lifts the key or leaves dead travel,
# and never presses the switch.
TECLA_CAPA = (4.6, 3.5)                          # x, y
TECLA_FOLGA_FURO = 0.3
TECLA_DESLOC = 0.5                               # away from the display
TECLA_SALIENCIA = 1.0                            # over the face
TECLA_RAIO = 0.8
TECLAS_MEMBRANA = (0.6, 0.8, 1.0)                # one web per key, to feel
MEMBRANA_LARG = 2.0                              # the web round the cap
MEMBRANA_LARG_LED = 1.3                          # on the side of an LED window
MANTA_ESP = 1.0
MANTA_BORDA = 1.4                                # the clamped band, past the webs
JANELA_MARGEM = 0.5                              # solid sheet round a window
JANELAS = {"D103": 1.5, "D104": 1.5, "D601": 2.5, "U505": 3.0}
JANELA_FOLGA = 0.1                               # a side, window in its lid hole
QUADRO_ESP, QUADRO_VAO = 1.3, 0.2                # under the sheet, 0,2 below it
FRISO_LARG, FRISO_APERTO = 0.8, 0.3              # the ridge, and how far it squeezes
PINO_D, PINO_CABECA, PINO_CABECA_ESP = 2.0, 3.0, 0.6
PINO_GUIA, PINO_ALOJAMENTO = C.PINO_GUIA, C.PINO_ALOJAMENTO   # the case's (2,3 and 3,4 until 2026-12-10)
LUZ_PAREDE = 0.9                                 # the light channels' walls: 0,8 left D103 and D104 tangent
BOSSA_QUADRO_D, BOSSA_QUADRO_FURO = 5.0, 1.7
QUADRO_PARAFUSO_X = 23.0                         # the frame's two M2 x 5, either end
TELA_TIRA = 3.1                                  # the display's edge, a strip in the shell


# ======================================================== small helpers
def _face(wire: cq.Wire) -> cq.Face:
    return cq.Face.makeFromWires(wire)


def _prisma(face: cq.Face, z0: float, z1: float) -> cq.Solid:
    f = face.moved(cq.Location(cq.Vector(0, 0, z0)))
    if f.normalAt().z < 0:
        f = cq.Face(f.wrapped.Reversed())
    return cq.Solid.extrudeLinear(f, cq.Vector(0, 0, z1 - z0))


def _anel(fora: cq.Face, dentro: cq.Face, z0: float, z1: float) -> cq.Shape:
    return _prisma(fora, z0, z1).cut(_prisma(dentro, z0, z1))


def _offset(w: cq.Wire, d: float) -> cq.Wire:
    """The wire moved d outward (d < 0: inward), rounding convex corners."""
    ws = w.offset2D(d, "arc")
    return max(ws, key=lambda x: _face(x).Area())


def _caixa(x0, y0, x1, y1, z0, z1) -> cq.Solid:
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def _ret(cx: float, cy: float, w: float, h: float, r: float = 0.0) -> cq.Face:
    s = cq.Sketch().push([(cx, cy)]).rect(w, h)
    if r > 0:
        s = s.reset().vertices().fillet(r)
    return s._faces.Faces()[0]


def _cil(x: float, y: float, d: float, z0: float, z1: float) -> cq.Solid:
    return cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0))


def _texto(s: str, tam: float, x: float, y: float, z0: float, prof: float,
           espelhar: bool = False) -> cq.Shape:
    """Engraving solid for s: z0 to z0 + prof, read from above (or, mirrored,
    from below)."""
    t = (cq.Workplane("XY").text(s, tam, prof, combine=False, font=FONTE,
                                 halign="center", valign="center").val())
    if espelhar:
        t = t.mirror("YZ")
    return t.moved(cq.Location(cq.Vector(x, y, z0)))


def _uniao(*ss) -> cq.Shape:
    ss = [s for s in ss if s is not None]
    r = ss[0]
    for s in ss[1:]:
        r = r.fuse(s)
    return r.clean()


# ============================================================ Garmin male
def garmin(ponta: float, aba: float) -> cq.Shape:
    """A disc standing for the case's floor, the male on its top face, the
    label and the arrow engraved on its bottom face, which shows when it is
    in the mount. The tabs lie along x; the arrow points along y, the way the
    case's top end would."""
    disco = cq.Solid.makeCylinder(DISCO_D / 2, DISCO_ESP)
    disco = cq.Workplane().add(disco).edges().fillet(DISCO_RAIO).val()
    z0 = DISCO_ESP
    pescoco = _cil(0, 0, GARMIN_PESCOCO, z0 - 0.01, z0 + GARMIN_ALTURA)
    abas_2d = (cq.Sketch().circle(ponta / 2).rect(ponta + 2, GARMIN_ABA_LARG, mode="i")
               .reset().vertices().fillet(GARMIN_RAIO_ABA))
    abas = _prisma(abas_2d._faces.Faces()[0], z0 + GARMIN_ALTURA - aba, z0 + GARMIN_ALTURA)
    peca = _uniao(disco, pescoco, abas)
    rot = f"{ponta:.1f}".replace(".", ",")
    rot2 = f"{aba:.2f}".replace(".", ",")
    corte = _uniao(_texto(rot, 5.0, 0, 3.2, -0.01, TEXTO_PROF + 0.01, espelhar=True),
                   _texto(rot2, 5.0, 0, -4.2, -0.01, TEXTO_PROF + 0.01, espelhar=True))
    seta = _prisma(_face(cq.Wire.makePolygon([cq.Vector(0, 15.5, 0), cq.Vector(-2.2, 11.5, 0),
                                              cq.Vector(2.2, 11.5, 0)], close=True)),
                   -0.01, TEXTO_PROF)
    return peca.cut(corte).cut(seta).clean()


def medir_garmin(s: cq.Shape) -> tuple[float, float, float]:
    """Back from the solid: the tips across (along x), and through a tip,
    past the neck, the tab's thickness and the gap under it."""
    topo = s.BoundingBox().zmax
    ponta = s.intersect(_caixa(-30, -30, 30, 30, DISCO_ESP + 0.05, topo + 1)).BoundingBox().xlen
    x = (GARMIN_PESCOCO / 2 + ponta / 2) / 2
    aba = s.intersect(_caixa(x - 0.05, -0.5, x + 0.05, 0.5, DISCO_ESP + 0.05, topo + 1)).BoundingBox()
    return ponta, aba.zlen, aba.zmin - DISCO_ESP


# ================================================== the seal: the outlines
def torres() -> list[tuple[float, float]]:
    """The four bosses, as far in from the edges as the case's (6,5); the
    sealed one where the case's stands from its corner's round: its pocket
    at the seal's inner rim, CANAL_PAREDE off the groove."""
    d = 6.5
    ts = [(sx * (CUPOM_W / 2 - d), sy * (CUPOM_H / 2 - d)) for sx in (-1, 1) for sy in (-1, 1)]
    ts[TORRE_VEDADA] = (-CUPOM_W / 2 + C.JUNTA_BANDA + C.BOSSA_VEDADA_D / 2 + C.TORRE_FOLGA, -CUPOM_H / 2 + CUPOM_R)
    return ts


def bossas_d() -> list[float]:
    """Each boss's diameter, the sealed one's as the case's."""
    return [C.BOSSA_VEDADA_D if i == TORRE_VEDADA else C.BOSSA_D for i in range(len(torres()))]


def contornos() -> dict:
    """Every outline of the seal, as wires in the plan: the skin, the inside
    of the wall, the groove's middle and what is offset from it."""
    fora = _ret(0, 0, CUPOM_W, CUPOM_H, CUPOM_R).outerWire()
    parede = _offset(fora, -CUPOM_PAREDE)
    # the groove's middle, drawn as the case's: each pocket TORRE_FOLGA round
    # its boss, the path swinging in round the towers outside the seal
    r_torres = [d / 2 + C.TORRE_FOLGA for d in bossas_d()]
    fora_da_junta = [i != TORRE_VEDADA for i in range(len(r_torres))]
    meio = K.caminho_junta(fora, torres(), r_torres, fora_da_junta, (0.0, 0.0))
    return {
        "fora": fora, "parede": parede, "meio": meio, "r_torres": r_torres, "fora_da_junta": fora_da_junta,
        "canal_fora": _offset(meio, CANAL_LARG / 2),
        "canal_dentro": _offset(meio, -CANAL_LARG / 2),
        "borda": _offset(meio, -(CANAL_LARG / 2 + CANAL_PAREDE)),
        "ressalto_fora": _offset(meio, RESSALTO_LARG / 2),
        "ressalto_dentro": _offset(meio, -RESSALTO_LARG / 2),
        "espuma_fora": _offset(meio, ESPUMA_LARG / 2),
        "espuma_dentro": _offset(meio, -ESPUMA_LARG / 2),
    }


# -------------------------------------------------- the stack of the keys
# z of each level in the coupon's frame. The case's face is ~18,0 with the
# lens (item 1); the board's top 10,95; the switch's plunger 2,05 over it.
# The coupon keeps the distances from the face down.
D_FACE_PLACA = 18.0 - C.PLACA_Z1                 # 7,05
Z_PLACA = Z_FACE - D_FACE_PLACA                  # the board's stand-in
Z_EMBOLO = Z_PLACA + C.TECLA_ALT                 # the switch's plunger top
Z_TAMPA_BAIXO = Z_FACE - TAMPA_PLACA             # the plate's underside
Z_MANTA = Z_TAMPA_BAIXO - MANTA_ESP              # the sheet's bottom
Z_QUADRO1 = Z_MANTA - QUADRO_VAO                 # the frame's top
Z_QUADRO0 = Z_QUADRO1 - QUADRO_ESP
Z_TELA = Z_TAMPA_BAIXO - C.FITA_DISPLAY          # the glass's top
# the frame's screw tabs, at the ends, past the board (the cell is under
# them in the case: 0,5 over its thickest)
Z_ORELHA0, Z_ORELHA1 = Z_PARTICAO - 1.0, Z_PARTICAO + 0.3


def teclado_geo() -> dict:
    """Where each feature of the keypad lies, in the coupon's plan (x right,
    y toward the display), from the board's own positions: the middle switch
    at (0, Y_TECLAS)."""
    cx = C.Caixa(C.ler_placa())
    sw = sorted(cx.teclas)
    x_ref, y_ref = sw[1]
    Y_TECLAS = 4.6

    def p(x, y):                                  # case plan -> coupon plan
        return x - x_ref, Y_TECLAS - (y - y_ref)
    teclas = [p(x, y) for x, y in sw]
    tela_y = p(0, cx.bolso_display[3])[1]          # the display's pocket edge
    capas = [(x, y - TECLA_DESLOC) for x, y in teclas]
    furos = [(x, y, TECLA_CAPA[0] + 2 * TECLA_FOLGA_FURO, TECLA_CAPA[1] + 2 * TECLA_FOLGA_FURO)
             for x, y in capas]
    janelas = {}
    for ref, d in JANELAS.items():
        q = cx.pecas[ref]
        janelas[ref] = (*p(C.PLACA_X0 + q["x"], C.PLACA_Y0 + q["y"]), d)
    alturas = {ref: cx.pecas[ref]["altura"] for ref in JANELAS}
    # the webs: MEMBRANA_LARG round the cap, MEMBRANA_LARG_LED toward an LED
    membranas = []
    for (x, y) in capas:
        w2, h2 = TECLA_CAPA[0] / 2, TECLA_CAPA[1] / 2
        esq = dir_ = MEMBRANA_LARG
        for ref, (jx, jy, d) in janelas.items():
            if ref == "U505" or abs(jy - y) > 4:
                continue
            if jx < x:
                esq = min(esq, x - w2 - (jx + d / 2 + JANELA_MARGEM))
            else:
                dir_ = min(dir_, (jx - d / 2 - JANELA_MARGEM) - (x + w2))
        # the display side is the hinge: the web stops where the ridge starts
        cima = (tela_y - QUADRO_VAO - MANTA_BORDA) - (y + h2)
        membranas.append((x - w2 - esq, y - h2 - MEMBRANA_LARG, x + w2 + dir_, y + h2 + max(cima, 0.0)))
    # the sheet: round the webs and windows, MANTA_BORDA of clamped band, its
    # display edge 0,2 off the pocket
    xs0 = min(m[0] for m in membranas) - MANTA_BORDA
    xs1 = max(m[2] for m in membranas) + MANTA_BORDA
    jy0 = min(jy - d / 2 for jx, jy, d in janelas.values()) - JANELA_MARGEM - 0.5
    ys0 = min(min(m[1] for m in membranas), jy0) - MANTA_BORDA
    ys1 = tela_y - QUADRO_VAO
    return {"caixa": cx, "alturas": alturas, "teclas": teclas, "capas": capas, "furos": furos, "janelas": janelas,
            "membranas": membranas, "manta": (xs0, ys0, xs1, ys1), "tela_y": tela_y}


# =============================================================== the shell
def concha(c: dict, g: dict) -> cq.Shape:
    fora, parede = _face(c["fora"]), _face(c["parede"])
    z_aba = Z_PARTICAO - CANAL_PROF - 1.0              # the groove's floor, 1,0 thick
    fundo = _prisma(fora, 0, CUPOM_FUNDO)
    muro = _anel(fora, parede, 0, z_aba)
    aro = _anel(fora, _face(c["borda"]), z_aba, Z_PARTICAO)
    # each tower's wall; the sealed one's, inside the seal, stops where the
    # seal's inner rim does and keeps out of the groove, as in the case
    dentro = _prisma(_face(c["canal_dentro"]), 0, Z_PARTICAO)
    torres_ = [_cil(x, y, 2 * (r + TORRE_PAREDE), 0, Z_PARTICAO) if fora_ else
               _cil(x, y, 2 * (r + TORRE_PAREDE), 0, Z_PARTICAO - BORDA_INTERNA_BAIXA).intersect(dentro)
               for (x, y), r, fora_ in zip(torres(), c["r_torres"], c["fora_da_junta"])]
    # the board's stand-in, where the switches are glued, and the display's
    # edge as a strip: the frame cannot pass it, as in the case
    m = g["manta"]
    plataforma = _caixa(m[0] - 3, m[1] - 2, m[2] + 3, g["tela_y"] + TELA_TIRA, CUPOM_FUNDO, Z_PLACA)
    tira = _caixa(m[0] - 2, g["tela_y"], m[2] + 2, g["tela_y"] + TELA_TIRA, Z_PLACA, Z_TELA)
    s = _uniao(fundo, muro, aro, *torres_, plataforma, tira)
    # the groove, and its inner wall 0,3 under the stop
    s = s.cut(_anel(_face(c["canal_fora"]), _face(c["canal_dentro"]), Z_PARTICAO - CANAL_PROF, Z_PARTICAO + 1))
    s = s.cut(_anel(_face(c["canal_dentro"]), _face(c["borda"]), Z_PARTICAO - BORDA_INTERNA_BAIXA,
                    Z_PARTICAO + 1))
    # the pockets, the screws' holes and the heads' counterbores
    for (x, y), r in zip(torres(), c["r_torres"]):
        s = s.cut(_cil(x, y, 2 * r, CUPOM_FUNDO + C.PE_BOSSA, Z_PARTICAO + 1))
        s = s.cut(_cil(x, y, C.FURO_M2, -1, CUPOM_FUNDO + C.PE_BOSSA + 0.01))
        s = s.cut(_cil(x, y, C.REBAIXO_M2[0], -1, C.REBAIXO_M2[1]))
    # where each switch is glued: a 0,2 outline on the stand-in
    for x, y in g["teclas"]:
        s = s.cut(_anel(_ret(x, y, 4.4, 3.5), _ret(x, y, 3.8, 2.9), Z_PLACA - 0.2, Z_PLACA + 1))
    rot = _texto(f"junta {CANAL_LARG:g} x {CANAL_PROF:g}".replace(".", ","), 4.0, 0, 3.0, -0.01,
                 TEXTO_PROF + 0.01, espelhar=True)
    rot2 = _texto(f"espuma {ESPUMA_ESP:g} x {ESPUMA_LARG:g}".replace(".", ","), 4.0, 0, -3.0, -0.01,
                  TEXTO_PROF + 0.01, espelhar=True)
    return s.cut(rot).cut(rot2).clean()


# ================================================================ the lids
def tampa(c: dict, g: dict | None) -> cq.Shape:
    """The lid; with g, the keypad's: its holes, and the frame's bosses."""
    fora = _face(c["fora"])
    placa = _prisma(fora, Z_TAMPA_BAIXO, Z_FACE)
    muro = _anel(fora, _face(c["parede"]), Z_PARTICAO, Z_TAMPA_BAIXO)
    degrau = _anel(fora, _face(c["canal_dentro"]), Z_PARTICAO, Z_PARTICAO + DEGRAU_TAMPA)
    ressalto = _anel(_face(c["ressalto_fora"]), _face(c["ressalto_dentro"]),
                     Z_PARTICAO - RESSALTO_ALT, Z_PARTICAO + 0.01)
    z_bossa = CUPOM_FUNDO + C.PE_BOSSA + C.VAO_BOSSA
    bossas = [_cil(x, y, d, z_bossa, Z_TAMPA_BAIXO + 0.01) for (x, y), d in zip(torres(), bossas_d())]
    s = _uniao(placa, muro, degrau, ressalto, *bossas)
    for x, y in torres():
        s = s.cut(_cil(x, y, C.BOSSA_FURO, z_bossa - 0.01, z_bossa + C.FURO_CEGO_TAMPA))
    if g is None:
        return s.cut(_texto("A", 6.0, 0, 0, Z_FACE - TEXTO_PROF, TEXTO_PROF + 0.01)).clean()
    for x, y, w, h in g["furos"]:
        s = s.cut(_prisma(_ret(x, y, w, h, TECLA_RAIO + TECLA_FOLGA_FURO), Z_TAMPA_BAIXO - 0.01, Z_FACE + 0.01))
    for x, y, d in g["janelas"].values():
        s = s.cut(_cil(x, y, d + 2 * JANELA_FOLGA, Z_TAMPA_BAIXO - 0.01, Z_FACE + 0.01))
    ym = (g["manta"][1] + g["manta"][3]) / 2
    for sx in (-1, 1):
        x = sx * QUADRO_PARAFUSO_X
        s = s.fuse(_cil(x, ym, BOSSA_QUADRO_D, Z_ORELHA1, Z_TAMPA_BAIXO + 0.01))
        s = s.cut(_cil(x, ym, BOSSA_QUADRO_FURO, Z_ORELHA1 - 0.01, Z_ORELHA1 + 3.7))
    return s.cut(_texto("B", 6.0, 0, -16.0, Z_FACE - TEXTO_PROF, TEXTO_PROF + 0.01)).clean()


# ============================================================ the keypad
def teclado(g: dict) -> tuple[cq.Shape, cq.Shape]:
    """The keypad's two bodies, black and translucent, in the same frame."""
    xs0, ys0, xs1, ys1 = g["manta"]
    manta = _prisma(_ret((xs0 + xs1) / 2, (ys0 + ys1) / 2, xs1 - xs0, ys1 - ys0, 2.0), Z_MANTA, Z_TAMPA_BAIXO)
    s = manta
    for (x, y), m, t in zip(g["capas"], g["membranas"], TECLAS_MEMBRANA):
        if t < MANTA_ESP:                                 # thin the web from the top
            s = s.cut(_prisma(_ret((m[0] + m[2]) / 2, (m[1] + m[3]) / 2, m[2] - m[0], m[3] - m[1], 0.8),
                              Z_MANTA + t, Z_TAMPA_BAIXO + 0.01))
        capa = _prisma(_ret(x, y, *TECLA_CAPA, TECLA_RAIO), Z_MANTA + 0.01, Z_FACE + TECLA_SALIENCIA)
        capa = cq.Workplane().add(capa).faces(">Z").edges().fillet(0.5).val()
        s = s.fuse(capa)
    jan = [_cil(x, y, d, Z_MANTA, Z_FACE) for x, y, d in g["janelas"].values()]
    translucido = _uniao(*jan)
    preto = s.cut(translucido).clean()
    return preto, translucido


def quadro(g: dict) -> cq.Shape:
    """The frame: a plate under the sheet, its ridge round the sheet's edge,
    a pocket and a guide for each pin, a light channel under each window,
    and a tab at each end for the screw into the lid's boss."""
    xs0, ys0, xs1, ys1 = g["manta"]
    cxm, cym = (xs0 + xs1) / 2, (ys0 + ys1) / 2
    w, h = xs1 - xs0, ys1 - ys0
    placa = _prisma(_ret(cxm, cym, w, h, 2.0), Z_QUADRO0, Z_QUADRO1)
    friso = _anel(_ret(cxm, cym, w - 0.2, h - 0.2, 1.9), _ret(cxm, cym, w - 0.2 - 2 * FRISO_LARG,
                                                             h - 0.2 - 2 * FRISO_LARG, 1.1),
                  Z_QUADRO1 - 0.01, Z_MANTA + FRISO_APERTO)
    s = _uniao(placa, friso)
    # the tabs: down at the ends, past the board, with their screw holes
    for sx in (-1, 1):
        x = sx * QUADRO_PARAFUSO_X
        a, b = sorted((cxm + sx * (w / 2 - 1.0), x + sx * 3.0))
        orelha = _caixa(a, cym - 3.0, b, cym + 3.0, Z_ORELHA0, Z_ORELHA1)
        a, b = sorted((cxm + sx * (w / 2 - 2.5), cxm + sx * (w / 2 + 0.5)))
        degrau = _caixa(a, cym - 3.0, b, cym + 3.0, Z_ORELHA0, Z_QUADRO1)
        s = s.fuse(orelha).fuse(degrau)
        s = s.cut(_cil(x, cym, C.FURO_M2, Z_ORELHA0 - 1, Z_ORELHA1 + 1))
    # under each web: room for it to bend down; the pin's pocket and guide
    for (x, y), m in zip(g["teclas"], g["membranas"]):
        s = s.cut(_prisma(_ret((m[0] + m[2]) / 2, (m[1] + m[3]) / 2, m[2] - m[0], m[3] - m[1], 0.8),
                          Z_QUADRO1 - 0.4, Z_QUADRO1 + 1))
        s = s.cut(_cil(x, y, PINO_ALOJAMENTO, Z_QUADRO1 - 0.7, Z_QUADRO1 + 1))
        s = s.cut(_cil(x, y, PINO_GUIA, Z_QUADRO0 - 1, Z_QUADRO1))
    # the light channels: a hole through, a collar up to the sheet, a tube
    # down toward the part, so that no window sees another's LED
    for ref, (x, y, d) in g["janelas"].items():
        tubo = _cil(x, y, d + 0.4 + 2 * LUZ_PAREDE, Z_PLACA + g["alturas"][ref] + 0.2, Z_MANTA)
        s = s.fuse(tubo)
        s = s.cut(_cil(x, y, d + 0.4, Z_PLACA, Z_MANTA + 1))
    return s.clean()


def pinos(g: dict) -> cq.Shape:
    """The three pins on a sprue: each a shaft from the switch to the sheet
    with a head that keeps it in the frame's guide."""
    comp = Z_MANTA - Z_EMBOLO
    ps = []
    for i, _ in enumerate(g["teclas"]):
        x = (i - 1) * 6.0
        haste = _cil(x, 0, PINO_D, 0, comp - PINO_CABECA_ESP + 0.01)
        cabeca = _cil(x, 0, PINO_CABECA, comp - PINO_CABECA_ESP, comp)
        ps += [haste, cabeca]
    galho = _caixa(-6.0, -0.4, 6.0, 0.4, 0, 0.8)
    return _uniao(*ps, galho)


# ================================================================ the view
COR_NYLON, COR_TPU, COR_TRANSL, COR_ESPUMA = (0.46, 0.47, 0.50), (0.09, 0.09, 0.10),     (0.86, 0.90, 0.92), (0.85, 0.35, 0.25)


def vista(pecas: dict, c: dict) -> None:
    """One picture of the order: the twelve males; the seal's shell with the
    foam ring over it and its plain lid turned over beside it (the tongue and
    the bosses show); the keypad's lid as it will look, the keypad and the
    frame in place under it; and the keypad and the frame alone."""
    def tri(s, cor, dx=0.0, dy=0.0, dz=0.0, virar=False):
        if virar:
            s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
        return K.triangulos(s.translate(cq.Vector(dx, dy, dz)), cor)
    ts = []
    for i, p in enumerate(GARMIN_PONTAS):
        for j, a in enumerate(GARMIN_ABAS):
            nome = f"garmin-{p * 10:.0f}-{a * 100:.0f}"
            ts.append(tri(pecas[nome][0], COR_NYLON, 150 + j * 44, 60 - i * 44))
    ts.append(tri(pecas["junta-concha"][0], COR_NYLON, 40, 35))
    espuma = _anel(_face(c["espuma_fora"]), _face(c["espuma_dentro"]), 0, ESPUMA_ESP)
    ts.append(tri(espuma, COR_ESPUMA, 40, 35, Z_PARTICAO + 8))
    ts.append(tri(pecas["junta-tampa"][0], COR_NYLON, 40, -30, Z_FACE, virar=True))
    x = -50
    for nome, cor in (("teclado-tampa", COR_NYLON), ("teclado-preto", COR_TPU),
                      ("teclado-translucido", COR_TRANSL), ("teclado-quadro", COR_NYLON)):
        ts.append(tri(pecas[nome][0], cor, x, 35))
    ts.append(tri(pecas["teclado-preto"][0], COR_TPU, x, -22, -Z_MANTA))
    ts.append(tri(pecas["teclado-translucido"][0], COR_TRANSL, x, -22, -Z_MANTA))
    ts.append(tri(pecas["teclado-quadro"][0], COR_NYLON, x, -48, -Z_QUADRO0 + 2.0))
    t, cor = C.juntar(*ts)
    C.renderizar(t, cor, "gnssbike-3d-cupons.png", 1500, 640, -20, 42)


# ================================================================ checks
def pares_livres(nomes: dict) -> list[str]:
    """Every pair of parts that overlaps."""
    ruins = []
    ks = list(nomes)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            v = nomes[a].intersect(nomes[b]).Volume()
            if v > 1e-4:
                ruins.append(f"{a} x {b}: {v:.3f} mm3")
    return ruins


def main() -> int:
    OUT.mkdir(exist_ok=True)
    falhas, linhas = [], []
    pecas: dict[str, tuple[cq.Shape, str]] = {}

    # --- Garmin
    for p in GARMIN_PONTAS:
        for a in GARMIN_ABAS:
            s = garmin(p, a)
            nome = f"garmin-{p * 10:.0f}-{a * 100:.0f}"
            pecas[nome] = (s, "PA11 e PA12, eixo do macho no Z da máquina")
            mp, ma, mv = medir_garmin(s)
            ok = abs(mp - p) < 0.02 and abs(ma - a) < 0.02 and abs(mv - (GARMIN_ALTURA - a)) < 0.02
            linhas.append(f"  {'ok ' if ok else 'ERRO'} {nome}: pontas {mp:.2f}, aba {ma:.2f}, vão {mv:.2f}")
            if not ok:
                falhas.append(nome)

    # --- the seal and the keypad
    c = contornos()
    g = teclado_geo()
    pecas["junta-concha"] = (concha(c, g), "PA11 ou PA12")
    pecas["junta-tampa"] = (tampa(c, None), "PA11 ou PA12")
    pecas["teclado-tampa"] = (tampa(c, g), "PA11 ou PA12")
    preto, transl = teclado(g)
    pecas["teclado-preto"] = (preto, "TPU preto, junto com o translúcido")
    pecas["teclado-translucido"] = (transl, "TPU translúcido, junto com o preto")
    pecas["teclado-quadro"] = (quadro(g), "PA11 ou PA12")
    pecas["teclado-pinos"] = (pinos(g), "PA11 ou PA12, 3 num galho")

    for nome, (s, _m) in pecas.items():
        if not s.isValid() or len(s.Solids()) < 1:
            falhas.append(f"{nome}: sólido inválido")

    # the squeeze and the stop, measured back from the solids: the tongue's
    # tip over the groove's floor, against the foam's thickness
    con, tam = pecas["junta-concha"][0], pecas["junta-tampa"][0]
    sobre = con.intersect(tam).Volume()
    linhas.append(f"  {'ok ' if sobre < 1e-4 else 'ERRO'} concha x tampa: {sobre:.4f} mm3 em comum")
    if sobre >= 1e-4:
        falhas.append("a tampa entra na concha")
    vao_espuma = CANAL_PROF - RESSALTO_ALT
    aperto = 1 - vao_espuma / ESPUMA_ESP
    tol = math.hypot(K.mjf(CANAL_PROF, True), K.mjf(RESSALTO_ALT, True))
    lo, hi = 1 - (vao_espuma + tol) / ESPUMA_ESP, 1 - (vao_espuma - tol) / ESPUMA_ESP
    bom = 0.10 <= lo and hi <= 0.50
    linhas.append(f"  {'ok ' if bom else 'ERRO'} espuma de {ESPUMA_ESP} apertada a {vao_espuma:.2f}: {aperto * 100:.0f} % "
                  f"(de {lo * 100:.0f} a {hi * 100:.0f} % com +-{tol:.2f} em z, MJF)")
    if not bom:
        falhas.append("o aperto da espuma sai de 10 a 50 %")
    # the keypad lid on the shell, the keypad, the frame and the pins in place
    tt = pecas["teclado-tampa"][0]
    pinos_no_lugar = []
    for (x, y) in g["teclas"]:
        haste = _cil(x, y, PINO_D, Z_EMBOLO, Z_MANTA - PINO_CABECA_ESP + 0.01)
        cabeca = _cil(x, y, PINO_CABECA, Z_MANTA - PINO_CABECA_ESP, Z_MANTA)
        pinos_no_lugar.append(_uniao(haste, cabeca))
    montado = {"concha": con, "tampa": tt, "preto": preto, "translucido": transl,
               "quadro": pecas["teclado-quadro"][0], **{f"pino{i + 1}": p for i, p in enumerate(pinos_no_lugar)}}
    # the ridge squeezes the sheet by design: take it out of the frame for the check
    q_sem_friso = pecas["teclado-quadro"][0].cut(_caixa(-60, -60, 60, 60, Z_QUADRO1 + 0.005, Z_MANTA + 1))
    montado["quadro"] = q_sem_friso
    ruins = pares_livres(montado)
    linhas.append(f"  {'ok ' if not ruins else 'ERRO'} montado: {len(montado)} peças, "
                  f"{'nada se cruza' if not ruins else '; '.join(ruins)}")
    if ruins:
        falhas += ruins
    # the land the display leaves, and the webs
    tela, furo_y = g["tela_y"], max(y + h / 2 for x, y, w, h in g["furos"])
    linhas.append(f"  ok  da borda da tela ao furo das teclas: {tela - furo_y:.2f} mm de aba")
    for (x, y), m, t in zip(g["capas"], g["membranas"], TECLAS_MEMBRANA):
        w2, h2 = TECLA_CAPA[0] / 2, TECLA_CAPA[1] / 2
        lados = (x - w2 - m[0], m[2] - x - w2, y - h2 - m[1], m[3] - y - h2)
        linhas.append(f"  ok  tecla em x {x:+.1f}: membrana de {t:.1f} mm, larguras esq {lados[0]:.2f}, "
                      f"dir {lados[1]:.2f}, baixo {lados[2]:.2f}, lado da tela {lados[3]:.2f}")
    linhas.append(f"  ok  pino de {Z_MANTA - Z_EMBOLO:.2f} mm, da chave à manta; "
                  f"friso aperta a manta {FRISO_APERTO:.2f} de {MANTA_ESP:.1f}")
    # every key hole and window hole really goes through the keypad's lid
    tapados = [f"({x:.1f}, {y:.1f})" for x, y in [(f[0], f[1]) for f in g["furos"]]
               + [(j[0], j[1]) for j in g["janelas"].values()]
               if tt.intersect(_caixa(x - 0.4, y - 0.4, x + 0.4, y + 0.4, Z_TAMPA_BAIXO + 0.05,
                                      Z_FACE - 0.05)).Volume() > 1e-6]
    linhas.append(f"  {'ok ' if not tapados else 'ERRO'} tampa do teclado: "
                  f"{len(g['furos'])} furos de tecla e {len(g['janelas'])} de janela, "
                  f"{'todos vazados' if not tapados else 'tapados: ' + ', '.join(tapados)}")
    if tapados:
        falhas.append("furo tapado na tampa do teclado")
    # the TPU keypad prints on its flat bottom with no support (FDM)
    for nome in ("teclado-preto", "teclado-translucido"):
        sup = [b for b in K.balancos(pecas[nome][0]) if b["tipo"] == "suporte"]
        linhas.append(f"  {'ok ' if not sup else 'ERRO'} {nome}: em FDM, deitado no fundo, "
                      f"{'sem suporte' if not sup else f'{len(sup)} regiões pedem suporte'}")
        if sup:
            falhas.append(f"{nome} pede suporte")

    # --- write
    escritos = []
    for nome, (s, mat) in pecas.items():
        # STL only: the service quotes and prints from it, and this file is
        # the source (12 males with STEP came to 37 MB). 0,03 of chord is a
        # tenth of the powder's tolerance
        stl = OUT / f"{nome}.stl"
        cq.exporters.export(s, str(stl), tolerance=0.03, angularTolerance=0.2)
        bb = s.BoundingBox()
        est = K.estanque(stl)
        if not est:
            falhas.append(f"{stl.name} não é estanque")
        escritos.append(f"  {nome}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f} mm, "
                        f"{s.Volume() / 1000:.2f} cm3, {mat}{'' if est else ', FURADO'}")
    cq.exporters.export(cq.Workplane("XY").add(c["espuma_fora"]).add(c["espuma_dentro"]),
                        str(OUT / "junta-espuma.dxf"))
    escritos.append(f"  junta-espuma.dxf: o anel de {ESPUMA_LARG} mm, em espuma de silicone de "
                    f"células fechadas de {ESPUMA_ESP} mm")
    print("== vista")
    vista(pecas, c)

    print("== cupons")
    print("\n".join(linhas))
    print("== arquivos")
    print("\n".join(escritos))
    if falhas:
        print("== falhas")
        print("\n".join(f"  {f}" for f in falhas))
        return 1
    print(f"== {len(pecas)} peças, nenhuma falha")
    return 0


if __name__ == "__main__":
    sys.exit(main())
