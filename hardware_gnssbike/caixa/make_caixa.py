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
# 62 x 106, not the concept's 62 x 104 (the case's dry run, 2026-09-26):
# the 95 mm board 0,5 off the bottom wall left 4,5 mm between its top
# edge and the top wall, and the cradle for the external GNSS antenna (a
# 12 x 12 x 4 patch standing against that wall between two ribs, with a
# lip in front and 0,5 mm to the board) needs 6,1. Two millimetres of
# length buy the option the owner asked to keep.
# 63 and not 62 since 2026-10-18: the board takes the JDI or the Sharp, and
# the union of their outlines (43,02 across) has to fit between the two
# bevels with 0,5 mm of wall behind each module pocket and 1,0 mm from the
# glass to the bevel's inner face (CX10, CX11); at 62 there were 42,30
# 64 and not 63 since 2026-10-19: the module pockets sized for the module's
# +-0,3 (MODULO_TOL) are 0,45 deeper and 0,2 wider across the bevel, and the
# pocket's deep upper corner came to 0,06 mm of the bevel's inner face. One
# millimetre of width gives it 0,6, with the same 1,0 to the glass.
# 68 and not 64 since 2026-10-26: measured as solids (caixa_cad.py), each
# bevel pocket's LOWER corner was 1,38 mm below the bevel's foot - the
# section crossed itself, the pocket opened into the case and the module
# sat on the shell's wall. The bevel grew to CHANFRO = 9,5 and the module
# moved up its slope (CHANFRO_DESLOC_MOD), and then the pocket's upper
# corner needs the glass 12,3 mm from the outer wall: 68.
# The plan's corners have a radius of 10 and not 7 since 2026-10-27: the
# rounded case the owner approved that day (part 12 of
# 12-revisao-da-caixa.md); the lid's screws went 1 mm in with them.
W_C, H_C, R_C = 68.0, 106.0, 10.0
# The lid's plate is the 0,8 lip over the glass's edge since 2026-10-27 (it
# was 1,5), which brings the glass 1,0 under the face, as on a Garmin; the
# height of the case comes out of the stack, under the parts held. Where a
# recess in the face would leave less than the lip under it, a pad hangs
# under the plate (Caixa.almofadas), but over the glass's end, where the
# keys' membrane leaves 0,4: the owner's call of 2026-10-27, to be checked
# against the print service's design rules.
PAREDE, FUNDO, TAMPA = 2.0, 1.5, 0.8
# The bevel runs round the whole top since 2026-10-27, ruled from the
# plan's outline at a level foot (Z_CINTURA) up to the top face's outline,
# so its angle changes along the way. CHANFRO is its run on the long sides,
# where the modules are, equal to its rise (45 degrees): 7,5 and not the
# first concept's 6,2 (the case's dry run, 2026-09-26), because the sloped
# face, CHANFRO * sqrt(2), holds the module across it with a land for the
# cover at each end; 9,5 and not 7,5 since 2026-10-26, for 0,5 mm of solid
# under the pocket's deep lower corner (CX10, CHANFRO_DESLOC_MOD); 10 and
# not 9,5 since 2026-10-27, so that the 1 mm round of the top edge clears
# the covers (at 9,5 a cover's upper end came 0,11 from it).
# CHANFRO_FACETA beside the facet, which is 52,2 wide; CHANFRO_PONTA at both
# ends, nearly upright: 1,2 is the least whose foot's round builds
# (armadilhas-hardware.md). The far end was 6 in the concept; the owner
# made it upright on 2026-10-27, because at 6 the external antenna's patch
# stood 22,8 mm3 outside the case.
CHANFRO, CHANFRO_FACETA, CHANFRO_PONTA = 10.0, 5.5, 1.2
# where (plan y) the long side's bevel narrows to the facet's: past the
# last bevel cover, short of the facet
TRANS = (74.0, 88.0)
# the top face's corners: at the far end the plan's radius less the bevel,
# so that their arcs start where the plan's do; at the USB-C end 6
R_TOPO, R_BASE = R_C - CHANFRO_PONTA, 6.0
# the rounds: the top face's edge, the bevel's foot, the floor's edge
R_ARESTA, R_PE_CHANFRO, R_FUNDO = 1.0, 1.2, 2.0
# the span (plan y) the bevel modules are spread over, two a side
CHANFRO_Y = (16.0, 76.0)
# the parting line: one level plane PARTICAO_SOB under the bevel's foot,
# below its round, where the shell (a tray) meets the lid (a deep cap); a
# groove SULCO deep and tall marks it all round
PARTICAO_SOB, SULCO = 1.5, (0.3, 0.4)
FOLGA_PLACA = 0.5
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
# panels' outlines in, which the bevels and the cell keep. Since 2026-10-26
# the board is PLACA_DESLOC left of it and the JDI TELA_DESLOC right, 1,4 mm
# closer: the JDI's tails then reach J401 and J402 for any height they leave
# the glass at, and their stiffened ends still lie straight (caixa_cad CC13).
X_REF = (W_C - PLACA_W) / 2.0
PLACA_DESLOC, TELA_DESLOC = 0.7, 0.7
PLACA_X0 = X_REF - PLACA_DESLOC
PLACA_Y0 = H_C - PAREDE - FOLGA_PLACA - PLACA_H
# The stack, from the floor up (since 2026-10-27; until then from a face
# fixed at 18,2 down): the cell on its tape, the room over the thickest
# cell, the board, the front parts under the glass, the glass glued under
# the lid round the window, the lid. The face comes out at 17,15.
CELULA_Z0 = FUNDO + FITA_CELULA
CELULA_Z1 = CELULA_Z0 + CELULA_ESP
PLACA_Z0 = CELULA_Z0 + CELULA_ESP_MAX + CELULA_TETO
PLACA_Z1 = PLACA_Z0 + PLACA_ESP                   # board top face
DISPLAY_Z0 = PLACA_Z1 + DISPLAY_VAO
DISPLAY_Z1 = DISPLAY_Z0 + DISPLAY_ESP
TAMPA_Z0 = DISPLAY_Z1 + FITA_DISPLAY              # the plate's underside
T_C = TAMPA_Z0 + TAMPA                            # the face
Z_CINTURA = T_C - CHANFRO                         # the bevel's foot, level all round
Z_PARTICAO = Z_CINTURA - PARTICAO_SOB
# keys: square cap (stem) in a square hole, a square flange under the lid,
# straight over the board's switch (the owner moved the switches to the
# case's pitch on 2026-09-26, so no lever is needed), a membrane recess
TECLA_FURO = 5.6
TECLA_CAPA = 5.0
BARRA_LARG = 7.0                                  # the flange under the lid
BARRA_ESP = 0.5
# the bevel solid's thickness, perpendicular to its slope: the module
# pocket plus the cover recess plus 0,5 mm of wall left behind them (at the
# lid's 1,5 the pocket went straight through - the case's own dry run)
CHANFRO_ESP = max(TAMPA, COBERTURA_ESP + MODULO_BOLSO + 0.5)
# how far up its slope, from the slope's middle, each bevel module sits: so
# far that 0,5 mm of solid stays under the pocket's deep lower corner, above
# the bevel's level foot (2026-10-26; centred, the corner was 1,38 below it)
CHANFRO_DESLOC_MOD = math.ceil(((COBERTURA_ESP + MODULO_BOLSO) + 0.5 * math.sqrt(2)
                                + (MODULO_H + 2 * MODULO_TOL) / 2 - CHANFRO * math.sqrt(2) / 2) * 10) / 10
# the bevel solid's inner face is parallel to the slope up to this far from
# the display's glass, then vertical to the lid's top: the parallel line
# alone would end 0,4 mm from the glass (CX11 of the case's dry run)
FOLGA_VIDRO_CHANFRO = 1.0
# the wire slots through each bevel pocket's floor, one at each end of the
# module along y (the module's two pads are marked + and - on its back;
# the datasheet does not say where, so a slot at each end): FIO_CHANFRO_Y
# along y, FIO_CHANFRO_S along the slope, FIO_CHANFRO_DESLOC from the
# pocket's end
FIO_CHANFRO_Y, FIO_CHANFRO_S, FIO_CHANFRO_DESLOC = 1.5, 2.0, 0.4
# The facet below the keys. Until 2026-10-26 it was built into the lid and
# stood 1,95 over its top, which then had no flat face to print on; from
# then a part of its own, glued on the lid's flat top and located by two
# pins of 1,75 mm filament. Since 2026-10-27, with the case printed in
# powder (MJF or SLS: no supports), it is again the lid's own: a low
# plateau FACETA_SOBE over the face, its pockets' floor FACETA_FUNDO thick
# hanging under the plate. 0,9 is the least over J101 (3,32 tall in its 3D
# body): the floor's underside keeps 0,33 off it. FACETA_PAREDE round the
# cover's recess; R_FACETA its corners.
FACETA_FUNDO, FACETA_SOBE, FACETA_PAREDE, R_FACETA = 0.5, 0.9, 1.0, 2.5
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
# down to TAMPAO_LIVRE off the receptacle's face, and a dimple of radius
# COVINHA in the wall under it lets a fingernail in (the flange would have
# stood inside the top edge's round).
USB_CAPA = (12.35, 6.5)                           # the overmold, w x h
USB_ABERTURA, R_ABERTURA = (13.0, 7.0), 0.5       # the opening for it
USB_ALT = 3.26                                    # the receptacle's height on the board
TAMPAO_LIVRE, COVINHA = 0.4, 2.0
# a side, TPU pressed into the opening: 0,25 since 2026-10-26, so that a
# plug printed 0,1 thin in an opening printed 0,1 wide still presses
TAMPAO_INTERF = 0.25
# The lid's two end walls are PAREDE_PONTA thick, square to the face, from
# the parting line up (since 2026-10-27). Leaning in with the face, a wall
# of PAREDE came 0,08 mm from the board's edge at the USB-C end, which sits
# FOLGA_PLACA off the shell's wall, and its skirt under the opening passed
# 0,04 from the receptacle's mouth as the lid came down.
PAREDE_PONTA = 1.6
# the cradle for an external GNSS patch antenna, an option the owner wants
# to keep: 12 x 12 x 4 mm, standing against the top wall's inner face,
# between two ribs, its U.FL pigtail to J302 on the board. BERCO_DESLOC off
# the shell's wall since 2026-10-27 (the owner's choice): above the
# bevel's foot the lid's far wall leans in over the patch's back
ANT_EXT_W, ANT_EXT_H, ANT_EXT_ESP, ANT_EXT_FOLGA = 12.0, 12.0, 4.0, 0.3
BERCO_DESLOC = 0.5
MEMBRANA_ESP = 0.3
MEMBRANA_REBAIXO = 0.4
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
PARAFUSO_TAMPA = ((6.5, 6.5), (W_C - 6.5, 6.5), (6.5, H_C - 6.5), (W_C - 6.5, H_C - 6.5))
FURO_M2 = 2.4                                     # an M2's clearance hole: prints near 2,2
REBAIXO_M2 = (5.0, 1.8)                           # counterbore for its pan head (4,0 x 1,6), a driver's room
PE_BOSSA, VAO_BOSSA, FURO_CEGO_TAMPA, PE_BOSSA_R = 1.0, 0.3, 7.5, 3.5
# the bosses' hole for an M2 self-tapping screw: 1,7 drawn prints near 1,6
BOSSA_D, BOSSA_FURO, BOSSA_PLACA_D, PILAR_D = 5.0, 1.7, 4.5, 3.0
# the LED and the light sensor: PROPOSED board positions (page 3 says why)
LED_PROPOSTA = (3.5, 70.5)
SENSOR_LUZ_PROPOSTA = (17.5, 70.0)
LED_FURO, SENSOR_FURO = 2.5, 3.0
# The light sensor's window is sealed by a clear disk of its own, 0,5 mm PC
# or PET in a counterbore SENSOR_REBAIXO wide and SENSOR_REBAIXO_ESP deep
# (0,1 of glue). Until 2026-10-19 it was an open hole of 3,5 mm, which let
# the rain in and ran 0,95 mm into the solar facet. It cannot go under the
# keys' membrane instead: the translucent membrane carries the LEDs' light
# along inside it, and the sensor would read the LEDs.
SENSOR_REBAIXO, SENSOR_REBAIXO_ESP = 5.0, 0.6
# The charge and error LEDs of the nPM1300 (D103, D104) sit in the key row
# since 2026-10-18, each under a window of its own (leds-a2 of the schematic
# review: under the display nobody saw them).
LEDS_DE_CARGA, LED_CARGA_FURO = ("D103", "D104"), 1.5

COR_CAIXA = (0.22, 0.23, 0.26)
COR_TAMPA = (0.27, 0.28, 0.31)
COR_CELULA = (0.30, 0.31, 0.34)
COR_DISPLAY = (0.13, 0.14, 0.17)
COR_JANELA = (0.55, 0.58, 0.55)
COR_MODULO = (0.06, 0.08, 0.14)
COR_COBERTURA = (0.70, 0.78, 0.82)
COR_TECLA = (0.45, 0.46, 0.48)
COR_MEMBRANA = (0.60, 0.62, 0.64)


# ------------------------------------------------------------ geometry
def secao_fora(z: float) -> dict:
    """The outside's cross-section at height z, as its outline's terms: xl
    the long sides' inset where the modules are, xf beside the facet, ye at
    both ends, ra and rb the corners' radii at the far and the USB-C end.
    The plan under the bevel's foot, the ruled bevel interpolated over it."""
    f = min(max((z - Z_CINTURA) / (T_C - Z_CINTURA), 0.0), 1.0)
    return dict(xl=CHANFRO * f, xf=CHANFRO_FACETA * f, ye=CHANFRO_PONTA * f,
                ra=R_C + (R_TOPO - R_C) * f, rb=R_C + (R_BASE - R_C) * f)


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


def contorno_arredondado(x0, y0, x1, y1, r, n=6):
    """A rounded rectangle as a closed polyline (y down), n points per corner."""
    pts = []
    cantos = ((x1 - r, y0 + r, -90.0), (x1 - r, y1 - r, 0.0),
              (x0 + r, y1 - r, 90.0), (x0 + r, y0 + r, 180.0))
    for cx, cy, a0 in cantos:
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
        self.fora = contorno_arredondado(0.0, 0.0, W_C, H_C, R_C)
        self.dentro = contorno_arredondado(PAREDE, PAREDE, W_C - PAREDE, H_C - PAREDE, R_C - PAREDE)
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
        # Keys. The three switches are on the board at the case's pitch
        # (the owner moved them there on 2026-09-26: x 3,6, 17 and 30,4 of
        # the board, 13,4 mm apart, the widest the board's edge allows, and
        # spread across the display's width), so the caps sit straight over
        # them. Each cap has a square stem through the lid and a wider
        # flange under it, which is what presses the switch and keeps the
        # cap in; the stem is square so the cap cannot turn.
        self.teclas = [(PLACA_X0 + p["x"], PLACA_Y0 + p["y"]) for p in teclas(pecas)]
        self.capas = list(self.teclas)
        self.furos_teclas = [quadrado(x, y, TECLA_FURO) for x, y in self.capas]
        if self.capas:
            xs = [x for x, _y in self.capas]
            ys = [y for _x, y in self.capas]
            self.rebaixo_membrana = (min(xs) - 6.0, min(ys) - 5.0, max(xs) + 6.0, max(ys) + 5.0)
        else:
            self.rebaixo_membrana = None
        self.topo_tecla = PLACA_Z1 + TECLA_ALT            # the switch's plunger top
        # the facet: a plateau below the keys, two module pockets, one cover.
        # 9,0 below the keys' holes and not 6,0 since 2026-10-19: the light
        # sensor's sealed window sits in the band between the membrane's
        # recess and the facet, with 0,9 mm to each (CX9)
        y_ini = (max(ys) + TECLA_FURO / 2 + 9.0) if self.teclas else PLACA_Y0 + 72.0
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
        # the facet's plateau: the cover's recess and a wall round it, which
        # keeps it off the two corner screws at the USB-C end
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
        # the bevels: two modules a side, along y; the wire slots at the two
        # ends of each pocket; where the shell's long walls stop under the
        # bevel; how far in the bevel solid may reach at the lid (the glass)
        self.modulos_chanfro = []
        self.furos_fio_chanfro = []
        y0, y1 = CHANFRO_Y
        vao = (y1 - y0 - 2 * MODULO_W - 2 * MODULO_FOLGA * 2) / 3.0
        for lado in ("L", "R"):
            for k in range(2):
                ya = y0 + vao + k * (MODULO_W + 2 * MODULO_FOLGA + vao)
                yb = ya + MODULO_W + 2 * MODULO_FOLGA
                self.modulos_chanfro.append((lado, ya, yb))
                self.furos_fio_chanfro.append((lado, ya + FIO_CHANFRO_DESLOC, ya + FIO_CHANFRO_DESLOC + FIO_CHANFRO_Y))
                self.furos_fio_chanfro.append((lado, yb - FIO_CHANFRO_DESLOC - FIO_CHANFRO_Y, yb - FIO_CHANFRO_DESLOC))
        self.z_parede_chanfro = Z_CINTURA                 # the bevel's foot
        self.x_interno_chanfro = self.uniao[0] - FOLGA_VIDRO_CHANFRO
        # windows for the LED and the light sensor, over the parts where the
        # board has them (a part under the display gets no window: the
        # conflict list says so)
        self.furo_led = self.furo_sensor = None
        led = pecas.get("D601")
        if led and not led["atras"] and led["y"] >= SOMBRA_DISPLAY[1]:
            self.furo_led = quadrado(PLACA_X0 + led["x"], PLACA_Y0 + led["y"], LED_FURO)
        self.furos_led_carga = {}
        for ref in LEDS_DE_CARGA:
            q = pecas.get(ref)
            if q and not q["atras"] and q["y"] >= SOMBRA_DISPLAY[1]:
                self.furos_led_carga[ref] = quadrado(PLACA_X0 + q["x"], PLACA_Y0 + q["y"], LED_CARGA_FURO)
        # The floor of the membrane recess is a plate of its own, and until
        # 2026-10-18 it was cut only for the keys: the window of the RGB LED,
        # which sits in the key row, was open in the full plate and closed in
        # the recess, so its light never left the case. Every LED window inside
        # the recess is cut through its floor too; the TPU membrane over it is
        # natural (translucent), and the light goes through it.
        rx = self.rebaixo_membrana
        self.furos_rebaixo = list(self.furos_teclas)
        for f in [self.furo_led] + list(self.furos_led_carga.values()):
            if f and rx and rx[0] <= f[0] and f[2] <= rx[2] and rx[1] <= f[1] and f[3] <= rx[3]:
                self.furos_rebaixo.append(f)
        luz = pecas.get("U505")
        if luz and not luz["atras"] and luz["y"] >= SOMBRA_DISPLAY[1]:
            self.furo_sensor = quadrado(PLACA_X0 + luz["x"], PLACA_Y0 + luz["y"], SENSOR_FURO)
        # the counterbore of the sensor window's clear disk
        self.rebaixo_sensor = None
        if self.furo_sensor:
            self.rebaixo_sensor = quadrado(PLACA_X0 + luz["x"], PLACA_Y0 + luz["y"], SENSOR_REBAIXO)
        # The pads under the plate, (x0, y0, x1, y1, depth): under each recess
        # in the face, as deep as the recess, so that its floor keeps the
        # plate's TAMPA; never over the glass's pocket (there the membrane's
        # floor is TAMPA less its recess, glued on the glass's end)
        self.almofadas = []
        bolso = self.bolso_display
        for r, prof in ((rx, MEMBRANA_REBAIXO), (self.rebaixo_sensor, SENSOR_REBAIXO_ESP)):
            if not r:
                continue
            x0, y0, x1, y1 = r
            if x0 < bolso[2] and bolso[0] < x1 and y0 < bolso[3] <= y1:
                y0 = bolso[3]                     # the part past the glass's end
            self.almofadas.append((x0, y0, x1, y1, prof))
        # USB-C opening in the bottom wall (and the lid's rim), centred on
        # J101's mouth and as big as a cable's overmold, so the plug goes in
        # to its full depth (until 2026-10-26 a 10 x 4,16 notch stopped the
        # overmold on the wall); the TPU plug fills it
        j101 = pecas.get("J101")
        jx = PLACA_X0 + (j101["x"] if j101 else PLACA_W / 2)
        zc = PLACA_Z1 + USB_ALT / 2
        aw, ah = USB_ABERTURA
        self.usb = (jx - aw / 2, jx + aw / 2, zc - ah / 2, zc + ah / 2)   # x0, x1, z0, z1
        # holes in the floor: sound under the buzzer, vent under the barometer
        self.furos_fundo = []
        ls = pecas.get("LS601")
        if ls and ls["atras"]:
            bx, by = PLACA_X0 + ls["x"], PLACA_Y0 + ls["y"]
            for dx in (-2.5, 0.0, 2.5):
                self.furos_fundo.append(quadrado(bx + dx, by, 1.2))
        baro = pecas.get("U502")
        self.respiro = None
        if baro and baro["atras"]:
            bx, by = PLACA_X0 + baro["x"], PLACA_Y0 + baro["y"]
            self.respiro = (bx, by)
            self.furos_fundo.append(quadrado(bx, by, 1.5))
        # what holds the board: the M2 holes of the board that are NOT over
        # the cell get a screw boss; the rest of the board rests on posts
        self.bossas_placa, self.furos_sobre_celula = [], []
        cx0, cy0, cx1, cy1 = self.celula
        for fx, fy in MD.FUROS_DOC:
            x, y = PLACA_X0 + fx, PLACA_Y0 + fy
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
        # cell ribs: three, 2 mm thick, 5 mm tall, 0,6 mm off the cell (a
        # 705050 is 50 +-0,5 wide, and the ribs may print 0,1 fat); none
        # across the end where its protection board and cable are, toward
        # J102 (and under J103, which hangs to 0,2 mm over a rib's top there)
        # (the end rib runs over the side ribs' ends: touching them only at a
        # corner, as it did, it left an edge shared by four faces, which a
        # slicer may refuse - caixa_cad's watertight check)
        f = 0.6
        self.nervuras = [
            (cx0 - f - 2.0, cy0 - f, cx0 - f, cy1 + f), (cx1 + f, cy0 - f, cx1 + f + 2.0, cy1 + f),
            (cx0 - f - 2.0, cy0 - f - 2.0, cx1 + f + 2.0, cy0 - f)]
        # the receptacle's mouth (plan y), where the plug's body stops
        self.boca_usb = PLACA_Y0 + j101["fab"][3] if j101 else H_C - PAREDE
        # the external antenna's cradle: the slot BERCO_DESLOC off the top
        # wall's inner face (x0, y0, x1, y1 in plan, z0, z1), its two ribs,
        # which start at the patch's back and so stand clear of the lid's
        # far wall leaning in over them, and a low lip at each face of the
        # slot, so the patch can tip neither way
        meio = W_C / 2.0
        s_w = ANT_EXT_W + 2 * ANT_EXT_FOLGA
        s_d = ANT_EXT_ESP + 2 * ANT_EXT_FOLGA
        b0 = PAREDE + BERCO_DESLOC
        self.berco = (meio - s_w / 2, b0, meio + s_w / 2, b0 + s_d, FUNDO, FUNDO + ANT_EXT_H + ANT_EXT_FOLGA)
        self.nervuras_berco = [
            (meio - s_w / 2 - 1.0, b0 + ANT_EXT_FOLGA, meio - s_w / 2, b0 + s_d + 1.0),
            (meio + s_w / 2, b0 + ANT_EXT_FOLGA, meio + s_w / 2 + 1.0, b0 + s_d + 1.0),
            (meio - s_w / 2, b0 + s_d, meio + s_w / 2, b0 + s_d + 1.0),
            (meio - s_w / 2, PAREDE, meio + s_w / 2, b0)]
        # what holds the display: tabs under the lid, foam pads on the board
        self.abas_tela = self._abas_tela()
        self.espumas = self._espumas()

    def _abas_tela(self) -> list:
        """The tabs under the lid that hold the JDI, FOLGA_TELA off its
        glass (the right bevel's inner face is the fourth side): ABA_TELA
        tall, with a 45-degree lead-in on the edge toward the glass, which
        steers the glass as the lid comes down on it. Along the tail edge
        they keep 1 mm off each tail, at the key end 1 mm off each key's
        hole. Each is (axis it runs along, start, end, profile across)."""
        dx0, dy0, dx1, dy1 = self.display
        z1, z0, e = TAMPA_Z0, TAMPA_Z0 - ABA_TELA, ABA_ENTRADA

        def livres(a: float, b: float, fora: list) -> list:
            out = [(a, b)]
            for p, q in fora:
                out = [s for u, v in out for s in ((u, min(v, p)), (max(u, q), v)) if s[1] - s[0] >= 4.0]
            return out
        abas = []
        xi, xo = dx0 - FOLGA_TELA, self.x_interno_chanfro - 0.5
        perfil = [(xo, z1), (xi, z1), (xi, z0 + e), (xi - e, z0), (xo, z0)]
        caudas = [(dy0 + c - w / 2 - 1.0, dy0 + c + w / 2 + 1.0) for c, w in CAUDAS_JDI]
        for a, b in livres(dy0 + 1.0, dy1 - 1.0, caudas):
            abas.append(("y", a, b, perfil))
        yi = dy0 - FOLGA_TELA                         # the top end
        perfil = [(yi - 1.5, z1), (yi, z1), (yi, z0 + e), (yi - e, z0), (yi - 1.5, z0)]
        abas.append(("x", dx0 + 1.0, dx1 - 1.0, perfil))
        yi = dy1 + FOLGA_TELA                         # the key end
        perfil = [(yi + 1.5, z1), (yi, z1), (yi, z0 + e), (yi + e, z0), (yi + 1.5, z0)]
        teclas = [(x - TECLA_FURO / 2 - 1.0, x + TECLA_FURO / 2 + 1.0) for x, _y in self.capas]
        for a, b in livres(dx0 + 1.0, dx1 - 1.0, teclas):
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

    def _geo_chanfro(self, dz: float = 0.0) -> dict:
        """The left bevel's frame in (x, z), lid in place plus `dz`, where
        the modules are (the long side's straight run, 45 degrees).

        A is the foot of the sloped face, on the wall's outer face, at the
        bevel's level foot; B its top edge (before the rounds); s runs
        along the slope, nrm is the outward normal; comp is the slope's
        length and meio its midpoint; P(a, d) is the point `a` along the
        slope from meio and `d` into the solid. The inner face is E-D,
        parallel to the face at CHANFRO_ESP (E at the foot's height, D where
        that line reaches x_v), then D-C vertical up to the lid's top, x_v
        being FOLGA_VIDRO_CHANFRO short of the display's glass - or, when
        the parallel line reaches the top before that, C = D there.
        """
        t = CHANFRO_ESP
        z_pe = self.z_parede_chanfro + dz
        z_top = T_C + dz
        A = (0.0, z_pe)
        B = (CHANFRO, z_top)
        s = (1 / math.sqrt(2), 1 / math.sqrt(2))
        nrm = (-1 / math.sqrt(2), 1 / math.sqrt(2))
        comp = CHANFRO * math.sqrt(2)
        meio = (A[0] + s[0] * comp / 2, A[1] + s[1] * comp / 2)

        def P(a, d):
            return (meio[0] + s[0] * a - nrm[0] * d, meio[1] + s[1] * a - nrm[1] * d)
        off = t * math.sqrt(2)
        E = (off, z_pe)
        x_v = min(self.x_interno_chanfro, CHANFRO + off)
        D = (x_v, z_pe + (x_v - off))
        C = (x_v, z_top)
        c = COBERTURA_ESP * math.sqrt(2)
        return dict(A=A, B=B, C=C, D=D, E=E, s=s, nrm=nrm, comp=comp, meio=meio, P=P, t=t,
                    off=off, A_=(c, z_pe), B_=(CHANFRO + c, z_top),
                    h_mod=(MODULO_H + 2 * MODULO_FOLGA_L) / 2)

    def secao_dentro(self, z: float) -> dict:
        """The lid's inside at height z, in secao_fora's terms: on the module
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
        """Where the lid's inside on the module sides turns upright, by the glass."""
        alto = T_C - Z_CINTURA
        return Z_CINTURA + (self.x_interno_chanfro - CHANFRO_ESP * math.hypot(1.0, CHANFRO / alto)) * alto / CHANFRO

    @staticmethod
    def _limpar(pol):
        """Drop consecutive duplicate points (C = D when the parallel inner
        line reaches the top first), which ear clipping cannot take."""
        out = []
        for p in pol:
            if not out or abs(p[0] - out[-1][0]) > 1e-9 or abs(p[1] - out[-1][1]) > 1e-9:
                out.append(p)
        if len(out) > 1 and abs(out[0][0] - out[-1][0]) < 1e-9 and abs(out[0][1] - out[-1][1]) < 1e-9:
            out.pop()
        return out

    def _espelhar(self, lado: str, pol):
        return [(W_C - x, z) for x, z in pol] if lado == "R" else list(pol)

    def perfis_modulo_chanfro(self, lado: str, dz: float = 0.0) -> tuple[list, list]:
        """The module's and the cover's cross-sections on one bevel: a
        nominal module on its tape on the pocket's floor, the cover filling
        its recess, COBERTURA_FOLGA past the pocket up and down the slope.
        Until 2026-10-27 the cover was a strip from the bevel's foot to the
        top edge; the rounds of both now take the slope's ends."""
        g = self._geo_chanfro(dz)
        P = g["P"]
        c, h, k = COBERTURA_ESP, MODULO_H / 2, CHANFRO_DESLOC_MOD
        d0 = c + MODULO_BOLSO - MODULO_FITA - MODULO_ESP      # the module's top
        quad_mod = [P(k - h, d0), P(k + h, d0), P(k + h, d0 + MODULO_ESP), P(k - h, d0 + MODULO_ESP)]
        m = g["h_mod"] + COBERTURA_FOLGA
        quad_cob = [P(k - m, 0.0), P(k + m, 0.0), P(k + m, c), P(k - m, c)]
        return self._espelhar(lado, quad_mod), self._espelhar(lado, quad_cob)

    # ---- the small parts: keys, membrane, covers, modules
    def tecla_3d(self, i: int, dz: float = 0.0, origem=None) -> Malha:
        """One key: the bar over its switch reaching the cap, the square
        stem up through the lid. `origem` draws it alone at (0, 0, 0)."""
        m = Malha()
        (sx, sy), (cx, cy) = self.teclas[i], self.capas[i]
        z_pe = self.topo_tecla + dz
        z_topo = TAMPA_Z0 + TAMPA - MEMBRANA_REBAIXO - TECLA_FOLGA + dz   # just under the membrane
        if origem is not None:
            ox, oy, oz = cx - origem[0], cy - origem[1], z_pe - origem[2]
            sx, sy, cx, cy, z_pe, z_topo = sx - ox, sy - oy, cx - ox, cy - oy, z_pe - oz, z_topo - oz
        x0, x1 = min(sx, cx) - BARRA_LARG / 2, max(sx, cx) + BARRA_LARG / 2
        m.caixa(x0, cy - BARRA_LARG / 2, z_pe, x1, cy + BARRA_LARG / 2, z_pe + BARRA_ESP, COR_TECLA)
        m.caixa(cx - TECLA_CAPA / 2, cy - TECLA_CAPA / 2, z_pe, cx + TECLA_CAPA / 2, cy + TECLA_CAPA / 2, z_topo, COR_TECLA)
        return m

    def teclas_3d(self, dz: float = 0.0) -> Malha:
        m = Malha()
        for i in range(len(self.teclas)):
            t = self.tecla_3d(i, dz)
            m.tris += t.tris
            m.cols += t.cols
        return m

    def membrana_3d(self, dz: float = 0.0) -> Malha:
        m = Malha()
        if self.rebaixo_membrana:
            x0, y0, x1, y1 = self.rebaixo_membrana
            z0 = TAMPA_Z0 + TAMPA - MEMBRANA_REBAIXO + dz
            m.caixa(x0, y0, z0, x1, y1, z0 + MEMBRANA_ESP, COR_MEMBRANA)
        return m

    def coberturas_e_modulos_3d(self, dz: float = 0.0) -> tuple[Malha, Malha]:
        cob, mod = Malha(), Malha()
        topo = T_C + FACETA_SOBE + dz                     # the facet's plateau
        x0, y0, x1, y1 = self.cobertura_faceta
        cob.caixa(x0, y0, topo - COBERTURA_ESP, x1, y1, topo, COR_COBERTURA)
        for bx0, by0, bx1, by1 in self.bolsos_faceta:
            z_mod = topo - COBERTURA_ESP - MODULO_BOLSO + MODULO_FITA
            mod.caixa(bx0 + MODULO_FOLGA, by0 + MODULO_FOLGA_L, z_mod,
                      bx1 - MODULO_FOLGA, by1 - MODULO_FOLGA_L, z_mod + MODULO_ESP, COR_MODULO)
        # on the bevels: the module in its pocket, the strip in the recess
        for lado, ya, yb in self.modulos_chanfro:
            quad_mod, quad_cob = self.perfis_modulo_chanfro(lado, dz)
            mod.prisma_yz(quad_mod, ya + MODULO_FOLGA, yb - MODULO_FOLGA, COR_MODULO)
            cob.prisma_yz(quad_cob, ya - COBERTURA_FOLGA, yb + COBERTURA_FOLGA, COR_COBERTURA)
        # the light sensor's clear disk, flush with the lid in its counterbore
        rs = self.rebaixo_sensor
        if rs:
            z_t = TAMPA_Z0 + TAMPA + dz
            cob.caixa(rs[0] + 0.1, rs[1] + 0.1, z_t - SENSOR_REBAIXO_ESP + 0.1,
                      rs[2] - 0.1, rs[3] - 0.1, z_t, COR_COBERTURA)
        return cob, mod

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


def pagina_1(doc, cx: Caixa):
    page = doc.new_page(width=842, height=595)
    _t(page, 30, 32, f"GNSS Bike Computer - caixa arredondada em volta da placa de {PLACA_W:g} x {PLACA_H:g}: "
                     f"{W_C:g} x {H_C:g} x {T_C:g} mm", 11)
    page.insert_text(fitz.Point(30, 46), "Escala 4,2 pt/mm. A caixa arredondada de 2026-10-27, o conceito que o dono aprovou, para "
                     "imprimir em nylon num servico; nada impresso. As premissas e o que nao bate estao na pagina 3.",
                     fontsize=7, fontname="helv", color=(0.35, 0.35, 0.35))
    # ---- front, lid on: the bevel between the plan and the top face's outline
    fv = Vista(page, 40, 90)
    _t(page, 40, 80, "Frente, com a tampa", 8.5)
    fv.poli(cx.fora, (0.1, 0.1, 0.1), (0.78, 0.79, 0.81), 1.0)
    fv.poli(contorno_secao(secao_fora(T_C)), (0.3, 0.3, 0.32), (0.86, 0.87, 0.89), 0.5)
    g = cx._geo_chanfro()
    sm = g["comp"] / 2 + CHANFRO_DESLOC_MOD
    meia = g["h_mod"] + COBERTURA_FOLGA
    for lado, ya, yb in cx.modulos_chanfro:
        for s0, s1, y0, y1, cor, fill in (
                (sm - meia, sm + meia, ya - COBERTURA_FOLGA, yb + COBERTURA_FOLGA, (0.2, 0.4, 0.5), (0.80, 0.88, 0.92)),
                (sm - MODULO_H / 2, sm + MODULO_H / 2, ya + MODULO_FOLGA, yb - MODULO_FOLGA, (0.1, 0.12, 0.3), (0.35, 0.40, 0.55))):
            x0, x1 = s0 * math.sqrt(0.5), s1 * math.sqrt(0.5)
            if lado == "R":
                x0, x1 = W_C - x1, W_C - x0
            fv.rect(x0, y0, x1, y1, cor, fill, 0.5)
    fv.rect(*cx.janela, cor=(0.1, 0.1, 0.1), fill=(0.72, 0.75, 0.72), largura=0.8)
    jx0, jy0, jx1, jy1 = cx.janela
    fv.texto(jx0 + 5, (jy0 + jy1) / 2, f"janela {JANELA_W:g} x {JANELA_H:g}".replace(".", ","), 5.5, (0.25, 0.3, 0.25))
    if cx.rebaixo_membrana:
        fv.rect(*cx.rebaixo_membrana, cor=(0.3, 0.3, 0.3), fill=(0.80, 0.81, 0.83), largura=0.4)
    for x, y in cx.capas:
        fv.rect(*quadrado(x, y, TECLA_CAPA), cor=(0.1, 0.1, 0.1), fill=(0.45, 0.46, 0.48), largura=0.6)
    for (sx, sy), (kx, ky) in zip(cx.teclas, cx.capas):
        fv.rect(*quadrado(sx, sy, 3.5), cor=(0.4, 0.1, 0.1), fill=None, largura=0.4, tracejado="[1.5 1] 0")
        fv.linha(sx, sy, kx, ky, (0.4, 0.1, 0.1), 0.4, "[1.5 1] 0")
    if len(cx.capas) > 1:
        passo = cx.capas[1][0] - cx.capas[0][0]
        fv.texto(cx.capas[0][0] - 6.0, cx.capas[0][1] - 6.5, f"capas sobre as chaves da placa, passo {f2(passo)}; tracejado: a chave", 4.5, (0.4, 0.1, 0.1))
    fv.rect(*cx.faceta, cor=(0.2, 0.2, 0.22), fill=(0.80, 0.81, 0.84), largura=0.6)
    fv.rect(*cx.cobertura_faceta, cor=(0.2, 0.4, 0.5), fill=(0.80, 0.88, 0.92), largura=0.5)
    for b in cx.bolsos_faceta:
        fv.rect(*b, cor=(0.1, 0.12, 0.3), fill=(0.35, 0.40, 0.55), largura=0.5)
    if cx.furo_led:
        fv.rect(*cx.furo_led, cor=(0.1, 0.5, 0.1), fill=(0.6, 0.9, 0.6), largura=0.5)
        fv.texto(cx.furo_led[2] + 0.8, cx.furo_led[3] + 0.3, "LED D601", 4.5, (0.1, 0.4, 0.1))
    if cx.furo_sensor:
        fv.rect(*cx.furo_sensor, cor=(0.1, 0.3, 0.6), fill=(0.7, 0.8, 0.95), largura=0.5)
        fv.texto(cx.furo_sensor[0] - 1.0, cx.furo_sensor[3] + 3.2, "sensor de luz U505", 4.5, (0.1, 0.3, 0.6))
    for x, y in PARAFUSO_TAMPA:                       # under the floor: dashed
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
    _t(page, 340, 80, "Por dentro: concha, placa, celula (tracejada) e display (tracejado)", 8.5)
    xv.poli(cx.fora, (0.1, 0.1, 0.1), (0.93, 0.94, 0.95), 1.0)
    xv.poli(cx.dentro, (0.5, 0.5, 0.5), None, 0.4)
    for x0, y0, x1, y1 in cx.nervuras:
        xv.rect(x0, y0, x1, y1, (0.3, 0.3, 0.3), (0.75, 0.76, 0.78), 0.4)
    for x0, y0, x1, y1 in cx.nervuras_berco:
        xv.rect(x0, y0, x1, y1, (0.3, 0.3, 0.3), (0.75, 0.76, 0.78), 0.4)
    bx0, by0, bx1, by1, _bz0, _bz1 = cx.berco
    xv.rect(bx0, by0, bx1, by1, (0.5, 0.35, 0.1), (0.95, 0.9, 0.75), 0.5, "[2 1] 0")
    xv.texto(bx1 + 1.5, by1 + 0.5, f"berco da antena GNSS externa {ANT_EXT_W:g} x {ANT_EXT_H:g} x {ANT_EXT_ESP:g}, em pe na parede de cima (opcao)", 4.5, (0.5, 0.35, 0.1))
    for x, y in PARAFUSO_TAMPA:
        xv.circulo(x, y, BOSSA_D / 2, (0.2, 0.2, 0.2), (0.8, 0.8, 0.8), 0.5)
        xv.circulo(x, y, BOSSA_FURO / 2, (0.2, 0.2, 0.2), (1, 1, 1), 0.4)
    for f in cx.furos_fundo:
        xv.rect(*f, cor=(0.3, 0.3, 0.3), fill=(1, 1, 1), largura=0.4)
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
    for x, y in cx.furos_sobre_celula:
        xv.circulo(x, y, 1.6, (0.8, 0.1, 0.1), None, 0.7)
        xv.texto(x + 2.2, y + 0.8, "furo da placa sobre a celula: sem parafuso", 4.2, (0.8, 0.1, 0.1))
    xv.cota_h(H_C + 4.0, PLACA_X0, PLACA_X0 + PLACA_W, f"{PLACA_W:g}", acima=False)
    xv.cota_v(W_C + 3.0, PLACA_Y0, PLACA_Y0 + PLACA_H, f"{PLACA_H:g}")
    xv.cota_v(W_C + 9.0, 0, PLACA_Y0, f2(PLACA_Y0))
    xv.texto(-2.0, H_C + 12.0, "cinza: frente; tracejado vermelho: verso; verde: bossa e pilares que seguram a placa", 5.0, (0.3, 0.3, 0.3))
    # ---- section A-A (along the length, seen from the right): page x = z, page y = case y
    sv = Vista(page, 660, 120)
    _t(page, 640, 80, "Corte A-A pelo comprimento", 8.5)
    page.insert_text(fitz.Point(640, 92), "vertical: y da caixa; horizontal: z, do fundo para a tampa",
                     fontsize=6, fontname="helv", color=(0.35, 0.35, 0.35))

    def zr(z0, y0, z1, y1, cor, fill, largura=0.5, tracejado=None):
        sv.rect(z0, y0, z1, y1, cor, fill, largura, tracejado)
    # the shell, a tray up to the parting plane, and the lid, a deep cap over
    # it, at the case's middle: their ends from the sections, without rounds
    zp = Z_PARTICAO
    fora_t, dentro_t = secao_fora(T_C)["ye"], cx.secao_dentro(TAMPA_Z0)["ye"]
    d_p, d_c = cx.secao_dentro(zp)["ye"], cx.secao_dentro(Z_CINTURA)["ye"]
    sv.poli([(0, 0), (zp, 0), (zp, PAREDE), (FUNDO, PAREDE), (FUNDO, H_C - PAREDE), (zp, H_C - PAREDE),
             (zp, H_C), (0, H_C)], (0.1, 0.1, 0.1), (0.75, 0.76, 0.78), 0.5)
    sv.poli([(zp, 0), (Z_CINTURA, 0), (T_C, fora_t), (T_C, H_C - fora_t), (Z_CINTURA, H_C), (zp, H_C),
             (zp, H_C - d_p), (Z_CINTURA, H_C - d_c), (TAMPA_Z0, H_C - dentro_t), (TAMPA_Z0, dentro_t),
             (Z_CINTURA, d_c), (zp, d_p)], (0.1, 0.1, 0.1), (0.80, 0.81, 0.83), 0.5)
    ux0, ux1, uz0, uz1 = cx.usb
    zr(uz0, H_C - dentro_t - 0.5, uz1, H_C + 0.5, (0.1, 0.1, 0.1), (1, 1, 1), 0.3)     # the opening
    i = TAMPAO_INTERF
    zr(uz0 - i, cx.boca_usb + TAMPAO_LIVRE, uz1 + i, H_C - secao_fora(uz0)["ye"], (0.2, 0.2, 0.2),
       (0.45, 0.46, 0.48), 0.4)                                                          # the plug
    sv.texto(uz1 + 2.5, H_C + 1.3, "tampao de TPU do USB-C, rente", 4.5, (0.2, 0.2, 0.2))
    zr(TAMPA_Z0, cx.janela[1], T_C, cx.janela[3], (0.1, 0.1, 0.1), (1, 1, 1), 0.3)     # window
    zr(DISPLAY_Z1, cx.display[1], TAMPA_Z0, cx.display[3], (0.5, 0.5, 0.5), (0.9, 0.9, 0.7), 0.2)   # tape
    topo = T_C + FACETA_SOBE
    z_bolso = topo - COBERTURA_ESP - MODULO_BOLSO
    zr(T_C, cx.faceta[1], topo, cx.faceta[3], (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    zr(z_bolso - FACETA_FUNDO, cx.cobertura_faceta[1], TAMPA_Z0, cx.cobertura_faceta[3], (0.1, 0.1, 0.1),
       (0.80, 0.81, 0.83))
    for b in cx.bolsos_faceta:
        zr(z_bolso, b[1], topo - COBERTURA_ESP, b[3], (0.1, 0.12, 0.3), (0.35, 0.40, 0.55), 0.4)
    zr(topo - COBERTURA_ESP, cx.cobertura_faceta[1], topo, cx.cobertura_faceta[3],
       (0.2, 0.4, 0.5), (0.80, 0.88, 0.92), 0.4)
    for x0, y0, x1, y1, prof in cx.almofadas:
        zr(TAMPA_Z0 - prof, y0, TAMPA_Z0, y1, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83), 0.3)
    _bx0, by0, _bx1, by1, bz0, _bz1 = cx.berco
    zr(bz0, by0 + ANT_EXT_FOLGA, bz0 + ANT_EXT_H, by1 - ANT_EXT_FOLGA, (0.5, 0.35, 0.1), (0.95, 0.9, 0.75), 0.4)
    cx0, cy0, cx1, cy1 = cx.celula
    zr(CELULA_Z0, cy0, CELULA_Z1, cy1, (0.85, 0.5, 0.1), (1.0, 0.93, 0.8))
    zr(PLACA_Z0, PLACA_Y0, PLACA_Z1, PLACA_Y0 + PLACA_H, (0.1, 0.45, 0.15), (0.55, 0.75, 0.55))
    dx0, dy0, dx1, dy1 = cx.display
    zr(DISPLAY_Z0, dy0, DISPLAY_Z1, dy1, (0.2, 0.3, 0.6), (0.75, 0.8, 0.95))
    for ref, p in cx.pecas.items():
        y0, y1 = PLACA_Y0 + p["caixa"][1], PLACA_Y0 + p["caixa"][3]
        if p["atras"]:
            zr(PLACA_Z0 - p["altura"], y0, PLACA_Z0, y1, (0.6, 0.2, 0.2), (0.95, 0.8, 0.8), 0.3)
        else:
            zr(PLACA_Z1, y0, PLACA_Z1 + p["altura"], y1, (0.25, 0.25, 0.3), (0.62, 0.64, 0.68), 0.3)
    for x, y in cx.capas:
        zr(cx.topo_tecla, y - BARRA_LARG / 2, cx.topo_tecla + BARRA_ESP, y + BARRA_LARG / 2, (0.1, 0.1, 0.1), (0.45, 0.46, 0.48), 0.3)
        zr(cx.topo_tecla, y - TECLA_CAPA / 2, T_C - MEMBRANA_REBAIXO, y + TECLA_CAPA / 2, (0.1, 0.1, 0.1), (0.45, 0.46, 0.48), 0.3)
    if cx.rebaixo_membrana:
        zr(T_C - MEMBRANA_REBAIXO, cx.rebaixo_membrana[1], T_C - MEMBRANA_REBAIXO + MEMBRANA_ESP, cx.rebaixo_membrana[3],
           (0.3, 0.3, 0.3), (0.60, 0.62, 0.64), 0.3)
    sv.cota_v(T_C + FACETA_SOBE + 6.0, 0, H_C, f"{H_C:g}")
    sv.cota_h(-4.0, 0, T_C, f"{T_C:g}")
    sv.texto(T_C + 2.0, dy0 + 3, "display", 5.0, (0.2, 0.3, 0.6))
    sv.texto(T_C + 2.0, cy1 - 1, "celula", 5.0, (0.7, 0.4, 0.05))
    sv.texto(T_C + 2.0, PLACA_Y0 + PLACA_H, "placa", 5.0, (0.1, 0.45, 0.15))
    # the notes up the page's right margin (under the section they fell off
    # the page)
    sv.texto(31.0, H_C, (f"z: fundo {FUNDO:g}; celula {f2(CELULA_Z0)}-{f2(CELULA_Z1)}; placa {f2(PLACA_Z0)}-{f2(PLACA_Z1)}; "
                         f"display {f2(DISPLAY_Z0)}-{f2(DISPLAY_Z1)} colado sob a tampa; tampa {f2(TAMPA_Z0)}-{T_C:g}; "
                         f"faceta ate {f2d(T_C + FACETA_SOBE)}; particao em {f2d(Z_PARTICAO)}"),
             5.0, (0.3, 0.3, 0.3), rot=90)
    sv.texto(33.0, H_C, "no meio da largura, sem os raios; a abertura do USB-C (x 16 a 29) desenhada junto", 5.0,
             (0.3, 0.3, 0.3), rot=90)


def pagina_2(doc, cx: Caixa):
    page = doc.new_page(width=842, height=595)
    _t(page, 30, 32, "Corte B-B pela largura (pelos chanfros e pelo display), a tecla e o bolso de um modulo", 11)
    # ---- B-B: page x = case x, page y = z (up)
    bv = Vista(page, 60, 330, s=8.0)
    _t(page, 60, 80, "Corte B-B, na altura do display (escala 8 pt/mm)", 8.5)

    def xz(x0, z0, x1, z1, cor, fill, largura=0.5, tracejado=None):
        bv.rect(x0, -z1, x1, -z0, cor, fill, largura, tracejado)
    # the shell, a tray up to the parting plane; the lid, a deep cap with the
    # bevel's inside CHANFRO_ESP from the slope and upright by the glass;
    # each pocket with its module and its cover (without the rounds)
    zp, zc = Z_PARTICAO, Z_CINTURA
    bv.poli([(0, 0), (W_C, 0), (W_C, -zp), (W_C - PAREDE, -zp), (W_C - PAREDE, -FUNDO), (PAREDE, -FUNDO),
             (PAREDE, -zp), (0, -zp)], (0.1, 0.1, 0.1), (0.75, 0.76, 0.78), 0.6)
    zs = (zp, zc, cx.z_vertical(), TAMPA_Z0)
    dentro_l = [(cx.secao_dentro(z)["xl"], z) for z in zs]
    lado_l = [(0.0, zp), (0.0, zc), (CHANFRO, T_C)]
    tampa = lado_l + [(W_C - x, z) for x, z in reversed(lado_l)] + \
        [(W_C - x, z) for x, z in dentro_l] + list(reversed(dentro_l))
    bv.poli([(x, -z) for x, z in tampa], (0.1, 0.1, 0.1), (0.80, 0.81, 0.83), 0.6)
    xz(cx.janela[0], TAMPA_Z0, cx.janela[2], T_C, (0.1, 0.1, 0.1), (1, 1, 1), 0.3)
    xz(cx.display[0], DISPLAY_Z1, cx.display[2], TAMPA_Z0, (0.5, 0.5, 0.5), (0.9, 0.9, 0.7), 0.2)   # tape
    g = cx._geo_chanfro()
    P, c, h, k = g["P"], COBERTURA_ESP, g["h_mod"], CHANFRO_DESLOC_MOD
    for lado in ("L", "R"):
        bolso = cx._espelhar(lado, [P(k - h, c), P(k + h, c), P(k + h, c + MODULO_BOLSO), P(k - h, c + MODULO_BOLSO)])
        bv.poli([(x, -z) for x, z in bolso], (0.1, 0.1, 0.1), (1, 1, 1), 0.4)
        quad_mod, quad_cob = cx.perfis_modulo_chanfro(lado)
        bv.poli([(x, -z) for x, z in quad_mod], (0.1, 0.12, 0.3), (0.35, 0.40, 0.55), 0.5)
        bv.poli([(x, -z) for x, z in quad_cob], (0.2, 0.4, 0.5), (0.80, 0.88, 0.92), 0.5)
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
    bv.texto(W_C / 2 - 14, -T_C - 5.5, f"chanfro de 45 graus e {f2(CHANFRO)} (face de {f2(g['comp'])}), dois modulos por lado em bolso, "
             f"cada um sob uma cobertura transparente de {f2(COBERTURA_ESP)} num rebaixo; face interna a "
             f"{f2(cx.display[0] - g['C'][0])} do vidro", 5.0, (0.3, 0.3, 0.3))
    bv.texto(cx0 + 1, -CELULA_Z0 - 1, "celula", 5.0, (0.7, 0.4, 0.05))
    bv.texto(dx0 + 1, -DISPLAY_Z1 - 0.5, "display colado sob a tampa, em volta da janela", 5.0, (0.2, 0.3, 0.6))
    # ---- key detail: page x = case x, page y = z
    kv = Vista(page, 560, 330, s=11.0)
    _t(page, 560, 80, "Tecla da direita: barra da chave ate a capa (escala 11 pt/mm)", 8.5)
    sx = cx.teclas[-1][0] if cx.teclas else 0.0
    kx = cx.capas[-1][0] if cx.capas else sx
    xk = min(sx, kx) - 5.0
    fim = max(sx, kx) + 5.0

    def kz(x0, z0, x1, z1, cor, fill, largura=0.5):
        kv.rect(x0 - xk, -z1, x1 - xk, -z0, cor, fill, largura)
    kz(xk, PLACA_Z0, fim, PLACA_Z1, (0.1, 0.45, 0.15), (0.55, 0.75, 0.55))
    kz(sx - 1.95, PLACA_Z1, sx + 1.95, PLACA_Z1 + TECLA_ALT - 0.5, (0.25, 0.25, 0.3), (0.62, 0.64, 0.68))
    kz(sx - 0.9, PLACA_Z1 + TECLA_ALT - 0.5, sx + 0.9, PLACA_Z1 + TECLA_ALT, (0.25, 0.25, 0.3), (0.62, 0.64, 0.68))
    # the plate and, under the membrane past the glass, its pad
    z_placa = TAMPA_Z0 - MEMBRANA_REBAIXO
    kz(xk, z_placa, kx - TECLA_FURO / 2, T_C - MEMBRANA_REBAIXO, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    kz(kx + TECLA_FURO / 2, z_placa, fim, T_C - MEMBRANA_REBAIXO, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    kz(min(sx, kx) - BARRA_LARG / 2, cx.topo_tecla, max(sx, kx) + BARRA_LARG / 2, cx.topo_tecla + BARRA_ESP,
       (0.1, 0.1, 0.1), (0.45, 0.46, 0.48))
    kz(kx - TECLA_CAPA / 2, cx.topo_tecla, kx + TECLA_CAPA / 2, T_C - MEMBRANA_REBAIXO, (0.1, 0.1, 0.1), (0.45, 0.46, 0.48))
    kz(xk, T_C - MEMBRANA_REBAIXO, fim, T_C - MEMBRANA_REBAIXO + MEMBRANA_ESP, (0.3, 0.3, 0.3), (0.60, 0.62, 0.64))
    kv.texto(0.2, -PLACA_Z1 - 0.3, "placa", 4.5, (0.1, 0.45, 0.15))
    kv.texto(0.2, -TAMPA_Z0 - 0.3, "tampa", 4.5, (0.1, 0.1, 0.1))
    kv.texto(sx - xk - 4.0, -PLACA_Z1 - TECLA_ALT + 0.7, "TS-1088R na placa", 4.5, (0.25, 0.25, 0.3))
    kv.texto(0.2, -cx.topo_tecla - 0.9, f"barra {f2(BARRA_LARG)} x {f2(BARRA_ESP)} sob a tampa, da chave a capa", 4.5, (0.1, 0.1, 0.1))
    kv.texto(0.2, -(T_C - MEMBRANA_REBAIXO + MEMBRANA_ESP) - 0.4, "membrana TPU 0,3 no rebaixo de 0,4", 4.5, (0.3, 0.3, 0.3))
    kv.cota_h(-PLACA_Z0 + 1.2, sx - xk, kx - xk, f"{f2(abs(kx - sx))}", acima=False)
    kv.cota_h(-T_C - 0.8, kx - TECLA_FURO / 2 - xk, kx + TECLA_FURO / 2 - xk, f"furo {f2(TECLA_FURO)}")
    # ---- module pocket detail (facet), page x = case x, page y = z
    # page y = 640 - 10 z: the pocket (z 15,5 to 18,5) lands at y 455-485,
    # under its title
    mv = Vista(page, 560, 640, s=10.0)
    _t(page, 560, 430, "Bolso de um modulo na faceta (escala 10 pt/mm)", 8.5)
    b = cx.bolsos_faceta[0]
    xm = b[0] - 2.0
    topo = T_C + FACETA_SOBE
    z_bolso = topo - COBERTURA_ESP - MODULO_BOLSO

    def mz(x0, z0, x1, z1, cor, fill, largura=0.5):
        mv.rect(x0 - xm, -z1, x1 - xm, -z0, cor, fill, largura)
    mz(b[0] - 2.0, z_bolso - FACETA_FUNDO, b[2] + 2.0, z_bolso, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    mz(b[0] - 2.0, z_bolso, b[0], topo - COBERTURA_ESP, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    mz(b[2], z_bolso, b[2] + 2.0, topo - COBERTURA_ESP, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    mv.linha(b[0] - 2.5 - xm, -T_C, b[0] - 2.0 - xm, -T_C, (0.3, 0.3, 0.3), 0.4)
    z_mod = topo - COBERTURA_ESP - MODULO_BOLSO + MODULO_FITA
    mz(b[0] + MODULO_FOLGA, z_mod, b[2] - MODULO_FOLGA, z_mod + MODULO_ESP,
       (0.1, 0.12, 0.3), (0.35, 0.40, 0.55))
    mz(b[0] - 1.0, topo - COBERTURA_ESP, b[2] + 1.0, topo, (0.2, 0.4, 0.5), (0.80, 0.88, 0.92))
    mv.texto(0.2, -(z_bolso - FACETA_FUNDO) + 1.2, f"a faceta, um plato da tampa {f2(FACETA_SOBE)} acima da face, e o "
             f"fundo do bolso ({f2(FACETA_FUNDO)}) sob a placa; fendas de solda de {f2(FIO_SOLDA[0])} x "
             f"{f2(FIO_SOLDA[1])}", 4.5, (0.1, 0.1, 0.1))
    mv.texto(2.6, -(z_mod + MODULO_ESP) - 0.6, f"modulo 23 x 8 x {f2(MODULO_ESP)} (+-{f2(MODULO_TOL)}) em fita de {f2(MODULO_FITA)}", 4.5, (0.1, 0.12, 0.3))
    mv.texto(2.6, -topo - 0.4, f"cobertura transparente {f2(COBERTURA_ESP)} (resina clara ou PET), colada no degrau", 4.5, (0.2, 0.4, 0.5))
    mv.cota_h(-(z_bolso - FACETA_FUNDO) + 2.6, b[0] - xm, b[2] - xm, f"bolso {f2(b[2] - b[0])}", acima=False)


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
    out.append("O conceito de 2026-09-20 (docs/13, docs/img/placa-nova-caixa.svg) tinha a faceta solar entre o display e os botoes; "
               "aqui ela fica abaixo das teclas, porque a placa poe as teclas logo abaixo do display. O encaixe Garmin no fundo, "
               "decidido pelo dono em 2026-10-27, ainda nao esta desenhado: espera as medidas de um suporte real.")
    return out


def pagina_3(doc, cx: Caixa):
    page = doc.new_page(width=842, height=595)
    _t(page, 30, 32, "Premissas, o que nao bate, e as pecas", 11)
    y = 54
    g = cx._geo_chanfro()
    j302 = cx.pecas.get("J302")
    rabicho = (f2(math.hypot((cx.berco[0] + cx.berco[2]) / 2 - (PLACA_X0 + j302["x"]), cx.berco[3] - (PLACA_Y0 + j302["y"])))
               if j302 else "-")
    itens = [
        f"Caixa {W_C:g} x {H_C:g} x {f2d(T_C)} mm, a faceta ate {f2d(T_C + FACETA_SOBE)} (a caixa arredondada de 2026-10-27, o conceito que o dono aprovou; ate entao 18,2, com a faceta ate 21,65): a altura sai da pilha, com a fita de {FITA_CELULA:g} na celula e a tampa como um labio de {TAMPA:g} sobre a borda do vidro. Cantos de raio {R_C:g} na planta, paredes de {PAREDE:g} ({PAREDE_PONTA:g} nas pontas da tampa), fundo de {FUNDO:g}. Um chanfro so em volta do topo, regrado de um pe nivelado em z {f2d(Z_CINTURA)} ate a face: {f2(CHANFRO)} mm a 45 graus nas laterais dos modulos, {f2(CHANFRO_FACETA)} ao lado da faceta, {f2(CHANFRO_PONTA)} nas duas pontas (a de cima quase reta desde 2026-10-27, por escolha do dono, para caber o berco da antena externa); raios de {f2(R_ARESTA)} na aresta de cima, {f2(R_PE_CHANFRO)} no pe do chanfro e {f2(R_FUNDO)} no fundo.",
        f"A concha e uma bandeja ate o plano de particao em z {f2d(Z_PARTICAO)}, {f2(PARTICAO_SOB)} abaixo do pe do chanfro, com um sulco de {f2(SULCO[0])} marcando a junta; a tampa e uma capa funda que desce ate ele. Nas laterais dos modulos a face de dentro da tampa corre a {f2(CHANFRO_ESP)} da rampa e fica em pe a {f2(FOLGA_VIDRO_CHANFRO)} do vidro; dois modulos solares por lado, cada um num bolso de {f2(MODULO_BOLSO)} sob uma cobertura de {f2(COBERTURA_ESP)} num rebaixo {f2(COBERTURA_FOLGA)} maior que o bolso, {f2(CHANFRO_DESLOC_MOD)} mm acima do meio da rampa de {f2(g['comp'])}; a faceta e um plato da propria tampa, {f2(FACETA_SOBE)} acima da face, com dois modulos sob uma cobertura e o fundo dos bolsos ({f2(FACETA_FUNDO)}) pendurado sob a placa; fendas de solda de {f2(FIO_SOLDA[0])} x {f2(FIO_SOLDA[1])} na faceta e de {f2(FIO_CHANFRO_Y)} x {f2(FIO_CHANFRO_S)} nas duas pontas de cada bolso do chanfro, para dentro.",
        f"Placa {PLACA_W:g} x {PLACA_H:g} x {PLACA_ESP:g}, gnssbike.kicad_pcb de hoje: x {PLACA_X0:g} a {PLACA_X0 + PLACA_W:g} e a {FOLGA_PLACA:g} mm da parede da concha na ponta do USB-C (y {f2(PLACA_Y0)} a {f2(PLACA_Y0 + PLACA_H)}), para o USB-C chegar a abertura ({cx.usb[1] - cx.usb[0]:g} x {f2(cx.usb[3] - cx.usb[2])}, na parede da tampa).",
        f"Pilha: celula LiPo 705050 do AliExpress ({CELULA_ESP:g} x 50 x 50, 2500 mAh, ate {CELULA_ESP_MAX:g}; {CELULA_W:g} x {CELULA_H:g} com o PCM dobrado na ponta) colada no fundo com fita acrilica de {FITA_CELULA:g}, entre tres nervuras de 2 x 5 mm, com a ponta do PCM e do cabo livre, para o J102; {f2(CELULA_TETO)} mm sobre a celula mais grossa ate a placa (as pecas do verso ate {CELULA_VAO:g} e a folga para ela inchar); a placa em {f2(PLACA_Z0)}-{f2(PLACA_Z1)}, apoiada em {len(cx.bossas_placa)} bossa(s) M2 e {len(cx.pilares)} pilares de o{PILAR_D:g}; {DISPLAY_VAO:g} mm de pecas da frente; o display ({DISPLAY_W:g} x {DISPLAY_H:g} x {DISPLAY_ESP:g}) colado por baixo da tampa, em volta da janela, com fita de {FITA_DISPLAY:g}: o vidro fica {f2(T_C - DISPLAY_Z1)} mm abaixo da face. Onde um rebaixo da face deixaria menos que o labio, uma almofada desce sob a placa; sobre a ponta do vidro o piso da membrana fica com {f2(TAMPA - MEMBRANA_REBAIXO)} (decisao do dono, a conferir no servico).",
        f"Teclas: as tres capas ficam exatamente sobre as tres chaves da placa (x {', '.join(f'{x - PLACA_X0:g}' for x, _y in cx.teclas)} da placa: passo {f2(cx.teclas[1][0] - cx.teclas[0][0]) if len(cx.teclas) > 1 else '-'}); capa quadrada de {TECLA_CAPA:g} num furo de {TECLA_FURO:g}, com aba de {BARRA_LARG:g} x {BARRA_ESP:g} por baixo da tampa, do embolo do TS-1088R ({TECLA_ALT:g} mm) ate {TECLA_FOLGA:g} abaixo da membrana; a haste quadrada nao gira. Membrana de TPU de {MEMBRANA_ESP:g} colada no rebaixo de {MEMBRANA_REBAIXO:g} sobre as tres (chuva); curso {TECLA_CURSO:g}. Os LEDs ficam na fileira das teclas, sob a membrana (TPU translucido).",
        f"Tampa presa por 4 parafusos M2 x 8 a {PARAFUSO_TAMPA[0][0]:g} mm das bordas, que entram por baixo, pelos cantos do fundo (cabeca embutida em rebaixo de {f2(REBAIXO_M2[0])} x {f2(REBAIXO_M2[1])}), em bossas de o{BOSSA_D:g} que descem da tampa, com furo cego de o{BOSSA_FURO:g} e {f2(FURO_CEGO_TAMPA)} de fundo (auto-atarraxante): o topo da tampa fica sem furo; a vedacao da linha de particao (cordao de silicone ou junta cortada) nao esta desenhada. No fundo: {len(cx.furos_fundo)} furos (som do buzzer, respiro do barometro).",
        f"USB-C: abertura de {f2(cx.usb[1] - cx.usb[0])} x {f2(cx.usb[3] - cx.usb[2])} com cantos de {f2(R_ABERTURA)} na parede da tampa, do tamanho da capa de um cabo ({f2(USB_CAPA[0])} x {f2(USB_CAPA[1])} no maximo), para o plugue entrar ate o fim; fechada por um tampao de TPU rente a face inclinada da ponta, com {TAMPAO_INTERF:g} mm de interferencia por lado e o corpo ate {f2(TAMPAO_LIVRE)} da boca do receptaculo; uma covinha de raio {f2(COVINHA)} sob ele deixa a unha entrar (ate 2026-10-27 o tampao tinha aba por fora e puxador).",
        f"Antena GNSS externa (opcao): berco de {ANT_EXT_W + 2 * ANT_EXT_FOLGA:g} x {ANT_EXT_ESP + 2 * ANT_EXT_FOLGA:g} entre duas nervuras, {f2(BERCO_DESLOC)} mm afastado da parede de cima (que se inclina para dentro acima do pe do chanfro), com um labio baixo em cada face, para uma patch de {ANT_EXT_W:g} x {ANT_EXT_H:g} x {ANT_EXT_ESP:g} em pe; o rabicho U.FL vai ao J302 da placa, a {rabicho} mm. Com a externa ligada, o jumper JP301 tira a antena de chip do circuito.",
        "Nao desenhados: o encaixe Garmin no fundo (passo 4, das medidas de um suporte real), a junta da linha de particao, textos e logotipo. O chicote dos seis modulos ate o J103 esta no caixa_cad.py (regra CC15).",
        "A caixa vai ser impressa em nylon num servico (MJF ou SLS, falta escolher qual); as folgas aqui ainda sao as de FDM (0,1 por lado) ate a tolerancia do servico entrar no lugar delas. Nada impresso.",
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
        "caixa-concha e caixa-tampa (.stl e .step: nylon PA12 em MJF ou SLS, como ficam na caixa); caixa-tecla-1/2/3 (resina ou PETG, aba na mesa); caixa-tampao-usb (TPU 95A, face de dentro na mesa); "
        "caixa-membrana-teclas.dxf: o contorno para cortar filme de TPU ou PU de 0,2 a 0,3 mm, natural (impressa com 0,3 mm, em uma ou duas camadas, a TPU fica com poros e nao veda), colado com cordao continuo em volta do rebaixo; caixa-cobertura-faceta.dxf, caixa-cobertura-chanfro.dxf (4x) e caixa-disco-sensor.dxf: "
        "PC ou PET de 0,5 cortado a laser no contorno (resina transparente amarela e espalha a luz), colado com silicone de cura neutra.",
        f"Ferragens: 4 parafusos M2 x 8 (tampa, por baixo), {len(cx.bossas_placa)} M2 x 6 (placa), fita acrilica de {FITA_CELULA:g} para a celula e de 0,15 (classe 3M 9080A) para os modulos, fita de 0,2 para o display, silicone neutro para as coberturas e a particao.",
        "Os STL e STEP saem do caixa_cad.py, como solidos fechados, junto com as tres vistas; ele so os grava se a montagem inteira passar nas regras dele.",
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
