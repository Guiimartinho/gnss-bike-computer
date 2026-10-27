"""The case as real solids: a dry run of the device assembled with every
part at its real size, the files to print, and the assembly in pictures.

make_caixa.py draws the case as boxes, wall segments and prisms. This
script replays that same drawing code with each primitive made a CadQuery
solid (MalhaCQ), so the geometry still lives in one place, and puts in it
everything the device holds: the board with every component's own body
(kicad-cli's GLB, one node per reference), the display, the AliExpress
705050 cell, the keys and their membrane, the six solar modules and their
covers, the facet, the TPU plug of the USB-C, the screws, and the mated
plugs of J102 and J103 and a USB-C cable's overmold, at the sizes of JST's
assembly layouts and of the USB-IF's overmold. Then, as the BC-250 case's
dry run does:

  CC1   every printed part is one closed solid
  CC2   the board's holes on the case's screw bosses (the board file's own
        H1 and H2, not the case's copy of them)
  CC3   every pair that meets: OCCT's exact distance, a clash being a shared
        volume or a body's vertex inside a solid
  CC4   the bevel modules in their pockets, off the shell
  CC5   the connectors mated: the USB-C cable home, the battery's and the
        panels' plugs with their wires, the display's tails folded home
  CC6   the screws: how much bites, their heads, the screwdriver's way in
  CC7   the assembly in its order, each part brought down onto the ones
        before it without passing through any
  CC8   the light: the LEDs' and the light sensor's windows over them
  CC9   the seals: the glue lands of the covers, the membrane, the sensor's
        disk and the USB-C plug
  CC10  printing: the regions each part would hang over the bed in the
        orientation it prints in
  CC11  each part on a printer's bed
  CC12  every STL written is watertight: each edge in exactly two faces
  CC13  the display's two tails: their reach folded in a C, and the room the fold takes

A rule on the case stops the print files; a rule on the board (a plug that
lands on a component) is reported apart, for the board's next revision.
Only when every case rule passes are the files written: each printed part
as STEP and STL, lying as it prints, and the outlines of the parts cut
from film or sheet as DXF. With --imagens, the assembly step by step, in
docs/img/hardware/montagem/.

The frame: make_caixa.py works in the board's plan, y down and z up, a
mirror image of the real thing. Here every point goes to (x, H_C - y, z):
right-handed, the USB-C end at y = 0, the case seen from above.

It needs CadQuery 2.x (the owner's .venv-cad); make_caixa.py imports
PyMuPDF only for its PDF, so a stand-in module takes its place here.

    <venv-cad>/python -I hardware_gnssbike/caixa/caixa_cad.py              # the rules, then the files
    <venv-cad>/python -I hardware_gnssbike/caixa/caixa_cad.py --imagens    # and the assembly in pictures
"""
from __future__ import annotations

import fnmatch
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


def chanfro_cq(self, m: MalhaCQ, lado: str, dz: float) -> None:
    """Caixa._chanfro as solids: the plain bevel minus the cover recess, the
    module pockets and the wire slots, each cut out of it. make_caixa.py
    draws each y span's section as one polygon; a cut keeps the drawing's
    meaning even where a pocket would reach out of the bevel, so CC4 sees
    it, where the polygon would cross itself."""
    g = self._geo_chanfro(dz)
    P, c, e, t, h, k = g["P"], C.COBERTURA_ESP, C.MODULO_BOLSO, g["t"], g["h_mod"], C.CHANFRO_DESLOC_MOD
    fs = C.FIO_CHANFRO_S / 2
    y0, y1 = C.CHANFRO_Y
    corpo = _prisma_xz(self._espelhar(lado, self._limpar([g["A"], g["B"], g["C"], g["D"], g["E"]])), y0, y1)
    # past the slope's ends, so the cuts leave no skin
    ext = 0.5
    sa, sb = (g["A"][0] - g["s"][0] * ext, g["A"][1] - g["s"][1] * ext), \
             (g["B"][0] + g["s"][0] * ext, g["B"][1] + g["s"][1] * ext)
    sa_, sb_ = (g["A_"][0] - g["s"][0] * ext, g["A_"][1] - g["s"][1] * ext), \
               (g["B_"][0] + g["s"][0] * ext, g["B_"][1] + g["s"][1] * ext)
    fora = [(sa[0] + g["nrm"][0], sa[1] + g["nrm"][1]), (sb[0] + g["nrm"][0], sb[1] + g["nrm"][1])]
    faixa = self._espelhar(lado, [fora[0], fora[1], sb_, sa_])
    bolso = self._espelhar(lado, [P(k - h, c - 0.01), P(k + h, c - 0.01), P(k + h, c + e), P(k - h, c + e)])
    fenda = self._espelhar(lado, [P(k - fs, c + e - 0.01), P(k + fs, c + e - 0.01), P(k + fs, t + 1.0),
                                  P(k - fs, t + 1.0)])
    cortes = []
    for l_, a, b in self.modulos_chanfro:
        if l_ == lado:
            cortes.append(_prisma_xz(faixa, a - C.COBERTURA_FOLGA, b + C.COBERTURA_FOLGA))
            cortes.append(_prisma_xz(bolso, a, b))
    for l_, a, b in self.furos_fio_chanfro:
        if l_ == lado:
            cortes.append(_prisma_xz(fenda, a, b))
    m._mais(corpo.cut(*cortes) if cortes else corpo)


def construir(cx) -> dict[str, cq.Shape]:
    """Each part of the case in place, in the printer's frame."""
    original = C.Malha
    C.Malha = MalhaCQ
    cx._chanfro = types.MethodType(chanfro_cq, cx)
    try:
        pecas = {"concha": cx.concha().solido(), "tampa": cx.tampa(C.TAMPA_Z0).solido(),
                 "faceta": cx.faceta_3d().solido()}
        pecas["pinos"] = cq.Compound.makeCompound(cx.pinos_faceta_3d().solidos)
        for i in range(len(cx.teclas)):
            pecas[f"tecla-{i + 1}"] = cx.tecla_3d(i).solido()
        pecas["membrana"] = cx.membrana_3d().solido()
        pecas["tampao"] = cx.tampao_3d().solido()
        cob, mod = cx.coberturas_e_modulos_3d()
        nomes = ["cobertura-faceta"] + [f"cobertura-chanfro-{k + 1}" for k in range(len(cx.modulos_chanfro))]
        if cx.rebaixo_sensor:
            nomes.append("disco-sensor")
        for nome, s in zip(nomes, cob.solidos):
            pecas[nome] = s
        for k, s in enumerate(mod.solidos):
            pecas[f"modulo-{k + 1}"] = s
    finally:
        C.Malha = original
        del cx._chanfro
    return pecas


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
    """The board's laminate, the display's glass and the cell, where
    make_caixa.py places them (the cell with its protection board's end)."""
    dx0, dy0, dx1, dy1 = cx.display
    cel = cx.celula
    return {
        "placa": caixote(C.PLACA_X0, C.PLACA_Y0, C.PLACA_Z0,
                         C.PLACA_X0 + C.PLACA_W, C.PLACA_Y0 + C.PLACA_H, C.PLACA_Z1),
        "display": caixote(dx0, dy0, C.DISPLAY_Z0, dx1, dy1, C.DISPLAY_Z1),
        "celula": caixote(cel[0], cel[1], C.CELULA_Z0, cel[2], cel[3], C.CELULA_Z1),
    }


# ISO 7045 M2 pan head (diameter, height) and the screws the case takes:
# length, and what each goes through before it bites into its boss
CABECA_M2 = (4.0, 1.6)
NUCLEO_M2 = 1.6                    # the core a self-tapping screw leaves in the boss
MORDIDA_MIN = 5.0                  # 2,5 x d of thread in PETG
PARAFUSOS = {"tampa": (8.0, C.TAMPA), "placa": (6.0, C.PLACA_ESP)}


def parafusos(cx) -> dict[str, cq.Shape]:
    """Each screw, head on its seat and core down its boss."""
    d, k = CABECA_M2
    out = {}
    lugares = [("tampa", i, x, y, C.T_C) for i, (x, y) in enumerate(C.PARAFUSO_TAMPA)]
    lugares += [("placa", i, x, y, C.PLACA_Z1) for i, (x, y) in enumerate(cx.bossas_placa)]
    for nome, i, x, y, z in lugares:
        L, _ = PARAFUSOS[nome]
        cabeca = cq.Solid.makeCylinder(d / 2, k, plano(x, y, z), cq.Vector(0, 0, 1))
        haste = cq.Solid.makeCylinder(NUCLEO_M2 / 2, L, plano(x, y, z - L), cq.Vector(0, 0, 1))
        out[f"parafuso-{nome}-{i + 1}"] = cabeca.fuse(haste).clean()
    return out


# The plug that mates each side-entry wire-to-board connector, from JST's
# assembly layouts: how far the mated housing stands out of the header's
# mouth, its width (the housing with its grip protrusions), the mated
# height, and the run of its wires out of the housing's back - a band at
# mid-height, as thick as the wire, which may pass over a chip resistor
# but not over a taller part.
#   SH (J102, SHR-06V-S-B in SM06B-SRSS-TB): mated length (6.25) over a
#   4.25 header, height (2.95), housing 9.0 wide with protrusions.
#   ZH (J103, ZHR-4 in S4B-ZR-SM4A-TF): mated length (7.4) over a 5.0
#   body, height (3.7), housing B = 7.5.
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
# design: a tape under a module, the air between a key and its membrane
CONTATOS = ["concha|tampa", "concha|placa", "membrana|tampa", "concha|tampao", "tampa|tampao",
            "tampa|faceta", "pinos|tampa", "pinos|faceta", "cobertura-chanfro-*|tampa",
            # the bevel's strip runs from the shell wall's top to the lid's
            "cobertura-chanfro-*|concha",
            "cobertura-faceta|faceta", "disco-sensor|tampa", "parafuso-tampa-*|tampa",
            "parafuso-tampa-*|concha", "parafuso-placa-*|placa", "parafuso-placa-*|concha",
            "tecla-*|SW6*"]
JUSTAS = {"modulo-*|tampa": 0.15, "modulo-*|faceta": 0.15, "tecla-*|membrana": 0.15,
          "display|tampa": 0.2, "tampa|display": 0.2}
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
        elif r["d"] < 1e-3 and not sobrepoe and not contato and not _casa(par, JUSTAS):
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


def regra_solidos(R: Regras, pecas: dict) -> None:
    ruins = []
    for nome in ("concha", "tampa", "faceta", "tampao") + tuple(k for k in pecas if k.startswith("tecla-")):
        s = pecas[nome]
        if len(s.Solids()) != 1 or not s.isValid():
            ruins.append(f"{nome} sai em {len(s.Solids())} solido(s), valido {s.isValid()}")
    ruins += MalhaCQ.avisos
    if ruins:
        R.falha("CC1", "; ".join(ruins))
    else:
        R.ok("CC1", "concha, tampa, faceta, tampao e as teclas: um solido fechado cada")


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


def regra_conectores(R: Regras, cx, solidos, malhas, refs) -> None:
    pc = cx.pecas
    pares_caixa, pares_placa = [], []
    for ref, m in PLUGUES.items():
        corpo, fios = plugue(pc[ref], m)
        for nome, s in ((f"plugue-{ref}", corpo), (f"fios-{ref}", fios)):
            solidos[nome] = s
            pares_caixa += [(nome, p) for p in ("concha", "tampa", "display", "celula", "faceta")]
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
# ways, into J402), from its spec (Rev.02 p. 34) and the schematic review's
# display card (.claude/reviews/2026-10-18-esquematico/out/cards/
# display-dual.md): 11,51 long from the panel's envelope line, which sits
# 0,82 inside the union of the outlines (the union's edge is the Sharp's
# glass); 0,3 straight before the fold; folded back under the glass in a
# tight C, two 90-degree bends of 0,6 on the centre line (the JDI allows an
# inner radius down to 0,45, the tail is 0,3 thick); into the connector 1,5,
# its centre 0,45 over the board. Where the tail leaves the glass, 1,1 +-
# 0,5 above the panel's back, was read off the scaled side view: it is the
# one number the drawings do not give, and the one the reach hangs on.
FITA_COMP, FITA_RETA, FITA_R, FITA_ESP = 11.51, 0.3, 0.6, 0.3
FITA_SAIDA = (0.6, 1.1, 1.6)                      # over the panel's back: low, nominal, high
FITA_ENTRA, FITA_ALT_CONECTOR = 1.5, 0.45
JDI_BORDA = C.MD.PAINEIS_X[0] + 0.82              # the JDI's tail edge, on the board's x
FITAS = {"J401": 5.5, "J402": 3.0}                # each tail's width


def fita_precisa(cx, ref: str, saida: float) -> float:
    """The tail a C fold takes from the panel's edge into the connector."""
    p = cx.pecas[ref]
    x_e = C.PLACA_X0 + JDI_BORDA
    x_m = C.PLACA_X0 + p["fab"][0]
    dz = (C.DISPLAY_Z0 + saida) - (C.PLACA_Z1 + FITA_ALT_CONECTOR)
    return 2 * FITA_RETA + (math.pi - 2) * FITA_R + dz + (x_m - x_e) + FITA_ENTRA


def fita_solido(cx, ref: str, saida: float = 1.1) -> cq.Shape:
    """A tail folded home, up to its connector's mouth (what goes into the
    connector is the connector's business): the straight out of the glass,
    the C as the box it turns in, and the run back over the board."""
    p = cx.pecas[ref]
    w = FITAS[ref]
    yc = C.PLACA_Y0 + p["y"]
    x_e = C.PLACA_X0 + JDI_BORDA
    x_d = x_e - FITA_RETA
    x_m = C.PLACA_X0 + p["fab"][0]
    z_s = C.DISPLAY_Z0 + saida
    z_c = C.PLACA_Z1 + FITA_ALT_CONECTOR
    t2 = FITA_ESP / 2
    y0, y1 = yc - w / 2, yc + w / 2
    topo = caixote(x_d, y0, z_s - t2, x_e, y1, z_s + t2)
    dobra = caixote(x_d - FITA_R - t2, y0, z_c - t2, x_d, y1, z_s + t2)
    baixo = caixote(x_d, y0, z_c - t2, x_m, y1, z_c + t2)
    return topo.fuse(dobra, baixo).clean()


def regra_fitas(R: Regras, cx, solidos, malhas, refs) -> None:
    """The display's tails: whether each reaches its connector folded in a C,
    for where it may leave the glass; and the room the fold takes, against
    the lid's bevel, the board and its parts."""
    alcance, nominal = [], []
    for ref in FITAS:
        sobra = [FITA_COMP - fita_precisa(cx, ref, s) for s in FITA_SAIDA]
        nominal.append(sobra[1])
        alcance.append(f"{ref}: {sobra[1]:+.2f} mm (saindo a {FITA_SAIDA[0]:g}: {sobra[0]:+.2f}; "
                       f"a {FITA_SAIDA[2]:g}: {sobra[2]:+.2f})")
    texto = ("fitas da tela dobradas em C (duas curvas de 0,6) ate 1,5 mm dentro do conector, saindo do vidro a "
             f"{FITA_SAIDA[1]:g} +- 0,5 mm do fundo dele: " + "; ".join(alcance))
    if min(nominal) < 0:
        R.falha("CC13", texto + ". A fita nao alcanca", area="tela")
    else:
        R.aviso("CC13", texto + ". Medir com a tela na mao a altura em que cada fita sai do vidro e o comprimento dela",
                area="tela")
    pares = []
    for ref in FITAS:
        nome = f"fita-{ref}"
        solidos[nome] = fita_solido(cx, ref)
        pares += [(nome, p) for p in ("tampa", "concha", "placa", "celula")]
        pares += [(nome, r) for r in refs if r != ref]
    res = medir(pares, solidos, malhas)
    ch, to, ju = classificar(res)
    if ch or to:
        R.falha("CC13", "as fitas dobradas batem em: " + _lista(ch + to))
    else:
        perto = sorted(res, key=lambda r: r["d"])[:3]
        R.ok("CC13", "as duas fitas dobradas passam livres do chanfro da tampa, da placa e das pecas; as menores folgas: "
                     + "; ".join(f"{r['a']} x {r['b']} {r['d']:.2f}" for r in perto)
                     + ("" if not ju else "; justas: " + _lista(ju)))


def regra_parafusos(R: Regras, cx, solidos, malhas, refs) -> None:
    erros, notas = [], []
    furo = {"tampa": C.TAMPA_Z0 - C.FUNDO, "placa": C.PLACA_Z0 - C.FUNDO}
    for nome, (L, aperto) in PARAFUSOS.items():
        morde = L - aperto
        if morde < MORDIDA_MIN - 1e-9:
            erros.append(f"M2x{L:g} da {nome} morde {morde:.1f} mm (minimo {MORDIDA_MIN:g})")
        if morde > furo[nome] - 0.5:
            erros.append(f"M2x{L:g} da {nome} passa do fundo do furo de {furo[nome]:.1f}")
        notas.append(f"M2x{L:g} da {nome} morde {morde:.1f} de {furo[nome]:.1f}")
    ps = parafusos(cx)
    solidos.update(ps)
    pares = [(k, p) for k in ps for p in ("tampa", "concha", "faceta", "display", "placa", "celula")]
    pares += [(k, r) for k in ps for r in refs]
    ch, to, ju = classificar(medir(pares, solidos, malhas))
    if ch or to or ju:
        erros.append("cabecas ou hastes: " + _lista(ch + to + ju))
    # the screwdriver: a 4 mm shank straight up from each head
    chave = []
    for k, s in ps.items():
        bb = s.BoundingBox()
        x, y = (bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2
        haste = cq.Solid.makeCylinder(2.0, 40.0, cq.Vector(x, y, bb.zmax), cq.Vector(0, 0, 1))
        presentes = ["faceta", "tampa"] if "tampa" in k else ["concha", "celula"]
        perto = [r for r in medir([("_h", p) for p in presentes] + ([("_h", r) for r in refs] if "placa" in k else []),
                                  {"_h": haste, **solidos}, malhas) if r["d"] < 0.3]
        if perto:
            chave.append(f"{k}: " + ", ".join(f"{r['b']} {r['d']:.2f}" for r in perto))
    if chave:
        erros.append("a chave nao desce reta: " + "; ".join(chave))
    if erros:
        R.falha("CC6", "; ".join(erros))
    else:
        R.ok("CC6", "; ".join(notas) + "; cabecas e hastes livres; uma chave de 4 mm desce reta em cada um")


def regra_montagem(R: Regras, cx, solidos, malhas, refs) -> None:
    """The assembly, each step brought straight down onto what is already
    in. A body that comes down passes over everything under its own feet:
    what of the case stands above a body's lowest point, inside its plan,
    is what it would have gone through on the way. And for the lid, which
    comes down onto the rest: whatever of it ends up below the top of a
    body already in, inside that body's plan, went through the body."""
    erros = []

    def desce(corpo, alvo: str):
        mn, mx = limites(corpo)
        prisma = caixa_xyz(mn, np.array([mx[0], mx[1], 60.0]))
        return volume_comum(prisma, solidos[alvo])

    # 1. the cell into the shell, 2. the board with its parts and the
    # panels' plug into the shell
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
    # 3. the lid with all it carries, down onto the shell and the board
    tampa = ["tampa", "faceta", "display", "membrana", "pinos"] + \
            [k for k in solidos if k.startswith(("tecla-", "modulo-", "cobertura-", "disco-"))]
    embaixo = [("placa", solidos["placa"]), ("celula", solidos["celula"])] + [(r, malhas[r]) for r in refs]
    embaixo += [(k, solidos[k]) for k in solidos if k.startswith(("plugue-J102", "fios-J102", "parafuso-placa"))]
    for nome, corpo in embaixo:
        mn, mx = limites(corpo)
        sombra = caixa_xyz(np.array([mn[0], mn[1], -1.0]), mx)
        for parte in tampa:
            if _casa(f"{parte}|{nome}", CONTATOS):
                continue            # the key comes down onto its plunger
            v = volume_comum(sombra, solidos[parte])
            if v > 0.05:
                erros.append(f"{parte} atravessa {nome} ao baixar a tampa ({v:.2f} mm3)")
    if erros:
        R.falha("CC7", "; ".join(erros[:12]) + (f" e mais {len(erros) - 12}" if len(erros) > 12 else ""))
    else:
        R.ok("CC7", "na ordem: a celula desce entre as nervuras; a placa, com as pecas e o plugue do J103, desce "
                    "nos pilares e nas bossas; a tampa, com a tela, as teclas, a membrana, a faceta, os modulos "
                    "e as coberturas, desce na concha; nada atravessa nada no caminho")


def regra_luz(R: Regras, cx) -> None:
    out, erros = [], []
    janelas = [("D601", cx.furo_led)] + list(cx.furos_led_carga.items()) + [("U505", cx.furo_sensor)]
    for ref, f in janelas:
        if not f:
            erros.append(f"{ref} sem janela")
            continue
        p = cx.pecas[ref]
        fx, fy = (f[0] + f[2]) / 2, (f[1] + f[3]) / 2
        desvio = math.hypot(fx - (C.PLACA_X0 + p["x"]), fy - (C.PLACA_Y0 + p["y"]))
        if desvio > 0.3:
            erros.append(f"janela do {ref} a {desvio:.2f} mm dele")
        out.append(f"{ref} {desvio:.2f}")
    p = cx.pecas["U505"]
    altura = C.T_C - (C.PLACA_Z1 + p["altura"])
    meio = math.degrees(math.atan((C.SENSOR_FURO / 2) / altura))
    if erros:
        R.falha("CC8", "; ".join(erros))
    else:
        R.ok("CC8", f"cada janela centrada na peca (desvio em mm: {', '.join(out)}); o sensor de luz ve o ceu num "
                    f"cone de +-{meio:.0f} graus pela janela de {C.SENSOR_FURO:g} mm, a {altura:.1f} mm dele; "
                    "os LEDs saem pela membrana translucida, o sensor por um disco proprio, fora dela")


def regra_vedacao(R: Regras, cx) -> None:
    """The glue lands that keep the rain out, mm of contact all round."""
    erros, notas = [], []
    # the membrane over the keys' holes and the LED windows under it
    rx = cx.rebaixo_membrana
    furos = cx.furos_teclas + [f for f in [cx.furo_led] + list(cx.furos_led_carga.values()) if f and
                               rx[0] <= f[0] and f[2] <= rx[2] and rx[1] <= f[1] and f[3] <= rx[3]]
    terra = min(min(f[0] - rx[0], rx[2] - f[2], f[1] - rx[1], rx[3] - f[3]) for f in furos)
    (erros if terra < 1.5 - 1e-9 else notas).append(f"membrana: {terra:.2f} mm de cola em volta das teclas e LEDs")
    # the facet's cover over its pockets
    cf = cx.cobertura_faceta
    terra = min(min(b[0] - cf[0], cf[2] - b[2], b[1] - cf[1], cf[3] - b[3]) for b in cx.bolsos_faceta)
    (erros if terra < 0.8 - 1e-9 else notas).append(f"cobertura da faceta: {terra:.2f} mm")
    # the bevel strips: along y the overlap past the pocket, across it the
    # slope left at the foot and at the top
    g = cx._geo_chanfro()
    h, k = g["h_mod"], C.CHANFRO_DESLOC_MOD
    pe = g["comp"] / 2 + k - h
    alto = g["comp"] / 2 - k - h
    terra = min(C.COBERTURA_FOLGA, pe, alto)
    (erros if terra < 1.0 - 1e-9 else notas).append(
        f"tiras dos chanfros: {C.COBERTURA_FOLGA:g} mm nas pontas, {pe:.2f} no pe e {alto:.2f} no alto")
    # the sensor's disk and the USB-C plug's flange
    terra = (C.SENSOR_REBAIXO - C.SENSOR_FURO) / 2
    (erros if terra < 1.0 - 1e-9 else notas).append(f"disco do sensor: {terra:.2f} mm")
    (erros if C.TAMPAO_ABA < 1.0 - 1e-9 else notas).append(
        f"tampao do USB-C: {C.TAMPAO_ABA:g} mm de aba e {C.TAMPAO_INTERF:g} de interferencia por lado")
    if erros:
        R.falha("CC9", "; ".join(erros))
    else:
        R.ok("CC9", "; ".join(notas))
    R.aviso("CC9", "ainda abertos: a junta da linha de particao, as membranas de ePTFE nos furos do fundo "
                   "(parte 10 e 8 da revisao) e as fendas dos fios dos modulos, que se selam por dentro "
                   "(o procedimento da montagem)")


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


def de_cabeca_para_baixo(s: cq.Shape) -> cq.Shape:
    """Turned over about the case's long axis, its old top on z = 0."""
    r = s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 180)
    return r.translate(cq.Vector(0, 0, -r.BoundingBox().zmin))


def na_mesa(s: cq.Shape) -> cq.Shape:
    bb = s.BoundingBox()
    return s.translate(cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin))


def para_imprimir(cx, pecas) -> dict[str, tuple[cq.Shape, str]]:
    """Each printed part as it lies on the bed, and its material."""
    out = {
        "caixa-concha": (na_mesa(pecas["concha"]), "PETG ou ASA, fundo na mesa"),
        "caixa-tampa": (na_mesa(de_cabeca_para_baixo(pecas["tampa"])), "PETG ou ASA, de cabeca para baixo"),
        "caixa-faceta": (na_mesa(em_malha(cx.faceta_3d, deitada=True)), "PETG ou ASA, fundo na mesa"),
        "caixa-tampao-usb": (na_mesa(em_malha(cx.tampao_3d, deitado=True)), "TPU 95A, aba na mesa"),
    }
    for i in range(len(cx.teclas)):
        out[f"caixa-tecla-{i + 1}"] = (na_mesa(pecas[f"tecla-{i + 1}"]), "PETG ou resina, aba na mesa")
    return out


def regra_impressao(R: Regras, impressas: dict) -> None:
    erros, notas = [], []
    for nome, (s, _mat) in impressas.items():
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
    g = cx._geo_chanfro()
    cf = cx.cobertura_faceta
    tira = C.MODULO_W + 2 * C.MODULO_FOLGA + 2 * C.COBERTURA_FOLGA
    rx = cx.rebaixo_membrana
    cortes = {
        "caixa-cobertura-faceta": (cf[2] - cf[0], cf[3] - cf[1], "PC ou PET de 0,5, 1x"),
        "caixa-cobertura-chanfro": (g["comp"], tira, "PC ou PET de 0,5, 4x"),
        "caixa-membrana-teclas": (rx[2] - rx[0], rx[3] - rx[1], "filme de TPU ou PU de 0,2 a 0,3, natural"),
        "caixa-disco-sensor": (C.SENSOR_REBAIXO - 0.2, C.SENSOR_REBAIXO - 0.2, "PC ou PET de 0,5, 1x"),
    }
    for nome, (w, h, mat) in cortes.items():
        cq.exporters.export(cq.Workplane("XY").rect(w, h, centered=False), str(HERE / f"{nome}.dxf"))
        out.append(f"{nome}.dxf ({w:.2f} x {h:.2f}, {mat})")
    return out, furados


# ------------------------------------------------------------ the pictures
CORES = {"concha": (0.22, 0.23, 0.26), "tampa": (0.27, 0.28, 0.31), "faceta": (0.27, 0.28, 0.31),
         "celula": (0.75, 0.62, 0.30), "display": (0.10, 0.11, 0.14), "placa": (0.10, 0.40, 0.20),
         "membrana": (0.80, 0.80, 0.78), "tampao": (0.15, 0.15, 0.16), "modulo": (0.06, 0.08, 0.20),
         "cobertura": (0.70, 0.82, 0.88), "disco": (0.70, 0.82, 0.88), "tecla": (0.45, 0.46, 0.48),
         "parafuso": (0.75, 0.75, 0.78), "pinos": (0.85, 0.40, 0.10), "plugue": (0.92, 0.92, 0.88),
         "fios": (0.80, 0.10, 0.10), "cabo": (0.15, 0.15, 0.15)}


def _cor(nome: str):
    return next((v for k, v in CORES.items() if nome.startswith(k)), (0.6, 0.6, 0.6))


# the board's parts by the letter of their reference
CORES_PECA = {"U": (0.16, 0.16, 0.18), "J": (0.88, 0.88, 0.84), "SW": (0.12, 0.12, 0.13),
              "D": (0.85, 0.85, 0.80), "LS": (0.10, 0.10, 0.11), "E": (0.70, 0.55, 0.20),
              "L": (0.25, 0.25, 0.27), "FB": (0.25, 0.25, 0.27), "C": (0.72, 0.60, 0.42),
              "R": (0.20, 0.20, 0.22), "Y": (0.75, 0.75, 0.78), "RT": (0.20, 0.20, 0.22)}


def _cor_peca(ref: str):
    letras = "".join(ch for ch in ref if ch.isalpha())
    return CORES_PECA.get(letras, CORES_PECA.get(letras[:1], (0.55, 0.55, 0.55)))


def _tris(s: cq.Shape, tol: float = 0.05) -> np.ndarray:
    verts, tris = s.tessellate(tol, 0.3)
    v = np.array([(p.x, p.y, p.z) for p in verts])
    return v[np.array(tris)] if len(tris) else np.zeros((0, 3, 3))


def montagem_em_imagens(cx, solidos, malhas) -> list[str]:
    """The assembly step by step, each picture with what the step adds. The
    modules and their covers sit on the lid's OUTSIDE, so the lid's own
    steps look at it from above; the display, glued under it, from below."""
    from PIL import ImageDraw, ImageFont
    IMG.mkdir(parents=True, exist_ok=True)
    cache: dict = {}

    def tri(nome):
        if nome not in cache:
            cache[nome] = _tris(solidos[nome]) if nome in solidos else malhas[nome]
        return cache[nome]

    def com(*prefixos):
        return [k for k in solidos if k.startswith(prefixos)]

    placa = ["placa"] + list(malhas)
    chanfro = com("modulo-3", "modulo-4", "modulo-5", "modulo-6")
    tampa_toda = ["tampa", "faceta", "pinos", "membrana", "display"] + com("tecla-", "modulo-", "cobertura-", "disco-")
    passos = [
        ("A concha vazia: nervuras da celula, pilares e bossas da placa, abertura do USB-C",
         ["concha"], 200, 40),
        ("Celula 705050 colada no fundo com fita de 0,5; a ponta do PCM e do cabo para o J102",
         ["concha", "celula"], 200, 40),
        ("Chicote dos paineis no J103, no verso da placa, antes de a placa descer",
         ["concha", "celula", "plugue-J103", "fios-J103"] + placa, 200, 40),
        ("Placa nos pilares e nas bossas com dois M2 x 6; o cabo da bateria no J102",
         ["concha", "celula", "plugue-J103", "fios-J103", "plugue-J102", "fios-J102"]
         + com("parafuso-placa") + placa, 200, 40),
        ("Tampa: modulos dos chanfros na fita de 0,15, fios pelas fendas, fendas seladas por dentro",
         ["tampa"] + chanfro, 200, 40),
        ("Tiras transparentes dos chanfros coladas com silicone neutro, cordao continuo no rebaixo",
         ["tampa"] + chanfro + com("cobertura-chanfro"), 200, 40),
        ("Faceta com os seus dois modulos e a cobertura; pinos de filamento; colada na tampa",
         ["tampa", "faceta", "pinos"] + com("modulo-", "cobertura-"), 20, 40),
        ("Teclas por dentro, membrana colada por fora; disco do sensor de luz no rebaixo",
         ["tampa", "faceta", "pinos", "membrana"] + com("tecla-", "modulo-", "cobertura-", "disco-"), 20, 40),
        ("Tela colada por baixo da tampa, com fita em anel de peca unica em volta da janela",
         tampa_toda, 200, -40),
        ("Fitas da tela no J401 e no J402, tampa fechada, quatro M2 x 8",
         ["concha", "celula", "plugue-J103", "fios-J103", "plugue-J102", "fios-J102"] + tampa_toda
         + com("parafuso-") + placa, 20, 40),
        ("Tampao de TPU no USB-C: pronto",
         ["concha", "tampao"] + tampa_toda + com("parafuso-tampa"), 200, 30),
        ("Pronto, por baixo: furos de som do buzzer e respiro do barometro",
         ["concha", "tampao"] + tampa_toda, 200, -45),
    ]
    feitos = []
    try:
        fonte = ImageFont.truetype("arial.ttf", 26)
    except OSError:
        fonte = ImageFont.load_default()
    for n, (titulo, nomes, az, el) in enumerate(passos, 1):
        ts, cs = [], []
        for nome in nomes:
            if nome not in solidos and nome not in malhas:
                continue
            t = tri(nome)
            ts.append(t)
            cor = _cor_peca(nome) if nome in malhas else _cor(nome)
            cs.append(np.tile(np.array(cor), (len(t), 1)))
        t = np.concatenate(ts) / 1000.0
        c = np.concatenate(cs)
        img = C.M3.render(t, c, 1400, 1000, az, el)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, img.width, 46], fill=(255, 255, 255))
        d.text((16, 10), f"{n}. {titulo}", fill=(20, 20, 30), font=fonte)
        nome_img = IMG / f"passo-{n:02d}.png"
        img.save(nome_img)
        feitos.append(nome_img.name)
        print(f"  {nome_img.relative_to(HERE.parents[1])}")
    return feitos


# ------------------------------------------------------------------- main
def main() -> int:
    t0 = time.time()
    imagens = "--imagens" in sys.argv[1:]
    pecas_placa = C.ler_placa()
    cx = C.Caixa(pecas_placa)
    pecas = construir(cx)
    solidos = dict(pecas)
    solidos.update(comprados(cx))
    corpos = placa_por_peca(set(pecas_placa))
    refs = sorted(r for r in corpos if r in pecas_placa)
    malhas = {r: corpos[r] for r in refs}
    R = Regras()
    print("== regras da caixa montada")
    regra_solidos(R, pecas)
    regra_furos(R, cx)

    # CC3: every pair that meets
    teclas = [k for k in pecas if k.startswith("tecla-")]
    modulos = [k for k in pecas if k.startswith("modulo-")]
    cobs = [k for k in pecas if k.startswith(("cobertura-", "disco-"))]
    pares = [(p, r) for p in ("concha", "tampa", "faceta", "display", "celula", "tampao") for r in refs]
    pares += [("concha", "tampa"), ("concha", "placa"), ("tampa", "placa"), ("tampa", "display"), ("concha", "display"),
              ("concha", "celula"), ("tampa", "celula"), ("placa", "celula"), ("placa", "display"),
              ("concha", "tampao"), ("tampa", "tampao"), ("tampa", "faceta"), ("faceta", "display"),
              ("membrana", "tampa"), ("membrana", "faceta"), ("pinos", "tampa"), ("pinos", "faceta"),
              ("pinos", "display"), ("pinos", "placa")]
    pares += [(k, p) for k in teclas for p in ("tampa", "membrana", "faceta", "display")]
    pares += [(k, r) for k in teclas for r in refs if r.startswith(("SW", "D6", "D10"))]
    pares += [(k, p) for k in modulos for p in ("tampa", "faceta", "concha", "display")]
    pares += [(k, p) for k in cobs for p in ("concha", "tampa", "faceta")]
    res = medir(pares, solidos, malhas)
    choques, toques, justas = classificar(res)
    if choques or toques or justas:
        R.falha("CC3", f"{len(choques)} sobrepostas, {len(toques)} encostadas sem ser o desenho, "
                       f"{len(justas)} a menos de {FOLGA_MIN} mm: " + _lista(choques + toques + justas))
    else:
        menores = sorted((r for r in res if r["d"] >= 1e-3 and not _casa(f"{r['a']}|{r['b']}", list(JUSTAS))),
                         key=lambda r: r["d"])[:3]
        R.ok("CC3", f"{len(res)} pares medidos, nada sobreposto; os contatos sao os do desenho (tampa na concha, placa "
                    f"nos apoios, tecla no embolo, fitas de 0,15 e 0,2); as menores folgas: "
                    + "; ".join(f"{r['a']} x {r['b']} {r['d']:.2f}" for r in menores))
    # CC4: the bevel modules
    rm = [r for r in res if r["a"].startswith("modulo-") and r["b"] == "concha"]
    pior = min(rm, key=lambda r: r["d"])
    if any(r["dentro"] or r["comum"] > 1e-3 or r["d"] < 0.3 for r in rm):
        R.falha("CC4", f"um modulo do chanfro chega a {pior['d']:.2f} mm da concha" + _onde(pior))
    else:
        R.ok("CC4", f"os modulos dos chanfros no bolso, {C.CHANFRO_DESLOC_MOD:g} mm acima do meio da rampa de "
                    f"{cx._geo_chanfro()['comp']:.2f}; o mais perto da concha a {pior['d']:.2f} mm")
    regra_conectores(R, cx, solidos, malhas, refs)
    regra_fitas(R, cx, solidos, malhas, refs)
    regra_parafusos(R, cx, solidos, malhas, refs)
    regra_montagem(R, cx, solidos, malhas, refs)
    regra_luz(R, cx)
    regra_vedacao(R, cx)
    impressas = para_imprimir(cx, pecas)
    regra_impressao(R, impressas)
    regra_mesa(R, impressas)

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
    if imagens:
        print("== a montagem em imagens")
        montagem_em_imagens(cx, solidos, malhas)
    print(f"{time.time() - t0:.0f} s")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
