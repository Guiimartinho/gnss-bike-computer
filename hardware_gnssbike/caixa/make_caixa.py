#!/usr/bin/env python3
"""The case around today's board: every feature in one place, and the PDF.

Until 2026-09-26 the only case was the concept of docs/13 (a drawing of
tools/docs/case_drawing.py, retired the same day), drawn around the OLD
55 mm board. This file is the case around the real one,
cad/gnssbike.kicad_pcb, 34 x 95 mm, read with every footprint's courtyard,
height and face, plus the GLB the 3D renderer uses. What the owner asked for
on 2026-09-26: the inside of the case, room to glue the cell, keys that
match the push buttons, the cuts to fit or glue the solar modules, something
transparent over the modules for the rain, a door over the USB-C, a cradle
for an external GNSS antenna, and a dry run of the whole case
(dry_run_caixa.py measures this file, caixa_cad.py builds it as solids).
Since 2026-10-27 the case is the rounded one the owner approved (part 12 of
12-revisao-da-caixa.md), to be printed in nylon by a service (MJF or SLS).

What is decided here (page 3 of the PDF repeats it):
  - 68 x 106 x 17,15 mm (the facet to 18,05), the height coming out of the
    stack: the cell on 0,15 of tape, the board, 3,0 mm of front parts under
    the glass, the glass glued under a lid whose plate is the 0,8 lip over
    its edge; plan corners of radius 10, walls 2 (1,6 at the ends), floor
    1,5;
  - one bevel round the whole top, ruled from a level foot up to the top
    face: 10 mm at 45 degrees on the long sides, which carry two solar
    modules each under clear covers, 5,5 beside the facet, 1,2 at both
    ends; rounds of 1,0 on the top edge, 1,2 at the bevel's foot and 2,0
    on the floor's edge;
  - the shell a tray up to one level parting plane 1,5 mm under the
    bevel's foot, the lid a deep cap down to it, held by four M2 from below;
  - the board 0,5 mm off the USB-C end, on the M2 bosses of its holes and
    four posts; the cell between three ribs; the display glued under the
    lid round the window, on four foam pads;
  - three square key caps through the lid, straight over the board's three
    switches, under a TPU membrane in a recess; a light-pipe window for the
    LEDs, a sealed window for the light sensor;
  - a low plateau of the lid below the keys with two module pockets under
    one clear cover; the USB-C opening closed by a TPU plug flush with the
    face; sound holes and a vent in the floor; a cradle for an external
    patch antenna (option).

Run:  python hardware_gnssbike/caixa/make_caixa.py (after the board's chain:
      it reads cad/gnssbike.kicad_pcb and the GLB that dry_run_pcb.py exports)
Out:  here, gnssbike-caixa.pdf (3 pages). The solids, the files to print and
      the 3D views come from caixa_cad.py.
"""

from __future__ import annotations

import math
import pathlib
import struct
import sys

import fitz
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent          # hardware_gnssbike/caixa
CAD = HERE.parent / "cad"                                # the board's sources
IMG = HERE.parents[1] / "docs" / "img" / "hardware"      # the rendered views
sys.path.insert(0, str(CAD))

import dry_run_pcb as DR      # noqa: E402
import footprints as FPS      # noqa: E402
import make_3d as M3          # noqa: E402
import make_dxf as MD         # noqa: E402
import make_pcb as MP         # noqa: E402

# ---------------------------------------------------------------- the case
# 60,2 x 107,4 since 2026-12-09, the owner's eleven decisions on the
# outside (part 13 of 12-revisao-da-caixa.md): the four bevel modules left
# (item 5), and the width now comes out of the cell and the seal round it
# at the parting plane - the 50 mm cell, 0,6 a side to the seal's inner rim
# and the seal's band of 4,5 (JUNTA_BANDA). 107,4 and not 106 so that the
# external antenna's cradle starts past the band at the far end and still
# keeps 0,7 off the board's top edge. Until then the bevel modules' pockets
# set the width: 62 in the concept of 2026-09-26, 63 for the union of the
# panels' outlines, 64 for the modules' tolerance, 68 for the pockets
# measured as solids.
# The plan's corners: 10 at the far end since 2026-10-27 (the rounded case);
# R_C_USB at the USB-C end since 2026-12-09, when the board went 3,07 left
# so that the display's active area is centred (the owner's option C):
# J101's opening comes 2,4 nearer the left corner, and a corner of 8 leaves
# it 2,0 of straight wall for the plug. H_C 111,0 and not 107,4 since
# 2026-12-10 (the owner's choice): the seal's tongue reaches 3,0 in from the
# skin, and in the shorter case it ran under J101 and the board's end at the
# USB-C end and under the display's corners round the far towers, so the lid
# could not come down onto them; 1,26 more at the USB-C end (FOLGA_PLACA)
# and 2,34 at the far end leave each 0,3 off the tongue (caixa_cad CC7).
W_C, H_C, R_C = 60.2, 111.0, 10.0
R_C_USB = 8.0
# The lid's plate: since 2026-10-27 the 0,8 lip over the glass's edge, which
# brings the glass under the face as on a Garmin; since 2026-12-09 1,65, the
# lip and the lens's recess over it (item 1), and the face rises from 17,15
# to 18,0. The height of the case comes out of the stack, under the parts
# held.
PAREDE, FUNDO, TAMPA = 2.0, 1.5, 1.65
# The lens (item 1): tempered glass LENTE_ESP thick, anti-reflective, its
# border printed black, on LENTE_COLA of double-sided adhesive on the lip,
# in a recess LENTE_REBAIXO deep, so that it sits flush with the face. It
# reaches LENTE_BORDA past the window (across, along), which its black
# border covers with the window's own edge and the glue: the border is as
# thin on both sides because the window is centred on the case. LENTE_FOLGA
# a side round it in the recess, for the print's +-0,36 on 40 mm (0,18 a
# side) and the glass's +-0,1; LENTE_R its corners.
LENTE_ESP, LENTE_COLA, LENTE_REBAIXO = 0.7, 0.15, 0.85
LENTE_BORDA, LENTE_FOLGA, LENTE_R = (1.4, 1.6), 0.25, 1.0
# The bevel runs round the whole top since 2026-10-27, ruled from the
# plan's outline at a level foot (Z_CINTURA) up to the top face's outline,
# so its angle changes along the way. CHANFRO is its run on the long sides
# beside the display, equal to its rise (45 degrees): 5,0 since 2026-12-09,
# when the modules left the bevels (item 5); until then 10, which their
# pockets needed. CHANFRO_FACETA beside the facet, which is 52,2 wide;
# CHANFRO_PONTA at both ends, nearly upright: 1,2 is the least whose foot's
# round builds (armadilhas-hardware.md). The far end was 6 in the concept;
# the owner made it upright on 2026-10-27, because at 6 the external
# antenna's patch stood 22,8 mm3 outside the case.
CHANFRO, CHANFRO_FACETA, CHANFRO_PONTA = 5.0, 2.5, 1.2
# where (plan y) the long side's bevel narrows to the facet's: past the
# display's pocket (to 73,0) and short of the facet's cover (from 90,25)
TRANS = (75.4, 89.4)
# the top face's corners: at the far end the plan's radius less the bevel,
# so that their arcs start where the plan's do; at the USB-C end 6
R_TOPO, R_BASE = R_C - CHANFRO_PONTA, 6.0
# the rounds: the top face's edge, the bevel's foot, the floor's edge
R_ARESTA, R_PE_CHANFRO, R_FUNDO = 1.0, 1.2, 2.0
# the parting line: one level plane Z_PARTICAO where the shell (a tray)
# meets the lid (a deep cap), marked all round by a groove SULCO deep and
# tall. Until 2026-12-09 it sat 1,5 under the bevel's foot, then at 7,15;
# it stays at 5,65, by the cell's middle, where the seal runs round the cell.
Z_PARTICAO, SULCO = 5.65, (0.3, 0.4)
# the board's end off the USB-C end's wall: 1,76 since 2026-12-10 (0,5 until
# then), so that J101's mouth, 0,46 past the board's end, stands 0,3 off the
# seal's tongue, CANAL_CENTRO + RESSALTO_LARG / 2 = 3,0 in from the skin
FOLGA_PLACA = 1.76
# ------------------------------------------------------- the parts held
# DISPLAY_VAO 3,0, not 2,6: the receiver MAX-F10S is 2,7 at most (its
# datasheet's cota C) and sits under the glass; 0,3 of air over it. The
# board is 0,4 lower for it, and the cell ends 0,3 above the floor.
# Since 2026-10-18 the outline is the union of the JDI, the Sharp and the
# Azumo module around the same active area (make_dxf.PAINEIS_X, DISPLAY_ALT),
# and the thickness the JDI's 2,2, the thickest of the three; the Azumo is
# 2,08, with a strip behind it that the board keeps clear (FAIXA_AZUMO).
DISPLAY_W = MD.PAINEIS_X[1] - MD.PAINEIS_X[0]
DISPLAY_H, DISPLAY_ESP, DISPLAY_VAO = MD.DISPLAY_ALT, 2.2, 3.0
JANELA_W, JANELA_H = 36.28, 59.8                  # viewing area
ARO_JANELA, FITA_DISPLAY = 0.3, 0.2               # lid rim over the glass, tape
# The JDI LPM027M128C the owner bought (2026-10-21) inside that union (spec
# Rev.02 p. 34, display-dual card): 62,5 x 42,2 x 2,2, its tail edge 0,82
# inside the union's (the Sharp's glass reaches further) and its far edge on
# the union's; along y 1,92 inside the union's top end (the Azumo's roll)
# and 0,15 inside its key end. Since 2026-10-26 the lid holds the JDI alone:
# the union's pocket let it slide 2,8 mm across and 1,9 along, enough for
# its tails to miss J401 and J402. FOLGA_TELA a side between the glass and
# what holds it (the right bevel's face, and tabs under the lid elsewhere,
# ABA_TELA tall with a lead-in): the JDI's +-0,2 and the print's 0,1.
JDI_W, JDI_H, JDI_DX, JDI_DY = 42.2, 62.5, 0.82, 1.92
FOLGA_TELA, ABA_TELA, ABA_ENTRADA = 0.35, 1.7, 0.6
# The JDI's two tails along its tail edge (p. 34): the centre from the
# outline's end at the top of the case, and the width where each leaves the
# outline (the LCD's neck, 9,47; the light's strip, 3,0)
CAUDAS_JDI = ((31.25, 9.47), (16.55, 3.0))
# Under the display: four pads of soft foam (EVA or PE, 3,5 to 4 mm before
# compression) on bare board at the glass's corners, which push the glass up
# into the lid's tape as the lid closes. ESPUMA a side; where each sits is
# found from the board's courtyards, ESPUMA_LIVRE clear of them
ESPUMA, ESPUMA_LIVRE = 5.0, 0.5
# The cell is a shelf part from AliExpress, the owner's requirement of
# 2026-10-26: a 705050 LiPo (7 x 50 x 50, 2500 mAh) whose protection board
# folds over one end, up to 4 mm more. Until then the case held a 60 x 36 x
# 7 pack made to order, and between its ribs there were 60,5 mm, which a
# 703660 off the shelf with its board folded over (61 to 64) does not go in.
# CELULA_ESP nominal, CELULA_ESP_MAX the most the order admits; the cell lies
# on FITA_CELULA of acrylic tape (0,15 since 2026-10-27, the 0,5 foam until
# then: the owner's height of part 12). Over the thickest cell CELULA_TETO
# up to the board's back, as until then: the back parts over it and room
# for the cell to swell; CELULA_VAO is what the back parts may take of it
# (1,2 until then, measured from a cell 0,5 lower). 0,65 is D105, the
# tallest back part over the cell in the JDI's build, which leaves 0,45 over
# the thickest cell; part 12 had counted RT101 alone (0,55; 0,4 in its
# table). J403 (1,0) goes in the Sharp's build only.
CELULA_W, CELULA_H, CELULA_ESP, CELULA_VAO = 50.0, 54.0, 7.0, 0.65
CELULA_ESP_MAX, FITA_CELULA, CELULA_TETO = 7.4, 0.15, 1.1
PLACA_W, PLACA_H, PLACA_ESP = MD.W, MD.H, 0.8
# the display's shadow on the board, from make_dxf: the same numbers the
# board's ME2 rule and the zonas.dxf use, so that the two cannot disagree
SOMBRA_DISPLAY = (MD.DISPLAY_Y1 - MD.DISPLAY_ALT, MD.DISPLAY_Y1)
# along the board: its protection board end toward the USB-C, where the
# cable goes to J102, kept 2,5 mm off J103 and the buzzer, which hang from
# the board's back down to z 6,7 and 7,5 at board y 70; RT101 stays over it
SOMBRA_CELULA = (13.5, 67.5)
MODULO_W, MODULO_H, MODULO_ESP = 23.0, 8.0, 1.8   # ANYSOLAR KXOB25-05X3F
# Its datasheet (preliminary, 2026-09, p. 3): 23 x 8 x 1,8 with +-0,3 on
# every dimension unless stated otherwise, and two pads on the back, one at
# each end, 2,0 along the module and 7,4 across it, + at one end and - at
# the other. Until 2026-10-19 the pockets had 0,2 a side and 0,1 of depth,
# from the nominal size: a module at the top of the tolerance did not go in,
# and one on the 0,5 mm tape the hardware list asked for stood 0,4 proud of
# the pocket, lifting the cover off the glue line that keeps the rain out.
MODULO_TOL = 0.3
# under each module, a thin double-sided acrylic tape (the class of 3M
# 9080A, 0,15 mm); the 0,5 mm foam tape is the cell's
MODULO_FITA = 0.15
# the pocket's depth under the cover: the thickest module on its tape, and
# 0,1 of air under the cover
MODULO_BOLSO = MODULO_ESP + MODULO_TOL + MODULO_FITA + 0.1
# the soldered wire's joint on each pad, which the pocket's floor has to let
# drop through: a slot under the middle of the pad, along x and along y
FIO_SOLDA = (1.6, 3.0)
COBERTURA_ESP = 0.6                               # clear cover thickness
# TS-1088R over the board: its 2,0 and the 0,05 of solder its 3D model sits
# on (until 2026-10-26 the key's foot was 0,05 into the plunger: caixa_cad)
TECLA_ALT, TECLA_CURSO = 2.05, 0.2
# The key's top stops this far under the membrane. Until 2026-10-19 it was
# flush, so the stack (board on its bosses, the switch's 2,0, the printed
# key, the lid) had no room either way, and the switch's travel is 0,2
# +-0,1: a stack 0,1 tall holds the switch pressed. 0,15 of air was dead
# travel under the finger; 0,4 since 2026-10-26, the stack at its worst
# (bosses and walls printed 0,1 off each, the board 0,8 +-0,08, the
# switch +-0,1, the key and the lid's plate 0,1 each: caixa_cad CC14), so
# that no key presses itself whatever the print does.
TECLA_FOLGA = 0.4
# ------------------------------------------------ where everything sits
# The display sits in the case and the board under it, each where it serves
# (the board and the case are independent: the owner's rule). X_REF is where
# a board centred across the case starts, the frame make_dxf.py gives the
# panels' outlines in. Since 2026-10-26 the JDI sits TELA_NA_PLACA right of
# that frame against the board, which its tails want: they then reach J401
# and J402 for any height they leave the glass at, and their stiffened ends
# still lie straight (caixa_cad CC13). Since 2026-12-09 the board sits
# PLACA_DESLOC left of X_REF so that the display's active area is on the
# case's centre line (the owner's option C; until then the board was 0,7
# left and the active area 2,4 right of the line), and the keys come 3,07
# left of the line with it.
TELA_NA_PLACA = 1.4
X_REF = (W_C - PLACA_W) / 2.0
PLACA_X0 = W_C / 2.0 - MD.ATIVA_C[0] - TELA_NA_PLACA
PLACA_DESLOC = X_REF - PLACA_X0
TELA_DESLOC = TELA_NA_PLACA - PLACA_DESLOC
PLACA_Y0 = H_C - PAREDE - FOLGA_PLACA - PLACA_H
# The stack, from the floor up (since 2026-10-27; until then from a face
# fixed at 18,2 down): the cell on its tape, the room over the thickest
# cell, the board, the front parts under the glass, the glass glued under
# the lid round the window, the lid. The face comes out at 18,0.
CELULA_Z0 = FUNDO + FITA_CELULA
CELULA_Z1 = CELULA_Z0 + CELULA_ESP
PLACA_Z0 = CELULA_Z0 + CELULA_ESP_MAX + CELULA_TETO
PLACA_Z1 = PLACA_Z0 + PLACA_ESP                   # board top face
DISPLAY_Z0 = PLACA_Z1 + DISPLAY_VAO
DISPLAY_Z1 = DISPLAY_Z0 + DISPLAY_ESP
TAMPA_Z0 = DISPLAY_Z1 + FITA_DISPLAY              # the plate's underside
T_C = TAMPA_Z0 + TAMPA                            # the face
Z_CINTURA = T_C - CHANFRO                         # the bevel's foot, level all round
# ------------------------------------------------------------ the keypad
# Items 2 to 4 of the owner's decisions (2026-12-09): a keypad printed in
# TPU of two colours in one part, black with translucent windows, pressed
# from inside. A hole in the lid for each key cap, TECLA_FOLGA_FURO round
# it; the cap TECLA_CAPA, its middle TECLA_DESLOC below the switch's, away
# from the display, TECLA_SALIENCIA over the face; the windows of D103, D104
# and D601 and the light sensor's (JANELAS, their diameters), flush with
# the face; a sheet MANTA_ESP thick under the lid, its bottom flat (it
# prints on the bed, every wall upright, no support), thinned from the top
# round each cap to the web the cap tilts on (one thickness a key until the
# coupons choose; its display side is a hinge); a nylon frame QUADRO_ESP
# under the sheet, screwed to the lid, whose ridge squeezes the sheet's edge
# against the lid; a nylon pin under each key, which floats in the frame
# between the sheet and the switch, so that a stack off by +-0,24 lifts the
# key or leaves dead travel, and never presses the switch. The measures are
# the coupons' (cupons.py reads them here); in the case the sheet is two
# islands, the keys' band and the light sensor's, so that the frame stays
# clear of J102 and its plug.
TECLA_CAPA = (4.6, 3.5)                          # x, y
TECLA_FOLGA_FURO = 0.3
TECLA_FURO = (TECLA_CAPA[0] + 2 * TECLA_FOLGA_FURO, TECLA_CAPA[1] + 2 * TECLA_FOLGA_FURO)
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
PINO_GUIA, PINO_ALOJAMENTO = 2.5, 3.5           # MJF: 0,25 a side (CC14)
LUZ_PAREDE = 0.9                                 # the light channels' walls: 0,8 left D103 and D104 tangent
BOSSA_QUADRO_D, BOSSA_QUADRO_FURO = 5.0, 1.7
FURO_QUADRO = 4.2                                # the M2 x 5's blind hole: 3,7 of bite and 0,5
# the levels: the sheet's bottom, the frame's top and bottom
Z_MANTA = TAMPA_Z0 - MANTA_ESP
Z_QUADRO1 = Z_MANTA - QUADRO_VAO
Z_QUADRO0 = Z_QUADRO1 - QUADRO_ESP
# the frame's two ears, where its M2 x 5 go up into the lid's bosses: past
# the board's edges, so that they can come down to the coupons' height over
# the board's face (0,55 to 1,85), over the cell
Z_ORELHA0, Z_ORELHA1 = PLACA_Z1 + 0.55, PLACA_Z1 + 1.85
# ------------------------------------------------------------- the seal
# Item 8: a ring of closed-cell silicone foam ESPUMA_JUNTA_ESP thick (a
# sheet of 1/8 in), cut ESPUMA_JUNTA_LARG wide, sits in a groove of the
# shell, and a tongue of the lid squeezes it until the lid lands on the
# shell's outer edge, nylon on nylon (the hard stop): the squeeze is drawn,
# not torqued. APERTO nominal, inside the 25 to 35 % Rogers gives for such
# foam. Until 2026-12-09 a sheet of 1/16 in in a groove 2,4 deep: with HP's
# +-0,42 in Z on the groove and on the tongue (PA 11, Cpk 1,33), -7 to 67 %,
# the low end a gap; at 1/8 in, 12 to 48 % (caixa_cad CC9). Item 9: the four
# screws come in from below into bosses hanging from the lid; each boss goes
# down a walled pocket of the shell (a tower). Three towers open only outside
# the seal, so their screws need no seal of their own: the groove's path
# swings in round each, TORRE_PAREDE of wall from the pocket. The fourth,
# TORRE_VEDADA, stands inside the seal since 2026-12-10 (see PARAFUSO_TAMPA).
# The coupons' measures (cupons.py reads them here).
ESPUMA_JUNTA_ESP, ESPUMA_JUNTA_LARG = 3.2, 2.0
CANAL_LARG, CANAL_PROF = 2.2, 3.5                # the groove, 0,1 a side round the foam
RESSALTO_LARG = 1.4                              # the tongue, 0,4 a side in the groove
APERTO = 0.30                                    # the squeeze, of the foam's thickness
RESSALTO_ALT = CANAL_PROF - ESPUMA_JUNTA_ESP * (1 - APERTO)
CANAL_CENTRO = 2.3                               # the groove's middle, in from the skin
CANAL_PAREDE = 1.1                               # solid each side of the groove
BORDA_INTERNA_BAIXA = 0.3                        # the groove's inner wall, under the stop
DEGRAU_TAMPA = 1.0                               # the lid's ledge over the groove, tall
TORRE_PAREDE = 1.0                               # round each tower's pocket
TORRE_FOLGA = 0.5                                # the pocket round the lid's boss, a side
# where the path leaves a side to swing in round a tower, the side and the
# swing meet in a spur 35 degrees wide; since 2026-12-10 an opening of the
# plan rounds it to CURVA_JUNTA (until then a closing of 1,5, which left it)
CURVA_JUNTA = 2.5
JUNTA_BANDA = CANAL_CENTRO + CANAL_LARG / 2 + CANAL_PAREDE   # the skin to the inner rim
# ------------------------------------------------------ the Garmin male
# Item 10: the quarter-turn male under the floor, its body GARMIN_PESCOCO
# across and GARMIN_ALTURA tall, two tabs GARMIN_ABA_LARG wide between
# parallel sides, along x, GARMIN_PONTA tip to tip and GARMIN_ABA thick at
# the body's end; an arrow toward the far end engraved on its face. The
# coupons print 12 males, tips of 28,0 to 28,6 and tabs of 1,4 to 1,75: the
# one that turns home firm in the owner's mount replaces GARMIN_PONTA and
# GARMIN_ABA. Until then the middle tip and chadkirby's tab.
GARMIN_PONTAS = (28.0, 28.3, 28.6)
GARMIN_ABAS = (1.4, 1.5, 1.6, 1.75)
GARMIN_PESCOCO, GARMIN_ALTURA, GARMIN_ABA_LARG = 24.9, 3.0, 10.5
GARMIN_RAIO_ABA = 0.5            # the tabs' corners, which lead them under the lip
GARMIN_PONTA, GARMIN_ABA = 28.3, 1.5
# the bevel solid's thickness, square to its slope: the plain wall since
# 2026-12-09; until then 3,45, which the module pockets and their covers
# needed with 0,5 of wall behind
CHANFRO_ESP = PAREDE
# The facet below the keys. Until 2026-10-26 it was built into the lid and
# stood 1,95 over its top, which then had no flat face to print on; from
# then a part of its own, glued on the lid's flat top and located by two
# pins of 1,75 mm filament. Since 2026-10-27, with the case printed in
# powder (MJF or SLS: no supports), it is again the lid's own: a low
# plateau FACETA_SOBE over the face, its pockets' floor FACETA_FUNDO thick
# hanging under the plate. 0,9 is the least over J101 (3,32 tall in its 3D
# body): the floor's underside keeps 0,33 off it. FACETA_PAREDE round the
# cover's recess; R_FACETA its corners.
# Since 2026-12-09 the plateau is flush with the face, which the lens's
# recess brought up 0,85: the pockets' floor stays where it was.
FACETA_FUNDO, FACETA_SOBE, FACETA_PAREDE, R_FACETA = 0.5, 0.0, 1.0, 2.5
# The USB-C opening and its plug. Until 2026-10-26 a hinged door covered a
# 10 x 4,16 notch; the case measured as solids found the door's hinge lugs
# floating over the shell's wall (they would print in the air), and the
# notch kept any cable's overmold (USB-IF: up to 12,35 x 6,5) on the wall,
# 2,04 mm short of the receptacle's face: the plug went in 4,6 of its 6,65.
# Now the opening is the overmold's size, through the wall, with corners of
# R_ABERTURA: 0,5 keeps 0,19 mm off the overmold's corners, as its sides
# keep (at 1,0 a square overmold touched them). Until 2026-10-27 a TPU plug
# with a flange and a pull tab closed it; since then the plug is flush with
# the end's sloped face (the case's own skin where the opening is), its body
# down to TAMPAO_LIVRE off the receptacle's face.
USB_CAPA = (12.35, 6.5)                           # the overmold, w x h
USB_ABERTURA, R_ABERTURA = (13.0, 7.0), 0.5       # the opening for it
USB_ALT = 3.26                                    # the receptacle's height on the board
TAMPAO_LIVRE = 0.4
# Item 6 (2026-12-09): the plug is printed in TPU, the opening's size through
# the end wall (TAMPAO_LIVRE off the receptacle's face in front of it); two
# ribs round it, TAMPAO_ANEL proud and wide, at TAMPAO_ANEIS behind the
# sloped face, press the opening's walls, and a strap from
# its face's lower edge, ALCA_LARG x ALCA_ESP, runs down the end wall and
# under the floor, where its T head (ALCA_T: across, along, thick) is pushed
# through a slot of the floor (FENDA_ALCA) into a pocket over it, the floor
# ALCA_PISO thicker inside there; ALCA_Y the slot's middle, from the end.
TAMPAO_ANEL = (0.3, 0.5)
TAMPAO_ANEIS = (0.4, 1.2)
ALCA_LARG, ALCA_ESP = 3.0, 0.8
ALCA_T = (6.0, 1.6, 1.0)
FENDA_ALCA = (4.4, 1.0)
ALCA_PISO, ALCA_Y = 1.5, 7.0
ALCA_Z0 = 1.0                    # the pocket's floor: 1,0 of floor under the T's arms
# The lid's two end walls are PAREDE_PONTA thick, square to the face, from
# the parting line up (since 2026-10-27). Leaning in with the face, a wall
# of PAREDE came 0,08 mm from the board's edge at the USB-C end, which sits
# FOLGA_PLACA off the shell's wall, and its skirt under the opening passed
# 0,04 from the receptacle's mouth as the lid came down.
PAREDE_PONTA = 1.6
# the cradle for an external GNSS patch antenna, an option the owner wants
# to keep: 12 x 12 x 4 mm, standing against the far end between two ribs,
# its U.FL pigtail to J302 on the board. Its slot starts BERCO_DESLOC past
# the seal's inner rim since 2026-12-09 (until then 0,5 off the shell's
# wall), and the rim is its front lip.
ANT_EXT_W, ANT_EXT_H, ANT_EXT_ESP, ANT_EXT_FOLGA = 12.0, 12.0, 4.0, 0.3
BERCO_DESLOC = 0.1
# Item 7 (2026-12-09): the floor's holes behind ePTFE patches glued inside,
# an acoustic one over the buzzer's holes and a high-airflow one over the
# barometer's vent, each in a recess RESPIRO_REBAIXO deep (the patch and its
# adhesive ring, RESPIRO_ESP thick), RESPIRO_BORDA of adhesive round the holes.
RESPIRO_ESP, RESPIRO_REBAIXO, RESPIRO_BORDA = 0.3, 0.4, 2.0
COBERTURA_FOLGA = 1.0                             # cover pocket around the modules
# a side, round the module: along it, its tolerance and 0,1 for the print;
# across it, the tolerance alone, which is what the bevel's ramp has room
# for (the largest module, 8,3, still has 0,15 a side)
MODULO_FOLGA = MODULO_TOL + 0.1
MODULO_FOLGA_L = MODULO_TOL
# fasteners. Since 2026-10-27 (the owner's choice) the lid's four screws
# come in from below: through the shell's floor, their heads sunk in a
# counterbore, into a boss that hangs from the lid, whose top keeps no hole
# for the rain. Each corner of the floor is PE_BOSSA thicker inside, round
# the counterbore's end; the lid's boss stops VAO_BOSSA above it, so the
# screw pulls the lid onto the shell's walls (the parting line, which then
# takes the clamping) and never onto the boss. 6,5 and not 5,5 off the edges
# since 2026-10-27: with the plan's corners of 10 a boss at 5,5 ran into the
# shell's wall, at 6,5 0,55 is left. The blind hole is 7,5 and not 9: at the
# far corners the bevel leans in over the boss, and a hole of 9 came 0,21
# from the face of the concept's body. Until then the counterbore's ceiling
# was drawn as two bridging layers of the FDM print; powder prints it as is.
# The tower by the USB-C end's left corner, TORRE_VEDADA, inside the seal
# since 2026-12-10 (the owner's choice, item 9's alternative): the board's
# left edge passes 3,5 from that corner's tower, where the seal's swing
# round it needs 5,8, and no length of case clears it. Its pocket keeps
# CANAL_PAREDE off the groove, its boss BOSSA_VEDADA_D passes 0,5 off the
# board's edge, and its screw is a sealing one, an O-ring under the head on
# the counterbore's smoothed floor.
TORRE_VEDADA, BOSSA_VEDADA_D = 2, 4.5
PARAFUSO_TAMPA = ((6.5, 6.5), (W_C - 6.5, 6.5),
                  (JUNTA_BANDA + BOSSA_VEDADA_D / 2 + TORRE_FOLGA, H_C - R_C_USB), (W_C - 6.5, H_C - 6.5))
FURO_M2 = 2.4                                     # an M2's clearance hole: prints near 2,2
REBAIXO_M2 = (5.0, 1.8)                           # counterbore for its pan head (4,0 x 1,6), a driver's room
# VAO_BOSSA 0,6 since 2026-12-09: the lid's boss (13,55 tall) and the pocket's
# floor (3,15 under the rim) each +-0,42 in Z in PA 11, 0,59 together
PE_BOSSA, VAO_BOSSA, FURO_CEGO_TAMPA, PE_BOSSA_R = 1.0, 0.6, 7.5, 3.5
# the bosses' hole for an M2 self-tapping screw: 1,7 drawn prints near 1,6
BOSSA_D, BOSSA_FURO, BOSSA_PLACA_D, PILAR_D = 5.0, 1.7, 4.5, 3.0
BOSSAS_TAMPA_D = tuple(BOSSA_VEDADA_D if i == TORRE_VEDADA else BOSSA_D for i in range(len(PARAFUSO_TAMPA)))

COR_CAIXA = (0.22, 0.23, 0.26)
COR_TAMPA = (0.27, 0.28, 0.31)
COR_CELULA = (0.30, 0.31, 0.34)
COR_DISPLAY = (0.13, 0.14, 0.17)
COR_JANELA = (0.55, 0.58, 0.55)
COR_MODULO = (0.06, 0.08, 0.14)
COR_COBERTURA = (0.70, 0.78, 0.82)
COR_TECLA = (0.09, 0.09, 0.10)                     # black TPU
COR_JANELA_TPU = (0.86, 0.90, 0.92)               # translucent TPU
COR_LENTE = (0.55, 0.62, 0.68)


# ------------------------------------------------------------ geometry
def secao_fora(z: float) -> dict:
    """The outside's cross-section at height z, as its outline's terms: xl
    the long sides' inset where the modules are, xf beside the facet, ye at
    both ends, ra and rb the corners' radii at the far and the USB-C end.
    The plan under the bevel's foot, the ruled bevel interpolated over it."""
    f = min(max((z - Z_CINTURA) / (T_C - Z_CINTURA), 0.0), 1.0)
    return dict(xl=CHANFRO * f, xf=CHANFRO_FACETA * f, ye=CHANFRO_PONTA * f,
                ra=R_C + (R_TOPO - R_C) * f, rb=R_C_USB + (R_BASE - R_C_USB) * f)


def contorno_secao(p: dict, n: int = 8) -> list:
    """A cross-section's outline in the plan (y down) as a closed polyline,
    n points an arc: the long sides p["xl"] in where the modules are and
    p["xf"] beside the facet, an S of two arcs between them at TRANS, both
    ends p["ye"] in, the corners p["ra"] at the far end and p["rb"] at the
    USB-C end. caixa_cad.contorno draws the same outline as a wire."""
    xl, xf, ye, ra, rb = p["xl"], p["xf"], p["ye"], p["ra"], p["rb"]
    pts = []

    def arco(cx_, cy_, r, a0, a1):
        for k in range(1, n + 1):
            a = math.radians(a0 + (a1 - a0) * k / n)
            pts.append((cx_ + r * math.cos(a), cy_ + r * math.sin(a)))
    y1, y2 = TRANS
    s_l, s_f = xl - xf, TRANS[1] - TRANS[0]
    th = 2 * math.degrees(math.atan2(s_l, s_f)) if abs(s_l) > 1e-6 else 0.0
    rs = s_f / (2 * math.sin(math.radians(th))) if th else 0.0
    # the far end's right corner, down the right side to the USB-C end
    pts.append((W_C - xl - ra, ye))
    arco(W_C - xl - ra, ye + ra, ra, -90, 0)
    if th:
        pts.append((W_C - xl, y1))
        arco(W_C - xl + rs, y1, rs, 180, 180 - th)
        arco(W_C - xf - rs, y2, rs, -th, 0)
    pts.append((W_C - xf, H_C - ye - rb))
    arco(W_C - xf - rb, H_C - ye - rb, rb, 0, 90)
    # across the USB-C end and up the left side
    pts.append((xf + rb, H_C - ye))
    arco(xf + rb, H_C - ye - rb, rb, 90, 180)
    if th:
        pts.append((xf, y2))
        arco(xf + rs, y2, rs, 180, 180 + th)
        arco(xl - rs, y1, rs, th, 0)
    pts.append((xl, ye + ra))
    arco(xl + ra, ye + ra, ra, 180, 270)
    return pts


def contorno_arredondado(x0, y0, x1, y1, r, n=6, rb=None):
    """A rounded rectangle as a closed polyline (y down), n points per corner;
    the corners at y1 (the USB-C end) of radius rb when given."""
    pts = []
    rb = r if rb is None else rb
    cantos = ((x1 - r, y0 + r, -90.0, r), (x1 - rb, y1 - rb, 0.0, rb),
              (x0 + rb, y1 - rb, 90.0, rb), (x0 + r, y0 + r, 180.0, r))
    for cx, cy, a0, r in cantos:
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def disco_menos_retangulo(cx, cy, r, hx, hy, n=12):
    """The regular polygon of poligono_regular less a centred rectangle of
    half sides hx, hy (hx < r), as convex pieces with the outline's winding:
    the two sides beyond x = +-hx, then the caps beyond y = +-hy."""
    disco = poligono_regular(cx, cy, r, n)
    if sum(disco[i][0] * disco[(i + 1) % n][1] - disco[(i + 1) % n][0] * disco[i][1] for i in range(n)) < 0:
        disco = disco[::-1]

    def corte(poli, eixo, lim, sinal):
        out = []
        for i in range(len(poli)):
            a, b = poli[i], poli[(i + 1) % len(poli)]
            da, db = sinal * (a[eixo] - lim), sinal * (b[eixo] - lim)
            if da >= 0:
                out.append(a)
            if (da >= 0) != (db >= 0):
                t = da / (da - db)
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        return out

    pecas = [corte(disco, 0, cx - hx, -1.0), corte(disco, 0, cx + hx, 1.0)]
    for sinal in (-1.0, 1.0):
        pecas.append(corte(corte(corte(disco, 1, cy + sinal * hy, sinal), 0, cx - hx, 1.0), 0, cx + hx, -1.0))
    return [p for p in pecas if len(p) >= 3 and abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1]
                                                       for i in range(len(p)))) > 1e-6]


def poligono_regular(cx, cy, r, n=12):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n))
            for k in range(n)]


def triangular(pts):
    """Ear clipping of a simple polygon (any winding), as index triples."""
    n = len(pts)
    if n < 3:
        return []
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1]
               for i in range(n))
    idx = list(range(n)) if area > 0 else list(range(n))[::-1]

    def convexo(a, b, c):
        return ((pts[b][0] - pts[a][0]) * (pts[c][1] - pts[a][1])
                - (pts[b][1] - pts[a][1]) * (pts[c][0] - pts[a][0])) > 1e-12

    def dentro(p, a, b, c):
        def s(u, v, w):
            return (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
        d1, d2, d3 = s(pts[a], pts[b], p), s(pts[b], pts[c], p), s(pts[c], pts[a], p)
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))

    out = []
    guarda = 0
    while len(idx) > 3 and guarda < 10 * n:
        guarda += 1
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if not convexo(a, b, c):
                continue
            if any(dentro(pts[j], a, b, c) for j in idx if j not in (a, b, c)):
                continue
            out.append((a, b, c))
            del idx[k]
            break
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


class Malha:
    """A pile of triangles with a colour each, in mm, y down, z up."""

    def __init__(self):
        self.tris: list = []
        self.cols: list = []

    def tri(self, a, b, c, cor):
        self.tris.append(np.array([a, b, c], dtype=np.float64))
        self.cols.append(np.array(cor))

    def quad(self, a, b, c, d, cor):
        self.tri(a, b, c, cor)
        self.tri(a, c, d, cor)

    def caixa(self, x0, y0, z0, x1, y1, z1, cor):
        b = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
        t = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        self.quad(b[0], b[3], b[2], b[1], cor)
        self.quad(t[0], t[1], t[2], t[3], cor)
        for k in range(4):
            a, c = k, (k + 1) % 4
            self.quad(b[a], b[c], t[c], t[a], cor)

    def extrusao(self, pts, z0, z1, cor):
        """Any simple polygon (plan, y down) extruded between two heights."""
        for a, b, c in triangular(pts):
            self.tri((*pts[a], z0), (*pts[c], z0), (*pts[b], z0), cor)
            self.tri((*pts[a], z1), (*pts[b], z1), (*pts[c], z1), cor)
        n = len(pts)
        for k in range(n):
            a, b = pts[k], pts[(k + 1) % n]
            self.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1), cor)

    def anel(self, fora, dentro, z0, z1, cor, so_segmentos=None):
        """The wall between two closed polylines of equal length; a subset
        of segment indices when the wall is not the whole ring."""
        n = len(fora)
        segs = range(n) if so_segmentos is None else so_segmentos
        for k in segs:
            a, b = fora[k], fora[(k + 1) % n]
            c, d = dentro[k], dentro[(k + 1) % n]
            self.quad((a[0], a[1], z0), (b[0], b[1], z0), (d[0], d[1], z0), (c[0], c[1], z0), cor)
            self.quad((a[0], a[1], z1), (c[0], c[1], z1), (d[0], d[1], z1), (b[0], b[1], z1), cor)
            self.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1), cor)
            self.quad((c[0], c[1], z0), (c[0], c[1], z1), (d[0], d[1], z1), (d[0], d[1], z0), cor)

    def placa_com_furos(self, x0, y0, x1, y1, z0, z1, furos, cor):
        """A plate minus rectangular holes: the grid of cells between the
        holes' edges, every cell wholly inside a hole left out."""
        xs = sorted({x0, x1} | {f[0] for f in furos if x0 < f[0] < x1} | {f[2] for f in furos if x0 < f[2] < x1})
        ys = sorted({y0, y1} | {f[1] for f in furos if y0 < f[1] < y1} | {f[3] for f in furos if y0 < f[3] < y1})
        for i in range(len(xs) - 1):
            for j in range(len(ys) - 1):
                cx, cy = (xs[i] + xs[i + 1]) / 2.0, (ys[j] + ys[j + 1]) / 2.0
                if any(f[0] <= cx <= f[2] and f[1] <= cy <= f[3] for f in furos):
                    continue
                self.caixa(xs[i], ys[j], z0, xs[i + 1], ys[j + 1], z1, cor)

    def prisma_yz(self, poligono_xz, y0, y1, cor):
        """A polygon in the (x, z) plane extruded along y."""
        pts = [(x, z) for x, z in poligono_xz]
        for a, b, c in triangular(pts):
            self.tri((pts[a][0], y0, pts[a][1]), (pts[b][0], y0, pts[b][1]), (pts[c][0], y0, pts[c][1]), cor)
            self.tri((pts[a][0], y1, pts[a][1]), (pts[c][0], y1, pts[c][1]), (pts[b][0], y1, pts[b][1]), cor)
        n = len(pts)
        for k in range(n):
            a, b = pts[k], pts[(k + 1) % n]
            self.quad((a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]), cor)

    def prisma_xz(self, poligono_yz, x0, x1, cor):
        """A polygon in the (y, z) plane extruded along x."""
        pts = [(y, z) for y, z in poligono_yz]
        for a, b, c in triangular(pts):
            self.tri((x0, pts[a][0], pts[a][1]), (x0, pts[c][0], pts[c][1]), (x0, pts[b][0], pts[b][1]), cor)
            self.tri((x1, pts[a][0], pts[a][1]), (x1, pts[b][0], pts[b][1]), (x1, pts[c][0], pts[c][1]), cor)
        n = len(pts)
        for k in range(n):
            a, b = pts[k], pts[(k + 1) % n]
            self.quad((x0, a[0], a[1]), (x1, a[0], a[1]), (x1, b[0], b[1]), (x0, b[0], b[1]), cor)

    def cilindro(self, cx, cy, r, z0, z1, cor, r_furo=0.0, n=12):
        if r_furo > 0:
            self.anel(poligono_regular(cx, cy, r, n), poligono_regular(cx, cy, r_furo, n), z0, z1, cor)
        else:
            self.extrusao(poligono_regular(cx, cy, r, n), z0, z1, cor)

    def arrays(self):
        if not self.tris:
            return np.zeros((0, 3, 3)), np.zeros((0, 3))
        return np.array(self.tris), np.array(self.cols)

    def stl(self, caminho: pathlib.Path) -> int:
        """Binary STL, in mm, in the printer's frame. The plan here has y
        down and z up, which is a mirror image of the real thing, and an STL
        reader takes x, y, z as they come: until 2026-10-26 every part came
        out mirrored, and the board's bosses landed where the board has no
        holes. So y goes to H_C - y, and each triangle's winding turns over
        with it, to keep its normal pointing out."""
        with open(caminho, "wb") as f:
            f.write(b"gnssbike case, generated by make_caixa.py".ljust(80, b"\0"))
            f.write(struct.pack("<I", len(self.tris)))
            for t in self.tris:
                p = np.array([[v[0], H_C - v[1], v[2]] for v in (t[0], t[2], t[1])])
                n = np.cross(p[1] - p[0], p[2] - p[0])
                ln = np.linalg.norm(n)
                n = n / ln if ln > 0 else n
                f.write(struct.pack("<3f", *n))
                for v in p:
                    f.write(struct.pack("<3f", *v))
                f.write(struct.pack("<H", 0))
        return len(self.tris)


def quadrado(cx, cy, lado):
    return (cx - lado / 2, cy - lado / 2, cx + lado / 2, cy + lado / 2)


# ------------------------------------------------------------ the board
def ler_placa():
    pecas, _pads, _seg, _vias, _cortes = DR.ler(CAD / "gnssbike.kicad_pcb")
    for ref, p in pecas.items():
        nome_fp = FPS.FP.get(ref, ("", 0, 0))[0]
        alt = DR.altura_do_footprint(nome_fp) if nome_fp else None
        p["altura"] = alt[0] if alt else 1.0
    return pecas


def caixa_na_caixa(p):
    x0, y0, x1, y1 = p["caixa"]
    return (PLACA_X0 + x0, PLACA_Y0 + y0, PLACA_X0 + x1, PLACA_Y0 + y1)


def teclas(pecas):
    return [p for ref, p in sorted(pecas.items()) if ref.startswith("SW")]


# ----------------------------------------------------------- features
class Caixa:
    """Every feature of the proposal, in the case's frame, computed once from
    the board so that the 2D, the 3D and the STL cannot disagree."""

    def __init__(self, pecas):
        self.pecas = pecas
        self.fora = contorno_arredondado(0.0, 0.0, W_C, H_C, R_C, rb=R_C_USB)
        self.dentro = contorno_arredondado(PAREDE, PAREDE, W_C - PAREDE, H_C - PAREDE, R_C - PAREDE,
                                           rb=R_C_USB - PAREDE)
        # the union of the panels' outlines, in the frame the bevels keep;
        # the JDI in it, TELA_DESLOC right, FOLGA_TELA off the right bevel's
        # inner face; the window centred on the active area, which is not
        # the outline's middle (2026-10-18)
        self.uniao = (X_REF + MD.PAINEIS_X[0], PLACA_Y0 + SOMBRA_DISPLAY[0],
                      X_REF + MD.PAINEIS_X[1], PLACA_Y0 + SOMBRA_DISPLAY[1])
        dx0, dy0 = self.uniao[0] + JDI_DX + TELA_DESLOC, self.uniao[1] + JDI_DY
        self.display = (dx0, dy0, dx0 + JDI_W, dy0 + JDI_H)
        ax, ay = X_REF + MD.ATIVA_C[0] + TELA_DESLOC, PLACA_Y0 + MD.ATIVA_C[1]
        self.janela = (ax - JANELA_W / 2, ay - JANELA_H / 2, ax + JANELA_W / 2, ay + JANELA_H / 2)
        self.bolso_display = (dx0 - FOLGA_TELA, dy0 - FOLGA_TELA, dx0 + JDI_W + FOLGA_TELA, dy0 + JDI_H + FOLGA_TELA)
        self.celula = (W_C / 2 - CELULA_W / 2, PLACA_Y0 + SOMBRA_CELULA[0],
                       W_C / 2 + CELULA_W / 2, PLACA_Y0 + SOMBRA_CELULA[1])
        # Keys (items 2 to 4, 2026-12-09): each cap straight over its switch,
        # which the owner put on the board at the case's pitch on 2026-09-26
        # (x 3,6, 17 and 30,4 of the board, 13,4 mm apart), TECLA_DESLOC away
        # from the display; its hole in the lid TECLA_FOLGA_FURO round it
        self.teclas = [(PLACA_X0 + p["x"], PLACA_Y0 + p["y"]) for p in teclas(pecas)]
        self.capas = [(x, y + TECLA_DESLOC) for x, y in self.teclas]
        self.furos_teclas = [(x - TECLA_FURO[0] / 2, y - TECLA_FURO[1] / 2, x + TECLA_FURO[0] / 2,
                              y + TECLA_FURO[1] / 2) for x, y in self.capas]
        self.topo_tecla = PLACA_Z1 + TECLA_ALT            # the switch's plunger top
        # the keypad's windows, over each part the board has below the
        # display (one under it gets none: the conflict list says so)
        self.janelas = {}
        for ref, d in JANELAS.items():
            q = pecas.get(ref)
            if q and not q["atras"] and q["y"] >= SOMBRA_DISPLAY[1]:
                self.janelas[ref] = (PLACA_X0 + q["x"], PLACA_Y0 + q["y"], d)
        # the webs: MEMBRANA_LARG round each cap, MEMBRANA_LARG_LED toward an
        # LED window beside it, and toward the display on to the ridge, which
        # makes that side the hinge. The sheet: the keys' band round the webs
        # and the LED windows, and an island round the light sensor's window,
        # each MANTA_BORDA past them, the band's display edge QUADRO_VAO off
        # the glass's pocket
        tela_y = self.bolso_display[3]
        crista = tela_y + QUADRO_VAO + MANTA_BORDA
        self.membranas = []
        for x, y in self.capas:
            w2, h2 = TECLA_CAPA[0] / 2, TECLA_CAPA[1] / 2
            esq = dir_ = MEMBRANA_LARG
            for ref, (jx, jy, d) in self.janelas.items():
                if ref == "U505" or abs(jy - y) > 4:
                    continue
                if jx < x:
                    esq = min(esq, x - w2 - (jx + d / 2 + JANELA_MARGEM))
                else:
                    dir_ = min(dir_, (jx - d / 2 - JANELA_MARGEM) - (x + w2))
            self.membranas.append((x - w2 - esq, min(crista, y - h2), x + w2 + dir_, y + h2 + MEMBRANA_LARG))
        self.mantas = []
        if self.membranas:
            leds = [v for ref, v in self.janelas.items() if ref != "U505"]
            y1 = max([m[3] for m in self.membranas] + [jy + d / 2 + JANELA_MARGEM + 0.5 for _x, jy, d in leds])
            self.mantas.append((min(m[0] for m in self.membranas) - MANTA_BORDA, tela_y + QUADRO_VAO,
                                max(m[2] for m in self.membranas) + MANTA_BORDA, y1 + MANTA_BORDA))
        if "U505" in self.janelas:
            jx, jy, d = self.janelas["U505"]
            r = d / 2 + JANELA_MARGEM + 0.5 + MANTA_BORDA
            y0 = min(jy - r, self.mantas[0][3] - 2 * MANTA_BORDA) if self.mantas else jy - r
            self.mantas.append((jx - r, y0, jx + r, jy + r))
        # the frame's two M2 x 5 into the lid's bosses, each boss off the
        # sheet: on the right beside the keys' band, at its middle, as on the
        # coupon; on the left beside the light sensor's island, under the
        # band (beside the band the boss would stand out of the bevel)
        self.parafusos_quadro = []
        if len(self.mantas) == 2:
            r = BOSSA_QUADRO_D / 2
            banda, ilha = self.mantas
            # (the left one 0,6 off: its screw's head, under the ear, then
            # stands 0,5 off J103's plug)
            self.parafusos_quadro = [(ilha[0] - 0.6 - r, banda[3] + 0.45 + r),
                                     (banda[2] + 0.3 + r, (banda[1] + banda[3]) / 2)]
        # the facet: a plateau below the keys, two module pockets, one cover,
        # where it is since 2026-10-19 (the light sensor's window, now in the
        # keypad, sat between them): 11,8 past the switches
        ys = [y for _x, y in self.teclas]
        y_ini = (max(ys) + 11.8) if self.teclas else PLACA_Y0 + 72.0
        fy = (y_ini + H_C - 4.0) / 2
        larg = 2 * (MODULO_W + 2 * MODULO_FOLGA) + 0.6
        fx0 = W_C / 2 - larg / 2
        self.bolsos_faceta = [
            (fx0, fy - MODULO_H / 2 - MODULO_FOLGA_L, fx0 + MODULO_W + 2 * MODULO_FOLGA,
             fy + MODULO_H / 2 + MODULO_FOLGA_L),
            (fx0 + MODULO_W + 2 * MODULO_FOLGA + 0.6, fy - MODULO_H / 2 - MODULO_FOLGA_L,
             fx0 + larg, fy + MODULO_H / 2 + MODULO_FOLGA_L)]
        self.cobertura_faceta = (fx0 - COBERTURA_FOLGA, fy - MODULO_H / 2 - MODULO_FOLGA_L - COBERTURA_FOLGA,
                                 fx0 + larg + COBERTURA_FOLGA, fy + MODULO_H / 2 + MODULO_FOLGA_L + COBERTURA_FOLGA)
        c0, c1, c2, c3 = self.cobertura_faceta
        self.faceta = (c0 - FACETA_PAREDE, c1 - FACETA_PAREDE, c2 + FACETA_PAREDE, c3 + FACETA_PAREDE)
        # the wire passages, one under the middle of each end pad: until
        # 2026-10-19 a hole of 1 mm, which the solder joint on the pad does
        # not drop into, so the module sat on the joints
        self.furos_fio = []
        for b in self.bolsos_faceta:
            for x in (b[0] + MODULO_FOLGA + 1.0, b[2] - MODULO_FOLGA - 1.0):
                self.furos_fio.append((x - FIO_SOLDA[0] / 2, fy - FIO_SOLDA[1] / 2,
                                       x + FIO_SOLDA[0] / 2, fy + FIO_SOLDA[1] / 2))
        # the bevels carry no modules since 2026-12-09 (item 5)
        self.modulos_chanfro, self.furos_fio_chanfro = [], []
        self.z_parede_chanfro = Z_CINTURA                 # the bevel's foot
        # how far in the lid's inside may come by the glass: 1,0 of tab
        # between it and the glass's pocket
        self.x_interno_chanfro = self.bolso_display[0] - 1.0
        # the lens over the window, LENTE_BORDA past it, and its recess
        jx0, jy0, jx1, jy1 = self.janela
        bx, by = LENTE_BORDA
        self.lente = (jx0 - bx, jy0 - by, jx1 + bx, jy1 + by)
        self.rebaixo_lente = (self.lente[0] - LENTE_FOLGA, self.lente[1] - LENTE_FOLGA,
                              self.lente[2] + LENTE_FOLGA, self.lente[3] + LENTE_FOLGA)
        self.almofadas = []
        # USB-C opening in the bottom wall (and the lid's rim), centred on
        # J101's mouth and as big as a cable's overmold, so the plug goes in
        # to its full depth (until 2026-10-26 a 10 x 4,16 notch stopped the
        # overmold on the wall); the TPU plug fills it
        j101 = pecas.get("J101")
        jx = PLACA_X0 + (j101["x"] if j101 else PLACA_W / 2)
        zc = PLACA_Z1 + USB_ALT / 2
        aw, ah = USB_ABERTURA
        self.usb = (jx - aw / 2, jx + aw / 2, zc - ah / 2, zc + ah / 2)   # x0, x1, z0, z1
        # the plug's strap: the slot in the floor under the opening (item 6)
        self.fenda_alca = (jx, H_C - ALCA_Y)
        # holes in the floor: sound under the buzzer, a vent by the
        # barometer, each behind an ePTFE patch in a recess inside (item 7):
        # (name, holes, the recess)
        self.furos_fundo, self.respiros = [], []
        ls = pecas.get("LS601")
        if ls and ls["atras"]:
            bx, by = PLACA_X0 + ls["x"], PLACA_Y0 + ls["y"]
            furos = [quadrado(bx + dx, by, 1.2) for dx in (-2.5, 0.0, 2.5)]
            self.furos_fundo += furos
            self.respiros.append(("buzzer", furos, (furos[0][0] - RESPIRO_BORDA, furos[0][1] - RESPIRO_BORDA,
                                                    furos[-1][2] + RESPIRO_BORDA, furos[-1][3] + RESPIRO_BORDA)))
        baro = pecas.get("U502")
        self.respiro = None
        if baro:
            bx, by = PLACA_X0 + baro["x"], PLACA_Y0 + baro["y"]
            self.respiro = (bx, by)
            furo = quadrado(bx, by, 1.5)
            self.furos_fundo.append(furo)
            self.respiros.append(("barometro", [furo], (furo[0] - RESPIRO_BORDA, furo[1] - RESPIRO_BORDA,
                                                        furo[2] + RESPIRO_BORDA, furo[3] + RESPIRO_BORDA)))
        # what holds the board: the M2 holes of the board that are NOT over
        # the cell get a screw boss; the rest of the board rests on posts
        self.bossas_placa, self.furos_sobre_celula = [], []
        cx0, cy0, cx1, cy1 = self.celula
        for fx, fy_ in MD.FUROS_DOC:
            x, y = PLACA_X0 + fx, PLACA_Y0 + fy_
            if cx0 - 1.0 < x < cx1 + 1.0 and cy0 - 1.0 < y < cy1 + 1.0:
                self.furos_sobre_celula.append((x, y))
            else:
                self.bossas_placa.append((x, y))
        # posts under the board's corners; the fourth, beside the USB-C
        # (board y 85: above its legs at 87,05 and below the solar connector
        # on the back at 80,45), since the bottom hole went to the middle of
        # the bottom edge and that corner takes the plug's push
        self.pilares = [(PLACA_X0 + 1.5, PLACA_Y0 + 2.5), (PLACA_X0 + PLACA_W - 1.5, PLACA_Y0 + 2.5),
                        (PLACA_X0 + PLACA_W - 1.5, PLACA_Y0 + PLACA_H - 3.5),
                        (PLACA_X0 + 1.5, PLACA_Y0 + 85.0)]
        # The cell: since 2026-12-09 the seal's inner rim holds it across,
        # 0,6 off (a 705050 is 50 +-0,5 wide), where two ribs did until
        # then; a rib across the far end, rim to rim; none across the end
        # where its protection board and cable are, toward J102
        f = 0.6
        self.nervuras = [(JUNTA_BANDA, cy0 - f - 2.0, W_C - JUNTA_BANDA, cy0 - f)]
        # the receptacle's mouth (plan y), where the plug's body stops
        self.boca_usb = PLACA_Y0 + j101["fab"][3] if j101 else H_C - PAREDE
        # the external antenna's cradle: the slot BERCO_DESLOC past the
        # seal's inner rim, which is its front lip (x0, y0, x1, y1 in plan,
        # z0, z1); two ribs beside it as deep as the slot, and a low lip at
        # its back, so the patch can tip neither way; the lip runs under the
        # ribs' ends (since 2026-12-10: cut flush with the slot, the two met
        # corner to corner, and the shell's STL had two edges of four faces)
        meio = W_C / 2.0
        s_w = ANT_EXT_W + 2 * ANT_EXT_FOLGA
        s_d = ANT_EXT_ESP + 2 * ANT_EXT_FOLGA
        b0 = JUNTA_BANDA + BERCO_DESLOC
        self.berco = (meio - s_w / 2, b0, meio + s_w / 2, b0 + s_d, FUNDO, FUNDO + ANT_EXT_H + ANT_EXT_FOLGA)
        self.nervuras_berco = [
            (meio - s_w / 2 - 1.0, b0 + ANT_EXT_FOLGA, meio - s_w / 2, b0 + s_d),
            (meio + s_w / 2, b0 + ANT_EXT_FOLGA, meio + s_w / 2 + 1.0, b0 + s_d),
            (meio - s_w / 2 - 1.0, b0 + s_d, meio + s_w / 2 + 1.0, b0 + s_d + 1.0)]
        # what holds the display: tabs under the lid, foam pads on the board
        self.abas_tela = self._abas_tela()
        self.espumas = self._espumas()

    def _abas_tela(self) -> list:
        """The tabs under the lid that hold the JDI, FOLGA_TELA off its
        glass: ABA_TELA tall, with a 45-degree lead-in on the edge toward
        the glass, which steers the glass as the lid comes down on it. Since
        2026-12-09 on both long sides, each reaching 0,5 into the bevel's
        solid (until then the right bevel's inner face held that side); along
        the tail edge they keep 1 mm off each tail; at the key end only past
        the keypad's sheet, whose edge, QUADRO_VAO off the glass, holds it
        there. Each is (axis it runs along, start, end, profile across)."""
        dx0, dy0, dx1, dy1 = self.display
        z1, z0, e = TAMPA_Z0, TAMPA_Z0 - ABA_TELA, ABA_ENTRADA

        def livres(a: float, b: float, fora: list) -> list:
            out = [(a, b)]
            for p, q in fora:
                out = [s for u, v in out for s in ((u, min(v, p)), (max(u, q), v)) if s[1] - s[0] >= 4.0]
            return out
        abas = []
        xw = self.secao_dentro(z0)["xl"] - 0.5
        xi = dx0 - FOLGA_TELA
        perfil = [(xw, z1), (xi, z1), (xi, z0 + e), (xi - e, z0), (xw, z0)]
        caudas = [(dy0 + c - w / 2 - 1.0, dy0 + c + w / 2 + 1.0) for c, w in CAUDAS_JDI]
        for a, b in livres(dy0 + 1.0, dy1 - 1.0, caudas):
            abas.append(("y", a, b, perfil))
        xi = dx1 + FOLGA_TELA                         # the right side
        perfil = [(W_C - xw, z1), (xi, z1), (xi, z0 + e), (xi + e, z0), (W_C - xw, z0)]
        abas.append(("y", dy0 + 1.0, dy1 - 1.0, perfil))
        yi = dy0 - FOLGA_TELA                         # the top end
        perfil = [(yi - 1.5, z1), (yi, z1), (yi, z0 + e), (yi - e, z0), (yi - 1.5, z0)]
        abas.append(("x", dx0 + 1.0, dx1 - 1.0, perfil))
        yi = dy1 + FOLGA_TELA                         # the key end
        perfil = [(yi + 1.5, z1), (yi, z1), (yi, z0 + e), (yi + e, z0), (yi + 1.5, z0)]
        mantas = [(m[0] - 1.0, m[2] + 1.0) for m in self.mantas if m[1] < yi + 1.5 + 1.0]
        for a, b in livres(dx0 + 1.0, dx1 - 1.0, mantas):
            abas.append(("x", a, b, perfil))
        return abas

    def _espumas(self) -> list:
        """The foam pads under the glass: at each corner of the glass over
        the board, the nearest ESPUMA square of bare board (ESPUMA_LIVRE
        off every courtyard on the face and off the board screws' heads, an
        M2 pan head of 4,0). (x0, y0, x1, y1) in plan."""
        dx0, dy0, dx1, dy1 = self.display
        bx0, bx1 = max(dx0, PLACA_X0) + 0.5, min(dx1, PLACA_X0 + PLACA_W) - 0.5
        by0, by1 = max(dy0, PLACA_Y0) + 0.5, dy1 - 0.5
        ocupado = [(PLACA_X0 + p["caixa"][0] - ESPUMA_LIVRE, PLACA_Y0 + p["caixa"][1] - ESPUMA_LIVRE,
                    PLACA_X0 + p["caixa"][2] + ESPUMA_LIVRE, PLACA_Y0 + p["caixa"][3] + ESPUMA_LIVRE)
                   for p in self.pecas.values() if not p["atras"]]
        r = 2.0 + ESPUMA_LIVRE
        ocupado += [(x - r, y - r, x + r, y + r) for x, y in self.bossas_placa]
        out = []
        for cx_, cy_ in ((bx0, by0), (bx1, by0), (bx0, by1), (bx1, by1)):
            melhor = None
            for i in range(0, 41):
                for j in range(0, 61):
                    x = bx0 + i * 0.5 if cx_ == bx0 else bx1 - ESPUMA - i * 0.5
                    y = by0 + j * 0.5 if cy_ == by0 else by1 - ESPUMA - j * 0.5
                    q = (x, y, x + ESPUMA, y + ESPUMA)
                    if q[0] < bx0 - 1e-9 or q[2] > bx1 + 1e-9 or q[1] < by0 - 1e-9 or q[3] > by1 + 1e-9:
                        continue
                    if any(q[0] < o[2] and o[0] < q[2] and q[1] < o[3] and o[1] < q[3] for o in ocupado):
                        continue
                    d = math.hypot(x + ESPUMA / 2 - cx_, y + ESPUMA / 2 - cy_)
                    if melhor is None or d < melhor[0]:
                        melhor = (d, q)
            if melhor:
                out.append(melhor[1])
        return out

    # The shell and the lid are drawn as solids only, since 2026-10-27:
    # their outside is a ruled bevel with rounds, which a pile of triangles
    # cannot cut, and each is that body less the inside (caixa_cad.py,
    # 'the rounded case'). What follows are their sections and the small
    # parts, which both versions of Malha draw.

    def secao_dentro(self, z: float) -> dict:
        """The lid's inside at height z, in secao_fora's terms: on the long
        sides CHANFRO_ESP in from the slope, square to it (the line runs on
        under the bevel's foot), and upright at x_interno_chanfro by the
        glass; beside the facet PAREDE square to the slope, at the ends
        PAREDE_PONTA; each corner's radius the outside's less the larger
        inset of its two sides. caixa_cad lofts the lid's inside through it."""
        o = secao_fora(z)
        alto = T_C - Z_CINTURA
        acima = z >= Z_CINTURA - 1e-9
        xl = CHANFRO * (z - Z_CINTURA) / alto + CHANFRO_ESP * math.hypot(1.0, CHANFRO / alto)
        xl = min(max(xl, PAREDE), self.x_interno_chanfro)
        xf = o["xf"] + PAREDE * (math.hypot(1.0, CHANFRO_FACETA / alto) if acima else 1.0)
        ye = o["ye"] + PAREDE_PONTA * (math.hypot(1.0, CHANFRO_PONTA / alto) if acima else 1.0)
        return dict(xl=xl, xf=xf, ye=ye, ra=max(0.5, o["ra"] - max(xl - o["xl"], ye - o["ye"])),
                    rb=max(0.5, o["rb"] - max(xf - o["xf"], ye - o["ye"])))

    def z_vertical(self) -> float:
        """Where the lid's inside on the long sides turns upright, by the
        glass; the plate's underside when the slope reaches it first."""
        alto = T_C - Z_CINTURA
        z = Z_CINTURA + (self.x_interno_chanfro - CHANFRO_ESP * math.hypot(1.0, CHANFRO / alto)) * alto / CHANFRO
        return min(z, TAMPA_Z0)

    # ---- the small parts the views draw as meshes: the facet's, the lens
    def coberturas_e_modulos_3d(self, dz: float = 0.0) -> tuple[Malha, Malha]:
        cob, mod = Malha(), Malha()
        topo = T_C + FACETA_SOBE + dz                     # the facet's plateau
        x0, y0, x1, y1 = self.cobertura_faceta
        cob.caixa(x0, y0, topo - COBERTURA_ESP, x1, y1, topo, COR_COBERTURA)
        for bx0, by0, bx1, by1 in self.bolsos_faceta:
            z_mod = topo - COBERTURA_ESP - MODULO_BOLSO + MODULO_FITA
            mod.caixa(bx0 + MODULO_FOLGA, by0 + MODULO_FOLGA_L, z_mod,
                      bx1 - MODULO_FOLGA, by1 - MODULO_FOLGA_L, z_mod + MODULO_ESP, COR_MODULO)
        return cob, mod

    def lente_3d(self, dz: float = 0.0) -> Malha:
        """The lens on its glue, flush with the face (item 1)."""
        m = Malha()
        x0, y0, x1, y1 = self.lente
        m.caixa(x0, y0, T_C - LENTE_ESP + dz, x1, y1, T_C + dz, COR_LENTE)
        return m

    def celula_e_display_3d(self, dz_display: float = 0.0) -> Malha:
        m = Malha()
        cx0, cy0, cx1, cy1 = self.celula
        m.caixa(cx0, cy0, CELULA_Z0, cx1, cy1, CELULA_Z1, COR_CELULA)
        dx0, dy0, dx1, dy1 = self.display
        m.caixa(dx0, dy0, DISPLAY_Z0 + dz_display, dx1, dy1, DISPLAY_Z1 + dz_display, COR_DISPLAY)
        jx0, jy0, jx1, jy1 = self.janela
        m.caixa(jx0, jy0, DISPLAY_Z1 + dz_display, jx1, jy1, DISPLAY_Z1 + 0.05 + dz_display, COR_JANELA)
        return m

    def antena_externa_3d(self) -> Malha:
        """The patch antenna in its cradle, an option: for the views, and
        measured against the lid's far wall (caixa_cad)."""
        m = Malha()
        x0, y0, x1, y1, z0, _z1 = self.berco
        m.caixa(x0 + ANT_EXT_FOLGA, y0 + ANT_EXT_FOLGA, z0, x1 - ANT_EXT_FOLGA, y1 - ANT_EXT_FOLGA,
                z0 + ANT_EXT_H, (0.85, 0.85, 0.80))
        return m


# ------------------------------------------------------------------ 3D
def placa_3d() -> tuple[np.ndarray, np.ndarray]:
    """The board, from the sources make_3d.py draws it from, moved to where
    the case holds it (the GLB and the bodies are in the sheet's frame, the
    board's top-left at make_pcb.ORIGEM)."""
    glb = M3._glb_atual()
    if glb is None:
        raise SystemExit("sem GLB da placa")
    j, bina = M3.ler_glb(glb)
    # the board as it is built by default, as make_3d.py draws it
    fora = M3.montagem_padrao()
    pt, pc = M3.triangulos(j, bina, fora)
    pt = np.stack([pt[..., 0] * 1000.0, -pt[..., 1] * 1000.0, pt[..., 2] * 1000.0], axis=-1)
    extra_t, extra_c = M3.caixas_das_pecas(fora)
    jump_t, jump_c = M3.jumpers_da_montagem()
    silk_t, silk_c = M3.serigrafia()
    partes_t = [pt] + [m for m in (extra_t, jump_t, silk_t) if len(m)]
    partes_c = [pc] + [c for m, c in ((extra_t, extra_c), (jump_t, jump_c), (silk_t, silk_c)) if len(m)]
    t = np.concatenate(partes_t) + np.array([PLACA_X0 - MP.ORIGEM[0], PLACA_Y0 - MP.ORIGEM[1], PLACA_Z0])
    return t, np.concatenate(partes_c)


def juntar(*malhas) -> tuple[np.ndarray, np.ndarray]:
    ts, cs = [], []
    for m in malhas:
        if isinstance(m, tuple):
            t, c = m
        else:
            t, c = m.arrays()
        if len(t):
            ts.append(t)
            cs.append(c)
    return np.concatenate(ts), np.concatenate(cs)


def renderizar(t, c, nome, w, h, az, el):
    t = np.stack([t[..., 0], -t[..., 1], t[..., 2]], axis=-1) / 1000.0
    img = M3.render(t, c, w, h, az, el)
    IMG.mkdir(parents=True, exist_ok=True)
    img.save(IMG / nome)
    print(f"  {IMG.relative_to(HERE.parents[1]) / nome}: {len(t)} triangulos")


# ------------------------------------------------------------------ 2D
S = 4.2


class Vista:
    def __init__(self, page, x0, y0, s=S):
        self.page, self.x0, self.y0, self.s = page, x0, y0, s

    def P(self, x, y):
        return fitz.Point(self.x0 + x * self.s, self.y0 + y * self.s)

    def rect(self, x0, y0, x1, y1, cor=(0, 0, 0), fill=None, largura=0.5, tracejado=None):
        sh = self.page.new_shape()
        sh.draw_rect(fitz.Rect(self.P(x0, y0), self.P(x1, y1)))
        sh.finish(color=cor, fill=fill, width=largura, dashes=tracejado)
        sh.commit()

    def poli(self, pts, cor=(0, 0, 0), fill=None, largura=0.8, tracejado=None):
        sh = self.page.new_shape()
        sh.draw_polyline([self.P(x, y) for x, y in pts] + [self.P(*pts[0])])
        sh.finish(color=cor, fill=fill, width=largura, dashes=tracejado, closePath=True)
        sh.commit()

    def linha(self, x1, y1, x2, y2, cor=(0.3, 0.3, 0.3), largura=0.5, tracejado=None):
        sh = self.page.new_shape()
        sh.draw_line(self.P(x1, y1), self.P(x2, y2))
        sh.finish(color=cor, width=largura, dashes=tracejado)
        sh.commit()

    def circulo(self, x, y, r, cor=(0, 0, 0), fill=None, largura=0.5):
        sh = self.page.new_shape()
        sh.draw_circle(self.P(x, y), r * self.s)
        sh.finish(color=cor, fill=fill, width=largura)
        sh.commit()

    def texto(self, x, y, s, tam=6.0, cor=(0.1, 0.1, 0.1), rot=0):
        self.page.insert_text(self.P(x, y), s, fontsize=tam, fontname="helv", color=cor, rotate=rot)

    def cota_h(self, y, x1, x2, s, acima=True):
        self.linha(x1, y, x2, y, (0.4, 0.4, 0.4), 0.4)
        for x in (x1, x2):
            self.linha(x, y - 1.0, x, y + 1.0, (0.4, 0.4, 0.4), 0.4)
        self.texto((x1 + x2) / 2 - len(s) * 0.65, y - 1.0 if acima else y + 2.6, s, 5.5, (0.35, 0.35, 0.35))

    def cota_v(self, x, y1, y2, s):
        self.linha(x, y1, x, y2, (0.4, 0.4, 0.4), 0.4)
        for y in (y1, y2):
            self.linha(x - 1.0, y, x + 1.0, y, (0.4, 0.4, 0.4), 0.4)
        self.texto(x + 1.2, (y1 + y2) / 2 + 1.0, s, 5.5, (0.35, 0.35, 0.35))


def _t(page, x, y, s, tam=10.0, negrito=True):
    page.insert_text(fitz.Point(x, y), s, fontsize=tam, fontname="hebo" if negrito else "helv",
                     color=(0.1, 0.1, 0.12))


def _paragrafo(page, x, y, s, tam, largura=780.0):
    linha = ""
    for w in s.split():
        prova = (linha + " " + w).strip()
        if fitz.get_text_length(prova, fontname="helv", fontsize=tam) > largura:
            page.insert_text(fitz.Point(x, y), linha, fontsize=tam, fontname="helv", color=(0.12, 0.12, 0.12))
            y += tam + 3
            linha = w
        else:
            linha = prova
    if linha:
        page.insert_text(fitz.Point(x, y), linha, fontsize=tam, fontname="helv", color=(0.12, 0.12, 0.12))
        y += tam + 3
    return y


def f2(v):
    return f"{v:.1f}".replace(".", ",")


def f2d(v):
    """Two decimals, the second only when it counts, with a comma."""
    t = f"{v:.2f}"
    return (t[:-1] if t.endswith("0") else t).replace(".", ",")


def _junta_planta(v: "Vista") -> None:
    """The seal in plan, as make_caixa draws it without the CAD: the
    groove's middle CANAL_CENTRO in from the skin (blue, dashed) and its
    swing round each tower outside the seal (blue circle), the shell's inner
    rim JUNTA_BANDA in (gray). caixa_cad.junta() draws it exactly."""
    c, b = CANAL_CENTRO, JUNTA_BANDA
    v.poli(contorno_arredondado(c, c, W_C - c, H_C - c, R_C - c, rb=R_C_USB - c), (0.1, 0.3, 0.7), None, 0.5,
           "[2 1] 0")
    v.poli(contorno_arredondado(b, b, W_C - b, H_C - b, R_C - b, rb=R_C_USB - b), (0.5, 0.5, 0.5), None, 0.4)
    for i, ((x, y), d) in enumerate(zip(PARAFUSO_TAMPA, BOSSAS_TAMPA_D)):
        if i != TORRE_VEDADA:
            v.circulo(x, y, d / 2 + TORRE_FOLGA + TORRE_PAREDE + CANAL_LARG / 2, (0.1, 0.3, 0.7), None, 0.5)


def pagina_1(doc, cx: Caixa):
    page = doc.new_page(width=842, height=595)
    _t(page, 30, 32, f"GNSS Bike Computer - caixa arredondada em volta da placa de {PLACA_W:g} x {PLACA_H:g}: "
                     f"{W_C:g} x {H_C:g} x {T_C:g} mm", 11)
    page.insert_text(fitz.Point(30, 46), "Escala 4,2 pt/mm. A caixa com as decisoes do dono de 2026-12-09 e 2026-12-10, em nylon "
                     "PA11 por MJF; nada impresso. As premissas e o que nao bate estao na pagina 3.",
                     fontsize=7, fontname="helv", color=(0.35, 0.35, 0.35))
    # ---- front, lid on: the bevel between the plan and the top face's outline
    fv = Vista(page, 40, 90)
    _t(page, 40, 80, "Frente, com a tampa", 8.5)
    fv.poli(cx.fora, (0.1, 0.1, 0.1), (0.78, 0.79, 0.81), 1.0)
    fv.poli(contorno_secao(secao_fora(T_C)), (0.3, 0.3, 0.32), (0.86, 0.87, 0.89), 0.5)
    fv.rect(*cx.lente, cor=(0.2, 0.2, 0.2), fill=(0.15, 0.15, 0.17), largura=0.5)    # the lens's black border
    fv.rect(*cx.janela, cor=(0.1, 0.1, 0.1), fill=(0.72, 0.75, 0.72), largura=0.8)
    jx0, jy0, jx1, jy1 = cx.janela
    fv.texto(jx0 + 5, (jy0 + jy1) / 2, f"janela {JANELA_W:g} x {JANELA_H:g} sob a lente".replace(".", ","), 5.5,
             (0.25, 0.3, 0.25))
    for m in cx.mantas:                                 # the keypad's sheet, under the lid
        fv.rect(*m, cor=(0.3, 0.3, 0.3), fill=None, largura=0.4, tracejado="[1.5 1] 0")
    for f in cx.furos_teclas:
        fv.rect(*f, cor=(0.1, 0.1, 0.1), fill=(0.25, 0.25, 0.27), largura=0.6)
    for x, y in cx.teclas:
        fv.rect(*quadrado(x, y, 3.5), cor=(0.4, 0.1, 0.1), fill=None, largura=0.4, tracejado="[1.5 1] 0")
    for x, y, d in cx.janelas.values():
        fv.circulo(x, y, d / 2, (0.1, 0.4, 0.6), (0.85, 0.92, 0.97), 0.5)
    if len(cx.teclas) > 1:
        passo = cx.teclas[1][0] - cx.teclas[0][0]
        fv.texto(cx.teclas[0][0] - 6.0, cx.teclas[0][1] - 5.5, f"teclas de TPU sobre as chaves, passo {f2(passo)}; "
                 "tracejado: a chave e a manta; azul: janelas translucidas", 4.5, (0.4, 0.1, 0.1))
    fv.rect(*cx.faceta, cor=(0.2, 0.2, 0.22), fill=(0.80, 0.81, 0.84), largura=0.6)
    fv.rect(*cx.cobertura_faceta, cor=(0.2, 0.4, 0.5), fill=(0.80, 0.88, 0.92), largura=0.5)
    for b in cx.bolsos_faceta:
        fv.rect(*b, cor=(0.1, 0.12, 0.3), fill=(0.35, 0.40, 0.55), largura=0.5)
    for x, y in PARAFUSO_TAMPA:                       # under the floor
        fv.circulo(x, y, 1.1, (0.4, 0.4, 0.4), None, 0.4)
    ux0, ux1, _z0, _z1 = cx.usb
    fv.rect(ux0, cx.boca_usb + TAMPAO_LIVRE, ux1, H_C, (0.2, 0.2, 0.2), (0.45, 0.46, 0.48), 0.5)
    fv.texto(ux1 + 3.5, H_C + 1.0, "tampao de TPU do USB-C, rente a face da ponta", 4.5, (0.1, 0.3, 0.7))
    fv.cota_v(-4.0, 0, H_C, f"{H_C:g}")
    fv.cota_h(H_C + 4.0, 0, W_C, f"{W_C:g}", acima=False)
    fv.cota_v(W_C + 3.0, jy0, jy1, f2(JANELA_H))
    fv.cota_v(W_C + 3.0, cx.faceta[1], cx.faceta[3], "faceta")
    # ---- inside: the shell with the board
    xv = Vista(page, 340, 90)
    _t(page, 340, 80, "Por dentro: concha, junta, placa, celula (tracejada) e display (tracejado)", 8.5)
    xv.poli(cx.fora, (0.1, 0.1, 0.1), (0.93, 0.94, 0.95), 1.0)
    _junta_planta(xv)
    for x0, y0, x1, y1 in cx.nervuras + cx.nervuras_berco:
        xv.rect(x0, y0, x1, y1, (0.3, 0.3, 0.3), (0.75, 0.76, 0.78), 0.4)
    bx0, by0, bx1, by1, _bz0, _bz1 = cx.berco
    xv.rect(bx0, by0, bx1, by1, (0.5, 0.35, 0.1), (0.95, 0.9, 0.75), 0.5, "[2 1] 0")
    xv.texto(bx1 + 1.5, by1 + 0.5, f"berco da antena GNSS externa {ANT_EXT_W:g} x {ANT_EXT_H:g} x {ANT_EXT_ESP:g}, "
             "em pe na parede de cima (opcao)", 4.5, (0.5, 0.35, 0.1))
    for i, ((x, y), d) in enumerate(zip(PARAFUSO_TAMPA, BOSSAS_TAMPA_D)):
        xv.circulo(x, y, d / 2, (0.2, 0.2, 0.2), (0.95, 0.85, 0.6) if i == TORRE_VEDADA else (0.8, 0.8, 0.8), 0.5)
        xv.circulo(x, y, BOSSA_FURO / 2, (0.2, 0.2, 0.2), (1, 1, 1), 0.4)
    tx, ty = PARAFUSO_TAMPA[TORRE_VEDADA]
    xv.texto(tx - 6.0, ty + 6.5, "torre dentro da junta: parafuso com anel sob a cabeca", 4.2, (0.6, 0.4, 0.05))
    for f in cx.furos_fundo:
        xv.rect(*f, cor=(0.3, 0.3, 0.3), fill=(1, 1, 1), largura=0.4)
    for _nome, _furos, r in cx.respiros:
        xv.rect(*r, cor=(0.2, 0.4, 0.6), fill=None, largura=0.4, tracejado="[1 1] 0")
    xv.rect(*cx.celula, cor=(0.85, 0.5, 0.1), fill=None, largura=0.7, tracejado="[3 2] 0")
    rb = MD.RADIUS_DRAWING if hasattr(MD, "RADIUS_DRAWING") else 1.5
    xv.poli(contorno_arredondado(PLACA_X0, PLACA_Y0, PLACA_X0 + PLACA_W, PLACA_Y0 + PLACA_H, rb, 4),
            (0.1, 0.45, 0.15), (0.80, 0.90, 0.80), 0.9)
    for ref, p in sorted(cx.pecas.items()):
        x0, y0, x1, y1 = caixa_na_caixa(p)
        w, h = x1 - x0, y1 - y0
        if p["atras"]:
            xv.rect(x0, y0, x1, y1, (0.6, 0.2, 0.2), None, 0.4, "[1.5 1] 0")
        else:
            xv.rect(x0, y0, x1, y1, (0.25, 0.25, 0.3), (0.62, 0.64, 0.68), 0.3)
        if w * h >= 14.0 or ref.startswith("SW") or ref in ("J101", "E301", "J102", "J103", "J202", "D601", "U505"):
            xv.texto(x0 + 0.4, y0 + min(h, 2.6), ref, 4.0, (0.5, 0.1, 0.1) if p["atras"] else (0.05, 0.05, 0.1))
    xv.rect(*cx.display, cor=(0.2, 0.3, 0.6), fill=None, largura=0.8, tracejado="[3 2] 0")
    # what holds the board, drawn over it so that it shows
    for x, y in cx.bossas_placa:
        xv.circulo(x, y, BOSSA_PLACA_D / 2, (0.1, 0.4, 0.1), (0.75, 0.9, 0.75), 0.6)
        xv.circulo(x, y, BOSSA_FURO / 2, (0.1, 0.4, 0.1), (1, 1, 1), 0.4)
    for x, y in cx.pilares:
        xv.circulo(x, y, PILAR_D / 2, (0.1, 0.4, 0.1), (0.75, 0.9, 0.75), 0.6)
    for x, y in cx.parafusos_quadro:
        xv.circulo(x, y, BOSSA_QUADRO_D / 2, (0.4, 0.2, 0.5), None, 0.5)
    for x, y in cx.furos_sobre_celula:
        xv.circulo(x, y, 1.6, (0.8, 0.1, 0.1), None, 0.7)
        xv.texto(x + 2.2, y + 0.8, "furo da placa sobre a celula: sem parafuso", 4.2, (0.8, 0.1, 0.1))
    xv.cota_h(H_C + 4.0, PLACA_X0, PLACA_X0 + PLACA_W, f"{PLACA_W:g}", acima=False)
    xv.cota_v(W_C + 3.0, PLACA_Y0, PLACA_Y0 + PLACA_H, f"{PLACA_H:g}")
    xv.cota_v(W_C + 9.0, 0, PLACA_Y0, f2(PLACA_Y0))
    xv.texto(-2.0, H_C + 12.0, "cinza: frente; tracejado vermelho: verso; verde: o que segura a placa; azul: o meio do "
             "canal da junta e o desvio dela por dentro das torres; roxo: bossas do quadro do teclado", 5.0, (0.3, 0.3, 0.3))
    # ---- section A-A (along the length, seen from the right): page x = z, page y = case y
    sv = Vista(page, 660, 120)
    _t(page, 640, 80, "Corte A-A pelo comprimento", 8.5)
    page.insert_text(fitz.Point(640, 92), "vertical: y da caixa; horizontal: z, do fundo para a tampa",
                     fontsize=6, fontname="helv", color=(0.35, 0.35, 0.35))

    def zr(z0, y0, z1, y1, cor, fill, largura=0.5, tracejado=None):
        sv.rect(z0, y0, z1, y1, cor, fill, largura, tracejado)
    # the shell, a tray up to the parting plane, its walls the seal's band
    # thick there; the lid, a deep cap over it; the seal at each end: the
    # groove, the foam squeezed by the tongue. At the case's middle, without
    # the rounds; the parts projected onto the section.
    zp, b = Z_PARTICAO, JUNTA_BANDA
    fora_t, dentro_t = secao_fora(T_C)["ye"], cx.secao_dentro(TAMPA_Z0)["ye"]
    d_p, d_c = cx.secao_dentro(zp)["ye"], cx.secao_dentro(Z_CINTURA)["ye"]
    sv.poli([(0, 0), (zp, 0), (zp, b), (FUNDO, b), (FUNDO, H_C - b), (zp, H_C - b), (zp, H_C), (0, H_C)],
            (0.1, 0.1, 0.1), (0.75, 0.76, 0.78), 0.5)
    sv.poli([(zp, 0), (Z_CINTURA, 0), (T_C, fora_t), (T_C, H_C - fora_t), (Z_CINTURA, H_C), (zp, H_C),
             (zp, H_C - d_p), (Z_CINTURA, H_C - d_c), (TAMPA_Z0, H_C - dentro_t), (TAMPA_Z0, dentro_t),
             (Z_CINTURA, d_c), (zp, d_p)], (0.1, 0.1, 0.1), (0.80, 0.81, 0.83), 0.5)
    for y_c in (CANAL_CENTRO, H_C - CANAL_CENTRO):
        zr(zp - CANAL_PROF, y_c - CANAL_LARG / 2, zp, y_c + CANAL_LARG / 2, (0.1, 0.1, 0.1), (1, 1, 1), 0.3)
        zr(zp - CANAL_PROF, y_c - ESPUMA_JUNTA_LARG / 2, zp - RESSALTO_ALT, y_c + ESPUMA_JUNTA_LARG / 2,
           (0.5, 0.3, 0.3), (0.9, 0.7, 0.7), 0.3)
        zr(zp - RESSALTO_ALT, y_c - RESSALTO_LARG / 2, zp, y_c + RESSALTO_LARG / 2, (0.1, 0.1, 0.1),
           (0.80, 0.81, 0.83), 0.3)
    ux0, ux1, uz0, uz1 = cx.usb
    zr(uz0, H_C - dentro_t - 0.5, uz1, H_C + 0.5, (0.1, 0.1, 0.1), (1, 1, 1), 0.3)     # the opening
    zr(uz0, cx.boca_usb + TAMPAO_LIVRE, uz1, H_C - secao_fora(uz0)["ye"], (0.2, 0.2, 0.2),
       (0.45, 0.46, 0.48), 0.4)                                                          # the plug
    sv.texto(uz1 + 2.5, H_C + 1.3, "tampao de TPU do USB-C, rente", 4.5, (0.2, 0.2, 0.2))
    zr(TAMPA_Z0, cx.janela[1], T_C, cx.janela[3], (0.1, 0.1, 0.1), (1, 1, 1), 0.3)     # window
    zr(T_C - LENTE_ESP, cx.lente[1], T_C, cx.lente[3], (0.1, 0.1, 0.1), (0.55, 0.6, 0.62), 0.3)   # lens
    zr(DISPLAY_Z1, cx.display[1], TAMPA_Z0, cx.display[3], (0.5, 0.5, 0.5), (0.9, 0.9, 0.7), 0.2)   # tape
    topo = T_C + FACETA_SOBE
    z_bolso = topo - COBERTURA_ESP - MODULO_BOLSO
    zr(z_bolso - FACETA_FUNDO, cx.cobertura_faceta[1], TAMPA_Z0, cx.cobertura_faceta[3], (0.1, 0.1, 0.1),
       (0.80, 0.81, 0.83))
    for bo in cx.bolsos_faceta:
        zr(z_bolso, bo[1], topo - COBERTURA_ESP, bo[3], (0.1, 0.12, 0.3), (0.35, 0.40, 0.55), 0.4)
    zr(topo - COBERTURA_ESP, cx.cobertura_faceta[1], topo, cx.cobertura_faceta[3],
       (0.2, 0.4, 0.5), (0.80, 0.88, 0.92), 0.4)
    _bx0, by0, _bx1, by1, bz0, _bz1 = cx.berco
    zr(bz0, by0 + ANT_EXT_FOLGA, bz0 + ANT_EXT_H, by1 - ANT_EXT_FOLGA, (0.5, 0.35, 0.1), (0.95, 0.9, 0.75), 0.4)
    _cx0, cy0, _cx1, cy1 = cx.celula
    zr(CELULA_Z0, cy0, CELULA_Z1, cy1, (0.85, 0.5, 0.1), (1.0, 0.93, 0.8))
    zr(PLACA_Z0, PLACA_Y0, PLACA_Z1, PLACA_Y0 + PLACA_H, (0.1, 0.45, 0.15), (0.55, 0.75, 0.55))
    _dx0, dy0, _dx1, dy1 = cx.display
    zr(DISPLAY_Z0, dy0, DISPLAY_Z1, dy1, (0.2, 0.3, 0.6), (0.75, 0.8, 0.95))
    for ref, p in cx.pecas.items():
        y0, y1 = PLACA_Y0 + p["caixa"][1], PLACA_Y0 + p["caixa"][3]
        if p["atras"]:
            zr(PLACA_Z0 - p["altura"], y0, PLACA_Z0, y1, (0.6, 0.2, 0.2), (0.95, 0.8, 0.8), 0.3)
        else:
            zr(PLACA_Z1, y0, PLACA_Z1 + p["altura"], y1, (0.25, 0.25, 0.3), (0.62, 0.64, 0.68), 0.3)
    # the keypad: the frame under the sheet, the sheet under the lid, the
    # caps over the face, a pin on each switch
    for m in cx.mantas:
        zr(Z_QUADRO0, m[1], Z_QUADRO1, m[3], (0.3, 0.2, 0.4), (0.75, 0.7, 0.85), 0.3)
        zr(Z_MANTA, m[1], TAMPA_Z0, m[3], (0.1, 0.1, 0.1), (0.3, 0.3, 0.32), 0.3)
    for _x, y in cx.capas:
        zr(Z_MANTA, y - TECLA_CAPA[1] / 2, T_C + TECLA_SALIENCIA, y + TECLA_CAPA[1] / 2, (0.1, 0.1, 0.1),
           (0.3, 0.3, 0.32), 0.3)
    for _x, y in cx.teclas:
        zr(cx.topo_tecla, y - PINO_D / 2, Z_MANTA, y + PINO_D / 2, (0.3, 0.2, 0.4), (0.75, 0.7, 0.85), 0.3)
    zr(-GARMIN_ALTURA, H_C / 2 - GARMIN_PONTA / 2, 0, H_C / 2 + GARMIN_PONTA / 2, (0.1, 0.1, 0.1),
       (0.75, 0.76, 0.78), 0.4)                                                          # the Garmin male
    sv.cota_v(T_C + FACETA_SOBE + 6.0, 0, H_C, f"{H_C:g}")
    sv.cota_h(-4.0 - GARMIN_ALTURA, 0, T_C, f"{T_C:g}")
    sv.texto(T_C + 2.0, dy0 + 3, "display", 5.0, (0.2, 0.3, 0.6))
    sv.texto(T_C + 2.0, cy1 - 1, "celula", 5.0, (0.7, 0.4, 0.05))
    sv.texto(T_C + 2.0, PLACA_Y0 + PLACA_H, "placa", 5.0, (0.1, 0.45, 0.15))
    sv.texto(-GARMIN_ALTURA - 0.5, H_C / 2 + GARMIN_PONTA / 2 + 1.5, "Garmin", 4.5, (0.2, 0.2, 0.2))
    # the notes up the page's right margin (under the section they fell off
    # the page)
    sv.texto(31.0, H_C, (f"z: fundo {FUNDO:g}; celula {f2(CELULA_Z0)}-{f2(CELULA_Z1)}; placa {f2(PLACA_Z0)}-{f2(PLACA_Z1)}; "
                         f"display {f2(DISPLAY_Z0)}-{f2(DISPLAY_Z1)} colado sob a tampa; tampa {f2(TAMPA_Z0)}-{T_C:g}; "
                         f"particao em {f2d(Z_PARTICAO)}, com a junta"),
             5.0, (0.3, 0.3, 0.3), rot=90)
    sv.texto(33.0, H_C, f"no meio da largura, sem os raios; a abertura do USB-C (x {f2(ux0)} a {f2(ux1)}) desenhada "
             "junto; as pecas projetadas no corte", 5.0, (0.3, 0.3, 0.3), rot=90)


def pagina_2(doc, cx: Caixa):
    page = doc.new_page(width=842, height=595)
    _t(page, 30, 32, "Corte B-B pela largura (pela junta e pelo display), a tecla e o bolso de um modulo", 11)
    # ---- B-B: page x = case x, page y = z (up)
    bv = Vista(page, 60, 330, s=8.0)
    _t(page, 60, 80, "Corte B-B, na altura do display (escala 8 pt/mm)", 8.5)

    def xz(x0, z0, x1, z1, cor, fill, largura=0.5, tracejado=None):
        bv.rect(x0, -z1, x1, -z0, cor, fill, largura, tracejado)
    # the shell, a tray up to the parting plane with the seal's band; the
    # lid, a deep cap with the bevel's inside CHANFRO_ESP from the slope and
    # upright by the glass; the seal (without the rounds)
    zp, zc, b = Z_PARTICAO, Z_CINTURA, JUNTA_BANDA
    bv.poli([(0, 0), (W_C, 0), (W_C, -zp), (W_C - b, -zp), (W_C - b, -FUNDO), (b, -FUNDO),
             (b, -zp), (0, -zp)], (0.1, 0.1, 0.1), (0.75, 0.76, 0.78), 0.6)
    zs = (zp, zc, cx.z_vertical(), TAMPA_Z0)
    dentro_l = [(cx.secao_dentro(z)["xl"], z) for z in zs]
    lado_l = [(0.0, zp), (0.0, zc), (CHANFRO, T_C)]
    tampa = lado_l + [(W_C - x, z) for x, z in reversed(lado_l)] + \
        [(W_C - x, z) for x, z in dentro_l] + list(reversed(dentro_l))
    bv.poli([(x, -z) for x, z in tampa], (0.1, 0.1, 0.1), (0.80, 0.81, 0.83), 0.6)
    for x_c in (CANAL_CENTRO, W_C - CANAL_CENTRO):
        xz(x_c - CANAL_LARG / 2, zp - CANAL_PROF, x_c + CANAL_LARG / 2, zp, (0.1, 0.1, 0.1), (1, 1, 1), 0.3)
        xz(x_c - ESPUMA_JUNTA_LARG / 2, zp - CANAL_PROF, x_c + ESPUMA_JUNTA_LARG / 2, zp - RESSALTO_ALT,
           (0.5, 0.3, 0.3), (0.9, 0.7, 0.7), 0.3)
        xz(x_c - RESSALTO_LARG / 2, zp - RESSALTO_ALT, x_c + RESSALTO_LARG / 2, zp, (0.1, 0.1, 0.1),
           (0.80, 0.81, 0.83), 0.3)
    xz(cx.janela[0], TAMPA_Z0, cx.janela[2], T_C, (0.1, 0.1, 0.1), (1, 1, 1), 0.3)
    xz(cx.lente[0], T_C - LENTE_ESP, cx.lente[2], T_C, (0.1, 0.1, 0.1), (0.55, 0.6, 0.62), 0.3)
    xz(cx.display[0], DISPLAY_Z1, cx.display[2], TAMPA_Z0, (0.5, 0.5, 0.5), (0.9, 0.9, 0.7), 0.2)   # tape
    bv.linha(-2.0, -zp, W_C + 2.0, -zp, (0.6, 0.2, 0.2), 0.4, "[2 1] 0")
    bv.texto(W_C + 2.5, -zp + 0.6, f"particao, z {f2(zp)}", 5.0, (0.6, 0.2, 0.2))
    cx0, _cy0, cx1, _cy1 = cx.celula
    xz(cx0, CELULA_Z0, cx1, CELULA_Z1, (0.85, 0.5, 0.1), (1.0, 0.93, 0.8))
    for x0, _y0, x1, _y1 in cx.nervuras[:2]:
        xz(x0, FUNDO, x1, FUNDO + 5.0, (0.3, 0.3, 0.3), (0.75, 0.76, 0.78), 0.4)
    xz(PLACA_X0, PLACA_Z0, PLACA_X0 + PLACA_W, PLACA_Z1, (0.1, 0.45, 0.15), (0.55, 0.75, 0.55))
    dx0, _dy0, dx1, _dy1 = cx.display
    xz(dx0, DISPLAY_Z0, dx1, DISPLAY_Z1, (0.2, 0.3, 0.6), (0.75, 0.8, 0.95))
    bv.cota_h(-T_C - 3.0, 0, W_C, f"{W_C:g}")
    bv.cota_v(W_C + 3.0, -T_C, 0, f"{T_C:g}")
    bv.cota_v(W_C + 9.0, -T_C, -(T_C - CHANFRO), f2(CHANFRO))
    bv.texto(W_C / 2 - 26, -T_C - 5.5, f"chanfro de {f2(CHANFRO)} nos lados; junta: espuma de silicone de "
             f"{f2(ESPUMA_JUNTA_ESP)} x {f2(ESPUMA_JUNTA_LARG)} num canal de {f2(CANAL_LARG)} x {f2(CANAL_PROF)}, "
             f"apertada {APERTO:.0%} pelo ressalto de {f2(RESSALTO_LARG)} da tampa ate o batente; lente de "
             f"{f2(LENTE_ESP)} sobre o labio", 5.0, (0.3, 0.3, 0.3))
    bv.texto(cx0 + 1, -CELULA_Z0 - 1, "celula", 5.0, (0.7, 0.4, 0.05))
    bv.texto(dx0 + 1, -DISPLAY_Z1 - 0.5, "display colado sob a tampa, em volta da janela", 5.0, (0.2, 0.3, 0.6))
    # ---- key detail: page x = case x, page y = z
    kv = Vista(page, 560, 330, s=11.0)
    _t(page, 560, 80, "Tecla da direita: da chave a capa (escala 11 pt/mm)", 8.5)
    sx, _sy = cx.teclas[-1] if cx.teclas else (0.0, 0.0)
    m = cx.membranas[-1] if cx.membranas else (sx - 4.0, 0.0, sx + 4.0, 0.0)
    t = TECLAS_MEMBRANA[-1]
    xk, fim = sx - 6.0, sx + 6.0

    def kz(x0, z0, x1, z1, cor, fill, largura=0.5):
        kv.rect(x0 - xk, -z1, x1 - xk, -z0, cor, fill, largura)
    roxo, roxo_f = (0.3, 0.2, 0.4), (0.75, 0.7, 0.85)
    preto, preto_f = (0.1, 0.1, 0.1), (0.3, 0.3, 0.32)
    kz(xk, PLACA_Z0, fim, PLACA_Z1, (0.1, 0.45, 0.15), (0.55, 0.75, 0.55))
    kz(sx - 1.95, PLACA_Z1, sx + 1.95, PLACA_Z1 + TECLA_ALT - 0.5, (0.25, 0.25, 0.3), (0.62, 0.64, 0.68))
    kz(sx - 0.9, PLACA_Z1 + TECLA_ALT - 0.5, sx + 0.9, PLACA_Z1 + TECLA_ALT, (0.25, 0.25, 0.3), (0.62, 0.64, 0.68))
    # the frame: its plate, with the pin's guide and the pocket for its head
    zg = Z_QUADRO1 - 0.7
    kz(xk, Z_QUADRO0, sx - PINO_GUIA / 2, zg, roxo, roxo_f)
    kz(sx + PINO_GUIA / 2, Z_QUADRO0, fim, zg, roxo, roxo_f)
    kz(xk, zg, sx - PINO_ALOJAMENTO / 2, Z_QUADRO1, roxo, roxo_f)
    kz(sx + PINO_ALOJAMENTO / 2, zg, fim, Z_QUADRO1, roxo, roxo_f)
    kz(sx - PINO_D / 2, cx.topo_tecla, sx + PINO_D / 2, Z_MANTA - PINO_CABECA_ESP, roxo, (0.9, 0.88, 0.95))
    kz(sx - PINO_CABECA / 2, Z_MANTA - PINO_CABECA_ESP, sx + PINO_CABECA / 2, Z_MANTA, roxo, (0.9, 0.88, 0.95))
    # the sheet, thinned from the top round the cap (the web), the cap
    kz(xk, Z_MANTA, m[0], TAMPA_Z0, preto, preto_f)
    kz(m[2], Z_MANTA, fim, TAMPA_Z0, preto, preto_f)
    kz(m[0], Z_MANTA, m[2], Z_MANTA + t, preto, preto_f)
    kz(sx - TECLA_CAPA[0] / 2, Z_MANTA, sx + TECLA_CAPA[0] / 2, T_C + TECLA_SALIENCIA, preto, preto_f)
    # the lid's plate with the key's hole
    kz(xk, TAMPA_Z0, sx - TECLA_FURO[0] / 2, T_C, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    kz(sx + TECLA_FURO[0] / 2, TAMPA_Z0, fim, T_C, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    kv.texto(0.2, -PLACA_Z1 - 0.3, "placa", 4.5, (0.1, 0.45, 0.15))
    kv.texto(0.2, -T_C - 0.3, "tampa", 4.5, (0.1, 0.1, 0.1))
    kv.texto(sx - xk + 2.2, -PLACA_Z1 - 0.9, "TS-1088R", 4.5, (0.25, 0.25, 0.3))
    kv.texto(0.2, -Z_QUADRO0 + 0.9, f"quadro de PA11 ({f2(QUADRO_ESP)}), pino de o{f2(PINO_D)} que flutua na guia", 4.5,
             roxo)
    kv.texto(0.2, -T_C - TECLA_SALIENCIA - 0.6, f"manta de TPU de {f2(MANTA_ESP)}, membrana de {f2(t)} em volta da "
             f"capa de {f2(TECLA_CAPA[0])} x {f2(TECLA_CAPA[1])}, {f2(TECLA_SALIENCIA)} acima da face", 4.5, preto)
    kv.cota_h(-T_C - 2.2, sx - TECLA_FURO[0] / 2 - xk, sx + TECLA_FURO[0] / 2 - xk, f"furo {f2(TECLA_FURO[0])}")
    # ---- module pocket detail (facet), page x = case x, page y = z
    # page y = 640 - 10 z: the pocket (z 15,5 to 18,5) lands at y 455-485,
    # under its title
    mv = Vista(page, 560, 640, s=10.0)
    _t(page, 560, 430, "Bolso de um modulo na faceta (escala 10 pt/mm)", 8.5)
    bo = cx.bolsos_faceta[0]
    xm = bo[0] - 2.0
    topo = T_C + FACETA_SOBE
    z_bolso = topo - COBERTURA_ESP - MODULO_BOLSO

    def mz(x0, z0, x1, z1, cor, fill, largura=0.5):
        mv.rect(x0 - xm, -z1, x1 - xm, -z0, cor, fill, largura)
    mz(bo[0] - 2.0, z_bolso - FACETA_FUNDO, bo[2] + 2.0, z_bolso, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    mz(bo[0] - 2.0, z_bolso, bo[0], topo - COBERTURA_ESP, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    mz(bo[2], z_bolso, bo[2] + 2.0, topo - COBERTURA_ESP, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    z_mod = topo - COBERTURA_ESP - MODULO_BOLSO + MODULO_FITA
    mz(bo[0] + MODULO_FOLGA, z_mod, bo[2] - MODULO_FOLGA, z_mod + MODULO_ESP,
       (0.1, 0.12, 0.3), (0.35, 0.40, 0.55))
    mz(bo[0] - 1.0, topo - COBERTURA_ESP, bo[2] + 1.0, topo, (0.2, 0.4, 0.5), (0.80, 0.88, 0.92))
    mv.texto(0.2, -(z_bolso - FACETA_FUNDO) + 1.2, f"a faceta, rente a face, e o fundo do bolso ({f2(FACETA_FUNDO)}) "
             f"sob a placa da tampa; fendas de solda de {f2(FIO_SOLDA[0])} x {f2(FIO_SOLDA[1])}", 4.5, (0.1, 0.1, 0.1))
    mv.texto(2.6, -(z_mod + MODULO_ESP) - 0.6, f"modulo {MODULO_W:g} x {MODULO_H:g} x {f2(MODULO_ESP)} "
             f"(+-{f2(MODULO_TOL)}) em fita de {f2(MODULO_FITA)}", 4.5, (0.1, 0.12, 0.3))
    mv.texto(2.6, -topo - 0.4, f"cobertura transparente {f2(COBERTURA_ESP)} (PC ou PET), colada no degrau", 4.5,
             (0.2, 0.4, 0.5))
    mv.cota_h(-(z_bolso - FACETA_FUNDO) + 2.6, bo[0] - xm, bo[2] - xm, f"bolso {f2(bo[2] - bo[0])}", acima=False)


def conflitos(cx: Caixa) -> list[str]:
    out = []
    p = cx.pecas
    for ref, nome in (("D601", "LED RGB"), ("U505", "sensor de luz OPT3001"),
                      ("D103", "LED de carga"), ("D104", "LED de erro da carga")):
        q = p.get(ref)
        if q and (q["atras"] or q["y"] < SOMBRA_DISPLAY[1]):
            out.append(f"{ref} ({nome}) esta em ({q['x']:g}; {q['y']:g}) da placa, "
                       + ("no verso" if q["atras"] else f"DEBAIXO do vidro do display (y < {SOMBRA_DISPLAY[1]:g})")
                       + ": nenhuma janela na tampa o alcanca, e a tampa ficou sem a janela dele. A peca tem de mudar de lugar na placa.")
    for x, y in cx.furos_sobre_celula:
        out.append(f"O furo M2 da placa em ({x - PLACA_X0:g}; {y - PLACA_Y0:g}) fica em cima da celula: nao pode ter bossa. "
                   "A placa fica em UM parafuso (o outro furo) e tres pilares; o furo precisa mudar para fora da sombra da celula, por exemplo para y >= 72.")
    altos = []
    sem_peca = M3.montagem_padrao()               # what the JDI's build leaves off
    for ref, q in sorted(p.items()):
        y0, y1 = q["caixa"][1], q["caixa"][3]
        if q["atras"] and y1 > SOMBRA_CELULA[0] and y0 < SOMBRA_CELULA[1] and q["altura"] > CELULA_VAO:
            altos.append(f"{ref} {q['altura']:g} mm sob a celula (teto {CELULA_VAO:g}; "
                         f"{f2(CELULA_TETO - q['altura'])} sobre a celula mais grossa"
                         + (", e so na montagem da Sharp)" if ref in sem_peca else ")"))
        if not q["atras"] and y1 > SOMBRA_DISPLAY[0] and y0 < SOMBRA_DISPLAY[1] and q["altura"] > DISPLAY_VAO:
            altos.append(f"{ref} {q['altura']:g} mm sob o display (teto {DISPLAY_VAO:g})")
    if altos:
        out.append("Pecas mais altas que o teto da sombra em que estao (regra ME2 do dry run), que a caixa nao resolve: " + "; ".join(altos) + ".")
    out.append(f"A celula ({CELULA_W:g}) e o display ({DISPLAY_W:g}) sao mais largos que a placa ({PLACA_W:g}): as nervuras da celula e o bolso do display "
               "estao na caixa, fora da placa, e e a caixa que os posiciona.")
    out.append("O plugue do J102 encaixado apoia no R114 e no R606 da placa (regra CC5 da placa, ja registrada na revisao "
               "da caixa, parte 11): a saida para o plugue da bateria fica para a montagem da placa.")
    out.append(f"A junta por dentro das quatro torres (item 9) nao coube: a borda esquerda da placa passa a 3,5 mm da torre "
               f"do canto esquerdo do USB-C, e o desvio da junta pede 5,8. Por escolha do dono em 2026-12-10, essa torre fica "
               f"dentro da junta, com parafuso de vedacao (anel sob a cabeca, assento liso no rebaixo), e a caixa ganhou "
               f"{f2(H_C - 107.4)} mm de comprimento para a junta passar livre do J101, da ponta da placa e dos cantos do display.")
    return out


def pagina_3(doc, cx: Caixa):
    page = doc.new_page(width=842, height=595)
    _t(page, 30, 32, "Premissas, o que nao bate, e as pecas", 11)
    y = 54
    j302 = cx.pecas.get("J302")
    rabicho = (f2(math.hypot((cx.berco[0] + cx.berco[2]) / 2 - (PLACA_X0 + j302["x"]), cx.berco[3] - (PLACA_Y0 + j302["y"])))
               if j302 else "-")
    lado = (W_C - CELULA_W) / 2 - JUNTA_BANDA
    itens = [
        f"Caixa {W_C:g} x {H_C:g} x {f2d(T_C)} mm (a opcao C do dono, com a area ativa do display no centro, alongada em 2026-12-10 para a junta). "
        f"Cantos de raio {R_C:g} na planta ({R_C_USB:g} na ponta do USB-C), paredes de {PAREDE:g} ({PAREDE_PONTA:g} nas pontas da tampa), fundo de {FUNDO:g}. "
        f"Um chanfro so em volta do topo, regrado de um pe nivelado em z {f2d(Z_CINTURA)} ate a face: {f2(CHANFRO)} nos lados, {f2(CHANFRO_FACETA)} ao lado "
        f"da faceta e {f2(CHANFRO_PONTA)} nas pontas; raios de {f2(R_ARESTA)} na aresta de cima, {f2(R_PE_CHANFRO)} no pe do chanfro e {f2(R_FUNDO)} no fundo.",
        f"Junta (item 8): a concha e uma bandeja ate o plano de particao em z {f2d(Z_PARTICAO)}, na altura da celula, com as paredes de {f2(JUNTA_BANDA)} ali; "
        f"um anel de espuma de silicone de celulas fechadas de {f2(ESPUMA_JUNTA_ESP)} (1/8 pol), cortado com {f2(ESPUMA_JUNTA_LARG)} de largura, num canal de "
        f"{f2(CANAL_LARG)} x {f2(CANAL_PROF)} com o meio a {f2(CANAL_CENTRO)} da pele; o ressalto de {f2(RESSALTO_LARG)} da tampa aperta a espuma {APERTO:.0%} "
        f"ate a tampa assentar na borda de fora (o batente, nylon contra nylon). Nas curvas em volta das torres o caminho tem raio de {f2(CURVA_JUNTA)}. "
        f"A celula fica com {f2(lado)} de cada lado entre as paredes. Um sulco de {f2(SULCO[0])} marca a linha.",
        f"Placa {PLACA_W:g} x {PLACA_H:g} x {PLACA_ESP:g}, gnssbike.kicad_pcb de hoje: x {f2(PLACA_X0)} a {f2(PLACA_X0 + PLACA_W)} e a {f2(FOLGA_PLACA)} mm "
        f"da parede da concha na ponta do USB-C (y {f2(PLACA_Y0)} a {f2(PLACA_Y0 + PLACA_H)}), para a boca do J101 ficar 0,3 alem do ressalto da junta; "
        f"a abertura do USB-C ({f2(cx.usb[1] - cx.usb[0])} x {f2(cx.usb[3] - cx.usb[2])}, na parede da tampa) e do tamanho da capa de um cabo.",
        f"Pilha: celula LiPo 705050 ({CELULA_ESP:g} x 50 x 50, ate {CELULA_ESP_MAX:g}; {CELULA_W:g} x {CELULA_H:g} com o PCM dobrado) colada no fundo com fita "
        f"de {FITA_CELULA:g}; {f2(CELULA_TETO)} mm sobre a celula mais grossa ate a placa; a placa em {f2(PLACA_Z0)}-{f2(PLACA_Z1)}, em "
        f"{len(cx.bossas_placa)} bossa(s) M2 e {len(cx.pilares)} pilares; {DISPLAY_VAO:g} mm de pecas da frente; o display JDI "
        f"({DISPLAY_W:g} x {DISPLAY_H:g} x {DISPLAY_ESP:g}) colado sob a tampa com fita de {FITA_DISPLAY:g}, entre abas; a lente de vidro de "
        f"{f2(LENTE_ESP)} sobre fita de {f2(LENTE_COLA)} no rebaixo da face, rente a ela, com borda preta.",
        f"Teclado (itens 2 a 4): uma manta de TPU de {f2(MANTA_ESP)} em L, impressa em varias cores, prensada contra a tampa pelo friso de um quadro de PA11 "
        f"preso por 2 parafusos M2 x 5; tres capas de {f2(TECLA_CAPA[0])} x {f2(TECLA_CAPA[1])} {f2(TECLA_SALIENCIA)} acima da face, sobre membranas de "
        f"{', '.join(f2(t) for t in TECLAS_MEMBRANA)}; um pino de o{f2(PINO_D)} solto no quadro entre a manta e cada TS-1088R; quatro janelas de TPU translucido "
        f"(D103, D104, D601 e U505), cada uma sobre um tubo de luz do quadro.",
        f"Tampa presa por 4 parafusos M2 x 8 que entram por baixo, pelo fundo (cabeca num rebaixo de {f2(REBAIXO_M2[0])} x {f2(REBAIXO_M2[1])}), em bossas "
        f"que descem da tampa por torres da concha (item 9): tres torres ficam fora da junta, que desvia por dentro delas, e os parafusos dessas nao "
        f"precisam de vedacao; a do canto esquerdo do USB-C fica dentro da junta (bossa de o{f2(BOSSA_VEDADA_D)}), e o parafuso dela e de vedacao, com "
        f"anel sob a cabeca, num assento liso. Furo cego de o{f2(BOSSA_FURO)} e {f2(FURO_CEGO_TAMPA)} de fundo (auto-atarraxante).",
        f"USB-C: o tampao de TPU (item 6) tem o tamanho da abertura e vai ate {f2(TAMPAO_LIVRE)} da boca do receptaculo, com dois aneis de "
        f"{f2(TAMPAO_ANEL[0])} x {f2(TAMPAO_ANEL[1])} a {', '.join(f2(d) for d in TAMPAO_ANEIS)} da face e uma alca que desce a parede e entra, com "
        f"a cabeca em T, numa fenda do fundo.",
        f"Respiros (item 7): os furos do buzzer e do barometro no fundo, cada um sob um adesivo de ePTFE num rebaixo de {f2(RESPIRO_REBAIXO)} por dentro. "
        f"Encaixe Garmin (item 10): o macho de um quarto de volta no meio do fundo, acertado por cupons no suporte do dono.",
        f"Antena GNSS externa (opcao): berco entre duas nervuras na parede de cima, para uma patch de {ANT_EXT_W:g} x {ANT_EXT_H:g} x {ANT_EXT_ESP:g} em pe; "
        f"o rabicho U.FL vai ao J302 da placa, a {rabicho} mm.",
        "Material (item 11): PA11 preto em MJF, com tolerancia da HP (Cpk 1,33); o teclado e o tampao em TPU por FDM. Nada impresso: "
        "os cupons do primeiro pedido acertam a junta, o teclado e o encaixe antes da caixa.",
    ]
    for s in itens:
        y = _paragrafo(page, 30, y, s, 7.2)
        y += 3
    y += 6
    _t(page, 30, y, "O que nao bate", 9.5)
    y += 15
    for i, s in enumerate(conflitos(cx), 1):
        y = _paragrafo(page, 30, y, f"{i}. {s}", 7.2)
        y += 3
    y += 6
    _t(page, 30, y, "Pecas e arquivos", 9.5)
    y += 15
    for s in [
        "caixa-concha, caixa-tampa, caixa-quadro-teclado e caixa-pinos-teclado (.stl e .step: PA11 em MJF, como ficam na caixa); "
        "caixa-teclado e caixa-teclado-janelas (TPU preto e translucido, uma impressao); caixa-tampao-usb (TPU, impresso deitado). "
        "DXF: caixa-cobertura-faceta (PC ou PET de 0,6), caixa-lente (vidro de 0,7 com a janela clara), caixa-junta-espuma (o anel de espuma), "
        "caixa-eptfe-buzzer e caixa-eptfe-barometro.",
        f"Ferragens: 3 parafusos M2 x 8 e 1 M2 x 8 de vedacao (tampa, por baixo), 2 M2 x 5 (quadro do teclado), {len(cx.bossas_placa)} M2 x 6 (placa); "
        f"fita de {FITA_CELULA:g} para a celula, de 0,15 para os modulos e a lente, de 0,2 para o display; espuma de silicone de 1/8 pol; ePTFE adesivo.",
        "Os STL, STEP e DXF saem do caixa_cad.py, como solidos fechados, junto com as tres vistas; ele so os grava se a montagem inteira passar nas regras dele.",
    ]:
        y = _paragrafo(page, 30, y, s, 7.2)
        y += 3


# ------------------------------------------------------------------ main
def main() -> int:
    pecas = ler_placa()
    cx = Caixa(pecas)
    print(f"caixa {W_C:g} x {H_C:g} x {T_C:g}; placa em x {PLACA_X0:g}-{PLACA_X0 + PLACA_W:g}, y {PLACA_Y0:.1f}-{PLACA_Y0 + PLACA_H:.1f}; "
          f"z: celula {CELULA_Z0:.1f}-{CELULA_Z1:.1f}, placa {PLACA_Z0:.1f}-{PLACA_Z1:.1f}, display {DISPLAY_Z0:.1f}-{DISPLAY_Z1:.1f}, "
          f"tampa {TAMPA_Z0:.1f}-{T_C:g}; {len(cx.teclas)} teclas, {len(cx.bossas_placa)} bossa(s) da placa, {len(cx.furos_sobre_celula)} furo(s) sobre a celula")
    doc = fitz.open()
    pagina_1(doc, cx)
    pagina_2(doc, cx)
    pagina_3(doc, cx)
    doc.save(HERE / "gnssbike-caixa.pdf", garbage=3, deflate=True)
    print("  gnssbike-caixa.pdf: 3 paginas")
    for s in conflitos(cx):
        print("  - " + s)
    # The STL and STEP to print come from caixa_cad.py, as closed solids, and
    # only once the assembled device passes its rules (until 2026-10-26 this
    # script wrote triangle soups, mirrored); the three 3D views too, since
    # 2026-10-27, when the shell and the lid became solids only.
    return 0


if __name__ == "__main__":
    sys.exit(main())
