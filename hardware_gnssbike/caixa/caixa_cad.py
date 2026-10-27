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
  CC14  every fit at its worst: the print 0,1 off a side and each bought part at its limit
  CC15  the solar harness, closed: its wires, splices and slack clear of everything but the lid and J103
  CC16  the closed case is sealed: the outside air, voxelised, gets in nowhere but at the seals' joints

A rule on the case stops the print files; a rule on the board (a plug that
lands on a component) is reported apart, for the board's next revision.
Only when every case rule passes are the files written: each printed part
as STEP and STL, lying as it prints, and the outlines of the parts cut
from film or sheet as DXF. The assembly in pictures and the animation are
animacao.py's, which builds on this module.

The frame: make_caixa.py works in the board's plan, y down and z up, a
mirror image of the real thing. Here every point goes to (x, H_C - y, z):
right-handed, the USB-C end at y = 0, the case seen from above.

It needs CadQuery 2.x (the owner's .venv-cad); make_caixa.py imports
PyMuPDF only for its PDF, so a stand-in module takes its place here.

    <venv-cad>/python -I hardware_gnssbike/caixa/caixa_cad.py              # the rules, then the files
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
    """The board's laminate, the display's glass, the cell and the foam
    pads, where make_caixa.py places them (the cell with its protection
    board's end)."""
    dx0, dy0, dx1, dy1 = cx.display
    cel = cx.celula
    return {
        "placa": caixote(C.PLACA_X0, C.PLACA_Y0, C.PLACA_Z0,
                         C.PLACA_X0 + C.PLACA_W, C.PLACA_Y0 + C.PLACA_H, C.PLACA_Z1),
        "display": caixote(dx0, dy0, C.DISPLAY_Z0, dx1, dy1, C.DISPLAY_Z1),
        "celula": caixote(cel[0], cel[1], C.CELULA_Z0, cel[2], cel[3], C.CELULA_Z1),
        # the foam pads, pressed to the gap between the board and the glass
        **{f"espuma-{i + 1}": caixote(x0, y0, C.PLACA_Z1, x1, y1, C.DISPLAY_Z0)
           for i, (x0, y0, x1, y1) in enumerate(cx.espumas)},
    }


# ISO 7045 M2 pan head (diameter, height) and the screws the case takes:
# length, and what each goes through before it bites into its boss
CABECA_M2 = (4.0, 1.6)
NUCLEO_M2 = 1.6                    # the core a self-tapping screw leaves in the boss
MORDIDA_MIN = 5.0                  # 2,5 x d of thread in PETG
# the lid's from below since 2026-10-27: through the floor's corner, from the
# counterbore's end to the boss that hangs from the lid
PARAFUSOS = {"tampa": (8.0, C.FUNDO + C.PE_BOSSA + C.VAO_BOSSA - C.REBAIXO_M2[1]), "placa": (6.0, C.PLACA_ESP)}


def parafusos(cx) -> dict[str, cq.Shape]:
    """Each screw, head on its seat and core down its boss."""
    d, k = CABECA_M2
    out = {}
    lugares = [("tampa", i, x, y, C.REBAIXO_M2[1]) for i, (x, y) in enumerate(C.PARAFUSO_TAMPA)]
    lugares += [("placa", i, x, y, C.PLACA_Z1) for i, (x, y) in enumerate(cx.bossas_placa)]
    for nome, i, x, y, z in lugares:
        L, _ = PARAFUSOS[nome]
        if nome == "tampa":                     # from below: the head under its seat, the core up
            cabeca = cq.Solid.makeCylinder(d / 2, k, plano(x, y, z - k), cq.Vector(0, 0, 1))
            haste = cq.Solid.makeCylinder(NUCLEO_M2 / 2, L, plano(x, y, z), cq.Vector(0, 0, 1))
        else:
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
            "tecla-*|SW6*",
            # the tail leaves the glass's edge; the foam pads sit on the board
            # and the glass rests on them
            "fita-*|display", "espuma-*|placa", "espuma-*|display",
            # the harness is taped to the lid and ends in J103's plug; its
            # slack lies on the shell's floor
            "fio-*|tampa", "emenda-*|tampa", "fio-J103-*|plugue-J103", "rolo|concha"]
JUSTAS = {"modulo-*|tampa": 0.15, "modulo-*|faceta": 0.15, "tecla-*|membrana": C.TECLA_FOLGA,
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
            pares += [(nome, p) for p in ("tampa", "concha", "placa", "celula", "display")]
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


# The solar harness in the closed case (06-conectores, J103; 04-pcb-e-caixa,
# "como os painéis chegam à placa"): the six modules in parallel, each with
# a pair of AWG 28 wires (silicone, 0,9 over the insulation) soldered on the
# + and - of its back and led out through the slots under its ends. Inside,
# the wires lie taped to the lid: along the inner face of each bevel to its
# end, the right face's and the facet's across under the plate in a lane
# clear of the light sensor's window, the keys' stems and the facet's
# slots. Four heat-shrink splices under the plate in the corner past the
# cell's end join each face's two + (A the facet, B the left bevel, C the
# right one) and the six -; from them four wires go down the left wall to
# the ZHR-4 in J103 (1 PV_A, 2 PV_B, 3 PV_C, 4 GND), and what the lid needs
# to lie open beside the shell while J103 is plugged is coiled on the floor
# of that corner when the case closes. Each module's + is at its end
# toward the splices. Plan coordinates.
FIO_D, FIO_PASSO = 0.9, 0.95
EMENDA_D, EMENDA_X = 2.0, (3.6, 13.6)            # the splices lie along x, clear of the wall
EMENDA_Z = C.TAMPA_Z0 - EMENDA_D / 2 - 0.15
EMENDAS = {"B": 80.0, "N": 82.5, "C": 85.0, "A": 87.5}   # y of each splice
FAIXA_Z = C.TAMPA_Z0 - FIO_D / 2 - 0.05          # a wire taped under the plate
FAIXA_DIREITA = 85.9                             # first lane across, right face
FAIXA_FACETA = 89.9                              # first lane across, the facet
ROLO = (3.0, 88.5, C.FUNDO + 0.1, 9.0, 96.5, 7.6)  # where the slack lies, closed
COR_FIO = {"A": "vermelho", "B": "laranja", "C": "amarelo", "N": "preto"}


def chicote(cx) -> dict:
    """The harness, closed: each wire as (name, plan points, splice it goes
    to), the splices, the four wires to J103 and the coil."""
    g = cx._geo_chanfro()
    k, t = C.CHANFRO_DESLOC_MOD, g["t"]
    fios = []

    def lado_x(lado, x):
        return x if lado == "L" else C.W_C - x
    for lado, face in (("L", "B"), ("R", "C")):
        fendas = sorted(((a + b) / 2) for l_, a, b in cx.furos_fio_chanfro if l_ == lado)
        for j, ys in enumerate(fendas):
            sinal = "N" if j % 2 == 0 else face           # the low end of each module is its -
            sx, sz = g["P"](k, t)
            lx, lz = g["P"](k + (j - 1.5) * FIO_PASSO, t + FIO_D / 2 + 0.05)
            pts = [(lado_x(lado, sx), ys, sz), (lado_x(lado, lx), ys + 1.0, lz), (lado_x(lado, lx), 76.5, lz)]
            if lado == "L":
                pts += [(11.0 + 0.6 * j, 78.0, 14.4), (EMENDA_X[1] + 0.6, EMENDAS[sinal] + 0.5 * (j % 2 - 0.5),
                                                       EMENDA_Z)]
            else:
                yl = FAIXA_DIREITA + FIO_PASSO * j
                xl = C.W_C - 8.5 - FIO_PASSO * j
                pts += [(xl, 78.5, FAIXA_Z), (xl, yl, FAIXA_Z), (EMENDA_X[1] + 2.0 + 0.6 * j, yl, FAIXA_Z),
                        (EMENDA_X[1] + 0.6, EMENDAS[sinal] + 0.5 * (j % 2 - 0.5), EMENDA_Z)]
            fios.append((f"fio-{lado}{j + 1}", np.array(pts), sinal))
    fendas = sorted((f[0] + f[2]) / 2 for f in cx.furos_fio)
    yf = (cx.furos_fio[0][1] + cx.furos_fio[0][3]) / 2
    for j, xs in enumerate(fendas):
        sinal = "A" if j % 2 == 0 else "N"                  # each module's + at its end toward the splices
        yl = FAIXA_FACETA + FIO_PASSO * (3 - j)
        pts = [(xs, yf, C.TAMPA_Z0 - 0.05), (xs, yf, FAIXA_Z), (xs, yl, FAIXA_Z)]
        if xs > EMENDA_X[1] + 2.0:
            pts.append((EMENDA_X[1] + 2.0 + 0.6 * j, yl, FAIXA_Z))
        pts.append((EMENDA_X[1] + 0.6, EMENDAS[sinal] + 0.5 * (j % 2 - 0.5), EMENDA_Z))
        fios.append((f"fio-F{j + 1}", np.array(pts), sinal))
    # the four wires out of the splices' left ends, down the wall, into the plug
    p = cx.pecas["J103"]
    boca = C.PLACA_X0 + p["fab"][0] - PLUGUES["J103"]["sai"] - PLUGUES["J103"]["cabo"]
    z_plugue = C.PLACA_Z0 - PLUGUES["J103"]["alt"] / 2
    saida = []
    for j, s in enumerate(("A", "B", "C", "N")):
        y_pino = C.PLACA_Y0 + p["y"] + (j - 1.5) * 1.5
        pts = [(EMENDA_X[0] - 0.5, EMENDAS[s], EMENDA_Z), (C.PAREDE + 1.0 + FIO_D * (j % 2), 85.0 + 0.5 * j, 13.0),
               (C.PAREDE + 1.0 + FIO_D * (j % 2), 86.0 + 0.5 * j, 9.5), (boca, y_pino, z_plugue)]
        saida.append((f"fio-J103-{j + 1}", np.array(pts), s))
    emendas = [(f"emenda-{s}", (EMENDA_X[0], y, EMENDA_Z, EMENDA_X[1])) for s, y in EMENDAS.items()]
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


def _longe_dos_furos(cx, pts: np.ndarray, proprio=None) -> float:
    """How near a wire under the lid's plate comes to an opening through it
    (the window, the keys, the LEDs, the light sensor and the other slots),
    in plan; its own slot does not count, nor the facet's pin holes, which
    the pins fill."""
    furos = [cx.janela] + list(cx.furos_teclas) + [f for f in (cx.furo_led, cx.furo_sensor) if f]
    furos += list(cx.furos_led_carga.values())
    furos += [f for f in cx.furos_fio if f is not proprio]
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
    the board, its parts, the display and its tails, the cell, the keys, the
    foam pads and the battery's plug, touching only the lid it is taped to
    and the J103 plug it ends in; no wire under a hole of the lid."""
    ch = chicote(cx)
    nomes = []
    for nome, pts, _s in ch["fios"] + ch["saida"]:
        solidos[nome] = tubo_plano(pts, FIO_D / 2)
        nomes.append(nome)
    for nome, (x0, y, z, x1) in ch["emendas"]:
        solidos[nome] = tubo_plano(np.array([(x0, y, z), (x1, y, z)]), EMENDA_D / 2)
        nomes.append(nome)
    x0, y0, z0, x1, y1, z1 = ch["rolo"]
    solidos["rolo"] = caixote(x0, y0, z0, x1, y1, z1)
    nomes.append("rolo")
    alvos = ["concha", "tampa", "placa", "celula", "display", "plugue-J102", "plugue-J103"]
    alvos += [k for k in solidos if k.startswith(("tecla-", "espuma-", "fita-J40", "fios-J102", "parafuso-placa"))]
    pares = [(n, a) for n in nomes for a in alvos if a in solidos] + [(n, r) for n in nomes for r in refs]
    res = medir(pares, solidos, malhas)
    choques, toques, justas = classificar(res)
    def fenda(pts):
        x, y = pts[0][0], pts[0][1]
        return next((f for f in cx.furos_fio if f[0] <= x <= f[2] and f[1] <= y <= f[3]), None)
    furo = min((_longe_dos_furos(cx, pts, fenda(pts)), nome) for nome, pts, _s in ch["fios"] + ch["saida"])
    if choques or toques or justas or furo[0] < 1.0:
        R.falha("CC15", "o chicote dos paineis bate: " + _lista(choques + toques + justas)
                + (f"; {furo[1]} passa a {furo[0]:.2f} mm de um furo da tampa" if furo[0] < 1.0 else ""))
    else:
        perto = sorted((r for r in res if not _casa(f"{r['a']}|{r['b']}", CONTATOS)), key=lambda r: r["d"])[:3]
        comp = sum(float(np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1))) for _n, p, _s in ch["fios"])
        R.ok("CC15", f"o chicote dos seis paineis, {len(ch['fios'])} fios de {FIO_D:g} mm ({comp:.0f} mm somados), "
                     f"{len(ch['emendas'])} emendas e a sobra enrolada, preso a tampa e livre do resto; nenhum fio "
                     f"a menos de {furo[0]:.1f} mm de um furo da tampa; as menores folgas: "
                     + "; ".join(f"{r['a']} x {r['b']} {r['d']:.2f}" for r in perto))


# The closed case as a container. Every part that closes it, voxelised: the
# shell, the lid with its caps and rim, the facet, the cover strips, the
# membrane, the light sensor's disc, the TPU plug, the facet's pins, the
# lid's screws, the display's glass with the ring of tape round the window,
# and the floor's holes plugged (their ePTFE membranes, an open decision).
# The material grows one voxel, which bridges the joints of the parting
# line (the caps' 0,2 among them), the seal's business. Then the outside air
# floods in from all round, and whatever of it gets inside the case's
# envelope (the box with its chamfers and the facet, less the window's
# opening above the glass) by more than a voxel came in through an opening.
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
    """The case's outer shape, solid: the rounded box less its chamfers,
    with the facet, less the window's opening above the glass."""
    caixa = _prisma(list(cx.fora), 0.0, C.T_C)
    for lado in ("L", "R"):
        cunha = [(0.0, cx.z_parede_chanfro), (C.CHANFRO, C.T_C), (0.0, C.T_C)]
        if lado == "R":
            cunha = [(C.W_C - x, z) for x, z in cunha]
        caixa = caixa.cut(_prisma_xz(cunha, C.CHANFRO_Y[0], C.CHANFRO_Y[1]))
    x0, y0, x1, y1 = cx.faceta
    caixa = caixa.fuse(caixote(x0, y0, C.T_C - 0.1, x1, y1, C.T_C + C.FACETA_ALT))
    jx0, jy0, jx1, jy1 = cx.janela
    return caixa.cut(caixote(jx0, jy0, C.DISPLAY_Z1, jx1, jy1, C.T_C + 1.0)).clean()


def regra_estanque(R: Regras, cx, solidos) -> None:
    pecas = ["concha", "tampa", "faceta", "membrana", "disco-sensor", "tampao", "pinos", "display"]
    pecas += [k for k in solidos if k.startswith(("cobertura-", "parafuso-tampa"))]
    formas = [solidos[k] for k in pecas if k in solidos]
    dx0, dy0, dx1, dy1 = cx.display
    jx0, jy0, jx1, jy1 = cx.janela
    formas.append(caixote(dx0, dy0, C.DISPLAY_Z1 - 0.05, dx1, dy1, C.TAMPA_Z0 + 0.05)
                  .cut(caixote(jx0, jy0, C.DISPLAY_Z1 - 1.0, jx1, jy1, C.TAMPA_Z0 + 1.0)))
    for x0, y0, x1, y1 in cx.furos_fundo:
        formas.append(caixote(x0, y0, -0.05, x1, y1, C.FUNDO + 0.05))
    origem = (-3.0, -3.0, -3.0)
    n = (int((C.W_C + 6.0) / VOXEL) + 1, int((C.H_C + 6.0) / VOXEL) + 1,
         int((C.T_C + C.FACETA_ALT + 6.0) / VOXEL) + 1)
    material = _voxels(formas, origem, n)
    material |= _vizinhos(material)
    ar = _inundar(~material)
    env = _voxels([envoltoria(cx)], origem, n)
    dentro = env & ~_vizinhos(~env)
    dentro &= ~_vizinhos(~dentro)
    vaza = ar & dentro
    # the core of the case: between the board and the glass, under the board,
    # at both ends; the air reaching any of them is a leak, the rest of what
    # gets inside the envelope only a dent in a surface
    miolo = [(C.W_C / 2, 40.0, (C.PLACA_Z1 + C.DISPLAY_Z0) / 2), (C.W_C / 2, 40.0, C.PLACA_Z0 - 0.6),
             (C.W_C / 2, 4.5, 12.0), (52.0, 101.0, 12.0)]
    def cel(x, y, z):
        return (int(round((z - origem[2]) / VOXEL)), int(round((C.H_C - y - origem[1]) / VOXEL)),
                int(round((x - origem[0]) / VOXEL)))
    alcancado = [m for m in miolo if ar[cel(*m)]]
    if not alcancado:
        nota = "" if not vaza.any() else f"; so rebaixos na superficie ({int(vaza.sum())} voxels)"
        R.ok("CC16", f"a caixa fechada e estanque: em voxels de {VOXEL:g} mm, com as juntas da linha de particao "
                     "fechadas pela vedacao e os furos do fundo pelas membranas, o ar de fora nao chega ao miolo "
                     f"(entre a placa e a tela, sob a placa e nas duas pontas){nota}")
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
    furo = {"tampa": C.FURO_CEGO_TAMPA, "placa": C.PLACA_Z0 - C.FUNDO}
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
    # the screwdriver: a 4 mm shank straight from each head, up for the
    # board's, down out of the floor for the lid's
    chave = []
    for k, s in ps.items():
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
        R.ok("CC6", "; ".join(notas) + "; os da tampa entram por baixo, pelo fundo; cabecas e hastes livres; uma "
                    "chave de 4 mm chega reta em cada um")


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
    its way onto what is already in. 1. The cell down between its ribs. 2.
    The board, with its parts and the panels' plug, down onto its posts and
    bosses. 3. The keys onto their switches (a key's flange reaches under
    the glass's end: the key goes in first, and the lid's holes come down
    round the stems). 4. The display stood on its tail edge over the board's
    left edge (its tails into J401 and J402, the connectors' actuators
    closed), then laid down onto the foam pads, turning about its fold. 5.
    The lid with all it carries straight down onto the rest. A body that comes down
    passes over everything under its feet: what of the case stands above a
    body's lowest point, inside its plan, is what it went through. And the
    lid, coming down onto the rest: whatever of it ends up below the top of
    a body already in, inside that body's plan, went through the body."""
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
        ("espuma-", "plugue-J10", "fios-J10", "parafuso-placa", "tecla-"))]
    angulos = (90, 75, 60, 45, 30, 20, 10)
    for th in angulos:
        nome = f"tela-girada-{th}"
        solidos[nome] = tela_girada(cx, solidos["display"], th)
        res = medir([(nome, a) for a in abaixo] + [(nome, r) for r in refs], solidos, malhas)
        del solidos[nome]
        ch, to, _ju = classificar(res)
        if ch or to:
            erros.append(f"a tela a {th} graus bate em " + _lista(ch + to))
    # the lid with all it carries, down onto the rest
    tampa = ["tampa", "faceta", "membrana", "pinos"] + \
            [k for k in solidos if k.startswith(("modulo-", "cobertura-", "disco-"))]
    embaixo = [(k, solidos[k]) for k in ("placa", "celula", "display")] + [(r, malhas[r]) for r in refs]
    embaixo += [(k, solidos[k]) for k in solidos
                if k.startswith(("plugue-J102", "fios-J102", "parafuso-placa", "espuma-", "fita-J40"))]
    sombras = []
    for nome, corpo in embaixo:
        mn, mx = limites(corpo)
        sombras.append((nome, caixa_xyz(np.array([mn[0], mn[1], -1.0]), mx)))
    # a key's shadow is its stem's and its flange's, each to its own top
    z_pe = cx.topo_tecla
    z_topo = C.TAMPA_Z0 + C.TAMPA - C.MEMBRANA_REBAIXO - C.TECLA_FOLGA
    for i, ((sx, _sy), (kx, ky)) in enumerate(zip(cx.teclas, cx.capas)):
        y = C.H_C - ky
        a = C.TECLA_CAPA / 2
        x0, x1 = min(sx, kx) - C.BARRA_LARG / 2, max(sx, kx) + C.BARRA_LARG / 2
        sombras.append((f"tecla-{i + 1}", caixa_xyz(np.array([kx - a, y - a, -1.0]), np.array([kx + a, y + a, z_topo]))))
        sombras.append((f"tecla-{i + 1}", caixa_xyz(np.array([x0, y - C.BARRA_LARG / 2, -1.0]),
                                                    np.array([x1, y + C.BARRA_LARG / 2, z_pe + C.BARRA_ESP]))))
    for nome, sombra in sombras:
        for parte in tampa:
            v = volume_comum(sombra, solidos[parte])
            if v > 0.05:
                erros.append(f"{parte} atravessa {nome} ao baixar a tampa ({v:.2f} mm3)")
    if erros:
        R.falha("CC7", "; ".join(erros[:12]) + (f" e mais {len(erros) - 12}" if len(erros) > 12 else ""))
    else:
        R.ok("CC7", "na ordem: a celula desce entre as nervuras; a placa, com as pecas e o plugue do J103, desce "
                    "nos pilares e nas bossas; as teclas assentam nas chaves; a tela, em pe sobre a borda esquerda "
                    f"da placa com as fitas nos conectores, deita sobre as espumas girando na dobra ({angulos[0]} a "
                    f"{angulos[-1]} graus) sem tocar a concha, a placa, as pecas, as teclas, os plugues nem os "
                    "parafusos; a tampa, com a membrana, a faceta, os modulos e as coberturas, desce sobre tudo, "
                    "os furos em volta das hastes das teclas; nada atravessa nada")


# What a print and the bought parts take, a side, at their worst: an FDM
# print makes a hole or a pocket IMPRESSAO tight and a peg IMPRESSAO fat.
IMPRESSAO = 0.1


def regra_tolerancias(R: Regras, cx) -> None:
    """Every fit between a printed part and what goes in it, the print and
    the part each at its worst: the clearance a side that is left (a press
    fit must still press, a key must not hold its switch down)."""
    nerv = sorted(cx.nervuras, key=lambda n: n[0])
    lado_celula = (nerv[-1][0] - nerv[0][2] - C.CELULA_W) / 2
    # the key's stack: bosses, walls, the key and the lid's plate printed
    # 0,1 off each, the board 0,8 +-0,08, the switch +-0,1; six parts that
    # do not all err the same way, summed in quadrature (in a line, 0,58:
    # then the TPU membrane bulges over the key)
    pilha = math.sqrt(4 * IMPRESSAO ** 2 + 0.08 ** 2 + 0.1 ** 2)
    ajustes = [
        ("a JDI (+-0,2) entre as abas e a face do chanfro", C.FOLGA_TELA, 0.2 + IMPRESSAO),
        ("a celula 705050 (50 +-0,5) entre as nervuras", lado_celula, 0.25 + IMPRESSAO),
        ("a capa da tecla no furo da tampa", (C.TECLA_FURO - C.TECLA_CAPA) / 2, 2 * IMPRESSAO),
        ("a tecla sob a membrana (a pilha toda)", C.TECLA_FOLGA, pilha),
        ("o M2 no furo do fundo", (C.FURO_M2 - 2.0) / 2, IMPRESSAO),
        ("a bossa da tampa sobre o reforco do fundo (a tampa assenta na parede)", C.VAO_BOSSA, 2 * IMPRESSAO),
        ("o pino de filamento (1,75 +-0,05) nos furos", 0.15, IMPRESSAO + 0.025),
        ("o modulo (+-0,3) no bolso, ao longo", C.MODULO_FOLGA, C.MODULO_TOL / 2 + IMPRESSAO),
        ("o modulo (+-0,3) no bolso, de traves", C.MODULO_FOLGA_L, C.MODULO_TOL / 2 + IMPRESSAO),
        ("a capa do cabo USB-C na abertura, de largura", (C.USB_ABERTURA[0] - C.USB_CAPA[0]) / 2, IMPRESSAO),
        ("a capa do cabo USB-C na abertura, de altura", (C.USB_ABERTURA[1] - C.USB_CAPA[1]) / 2, IMPRESSAO),
        ("o tampao de TPU, apertado na abertura", C.TAMPAO_INTERF, 2 * IMPRESSAO),
        ("a placa (+-0,2) contra a parede de baixo", C.FOLGA_PLACA, 0.2 + IMPRESSAO),
    ]
    out, erros = [], []
    for nome, folga, come in ajustes:
        pior = folga - come
        out.append(f"{nome} {folga:.2f} -> {pior:+.2f}")
        if pior < -1e-9:
            erros.append(f"{nome}: {folga:.2f} por lado, {pior:+.2f} no pior caso")
    if erros:
        R.falha("CC14", "ajuste que o pior caso fecha: " + "; ".join(erros))
    else:
        R.ok("CC14", f"impressao a {IMPRESSAO:g} mm por lado e cada peca comprada no limite, os ajustes ainda "
                     "fecham (folga por lado, nominal -> pior): " + "; ".join(out))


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
                   "(parte 10 e 8 da revisao), a vedacao dos quatro parafusos do fundo (o furo de passagem leva "
                   "a fresta entre o reforco e a bossa, que da no miolo) e as fendas dos fios dos modulos, que "
                   "se selam por dentro (o procedimento da montagem)")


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


def main() -> int:
    t0 = time.time()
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
    espumas = [k for k in solidos if k.startswith("espuma-")]
    pares += [(k, p) for k in espumas for p in ["tampa", "placa", "display"] + refs]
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
    regra_chicote(R, cx, solidos, malhas, refs)
    regra_parafusos(R, cx, solidos, malhas, refs)
    regra_montagem(R, cx, solidos, malhas, refs)
    regra_luz(R, cx)
    regra_vedacao(R, cx)
    regra_tolerancias(R, cx)
    regra_estanque(R, cx, solidos)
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
    print(f"{time.time() - t0:.0f} s")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
