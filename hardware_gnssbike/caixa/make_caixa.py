#!/usr/bin/env python3
"""The case, drawn around today's board: 2D (a PDF), 3D (PNG views) and STL.

Until 2026-09-26 the only case was the concept of docs/13 (a drawing of
tools/docs/case_drawing.py, retired the same day), drawn around the OLD
55 mm board. This file is a case PROPOSAL around the real one,
cad/gnssbike.kicad_pcb, 34 x 95 mm, read with
every footprint's courtyard, height and face, plus the GLB the 3D renderer
uses. What the owner asked for on 2026-09-26, in his words: the inside of
the case, room to glue the cell, keys that match the push buttons, the cuts
to fit or glue the solar modules, something transparent over the modules
for the rain, a door over the USB-C, a cradle for an external GNSS antenna,
and a dry run of the whole case (dry_run_caixa.py measures this file).

What is decided HERE, and is a proposal until the owner says otherwise
(page 3 of the PDF repeats it):
  - outer size 62 x 106 (the concept's 62 x 104 plus 2 mm of length for
    the external antenna's cradle) by 17 mm thick (the concept's 19 had
    air over the display; 16 was tried and the USB-C and the SWD header
    hit the lid); corner radius 7; walls 2, floor and lid 1,5; a 45-degree
    bevel of 7,5 mm along the long edges, on the lid, carrying two solar
    modules a side, like the concept - 7,5 and not the concept's 6,2
    because a 6,2 bevel has 8,8 mm of sloped face and the module is 8 mm
    across it: with the cover and a wall at each end it needs 10,4;
  - the board centred in the width and 0,5 mm off the bottom wall, so that
    the USB-C reaches the wall's opening; the cell (36 x 60 x 7) glued on
    the floor inside four ribs, 0,5 mm under the parts of the board's back;
    the board on the M2 screw bosses of its two holes and on four posts;
    the display glued under the lid round the window with 0,2 mm tape, its
    glass 1,5 mm below the lid's face (a raised bezel is the alternative,
    not drawn), 3,0 mm over the board (the receiver is 2,7);
  - three square key caps through the lid, straight over the board's three
    switches, which the owner moved to the case's pitch (13,4 mm, spread
    across the display's width); each cap has a flange under the lid that
    keeps it in; under a 0,3 mm TPU membrane glued in a 0,4 mm recess;
  - a raised facet below the keys with two module pockets and one clear
    cover on a step; on each bevel two pockets under one clear strip laid
    in a full-face recess (the slope has no room for a step across it);
    wire holes to the inside; a light-pipe hole for the LED and a window
    for the light sensor over the parts;
  - four M2 screws at the corners hold the lid; a notch in the bottom wall
    and lid for the USB-C, with a hinged door outside; sound holes under
    the buzzer and a vent under the barometer, in the floor; a slot with
    two ribs against the top wall for an external patch antenna (option).

Run:  python hardware_gnssbike/caixa/make_caixa.py (after the board's chain:
      it reads cad/gnssbike.kicad_pcb and the GLB that dry_run_pcb.py exports)
Out:  here, gnssbike-caixa.pdf (3 pages) and the STL files caixa-concha.stl,
      caixa-tampa.stl, caixa-tecla-1/2/3.stl, caixa-membrana-teclas.stl,
      caixa-cobertura-faceta.stl, caixa-cobertura-chanfro.stl,
      caixa-porta-usb.stl (triangle soups of overlapping boxes, for a slicer,
      not a CAD solid); in docs/img/hardware/, gnssbike-3d-caixa-aberta.png,
      gnssbike-3d-caixa-frente.png and gnssbike-3d-caixa-explodida.png.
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
W_C, H_C, R_C = 68.0, 106.0, 7.0
# 17, not the concept's 19: the board's top face sits 2,6 mm (the display
# shadow's ceiling) under the display, which is glued under the lid, so
# what is left under the lid for the parts outside the display is the
# same 2,6 plus the tape plus the glass: 3,6 mm. The USB-C is 3,26, the
# SWD header without its shroud 2,5. At 16 both hit the lid.
# 18,2 and not 17,0 since 2026-10-18: the JDI is 2,2 mm thick (spec Rev.02
# p. 34), not the 1,0 this drawing had (display-a3 of the schematic review),
# and the stack keeps the cell 0,3 above the floor
T_C = 18.2
PAREDE, FUNDO, TAMPA = 2.0, 1.5, 1.5
# 45-degree bevel along the long edges: its horizontal run, equal to its
# rise. 7,5 and not the concept's 6,2 (the case's dry run, 2026-09-26):
# the sloped face is CHANFRO * sqrt(2) long and has to hold the module
# ACROSS it (MODULO_H + 2 * MODULO_FOLGA_L = 8,6) with a wall of at least
# 1 mm at each end for the cover to land on: 10,6 mm, so CHANFRO >= 7,5.
# At 6,2 the face was 8,77 and the cover step reached past both ends.
# 9,5 and not 7,5 since 2026-10-26: the pocket is 2,95 deep (cover recess
# and pocket) square to the slope, and the bevel's foot is a level cut, so
# the pocket's lower end has to start 3,66 up the slope for 0,5 mm of solid
# under its deep corner; with the module's 8,6 and the 1,0 of cover glued
# above it (CX10), the slope takes 13,26, CHANFRO * sqrt(2): 9,38, and 9,5
# leaves the rounding of CHANFRO_DESLOC_MOD room.
CHANFRO = 9.5
CHANFRO_Y = (16.0, 76.0)                          # where the bevel runs
# Since 2026-10-27 each end of a bevel is closed by a cap of the lid,
# CANTO_TAMPA thick, from the bevel's inner face up to the plate. Until
# then a triangle about 6 x 6 mm (from the slope up to the plate, from the
# shell's wall to x 8) stood open into the case at each of the four ends.
# The shell's high corner wall stops FOLGA_CANTO short of the cap, so the
# lid comes down past it however the print errs: one more joint of the
# parting line, which its seal closes. The lid's rim now runs along the
# long sides too, wherever there is no bevel.
CANTO_TAMPA, FOLGA_CANTO = 1.6, 0.2
PAREDE_BAIXA = (CHANFRO_Y[0] - CANTO_TAMPA - FOLGA_CANTO, CHANFRO_Y[1] + CANTO_TAMPA + FOLGA_CANTO)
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
CELULA_W, CELULA_H, CELULA_ESP, CELULA_VAO = 50.0, 54.0, 7.0, 1.2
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
TAMPA_Z0 = T_C - TAMPA
DISPLAY_Z1 = TAMPA_Z0 - FITA_DISPLAY              # glass glued under the lid, round the window
DISPLAY_Z0 = DISPLAY_Z1 - DISPLAY_ESP
PLACA_Z1 = DISPLAY_Z0 - DISPLAY_VAO               # board top face
PLACA_Z0 = PLACA_Z1 - PLACA_ESP
CELULA_Z1 = PLACA_Z0 - CELULA_VAO - 0.5
CELULA_Z0 = CELULA_Z1 - CELULA_ESP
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
# the facet's pocket floor (the lid is TAMPA thick; the facet stands
# FACETA_ALT above it, and the pockets are cut from the top down to this)
FACETA_FUNDO = 0.5
# The USB-C opening and its plug. Until 2026-10-26 a hinged door covered a
# 10 x 4,16 notch; the case measured as solids found the door's hinge lugs
# floating over the shell's wall (they would print in the air), and the
# notch kept any cable's overmold (USB-IF: up to 12,35 x 6,5) on the wall,
# 2,04 mm short of the receptacle's face: the plug went in 4,6 of its 6,65.
# Now the opening is the overmold's size, through the wall, and a TPU plug
# with a flange and a pull tab closes it (part 4 of the case review).
USB_CAPA = (12.35, 6.5)                           # the overmold, w x h
USB_ABERTURA = (13.0, 7.0)                        # the opening for it
USB_ALT = 3.26                                    # the receptacle's height on the board
TAMPAO_CORPO = 1.6                                # into the 2,0 wall: 0,44 off the receptacle
TAMPAO_ABA, TAMPAO_ABA_ESP = 1.0, 1.0             # flange round the opening, outside
# a side, TPU pressed into the opening: 0,25 since 2026-10-26, so that a
# plug printed 0,1 thin in an opening printed 0,1 wide still presses
TAMPAO_INTERF = 0.25
TAMPAO_PUXADOR = (5.0, 3.0)                       # the pull tab below the flange
# the cradle for an external GNSS patch antenna, an option the owner wants
# to keep: 12 x 12 x 4 mm, standing against the top wall's inner face,
# between two ribs, its U.FL pigtail to J302 on the board
ANT_EXT_W, ANT_EXT_H, ANT_EXT_ESP, ANT_EXT_FOLGA = 12.0, 12.0, 4.0, 0.3
MEMBRANA_ESP = 0.3
MEMBRANA_REBAIXO = 0.4
# Facet below the keys: a part of its own since 2026-10-26, glued on the
# lid's flat top, with the two module pockets, their floor and the cover's
# recess, as tall as the three. Built into the lid it stood 1,95 over the
# top, and the lid had no flat face to print on: upside down 2.255 mm2 of
# the visible top hung over the bed, standing up 3.156 mm2 of the inside,
# the display's tape ring among them. It also buried the two corner screws
# at the USB-C end, whose holes it had none of.
FACETA_ALT = FACETA_FUNDO + MODULO_BOLSO + COBERTURA_ESP
FACETA_PAREDE = 1.0                               # round the cover's recess
# two locating pins, pieces of 1,75 mm filament, each between a blind hole
# in the lid's top and one in the facet's floor (a pin printed under the
# facet would print in the air); the holes 0,3 over the filament, which a
# hole printed 0,1 tight still takes. Blind in the lid since 2026-10-27:
# the 2,05 hole is wider than the 2,0 band it sits in, and through the
# plate it let the outside air in past the facet's edge (caixa_cad CC16)
FACETA_PINO, FACETA_PINO_CEGO, PINO_CEGO_TAMPA = 1.75, 1.0, 1.0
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
# takes the clamping) and never onto the boss.
PARAFUSO_TAMPA = ((5.5, 5.5), (W_C - 5.5, 5.5), (5.5, H_C - 5.5), (W_C - 5.5, H_C - 5.5))
FURO_M2 = 2.4                                     # an M2's clearance hole: prints near 2,2
REBAIXO_M2 = (5.0, 1.8)                           # counterbore for its pan head (4,0 x 1,6), a driver's room
PE_BOSSA, VAO_BOSSA, FURO_CEGO_TAMPA, PE_BOSSA_R = 1.0, 0.3, 9.0, 3.5
# the print's layer (13-montagem-da-caixa: 0,2 mm). The shell prints floor
# down, so the counterbore's ceiling is drawn as two bridging layers: first
# strips across the counterbore beside a slot as wide as the hole, then a
# square; no ring of plastic is left hanging round the hole.
CAMADA = 0.2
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
        # the facet part's outline: the cover's recess and a wall round it,
        # which keeps it off the two corner screws at the USB-C end; two
        # pins in the solid band between its end and the first pocket
        c0, c1, c2, c3 = self.cobertura_faceta
        self.faceta = (c0 - FACETA_PAREDE, c1 - FACETA_PAREDE, c2 + FACETA_PAREDE, c3 + FACETA_PAREDE)
        meio_faixa = (FACETA_PINO + 0.3) / 2 + 0.1        # its hole 0,1 inside the facet's edge
        self.pinos_faceta = [(self.faceta[0] + meio_faixa, fy), (self.faceta[2] - meio_faixa, fy)]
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
        self.z_parede_chanfro = T_C - CHANFRO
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
        # the TPU plug: its flange (x0, x1, z0, z1) on the bottom wall's outer
        # face, TAMPAO_ABA round the opening, and the pull tab under it
        ux0, ux1, uz0, uz1 = self.usb
        self.tampao = (ux0 - TAMPAO_ABA, ux1 + TAMPAO_ABA, uz0 - TAMPAO_ABA, uz1 + TAMPAO_ABA)
        # the external antenna's cradle: the slot against the top wall's
        # inner face (x0, y0, x1, y1 in plan, z0, z1) and its two ribs
        meio = W_C / 2.0
        s_w = ANT_EXT_W + 2 * ANT_EXT_FOLGA
        s_d = ANT_EXT_ESP + 2 * ANT_EXT_FOLGA
        self.berco = (meio - s_w / 2, PAREDE, meio + s_w / 2, PAREDE + s_d, FUNDO, FUNDO + ANT_EXT_H + ANT_EXT_FOLGA)
        self.nervuras_berco = [
            (meio - s_w / 2 - 1.0, PAREDE, meio - s_w / 2, PAREDE + s_d + 1.0),
            (meio + s_w / 2, PAREDE, meio + s_w / 2 + 1.0, PAREDE + s_d + 1.0),
            # a low lip along the slot's front, so the patch cannot tip out
            (meio - s_w / 2, PAREDE + s_d, meio + s_w / 2, PAREDE + s_d + 1.0)]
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

    # ---- the segments of the outline that are the straight long sides
    def _segmentos_longos(self):
        n = len(self.fora)
        out = []
        for k in range(n):
            a, b = self.fora[k], self.fora[(k + 1) % n]
            if (abs(a[0]) < 1e-6 and abs(b[0]) < 1e-6) or (abs(a[0] - W_C) < 1e-6 and abs(b[0] - W_C) < 1e-6):
                out.append(k)
        return out

    # ---- the shell
    def concha(self) -> Malha:
        m = Malha()
        rebaixos = [quadrado(x, y, REBAIXO_M2[0]) for x, y in PARAFUSO_TAMPA]
        furos = self.furos_fundo + self._cantos_fora() + rebaixos
        m.placa_com_furos(0.0, 0.0, W_C, H_C, 0.0, FUNDO, furos, COR_CAIXA)
        # the rounded corners of the floor, which the plate above left square,
        # less the part of the screw's counterbore that reaches into them
        for k, (x0, y0, x1, y1) in enumerate(self._cantos_fora()):
            pts = [p for p in self.fora if x0 - 1e-6 <= p[0] <= x1 + 1e-6 and y0 - 1e-6 <= p[1] <= y1 + 1e-6]
            centro = ((W_C - R_C) if x0 > W_C / 2 else R_C, (H_C - R_C) if y0 > H_C / 2 else R_C)
            m.extrusao(self._canto_sem_rebaixo(centro, pts, rebaixos[k]), 0.0, FUNDO, COR_CAIXA)
        longos = set(self._segmentos_longos())
        n = len(self.fora)
        z_baixo = self.z_parede_chanfro
        for k in range(n):
            a, b = self.fora[k], self.fora[(k + 1) % n]
            ya, yb = sorted((a[1], b[1]))
            if k in longos and ya >= PAREDE_BAIXA[0] - 1e-6 and yb <= PAREDE_BAIXA[1] + 1e-6:
                m.anel(self.fora, self.dentro, FUNDO, z_baixo, COR_CAIXA, [k])
            elif k in longos and (yb > PAREDE_BAIXA[0] and ya < PAREDE_BAIXA[1]):
                # a long segment past the bevel's ends: high, low under the bevel
                # and its caps, high again
                x = a[0]
                xi = PAREDE if x < W_C / 2 else W_C - PAREDE
                for (y0, y1, z1) in ((ya, PAREDE_BAIXA[0], TAMPA_Z0), (PAREDE_BAIXA[0], PAREDE_BAIXA[1], z_baixo),
                                     (PAREDE_BAIXA[1], yb, TAMPA_Z0)):
                    y0, y1 = max(y0, ya), min(y1, yb)
                    if y1 > y0 + 1e-6:
                        m.caixa(min(x, xi), y0, FUNDO, max(x, xi), y1, z1, COR_CAIXA)
            else:
                # the bottom wall carries the USB notch
                if abs(a[1] - H_C) < 1e-6 and abs(b[1] - H_C) < 1e-6:
                    ux0, ux1, uz0, _uz1 = self.usb
                    xa, xb = sorted((a[0], b[0]))
                    for (x0, x1, z0, z1) in ((xa, ux0, FUNDO, TAMPA_Z0), (ux1, xb, FUNDO, TAMPA_Z0),
                                             (ux0, ux1, FUNDO, uz0)):
                        if x1 > x0 + 1e-6:
                            m.caixa(x0, H_C - PAREDE, z0, x1, H_C, z1, COR_CAIXA)
                else:
                    m.anel(self.fora, self.dentro, FUNDO, TAMPA_Z0, COR_CAIXA, [k])
        for x, y in PARAFUSO_TAMPA:
            # the floor's corner, thicker round the counterbore's end and the
            # clearance hole: the counterbore (square, as in the floor), the two
            # bridging layers, then the round hole
            r_reb, r_furo, z1 = REBAIXO_M2[0] / 2, FURO_M2 / 2, REBAIXO_M2[1]
            camadas = ((FUNDO, z1, r_reb, r_reb), (z1, z1 + CAMADA, r_furo, r_reb),
                       (z1 + CAMADA, z1 + 2 * CAMADA, r_furo, r_furo))
            for z_a, z_b, hx, hy in camadas:
                for poli in disco_menos_retangulo(x, y, PE_BOSSA_R, hx, hy):
                    m.extrusao(poli, z_a, z_b, COR_CAIXA)
            m.cilindro(x, y, PE_BOSSA_R, z1 + 2 * CAMADA, FUNDO + PE_BOSSA, COR_CAIXA, r_furo)
        for x, y in self.bossas_placa:
            m.cilindro(x, y, BOSSA_PLACA_D / 2, FUNDO, PLACA_Z0, COR_CAIXA, BOSSA_FURO / 2)
        for x, y in self.pilares:
            m.cilindro(x, y, PILAR_D / 2, FUNDO, PLACA_Z0, COR_CAIXA)
        for x0, y0, x1, y1 in self.nervuras:
            m.caixa(x0, y0, FUNDO, x1, y1, FUNDO + 5.0, COR_CAIXA)
        # the external antenna's cradle: two ribs the patch stands between
        # and a low lip in front of it, against the top wall
        z1 = self.berco[5]
        for i, (x0, y0, x1, y1) in enumerate(self.nervuras_berco):
            m.caixa(x0, y0, FUNDO, x1, y1, 3.0 + FUNDO if i == 2 else z1, COR_CAIXA)
        return m

    @staticmethod
    def _canto_sem_rebaixo(centro, pts, rebaixo) -> list:
        """A rounded corner of the floor (the sector from its centre to the
        arc) less the square of the counterbore that reaches into it, which
        sits at the sector's inner corner: the arc, then round the square."""
        sx = 1.0 if pts[0][0] < centro[0] or pts[-1][0] < centro[0] else -1.0
        sy = 1.0 if pts[0][1] < centro[1] or pts[-1][1] < centro[1] else -1.0
        cx, cy = centro
        # in the corner's frame: u, v grow from the case's edge toward the centre
        loc = [((p[0] - (cx - sx * R_C)) * sx, (p[1] - (cy - sy * R_C)) * sy) for p in pts]
        loc.sort(key=lambda q: math.atan2(R_C - q[1], R_C - q[0]))
        a = min(abs(rebaixo[0] - (cx - sx * R_C)), abs(rebaixo[2] - (cx - sx * R_C)))
        b = min(abs(rebaixo[1] - (cy - sy * R_C)), abs(rebaixo[3] - (cy - sy * R_C)))
        if loc[0][1] < loc[-1][1]:
            loc.reverse()                               # from (0, R) to (R, 0)
        poli = loc + [(R_C, b), (a, b), (a, R_C)]
        out = [((cx - sx * R_C) + sx * u, (cy - sy * R_C) + sy * v) for u, v in poli]
        area = sum(out[i][0] * out[(i + 1) % len(out)][1] - out[(i + 1) % len(out)][0] * out[i][1]
                   for i in range(len(out)))
        leque = [centro] + list(pts)
        ref = sum(leque[i][0] * leque[(i + 1) % len(leque)][1] - leque[(i + 1) % len(leque)][0] * leque[i][1]
                  for i in range(len(leque)))
        return out if area * ref > 0 else out[::-1]

    def _cantos_fora(self):
        return [(0.0, 0.0, R_C, R_C), (W_C - R_C, 0.0, W_C, R_C), (0.0, H_C - R_C, R_C, H_C),
                (W_C - R_C, H_C - R_C, W_C, H_C)]

    # ---- the lid
    def tampa(self, z_base: float) -> Malha:
        """The lid with its underside at z_base (TAMPA_Z0 in place)."""
        m = Malha()
        dz = z_base - TAMPA_Z0
        z0, z1 = z_base, z_base + TAMPA
        furos = [self.janela] + self.furos_teclas
        furos += [f for f in (self.furo_led, self.furo_sensor) if f] + self.furos_fio
        furos += list(self.furos_led_carga.values())
        pinos = [quadrado(x, y, FACETA_PINO + 0.3) for x, y in self.pinos_faceta]
        # the rim all round, but where the bevels are
        longos = set(self._segmentos_longos())
        n = len(self.fora)
        for k in range(n):
            a, b = self.fora[k], self.fora[(k + 1) % n]
            ya, yb = sorted((a[1], b[1]))
            if k in longos and yb > CHANFRO_Y[0] and ya < CHANFRO_Y[1]:
                x = a[0]
                xi = PAREDE if x < W_C / 2 else W_C - PAREDE
                for y0, y1 in ((ya, CHANFRO_Y[0]), (CHANFRO_Y[1], yb)):
                    y0, y1 = max(y0, ya), min(y1, yb)
                    if y1 > y0 + 1e-6:
                        m.caixa(min(x, xi), y0, z0, max(x, xi), y1, z1, COR_TAMPA)
                continue
            if abs(a[1] - H_C) < 1e-6 and abs(b[1] - H_C) < 1e-6:
                ux0, ux1, _uz0, uz1 = self.usb
                xa, xb = sorted((a[0], b[0]))
                for x0, x1, zz0 in ((xa, ux0, z0), (ux1, xb, z0), (ux0, ux1, uz1 + dz)):
                    if x1 > x0 + 1e-6 and z1 > zz0:
                        m.caixa(x0, H_C - PAREDE, zz0, x1, H_C, z1, COR_TAMPA)
                continue
            m.anel(self.fora, self.dentro, z0, z1, COR_TAMPA, [k])
        # the plate: full thickness everywhere but the membrane recess (built
        # below), flat on top so the lid prints upside down on it; the facet
        # is a part of its own, glued on; the display is glued UNDER the
        # plate, round the window
        px0, py0, px1, py1 = PAREDE, PAREDE, W_C - PAREDE, H_C - PAREDE
        rx = self.rebaixo_membrana
        especiais = [rx] if rx else []
        rs = self.rebaixo_sensor
        if rs:
            especiais.append(rs)
        # the plate, in three bands along y: beside the bevels it starts at
        # x = CHANFRO, inside the bevel solid (which runs from its slope to
        # x_interno_chanfro); from the wall it poked through the sloped
        # face, 2,7 mm at z 15,5 (the case's dry run, 2026-09-26)
        cy0, cy1 = CHANFRO_Y
        for bx0, by0, bx1, by1 in ((px0, py0, px1, cy0), (CHANFRO, cy0, W_C - CHANFRO, cy1),
                                   (px0, cy1, px1, py1)):
            m.placa_com_furos(bx0, by0, bx1, by1, z0, z1 - PINO_CEGO_TAMPA, furos + especiais, COR_TAMPA)
            m.placa_com_furos(bx0, by0, bx1, by1, z1 - PINO_CEGO_TAMPA, z1, furos + especiais + pinos, COR_TAMPA)
        if rx:
            m.placa_com_furos(rx[0], rx[1], rx[2], rx[3], z0, z1 - MEMBRANA_REBAIXO, self.furos_rebaixo, COR_TAMPA)
        if rs:
            m.placa_com_furos(rs[0], rs[1], rs[2], rs[3], z0, z1 - SENSOR_REBAIXO_ESP, [self.furo_sensor], COR_TAMPA)
        # the four bosses the screws from below bite in, blind at the top
        for x, y in PARAFUSO_TAMPA:
            zb = FUNDO + PE_BOSSA + VAO_BOSSA + dz
            m.cilindro(x, y, BOSSA_D / 2, zb, zb + FURO_CEGO_TAMPA, COR_TAMPA, BOSSA_FURO / 2)
            m.cilindro(x, y, BOSSA_D / 2, zb + FURO_CEGO_TAMPA, z0, COR_TAMPA)
        # the tabs that hold the display
        for eixo, a, b, perfil in self.abas_tela:
            p = [(u, v + dz) for u, v in perfil]
            if eixo == "y":
                m.prisma_yz(p, a, b, COR_TAMPA)
            else:
                m.prisma_xz(p, a, b, COR_TAMPA)
        # the bevels, with the module pockets and cover steps cut in, and the
        # caps that close their ends: the bevel's section filled up to the plate
        g = self._geo_chanfro(dz)
        tampa_canto = self._limpar([g["A"], g["E"], g["D"], (g["D"][0], z0), (g["A"][0], z0)])
        for lado in ("L", "R"):
            self._chanfro(m, lado, dz)
            perfil = self._espelhar(lado, tampa_canto)
            m.prisma_yz(perfil, CHANFRO_Y[0] - CANTO_TAMPA, CHANFRO_Y[0], COR_TAMPA)
            m.prisma_yz(perfil, CHANFRO_Y[1], CHANFRO_Y[1] + CANTO_TAMPA, COR_TAMPA)
        return m

    def _geo_chanfro(self, dz: float = 0.0) -> dict:
        """The left bevel's frame in (x, z), lid in place plus `dz`.

        A is the foot of the sloped face, on the wall's outer face, at the
        height where the shell's long wall stops; B its top edge; s runs
        along the slope, nrm is the outward normal; comp is the slope's
        length and meio its midpoint; P(a, d) is the point `a` along the
        slope from meio and `d` into the solid. The inner boundary is E-D,
        parallel to the face at CHANFRO_ESP (E on the wall's top, D where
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

    def _perfil_chanfro(self, lado: str, dz: float, entalhe: float | None):
        """Cross-section of the bevel solid in (x, z) for one y span:
        `entalhe` None is the plain bevel; 0,0 the span under the cover,
        where the whole sloped face is recessed COBERTURA_ESP (a strip of
        cover lies in it, foot to top: the slope has no room for a step
        across it); a depth is the module's pocket, cut below the recess."""
        g = self._geo_chanfro(dz)
        A, B, C, D, E, P = g["A"], g["B"], g["C"], g["D"], g["E"], g["P"]
        c = COBERTURA_ESP
        h, k = g["h_mod"], CHANFRO_DESLOC_MOD
        if entalhe is None:
            pol = [A, B, C, D, E]
        elif entalhe <= 0.0:
            pol = [g["A_"], g["B_"], C, D, E]
        else:
            pol = [g["A_"], P(k - h, c), P(k - h, c + entalhe), P(k + h, c + entalhe), P(k + h, c), g["B_"], C, D, E]
        return self._espelhar(lado, self._limpar(pol))

    def _perfis_chanfro_fio(self, lado: str, dz: float) -> list:
        """The pocket's cross-section split in two by a wire slot through
        its floor, FIO_CHANFRO_S along the slope about the pocket's middle:
        the piece below the slot and the piece above it."""
        g = self._geo_chanfro(dz)
        C, D, E, P = g["C"], g["D"], g["E"], g["P"]
        c, e, h, t, k = COBERTURA_ESP, MODULO_BOLSO, g["h_mod"], g["t"], CHANFRO_DESLOC_MOD
        fs = FIO_CHANFRO_S / 2
        baixo = [g["A_"], P(k - h, c), P(k - h, c + e), P(k - fs, c + e), P(k - fs, t), E]
        cima = [P(k + fs, c + e), P(k + h, c + e), P(k + h, c), g["B_"], C, D, P(k + fs, t)]
        return [self._espelhar(lado, self._limpar(baixo)), self._espelhar(lado, self._limpar(cima))]

    def perfis_modulo_chanfro(self, lado: str, dz: float = 0.0) -> tuple[list, list]:
        """The module's and the cover strip's cross-sections on one bevel:
        a nominal module on its tape on the pocket's floor, the strip filling
        the recess from the wall's top to the lid's top (a parallelogram,
        its ends horizontal)."""
        g = self._geo_chanfro(dz)
        P = g["P"]
        c, h, k = COBERTURA_ESP, MODULO_H / 2, CHANFRO_DESLOC_MOD
        d0 = c + MODULO_BOLSO - MODULO_FITA - MODULO_ESP      # the module's top
        quad_mod = [P(k - h, d0), P(k + h, d0), P(k + h, d0 + MODULO_ESP), P(k - h, d0 + MODULO_ESP)]
        quad_cob = [g["A"], g["B"], g["B_"], g["A_"]]
        return self._espelhar(lado, quad_mod), self._espelhar(lado, quad_cob)

    def _chanfro(self, m: Malha, lado: str, dz: float):
        y0, y1 = CHANFRO_Y
        meus = [(a, b) for l_, a, b in self.modulos_chanfro if l_ == lado]
        fios = [(a, b) for l_, a, b in self.furos_fio_chanfro if l_ == lado]
        cortes = {y0, y1}
        for a, b in meus:
            cortes |= {a, b, a - COBERTURA_FOLGA, b + COBERTURA_FOLGA}
        for a, b in fios:
            cortes |= {a, b}
        cortes = sorted(cortes)
        for i in range(len(cortes) - 1):
            ya, yb = cortes[i], cortes[i + 1]
            ym = (ya + yb) / 2
            if any(a <= ym <= b for a, b in fios):
                for pol in self._perfis_chanfro_fio(lado, dz):
                    m.prisma_yz(pol, ya, yb, COR_TAMPA)
                continue
            if any(a <= ym <= b for a, b in meus):
                pol = self._perfil_chanfro(lado, dz, MODULO_BOLSO)
            elif any(a - COBERTURA_FOLGA <= ym <= b + COBERTURA_FOLGA for a, b in meus):
                pol = self._perfil_chanfro(lado, dz, 0.0)
            else:
                pol = self._perfil_chanfro(lado, dz, None)
            m.prisma_yz(pol, ya, yb, COR_TAMPA)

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
        topo = TAMPA_Z0 + TAMPA + FACETA_ALT + dz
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

    def faceta_3d(self, dz: float = 0.0, deitada: bool = False) -> Malha:
        """The facet part, on the lid's top: its floor with the wire slots, the
        two module pockets, the cover's recess, and the blind holes of its
        two locating pins. `deitada` draws it alone with its floor on the
        bed, for the STL."""
        m = Malha()
        x0, y0, x1, y1 = self.faceta
        base = 0.0 if deitada else T_C + dz
        topo = base + FACETA_ALT
        pinos = [quadrado(x, y, FACETA_PINO + 0.3) for x, y in self.pinos_faceta]
        m.placa_com_furos(x0, y0, x1, y1, base, base + FACETA_FUNDO, self.furos_fio + pinos, COR_TAMPA)
        m.placa_com_furos(x0, y0, x1, y1, base + FACETA_FUNDO, base + FACETA_PINO_CEGO,
                          self.bolsos_faceta + pinos, COR_TAMPA)
        m.placa_com_furos(x0, y0, x1, y1, base + FACETA_PINO_CEGO, topo - COBERTURA_ESP, self.bolsos_faceta, COR_TAMPA)
        m.placa_com_furos(x0, y0, x1, y1, topo - COBERTURA_ESP, topo, [self.cobertura_faceta], COR_TAMPA)
        return m

    def pinos_faceta_3d(self, dz: float = 0.0) -> Malha:
        """The two filament pins in place: through the lid, into the facet."""
        m = Malha()
        for x, y in self.pinos_faceta:
            m.cilindro(x, y, FACETA_PINO / 2, T_C - PINO_CEGO_TAMPA + 0.05 + dz, T_C + FACETA_PINO_CEGO - 0.1 + dz,
                       COR_TECLA)
        return m

    def tampao_3d(self, deitado: bool = False) -> Malha:
        """The USB-C plug, in place: the body pressed into the opening, the
        flange on the wall's outer face and the pull tab under it. `deitado`
        draws it alone with the flange on the bed, for the STL (TPU)."""
        m = Malha()
        ux0, ux1, uz0, uz1 = self.usb
        fx0, fx1, fz0, fz1 = self.tampao
        i = TAMPAO_INTERF
        pw, ph = TAMPAO_PUXADOR
        px = (fx0 + fx1) / 2
        if not deitado:
            m.caixa(ux0 - i, H_C - TAMPAO_CORPO, uz0 - i, ux1 + i, H_C, uz1 + i, COR_TECLA)
            m.caixa(fx0, H_C, fz0, fx1, H_C + TAMPAO_ABA_ESP, fz1, COR_TECLA)
            m.caixa(px - pw / 2, H_C, fz0 - ph, px + pw / 2, H_C + TAMPAO_ABA_ESP, fz0, COR_TECLA)
        else:
            # the flange flat on the bed (z up = out of the wall), the body on it
            m.caixa(fx0, fz0, 0.0, fx1, fz1, TAMPAO_ABA_ESP, COR_TECLA)
            m.caixa(px - pw / 2, fz0 - ph, 0.0, px + pw / 2, fz0, TAMPAO_ABA_ESP, COR_TECLA)
            m.caixa(ux0 - i, uz0 - i, TAMPAO_ABA_ESP, ux1 + i, uz1 + i, TAMPAO_ABA_ESP + TAMPAO_CORPO, COR_TECLA)
        return m

    def antena_externa_3d(self) -> Malha:
        """The patch antenna in its cradle, for the views (an option)."""
        m = Malha()
        x0, y0, x1, y1, z0, z1 = self.berco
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


def pagina_1(doc, cx: Caixa):
    page = doc.new_page(width=842, height=595)
    _t(page, 30, 32, f"GNSS Bike Computer - proposta de caixa em volta da placa de {PLACA_W:g} x {PLACA_H:g}: {W_C:g} x {H_C:g} x {T_C:g} mm", 11)
    page.insert_text(fitz.Point(30, 46), "Escala 4,2 pt/mm. Proposta de 2026-09-26, nada impresso nem medido; as premissas e o que nao bate estao na pagina 3.",
                     fontsize=7, fontname="helv", color=(0.35, 0.35, 0.35))
    # ---- front, lid on
    fv = Vista(page, 40, 90)
    _t(page, 40, 80, "Frente, com a tampa", 8.5)
    fv.poli(cx.fora, (0.1, 0.1, 0.1), (0.86, 0.87, 0.89), 1.0)
    for lado in ("L", "R"):
        x0 = 0.0 if lado == "L" else W_C - CHANFRO
        fv.rect(x0, CHANFRO_Y[0], x0 + CHANFRO, CHANFRO_Y[1], (0.3, 0.3, 0.32), (0.78, 0.79, 0.81), 0.5)
    for lado, ya, yb in cx.modulos_chanfro:
        x0 = 0.4 if lado == "L" else W_C - CHANFRO + 0.4
        fv.rect(x0, ya, x0 + CHANFRO - 0.8, yb, (0.1, 0.12, 0.3), (0.35, 0.40, 0.55), 0.5)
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
    for x, y in PARAFUSO_TAMPA:
        fv.circulo(x, y, 1.1, (0.2, 0.2, 0.2), (0.9, 0.9, 0.9), 0.5)
    ux0, ux1, _z0, _z1 = cx.usb
    fv.rect(ux0, H_C - 1.2, ux1, H_C, (0.1, 0.3, 0.7), (0.6, 0.7, 0.9), 0.5)
    px0, px1, _pz0, _pz1 = cx.tampao
    fv.rect(px0, H_C, px1, H_C + TAMPAO_ABA_ESP, (0.2, 0.2, 0.2), (0.45, 0.46, 0.48), 0.5)
    fv.texto(px1 + 3.5, H_C + 1.0, "USB-C com o tampao de TPU (vista de cima)", 4.5, (0.1, 0.3, 0.7))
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
    zr(0, 0, FUNDO, H_C, (0.1, 0.1, 0.1), (0.75, 0.76, 0.78))
    zr(0, 0, TAMPA_Z0, PAREDE, (0.1, 0.1, 0.1), (0.75, 0.76, 0.78))
    ux0, ux1, uz0, uz1 = cx.usb
    zr(0, H_C - PAREDE, uz0, H_C, (0.1, 0.1, 0.1), (0.75, 0.76, 0.78))
    zr(uz1, H_C - PAREDE, T_C, H_C, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    _px0, _px1, pz0, pz1 = cx.tampao
    zr(pz0, H_C, pz1, H_C + TAMPAO_ABA_ESP, (0.2, 0.2, 0.2), (0.45, 0.46, 0.48), 0.4)   # the plug's flange
    zr(uz0, H_C - TAMPAO_CORPO, uz1, H_C, (0.2, 0.2, 0.2), (0.45, 0.46, 0.48), 0.4)     # its body
    sv.texto(pz1 + 3.5, H_C + 1.3, "tampao de TPU do USB-C", 4.5, (0.2, 0.2, 0.2))
    zr(TAMPA_Z0, 0, T_C, H_C, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    zr(TAMPA_Z0, cx.janela[1], T_C, cx.janela[3], (0.1, 0.1, 0.1), (1, 1, 1), 0.3)     # window
    zr(DISPLAY_Z1, cx.display[1], TAMPA_Z0, cx.display[3], (0.5, 0.5, 0.5), (0.9, 0.9, 0.7), 0.2)   # tape
    zr(T_C, cx.faceta[1], T_C + FACETA_ALT, cx.faceta[3], (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    for b in cx.bolsos_faceta:
        zr(T_C + FACETA_ALT - COBERTURA_ESP - MODULO_BOLSO, b[1], T_C + FACETA_ALT - COBERTURA_ESP, b[3],
           (0.1, 0.12, 0.3), (0.35, 0.40, 0.55), 0.4)
    zr(T_C + FACETA_ALT - COBERTURA_ESP, cx.cobertura_faceta[1], T_C + FACETA_ALT, cx.cobertura_faceta[3],
       (0.2, 0.4, 0.5), (0.80, 0.88, 0.92), 0.4)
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
    sv.cota_v(T_C + FACETA_ALT + 6.0, 0, H_C, f"{H_C:g}")
    sv.cota_h(-4.0, 0, T_C, f"{T_C:g}")
    sv.texto(T_C + 2.0, dy0 + 3, "display", 5.0, (0.2, 0.3, 0.6))
    sv.texto(T_C + 2.0, cy1 - 1, "celula", 5.0, (0.7, 0.4, 0.05))
    sv.texto(T_C + 2.0, PLACA_Y0 + PLACA_H, "placa", 5.0, (0.1, 0.45, 0.15))
    sv.texto(-2.0, H_C + 8.0, (f"z: fundo {FUNDO:g}; celula {f2(CELULA_Z0)}-{f2(CELULA_Z1)}; placa {f2(PLACA_Z0)}-{f2(PLACA_Z1)}; "
                                f"display {f2(DISPLAY_Z0)}-{f2(DISPLAY_Z1)} colado sob a tampa; tampa {f2(TAMPA_Z0)}-{T_C:g}; faceta ate {f2(T_C + FACETA_ALT)}"),
             5.0, (0.3, 0.3, 0.3))


def pagina_2(doc, cx: Caixa):
    page = doc.new_page(width=842, height=595)
    _t(page, 30, 32, "Corte B-B pela largura (pelos chanfros e pelo display), a tecla e o bolso de um modulo", 11)
    # ---- B-B: page x = case x, page y = z (up)
    bv = Vista(page, 60, 330, s=8.0)
    _t(page, 60, 80, "Corte B-B, na altura do display (escala 8 pt/mm)", 8.5)

    def xz(x0, z0, x1, z1, cor, fill, largura=0.5, tracejado=None):
        bv.rect(x0, -z1, x1, -z0, cor, fill, largura, tracejado)
    xz(0, 0, W_C, FUNDO, (0.1, 0.1, 0.1), (0.75, 0.76, 0.78))
    for x0 in (0.0, W_C - PAREDE):
        xz(x0, FUNDO, x0 + PAREDE, T_C - CHANFRO, (0.1, 0.1, 0.1), (0.75, 0.76, 0.78))
    # the lid: plate (from x = CHANFRO along the bevels) and the two bevel
    # solids with a pocket cut, the module in it and the cover strip
    xz(CHANFRO, TAMPA_Z0, W_C - CHANFRO, T_C, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    xz(cx.janela[0], TAMPA_Z0, cx.janela[2], T_C, (0.1, 0.1, 0.1), (1, 1, 1), 0.3)
    xz(cx.display[0], DISPLAY_Z1, cx.display[2], TAMPA_Z0, (0.5, 0.5, 0.5), (0.9, 0.9, 0.7), 0.2)   # tape
    for lado in ("L", "R"):
        pol = cx._perfil_chanfro(lado, 0.0, MODULO_BOLSO)
        bv.poli([(x, -z) for x, z in pol], (0.1, 0.1, 0.1), (0.80, 0.81, 0.83), 0.6)
        quad_mod, quad_cob = cx.perfis_modulo_chanfro(lado)
        bv.poli([(x, -z) for x, z in quad_mod], (0.1, 0.12, 0.3), (0.35, 0.40, 0.55), 0.5)
        bv.poli([(x, -z) for x, z in quad_cob], (0.2, 0.4, 0.5), (0.80, 0.88, 0.92), 0.5)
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
    g = cx._geo_chanfro()
    bv.texto(W_C / 2 - 14, -T_C - 5.5, f"chanfro de 45 graus e {f2(CHANFRO)} (face de {f2(g['comp'])}), dois modulos por lado em bolso, "
             f"sob uma tira transparente de {f2(COBERTURA_ESP)} na face rebaixada; face interna a {f2(cx.display[0] - g['C'][0])} do vidro", 5.0, (0.3, 0.3, 0.3))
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
    kz(xk, TAMPA_Z0, kx - TECLA_FURO / 2, T_C - MEMBRANA_REBAIXO, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    kz(kx + TECLA_FURO / 2, TAMPA_Z0, fim, T_C - MEMBRANA_REBAIXO, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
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
    topo = T_C + FACETA_ALT

    def mz(x0, z0, x1, z1, cor, fill, largura=0.5):
        mv.rect(x0 - xm, -z1, x1 - xm, -z0, cor, fill, largura)
    mz(b[0] - 2.0, TAMPA_Z0, b[2] + 2.0, T_C, (0.1, 0.1, 0.1), (0.72, 0.73, 0.76))
    mz(b[0] - 2.0, T_C, b[2] + 2.0, T_C + FACETA_FUNDO, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    mz(b[0] - 2.0, T_C + FACETA_FUNDO, b[0], topo - COBERTURA_ESP, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    mz(b[2], T_C + FACETA_FUNDO, b[2] + 2.0, topo - COBERTURA_ESP, (0.1, 0.1, 0.1), (0.80, 0.81, 0.83))
    z_mod = topo - COBERTURA_ESP - MODULO_BOLSO + MODULO_FITA
    mz(b[0] + MODULO_FOLGA, z_mod, b[2] - MODULO_FOLGA, z_mod + MODULO_ESP,
       (0.1, 0.12, 0.3), (0.35, 0.40, 0.55))
    mz(b[0] - 1.0, topo - COBERTURA_ESP, b[2] + 1.0, topo, (0.2, 0.4, 0.5), (0.80, 0.88, 0.92))
    mv.texto(0.2, -TAMPA_Z0 - 0.2, f"tampa ({f2(TAMPA)}) e, colada nela, a faceta ({f2(FACETA_FUNDO)} sob o bolso; "
             f"fendas de solda de {f2(FIO_SOLDA[0])} x {f2(FIO_SOLDA[1])} nas duas)", 4.5, (0.1, 0.1, 0.1))
    mv.texto(2.6, -(z_mod + MODULO_ESP) - 0.6, f"modulo 23 x 8 x {f2(MODULO_ESP)} (+-{f2(MODULO_TOL)}) em fita de {f2(MODULO_FITA)}", 4.5, (0.1, 0.12, 0.3))
    mv.texto(2.6, -topo - 0.4, f"cobertura transparente {f2(COBERTURA_ESP)} (resina clara ou PET), colada no degrau", 4.5, (0.2, 0.4, 0.5))
    mv.cota_h(-TAMPA_Z0 + 1.6, b[0] - xm, b[2] - xm, f"bolso {f2(b[2] - b[0])}", acima=False)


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
    for ref, q in sorted(p.items()):
        y0, y1 = q["caixa"][1], q["caixa"][3]
        if q["atras"] and y1 > SOMBRA_CELULA[0] and y0 < SOMBRA_CELULA[1] and q["altura"] > CELULA_VAO:
            altos.append(f"{ref} {q['altura']:g} mm sob a celula (teto {CELULA_VAO:g})")
        if not q["atras"] and y1 > SOMBRA_DISPLAY[0] and y0 < SOMBRA_DISPLAY[1] and q["altura"] > DISPLAY_VAO:
            altos.append(f"{ref} {q['altura']:g} mm sob o display (teto {DISPLAY_VAO:g})")
    if altos:
        out.append("Pecas mais altas que o teto da sombra em que estao (regra ME2 do dry run), que a caixa nao resolve: " + "; ".join(altos) + ".")
    out.append(f"A celula ({CELULA_W:g}) e o display ({DISPLAY_W:g}) sao mais largos que a placa ({PLACA_W:g}): as nervuras da celula e o bolso do display "
               "estao na caixa, fora da placa, e e a caixa que os posiciona.")
    out.append("O conceito de 2026-09-20 (docs/13, docs/img/placa-nova-caixa.svg) tinha a faceta solar entre o display e os botoes e o "
               "engate de quarto de volta atras; aqui a faceta desceu para baixo das teclas, porque a placa poe as teclas logo abaixo "
               "do display, e o engate nao foi desenhado.")
    return out


def pagina_3(doc, cx: Caixa):
    page = doc.new_page(width=842, height=595)
    _t(page, 30, 32, "Premissas, o que e proposta, o que nao bate, e as pecas", 11)
    y = 54
    itens = [
        f"Caixa {W_C:g} x {H_C:g} x {T_C:g} mm (o conceito tinha 19 de espessura; com 16 o USB-C e o conector SWD batiam na tampa: sob a tampa sobram {f2(TAMPA_Z0 - PLACA_Z1)} mm da face da placa), raio {R_C:g}, paredes {PAREDE:g}, fundo {FUNDO:g}, tampa {TAMPA:g}; chanfro de 45 graus e {f2(CHANFRO)} mm nas arestas longas, na tampa, de y {CHANFRO_Y[0]:g} a {CHANFRO_Y[1]:g} (o conceito tinha 6,2: a face de rampa de 8,8 mm nao segurava o modulo de {MODULO_H:g} atravessado nela com cobertura e parede; com {f2(CHANFRO)} a face tem {f2(cx._geo_chanfro()['comp'])}; 9,2 e a caixa de 68 desde 2026-10-26, para o bolso caber no chanfro com 0,5 mm de material em volta), com dois modulos solares por lado, cada um num bolso de {f2(MODULO_BOLSO)} sob a face rebaixada de {f2(COBERTURA_ESP)}, {f2(CHANFRO_DESLOC_MOD)} mm acima do meio da rampa, onde se cola uma tira transparente de ponta a ponta da rampa; as paredes longas da concha param em z {f2(cx.z_parede_chanfro)} sob o chanfro, e o chanfro assenta nelas; a faceta, uma peca a parte de {f2(FACETA_ALT)} mm colada sobre a tampa plana abaixo das teclas e posicionada por dois pinos de filamento de {f2(FACETA_PINO)}, com dois modulos sob uma cobertura de {f2(COBERTURA_ESP)} colada num degrau de {COBERTURA_FOLGA:g} mm em volta dos bolsos; fendas de solda de {f2(FIO_SOLDA[0])} x {f2(FIO_SOLDA[1])} na faceta e na tampa, e de {f2(FIO_CHANFRO_Y)} x {f2(FIO_CHANFRO_S)} nas duas pontas de cada bolso do chanfro, para dentro.",
        f"Placa {PLACA_W:g} x {PLACA_H:g} x {PLACA_ESP:g}, gnssbike.kicad_pcb de hoje: centrada na largura (x {PLACA_X0:g} a {PLACA_X0 + PLACA_W:g}) e a {FOLGA_PLACA:g} mm da parede de baixo (y {f2(PLACA_Y0)} a {f2(PLACA_Y0 + PLACA_H)}), para o USB-C chegar ao entalhe da parede ({cx.usb[1] - cx.usb[0]:g} x {f2(cx.usb[3] - cx.usb[2])}, na parede e na aba da tampa).",
        f"Pilha: celula LiPo 705050 do AliExpress ({CELULA_ESP:g} x 50 x 50, 2500 mAh; {CELULA_W:g} x {CELULA_H:g} com o PCM dobrado na ponta) colada no fundo (fita dupla face) entre tres nervuras de 2 x 5 mm, a 0,25 mm dela, com a ponta do PCM e do cabo livre, para o J102; 0,5 mm de ar e {CELULA_VAO:g} mm de pecas do verso ate a placa; a placa em {f2(PLACA_Z0)}-{f2(PLACA_Z1)}, apoiada em {len(cx.bossas_placa)} bossa(s) M2 e {len(cx.pilares)} pilares de o{PILAR_D:g}; {DISPLAY_VAO:g} mm de pecas da frente; o display ({DISPLAY_W:g} x {DISPLAY_H:g} x {DISPLAY_ESP:g}) colado por baixo da tampa, em volta da janela, com fita de {FITA_DISPLAY:g}: o vidro fica {f2(T_C - DISPLAY_Z1)} mm abaixo da face da tampa (a alternativa, um aro em relevo, nao esta desenhada).",
        f"Teclas: as tres capas ficam exatamente sobre as tres chaves da placa, que o dono mandou espalhar na largura do display (x {', '.join(f'{x - PLACA_X0:g}' for x, _y in cx.teclas)} da placa: passo {f2(cx.teclas[1][0] - cx.teclas[0][0]) if len(cx.teclas) > 1 else '-'}, o maior que a borda da placa permite); capa quadrada de {TECLA_CAPA:g} num furo de {TECLA_FURO:g}, com aba de {BARRA_LARG:g} x {BARRA_ESP:g} por baixo da tampa, do embolo do TS-1088R ({TECLA_ALT:g} mm) ate o fundo do rebaixo; a haste quadrada nao gira. Membrana de TPU de {MEMBRANA_ESP:g} colada no rebaixo de {MEMBRANA_REBAIXO:g} sobre as tres (chuva); curso {TECLA_CURSO:g}. O LED fica na fileira das teclas, sob a membrana (TPU translucido).",
        f"Tampa presa por 4 parafusos M2 x 8 que entram por baixo, pelos cantos do fundo (cabeca embutida em rebaixo de {f2(REBAIXO_M2[0])} x {f2(REBAIXO_M2[1])}), em bossas de o{BOSSA_D:g} que descem da tampa, com furo cego de o{BOSSA_FURO:g} (auto-atarraxante): o topo da tampa fica sem furo; a vedacao da linha de particao (cordao de silicone ou junta cortada) nao esta desenhada. No fundo: {len(cx.furos_fundo)} furos (som do buzzer, respiro do barometro com rebaixo para a membrana).",
        f"USB-C: abertura de {f2(cx.usb[1] - cx.usb[0])} x {f2(cx.usb[3] - cx.usb[2])} na parede de baixo, do tamanho da capa de um cabo ({f2(USB_CAPA[0])} x {f2(USB_CAPA[1])} no maximo), para o plugue entrar ate o fim (ate 2026-10-26 o entalhe de 10 x 4,16 parava a capa na parede, e o plugue entrava 4,6 dos 6,65 mm); fechada por um tampao de TPU ({f2(TAMPAO_CORPO)} de corpo com {TAMPAO_INTERF:g} mm de interferencia por lado, aba de {TAMPAO_ABA:g} mm por fora e puxador), que substitui a porta articulada: as orelhas dela ficavam soltas no ar, acima da parede.",
        f"Antena GNSS externa (opcao): berco de {ANT_EXT_W + 2 * ANT_EXT_FOLGA:g} x {ANT_EXT_ESP + 2 * ANT_EXT_FOLGA:g} entre duas nervuras contra a parede de cima, com um labio baixo na frente, para uma patch de {ANT_EXT_W:g} x {ANT_EXT_H:g} x {ANT_EXT_ESP:g} em pe (a parede de cima aponta para o ceu com o aparelho inclinado no guidao); o rabicho U.FL vai ao J302 da placa, a {f2(math.hypot((cx.berco[0] + cx.berco[2]) / 2 - (PLACA_X0 + cx.pecas['J302']['x']), cx.berco[3] - (PLACA_Y0 + cx.pecas['J302']['y']))) if 'J302' in cx.pecas else '-'} mm. Com a externa ligada, o jumper JP301 tira a antena de chip do circuito.",
        "Nao desenhados: o engate de quarto de volta atras, a saida dos fios dos seis modulos ate o J103 (passam pelas fendas sob os terminais e correm por dentro da tampa), a junta da linha de particao, textos e logotipo.",
        "Nada disto e decisao final: e uma proposta desenhada em volta da placa de hoje, para decidir em cima dela, e nao foi impressa.",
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
        "caixa-concha.stl (PETG ou ASA, 0,2 mm, fundo na mesa); caixa-tampa.stl (idem, de cabeca para baixo, sobre o topo plano); caixa-faceta.stl (idem, fundo na mesa); caixa-tecla-1/2/3.stl (resina ou PETG); caixa-tampao-usb.stl (TPU 95A, aba na mesa); "
        "caixa-membrana-teclas.stl: o contorno para cortar filme de TPU ou PU de 0,2 a 0,3 mm, natural (impressa com 0,3 mm, em uma ou duas camadas, a TPU fica com poros e nao veda), colado com cordao continuo em volta do rebaixo; caixa-cobertura-faceta.stl e caixa-cobertura-chanfro.stl (4x, uma tira em paralelogramo com as pontas horizontais, do alto da parede ao alto da tampa): "
        "PC ou PET de 0,5 cortado a laser no contorno do STL (resina transparente amarela e espalha a luz), colado com silicone de cura neutra.",
        f"Ferragens: 4 parafusos M2 x 8 (tampa, por baixo), {len(cx.bossas_placa)} M2 x 6 (placa), 2 pinos de filamento de {f2(FACETA_PINO)} x {f2(PINO_CEGO_TAMPA - 0.05 + FACETA_PINO_CEGO - 0.1)} (faceta), fita dupla face de 0,5 para a celula e de 0,15 (classe 3M 9080A) para os modulos, fita de 0,2 para o display, silicone neutro para as coberturas, a faceta e a particao.",
        "Os STL saem do caixa_cad.py, como solidos fechados, na posicao de imprimir, junto com o STEP de cada peca; ele so os grava se a montagem inteira passar nas regras dele.",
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
    # only once the assembled device passes its rules; this script draws the
    # PDF and the views (until 2026-10-26 it wrote triangle soups, mirrored).
    concha = cx.concha()
    tampa = cx.tampa(TAMPA_Z0)
    teclas3 = cx.teclas_3d()
    membrana = cx.membrana_3d()
    cob, mod = cx.coberturas_e_modulos_3d()
    faceta = cx.faceta_3d()
    tampao = cx.tampao_3d()

    placa = placa_3d()
    interior = cx.celula_e_display_3d()
    antena = cx.antena_externa_3d()
    t, c = juntar(concha, placa, interior, teclas3, tampao, antena)
    renderizar(t, c, "gnssbike-3d-caixa-aberta.png", 1600, 1500, 200.0, 40.0)
    t, c = juntar(concha, placa, interior, tampa, faceta, teclas3, membrana, cob, mod, tampao)
    renderizar(t, c, "gnssbike-3d-caixa-frente.png", 1100, 1800, 0.0, 90.0)
    dz = 24.0
    tampa_alta = cx.tampa(TAMPA_Z0 + dz)
    cob_a, mod_a = cx.coberturas_e_modulos_3d(dz)
    # the display goes up with the lid: it is glued under it
    t, c = juntar(concha, placa, cx.celula_e_display_3d(dz_display=dz), tampa_alta, cx.faceta_3d(dz),
                  cx.teclas_3d(dz), cx.membrana_3d(dz), cob_a, mod_a, tampao, antena)
    renderizar(t, c, "gnssbike-3d-caixa-explodida.png", 1600, 1600, 200.0, 32.0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
