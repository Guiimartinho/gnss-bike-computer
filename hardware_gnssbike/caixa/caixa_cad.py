"""The case as real solids: a dry run of the device assembled with every
part at its real size, the files to print, and the views.

make_caixa.py says where every feature of the case is. Since 2026-10-27
the shell and the lid are built here, as the rounded case the owner
approved that day: a ruled bevel round the top with rounds, the body less
its inside, split at one level parting plane, each feature added or cut as
a solid ('the rounded case'). The small parts (keys, membrane, covers,
modules) replay make_caixa's drawing code with each primitive made a
CadQuery solid (MalhaCQ). In it goes everything the device holds: the
board with every component's own body (kicad-cli's GLB, one node per
reference), the display, the AliExpress 705050 cell, the keys and their
membrane, the six solar modules and their covers, the TPU plug of the
USB-C, the external antenna's patch, the screws, and the mated plugs of
J102 and J103 and a USB-C cable's overmold, at the sizes of JST's assembly
layouts and of the USB-IF's overmold. Then, as the BC-250 case's dry run
does:

  CC1   every printed part is one closed solid
  CC2   the board's holes on the case's screw bosses (the board file's own
        H1 and H2, not the case's copy of them)
  CC3   every pair that meets: OCCT's exact distance, a clash being a shared
        volume or a body's vertex inside a solid
  CC4   the bevel modules: off the lid, solid behind each pocket, each
        cover's recess on the flat of the slope, clear of the rounds
  CC5   the connectors mated: the USB-C cable home, the battery's and the
        panels' plugs with their wires, the display's tails folded home
  CC6   the screws: how much bites, their heads, the screwdriver's way in
  CC7   the assembly in its order, each part brought down onto the ones
        before it without passing through any
  CC8   the light: the LEDs' and the light sensor's windows over them
  CC9   the seals: the glue lands of the covers, the membrane, the sensor's
        disk and the USB-C plug's press fit
  CC10  printing: the shell and the lid in powder (no closed void), the
        small parts' overhangs in the orientation they print in
  CC11  each part on a printer's bed
  CC12  every STL written is watertight: each edge in exactly two faces
  CC13  the display's two tails: their reach folded in a C, and the room the fold takes
  CC14  every fit at its worst: the print 0,1 off a side and each bought part at its limit
  CC15  the solar harness, closed: its wires, splices and slack clear of everything but the lid and J103
  CC16  the closed case is sealed: the outside air, voxelised, gets in nowhere but at the seals' joints

A rule on the case stops the print files; a rule on the board (a plug that
lands on a component) is reported apart, for the board's next revision.
Only when every case rule passes are the files written: each printed part
as STEP and STL, lying as it prints, and the outlines of the parts cut
from film or sheet as DXF. The three views of the case (open, from above,
exploded) are rendered from the solids at the end, whatever the rules say;
the assembly in pictures and the animation are animacao.py's, which builds
on this module.

The frame: make_caixa.py works in the board's plan, y down and z up, a
mirror image of the real thing. Here every point goes to (x, H_C - y, z):
right-handed, the USB-C end at y = 0, the case seen from above.

It needs CadQuery 2.x (the owner's .venv-cad); make_caixa.py imports
PyMuPDF only for its PDF, so a stand-in module takes its place here.

    <venv-cad>/python -I hardware_gnssbike/caixa/caixa_cad.py              # the rules, then the files
"""
from __future__ import annotations

import fnmatch
import functools
import math
import pathlib
import sys
import time
import types

sys.modules.setdefault("fitz", types.ModuleType("fitz"))

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq  # noqa: E402
import numpy as np  # noqa: E402
from OCP.BRep import BRep_Builder  # noqa: E402
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon  # noqa: E402
from OCP.BRepClass3d import BRepClass3d_SolidClassifier  # noqa: E402
from OCP.BRepExtrema import BRepExtrema_DistShapeShape  # noqa: E402
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections  # noqa: E402
from OCP.gp import gp_Pnt  # noqa: E402
from OCP.TopAbs import TopAbs_IN  # noqa: E402
from OCP.TopoDS import TopoDS_Compound  # noqa: E402

import make_caixa as C  # noqa: E402

EPS = 1e-6
IMG = C.IMG / "montagem"


# ------------------------------------------------------- the case as solids
def plano(x: float, y: float, z: float = 0.0) -> cq.Vector:
    """The drawing's plan (y down) to the printer's frame (y up)."""
    return cq.Vector(x, C.H_C - y, z)


def _extrudir(wire: cq.Wire, vec: cq.Vector) -> cq.Solid:
    """A planar wire swept along vec, its face turned to face vec first:
    a face turned the other way sweeps into an inside-out solid."""
    face = cq.Face.makeFromWires(wire)
    if face.normalAt().dot(vec) < 0:
        face = cq.Face(face.wrapped.Reversed())
    return cq.Solid.extrudeLinear(face, vec)


def _prisma(pts, z0: float, z1: float) -> cq.Solid | None:
    """A plan polygon extruded from z0 to z1, or None when it is flat."""
    lim = [p for i, p in enumerate(pts) if i == 0 or (abs(p[0] - pts[i - 1][0]) > EPS
                                                    or abs(p[1] - pts[i - 1][1]) > EPS)]
    if len(lim) > 1 and abs(lim[0][0] - lim[-1][0]) < EPS and abs(lim[0][1] - lim[-1][1]) < EPS:
        lim.pop()
    if len(lim) < 3 or z1 - z0 < EPS:
        return None
    area = sum(lim[i][0] * lim[(i + 1) % len(lim)][1] - lim[(i + 1) % len(lim)][0] * lim[i][1]
               for i in range(len(lim)))
    if abs(area) < 1e-9:
        return None
    wire = cq.Wire.makePolygon([plano(x, y, z0) for x, y in lim], close=True)
    return _extrudir(wire, cq.Vector(0, 0, z1 - z0))


class MalhaCQ:
    """make_caixa.Malha with solids in place of triangles: the same calls,
    one solid per primitive, joined at the end."""

    # every polygon that crosses itself, with where it is: make_caixa's
    # ear clipping turns one into stray triangles without a word
    avisos: list[str] = []

    def __init__(self):
        self.solidos: list[cq.Solid] = []
        self.tris: list = []        # what Malha callers concatenate; unused
        self.cols: list = []

    def _mais(self, s):
        if s is None:
            return
        if not s.isValid():
            bb = s.BoundingBox()
            MalhaCQ.avisos.append(f"poligono que cruza a si mesmo em x {bb.xmin:.2f}-{bb.xmax:.2f}, "
                                  f"y {bb.ymin:.2f}-{bb.ymax:.2f}, z {bb.zmin:.2f}-{bb.zmax:.2f}")
            return
        self.solidos.append(s)

    def tri(self, a, b, c, cor):
        raise NotImplementedError("a loose triangle is not a solid")

    def quad(self, a, b, c, d, cor):
        raise NotImplementedError("a loose quad is not a solid")

    def caixa(self, x0, y0, z0, x1, y1, z1, cor):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        z0, z1 = sorted((z0, z1))
        if x1 - x0 < EPS or y1 - y0 < EPS or z1 - z0 < EPS:
            return
        self._mais(cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, pnt=plano(x0, y1, z0)))

    def extrusao(self, pts, z0, z1, cor):
        self._mais(_prisma(list(pts), z0, z1))

    def anel(self, fora, dentro, z0, z1, cor, so_segmentos=None):
        n = len(fora)
        for k in (range(n) if so_segmentos is None else so_segmentos):
            quad = [fora[k], fora[(k + 1) % n], dentro[(k + 1) % n], dentro[k]]
            self._mais(_prisma(quad, z0, z1))

    def placa_com_furos(self, x0, y0, x1, y1, z0, z1, furos, cor):
        if x1 - x0 < EPS or y1 - y0 < EPS or z1 - z0 < EPS:
            return
        placa = cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, pnt=plano(x0, y1, z0))
        cortes = []
        for f in furos:
            fx0, fy0, fx1, fy1 = max(f[0], x0), max(f[1], y0), min(f[2], x1), min(f[3], y1)
            if fx1 - fx0 > EPS and fy1 - fy0 > EPS:
                cortes.append(cq.Solid.makeBox(fx1 - fx0, fy1 - fy0, z1 - z0 + 0.2,
                                               pnt=plano(fx0, fy1, z0 - 0.1)))
        if cortes:
            placa = placa.cut(*cortes)
        self._mais(placa)

    def prisma_yz(self, poligono_xz, y0, y1, cor):
        y0, y1 = sorted((y0, y1))
        pts = [(x, z) for x, z in poligono_xz]
        if len(pts) < 3 or y1 - y0 < EPS:
            return
        wire = cq.Wire.makePolygon([cq.Vector(x, C.H_C - y1, z) for x, z in pts], close=True)
        self._mais(_extrudir(wire, cq.Vector(0, y1 - y0, 0)))

    def prisma_xz(self, poligono_yz, x0, x1, cor):
        x0, x1 = sorted((x0, x1))
        pts = [(y, z) for y, z in poligono_yz]
        if len(pts) < 3 or x1 - x0 < EPS:
            return
        wire = cq.Wire.makePolygon([cq.Vector(x0, C.H_C - y, z) for y, z in pts], close=True)
        self._mais(_extrudir(wire, cq.Vector(x1 - x0, 0, 0)))

    def cilindro(self, cx, cy, r, z0, z1, cor, r_furo=0.0, n=12):
        # a true circle, not make_caixa's 12-gon: the screw cuts its own
        # thread in the hole, and a polygon's flats are a smaller hole
        p = plano(cx, cy, z0)
        s = cq.Solid.makeCylinder(r, z1 - z0, p, cq.Vector(0, 0, 1))
        if r_furo > 0:
            s = s.cut(cq.Solid.makeCylinder(r_furo, z1 - z0 + 0.2, p - cq.Vector(0, 0, 0.1),
                                            cq.Vector(0, 0, 1)))
        self._mais(s)

    def arrays(self):
        raise NotImplementedError("solids, not triangles")

    def solido(self, tol: float = 1e-4) -> cq.Shape:
        """Every primitive fused into one shape (the touching faces of the
        boxes merged away)."""
        if not self.solidos:
            raise ValueError("nada desenhado")
        if len(self.solidos) == 1:
            return self.solidos[0].clean()
        return self.solidos[0].fuse(*self.solidos[1:], tol=tol).clean()


def _prisma_xz(pol, y0: float, y1: float) -> cq.Solid:
    """A polygon in make_caixa's (x, z) section swept over a y span."""
    y0, y1 = sorted((y0, y1))
    wire = cq.Wire.makePolygon([cq.Vector(x, C.H_C - y1, z) for x, z in pol], close=True)
    return _extrudir(wire, cq.Vector(0, y1 - y0, 0))


# ------------------------------------------------------- the rounded case
# Since 2026-10-27 (part 12 of 12-revisao-da-caixa.md, the concept the owner
# approved that day) the shell and the lid are the case's outer body less its
# inside, split at one level parting plane, each feature added or cut as a
# solid: a ruled bevel with rounds is nothing a pile of boxes can draw.
# make_caixa.Caixa still says where everything is.
LADO = math.sqrt(0.5)


def _arco(c, r, a0, a1):
    """Mid and end points of an arc about c from angle a0 to a1 (degrees)."""
    am, ae = math.radians((a0 + a1) / 2), math.radians(a1)
    return ((c[0] + r * math.cos(am), c[1] + r * math.sin(am)),
            (c[0] + r * math.cos(ae), c[1] + r * math.sin(ae)))


def contorno(xl: float, xf: float, ye: float, ra: float, rb: float, z: float) -> cq.Wire:
    """A cross-section of the case at height z, in the printer's frame: 14
    edges counter-clockwise from the USB-C end, so that any two make a ruled
    loft edge by edge. The long sides xl in from the case's sides where the
    modules are and xf in beside the facet, an S of two arcs between them
    (two straight edges when xl = xf); both ends ye in; the corners of
    radius ra at the far end and rb at the USB-C end."""
    W, H = C.W_C, C.H_C
    y1, y2 = H - C.TRANS[0], H - C.TRANS[1]
    ya, yb = H - ye, ye
    curva = abs(xl - xf) > 1e-6
    if curva:
        th = 2 * math.degrees(math.atan2(xl - xf, y1 - y2))
        rs = (y1 - y2) / (2 * math.sin(math.radians(th)))
    w = cq.Workplane("XY", origin=(0, 0, z)).moveTo(xf + rb, yb).lineTo(W - xf - rb, yb)
    m, e = _arco((W - xf - rb, yb + rb), rb, -90, 0)
    w = w.threePointArc(m, e).lineTo(W - xf, y2)
    if curva:
        m, e = _arco((W - xf - rs, y2), rs, 0, th)
        w = w.threePointArc(m, e)
        m, e = _arco((W - xl + rs, y1), rs, 180 + th, 180)
        w = w.threePointArc(m, e)
    else:
        w = w.lineTo(W - xf, (y1 + y2) / 2).lineTo(W - xl, y1)
    w = w.lineTo(W - xl, ya - ra)
    m, e = _arco((W - xl - ra, ya - ra), ra, 0, 90)
    w = w.threePointArc(m, e).lineTo(xl + ra, ya)
    m, e = _arco((xl + ra, ya - ra), ra, 90, 180)
    w = w.threePointArc(m, e).lineTo(xl, y1)
    if curva:
        m, e = _arco((xl - rs, y1), rs, 0, -th)
        w = w.threePointArc(m, e)
        m, e = _arco((xf + rs, y2), rs, 180 - th, 180)
        w = w.threePointArc(m, e)
    else:
        w = w.lineTo(xl, (y1 + y2) / 2).lineTo(xf, y2)
    w = w.lineTo(xf, yb + rb)
    m, e = _arco((xf + rb, yb + rb), rb, 180, 270)
    return w.threePointArc(m, e).close().val()


def _secao(p: dict, z: float) -> cq.Wire:
    return contorno(p["xl"], p["xf"], p["ye"], p["ra"], p["rb"], z)


def _loft(secoes: list) -> cq.Solid:
    """A ruled loft through wires, edge by edge."""
    ts = BRepOffsetAPI_ThruSections(True, True, 1e-6)
    ts.CheckCompatibility(False)
    for w in secoes:
        ts.AddWire(w.wrapped)
    ts.Build()
    return cq.Solid(ts.Shape())


@functools.lru_cache(maxsize=1)
def corpo() -> cq.Solid:
    """The closed case's outside: the plan up to the bevel's foot (its
    corners R_C at the far end, R_C_USB at the USB-C end since 2026-12-09),
    the ruled bevel up to the top face, and the rounds (the floor's edge, the
    foot's, then the top edge's)."""
    zc, t = C.Z_CINTURA, C.T_C
    base = cq.Workplane("XY").add(_extrudir(_secao(C.secao_fora(0.0), 0.0), cq.Vector(0, 0, zc)))
    base = base.edges("<Z").fillet(C.R_FUNDO).val()
    s = base.fuse(_loft([_secao(C.secao_fora(zc), zc), _secao(C.secao_fora(t), t)])).clean()
    pe = [e for e in s.Edges() if abs(e.BoundingBox().zmin - zc) < 0.01 and abs(e.BoundingBox().zmax - zc) < 0.01]
    s = s.fillet(C.R_PE_CHANFRO, pe)
    return s.fillet(C.R_ARESTA, [e for e in s.Edges() if e.BoundingBox().zmin > t - 0.001])


def _prisma_w(fora: cq.Wire, z0: float, z1: float, dentro: cq.Wire | None = None) -> cq.Solid:
    """A plan wire at z 0 (less an inner one) as a solid from z0 to z1."""
    f = cq.Face.makeFromWires(fora, [dentro] if dentro is not None else [])
    if f.normalAt().z < 0:
        f = cq.Face(f.wrapped.Reversed())
    return cq.Solid.extrudeLinear(f.translate(cq.Vector(0, 0, z0)), cq.Vector(0, 0, z1 - z0))


def _offset(w: cq.Wire, d: float) -> cq.Wire:
    """A closed plan wire moved d outward (d < 0: inward), corners round."""
    return max(w.offset2D(d, "arc"), key=lambda x: cq.Face.makeFromWires(x).Area())


def caminho_junta(fora: cq.Wire, torres, r_torres, fora_da_junta, centro) -> cq.Wire:
    """The groove's middle, for the case and for cupons.py's coupon: CANAL_CENTRO
    in from the skin `fora`, swinging in round each tower outside the seal
    (pocket radius in r_torres) so that the groove keeps TORRE_PAREDE off the
    pocket; `centro`, the plan's middle, tells which way each corner lies."""
    sk = cq.Sketch().face(_offset(fora, -C.CANAL_CENTRO))
    for (tx, ty), r, fora_ in zip(torres, r_torres, fora_da_junta):
        if not fora_:
            continue
        sk = sk.push([(tx, ty)]).circle(r + C.TORRE_PAREDE + C.CANAL_LARG / 2, mode="s")
        # past the tower, out to beyond the corner: else a sliver of the
        # corner stays outside the bite, cut off from the rest
        sx, sy = math.copysign(1.0, tx - centro[0]), math.copysign(1.0, ty - centro[1])
        sk = sk.push([(tx + sx * 10.0, ty + sy * 10.0)]).rect(20.0, 20.0, mode="s")
    faces = sk._faces.Faces()
    assert len(faces) == 1, f"the groove's path came out in {len(faces)} pieces"
    # where the path leaves a side for a tower's swing, the two meet in a spur
    # 35 degrees wide: an opening (in, then out) rounds it to CURVA_JUNTA
    return _offset(_offset(faces[0].outerWire(), -C.CURVA_JUNTA), C.CURVA_JUNTA)


@functools.lru_cache(maxsize=1)
def junta() -> dict:
    """The seal's outlines (items 8 and 9 of 2026-12-09), plan wires in the
    printer's frame at z 0, drawn as cupons.py draws them on the coupons:
    the skin; the groove's middle CANAL_CENTRO in from it, swinging in round
    each tower outside the seal so that the groove keeps TORRE_PAREDE off
    the tower's pocket (not round TORRE_VEDADA, inside it since 2026-12-10);
    and the bands offset from that middle. Each tower's pocket radius in
    r_torres, and fora_da_junta tells the towers outside the seal."""
    fora = contorno(0.0, 0.0, 0.0, C.R_C, C.R_C_USB, 0.0)
    r_torres = [d / 2 + C.TORRE_FOLGA for d in C.BOSSAS_TAMPA_D]
    torres = [(p.x, p.y) for p in (plano(x, y) for x, y in C.PARAFUSO_TAMPA)]
    fora_da_junta = [i != C.TORRE_VEDADA for i in range(len(torres))]
    meio = caminho_junta(fora, torres, r_torres, fora_da_junta, (C.W_C / 2, C.H_C / 2))
    return {"fora": fora, "meio": meio, "r_torres": r_torres, "torres": torres, "fora_da_junta": fora_da_junta,
            "canal_fora": _offset(meio, C.CANAL_LARG / 2), "canal_dentro": _offset(meio, -C.CANAL_LARG / 2),
            "borda": _offset(meio, -(C.CANAL_LARG / 2 + C.CANAL_PAREDE)),
            "ressalto_fora": _offset(meio, C.RESSALTO_LARG / 2),
            "ressalto_dentro": _offset(meio, -C.RESSALTO_LARG / 2),
            "espuma_fora": _offset(meio, C.ESPUMA_JUNTA_LARG / 2),
            "espuma_dentro": _offset(meio, -C.ESPUMA_JUNTA_LARG / 2)}


def cavidades(cx) -> tuple[cq.Solid, cq.Solid]:
    """The shell's inside: since 2026-12-09 the seal's inner rim, from the
    floor up past the parting plane (until then the plan less PAREDE). The
    lid's: a ruled loft through its sections from under the parting plane,
    at the bevel's foot, where the long sides turn upright by the glass (when
    they do under the plate) and at the plate's underside."""
    concha = _prisma_w(junta()["borda"], C.FUNDO, C.Z_PARTICAO + 1.0)
    zs = [C.Z_PARTICAO - 1.0, C.Z_PARTICAO, C.Z_CINTURA, cx.z_vertical(), C.TAMPA_Z0]
    zs = [z for i, z in enumerate(zs) if i == 0 or z > zs[i - 1] + 1e-6]
    return concha, _loft([_secao(cx.secao_dentro(z), z) for z in zs])


def _cilindro(x: float, y: float, r: float, z0: float, z1: float) -> cq.Solid:
    """A cylinder at a plan point, from z0 to z1."""
    return cq.Solid.makeCylinder(r, z1 - z0, plano(x, y, z0), cq.Vector(0, 0, 1))


def ret_arred(x0, y0, x1, y1, r, z0, z1) -> cq.Solid:
    """A rectangle given in the plan, its upright edges rounded, z0 to z1."""
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    return (cq.Workplane("XY", origin=(0, 0, z0)).center((x0 + x1) / 2, C.H_C - (y0 + y1) / 2)
            .rect(x1 - x0, y1 - y0).extrude(z1 - z0).edges("|Z").fillet(r).val())


def _uniao(ss: list) -> cq.Shape:
    return ss[0].fuse(*ss[1:]).clean() if len(ss) > 1 else ss[0]


def sulco() -> cq.Solid:
    """The groove that marks the parting line all round."""
    fundo, alto = C.SULCO
    z0 = C.Z_PARTICAO - alto / 2
    fora_ = dict(xl=-1.0, xf=-1.0, ye=-1.0, ra=C.R_C + 1.0, rb=C.R_C_USB + 1.0)
    dentro_ = dict(xl=fundo, xf=fundo, ye=fundo, ra=C.R_C - fundo, rb=C.R_C_USB - fundo)
    return _extrudir(_secao(fora_, z0), cq.Vector(0, 0, alto)).cut(
        _extrudir(_secao(dentro_, z0 - 0.1), cq.Vector(0, 0, alto + 0.2)))


def abertura_usb(cx, folga: float = 0.0) -> cq.Solid:
    """The USB-C opening (folga more a side), its corners rounded: from
    outside the case to past the lid's end wall."""
    ux0, ux1, uz0, uz1 = cx.usb
    b = cq.Solid.makeBox(ux1 - ux0 + 2 * folga, 6.0, uz1 - uz0 + 2 * folga,
                         pnt=cq.Vector(ux0 - folga, -2.0, uz0 - folga))
    return cq.Workplane("XY").add(b).edges("|Y").fillet(C.R_ABERTURA + folga).val()


def _retangulo(x0, y0, x1, y1, r, z) -> cq.Wire:
    """A rounded rectangle in the printer's frame at height z, 8 edges."""
    w = cq.Workplane("XY", origin=(0, 0, z)).moveTo(x0 + r, y0).lineTo(x1 - r, y0)
    m, e = _arco((x1 - r, y0 + r), r, -90, 0)
    w = w.threePointArc(m, e).lineTo(x1, y1 - r)
    m, e = _arco((x1 - r, y1 - r), r, 0, 90)
    w = w.threePointArc(m, e).lineTo(x0 + r, y1)
    m, e = _arco((x0 + r, y1 - r), r, 90, 180)
    w = w.threePointArc(m, e).lineTo(x0, y0 + r)
    m, e = _arco((x0 + r, y0 + r), r, 180, 270)
    return w.threePointArc(m, e).close().val()


def garmin_cq() -> cq.Shape:
    """The quarter-turn male under the floor (item 10), on the plan's
    middle: its neck GARMIN_PESCOCO across from the floor down GARMIN_ALTURA,
    the two tabs along x at its tip, GARMIN_PONTA tip to tip and GARMIN_ABA
    thick, and an arrow toward the far end engraved in its face. cupons.py
    prints the same male in twelve sizes; the one that turns home firm in
    the owner's mount sets GARMIN_PONTA and GARMIN_ABA."""
    x, y, z0 = C.W_C / 2, C.H_C / 2, -C.GARMIN_ALTURA
    pescoco = cq.Solid.makeCylinder(C.GARMIN_PESCOCO / 2, C.GARMIN_ALTURA + 0.01, cq.Vector(x, y, z0))
    abas_2d = (cq.Sketch().circle(C.GARMIN_PONTA / 2).rect(C.GARMIN_PONTA + 2, C.GARMIN_ABA_LARG, mode="i")
               .reset().vertices().fillet(C.GARMIN_RAIO_ABA))
    abas = cq.Solid.extrudeLinear(abas_2d._faces.Faces()[0], cq.Vector(0, 0, C.GARMIN_ABA))
    seta = cq.Solid.extrudeLinear(cq.Face.makeFromWires(cq.Wire.makePolygon(
        [cq.Vector(0, 8.0, 0), cq.Vector(-2.2, 4.0, 0), cq.Vector(2.2, 4.0, 0)], close=True)),
        cq.Vector(0, 0, 0.4))
    macho = pescoco.fuse(abas.translate(cq.Vector(x, y, z0))).clean()
    return macho.cut(seta.translate(cq.Vector(x, y, z0 - 0.01))).clean()


def concha_cq(cx, s: cq.Solid, cav: cq.Solid) -> cq.Shape:
    """The shell, a tray under the parting plane: the body less the seal's
    inside; the board's bosses and posts, the cell's rib at the far end, the
    antenna's cradle, the floor thick round the strap's pocket and the
    Garmin male added; the groove for the foam and its inner wall's step, a
    tower's pocket round each of the lid's bosses with the screw's hole and
    counterbore, the floor's holes with the ePTFE patches' recesses, the
    strap's slot and pocket and the parting groove cut."""
    j = junta()
    zp = C.Z_PARTICAO
    out = s.intersect(caixa_xyz((-5, -5, -5), (C.W_C + 5, C.H_C + 5, zp))).cut(cav)
    # the groove, and its inner wall BORDA_INTERNA_BAIXA under the stop, cut
    # before the bosses go on: the board's boss by the USB-C end stands
    # 0,15 off the groove and over the step
    out = out.cut(_prisma_w(j["canal_fora"], zp - C.CANAL_PROF, zp + 1.0, j["canal_dentro"]),
                  _prisma_w(j["canal_dentro"], zp - C.BORDA_INTERNA_BAIXA, zp + 1.0, j["borda"])).clean()
    mais, menos = [], []
    for x, y in cx.bossas_placa:
        mais.append(_cilindro(x, y, C.BOSSA_PLACA_D / 2, C.FUNDO - 0.01, C.PLACA_Z0))
        menos.append(_cilindro(x, y, C.BOSSA_FURO / 2, C.FUNDO, C.PLACA_Z0 + 0.1))
    for x, y in cx.pilares:
        mais.append(_cilindro(x, y, C.PILAR_D / 2, C.FUNDO - 0.01, C.PLACA_Z0))
    for x0, y0, x1, y1 in cx.nervuras:
        mais.append(caixote(x0, y0, C.FUNDO - 0.01, x1, y1, C.FUNDO + 5.0))
    # the cradle: two ribs as tall as the patch's slot, a low lip behind
    for i, (x0, y0, x1, y1) in enumerate(cx.nervuras_berco):
        mais.append(caixote(x0, y0, C.FUNDO - 0.01, x1, y1, cx.berco[5] if i < 2 else C.FUNDO + 3.0))
    ax, ay = cx.fenda_alca
    tw, tl, te = C.ALCA_T
    mais.append(caixote(ax - tw / 2 - 1.2, ay - tl / 2 - 1.2, C.FUNDO - 0.01, ax + tw / 2 + 1.2, ay + tl / 2 + 1.2,
                        C.FUNDO + C.ALCA_PISO))
    mais.append(garmin_cq())
    # the tower inside the seal stands in the cavity: its wall up to the step,
    # kept inside the groove
    for (x, y), r, fora_ in zip(C.PARAFUSO_TAMPA, j["r_torres"], j["fora_da_junta"]):
        if not fora_:
            mais.append(_cilindro(x, y, r + C.TORRE_PAREDE, C.FUNDO - 0.01, zp - C.BORDA_INTERNA_BAIXA)
                        .intersect(_prisma_w(j["canal_dentro"], C.FUNDO - 0.02, zp)))
    out = out.fuse(*mais).clean()
    for (x, y), r in zip(C.PARAFUSO_TAMPA, j["r_torres"]):
        menos.append(_cilindro(x, y, r, C.FUNDO + C.PE_BOSSA, zp + 1.0))
        menos.append(_cilindro(x, y, C.FURO_M2 / 2, -1.0, C.FUNDO + C.PE_BOSSA + 0.1))
        menos.append(_cilindro(x, y, C.REBAIXO_M2[0] / 2, -1.0, C.REBAIXO_M2[1]))
    for x0, y0, x1, y1 in cx.furos_fundo:
        menos.append(caixote(x0, y0, -1.0, x1, y1, C.FUNDO + 0.1))
    for _nome, _furos, (x0, y0, x1, y1) in cx.respiros:
        menos.append(caixote(x0, y0, C.FUNDO - C.RESPIRO_REBAIXO, x1, y1, C.FUNDO + 0.1))
    # the strap's slot through the floor, and the closed pocket over it the
    # T is pushed into: it opens only outside
    fw, fl = C.FENDA_ALCA
    menos.append(caixote(ax - fw / 2, ay - fl / 2, -1.0, ax + fw / 2, ay + fl / 2, C.ALCA_Z0 + 0.01))
    menos.append(caixote(ax - tw / 2 - 0.2, ay - tl / 2 - 0.2, C.ALCA_Z0, ax + tw / 2 + 0.2, ay + tl / 2 + 0.2,
                         C.ALCA_Z0 + te + 0.2))
    menos.append(sulco())
    return out.cut(*menos).clean()


def tampa_cq(cx, s: cq.Solid, cav: cq.Solid) -> cq.Shape:
    """The lid, a deep cap over the parting plane: the body less its inside;
    the ledge that lands on the shell's outer lip and the tongue under it,
    the screws' bosses down the towers, the display's tabs, the keypad
    frame's two bosses and the facet's pocket floor added; the window, the
    lens's recess, the keys' and the keypad windows' holes, the facet's cover
    recess, pockets and wire slots, the USB-C opening, the screws' blind
    holes and the parting groove cut."""
    W, H, T = C.W_C, C.H_C, C.T_C
    j = junta()
    zp = C.Z_PARTICAO
    out = s.intersect(caixa_xyz((-5, -5, zp), (W + 5, H + 5, T + 5))).cut(cav)
    zb = C.FUNDO + C.PE_BOSSA + C.VAO_BOSSA
    mais = [_cilindro(x, y, d / 2, zb, T + 1.0).intersect(s) for (x, y), d in zip(C.PARAFUSO_TAMPA, C.BOSSAS_TAMPA_D)]
    # the ledge over the groove, to the tongue's inner face (since 2026-12-10;
    # until then to the groove's inner edge, 0,4 more under the board)
    mais.append(_prisma_w(_offset(j["fora"], 1.0), zp, zp + C.DEGRAU_TAMPA, j["ressalto_dentro"]).intersect(s))
    mais.append(_prisma_w(j["ressalto_fora"], zp - C.RESSALTO_ALT, zp + 0.01, j["ressalto_dentro"]))
    m = MalhaCQ()
    for eixo, a, b, perfil in cx.abas_tela:
        (m.prisma_yz if eixo == "y" else m.prisma_xz)(perfil, a, b, None)
    mais += m.solidos
    for x, y in cx.parafusos_quadro:
        mais.append(_cilindro(x, y, C.BOSSA_QUADRO_D / 2, C.Z_ORELHA1, C.TAMPA_Z0 + 0.01).intersect(s))
    topo = T + C.FACETA_SOBE
    z_bolso = topo - C.COBERTURA_ESP - C.MODULO_BOLSO
    cf = cx.cobertura_faceta
    mais.append(caixote(cf[0], cf[1], z_bolso - C.FACETA_FUNDO, cf[2], cf[3], C.TAMPA_Z0 + 0.01))
    out = out.fuse(*mais).clean()
    menos = []
    jx0, jy0, jx1, jy1 = cx.janela
    menos.append(ret_arred(jx0, jy0, jx1, jy1, 1.0, C.TAMPA_Z0 - 1.0, T + 1.0))
    lx0, ly0, lx1, ly1 = cx.rebaixo_lente
    menos.append(ret_arred(lx0, ly0, lx1, ly1, C.LENTE_R + C.LENTE_FOLGA, T - C.LENTE_REBAIXO, T + 1.0))
    for f in cx.furos_teclas:
        menos.append(ret_arred(*f, C.TECLA_RAIO + C.TECLA_FOLGA_FURO, C.TAMPA_Z0 - 1.0, T + 1.0))
    for x, y, d in cx.janelas.values():
        menos.append(_cilindro(x, y, d / 2 + C.JANELA_FOLGA, C.TAMPA_Z0 - 1.0, T + 1.0))
    menos.append(caixote(cf[0], cf[1], topo - C.COBERTURA_ESP, cf[2], cf[3], topo + 1.0))
    for b in cx.bolsos_faceta:
        menos.append(caixote(b[0], b[1], z_bolso, b[2], b[3], topo - C.COBERTURA_ESP + 0.01))
    for f in cx.furos_fio:
        menos.append(caixote(f[0], f[1], z_bolso - C.FACETA_FUNDO - 1.0, f[2], f[3], z_bolso + 0.01))
    menos.append(abertura_usb(cx))
    for x, y in C.PARAFUSO_TAMPA:
        menos.append(_cilindro(x, y, C.BOSSA_FURO / 2, zb - 0.1, zb + C.FURO_CEGO_TAMPA))
    for x, y in cx.parafusos_quadro:
        menos.append(_cilindro(x, y, C.BOSSA_QUADRO_FURO / 2, C.Z_ORELHA1 - 0.1, C.Z_ORELHA1 + C.FURO_QUADRO))
    menos.append(sulco())
    return out.cut(*menos).clean()


def _alca(cx, plana: bool) -> cq.Shape:
    """The plug's strap, ALCA_LARG x ALCA_ESP, and its T head. In place it
    runs from the plug's lower edge down the end wall, round the floor's
    edge, under the floor to the slot, up through it into the pocket; flat
    (as printed, the plug's face on the bed) it runs on down from the plug's
    lower edge in the face's plane, as long, the T at its end."""
    ux0, ux1, uz0, _uz1 = cx.usb
    x = (ux0 + ux1) / 2
    w, e = C.ALCA_LARG, C.ALCA_ESP
    tw, tl, te = C.ALCA_T
    r = C.R_FUNDO
    ya = C.ALCA_Y                                      # the slot's middle, printer y
    if plana:
        comp = (uz0 - r) + math.pi / 2 * (r + e / 2) + (ya - r) + C.ALCA_Z0 + e
        fita = caixa_xyz((x - w / 2, 0.0, uz0 - comp), (x + w / 2, e, uz0 + 0.5))
        cabeca = caixa_xyz((x - tw / 2, 0.0, uz0 - comp - tl), (x + tw / 2, te, uz0 - comp + 0.01))
        return fita.fuse(cabeca).clean()
    desce = caixa_xyz((x - w / 2, -e, r), (x + w / 2, 0.0, uz0 + 0.5))
    canto = caixa_xyz((x - w / 2, -e, -e), (x + w / 2, r, r)).cut(corpo())
    baixo = caixa_xyz((x - w / 2, r - 0.01, -e), (x + w / 2, ya + e / 2, 0.0))
    sobe = caixa_xyz((x - w / 2, ya - e / 2, -e), (x + w / 2, ya + e / 2, C.ALCA_Z0 + 0.01))
    cabeca = caixa_xyz((x - tw / 2, ya - tl / 2, C.ALCA_Z0), (x + tw / 2, ya + tl / 2, C.ALCA_Z0 + te))
    return _uniao([desce, canto, baixo, sobe, cabeca])


def faixas_tampao() -> list[cq.Solid]:
    """Per rib of the plug, the band of the wall it lies in: TAMPAO_ANEL[1]
    wide at its depth TAMPAO_ANEIS behind the face, the face's profile at
    the USB-C end (upright under the bevel's foot, leaning in over it)
    shifted in. Since 2026-12-10; until then the body less itself moved, a
    boolean of coplanar faces that left each rib a sleeve 3,9 long."""
    larg = C.TAMPAO_ANEL[1]
    zs = (C.Z_PARTICAO, C.Z_CINTURA, C.T_C)
    out = []
    for d in C.TAMPAO_ANEIS:
        perfil = [(C.secao_fora(z)["ye"] + d - larg / 2, z) for z in zs]
        perfil += [(C.secao_fora(z)["ye"] + d + larg / 2, z) for z in reversed(zs)]
        w = cq.Wire.makePolygon([cq.Vector(-1.0, y, z) for y, z in perfil], close=True)
        out.append(_extrudir(w, cq.Vector(C.W_C + 2.0, 0.0, 0.0)))
    return out


def aneis_tampao(cx, parede: cq.Shape) -> list[cq.Shape]:
    """The plug's two ribs, each TAMPAO_ANEL proud of the opening's walls,
    in the wall at its depth TAMPAO_ANEIS behind the face: the face leans in
    over the opening's top (the end's bevel), and the ribs follow it."""
    anel = abertura_usb(cx, C.TAMPAO_ANEL[0]).cut(abertura_usb(cx))
    return [anel.intersect(f).intersect(parede) for f in faixas_tampao()]


def tampao_cq(cx, s: cq.Solid, cav: cq.Solid, plana: bool = False) -> cq.Shape:
    """The TPU plug (item 6): the case's own skin where the opening is, the
    opening's size through the end wall, but TAMPAO_LIVRE off the
    receptacle's face in front of it; the two ribs round it, which press the
    opening's walls (until 2026-12-09 the whole body TAMPAO_INTERF over the
    opening, as deep as the receptacle let it go); and the strap with its T,
    in place or flat."""
    parede = s.cut(cav)
    j = cx.pecas["J101"]
    fim = C.H_C - cx.boca_usb - C.TAMPAO_LIVRE
    m = 0.3
    frente = caixa_xyz((C.PLACA_X0 + j["fab"][0] - m, fim, C.PLACA_Z1 - m),
                       (C.PLACA_X0 + j["fab"][2] + m, 10.0, C.PLACA_Z1 + C.USB_ALT + m))
    corpo_ = abertura_usb(cx).intersect(parede).cut(frente)
    return _uniao([corpo_, *aneis_tampao(cx, parede), _alca(cx, plana)])


def teclado_cq(cx) -> tuple[cq.Shape, cq.Shape]:
    """The keypad (items 2 to 4), as cupons.py prints it: the sheet, the L
    of its two islands, under the lid's plate; each web thinned from the
    top round its cap, which stands TECLA_SALIENCIA over the face; and the
    windows, translucent, flush with the face. Black and translucent, two
    bodies of one print."""
    zm, zt = C.Z_MANTA, C.TAMPA_Z0
    s = _uniao([ret_arred(*m, 1.0, zm, zt) for m in cx.mantas])
    a, b = C.TECLA_CAPA
    for (x, y), m, t in zip(cx.capas, cx.membranas, C.TECLAS_MEMBRANA):
        if t < C.MANTA_ESP:
            s = s.cut(ret_arred(*m, 0.8, zm + t, zt + 0.01))
        capa = ret_arred(x - a / 2, y - b / 2, x + a / 2, y + b / 2, C.TECLA_RAIO, zm + 0.01,
                         C.T_C + C.TECLA_SALIENCIA)
        capa = cq.Workplane().add(capa).faces(">Z").edges().fillet(0.5).val()
        s = s.fuse(capa)
    transl = _uniao([_cilindro(x, y, d / 2, zm, C.T_C) for x, y, d in cx.janelas.values()])
    return s.cut(transl).clean(), transl


def base_tubo(cx, x: float, y: float, r: float) -> float:
    """The bottom of a light channel of radius r at a plan point: 0,3 over
    the tallest thing on the board's face under it, a part or a panel's plug
    and its wires (since 2026-12-10; until then 0,2 over the parts alone,
    and U505's channel came down 0,07 into J102's wires)."""
    topo = C.PLACA_Z1
    for q in cx.pecas.values():
        if q["atras"]:
            continue
        x0, y0, x1, y1 = C.caixa_na_caixa(q)
        if math.hypot(max(x0 - x, 0.0, x - x1), max(y0 - y, 0.0, y - y1)) < r:
            topo = max(topo, C.PLACA_Z1 + q["altura"])
    # (the wires FOLGA_MIN past the channel's wall too, since 2026-12-10: J102's
    # passed 0,07 beside U505's)
    tubo = _cilindro(x, y, r + FOLGA_MIN + 0.05, C.PLACA_Z1 - 5.0, C.Z_MANTA + 1.0)
    for ref, m in PLUGUES.items():
        if cx.pecas[ref]["atras"]:
            continue
        for sol in plugue(cx.pecas[ref], m):
            comum = sol.intersect(tubo)
            if comum.Volume() > 1e-6:
                topo = max(topo, comum.BoundingBox().zmax)
    return topo + 0.3


def quadro_cq(cx, friso: bool = True) -> cq.Shape:
    """The keypad's frame: a nylon plate under the sheet's L, QUADRO_VAO
    under it, the ridge round its edge that squeezes the sheet against the
    lid (drawn squeezed, FRISO_APERTO into the sheet; without it, friso
    False, for measuring), room under each web, a pocket and a guide for
    each pin, a light channel under each window down to 0,2 over the parts,
    and an ear past the board at each screw."""
    z0, z1 = C.Z_QUADRO0, C.Z_QUADRO1
    placa = _uniao([ret_arred(*m, 1.0, z0, z1) for m in cx.mantas])
    mais, menos = [], []
    if friso:
        topo = max(placa.Faces(), key=lambda f: f.Center().z).outerWire().translate(cq.Vector(0, 0, -z1))
        mais.append(_prisma_w(_offset(topo, -0.1), z1 - 0.01, C.Z_MANTA + C.FRISO_APERTO,
                              _offset(topo, -0.1 - C.FRISO_LARG)))
    for ref, (x, y, d) in cx.janelas.items():
        r = d / 2 + 0.2 + C.LUZ_PAREDE
        mais.append(_cilindro(x, y, r, base_tubo(cx, x, y, r), C.Z_MANTA - 0.05))
        menos.append(_cilindro(x, y, d / 2 + 0.2, C.PLACA_Z1, C.Z_MANTA + 1.0))
    borda_placa = (C.PLACA_X0, C.PLACA_X0 + C.PLACA_W)
    # each ear's step stands 0,3 off the lid's boss (since 2026-12-10: until
    # then 0,5 past the sheet's edge, 0,1 off the left boss and 0,2 into the
    # right one, which stands 0,3 off the sheet)
    r_bossa = C.BOSSA_QUADRO_D / 2 + 0.3
    for bx, by in cx.parafusos_quadro:
        ilha = min(cx.mantas, key=lambda m: min(abs(bx - m[0]), abs(bx - m[2])) + abs(by - (m[1] + m[3]) / 2))
        if bx < ilha[0]:
            borda, x_fora = ilha[0], bx - 3.0
            degrau = (max(borda - 0.5, bx + r_bossa), min(borda + 1.5, borda_placa[0] + 0.6))
        else:
            borda, x_fora = ilha[2], bx + 3.0
            degrau = (max(borda - 1.5, borda_placa[1] + 0.3), min(borda + 0.5, bx - r_bossa))
        mais.append(caixote(min(x_fora, borda), by - 2.6, C.Z_ORELHA0, max(x_fora, borda), by + 2.6, C.Z_ORELHA1))
        mais.append(caixote(degrau[0], by - 2.6, C.Z_ORELHA0, degrau[1], by + 2.6, z1))
        menos.append(_cilindro(bx, by, C.FURO_M2 / 2, C.Z_ORELHA0 - 1.0, C.Z_ORELHA1 + 1.0))
    s = placa.fuse(*mais).clean()
    for (x, y), m in zip(cx.teclas, cx.membranas):
        menos.append(ret_arred(*m, 0.8, z1 - 0.4, z1 + 1.0))
        menos.append(_cilindro(x, y, C.PINO_ALOJAMENTO / 2, z1 - 0.7, z1 + 1.0))
        menos.append(_cilindro(x, y, C.PINO_GUIA / 2, z0 - 1.0, z1))
    return s.cut(*menos).clean()


def pinos_cq(cx) -> list[cq.Shape]:
    """Each pin in place: a shaft from the switch's plunger to the sheet,
    its head in the frame's pocket, against the sheet."""
    ps = []
    for x, y in cx.teclas:
        haste = _cilindro(x, y, C.PINO_D / 2, cx.topo_tecla, C.Z_MANTA - C.PINO_CABECA_ESP + 0.01)
        cabeca = _cilindro(x, y, C.PINO_CABECA / 2, C.Z_MANTA - C.PINO_CABECA_ESP, C.Z_MANTA)
        ps.append(haste.fuse(cabeca).clean())
    return ps


def construir(cx) -> dict[str, cq.Shape]:
    """Each part of the case in place, in the printer's frame."""
    s = corpo()
    cav_concha, cav_tampa = cavidades(cx)
    preto, transl = teclado_cq(cx)
    pecas = {"concha": concha_cq(cx, s, cav_concha), "tampa": tampa_cq(cx, s, cav_tampa),
             "tampao": tampao_cq(cx, s, cav_tampa), "teclado": preto, "janelas-teclado": transl,
             "quadro": quadro_cq(cx)}
    for i, p in enumerate(pinos_cq(cx)):
        pecas[f"pino-{i + 1}"] = p
    original = C.Malha
    C.Malha = MalhaCQ
    try:
        cob, mod = cx.coberturas_e_modulos_3d()
        pecas["cobertura-faceta"] = cob.solidos[0]
        for k, sol in enumerate(mod.solidos):
            pecas[f"modulo-{k + 1}"] = sol
    finally:
        C.Malha = original
    return pecas


def triangulos(s: cq.Shape, cor) -> tuple[np.ndarray, np.ndarray]:
    """A solid as make_caixa's triangles: tessellated, in the plan's frame."""
    v, f = s.tessellate(0.02, 0.2)
    p = np.array([(q.x, C.H_C - q.y, q.z) for q in v])
    t = p[np.array(f)]
    return t, np.tile(np.asarray(cor, float), (len(t), 1))


def vistas(cx, pecas: dict) -> None:
    """The three views of the case, from its solids and the board's GLB:
    open (the shell and what it holds, the seal's foam in its groove), from
    above, closed, and exploded with the lid up (the display goes up with
    it: it is glued under it; the keypad, its frame and pins, the lens and
    the facet's modules too). make_caixa drew them until 2026-10-27, when the
    shell and the lid became solids only."""
    concha = triangulos(pecas["concha"], C.COR_CAIXA)
    tampao = triangulos(pecas["tampao"], C.COR_TECLA)
    junta_ = triangulos(comprados(cx)["junta-espuma"], C.COR_TECLA)
    placa = C.placa_3d()
    antena = cx.antena_externa_3d()

    def na_tampa(dz: float, por_dentro: bool = False) -> list:
        nomes = [("tampa", C.COR_TAMPA), ("teclado", C.COR_TECLA), ("janelas-teclado", C.COR_JANELA_TPU)]
        if por_dentro:
            nomes += [(k, C.COR_CAIXA) for k in pecas if k == "quadro" or k.startswith("pino-")]
        partes = [triangulos(pecas[k].translate(cq.Vector(0, 0, dz)), cor) for k, cor in nomes]
        cob, mod = cx.coberturas_e_modulos_3d(dz)
        return [*partes, cx.lente_3d(dz), cob, mod]
    t, c = C.juntar(concha, junta_, placa, cx.celula_e_display_3d(), tampao, antena)
    C.renderizar(t, c, "gnssbike-3d-caixa-aberta.png", 1600, 1500, 200.0, 40.0)
    t, c = C.juntar(concha, placa, cx.celula_e_display_3d(), *na_tampa(0.0), tampao)
    C.renderizar(t, c, "gnssbike-3d-caixa-frente.png", 1100, 1800, 0.0, 90.0)
    dz = 24.0
    t, c = C.juntar(concha, junta_, placa, cx.celula_e_display_3d(dz_display=dz), *na_tampa(dz, True), tampao,
                    antena)
    C.renderizar(t, c, "gnssbike-3d-caixa-explodida.png", 1600, 1600, 200.0, 32.0)


def em_malha(fn, *a, **k) -> cq.Shape:
    """Any of make_caixa's drawing methods, as one solid."""
    original = C.Malha
    C.Malha = MalhaCQ
    try:
        return fn(*a, **k).solido()
    finally:
        C.Malha = original


# ------------------------------------------------------------- the board
def _plano_para_fisico(t: np.ndarray) -> np.ndarray:
    """Plan millimetres (y down) to the printer's frame."""
    return np.stack([t[..., 0], C.H_C - t[..., 1], t[..., 2]], axis=-1)


def placa_por_peca(refs: set[str]) -> dict[str, np.ndarray]:
    """Each body on the board, by reference, as the default build has it:
    kicad-cli's GLB (one node per reference), the bodies make_3d.py adds for
    the parts it has no library model of, and the 0 ohm jumpers. The
    copper and the laminate come under their own node names."""
    M3 = C.M3
    j, bina = M3.ler_glb(M3._glb_atual())
    fora = M3.montagem_padrao()
    desloca = np.array([C.PLACA_X0 - C.MP.ORIGEM[0], C.PLACA_Y0 - C.MP.ORIGEM[1], C.PLACA_Z0])
    grupos: dict[str, list[np.ndarray]] = {}

    def andar(i_no: int, pai: np.ndarray, ref: str) -> None:
        no = j["nodes"][i_no]
        nome = no.get("name", "")
        if nome in fora:
            return
        if nome in refs:
            ref = nome
        m = pai @ M3.matriz(no)
        if "mesh" in no:
            for prim in j["meshes"][no["mesh"]].get("primitives", []):
                if prim.get("mode", 4) != 4 or "POSITION" not in prim.get("attributes", {}):
                    continue
                pos = M3.acessor(j, bina, prim["attributes"]["POSITION"])
                idx = M3.acessor(j, bina, prim["indices"]).reshape(-1) if "indices" in prim \
                    else np.arange(len(pos))
                n = len(idx) // 3
                if n == 0:
                    continue
                p = (m @ np.concatenate([pos, np.ones((len(pos), 1))], axis=1).T).T[:, :3]
                t = p[idx[:n * 3]].reshape(n, 3, 3)
                # glTF is y up; the board's plan is x, -z, in metres
                t = np.stack([t[..., 0] * 1000.0, t[..., 2] * 1000.0, t[..., 1] * 1000.0], axis=-1) + desloca
                grupos.setdefault(ref or nome or "?", []).append(t)
        for f in no.get("children", []):
            andar(f, m, ref)

    cena = j.get("scenes", [{}])[j.get("scene", 0)]
    for i_no in cena.get("nodes", []):
        andar(i_no, np.eye(4), "")
    extra: dict[str, np.ndarray] = {}
    M3.caixas_das_pecas(fora, extra)
    M3.jumpers_da_montagem(extra)
    for ref, t in extra.items():
        grupos.setdefault(ref, []).append(t + desloca)
    return {ref: _plano_para_fisico(np.concatenate(ts)) for ref, ts in grupos.items()}


# -------------------------------------------------------------- measuring
def malha_forma(t: np.ndarray) -> TopoDS_Compound:
    """Triangles as a compound of faces, which OCCT measures like any shape."""
    bld, comp = BRep_Builder(), TopoDS_Compound()
    bld.MakeCompound(comp)
    for a, b, c in t:
        if np.linalg.norm(np.cross(b - a, c - a)) < 1e-9:
            continue
        poly = BRepBuilderAPI_MakePolygon(gp_Pnt(*a), gp_Pnt(*b), gp_Pnt(*c), True)
        if not poly.IsDone():
            continue
        f = BRepBuilderAPI_MakeFace(poly.Wire(), True)
        if f.IsDone():
            bld.Add(comp, f.Face())
    return comp


def distancia(a, b) -> tuple[float, tuple, tuple]:
    """The exact least distance between two shapes, and where on each."""
    d = BRepExtrema_DistShapeShape(a.wrapped if hasattr(a, "wrapped") else a,
                                   b.wrapped if hasattr(b, "wrapped") else b)
    d.Perform()
    if not d.IsDone() or d.NbSolution() == 0:
        return math.inf, (), ()
    pa, pb = d.PointOnShape1(1), d.PointOnShape2(1)
    return d.Value(), (pa.X(), pa.Y(), pa.Z()), (pb.X(), pb.Y(), pb.Z())


def vertices_dentro(solido: cq.Shape, t: np.ndarray, max_pts: int = 400) -> int:
    """How many of the mesh's vertices are inside the solid, 0.02 mm deep."""
    pts = np.unique(t.reshape(-1, 3).round(4), axis=0)
    if len(pts) > max_pts:
        pts = pts[np.linspace(0, len(pts) - 1, max_pts).astype(int)]
    n = 0
    for s in solido.Solids():
        cl = BRepClass3d_SolidClassifier(s.wrapped)
        for p in pts:
            cl.Perform(gp_Pnt(*p), 0.02)
            if cl.State() == TopAbs_IN:
                n += 1
    return n


def caixote(x0, y0, z0, x1, y1, z1) -> cq.Solid:
    """A box given in the drawing's plan coordinates (y down)."""
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, pnt=plano(x0, y1, z0))


def caixa_xyz(mn, mx) -> cq.Solid:
    """A box between two corners in the printer's frame."""
    mx = np.maximum(np.asarray(mx, float), np.asarray(mn, float) + 1e-3)
    return cq.Solid.makeBox(*(mx - np.asarray(mn, float)), pnt=cq.Vector(*mn))


def limites(x) -> tuple[np.ndarray, np.ndarray]:
    if isinstance(x, np.ndarray):
        p = x.reshape(-1, 3)
        return p.min(0), p.max(0)
    bb = x.BoundingBox()
    return np.array([bb.xmin, bb.ymin, bb.zmin]), np.array([bb.xmax, bb.ymax, bb.zmax])


def volume_comum(a: cq.Shape, b: cq.Shape) -> float:
    try:
        return a.intersect(b).Volume()
    except Exception:
        return float("nan")


def medir(pares, solidos: dict, malhas: dict, perto: float = 1.0) -> list[dict]:
    """Each pair (a, b): the least distance and whether they overlap. A
    mesh is first measured by its bounding box: a box farther than `perto`
    from the solid leaves the mesh at least that far."""
    saida = []
    formas: dict[str, TopoDS_Compound] = {}
    for a, b in pares:
        sa = solidos[a]
        if b in malhas:
            t = malhas[b]
            d0, _, _ = distancia(sa, caixa_xyz(*limites(t)))
            if d0 > perto:
                saida.append(dict(a=a, b=b, d=d0, dentro=0, comum=0.0, onde=None))
                continue
            if b not in formas:
                formas[b] = malha_forma(t)
            d, pa, _pb = distancia(sa, formas[b])
            dentro = vertices_dentro(sa, t) if d < 1e-3 else 0
            saida.append(dict(a=a, b=b, d=d, dentro=dentro, comum=0.0, onde=pa))
        else:
            sb = solidos[b]
            d, pa, _pb = distancia(sa, sb)
            comum = volume_comum(sa, sb) if d < 1e-3 else 0.0
            saida.append(dict(a=a, b=b, d=d, dentro=0, comum=comum, onde=pa))
    return saida


# --------------------------------------------------- the parts bought in
def comprados(cx) -> dict[str, cq.Solid]:
    """The board's laminate, the display's glass, the cell, the foam pads,
    the external antenna's patch (an option), where make_caixa.py places
    them (the cell with its protection board's end); since 2026-12-09 the
    lens on its tape, the seal's foam ring squeezed between the groove's
    floor and the tongue, and the ePTFE patches in their recesses."""
    dx0, dy0, dx1, dy1 = cx.display
    cel = cx.celula
    j = junta()
    zp = C.Z_PARTICAO
    out = {
        "antena": em_malha(cx.antena_externa_3d),
        "placa": caixote(C.PLACA_X0, C.PLACA_Y0, C.PLACA_Z0,
                         C.PLACA_X0 + C.PLACA_W, C.PLACA_Y0 + C.PLACA_H, C.PLACA_Z1),
        "display": caixote(dx0, dy0, C.DISPLAY_Z0, dx1, dy1, C.DISPLAY_Z1),
        "celula": caixote(cel[0], cel[1], C.CELULA_Z0, cel[2], cel[3], C.CELULA_Z1),
        # the foam pads, pressed to the gap between the board and the glass
        **{f"espuma-{i + 1}": caixote(x0, y0, C.PLACA_Z1, x1, y1, C.DISPLAY_Z0)
           for i, (x0, y0, x1, y1) in enumerate(cx.espumas)},
        "lente": ret_arred(*cx.lente, C.LENTE_R, C.T_C - C.LENTE_ESP, C.T_C),
        "junta-espuma": _prisma_w(j["espuma_fora"], zp - C.CANAL_PROF, zp - C.RESSALTO_ALT, j["espuma_dentro"]),
    }
    for nome, _furos, (x0, y0, x1, y1) in cx.respiros:
        z0 = C.FUNDO - C.RESPIRO_REBAIXO
        out[f"eptfe-{nome}"] = caixote(x0 + 0.1, y0 + 0.1, z0, x1 - 0.1, y1 - 0.1, z0 + C.RESPIRO_ESP)
    return out


# ISO 7045 M2 pan head (diameter, height) and the screws the case takes:
# length, and what each goes through before it bites into its boss
CABECA_M2 = (4.0, 1.6)
NUCLEO_M2 = 1.6                    # the core a self-tapping screw leaves in the boss
# the least bite: 2,5 x d for the lid's and the board's; 1,75 x d for the
# keypad frame's, a light load (the TPU sheet's squeeze), its boss as long
# as the plate lets it be under the face
MORDIDA_MIN = {"tampa": 5.0, "placa": 5.0, "quadro": 3.5}
# the lid's from below since 2026-10-27: through the floor's corner, from the
# counterbore's end to the boss that hangs from the lid; the frame's from
# under its ear, into the lid's boss
PARAFUSOS = {"tampa": (8.0, C.FUNDO + C.PE_BOSSA + C.VAO_BOSSA - C.REBAIXO_M2[1]), "placa": (6.0, C.PLACA_ESP),
             "quadro": (5.0, C.Z_ORELHA1 - C.Z_ORELHA0)}


def parafusos(cx) -> dict[str, cq.Shape]:
    """Each screw, head on its seat and core down (or up) its boss."""
    d, k = CABECA_M2
    out = {}
    lugares = [("tampa", i, x, y, C.REBAIXO_M2[1]) for i, (x, y) in enumerate(C.PARAFUSO_TAMPA)]
    lugares += [("placa", i, x, y, C.PLACA_Z1) for i, (x, y) in enumerate(cx.bossas_placa)]
    lugares += [("quadro", i, x, y, C.Z_ORELHA0) for i, (x, y) in enumerate(cx.parafusos_quadro)]
    for nome, i, x, y, z in lugares:
        L, _ = PARAFUSOS[nome]
        if nome in ("tampa", "quadro"):         # from below: the head under its seat, the core up
            cabeca = cq.Solid.makeCylinder(d / 2, k, plano(x, y, z - k), cq.Vector(0, 0, 1))
            haste = cq.Solid.makeCylinder(NUCLEO_M2 / 2, L, plano(x, y, z), cq.Vector(0, 0, 1))
        else:
            cabeca = cq.Solid.makeCylinder(d / 2, k, plano(x, y, z), cq.Vector(0, 0, 1))
            haste = cq.Solid.makeCylinder(NUCLEO_M2 / 2, L, plano(x, y, z - L), cq.Vector(0, 0, 1))
        out[f"parafuso-{nome}-{i + 1}"] = cabeca.fuse(haste).clean()
    return out


PLUGUES = {
    "J102": dict(sai=2.0, larg=9.0, alt=2.95, fio=0.6, cabo=5.0),
    "J103": dict(sai=2.4, larg=7.5, alt=3.7, fio=0.9, cabo=5.0),
}


def plugue(p: dict, m: dict) -> tuple[cq.Solid, cq.Solid]:
    """The mated plug in front of a connector's mouth, and its wires' run
    beyond it. The mouth is the body's face away from the signal pads (a
    side-entry header has its contacts' tails at the back)."""
    fx0, fy0, fx1, fy1 = p["fab"]
    cx, cy = (fx0 + fx1) / 2, (fy0 + fy1) / 2
    sinal = [d for d in p["pads"] if d["pad"] and d["pad"][0].isdigit()]
    sx = sum(d["x"] for d in sinal) / len(sinal)
    sy = sum(d["y"] for d in sinal) / len(sinal)
    dx, dy = cx - sx, cy - sy
    face = 1.0 if p["atras"] else -1.0              # into the board from its face

    def faixa(a: float, b: float, w: float, za: float, zb: float) -> cq.Solid:
        """From a to b in front of the mouth, w wide, za to zb off the face."""
        if abs(dx) >= abs(dy):
            x0, x1 = (fx0 - b, fx0 - a) if dx < 0 else (fx1 + a, fx1 + b)
            y0, y1 = cy - w / 2, cy + w / 2
        else:
            y0, y1 = (fy0 - b, fy0 - a) if dy < 0 else (fy1 + a, fy1 + b)
            x0, x1 = cx - w / 2, cx + w / 2
        base = C.PLACA_Z0 if p["atras"] else C.PLACA_Z1
        z0, z1 = sorted((base - face * za, base - face * zb))
        return caixote(C.PLACA_X0 + x0, C.PLACA_Y0 + y0, z0, C.PLACA_X0 + x1, C.PLACA_Y0 + y1, z1)

    corpo = faixa(0.0, m["sai"], m["larg"], 0.0, m["alt"])
    meio = m["alt"] / 2
    fios = faixa(m["sai"], m["sai"] + m["cabo"], m["larg"] - 2.0, meio - m["fio"] / 2, meio + m["fio"] / 2)
    return corpo, fios


def cabo_usb(cx) -> cq.Solid:
    """A USB-C cable plugged home: its overmold (the largest the USB-IF
    allows) with its face on the receptacle's face, 12 mm of it outside."""
    j = cx.pecas["J101"]
    boca = C.PLACA_Y0 + j["fab"][3]
    jx = C.PLACA_X0 + (j["fab"][0] + j["fab"][2]) / 2
    zc = C.PLACA_Z1 + C.USB_ALT / 2
    w, h = C.USB_CAPA
    return caixote(jx - w / 2, boca, zc - h / 2, jx + w / 2, C.H_C + 12.0, zc + h / 2)


# ------------------------------------------------------------- the rules
class Regras:
    def __init__(self):
        self.linhas: list[tuple[str, str, str, str]] = []

    def _add(self, estado, regra, area, texto):
        self.linhas.append((estado, regra, area, texto))
        print(f"  {estado:10s} {regra:5s} [{area}] {texto}")

    def ok(self, regra, texto, area="caixa"):
        self._add("ok", regra, area, texto)

    def falha(self, regra, texto, area="caixa"):
        self._add("FALHA", regra, area, texto)

    def aviso(self, regra, texto, area="caixa"):
        self._add("a conferir", regra, area, texto)

    def falhas(self, area="caixa") -> list:
        return [x for x in self.linhas if x[0] == "FALHA" and x[2] == area]


# pairs that are meant to touch, and gaps below FOLGA_MIN that are the
# design: a tape under a module or the lens, a pin in its guide, a light
# channel just under the keypad's sheet
CONTATOS = ["concha|tampa", "concha|placa", "tampa|tampao", "concha|tampao", "cobertura-faceta|tampa",
            "teclado|tampa", "pino-*|teclado", "pino-*|SW6*",
            "parafuso-tampa-*|tampa", "parafuso-tampa-*|concha", "parafuso-placa-*|placa",
            "parafuso-placa-*|concha", "parafuso-quadro-*|quadro", "parafuso-quadro-*|tampa",
            # the seal's foam, squeezed between the groove's floor and the
            # tongue; the ePTFE patches on their recesses' floors
            "junta-espuma|concha", "junta-espuma|tampa", "eptfe-*|concha",
            # the tail leaves the glass's edge; the foam pads sit on the board
            # and the glass rests on them
            "fita-*|display", "espuma-*|placa", "espuma-*|display",
            # the harness is taped to the lid and ends in J103's plug; its
            # slack lies on the shell's floor
            "fio-*|tampa", "emenda-*|tampa", "fio-J103-*|plugue-J103", "rolo|concha",
            # the external antenna's patch stands on the floor in its cradle
            "antena|concha"]
# pairs drawn closer than FOLGA_MIN: the light channels' tops stand 0,05
# under the keypad's sheet and its windows, to keep each LED's light in
JUSTAS = {"modulo-*|tampa": 0.15, "display|tampa": 0.2, "tampa|display": 0.2, "concha|celula": C.FITA_CELULA,
          "lente|tampa": C.LENTE_COLA, "janelas-teclado|tampa": C.JANELA_FOLGA,
          "pino-*|quadro": (C.PINO_GUIA - C.PINO_D) / 2, "quadro|teclado": 0.05,
          "quadro|janelas-teclado": 0.05}
# pairs whose touch is the design and whose overlap is not (a contact hides
# both): the keypad frame's ears, screwed up against the lid's bosses
ENCOSTADOS = ["quadro|tampa"]
FOLGA_MIN = 0.2


def _casa(par: str, lista) -> bool:
    return any(fnmatch.fnmatch(par, p) for p in lista)


def classificar(res: list[dict]) -> tuple[list, list, list]:
    choques, toques, justas = [], [], []
    for r in res:
        par = f"{r['a']}|{r['b']}"
        contato = _casa(par, CONTATOS)
        sobrepoe = r["dentro"] or r["comum"] > 1e-3
        if sobrepoe and not contato:
            choques.append(r)
        elif r["d"] < 1e-3 and not sobrepoe and not contato and not _casa(par, JUSTAS) \
                and not _casa(par, ENCOSTADOS):
            toques.append(r)
        elif 1e-3 <= r["d"] < FOLGA_MIN and not contato:
            minimo = next((v for p, v in JUSTAS.items() if fnmatch.fnmatch(par, p)), FOLGA_MIN)
            if r["d"] < minimo - 1e-3:
                justas.append(r)
    return choques, toques, justas


def _onde(r) -> str:
    return "" if not r["onde"] else " em (%.1f; %.1f; %.1f)" % r["onde"]


def _lista(rs) -> str:
    return "; ".join(f"{r['a']} x {r['b']} {r['d']:.2f} mm"
                     + (f" ({r['dentro']} vertices dentro)" if r["dentro"] else
                        f" ({r['comum']:.2f} mm3 em comum)" if r["comum"] > 1e-3 else "") + _onde(r)
                     for r in rs)


def regra_solidos(R: Regras, pecas: dict, cx) -> None:
    ruins = []
    for nome in ("concha", "tampa", "tampao", "teclado", "quadro") + tuple(k for k in pecas if k.startswith("pino-")):
        s = pecas[nome]
        if len(s.Solids()) != 1 or not s.isValid():
            ruins.append(f"{nome} sai em {len(s.Solids())} solido(s), valido {s.isValid()}")
    j = pecas["janelas-teclado"]
    if len(j.Solids()) != len(cx.janelas) or not j.isValid():
        ruins.append(f"janelas-teclado sai em {len(j.Solids())} solido(s) para {len(cx.janelas)} janelas")
    ruins += MalhaCQ.avisos
    if ruins:
        R.falha("CC1", "; ".join(ruins))
    else:
        R.ok("CC1", "concha, tampa, tampao, teclado, quadro e pinos: um solido fechado cada; as janelas "
                    f"translucidas do teclado, {len(cx.janelas)} solidos")


def regra_furos(R: Regras, cx) -> None:
    """The board's mounting holes, from the board file's footprints."""
    furos = [(r, p) for r, p in cx.pecas.items() if r.startswith("H")]
    erros, ok = [], []
    for ref, p in furos:
        f = plano(C.PLACA_X0 + p["x"], C.PLACA_Y0 + p["y"])
        bossas = [plano(x, y) for x, y in cx.bossas_placa]
        d = min(math.hypot(f.x - b.x, f.y - b.y) for b in bossas) if bossas else math.inf
        (ok if d <= 0.05 else erros).append(f"{ref} {d:.2f} mm")
    if erros or not furos:
        R.falha("CC2", "furo da placa fora da bossa: " + ", ".join(erros or ["nenhum furo achado"]))
    else:
        R.ok("CC2", "os furos da placa (do arquivo dela) caem no eixo das bossas: " + ", ".join(ok))


def regra_lente(R: Regras, cx) -> None:
    """CC4 since 2026-12-09 (item 1; until then the bevel modules): the
    window centred on the case, the lens LENTE_BORDA past it on every side,
    flush with the face on its glue, its recess on the top face's flat, and
    the lip under it as thick as the design keeps it."""
    erros = []
    jx0, jy0, jx1, jy1 = cx.janela
    desvio = (jx0 + jx1) / 2 - C.W_C / 2
    if abs(desvio) > 0.01:
        erros.append(f"a janela fica {desvio:+.2f} mm fora do centro da caixa")
    lx0, ly0, lx1, ly1 = cx.lente
    borda = min(jx0 - lx0, lx1 - jx1, jy0 - ly0, ly1 - jy1)
    if borda < min(C.LENTE_BORDA) - 1e-6:
        erros.append(f"a borda preta da lente passa so {borda:.2f} mm da janela")
    nivel = C.LENTE_COLA + C.LENTE_ESP - C.LENTE_REBAIXO
    if abs(nivel) > 0.01:
        erros.append(f"a lente fica {nivel:+.2f} mm da face")
    # the top face's flat: its outline at T less the top edge's round
    o = C.secao_fora(C.T_C)
    rx0, ry0, rx1, ry1 = cx.rebaixo_lente
    tg = math.tan(math.radians(22.5))
    plano_x = min(rx0 - o["xl"], C.W_C - o["xl"] - rx1) - C.R_ARESTA * tg
    cx_, cy_ = o["xl"] + o["ra"], o["ye"] + o["ra"]         # the far end's corner, its centre
    r_canto = o["ra"] - C.R_ARESTA * tg
    canto = r_canto - (math.hypot(cx_ - (rx0 + C.LENTE_R + C.LENTE_FOLGA), cy_ - (ry0 + C.LENTE_R + C.LENTE_FOLGA))
                       + C.LENTE_R + C.LENTE_FOLGA)
    if min(plano_x, canto) < 0.5:
        erros.append(f"o rebaixo da lente chega a {min(plano_x, canto):.2f} mm do raio da aresta (minimo 0,5)")
    labio = C.TAMPA - C.LENTE_REBAIXO
    if labio < 0.8 - 1e-6:
        erros.append(f"o labio sob a lente fica com {labio:.2f} mm")
    if erros:
        R.falha("CC4", "; ".join(erros))
    else:
        R.ok("CC4", f"a janela no centro da caixa ({desvio:+.2f}); a lente de {C.LENTE_ESP:g} mm sobre "
                    f"{C.LENTE_COLA:g} de fita, rente a face ({nivel:+.2f}), com a borda preta {borda:.2f} mm alem da "
                    f"janela; o rebaixo a {plano_x:.2f} mm do raio da aresta nos lados e {canto:.2f} nos cantos de cima; "
                    f"o labio sob a lente com {labio:.2f} mm")


def regra_conectores(R: Regras, cx, solidos, malhas, refs) -> None:
    pc = cx.pecas
    pares_caixa, pares_placa = [], []
    for ref, m in PLUGUES.items():
        corpo, fios = plugue(pc[ref], m)
        for nome, s in ((f"plugue-{ref}", corpo), (f"fios-{ref}", fios)):
            solidos[nome] = s
            pares_caixa += [(nome, p) for p in ("concha", "tampa", "display", "celula", "quadro")]
            pares_placa += [(nome, r) for r in refs if r != ref]
    rc, rp = medir(pares_caixa, solidos, malhas), medir(pares_placa, solidos, malhas)
    ch, to, ju = classificar(rc)
    if ch or to or ju:
        R.falha("CC5", "plugues contra a caixa: " + _lista(ch + to + ju))
    else:
        R.ok("CC5", "os plugues do J102 (SH) e do J103 (ZH) encaixados, com os fios, livres da caixa, da tela e "
                    f"da celula; o mais perto a {min(r['d'] for r in rc):.2f} mm")
    chp, top, _jup = classificar(rp)
    for ref in PLUGUES:
        meus = [r for r in chp + top if r["a"] in (f"plugue-{ref}", f"fios-{ref}")]
        if meus:
            R.falha("CC5", f"o plugue do {ref} encaixado apoia em peca da placa: " + _lista(meus), area="placa")
        else:
            R.ok("CC5", f"o plugue do {ref} encaixado e os fios dele passam livres das pecas da placa", area="placa")
    # the USB-C cable, home
    solidos["cabo-usb"] = cabo_usb(cx)
    ru = medir([("cabo-usb", p) for p in ("concha", "tampa", "placa")], solidos, malhas)
    ch, to, _ju = classificar(ru)
    if ch:
        R.falha("CC5", "a capa do cabo USB-C nao chega a boca do receptaculo: " + _lista(ch))
    else:
        R.ok("CC5", f"um cabo USB-C (capa de {C.USB_CAPA[0]:g} x {C.USB_CAPA[1]:g}) entra ate a boca do receptaculo; "
                    f"a capa fica a {min(r['d'] for r in ru):.2f} mm da caixa e da placa")


# The JDI's two tails, the LCD's (10 ways, into J401) and the light's (5
# ways, into J402): spec Rev.02 p. 34 and the schematic review's display
# cards (.claude/reviews/2026-10-18-esquematico/out/cards/display.md and
# display-dual.md). Each is 11,51 long from the outline's tail edge, a
# reference length under the drawing's general tolerance of 0,2; its end is
# stiffened over 5 +-0,5 (LCD) or 3,5 +-0,5 (light), which cannot bend, and
# is 0,3 thick. The Molex 503480 (SD-503480-001) takes the FPC 1,58 in, the
# middle of its slot 0,5 over the board. Folded under the glass in a C: at
# least 0,3 straight off the outline, two 90-degree bends of 0,6 on the
# centre line (the JDI allows 0,45 inside), and the stiffened end straight
# from the lower bend into the connector. Where a tail leaves the glass, h
# over the panel's back, is on no drawing (the side view is not to scale):
# the check takes anything from 0,2 to 1,9 of the 2,2.
FITA_COMP, FITA_TOL = 11.51, 0.2
FITA_RETA, FITA_R, FITA_ESP = 0.3, 0.6, 0.3
FITA_ENTRA, FITA_ALT_CONECTOR = 1.58, 0.5
FITA_H = (0.2, 1.1, 1.9)                          # over the panel's back: lowest, middle, highest
FITAS = {"J401": dict(w=5.5, raiz=9.47, reforco=(4.5, 5.0, 5.5)),
         "J402": dict(w=3.0, raiz=3.0, reforco=(3.0, 3.5, 4.0))}
# What sets the glass's tail edge against a connector's mouth once screwed:
# the lid on its four M2 in FURO_M2, the board on its two in 2,2, and the
# connector as soldered (0,1). The glass itself is free in its pocket,
# FOLGA_TELA a side, and a tail pulls it to where the tail needs least.
FITA_FIXO = (C.FURO_M2 - 2.0) / 2 + 0.1 + 0.1


def fita_geometria(cx, ref: str, h: float, s: float, d_tela: float = 0.0) -> dict:
    """Where a tail runs, folded home with the glass moved d_tela across: x_e
    the glass's tail edge, x_m the connector's mouth, z_s where the tail
    leaves the glass and z_c its slot; x_d where the two bends sit, at least
    FITA_RETA off the edge, and far enough from the mouth for the stiffened
    end (s long, FITA_ENTRA of it in the connector) to lie straight."""
    x_e = cx.display[0] + d_tela
    x_m = C.PLACA_X0 + cx.pecas[ref]["fab"][0]
    z_s = C.DISPLAY_Z0 + h
    z_c = C.PLACA_Z1 + FITA_ALT_CONECTOR
    x_d = min(x_e - FITA_RETA, x_m - (s - FITA_ENTRA))
    precisa = (x_e - x_d) + (math.pi - 2) * FITA_R + (z_s - z_c) + (x_m - x_d) + FITA_ENTRA
    return dict(x_e=x_e, x_m=x_m, z_s=z_s, z_c=z_c, x_d=x_d, precisa=precisa)


def fita_alcance(cx, ref: str) -> tuple[float, float, dict]:
    """The worst a tail can meet. For a height it leaves the glass at, a
    stiffener and a fixed offset (up to FITA_FIXO either way), the glass
    takes the place in its pocket's play that needs the least tail. The
    highest h that still reaches at the shortest tail, whatever the rest;
    and the most tail left over (lowest h, longest tail), with where."""
    folgas = np.linspace(-C.FOLGA_TELA, C.FOLGA_TELA, 29)
    r = FITAS[ref]["reforco"]

    def menor(h, s, fixo):
        return min((fita_geometria(cx, ref, h, s, fixo + u)["precisa"], fixo + u) for u in folgas)
    pior = lambda h: max(menor(h, s, f)[0] for s in (r[0], r[2]) for f in (-FITA_FIXO, 0.0, FITA_FIXO))
    h_max = 0.0
    for h in np.arange(0.0, 2.21, 0.01):
        if pior(h) <= FITA_COMP - FITA_TOL + 1e-9:
            h_max = h
    sobras = [(FITA_COMP + FITA_TOL - menor(FITA_H[0], s, f)[0], s, menor(FITA_H[0], s, f)[1])
              for s in (r[0], r[2]) for f in (-FITA_FIXO, 0.0, FITA_FIXO)]
    sobra, s, d = max(sobras)
    return h_max, sobra, dict(h=FITA_H[0], s=s, d_tela=d)


def fita_solido(cx, ref: str, h: float = 1.1, s: float | None = None, d_tela: float = 0.0,
                sobra: float = 0.0) -> cq.Shape:
    """A tail folded home, up to its connector's mouth (what goes into the
    connector is the connector's business): the run out of the glass, the C
    as the box it turns in, the stiffened run back over the board. A tail
    with `sobra` left over bulges out: the C moves sobra/2 further out. The
    run out of the glass and the C are as wide as the tail's root."""
    f = FITAS[ref]
    g = fita_geometria(cx, ref, h, f["reforco"][1] if s is None else s, d_tela)
    yc = C.PLACA_Y0 + cx.pecas[ref]["y"]
    x_d = g["x_d"] - sobra / 2
    t2 = FITA_ESP / 2
    r0, r1 = yc - f["raiz"] / 2, yc + f["raiz"] / 2
    w0, w1 = yc - f["w"] / 2, yc + f["w"] / 2
    topo = caixote(x_d, r0, g["z_s"] - t2, g["x_e"] - 0.01, r1, g["z_s"] + t2)
    dobra = caixote(x_d - FITA_R - t2, r0, g["z_c"] - t2, x_d, r1, g["z_s"] + t2)
    baixo = caixote(x_d, w0, g["z_c"] - t2, g["x_m"], w1, g["z_c"] + t2)
    return topo.fuse(dobra, baixo).clean()


def regra_fitas(R: Regras, cx, solidos, malhas, refs) -> None:
    """The display's tails: whether each reaches its connector folded in a
    C, wherever it leaves the glass; and the room the fold takes, as drawn
    and with the most tail left over, against the lid's bevel and tabs, the
    board, its parts and the foam pads."""
    alcance, curtas = [], []
    sobras = {}
    for ref in FITAS:
        h_max, sobra, onde = fita_alcance(cx, ref)
        sobras[ref] = (sobra, onde)
        alcance.append(f"{ref} alcanca saindo ate {h_max:.2f} mm do fundo do vidro e sobra no maximo {sobra:.2f}")
        if h_max < FITA_H[2] - 1e-9:
            curtas.append(ref)
    texto = (f"fitas dobradas em C ({FITA_COMP:g} +- {FITA_TOL:g}, reforco reto ate o conector, {FITA_ENTRA:g} dentro "
             f"dele; tela livre {C.FOLGA_TELA:g} no bolso, tampa, placa e conector ate {FITA_FIXO:.2f} fora): "
             + "; ".join(alcance))
    if curtas:
        R.falha("CC13", texto + f". Nao alcanca saindo a {FITA_H[2]:g}: " + ", ".join(curtas))
    else:
        R.ok("CC13", texto + f": alcanca em toda a espessura plausivel ({FITA_H[0]:g} a {FITA_H[2]:g} de 2,2)")
    pares = []
    for ref in FITAS:
        sobra, onde = sobras[ref]
        for nome, corpo in ((f"fita-{ref}", fita_solido(cx, ref)),
                            (f"fita-{ref}-solta", fita_solido(cx, ref, sobra=sobra, **onde))):
            solidos[nome] = corpo
            pares += [(nome, p) for p in ("tampa", "concha", "placa", "celula", "display", "quadro")]
            pares += [(nome, k) for k in solidos if k.startswith("espuma-")]
            pares += [(nome, r) for r in refs if r != ref]
    res = medir(pares, solidos, malhas)
    ch, to, ju = classificar(res)
    if ch or to:
        R.falha("CC13", "as fitas dobradas batem em: " + _lista(ch + to))
    else:
        perto = sorted((r for r in res if r["b"] != "display"), key=lambda r: r["d"])[:3]
        R.ok("CC13", "as duas fitas dobradas, justas e com a maior sobra, passam livres da rampa e das abas da tampa, "
                     "da placa, das pecas e das espumas; as menores folgas: "
                     + "; ".join(f"{r['a']} x {r['b']} {r['d']:.2f}" for r in perto)
                     + ("" if not ju else "; justas: " + _lista(ju)))


# The two facet panels' harness, closed (since 2026-12-09, item 5: only the
# facet's two KXOB25-05X3F, in parallel on PV_A; J103's PV_B and PV_C stay
# empty in the ZHR-4). Each module's pads are at its ends, a wire down each
# slot: the left module's left end is its -, its right end its +; the right
# module's left end its +, its right end its -. The two + ends are 3,4 apart
# over U201: a jumper joins them under the facet's floor, 0,25 over U201,
# and one wire goes on from there. The splices lie along y off the board's
# left edge, each a pigtail open toward the far end (every wire in and the
# one out at the same end); the wires that cross run taped under the plate
# in one lane between the light sensor's island and the facet's floor, in
# two layers, 0,27 over J102's 3D body. The right module's - crosses the
# ME54BS13's antenna end there, as the module itself lies over it (board
# review placa-1, 2026-12-09): both go with the RSSI test, the module only
# when it passes. The out wires run to J103's plug under the board; their
# slack lies coiled on the floor in the corner by the USB-C.
FIO_D, FIO_PASSO = 0.9, 0.95
# Their y from the board's far edge, PLACA_Y0, so that they follow the
# board (since 2026-12-10: in plan y until then, and when the case grew to
# 111 the board went 2,34 down the case and left them in the keypad's frame
# and on J103's plug).
EMENDA_D, EMENDA_Y, EMENDA_Z = 2.0, (C.PLACA_Y0 + 79.4, C.PLACA_Y0 + 87.4), 9.8
EMENDAS = {"N": 4.4, "A": 6.8}                            # x of each splice
FAIXA_Y, FAIXA_Z = C.PLACA_Y0 + 79.3, (14.7, 15.65)       # the lane: y, and its two layers
ROLO = (5.0, C.PLACA_Y0 + 79.4, C.FUNDO + 0.1, 9.5, C.PLACA_Y0 + 83.3, 7.6)   # where the slack lies, closed
COR_FIO = {"A": "vermelho", "N": "preto"}


def chicote(cx) -> dict:
    """The harness, closed: each wire as (name, plan points, splice it goes
    to), the splices as (name, (x, y0, z, y1)), the two wires to J103 and
    the coil."""
    topo = C.T_C + C.FACETA_SOBE
    # under the facet's floor, against it (since 2026-12-10; 0,05 under it
    # until then, and the jumper passed 0,19 over U201)
    z_sob = topo - C.COBERTURA_ESP - C.MODULO_BOLSO - C.FACETA_FUNDO - FIO_D / 2
    yf = (cx.furos_fio[0][1] + cx.furos_fio[0][3]) / 2
    y_fora = cx.cobertura_faceta[1] - FIO_D / 2 - 0.2          # out from under the facet's floor
    xs = sorted((f[0] + f[2]) / 2 for f in cx.furos_fio)

    def entra(sinal, j):
        """Where a wire ends, at its splice's open end."""
        return (EMENDAS[sinal] + 0.5 * (j % 2 - 0.5), EMENDA_Y[0] - 0.3, EMENDA_Z)
    x_desce = EMENDAS["A"] + 2.2                               # where the lane turns down
    fios = [
        ("fio-F1", np.array([(xs[0], yf, z_sob), (xs[0], yf, 12.0), (xs[0], EMENDA_Y[0] - 0.8, 12.0),
                             entra("N", 0)]), "N"),
        ("fio-F2", np.array([(xs[1], yf, z_sob), (xs[2], yf, z_sob)]), "A"),
    ]
    if len(xs) > 3:
        fios.append(("fio-F3", np.array([(xs[2], yf, z_sob), (xs[2], y_fora, z_sob), (xs[2], FAIXA_Y, FAIXA_Z[0]),
                                         (x_desce, FAIXA_Y, FAIXA_Z[0]), entra("A", 1)]), "A"))
        fios.append(("fio-F4", np.array([(xs[3], yf, z_sob), (xs[3], y_fora, z_sob), (xs[3], FAIXA_Y, FAIXA_Z[1]),
                                         (x_desce + 0.6, FAIXA_Y, FAIXA_Z[1]), entra("N", 1)]), "N"))
    # the two wires out of the splices' open ends, down into the plug: PV_A
    # into pin 1, GND into pin 4
    p = cx.pecas["J103"]
    boca = C.PLACA_X0 + p["fab"][0] - PLUGUES["J103"]["sai"] - PLUGUES["J103"]["cabo"]
    z_plugue = C.PLACA_Z0 - PLUGUES["J103"]["alt"] / 2
    saida = []
    for s, pino in (("A", 0), ("N", 3)):
        y_pino = C.PLACA_Y0 + p["y"] + (pino - 1.5) * 1.5
        pts = [(EMENDAS[s], EMENDA_Y[0] - 0.3, EMENDA_Z), (EMENDAS[s], EMENDA_Y[0] - 1.4, EMENDA_Z - 0.9),
               (boca, y_pino, z_plugue)]
        saida.append((f"fio-J103-{pino + 1}", np.array(pts), s))
    emendas = [(f"emenda-{s}", (x, EMENDA_Y[0], EMENDA_Z, EMENDA_Y[1])) for s, x in EMENDAS.items()]
    return dict(fios=fios, saida=saida, emendas=emendas, rolo=ROLO)


def tubo_plano(pts: np.ndarray, raio: float) -> cq.Shape:
    """A wire through plan points: a cylinder a segment and a ball a bend."""
    partes = []
    q = [plano(*p) for p in pts]
    for a, b in zip(q[:-1], q[1:]):
        d = b - a
        if d.Length > 1e-6:
            partes.append(cq.Solid.makeCylinder(raio, d.Length, a, d.normalized()))
    for a in q[1:-1]:
        partes.append(cq.Solid.makeSphere(raio, a, angleDegrees1=-90, angleDegrees2=90))
    return cq.Compound.makeCompound(partes)


def _longe_dos_furos(cx, pts: np.ndarray, proprio=()) -> float:
    """How near a wire under the lid's plate comes to an opening through it
    (the window, the keys' holes, the keypad's windows and the other slots),
    in plan; its own slots do not count."""
    furos = [cx.janela] + list(cx.furos_teclas)
    furos += [(x - d / 2, y - d / 2, x + d / 2, y + d / 2) for x, y, d in cx.janelas.values()]
    furos += [f for f in cx.furos_fio if f not in proprio]
    menor = 99.0
    for a, b in zip(pts[:-1], pts[1:]):
        if a[2] < C.TAMPA_Z0 - 2.0 or b[2] < C.TAMPA_Z0 - 2.0:
            continue
        for u in np.linspace(0.0, 1.0, 20):
            x, y = a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])
            for f in furos:
                dx = max(f[0] - x, 0.0, x - f[2])
                dy = max(f[1] - y, 0.0, y - f[3])
                menor = min(menor, math.hypot(dx, dy) - FIO_D / 2)
    return menor


def regra_chicote(R: Regras, cx, solidos, malhas, refs) -> None:
    """The solar harness, closed: every wire, splice and the coil clear of
    the board, its parts, the display and its tails, the cell, the keypad,
    its frame and pins, the foam pads and the battery's plug, touching only
    the lid it is taped to and the J103 plug it ends in; no wire under a
    hole of the lid."""
    ch = chicote(cx)
    nomes = []
    for nome, pts, _s in ch["fios"] + ch["saida"]:
        solidos[nome] = tubo_plano(pts, FIO_D / 2)
        nomes.append(nome)
    for nome, (x, y0, z, y1) in ch["emendas"]:
        solidos[nome] = tubo_plano(np.array([(x, y0, z), (x, y1, z)]), EMENDA_D / 2)
        nomes.append(nome)
    x0, y0, z0, x1, y1, z1 = ch["rolo"]
    solidos["rolo"] = caixote(x0, y0, z0, x1, y1, z1)
    nomes.append("rolo")
    alvos = ["concha", "tampa", "placa", "celula", "display", "plugue-J102", "plugue-J103", "teclado",
             "janelas-teclado", "quadro"]
    alvos += [k for k in solidos if k.startswith(("pino-", "espuma-", "fita-J40", "fios-J102", "parafuso-"))]
    pares = [(n, a) for n in nomes for a in alvos if a in solidos] + [(n, r) for n in nomes for r in refs]
    res = medir(pares, solidos, malhas)
    choques, toques, justas = classificar(res)
    # taped to the lid is touching it, not running inside it: until
    # 2026-10-27 the contact let a wire through the lid's solid unseen
    choques += [r for r in res if r["b"] == "tampa" and r["comum"] > 0.05]

    def fendas(pts):
        return tuple(f for f in cx.furos_fio for p in (pts[0], pts[-1]) if f[0] <= p[0] <= f[2] and f[1] <= p[1] <= f[3])
    furo = min((_longe_dos_furos(cx, pts, fendas(pts)), nome) for nome, pts, _s in ch["fios"] + ch["saida"])
    if choques or toques or justas or furo[0] < 1.0:
        R.falha("CC15", "o chicote dos paineis bate: " + _lista(choques + toques + justas)
                + (f"; {furo[1]} passa a {furo[0]:.2f} mm de um furo da tampa" if furo[0] < 1.0 else ""))
    else:
        perto = sorted((r for r in res if not _casa(f"{r['a']}|{r['b']}", CONTATOS)), key=lambda r: r["d"])[:3]
        comp = sum(float(np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1))) for _n, p, _s in ch["fios"])
        R.ok("CC15", f"o chicote dos dois paineis da faceta, {len(ch['fios'])} fios de {FIO_D:g} mm ({comp:.0f} mm "
                     f"somados, o jumper entre os + incluido), {len(ch['emendas'])} emendas e a sobra enrolada, preso "
                     f"a tampa e livre do resto; nenhum fio a menos de {furo[0]:.1f} mm de um furo da tampa; as menores "
                     "folgas: " + "; ".join(f"{r['a']} x {r['b']} {r['d']:.2f}" for r in perto))


VOXEL = 0.2


def _voxels(formas, origem, n) -> np.ndarray:
    """Occupancy (z, y, x) of closed shapes on a grid of VOXEL cells."""
    import vtk  # noqa: PLC0415
    from vtk.util.numpy_support import vtk_to_numpy  # noqa: PLC0415
    occ = np.zeros((n[2], n[1], n[0]), dtype=bool)
    for f in formas:
        pd = f.toVtkPolyData(0.05, 0.2)
        st = vtk.vtkPolyDataToImageStencil()
        st.SetInputData(pd)
        st.SetOutputOrigin(*origem)
        st.SetOutputSpacing(VOXEL, VOXEL, VOXEL)
        st.SetOutputWholeExtent(0, n[0] - 1, 0, n[1] - 1, 0, n[2] - 1)
        st.Update()
        im = vtk.vtkImageStencilToImage()
        im.SetInputConnection(st.GetOutputPort())
        im.SetInsideValue(1)
        im.SetOutsideValue(0)
        im.SetOutputScalarTypeToUnsignedChar()
        im.Update()
        occ |= vtk_to_numpy(im.GetOutput().GetPointData().GetScalars()).reshape(n[2], n[1], n[0]).astype(bool)
    return occ


def _vizinhos(a: np.ndarray) -> np.ndarray:
    """The voxels next to a set, face to face."""
    v = np.zeros_like(a)
    v[1:] |= a[:-1]
    v[:-1] |= a[1:]
    v[:, 1:] |= a[:, :-1]
    v[:, :-1] |= a[:, 1:]
    v[:, :, 1:] |= a[:, :, :-1]
    v[:, :, :-1] |= a[:, :, 1:]
    return v


def _inundar(livre: np.ndarray) -> np.ndarray:
    """The free voxels the outside air reaches from the grid's faces."""
    ar = np.zeros_like(livre)
    for sl in ((0,), (-1,)):
        ar[sl[0]] = True
        ar[:, sl[0]] = True
        ar[:, :, sl[0]] = True
    ar &= livre
    frente = ar.copy()
    while frente.any():
        frente = _vizinhos(frente) & livre & ~ar
        ar |= frente
    return ar


def envoltoria(cx) -> cq.Shape:
    """The case's outer shape, solid: the rounded body (with the facet's
    plateau when it stands proud), less the window's opening between the
    glass and the lens."""
    caixa = corpo()
    if C.FACETA_SOBE > 0:
        fx0, fy0, fx1, fy1 = cx.faceta
        caixa = caixa.fuse(ret_arred(fx0, fy0, fx1, fy1, C.R_FACETA, C.T_C - 0.5, C.T_C + C.FACETA_SOBE))
    jx0, jy0, jx1, jy1 = cx.janela
    return caixa.cut(caixote(jx0, jy0, C.DISPLAY_Z1, jx1, jy1, C.T_C - C.LENTE_ESP)).clean()


def cola_lente(cx) -> cq.Shape:
    """The lens's tape: a ring LENTE_COLA thick between the lens and its
    recess's floor, from the lens's edge in to the window."""
    z0 = C.T_C - C.LENTE_REBAIXO
    return ret_arred(*cx.lente, C.LENTE_R, z0, z0 + C.LENTE_COLA).cut(
        ret_arred(*cx.janela, 1.0, z0 - 1.0, z0 + 1.0))


def regra_estanque(R: Regras, cx, solidos) -> None:
    """CC16: the closed case in voxels, every seal closed as the design
    closes it (the foam in the groove, the lens on its tape, the keypad's
    sheet pressed to the lid, the plug's ribs, the ePTFE patches over the
    floor's holes, the display taped under the lid): the air from outside
    must not reach the core."""
    pecas = ["concha", "tampa", "teclado", "janelas-teclado", "tampao", "display", "lente", "junta-espuma"]
    pecas += [k for k in solidos if k.startswith(("cobertura-", "parafuso-tampa", "eptfe-"))]
    formas = [solidos[k] for k in pecas]
    formas.append(cola_lente(cx))
    dx0, dy0, dx1, dy1 = cx.display
    jx0, jy0, jx1, jy1 = cx.janela
    formas.append(caixote(dx0, dy0, C.DISPLAY_Z1 - 0.05, dx1, dy1, C.TAMPA_Z0 + 0.05)
                  .cut(caixote(jx0, jy0, C.DISPLAY_Z1 - 1.0, jx1, jy1, C.TAMPA_Z0 + 1.0)))
    origem = (-3.0, -3.0, -3.0 - C.GARMIN_ALTURA)
    n = (int((C.W_C + 6.0) / VOXEL) + 1, int((C.H_C + 6.0) / VOXEL) + 1,
         int((C.T_C + C.FACETA_SOBE + C.GARMIN_ALTURA + 6.0) / VOXEL) + 1)
    material = _voxels(formas, origem, n)
    material |= _vizinhos(material)
    ar = _inundar(~material)
    env = _voxels([envoltoria(cx)], origem, n)
    dentro = env & ~_vizinhos(~env)
    dentro &= ~_vizinhos(~dentro)
    vaza = ar & dentro
    # the core of the case: between the board and the glass, under the board,
    # at both ends; the air reaching any of them is a leak, the rest of what
    # gets inside the envelope only a dent in a surface. A point that falls
    # in material would pass unseen: each must be air
    miolo = [(C.W_C / 2, 40.0, (C.PLACA_Z1 + C.DISPLAY_Z0) / 2), (C.W_C / 2, 40.0, C.PLACA_Z0 - 0.6),
             (C.W_C / 2, 3.0, 12.0), (51.0, 92.0, 12.0)]

    def cel(x, y, z):
        return (int(round((z - origem[2]) / VOXEL)), int(round((C.H_C - y - origem[1]) / VOXEL)),
                int(round((x - origem[0]) / VOXEL)))
    presos = [m for m in miolo if material[cel(*m)]]
    if presos:
        R.falha("CC16", "ponto do miolo dentro de material, a regra nao o ve: " + ", ".join(
            f"({x:g}; {y:g}; {z:g})" for x, y, z in presos))
        return
    alcancado = [m for m in miolo if ar[cel(*m)]]
    if not alcancado:
        nota = "" if not vaza.any() else f"; so rebaixos na superficie ({int(vaza.sum())} voxels)"
        R.ok("CC16", f"a caixa fechada e estanque: em voxels de {VOXEL:g} mm, com a espuma no canal, a lente na fita, "
                     "a manta do teclado contra a tampa, os aneis do tampao e o ePTFE sobre os furos do fundo, o ar "
                     f"de fora nao chega ao miolo (entre a placa e a tela, sob a placa e nas duas pontas){nota}")
        return
    # where the air gets in: the leaking voxels next to the outside, in 3 mm cells
    entra = vaza & _vizinhos(ar & ~dentro)
    zs, ys, xs = np.nonzero(entra if entra.any() else vaza)
    pts = np.c_[xs, ys, zs] * VOXEL + np.array(origem)
    grupos = {}
    for p in pts:
        grupos.setdefault(tuple(np.floor(p / 3.0).astype(int)), []).append(p)
    lugares = []
    for g in sorted(grupos.values(), key=len, reverse=True)[:12]:
        c = np.mean(g, axis=0)
        lugares.append(f"({c[0]:.1f}; {C.H_C - c[1]:.1f}; {c[2]:.1f})")
    R.falha("CC16", f"a caixa fechada vaza: o ar de fora entra em {int(vaza.sum())} voxels de dentro; entra perto de "
                    f"(x; y da planta; z) " + ", ".join(lugares))


def regra_parafusos(R: Regras, cx, solidos, malhas, refs) -> None:
    erros, notas = [], []
    furo = {"tampa": C.FURO_CEGO_TAMPA, "placa": C.PLACA_Z0 - C.FUNDO, "quadro": C.FURO_QUADRO}
    for nome, (L, aperto) in PARAFUSOS.items():
        morde = L - aperto
        if morde < MORDIDA_MIN[nome] - 1e-9:
            erros.append(f"M2x{L:g} da {nome} morde {morde:.1f} mm (minimo {MORDIDA_MIN[nome]:g})")
        if morde > furo[nome] - 0.5 + 1e-9:
            erros.append(f"M2x{L:g} da {nome} chega a menos de 0,5 do fundo do furo de {furo[nome]:.1f}")
        notas.append(f"M2x{L:g} da {nome} morde {morde:.1f} de {furo[nome]:.1f}")
    ps = parafusos(cx)
    solidos.update(ps)
    vizinhos = ("tampa", "concha", "display", "placa", "celula", "quadro", "teclado", "plugue-J102", "fios-J102",
                "plugue-J103", "fios-J103")
    pares = [(k, p) for k in ps for p in vizinhos if p in solidos]
    pares += [(k, r) for k in ps for r in refs]
    ch, to, ju = classificar(medir(pares, solidos, malhas))
    if ch or to or ju:
        erros.append("cabecas ou hastes: " + _lista(ch + to + ju))
    # the screwdriver: a 4 mm shank straight from each head, up for the
    # board's, down out of the floor for the lid's; the frame's go in on the
    # bench, the lid upside down, before it closes
    chave = []
    for k, s in ps.items():
        if "quadro" in k:
            continue
        bb = s.BoundingBox()
        x, y = (bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2
        if "tampa" in k:
            haste = cq.Solid.makeCylinder(2.0, 40.0, cq.Vector(x, y, bb.zmin - 40.0), cq.Vector(0, 0, 1))
        else:
            haste = cq.Solid.makeCylinder(2.0, 40.0, cq.Vector(x, y, bb.zmax), cq.Vector(0, 0, 1))
        presentes = ["concha"] if "tampa" in k else ["concha", "celula"]
        perto = [r for r in medir([("_h", p) for p in presentes] + ([("_h", r) for r in refs] if "placa" in k else []),
                                  {"_h": haste, **solidos}, malhas) if r["d"] < 0.3]
        if perto:
            chave.append(f"{k}: " + ", ".join(f"{r['b']} {r['d']:.2f}" for r in perto))
    if chave:
        erros.append("a chave nao desce reta: " + "; ".join(chave))
    if erros:
        R.falha("CC6", "; ".join(erros))
    else:
        R.ok("CC6", "; ".join(notas) + "; os da tampa entram por baixo, pelo fundo, e os do quadro pela orelha, na "
                    "bancada; cabecas e hastes livres; uma chave de 4 mm chega reta nos da tampa e da placa")


def pivo_tela(cx) -> tuple[float, float]:
    """The line (x, z, along y) the display turns about, from laid down on
    the foam pads (0 degrees) to stood on its tail edge over the board's
    left edge (90), its face to the left wall, where its tails go into J401
    and J402. Stood up, the LCD tail runs from J401's mouth along its
    stiffened end, bends up and climbs to the glass's edge; the line is the
    one a quarter turn about takes the glass from that pose to its place."""
    s = FITAS["J401"]["reforco"][1]
    g = fita_geometria(cx, "J401", FITA_H[1], s)
    xt = g["x_m"] - (s - FITA_ENTRA) - FITA_R
    zt = g["z_c"] + FITA_R + (FITA_COMP - s - math.pi * FITA_R / 2)
    qf, qu = (g["x_e"], g["z_s"]), (xt, zt)
    return (qu[0] + qf[1] + qf[0] - qu[1]) / 2, (qu[0] + qf[1] - qf[0] + qu[1]) / 2


def tela_girada(cx, corpo: cq.Shape, theta: float) -> cq.Shape:
    """The display turned theta degrees about its fold (pivo_tela)."""
    p, q = pivo_tela(cx)
    return corpo.rotate(cq.Vector(p, 0, q), cq.Vector(p, -1, q), theta)


def regra_montagem(R: Regras, cx, solidos, malhas, refs) -> None:
    """The assembly in the order of 13-montagem-da-caixa.md, each body along
    its way onto what is already in. 1. The cell down between the shell's
    walls. 2. The board, with its parts and the panels' plug, down onto its
    posts and bosses. 3. The display stood on its tail edge over the board's
    left edge (its tails into J401 and J402, the connectors' actuators
    closed), then laid down onto the foam pads, turning about its fold. 4.
    The lid with all it carries (the keypad, its frame screwed on with the
    pins in it, the lens, the facet's modules and cover) straight down onto
    the rest. A body that comes down passes over everything under its feet:
    what of the case stands above a body's lowest point, inside its plan, is
    what it went through. And the lid, coming down onto the rest: whatever
    of it ends up below the top of a body already in, inside that body's
    plan, went through the body; a pin ends on its switch's plunger, which
    it does not go through."""
    erros = []

    def desce(corpo, alvo: str):
        mn, mx = limites(corpo)
        prisma = caixa_xyz(mn, np.array([mx[0], mx[1], 60.0]))
        return volume_comum(prisma, solidos[alvo])

    v = desce(solidos["celula"], "concha")
    if v > 0.01:
        erros.append(f"a celula bate na concha ao descer ({v:.2f} mm3)")
    placa = [("placa", solidos["placa"])] + [(r, malhas[r]) for r in refs]
    placa += [(k, solidos[k]) for k in ("plugue-J103", "fios-J103") if k in solidos]
    for nome, corpo in placa:
        for alvo in ("concha", "celula"):
            v = desce(corpo, alvo)
            if v > 0.01:
                erros.append(f"{nome} bate na {alvo} ao descer a placa ({v:.2f} mm3)")
    # the display's turn, stood up to nearly laid down
    abaixo = ["concha", "placa", "celula"] + [k for k in solidos if k.startswith(
        ("espuma-", "plugue-J10", "fios-J10", "parafuso-placa"))]
    angulos = (90, 75, 60, 45, 30, 20, 10)
    for th in angulos:
        nome = f"tela-girada-{th}"
        solidos[nome] = tela_girada(cx, solidos["display"], th)
        res = medir([(nome, a) for a in abaixo] + [(nome, r) for r in refs], solidos, malhas)
        del solidos[nome]
        ch, to, _ju = classificar(res)
        if ch or to:
            erros.append(f"a tela a {th} graus bate em " + _lista(ch + to))
    # the lid with all it carries, down onto the rest: a deep cap, whose
    # walls come down round the board to the parting plane
    tampa = ["tampa", "teclado", "janelas-teclado", "quadro", "lente"]
    tampa += [k for k in solidos if k.startswith(("modulo-", "cobertura-", "pino-", "parafuso-quadro"))]
    embaixo = [(k, solidos[k]) for k in ("placa", "celula", "display", "antena")]
    embaixo += [(r, malhas[r]) for r in refs]
    embaixo += [(k, solidos[k]) for k in solidos
                if k.startswith(("plugue-J10", "fios-J10", "parafuso-placa", "espuma-", "fita-J40"))]
    # and what of the shell stands over the parting plane: the rib, the
    # cradle, the board's bosses and posts
    for i, (x0, y0, x1, y1) in enumerate(cx.nervuras + cx.nervuras_berco):
        z1 = C.FUNDO + 5.0 if i < len(cx.nervuras) else (cx.berco[5] if i - len(cx.nervuras) < 2 else C.FUNDO + 3.0)
        embaixo.append((f"nervura-{i + 1}", caixote(x0, y0, C.FUNDO, x1, y1, z1)))
    for i, (x, y) in enumerate(cx.bossas_placa + cx.pilares):
        embaixo.append((f"apoio-{i + 1}", _cilindro(x, y, C.BOSSA_PLACA_D / 2, C.FUNDO, C.PLACA_Z0)))
    for nome, corpo in embaixo:
        mn, mx = limites(corpo)
        sombra = caixa_xyz(np.array([mn[0], mn[1], -1.0]), mx)
        for parte in tampa:
            if parte.startswith("pino-") and nome.startswith("SW6"):
                continue
            v = volume_comum(sombra, solidos[parte])
            if v > 0.05:
                erros.append(f"{parte} atravessa {nome} ao baixar a tampa ({v:.2f} mm3)")
    if erros:
        R.falha("CC7", "; ".join(erros[:12]) + (f" e mais {len(erros) - 12}" if len(erros) > 12 else ""))
    else:
        R.ok("CC7", "na ordem: a celula desce entre as paredes da concha; a placa, com as pecas e o plugue do J103, "
                    "desce nos pilares e nas bossas; a tela, em pe sobre a borda esquerda da placa com as fitas nos "
                    f"conectores, deita sobre as espumas girando na dobra ({angulos[0]} a {angulos[-1]} graus) sem "
                    "tocar a concha, a placa, as pecas, os plugues nem os parafusos; a tampa, uma capa funda com o "
                    "teclado, o quadro aparafusado com os pinos, a lente, os modulos e a cobertura, desce sobre tudo "
                    "ate o plano de particao, cada pino ate o embolo da sua chave; nada atravessa nada")


# What a print takes, at its worst. The shell, the lid, the keypad's frame
# and its pins are nylon PA11 in MJF (HP's datasheet, Cpk 1,33: XY +-0,30
# up to 30 mm, +-0,36 to 50, +-0,44 to 80; Z +-0,42, +-0,62, +-1,18), on the
# size of the feature; the TPU parts (the keypad, the plug) FDM, IMPRESSAO a
# side. A fit is read a side, its terms summed (every part at its worst the
# same way) and in quadrature (parts that do not all err the same way).
IMPRESSAO = 0.1
MJF_XY = ((30.0, 0.30), (50.0, 0.36), (80.0, 0.44))
MJF_Z = ((30.0, 0.42), (50.0, 0.62), (80.0, 1.18))
TPU_APERTO = 0.3                 # what a TPU part may be pressed, a side, at its worst


def mjf(tamanho: float, z: bool = False) -> float:
    """The MJF tolerance (+-) on a feature of that size, along z or across."""
    faixas = MJF_Z if z else MJF_XY
    return next((t for lim, t in faixas if tamanho <= lim), faixas[-1][1])


def regra_tolerancias(R: Regras, cx) -> None:
    """CC14: every fit between a printed part and what goes in it, the print
    and the bought part each at its tolerance, a side. A fit fails when the
    quadrature closes it (a TPU part pressed, when it takes more than
    TPU_APERTO); one the sum alone closes goes to the coupons; a press fit
    must still press when the sum opens it."""
    j = junta()
    lado_celula = ((C.W_C - 2 * C.JUNTA_BANDA) - C.CELULA_W) / 2
    placa_ponta = (C.H_C - cx.secao_dentro(C.PLACA_Z1)["ye"]) - (C.PLACA_Y0 + C.PLACA_H)
    dx = cx.display[2] - cx.display[0]
    lx = cx.lente[2] - cx.lente[0]
    # (fit, clearance a side, terms a side, kind): "folga" must stay open,
    # "tpu" may close by TPU_APERTO, "aperto" (an interference) must still press
    ajustes = [
        ("a JDI (+-0,2) entre as abas da tampa", C.FOLGA_TELA, [0.1, mjf(dx) / 2], "folga"),
        ("a celula 705050 (50 +-0,5) entre as paredes da concha", lado_celula, [0.25, mjf(C.W_C) / 2], "folga"),
        ("a placa (+-0,2) contra a parede da ponta do USB-C", placa_ponta, [0.2, mjf(10.0) / 2], "folga"),
        ("a lente (+-0,1) no rebaixo", C.LENTE_FOLGA, [0.05, mjf(lx) / 2], "folga"),
        ("a capa da tecla (TPU) no furo da tampa", min(C.TECLA_FURO[0] - C.TECLA_CAPA[0],
                                                       C.TECLA_FURO[1] - C.TECLA_CAPA[1]) / 2,
         [IMPRESSAO, mjf(C.TECLA_FURO[0]) / 2], "tpu"),
        ("a janela translucida (TPU) no furo da tampa", C.JANELA_FOLGA, [IMPRESSAO, mjf(3.2) / 2], "tpu"),
        ("o pino na guia do quadro", (C.PINO_GUIA - C.PINO_D) / 2, [mjf(C.PINO_D) / 2, mjf(C.PINO_GUIA) / 2], "folga"),
        ("a cabeca do pino no alojamento", (C.PINO_ALOJAMENTO - C.PINO_CABECA) / 2,
         [mjf(C.PINO_CABECA) / 2, mjf(C.PINO_ALOJAMENTO) / 2], "folga"),
        ("o M2 no furo do fundo e da orelha do quadro", (C.FURO_M2 - 2.0) / 2, [mjf(C.FURO_M2) / 2], "folga"),
        ("a bossa da tampa no bolso da torre", C.TORRE_FOLGA,
         [mjf(C.BOSSA_D) / 2, mjf(2 * max(j["r_torres"])) / 2, (C.FURO_M2 - 2.0) / 2], "folga"),
        ("o ressalto da tampa no canal, de traves", (C.CANAL_LARG - C.RESSALTO_LARG) / 2,
         [mjf(C.RESSALTO_LARG) / 2, mjf(C.CANAL_LARG) / 2, mjf(C.H_C) / 2], "folga"),
        ("a bossa da tampa sobre o fundo da torre (a tampa assenta no labio)", C.VAO_BOSSA,
         [mjf(C.Z_PARTICAO - C.FUNDO - C.PE_BOSSA, True), mjf(C.Z_PARTICAO - C.FUNDO - C.PE_BOSSA - C.VAO_BOSSA, True)],
         "folga"),
        ("a capa do cabo USB-C na abertura, de largura", (C.USB_ABERTURA[0] - C.USB_CAPA[0]) / 2,
         [mjf(C.USB_ABERTURA[0]) / 2], "folga"),
        ("a capa do cabo USB-C na abertura, de altura", (C.USB_ABERTURA[1] - C.USB_CAPA[1]) / 2,
         [mjf(C.USB_ABERTURA[1]) / 2], "folga"),
        ("os aneis do tampao (TPU) na abertura", C.TAMPAO_ANEL[0], [IMPRESSAO, mjf(C.USB_ABERTURA[0]) / 2], "aperto"),
    ]
    out, erros, cupom = [], [], []
    for nome, folga, termos, tipo in ajustes:
        soma, quad = sum(termos), math.sqrt(sum(t * t for t in termos))
        pior_s, pior_q = folga - soma, folga - quad
        out.append(f"{nome} {folga:.2f} -> {pior_q:+.2f} / {pior_s:+.2f}")
        limite = -TPU_APERTO if tipo == "tpu" else 0.0
        if pior_q < limite - 1e-9:
            erros.append(f"{nome}: {folga:.2f} por lado, {pior_q:+.2f} em quadratura")
        elif pior_s < limite - 1e-9:
            cupom.append(f"{nome} ({pior_s:+.2f} somado)")
    if erros:
        R.falha("CC14", "ajuste que a tolerancia fecha: " + "; ".join(erros))
    else:
        R.ok("CC14", "MJF pela HP (Cpk 1,33) e TPU a 0,1 por lado, os ajustes ainda fecham (folga por lado, nominal "
                     "-> em quadratura / somada; um aperto de TPU, ate -0,3; um aperto, ainda apertado): " + "; ".join(out))
    if cupom:
        R.aviso("CC14", "fecham so com todas as pecas no pior lado, o cupom decide: " + "; ".join(cupom))
    # the key's stack, from the switch's plunger to the sheet: the pin floats
    # 0,3 in its pocket; the board, the bosses, the lid and the frame each at
    # their worst
    pilha = math.sqrt(0.08 ** 2 + 0.1 ** 2 + mjf(C.PLACA_Z0 - C.FUNDO, True) ** 2
                      + mjf(C.T_C - C.Z_PARTICAO, True) ** 2 + mjf(C.QUADRO_ESP, True) ** 2)
    folga_pino = C.Z_MANTA - C.PINO_CABECA_ESP - (C.Z_QUADRO1 - 0.7)
    R.aviso("CC14", f"o pino flutua {folga_pino:.2f} no alojamento e a pilha da tecla varia +-{pilha:.2f} em "
                    "quadratura: o comprimento do pino se acerta depois do cupom do teclado")


def regra_luz(R: Regras, cx) -> None:
    """CC8: each window of the keypad over its part, and the sky the light
    sensor sees through its window."""
    out, erros = [], []
    for ref, (x, y, _d) in cx.janelas.items():
        p = cx.pecas[ref]
        desvio = math.hypot(x - (C.PLACA_X0 + p["x"]), y - (C.PLACA_Y0 + p["y"]))
        if desvio > 0.3:
            erros.append(f"janela do {ref} a {desvio:.2f} mm dele")
        out.append(f"{ref} {desvio:.2f}")
    p = cx.pecas["U505"]
    d = cx.janelas["U505"][2]
    altura = C.T_C - (C.PLACA_Z1 + p["altura"])
    meio = math.degrees(math.atan((d / 2) / altura))
    if erros:
        R.falha("CC8", "; ".join(erros))
    else:
        R.ok("CC8", f"cada janela centrada na peca (desvio em mm: {', '.join(out)}); o sensor de luz ve o ceu num "
                    f"cone de +-{meio:.0f} graus pela janela de {d:g} mm, a {altura:.1f} mm dele; LEDs e sensor saem "
                    "pelas janelas translucidas do teclado, cada uma num tubo do quadro")


def friso_area(cx) -> float:
    """The area of the frame's ridge, as quadro_cq draws it."""
    z0, z1 = C.Z_QUADRO0, C.Z_QUADRO1
    placa = _uniao([ret_arred(*m, 1.0, z0, z1) for m in cx.mantas])
    topo = max(placa.Faces(), key=lambda f: f.Center().z).outerWire()
    return cq.Face.makeFromWires(_offset(topo, -0.1), [_offset(topo, -0.1 - C.FRISO_LARG)]).Area()


def regra_vedacao(R: Regras, cx, pecas) -> None:
    """CC9: what keeps the rain out. The foam in the groove, squeezed by the
    tongue as designed and at the parts' Z tolerances; the walls round each
    tower; the keypad's sheet squeezed by the frame's ridge all round; the
    glue lands of the lens and of the facet's cover; the plug's ribs."""
    erros, notas = [], []
    j = junta()
    # the foam: its squeeze, nominal and with the groove's depth and the
    # tongue's height each at their Z tolerance, in quadrature
    aperto = C.ESPUMA_JUNTA_ESP - (C.CANAL_PROF - C.RESSALTO_ALT)
    tol = math.hypot(mjf(C.CANAL_PROF, True), mjf(C.RESSALTO_ALT, True))
    lo, hi = (aperto - tol) / C.ESPUMA_JUNTA_ESP, (aperto + tol) / C.ESPUMA_JUNTA_ESP
    (erros if lo < 0.10 or hi > 0.50 else notas).append(
        f"espuma de {C.ESPUMA_JUNTA_ESP:g} no canal de {C.CANAL_PROF:g}: aperto de {aperto / C.ESPUMA_JUNTA_ESP:.0%}, "
        f"{lo:.0%} a {hi:.0%} com +-{tol:.2f} em z (faixa de 10 a 50 %)")
    # the tower walls: the groove's outside to each pocket outside the seal,
    # its inside to the one inside it
    paredes = [j["canal_fora" if fora_ else "canal_dentro"].distance(cq.Edge.makeCircle(r, cq.Vector(tx, ty, 0)))
               for (tx, ty), r, fora_ in zip(j["torres"], j["r_torres"], j["fora_da_junta"])]
    (erros if min(paredes) < C.TORRE_PAREDE - 1e-3 else notas).append(
        f"parede entre o canal e as torres: {min(paredes):.2f} mm no minimo")
    # the keypad: the ridge's squeeze, over its whole length
    area = friso_area(cx)
    v = volume_comum(pecas["quadro"], pecas["teclado"]) + volume_comum(pecas["quadro"], pecas["janelas-teclado"])
    cheio = v / (area * C.FRISO_APERTO)
    (erros if cheio < 0.98 else notas).append(
        f"friso do quadro: {C.FRISO_APERTO:g} na manta em {cheio:.0%} dos {area:.0f} mm2 dele")
    # the lens on its tape: the land round the window
    lx0, ly0, lx1, ly1 = cx.lente
    jx0, jy0, jx1, jy1 = cx.janela
    terra = min(jx0 - lx0, lx1 - jx1, jy0 - ly0, ly1 - jy1)
    (erros if terra < 1.0 - 1e-9 else notas).append(f"fita da lente: {terra:.2f} mm em volta da janela")
    # the facet's cover over its pockets
    cf = cx.cobertura_faceta
    terra = min(min(b[0] - cf[0], cf[2] - b[2], b[1] - cf[1], cf[3] - b[3]) for b in cx.bolsos_faceta)
    (erros if terra < 0.8 - 1e-9 else notas).append(f"cobertura da faceta: {terra:.2f} mm")
    # the plug's ribs, each a whole ring in the wall
    s = corpo()
    parede = s.cut(cavidades(cx)[1])
    a, larg = C.TAMPAO_ANEL
    anel = abertura_usb(cx, a).cut(abertura_usb(cx))
    inteiros = [anel.intersect(f).Volume() for f in faixas_tampao()]
    cheios = [r.Volume() / v for r, v in zip(aneis_tampao(cx, parede), inteiros)]
    (erros if min(cheios) < 0.95 else notas).append(
        f"tampao: dois aneis de {a:g} x {larg:g} a {', '.join(f'{d:g}' for d in C.TAMPAO_ANEIS)} da face, "
        + ", ".join(f"{c:.0%}" for c in cheios) + " do anel inteiro")
    if erros:
        R.falha("CC9", "; ".join(erros))
    else:
        R.ok("CC9", "; ".join(notas))
    R.aviso("CC9", "a conferir na peca: o aperto da espuma e do friso no cupom da junta e do teclado, as fendas dos "
                   "fios dos modulos, que se selam por dentro (o procedimento da montagem), e a perda do respiro do "
                   "buzzer na frequencia dele")


def balancos(s: cq.Shape, angulo: float = 44.0, tol: float = 0.05) -> list[dict]:
    """The regions that face down more steeply than `angulo` from vertical,
    off the bed: the triangles of the tessellation joined where they share
    a vertex. A region whose plan fits in 10.5 mm is a hole or a short
    bridge, and one 2.5 mm wide or less a ledge: a printer spans both. The
    rest is what the slicer would hold on supports."""
    verts, tris = s.tessellate(tol, 0.2)
    v = np.array([(p.x, p.y, p.z) for p in verts])
    f = np.array(tris)
    if len(f) == 0:
        return []
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    ln = np.maximum(np.linalg.norm(n, axis=1), 1e-12)
    area = ln / 2
    zmin = v[:, 2].min()
    pende = (n[:, 2] / ln < -math.cos(math.radians(angulo))) & \
            (np.minimum(np.minimum(a[:, 2], b[:, 2]), c[:, 2]) > zmin + 0.3)
    idx = np.nonzero(pende)[0]
    if len(idx) == 0:
        return []
    chave = {i: tuple(np.round(v[i], 2)) for i in np.unique(f[idx])}
    pai: dict = {}

    def raiz(k):
        while pai.setdefault(k, k) != k:
            pai[k] = pai[pai[k]]
            k = pai[k]
        return k
    for t in idx:
        ks = [chave[i] for i in f[t]]
        for k in ks[1:]:
            pai[raiz(k)] = raiz(ks[0])
    regioes: dict = {}
    for t in idx:
        r = raiz(chave[f[t][0]])
        g = regioes.setdefault(r, dict(area=0.0, pts=[]))
        g["area"] += area[t]
        g["pts"].append(v[f[t]].reshape(-1, 3))
    out = []
    for g in regioes.values():
        p = np.concatenate(g["pts"])
        mn, mx = p.min(0), p.max(0)
        lados = sorted((mx - mn)[:2])
        if g["area"] <= 15.0 or lados[1] <= 10.5:
            tipo = "furo ou ponte curta"
        elif lados[0] <= 2.5:
            tipo = "friso"
        else:
            tipo = "suporte"
        out.append(dict(area=g["area"], tipo=tipo, min=mn, max=mx))
    return sorted(out, key=lambda g: -g["area"])


def na_mesa(s: cq.Shape) -> cq.Shape:
    bb = s.BoundingBox()
    return s.translate(cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin))


# The shell, the lid, the keypad's frame and its pins are printed in nylon
# PA11 by a service, MJF (the owner's choice of 2026-10-27 and 2026-12-09):
# no supports, so no overhang counts, but a closed void keeps its powder.
# They go out as they sit in the case, the pins on a sprue. The keypad and
# the plug are TPU on an FDM printer, the keypad in two colours.
EM_PO = ("caixa-concha", "caixa-tampa", "caixa-quadro-teclado", "caixa-pinos-teclado")


def pinos_no_galho(pecas) -> cq.Shape:
    """The three pins side by side on a sprue under their heads, as one
    print: each upside down, its head on the sprue."""
    out = []
    for i, k in enumerate(sorted(k for k in pecas if k.startswith("pino-"))):
        p = na_mesa(pecas[k].rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180))
        out.append(p.translate(cq.Vector(5.0 * i, 0, 0.8)))
    galho = caixa_xyz((0.5, C.PINO_CABECA / 2 - 0.5, 0.0), (5.0 * (len(out) - 1) + 2.5, C.PINO_CABECA / 2 + 0.5, 0.81))
    return _uniao([galho, *out])


def para_imprimir(cx, pecas) -> dict[str, tuple[cq.Shape, str]]:
    """Each printed part as it lies on the bed, and its material."""
    plano = tampao_cq(cx, corpo(), cavidades(cx)[1], plana=True)
    # the keypad as it sits, the sheet's underside on the bed and the caps
    # up; its windows a second body of the same job, in the same place
    bb = pecas["teclado"].BoundingBox()
    v = cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin)
    return {
        "caixa-concha": (na_mesa(pecas["concha"]), "nylon PA11 em MJF, como fica na caixa"),
        "caixa-tampa": (na_mesa(pecas["tampa"]), "nylon PA11 em MJF, como fica na caixa"),
        "caixa-quadro-teclado": (na_mesa(pecas["quadro"]), "nylon PA11 em MJF, como fica na caixa"),
        "caixa-pinos-teclado": (pinos_no_galho(pecas), "nylon PA11 em MJF, os 3 num galho"),
        "caixa-teclado": (pecas["teclado"].translate(v), "TPU 95A preto, a manta na mesa"),
        "caixa-teclado-janelas": (pecas["janelas-teclado"].translate(v),
                                  "TPU 95A natural, no mesmo trabalho do teclado (duas cores)"),
        # the plug's face on the bed, its strap flat beside it
        "caixa-tampao-usb": (na_mesa(plano.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90)),
                             "TPU 95A, face de fora na mesa"),
    }


def regra_impressao(R: Regras, impressas: dict) -> None:
    """CC10: powder for the nylon parts (no closed void, where the powder
    would stay; until 2026-10-27, FDM for every part, the overhangs), the
    overhangs for the TPU parts; and the plates the design keeps thin,
    for the service's design rules."""
    erros, notas = [], []
    for nome, (s, _mat) in impressas.items():
        if nome in EM_PO:
            vazios = sum(len(sol.Shells()) - 1 for sol in s.Solids())
            (erros if vazios else notas).append(
                f"{nome}: em po, sem suporte, " + (f"{vazios} vazio(s) fechado(s) com o po preso" if vazios
                                                   else "nenhum vazio fechado"))
            continue
        regs = balancos(s)
        sup = [g for g in regs if g["tipo"] == "suporte"]
        if sup:
            maior = sup[0]
            texto = (f"{nome}: {sum(g['area'] for g in sup):.0f} mm2 com suporte, a maior regiao {maior['area']:.0f} mm2 "
                     f"em x {maior['min'][0]:.0f}-{maior['max'][0]:.0f}, y {maior['min'][1]:.0f}-{maior['max'][1]:.0f}, "
                     f"z {maior['min'][2]:.1f}")
            (erros if maior["area"] > 300.0 else notas).append(texto)
        else:
            notas.append(f"{nome}: sem suporte ({len(regs)} furos, pontes curtas e frisos)")
    if erros:
        R.falha("CC10", "; ".join(erros))
    else:
        R.ok("CC10", "; ".join(notas))
    R.aviso("CC10", "chapas finas do desenho, a conferir nas regras do servico: o labio sob a lente "
                    f"{C.TAMPA - C.LENTE_REBAIXO:.2f} mm, o fundo dos bolsos da faceta {C.FACETA_FUNDO:g}, as paredes "
                    f"do canal {C.CANAL_PAREDE:g} e das torres {C.TORRE_PAREDE:g}, o friso do quadro {C.FRISO_LARG:g}, "
                    f"as paredes dos tubos de luz {C.LUZ_PAREDE:g} e os pinos de {C.PINO_D:g}")


def regra_mesa(R: Regras, impressas: dict, mesa=(200.0, 200.0, 200.0)) -> None:
    grandes = []
    for nome, (s, _m) in impressas.items():
        bb = s.BoundingBox()
        if bb.xlen > mesa[0] or bb.ylen > mesa[1] or bb.zlen > mesa[2]:
            grandes.append(nome)
    if grandes:
        R.falha("CC11", "nao cabem numa mesa de 200 mm: " + ", ".join(grandes))
    else:
        maior = max(impressas.items(), key=lambda kv: kv[1][0].BoundingBox().xlen * kv[1][0].BoundingBox().ylen)
        bb = maior[1][0].BoundingBox()
        R.ok("CC11", f"todas cabem numa mesa de 200 mm; a maior, {maior[0]}, ocupa {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}")


# ------------------------------------------------------------- the files
def estanque(caminho: pathlib.Path) -> bool:
    """Every edge of the STL shared by exactly two triangles."""
    d = caminho.read_bytes()
    n = int.from_bytes(d[80:84], "little")
    a = np.frombuffer(d[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("x", "<u2")]))
    t = a["v"].reshape(-1, 3, 3).round(4)
    ids: dict = {}
    idx = np.array([[ids.setdefault(tuple(p), len(ids)) for p in tri] for tri in t])
    arestas = np.sort(np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]]), axis=1)
    _u, conta = np.unique(arestas, axis=0, return_counts=True)
    return bool(np.all(conta == 2))


def _dxf(nome: str, fora: cq.Wire, dentro: list | None = None) -> None:
    """A closed outline (and the ones inside it) as a DXF to cut from."""
    w = cq.Workplane("XY").add(cq.Face.makeFromWires(fora, dentro or []))
    cq.exporters.export(w, str(HERE / f"{nome}.dxf"))


def gravar(cx, impressas: dict) -> tuple[list[str], list[str]]:
    out, furados = [], []
    for nome, (s, mat) in impressas.items():
        stl, step = HERE / f"{nome}.stl", HERE / f"{nome}.step"
        cq.exporters.export(s, str(stl), tolerance=0.02, angularTolerance=0.1)
        cq.exporters.export(s, str(step))
        if not estanque(stl):
            furados.append(stl.name)
        out.append(f"{stl.name} e {step.name} ({mat})")
    # what is cut from film or sheet: the outline, flat, as DXF
    j = junta()
    cf = cx.cobertura_faceta
    lx0, ly0, lx1, ly1 = cx.lente
    jx0, jy0, jx1, jy1 = cx.janela
    cortes = [
        ("caixa-cobertura-faceta", _retangulo(0.0, 0.0, cf[2] - cf[0], cf[3] - cf[1], 0.5, 0.0), None,
         f"{cf[2] - cf[0]:.2f} x {cf[3] - cf[1]:.2f}, PC ou PET de {C.COBERTURA_ESP:g}, transparente"),
        # the lens and, inside it, the clear window: the rest printed black
        # on its underside
        ("caixa-lente", _retangulo(0.0, 0.0, lx1 - lx0, ly1 - ly0, C.LENTE_R, 0.0),
         [_retangulo(jx0 - lx0, ly1 - jy1, jx1 - lx0, ly1 - jy0, 1.0, 0.0)],
         f"{lx1 - lx0:.2f} x {ly1 - ly0:.2f}, vidro temperado de {C.LENTE_ESP:g} com antirreflexo, a borda preta por baixo"),
        ("caixa-junta-espuma", j["espuma_fora"], [j["espuma_dentro"]],
         f"anel de {C.ESPUMA_JUNTA_LARG:g} de largura, espuma de silicone de celulas fechadas de {C.ESPUMA_JUNTA_ESP:g} (1/8 pol.)"),
    ]
    for nome, _furos, (x0, y0, x1, y1) in cx.respiros:
        cortes.append((f"caixa-eptfe-{nome}", _retangulo(0.0, 0.0, x1 - x0 - 0.2, y1 - y0 - 0.2, 0.5, 0.0), None,
                       f"{x1 - x0 - 0.2:.2f} x {y1 - y0 - 0.2:.2f}, membrana de ePTFE adesiva"))
    for nome, fora, dentro, texto in cortes:
        _dxf(nome, fora, dentro)
        out.append(f"{nome}.dxf ({texto})")
    return out, furados


def main() -> int:
    t0 = time.time()
    pecas_placa = C.ler_placa()
    cx = C.Caixa(pecas_placa)
    pecas = construir(cx)
    solidos = dict(pecas)
    solidos.update(comprados(cx))
    # the frame is measured without its ridge, which presses into the
    # sheet by design (CC9 measures that)
    solidos["quadro"] = quadro_cq(cx, friso=False)
    corpos = placa_por_peca(set(pecas_placa))
    refs = sorted(r for r in corpos if r in pecas_placa)
    malhas = {r: corpos[r] for r in refs}
    R = Regras()
    print("== regras da caixa montada")
    regra_solidos(R, pecas, cx)
    regra_furos(R, cx)

    # CC3: every pair that meets
    modulos = [k for k in pecas if k.startswith("modulo-")]
    pinos = [k for k in pecas if k.startswith("pino-")]
    cobs = [k for k in pecas if k.startswith("cobertura-")]
    na_tampa = ["teclado", "janelas-teclado", "quadro"] + pinos
    pares = [(p, r) for p in ["concha", "tampa", "display", "celula", "tampao", "antena", "quadro"] + pinos for r in refs]
    pares += [("concha", "tampa"), ("concha", "placa"), ("tampa", "placa"), ("tampa", "display"), ("concha", "display"),
              ("concha", "celula"), ("tampa", "celula"), ("placa", "celula"), ("placa", "display"),
              ("concha", "tampao"), ("tampa", "tampao"), ("antena", "concha"), ("antena", "tampa"), ("antena", "placa"),
              ("lente", "tampa"), ("lente", "display"), ("junta-espuma", "concha"), ("junta-espuma", "tampa"),
              ("quadro", "teclado"), ("quadro", "janelas-teclado")]
    pares += [(k, p) for k in na_tampa for p in ("tampa", "display", "placa", "concha", "celula")]
    pares += [(k, p) for k in pinos for p in ("quadro", "teclado")]
    pares += [(k, p) for k in modulos for p in ("tampa", "concha", "display")]
    pares += [(k, p) for k in cobs for p in ("concha", "tampa")]
    pares += [(k, p) for k in solidos if k.startswith("eptfe-") for p in ("concha", "celula")]
    espumas = [k for k in solidos if k.startswith("espuma-")]
    pares += [(k, p) for k in espumas for p in ["tampa", "placa", "display", "quadro"] + refs]
    res = medir(pares, solidos, malhas)
    choques, toques, justas = classificar(res)
    if choques or toques or justas:
        R.falha("CC3", f"{len(choques)} sobrepostas, {len(toques)} encostadas sem ser o desenho, "
                       f"{len(justas)} a menos de {FOLGA_MIN} mm: " + _lista(choques + toques + justas))
    else:
        menores = sorted((r for r in res if r["d"] >= 1e-3 and not _casa(f"{r['a']}|{r['b']}", list(JUSTAS))),
                         key=lambda r: r["d"])[:3]
        R.ok("CC3", f"{len(res)} pares medidos, nada sobreposto; os contatos sao os do desenho (tampa na concha e na "
                    "espuma, placa nos apoios, manta na tampa, pino no embolo, lente e modulos na fita); as menores "
                    "folgas: " + "; ".join(f"{r['a']} x {r['b']} {r['d']:.2f}" for r in menores))
    regra_lente(R, cx)
    regra_conectores(R, cx, solidos, malhas, refs)
    regra_fitas(R, cx, solidos, malhas, refs)
    regra_chicote(R, cx, solidos, malhas, refs)
    regra_parafusos(R, cx, solidos, malhas, refs)
    regra_montagem(R, cx, solidos, malhas, refs)
    regra_luz(R, cx)
    regra_vedacao(R, cx, pecas)
    regra_tolerancias(R, cx)
    regra_estanque(R, cx, solidos)
    impressas = para_imprimir(cx, pecas)
    regra_impressao(R, impressas)
    regra_mesa(R, impressas)

    linhas = []
    if not R.falhas("caixa"):
        linhas, furados = gravar(cx, impressas)
        if furados:
            R.falha("CC12", "STL gravado com aresta solta ou de mais de duas faces: " + ", ".join(furados))
        else:
            R.ok("CC12", f"os {len(impressas)} STL gravados sao estanques: cada aresta em exatamente duas faces")
    falhas = R.falhas("caixa")
    print(f"== {sum(1 for x in R.linhas if x[0] == 'ok')} cumpridas, {len(R.falhas('caixa'))} violadas na caixa, "
          f"{len(R.falhas('placa'))} na placa, {sum(1 for x in R.linhas if x[0] == 'a conferir')} a conferir")
    if falhas:
        print("== os arquivos para imprimir NAO valem: a caixa ainda viola regras")
    else:
        print("== arquivos para imprimir")
        for linha in linhas:
            print("  " + linha)
    print("== vistas")
    vistas(cx, pecas)
    print(f"{time.time() - t0:.0f} s")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
