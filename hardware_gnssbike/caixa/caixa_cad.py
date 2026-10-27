"""The case as real solids: the files to print, and a dry run of the device
assembled with the board's own component bodies.

make_caixa.py draws the case as boxes, wall segments and prisms and writes
them as triangle soups, which a slicer has to union and which nothing can
measure as solids. This script replays that same drawing code with each
primitive made a CadQuery solid (MalhaCQ), so the geometry still lives in
one place, and from the solids:

- writes every printed part as one closed solid, STEP and STL, lying the
  way it prints;
- measures the clearance between each pair of parts that meet in the
  assembled device - the case against every component body of the board
  (kicad-cli's GLB, one node per reference), the board, the display, the
  cell, the keys, the solar modules and the USB door - with OCCT's exact
  distance, and finds what overlaps;
- finds the overhangs each part would print in that orientation.

The frame: make_caixa.py works in the board's plan, y down and z up. That
is a mirror image of the real thing, and an STL reader takes it as such.
Here every point goes to (x, H_C - y, z): right-handed, the USB-C end at
y = 0, the case seen from above.

It needs CadQuery 2.x (the owner's .venv-cad); make_caixa.py imports
PyMuPDF only for its PDF, so a stand-in module takes its place here.

    <venv-cad>/python -I hardware_gnssbike/caixa/caixa_cad.py
"""
from __future__ import annotations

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
    module pockets and the wire slots, each cut out of it.

    make_caixa.py draws each y span's section as one polygon, and where a
    pocket reaches below the bevel's foot that polygon crosses itself; the
    cut keeps what the drawing means, an opening where the pocket comes
    out under the foot, so the dry run can measure it."""
    g = self._geo_chanfro(dz)
    P, c, e, t, h = g["P"], C.COBERTURA_ESP, C.MODULO_BOLSO, g["t"], g["h_mod"]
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
    bolso = self._espelhar(lado, [P(-h, c - 0.01), P(h, c - 0.01), P(h, c + e), P(-h, c + e)])
    fenda = self._espelhar(lado, [P(-fs, c + e - 0.01), P(fs, c + e - 0.01), P(fs, t + 1.0), P(-fs, t + 1.0)])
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
        pecas = {"concha": cx.concha().solido(), "tampa": cx.tampa(C.TAMPA_Z0).solido()}
        for i in range(len(cx.teclas)):
            pecas[f"tecla-{i + 1}"] = cx.tecla_3d(i).solido()
        pecas["membrana"] = cx.membrana_3d().solido()
        pecas["porta-usb"] = cx.porta_3d().solido()
        cob, mod = cx.coberturas_e_modulos_3d()
        for k, s in enumerate(cob.solidos):
            pecas[f"cobertura-{k + 1}"] = s
        for k, s in enumerate(mod.solidos):
            pecas[f"modulo-{k + 1}"] = s
    finally:
        C.Malha = original
        del cx._chanfro
    return pecas


# ------------------------------------------------------------- the board
def _plano_para_fisico(t: np.ndarray) -> np.ndarray:
    """Plan millimetres (y down) to the printer's frame."""
    return np.stack([t[..., 0], C.H_C - t[..., 1], t[..., 2]], axis=-1)


def placa_por_peca(refs: set[str]) -> dict[str, np.ndarray]:
    """Each body on the board, by reference, as the default build has it:
    kicad-cli's GLB (one node per reference), the bodies make_3d.py adds for
    the parts it has no library model of, and the 0 ohm jumpers. The board
    itself comes under the name of its own node."""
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
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, pnt=plano(x0, y1, z0))


def comprados(cx) -> dict[str, cq.Solid]:
    """The bought parts the case holds, as make_caixa.py places them: the
    board's laminate, the display's glass and the cell (the nominal cell the
    case was drawn for)."""
    dx0, dy0, dx1, dy1 = cx.display
    cel = cx.celula
    return {
        "placa": caixote(C.PLACA_X0, C.PLACA_Y0, C.PLACA_Z0,
                         C.PLACA_X0 + C.PLACA_W, C.PLACA_Y0 + C.PLACA_H, C.PLACA_Z1),
        "display": caixote(dx0, dy0, C.DISPLAY_Z0, dx1, dy1, C.DISPLAY_Z1),
        "celula": caixote(cel[0], cel[1], C.CELULA_Z0, cel[2], cel[3], C.CELULA_Z1),
    }


def _caixa_da_malha(t: np.ndarray) -> cq.Solid:
    p = t.reshape(-1, 3)
    mn, mx = p.min(0), p.max(0)
    mx = np.maximum(mx, mn + 1e-3)
    return cq.Solid.makeBox(*(mx - mn), pnt=cq.Vector(*mn))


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
            d0, _, _ = distancia(sa, _caixa_da_malha(t))
            if d0 > perto:
                saida.append(dict(a=a, b=b, d=d0, dentro=0, comum=0.0, onde=None, aprox=True))
                continue
            if b not in formas:
                formas[b] = malha_forma(t)
            d, pa, _pb = distancia(sa, formas[b])
            dentro = vertices_dentro(sa, t) if d < 1e-3 else 0
            saida.append(dict(a=a, b=b, d=d, dentro=dentro, comum=0.0, onde=pa, aprox=False))
        else:
            sb = solidos[b]
            d, pa, _pb = distancia(sa, sb)
            comum = volume_comum(sa, sb) if d < 1e-3 else 0.0
            saida.append(dict(a=a, b=b, d=d, dentro=0, comum=comum, onde=pa, aprox=False))
    return saida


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


# ISO 7045 M2 pan head: head diameter and height; and the screws the case
# asks for, with the part each one goes through (grip) on its way into a
# boss: the lid's four (1.5 mm lid) and the board's two (0.8 mm board)
CABECA_M2 = (4.0, 1.6)
PARAFUSOS = {"tampa": (6.0, C.TAMPA), "placa": (5.0, C.PLACA_ESP)}


def parafusos(cx) -> dict[str, cq.Solid]:
    """Each screw's head, where it sits: on the lid's top at the four corner
    bosses, and on the board's top over its two bosses."""
    d, k = CABECA_M2
    out = {}
    for i, (x, y) in enumerate(C.PARAFUSO_TAMPA):
        out[f"cabeca-tampa-{i + 1}"] = cq.Solid.makeCylinder(d / 2, k, plano(x, y, C.T_C), cq.Vector(0, 0, 1))
    for i, (x, y) in enumerate(cx.bossas_placa):
        out[f"cabeca-placa-{i + 1}"] = cq.Solid.makeCylinder(d / 2, k, plano(x, y, C.PLACA_Z1), cq.Vector(0, 0, 1))
    return out


def rosca(cx) -> list[str]:
    """How much of each screw bites into its boss, against the hole's depth."""
    out = []
    furo_tampa = C.TAMPA_Z0 - C.FUNDO
    furo_placa = C.PLACA_Z0 - C.FUNDO
    for nome, furo in (("tampa", furo_tampa), ("placa", furo_placa)):
        L, aperto = PARAFUSOS[nome]
        morde = L - aperto
        out.append(f"M2x{L:g} da {nome}: atravessa {aperto:g} mm e morde {morde:.1f} mm de um furo de "
                   f"{furo:.1f} mm (o1,6 numa bossa; 2,5 a 3 vezes o diametro, 5 a 6 mm, e o que um "
                   f"auto-atarraxante pede em PETG)")
    return out


def celula_705050(y0: float = 22.0, comp: float = 50.0, larg: float = 50.0, esp: float = 7.0,
                  pcm: float = 4.0) -> cq.Solid:
    """The AliExpress 705050 (7 x 50 x 50) with its protection board folded
    on the end toward the USB-C, where its cable goes to J102: centred
    across the case, from plan y = y0. Centred on the board's NTC RT101 its
    folded end met J103 and the buzzer, which hang from the board's back
    down to z 6.7 and 7.5 at plan y 78.5; from 22 it keeps 2.5 mm off them
    and RT101 still sits over it."""
    x0 = C.W_C / 2 - larg / 2
    return caixote(x0, y0, C.CELULA_Z0, x0 + larg, y0 + comp + pcm, C.CELULA_Z0 + esp)


def espelho_do_stl_antigo(cx) -> list[str]:
    """Where make_caixa.py's STL puts the board's two screw bosses, and
    where the board's holes really are: the STL keeps the plan's y down."""
    out = []
    for x, y in cx.bossas_placa:
        fis = plano(x, y)
        out.append(f"bossa do furo em ({x:.1f}; {y:.1f}) da planta: no STL antigo em y {y:.1f}, "
                   f"na caixa real em y {fis.y:.1f}; girar a peca 180 graus a leva a "
                   f"({C.W_C - x:.1f}; {C.H_C - y:.1f}), e o furo da placa esta em ({x:.1f}; {fis.y:.1f})")
    return out


# pairs that are meant to touch: a contact there is the design, not a clash
CONTATOS = {("concha", "tampa"), ("concha", "placa"), ("membrana", "tampa"), ("concha", "porta-usb"),
            ("tampa", "porta-usb")}
FOLGA_MIN = 0.2      # mm between parts that must not touch, for a print and a hand fit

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


def main() -> int:
    t0 = time.time()
    pecas_placa = C.ler_placa()
    cx = C.Caixa(pecas_placa)
    pecas = construir(cx)
    print("== pecas da caixa como solidos")
    for nome, s in pecas.items():
        if not s.Solids():
            print(f"  {nome:14s} VAZIA")
            continue
        bb = s.BoundingBox()
        print(f"  {nome:14s} valido {s.isValid()!s:5s} solidos {len(s.Solids()):2d} volume {s.Volume():9.1f} mm3 "
              f"z {bb.zmin:5.2f}-{bb.zmax:5.2f}")
    for a in MalhaCQ.avisos:
        print("  AVISO", a)

    print("== o STL de make_caixa.py contra a placa real")
    for linha in espelho_do_stl_antigo(cx):
        print("  " + linha)

    print("== montagem: folgas medidas")
    solidos = dict(pecas)
    solidos.update(comprados(cx))
    corpos = placa_por_peca(set(pecas_placa))
    refs = sorted(r for r in corpos if r in pecas_placa)
    malhas = {r: corpos[r] for r in refs}
    pares = [(p, r) for p in ("concha", "tampa", "display", "celula") for r in refs]
    teclas = [k for k in pecas if k.startswith("tecla-")]
    modulos = [k for k in pecas if k.startswith("modulo-")]
    pares += [("concha", "tampa"), ("concha", "placa"), ("tampa", "placa"), ("tampa", "display"),
              ("concha", "display"), ("concha", "celula"), ("tampa", "celula"), ("placa", "celula"),
              ("placa", "display"), ("concha", "porta-usb"), ("tampa", "porta-usb"), ("porta-usb", "J101"),
              ("membrana", "tampa")]
    pares += [(k, "tampa") for k in teclas] + [(k, "membrana") for k in teclas]
    pares += [(k, r) for k in teclas for r in refs if r.startswith(("SW", "D6"))]
    pares += [(k, "tampa") for k in modulos] + [(k, "concha") for k in modulos]
    pares += [(k, "concha") for k in pecas if k.startswith("cobertura-")]
    for ref, medidas in PLUGUES.items():
        corpo, fios = plugue(pecas_placa[ref], medidas)
        for nome, s in ((f"plugue-{ref}", corpo), (f"fios-{ref}", fios)):
            solidos[nome] = s
            pares += [(nome, "concha"), (nome, "tampa"), (nome, "display"), (nome, "celula")]
            pares += [(nome, r) for r in refs if r != ref]
    res = medir(pares, solidos, malhas)
    choques = [r for r in res if (r["dentro"] or r["comum"] > 1e-3) and (r["a"], r["b"]) not in CONTATOS]
    toques = [r for r in res if r["d"] < 1e-3 and not r["dentro"] and r["comum"] <= 1e-3
              and (r["a"], r["b"]) not in CONTATOS]
    justas = [r for r in res if 1e-3 <= r["d"] < FOLGA_MIN]
    for titulo, lista in (("SOBREPOSTAS", choques), ("encostadas", toques),
                          (f"a menos de {FOLGA_MIN} mm", justas)):
        print(f"  {titulo}: {len(lista)}")
        for r in sorted(lista, key=lambda r: r["d"]):
            onde = "" if not r["onde"] else " em (%.1f; %.1f; %.1f)" % r["onde"]
            extra = f", {r['dentro']} vertices dentro" if r["dentro"] else \
                (f", {r['comum']:.2f} mm3 em comum" if r["comum"] > 1e-3 else "")
            print(f"    {r['a']} x {r['b']}: {r['d']:.3f} mm{extra}{onde}")
    for p in ("concha", "tampa", "display", "celula"):
        mais = sorted((r for r in res if r["a"] == p and r["b"] in malhas), key=lambda r: r["d"])[:4]
        print(f"  {p}: mais perto " + "; ".join(f"{r['b']} {r['d']:.2f}" for r in mais))

    print("== parafusos")
    for linha in rosca(cx):
        print("  " + linha)
    cabecas = parafusos(cx)
    solidos.update(cabecas)
    pc = [(k, p) for k in cabecas for p in ("tampa", "display", "concha")]
    pc += [(k, r) for k in cabecas for r in refs]
    rc = medir(pc, solidos, malhas)
    for k in cabecas:
        mais = sorted((r for r in rc if r["a"] == k), key=lambda r: r["d"])[:3]
        print(f"  {k}: " + "; ".join(f"{r['b']} {r['d']:.2f}" + (" SOBREPOSTA" if r["dentro"] or r["comum"] > 1e-3 else "")
                                     for r in mais))

    print("== a celula do AliExpress, 705050 com o PCM dobrado na ponta (sem as nervuras de hoje)")
    solidos["705050"] = celula_705050()
    bb = solidos["705050"].BoundingBox()
    print(f"  em x {bb.xmin:.1f}-{bb.xmax:.1f}, y {bb.ymin:.1f}-{bb.ymax:.1f}, z {bb.zmin:.1f}-{bb.zmax:.1f}")
    sem_nervuras = construir_concha_sem_nervuras(cx)
    solidos["concha-sem-nervuras"] = sem_nervuras
    rb = medir([("705050", "concha-sem-nervuras"), ("705050", "placa")] + [("705050", r) for r in refs],
               solidos, malhas)
    for r in sorted(rb, key=lambda r: r["d"])[:6]:
        print(f"  705050 x {r['b']}: {r['d']:.2f} mm" + (" SOBREPOSTA" if r["dentro"] or r["comum"] > 1e-3 else ""))

    print("== impressao: regioes penduradas a mais de 44 graus, fora da mesa")
    porta = construir_porta_deitada(cx)
    for nome, s in (("concha", pecas["concha"]),
                    ("tampa de cabeca para baixo", de_cabeca_para_baixo(pecas["tampa"])),
                    ("tampa de pe", pecas["tampa"].translate(cq.Vector(0, 0, -pecas["tampa"].BoundingBox().zmin))),
                    ("tecla-1", pecas["tecla-1"]), ("porta-usb deitada", porta)):
        regs = balancos(s)
        sup = [g for g in regs if g["tipo"] == "suporte"]
        print(f"  {nome}: {sum(g['area'] for g in sup):.0f} mm2 com suporte em {len(sup)} regioes"
              + (f", a maior {sup[0]['area']:.0f} mm2 em x {sup[0]['min'][0]:.0f}-{sup[0]['max'][0]:.0f}, "
                 f"y {sup[0]['min'][1]:.0f}-{sup[0]['max'][1]:.0f}, z {sup[0]['min'][2]:.1f}" if sup else "")
              + f"; {sum(1 for g in regs if g['tipo'] != 'suporte')} furos, pontes curtas e frisos")
    print(f"{time.time() - t0:.0f} s")
    return 0


def construir_concha_sem_nervuras(cx) -> cq.Shape:
    """The shell without its cell ribs, to see where another cell fits."""
    guardadas = cx.nervuras
    cx.nervuras = []
    original = C.Malha
    C.Malha = MalhaCQ
    try:
        return cx.concha().solido()
    finally:
        C.Malha = original
        cx.nervuras = guardadas


def construir_porta_deitada(cx) -> cq.Shape:
    original = C.Malha
    C.Malha = MalhaCQ
    try:
        return cx.porta_3d(origem=(0, 0, 0)).solido()
    finally:
        C.Malha = original


if __name__ == "__main__":
    raise SystemExit(main())
