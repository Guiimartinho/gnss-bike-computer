"""Concept of the rounded case, for the owner to approve before the
generator is redone (owner's decision of 2026-10-27, part 12 of
12-revisao-da-caixa.md): the outside only, as CadQuery solids in the
printer's frame (x across, y along the case from the USB-C end, z up),
rendered next to the case as it is now. Writes
docs/img/hardware/gnssbike-3d-caixa-conceito.png.

Usage, in a Python with CadQuery 2.x and VTK (the owner's .venv-cad):
  <venv-cad>/python -I hardware_gnssbike/caixa/conceito.py
"""
from __future__ import annotations

import math
import pathlib
import sys
import types

sys.modules.setdefault("fitz", types.ModuleType("fitz"))   # make_caixa wants it for the PDF only
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq  # noqa: E402
import numpy as np  # noqa: E402
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import animacao as A  # noqa: E402
import make_caixa as C  # noqa: E402

RAIZ = HERE.parents[1]
SAIDA = RAIZ / "docs" / "img" / "hardware" / "gnssbike-3d-caixa-conceito.png"
TELA = RAIZ / "docs" / "telas" / "02_crs1_cor.png"
W, H = C.W_C, C.H_C
# ---------------------------------------------------------------- height
DZ = -0.35                     # the cell's tape, 0,5 foam -> 0,15 acrylic: all above it drops
LABIO = 0.8                    # the lid over the glass's edge, in place of the 1,5 plate
VIDRO = C.DISPLAY_Z1 + DZ      # the glass's top
T = VIDRO + C.FITA_DISPLAY + LABIO
# ---------------------------------------------------------------- shape
R_PLANTA = 10.0                # the plan's corners, 7 until now; the lid's screws go 1 mm in
# The bevel runs round the whole top, 45 degrees where the modules are. 10
# and not 9,5 there: the 1 mm round of its top edge has to clear the
# modules' covers, and at 9,5 a cover's upper end is 0,11 from the edge.
CHANFRO_LADO = 10.0
CHANFRO_TOPO = 6.0             # the far end: the display's pocket starts 8,4 in
# the USB-C end: 1,2 keeps 0,93 of wall over the opening's top; at 1,0 the
# face is 5,7 degrees off the wall and the foot's round does not build
CHANFRO_PE = 1.2
CHANFRO_FACETA = 5.5           # beside the facet, which is 52,2 wide
TRANS = (32.0, 18.0)           # y where the side bevel narrows: past the last cover, short of the facet
R_TOPO, R_PE = 4.0, 6.0        # the top face's corners; 4 starts the far arcs where the plan's start
# The bevel's foot is level all round: the bevel is ruled from the plan's
# outline at this height up to the top face, so its angle changes (45
# degrees at the modules, about 61 beside the facet, 59 at the far end)
# and the side reads as one belt line. With the foot rising instead (a 45
# degree bevel of varying width) the narrowing at the facet showed as a
# notch in the side.
Z_CINTURA = T - CHANFRO_LADO
R_ARESTA, R_PE_CHANFRO, R_FUNDO = 1.0, 1.2, 2.0
Z_PARTICAO = Z_CINTURA - 1.5   # one level parting plane, under the foot's round
FACETA_SOBE = 0.9              # the facet's plateau: over J101 (3,32 tall) its pockets' floor keeps 0,33
# The Garmin male, from chadkirby's outer.scad until a real mount is measured
SOLO = 3.1
MACHO = dict(c=(W / 2, H / 2), d_pescoco=24.9, d_abas=28.6, abas=11.0, pescoco=1.6)
PARAFUSOS = ((6.5, 6.5), (W - 6.5, 6.5), (6.5, H - 6.5), (W - 6.5, H - 6.5))
LADO = math.sqrt(0.5)
PW, PH = 1000, 720             # one view of the picture


def Y(y_plano: float) -> float:
    """make_caixa's plan y (down from the far end) to the printer's y."""
    return H - y_plano


def _arco(c, r, a0, a1):
    """Mid and end points of an arc about c from angle a0 to a1 (degrees)."""
    am, ae = math.radians((a0 + a1) / 2), math.radians(a1)
    return ((c[0] + r * math.cos(am), c[1] + r * math.sin(am)),
            (c[0] + r * math.cos(ae), c[1] + r * math.sin(ae)))


def perfil_topo() -> cq.Wire:
    """The top face's outline, where the bevel starts: 14 edges,
    counter-clockwise from the USB-C end. Beside the facet the long sides
    step out along two arcs (an S), so the top face holds the facet."""
    xl, xf = CHANFRO_LADO, CHANFRO_FACETA
    yt, yb = H - CHANFRO_TOPO, CHANFRO_PE
    y1, y2 = TRANS
    th = 2 * math.degrees(math.atan2(xl - xf, y1 - y2))
    rs = (y1 - y2) / (2 * math.sin(math.radians(th)))
    w = cq.Workplane("XY", origin=(0, 0, T)).moveTo(xf + R_PE, yb).lineTo(W - xf - R_PE, yb)
    m, e = _arco((W - xf - R_PE, yb + R_PE), R_PE, -90, 0)
    w = w.threePointArc(m, e).lineTo(W - xf, y2)
    m, e = _arco((W - xf - rs, y2), rs, 0, th)
    w = w.threePointArc(m, e)
    m, e = _arco((W - xl + rs, y1), rs, 180 + th, 180)
    w = w.threePointArc(m, e).lineTo(W - xl, yt - R_TOPO)
    m, e = _arco((W - xl - R_TOPO, yt - R_TOPO), R_TOPO, 0, 90)
    w = w.threePointArc(m, e).lineTo(xl + R_TOPO, yt)
    m, e = _arco((xl + R_TOPO, yt - R_TOPO), R_TOPO, 90, 180)
    w = w.threePointArc(m, e).lineTo(xl, y1)
    m, e = _arco((xl - rs, y1), rs, 0, -th)
    w = w.threePointArc(m, e)
    m, e = _arco((xf + rs, y2), rs, 180 - th, 180)
    w = w.threePointArc(m, e).lineTo(xf, yb + R_PE)
    m, e = _arco((xf + R_PE, yb + R_PE), R_PE, 180, 270)
    return w.threePointArc(m, e).close().val()


def perfil_cintura() -> cq.Wire:
    """The plan's outline at the bevel's foot, cut where the top face's
    outline changes edge, so the ruled loft pairs the two edge by edge."""
    r, (y1, y2) = R_PLANTA, TRANS
    ym = (y1 + y2) / 2
    w = cq.Workplane("XY", origin=(0, 0, Z_CINTURA)).moveTo(r, 0).lineTo(W - r, 0)
    m, e = _arco((W - r, r), r, -90, 0)
    w = w.threePointArc(m, e).lineTo(W, y2).lineTo(W, ym).lineTo(W, y1).lineTo(W, H - r)
    m, e = _arco((W - r, H - r), r, 0, 90)
    w = w.threePointArc(m, e).lineTo(r, H)
    m, e = _arco((r, H - r), r, 90, 180)
    w = w.threePointArc(m, e).lineTo(0, y1).lineTo(0, ym).lineTo(0, y2).lineTo(0, r)
    m, e = _arco((r, r), r, 180, 270)
    return w.threePointArc(m, e).close().val()


def corpo() -> cq.Solid:
    """The closed case's outside: the plan up to the belt, the ruled bevel
    to the top face, and the rounds (the foot's, then the top edge's)."""
    base = (cq.Workplane("XY").box(W, H, Z_CINTURA, centered=(False, False, False))
            .edges("|Z").fillet(R_PLANTA).edges("<Z").fillet(R_FUNDO)).val()
    ts = BRepOffsetAPI_ThruSections(True, True, 1e-6)
    ts.CheckCompatibility(False)
    for w in (perfil_cintura(), perfil_topo()):
        ts.AddWire(w.wrapped)
    ts.Build()
    s = base.fuse(cq.Solid(ts.Shape())).clean()
    pe = [e for e in s.Edges() if abs(e.BoundingBox().zmin - Z_CINTURA) < 0.01
          and abs(e.BoundingBox().zmax - Z_CINTURA) < 0.01]
    s = s.fillet(R_PE_CHANFRO, pe)
    return s.fillet(R_ARESTA, [e for e in s.Edges() if e.BoundingBox().zmin > T - 0.001])


def caixa(x0, y0, z0, x1, y1, z1) -> cq.Solid:
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, pnt=cq.Vector(x0, y0, z0))


def ret_arred(x0, y0, x1, y1, r, z0, z1) -> cq.Solid:
    return (cq.Workplane("XY", origin=(0, 0, z0)).center((x0 + x1) / 2, (y0 + y1) / 2)
            .rect(x1 - x0, y1 - y0).extrude(z1 - z0).edges("|Z").fillet(r).val())


def caixa_chanfro(lado, s0, s1, y0, y1, t0, t1) -> cq.Solid:
    """A box on a long bevel: s up the slope from the foot, y along the
    case, t out of the face."""
    if lado == "L":
        pl = cq.Plane(origin=(0, 0, Z_CINTURA), xDir=(LADO, 0, LADO), normal=(-LADO, 0, LADO))
    else:
        pl = cq.Plane(origin=(W, 0, Z_CINTURA), xDir=(-LADO, 0, LADO), normal=(LADO, 0, LADO))
        y0, y1 = -y1, -y0
    return cq.Solid.makeBox(s1 - s0, y1 - y0, t1 - t0, pnt=cq.Vector(s0, y0, t0)).transformShape(pl.rG)


def pecas(cx) -> dict:
    """Every visible part of the concept, by kind."""
    p: dict = {"cobertura": [], "modulo": [], "barras": [], "parafuso": []}
    s = corpo()
    # the USB-C plug, flush: the part of the case inside the opening; a
    # dimple under it for a fingernail
    ux0, ux1, uz0, uz1 = cx.usb
    uz0, uz1 = uz0 + DZ, uz1 + DZ
    abertura = cq.Workplane("XY").add(caixa(ux0, -2.0, uz0, ux1, 3.0, uz1)).edges("|Y").fillet(1.0).val()
    p["tampao"] = [s.intersect(abertura)]
    s = s.cut(abertura).cut(cq.Solid.makeSphere(2.0, pnt=cq.Vector((ux0 + ux1) / 2, -0.9, uz0 - 0.2)))
    # the level parting plane, a groove on it
    sulco = (ret_arred(-1, -1, W + 1, H + 1, R_PLANTA + 1, Z_PARTICAO - 0.2, Z_PARTICAO + 0.2)
             .cut(ret_arred(0.3, 0.3, W - 0.3, H - 0.3, R_PLANTA - 0.3, Z_PARTICAO - 0.3, Z_PARTICAO + 0.3)))
    s = s.cut(sulco)
    baixo = caixa(-5, -5, -5, W + 5, H + 5, Z_PARTICAO)
    concha, tampa = s.intersect(baixo), s.cut(baixo)
    # the window down to the glass, its edge chamfered
    jx0, jy0, jx1, jy1 = cx.janela
    tampa = tampa.cut(ret_arred(jx0, Y(jy1), jx1, Y(jy0), 1.0, VIDRO, T + 1))
    borda = [e for e in tampa.Edges() if e.BoundingBox().zmin > T - 0.001
             and jx0 - 0.2 < e.Center().x < jx1 + 0.2 and Y(jy1) - 0.2 < e.Center().y < Y(jy0) + 0.2]
    tampa = tampa.chamfer(0.5, None, borda)
    dx0, dy0, dx1, dy1 = cx.display
    p["display"] = [caixa(dx0, Y(dy1), VIDRO - C.DISPLAY_ESP, dx1, Y(dy0), VIDRO)]
    # the keys' membrane, over the three caps; the light sensor's window
    mx0, _my0, mx1, _my1 = cx.rebaixo_membrana
    ky = cx.capas[0][1]
    tampa = tampa.cut(ret_arred(mx0, Y(ky + 4.5), mx1, Y(ky - 3.5), 2.0, T - C.MEMBRANA_REBAIXO, T + 1))
    p["membrana"] = [ret_arred(mx0 + 0.15, Y(ky + 4.35), mx1 - 0.15, Y(ky - 3.35), 1.85,
                               T - C.MEMBRANA_REBAIXO, T - C.MEMBRANA_REBAIXO + C.MEMBRANA_ESP)]
    sx0, sy0, sx1, sy1 = cx.rebaixo_sensor
    scx, scy, zs = (sx0 + sx1) / 2, Y((sy0 + sy1) / 2), T - C.SENSOR_REBAIXO_ESP
    tampa = tampa.cut(cq.Solid.makeCylinder(C.SENSOR_REBAIXO / 2, 2.0, pnt=cq.Vector(scx, scy, zs)))
    tampa = tampa.cut(cq.Solid.makeCylinder(1.0, 0.31, pnt=cq.Vector(scx, scy, zs - 0.3)))
    p["cobertura"].append(cq.Solid.makeCylinder(C.SENSOR_REBAIXO / 2 - 0.1, C.SENSOR_REBAIXO_ESP, pnt=cq.Vector(scx, scy, zs)))
    p["sensor"] = [cq.Solid.makeCylinder(0.9, 0.3, pnt=cq.Vector(scx, scy, zs - 0.3))]
    # the facet: a low plateau, one part with the lid (powder needs no pins)
    fx0, fy0, fx1, fy1 = cx.faceta
    tampa = tampa.fuse(ret_arred(fx0, Y(fy1), fx1, Y(fy0), 2.5, T - 0.5, T + FACETA_SOBE)).clean()
    tampa = tampa.fillet(0.5, [e for e in tampa.Edges() if e.BoundingBox().zmin > T + FACETA_SOBE - 0.001])
    cx0, cy0, cx1, cy1 = cx.cobertura_faceta
    zc = T + FACETA_SOBE - C.COBERTURA_ESP
    tampa = tampa.cut(ret_arred(cx0, Y(cy1), cx1, Y(cy0), 1.5, zc, T + 3))
    p["cobertura"].append(ret_arred(cx0 + 0.1, Y(cy1) + 0.1, cx1 - 0.1, Y(cy0) - 0.1, 1.4, zc, zc + C.COBERTURA_ESP))
    mw, mh, e = C.MODULO_W, C.MODULO_H, C.COBERTURA_ESP
    for b in cx.bolsos_faceta:
        mxc, myc = (b[0] + b[2]) / 2, Y((b[1] + b[3]) / 2)
        tampa = tampa.cut(caixa(mxc - mw / 2 - 0.3, myc - mh / 2 - 0.3, zc - C.MODULO_ESP - 0.2,
                                mxc + mw / 2 + 0.3, myc + mh / 2 + 0.3, zc + 0.01))
        p["modulo"].append(caixa(mxc - mw / 2, myc - mh / 2, zc - C.MODULO_ESP, mxc + mw / 2, myc + mh / 2, zc - 0.02))
        p["barras"] += [caixa(mxc - mw / 2 + k * mw / 3 - 0.1, myc - mh / 2 + 0.4, zc - 0.03,
                              mxc - mw / 2 + k * mw / 3 + 0.1, myc + mh / 2 - 0.4, zc - 0.01) for k in (1, 2)]
    # the bevels' modules, under clear covers flush with the slope, as far
    # up it as make_caixa puts them (CHANFRO_DESLOC_MOD, for this bevel)
    s_lado = CHANFRO_LADO / LADO
    sm = s_lado / 2 + math.ceil((C.COBERTURA_ESP + C.MODULO_BOLSO + 0.5 * math.sqrt(2)
                                 + (mh + 2 * C.MODULO_TOL) / 2 - s_lado / 2) * 10) / 10
    meia = mh / 2 + C.MODULO_FOLGA_L + C.COBERTURA_FOLGA
    for lado, ya, yb in cx.modulos_chanfro:
        y0, y1 = Y(yb + C.COBERTURA_FOLGA), Y(ya - C.COBERTURA_FOLGA)
        yc = (y0 + y1) / 2
        tampa = tampa.cut(caixa_chanfro(lado, sm - meia, sm + meia, y0, y1, -e, 2.0))
        tampa = tampa.cut(caixa_chanfro(lado, sm - mh / 2 - 0.3, sm + mh / 2 + 0.3, yc - mw / 2 - 0.3, yc + mw / 2 + 0.3,
                                        -e - C.MODULO_ESP - 0.2, 0.01))
        p["cobertura"].append(caixa_chanfro(lado, sm - meia + 0.1, sm + meia - 0.1, y0 + 0.1, y1 - 0.1, -e, 0.0))
        p["modulo"].append(caixa_chanfro(lado, sm - mh / 2, sm + mh / 2, yc - mw / 2, yc + mw / 2, -e - C.MODULO_ESP, -e - 0.02))
        p["barras"] += [caixa_chanfro(lado, sm - mh / 2 + 0.4, sm + mh / 2 - 0.4, yc - mw / 2 + k * mw / 3 - 0.1,
                                      yc - mw / 2 + k * mw / 3 + 0.1, -e - 0.03, -e - 0.01) for k in (1, 2)]
    # underneath: the lid's four screws in their counterbores, the sound
    # and vent holes, the Garmin male
    for x, y in PARAFUSOS:
        concha = concha.cut(cq.Solid.makeCylinder(C.REBAIXO_M2[0] / 2, C.REBAIXO_M2[1] + 0.01, pnt=cq.Vector(x, y, -0.01)))
        cab = cq.Workplane("XY").add(cq.Solid.makeCylinder(2.0, 1.6, pnt=cq.Vector(x, y, 0.2))).faces("<Z").edges().fillet(0.5).val()
        p["parafuso"].append(cab.cut(caixa(x - 1.1, y - 0.25, 0.1, x + 1.1, y + 0.25, 0.9))
                             .cut(caixa(x - 0.25, y - 1.1, 0.1, x + 0.25, y + 1.1, 0.9)))
    for f in cx.furos_fundo:
        concha = concha.cut(cq.Solid.makeCylinder((f[2] - f[0]) / 2, 2.0, pnt=cq.Vector((f[0] + f[2]) / 2, Y((f[1] + f[3]) / 2), -0.5)))
    mx, my = MACHO["c"]
    abas = cq.Solid.makeCylinder(MACHO["d_abas"] / 2, SOLO - MACHO["pescoco"], pnt=cq.Vector(mx, my, -SOLO))
    abas = abas.intersect(caixa(mx - 20, my - MACHO["abas"] / 2, -SOLO - 1, mx + 20, my + MACHO["abas"] / 2, 0))
    macho = cq.Solid.makeCylinder(MACHO["d_pescoco"] / 2, SOLO + 0.5, pnt=cq.Vector(mx, my, -SOLO)).fuse(abas).clean()
    p["concha"], p["tampa"] = [concha.fuse(macho).clean()], [tampa]
    return p


# ------------------------------------------------------------------ picture
CORES = {"tampa": (C.COR_TAMPA, 1.0, 0.25), "concha": (C.COR_CAIXA, 1.0, 0.25),
         "cobertura": (C.COR_COBERTURA, 0.30, 0.9), "modulo": (C.COR_MODULO, 1.0, 0.6),
         "barras": ((0.72, 0.74, 0.78), 1.0, 0.5), "parafuso": ((0.62, 0.63, 0.66), 1.0, 0.7),
         "tampao": ((0.24, 0.24, 0.26), 1.0, 0.15), "display": ((0.1, 0.1, 0.12), 1.0, 0.2),
         "membrana": (C.COR_MEMBRANA, 1.0, 0.2), "sensor": ((0.05, 0.05, 0.06), 1.0, 0.5)}


def _tela(r: A.Render, cx, z: float) -> None:
    """The screen: a picture of the first ride page on the active area."""
    vtk = r.vtk
    jx0, jy0, jx1, jy1 = cx.janela
    src = vtk.vtkPlaneSource()
    src.SetOrigin(jx0, Y(jy1), z)
    src.SetPoint1(jx1, Y(jy1), z)
    src.SetPoint2(jx0, Y(jy0), z)
    rd = vtk.vtkPNGReader()
    rd.SetFileName(str(TELA))
    tx = vtk.vtkTexture()
    tx.SetInputConnection(rd.GetOutputPort())
    tx.InterpolateOn()
    tx.MipmapOn()
    m = vtk.vtkPolyDataMapper()
    m.SetInputConnection(src.GetOutputPort())
    a = vtk.vtkActor()
    a.SetMapper(m)
    a.SetTexture(tx)
    a.GetProperty().SetAmbient(0.55)
    a.GetProperty().SetDiffuse(0.5)
    r.ren.AddActor(a)


def _cena(objs: list, brilhos: list, cx, z_tela: float) -> A.Render:
    r = A.Render(objs, PW, PH)
    for a, b in zip(r.atores, brilhos):
        a.GetProperty().SetSpecular(b)
    _tela(r, cx, z_tela)
    return r


def _plano(m) -> tuple:
    """A make_caixa mesh (plan y down) in the printer's frame."""
    t, c = m.arrays()
    return np.stack([t[..., 0], H - t[..., 1], t[..., 2]], axis=-1), c


def cena_hoje(cx) -> A.Render:
    cob, mod = cx.coberturas_e_modulos_3d()
    malhas = (cx.concha(), cx.tampa(C.TAMPA_Z0), cx.teclas_3d(), cx.membrana_3d(), mod,
              cx.faceta_3d(), cx.tampao_3d(), cx.celula_e_display_3d())
    objs = [dict(shape=_plano(m), cor=None, opac=1.0) for m in malhas]
    objs.append(dict(shape=_plano(cob)[0], cor=C.COR_COBERTURA, opac=0.30))
    return _cena(objs, [0.25] * len(malhas) + [0.9], cx, C.DISPLAY_Z1 + 0.06)


def cena_conceito(cx, p: dict) -> tuple[A.Render, list]:
    objs, brilhos, concha = [], [], []
    for k, solidos in p.items():
        cor, op, br = CORES[k]
        for s in solidos:
            if k == "concha":
                concha.append(len(objs))
            objs.append(dict(shape=s, cor=cor, opac=op))
            brilhos.append(br)
    return _cena(objs, brilhos, cx, VIDRO + 0.01), concha


def olho(foco, az, el, dist):
    """The eye from azimuth (from -y, counter-clockwise from above) and elevation, degrees."""
    a, e = math.radians(az), math.radians(el)
    return (foco[0] + dist * math.sin(a) * math.cos(e), foco[1] - dist * math.cos(a) * math.cos(e),
            foco[2] + dist * math.sin(e))


def quadro(r: A.Render, foco, az, el, dist, titulo, legenda) -> Image.Image:
    n = len(r.atores)
    im = r.quadro([np.eye(4)] * n, [True] * n, olho(foco, az, el, dist), foco, (PW, PH))
    d = ImageDraw.Draw(im)
    try:
        f1, f2 = ImageFont.truetype("segoeuib.ttf", 30), ImageFont.truetype("segoeui.ttf", 22)
    except OSError:
        f1 = f2 = ImageFont.load_default()
    d.text((24, 16), titulo, fill=(25, 25, 32), font=f1)
    d.text((24, 56), legenda, fill=(70, 70, 80), font=f2)
    return im


def f2(v: float) -> str:
    """Two decimals, the second only when it counts, with a comma."""
    s = f"{v:.2f}"
    return (s[:-1] if s.endswith("0") else s).replace(".", ",")


def main() -> int:
    cx = C.Caixa(C.ler_placa())
    p = pecas(cx)
    hoje = cena_hoje(cx)
    novo, conchas = cena_conceito(cx, p)
    foco = (W / 2, H / 2, 7.0)
    q = [quadro(hoje, foco, 32, 34, 300, "Hoje",
                f"face a {f2(C.T_C)} mm e faceta até {f2(C.T_C + C.FACETA_ALT)}; cantos de raio {C.R_C:.0f}; "
                "chanfros que acabam em triângulo"),
         quadro(novo, foco, 32, 34, 300, "Conceito",
                f"face a {f2(T)} mm e faceta até {f2(T + FACETA_SOBE)}; cantos de raio {R_PLANTA:.0f}; chanfro contínuo; "
                f"vidro {f2(C.FITA_DISPLAY + LABIO)} abaixo da face"),
         quadro(novo, (W / 2, H / 2, 6.0), 62, 9, 300, "Conceito, de lado",
                f"cintura nivelada a {f2(Z_CINTURA)} mm; a partição num plano só, 1,5 mm abaixo dela")]
    for i in conchas:                       # the underside is dark: lighten it for its view
        novo.atores[i].GetProperty().SetColor(*(min(1.0, 2.1 * c) for c in C.COR_CAIXA))
    q.append(quadro(novo, (W / 2, H / 2, 5.0), 215, -38, 300, "Conceito, o verso",
                    f"macho Garmin {f2(SOLO)} mm abaixo do fundo (cotas a medir); parafusos embutidos"))
    out = Image.new("RGB", (2 * PW, 2 * PH), (255, 255, 255))
    for i, im in enumerate(q):
        out.paste(im, ((i % 2) * PW, (i // 2) * PH))
    d = ImageDraw.Draw(out)
    d.line((PW, 0, PW, 2 * PH), fill=(210, 210, 215), width=2)
    d.line((0, PH, 2 * PW, PH), fill=(210, 210, 215), width=2)
    out.save(SAIDA, optimize=True)
    print(f"  {SAIDA.relative_to(RAIZ)}: {out.size[0]} x {out.size[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
