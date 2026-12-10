"""Animacao da montagem da caixa, como uma pessoa monta: a tampa na bancada
(de face para cima: modulos da faceta, cobertura, lente; virada: teclado,
pinos, quadro e os parafusos dele, fios, emendas, fita da janela) e depois a
concha (ePTFE, celula, placa com o plugue do chicote, parafusos, bateria,
espumas, a tela ligada em pe e deitada com as fitas dobrando, o anel da
junta, a tampa, os parafusos dela e o tampao do USB-C), na ordem de
13-montagem-da-caixa.md, a mesma que caixa_cad.py confere na regra CC7. Gera
docs/img/hardware/montagem/montagem.gif e um quadro do fim de cada passo
(passo-NN.png), as figuras do documento.

Uso, num Python com CadQuery 2.x e VTK (o .venv-cad do dono):
  <venv-cad>/python -I hardware_gnssbike/caixa/animacao.py [--teste] [--so-gif]
  --teste: so alguns quadros-chave em build/anim/ (enquadramento e cores)
  --so-gif: refaz o GIF com os quadros que ja estao em build/anim/
Every part is where caixa_cad.py builds it, in the printer's frame (x
across, y along the case from the USB-C end, z up); each one walks a
"track" of offsets that ends at zero in the step it goes in. The lid's
parts walk theirs in the lid's frame, so that those that go in from inside
come down onto it once it lies face down.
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
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import caixa_cad as K  # noqa: E402

C = K.C
RAIZ = HERE.parents[1]
SAIDA = RAIZ / "docs" / "img" / "hardware" / "montagem"
GIF = SAIDA / "montagem.gif"
QUADROS = RAIZ / "build" / "anim"
FPS = 15
RW, RH = 1440, 810            # rendered, then reduced for the frames (smooths the edges)
GW, GH = 960, 540
GIF_FPS, GIF_TAM = 10, (672, 378)   # the GIF: under 10 MB, which GitHub shows without trouble
PW, PH = 1200, 675            # each step's picture for the document
BG = (0.965, 0.965, 0.97)
VIEW = 24.0                   # vertical view angle (degrees)
TOP_F, BOT_F = 0.08, 0.14     # title band on top and caption band below, share of the height

COR = {
    "concha": (0.40, 0.41, 0.45), "tampa": (0.48, 0.49, 0.53), "quadro": (0.60, 0.61, 0.65),
    "pino": (0.90, 0.88, 0.80), "teclado": (0.13, 0.13, 0.14), "janela": (0.93, 0.93, 0.88),
    "lente": (0.16, 0.18, 0.21), "tampao": (0.10, 0.10, 0.11), "modulo": (0.07, 0.09, 0.22),
    "cobertura": (0.80, 0.88, 0.94), "junta": (0.84, 0.84, 0.80), "eptfe": (0.98, 0.98, 0.98),
    "celula": (0.72, 0.74, 0.78), "fita2f": (0.86, 0.24, 0.20), "espuma": (0.95, 0.93, 0.86),
    "anel": (0.97, 0.97, 0.95), "parafuso": (0.76, 0.77, 0.81), "jst": (0.94, 0.93, 0.87),
    "vermelho": (0.82, 0.12, 0.10), "preto": (0.12, 0.12, 0.13), "amarelo": (0.95, 0.80, 0.15),
    "azul": (0.15, 0.35, 0.85), "fpc": (0.86, 0.56, 0.16), "reforco": (0.10, 0.10, 0.10),
    "laranja": (0.95, 0.45, 0.10), "emenda": (0.20, 0.20, 0.22),
    "vidro": (0.13, 0.14, 0.17), "ativa": (0.62, 0.66, 0.62),
}
OPACO = 1.0


# ------------------------------------------------------------------ the scene

def placa_colorida(cx) -> tuple[np.ndarray, np.ndarray]:
    """The board as the default build has it, each triangle with its colour
    (kicad-cli's GLB with its materials, and the bodies make_3d.py adds),
    in the printer's frame."""
    M3 = C.M3
    j, bina = M3.ler_glb(M3._glb_atual())
    fora = M3.montagem_padrao()
    desloca = np.array([C.PLACA_X0 - C.MP.ORIGEM[0], C.PLACA_Y0 - C.MP.ORIGEM[1], C.PLACA_Z0])
    cores = [np.array(m.get("pbrMetallicRoughness", {}).get("baseColorFactor", [0.7, 0.7, 0.7, 1.0])[:3])
             for m in j.get("materials", [])] or [np.array([0.7, 0.7, 0.7])]
    ts, cs = [], []

    def andar(i_no: int, pai: np.ndarray) -> None:
        no = j["nodes"][i_no]
        if no.get("name", "") in fora:
            return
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
                ts.append(np.stack([t[..., 0] * 1000.0, t[..., 2] * 1000.0, t[..., 1] * 1000.0], axis=-1) + desloca)
                cs.append(np.tile(cores[prim.get("material") or 0], (n, 1)))
        for f in no.get("children", []):
            andar(f, m)

    cena = j.get("scenes", [{}])[j.get("scene", 0)]
    for i_no in cena.get("nodes", []):
        andar(i_no, np.eye(4))
    for t, c in (M3.caixas_das_pecas(fora), M3.jumpers_da_montagem()):
        ts.append(t + desloca)
        cs.append(c)
    return K._plano_para_fisico(np.concatenate(ts)), np.concatenate(cs)


def caixa_plano(x0, y0, z0, x1, y1, z1) -> cq.Shape:
    return K.caixote(x0, y0, z0, x1, y1, z1)


def anel_plano(fora, dentro, z0, z1) -> cq.Shape:
    return caixa_plano(*fora[:2], z0, *fora[2:], z1).cut(caixa_plano(*dentro[:2], z0 - 1, *dentro[2:], z1 + 1))


def centro(s) -> np.ndarray:
    bb = s.BoundingBox()
    return np.array([(bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2, (bb.zmin + bb.zmax) / 2])


def cena(cx):
    """Every body of the animation: (name, shape, colour, opacity, group,
    tracks). A shape is a CadQuery solid, or (triangles, colours) for the
    board. The display, its tails and the cables are drawn per frame."""
    pecas = K.construir(cx)
    comp = K.comprados(cx)
    paraf = K.parafusos(cx)
    objs = []

    def add(nome, shape, cor, grupo, trilhas=(), opac=OPACO):
        objs.append(dict(nome=nome, shape=shape, cor=COR.get(cor, cor) if isinstance(cor, str) else cor,
                         opac=opac, grupo=grupo, tr=list(trilhas)))

    def fio(nome, pts, sinal, grupo, trilhas=()):
        add(nome, dict(tubo=K._plano_para_fisico(np.array(pts, float)), raio=K.FIO_D / 2),
            K.COR_FIO[sinal], grupo, trilhas)

    # the lid and what goes on its face (part 1, on the bench, face up)
    add("tampa", pecas["tampa"], "tampa", "tampa")
    xs_fio = sorted((f[0] + f[2]) / 2 for f in cx.furos_fio)
    yf = (cx.furos_fio[0][1] + cx.furos_fio[0][3]) / 2
    piso = C.T_C + C.FACETA_SOBE - C.COBERTURA_ESP - C.MODULO_BOLSO      # the pocket's floor
    for k in sorted(pecas):
        if k.startswith("modulo-"):
            add(k, pecas[k], "modulo", "tampa", ["modulos"])
            # its two wires, soldered on its back, down through the slots
            # under its ends: the outer one its -, the inner one its +
            # (caixa_cad.chicote)
            bb = pecas[k].BoundingBox()
            for x in (x for x in xs_fio if bb.xmin - 1 < x < bb.xmax + 1):
                i = xs_fio.index(x)
                fio(f"{k}-fio{i + 1}", [(x, yf, piso + C.MODULO_FITA), (x, yf, piso - C.FACETA_FUNDO - 1.2)],
                    "N" if i in (0, len(xs_fio) - 1) else "A", "tampa", ["modulos"])
    add("cobertura-faceta", pecas["cobertura-faceta"], "cobertura", "tampa", ["cobertura"], opac=0.45)
    add("lente", comp["lente"], "lente", "tampa", ["lente"], opac=0.55)
    # what goes in from inside, the lid face down: the keypad, the pins, the
    # frame and its two screws
    add("teclado", pecas["teclado"], "teclado", ("tampa", "teclado"), ["teclado"])
    add("janelas-teclado", pecas["janelas-teclado"], "janela", ("tampa", "teclado"), ["teclado"], opac=0.85)
    for k in sorted(pecas):
        if k.startswith("pino-"):
            add(k, pecas[k], "pino", ("tampa", "pinos"), ["pinos"])
    add("quadro", pecas["quadro"], "quadro", ("tampa", "quadro"), ["quadro"])
    for k in sorted(paraf):
        if k.startswith("parafuso-quadro"):
            add(k, paraf[k], "parafuso", ("tampa", "parafusos-quadro"), ["parafusos-quadro"])
    # the panels' harness taped inside the lid (caixa_cad.chicote, CC15)
    ch = K.chicote(cx)
    for nome, pts, sinal in ch["fios"]:
        fio(nome, pts, sinal, ("tampa", "fios"))
    for nome, (x, y0, z, y1) in ch["emendas"]:
        add(nome, dict(tubo=K._plano_para_fisico(np.array([(x, y0, z), (x, y1, z)])), raio=K.EMENDA_D / 2),
            "emenda", ("tampa", "emendas"))
    dx0, dy0, dx1, dy1 = cx.display          # the JDI's glass: 1,42 in from its tail edge, 0,70 from
    vidro = (dx0 + 1.42, dy0 + 0.35, dx1 - 0.70, dy1 - 0.35)   # the far one, 0,35 from the ends (p. 34)
    add("anel", anel_plano(vidro, cx.janela, C.DISPLAY_Z1, C.TAMPA_Z0), "anel", ("tampa", "anel"), ["anel"])
    # the shell and what goes in it (part 2)
    add("concha", pecas["concha"], "concha", "concha")
    for k in sorted(comp):
        if k.startswith("eptfe-"):
            add(k, comp[k], "eptfe", "eptfe", ["eptfe"])
    cel = cx.celula
    add("fita-celula", caixa_plano(cel[0] + 2, cel[1] + 2, C.FUNDO, cel[2] - 2, cel[3] - 6, C.CELULA_Z0),
        "fita2f", "celula", ["fita2f"])
    add("celula", comp["celula"], "celula", "celula", ["celula"])
    add("placa", placa_colorida(cx), None, "placa", ["placa"])
    pl103, fi103 = K.plugue(cx.pecas["J103"], K.PLUGUES["J103"])
    add("plugue-J103", pl103.fuse(fi103), "jst", "zhr4", ["placa"])
    for k in sorted(paraf):
        if k.startswith("parafuso-placa"):
            add(k, paraf[k], "parafuso", "parafusos-placa", ["parafusos-placa"])
    pl102, fi102 = K.plugue(cx.pecas["J102"], K.PLUGUES["J102"])
    add("plugue-J102", pl102.fuse(fi102), "jst", "celula", ["celula", "j102"])
    for k in sorted(comp):
        if k.startswith("espuma-"):
            add(k, comp[k], "espuma", "espumas", ["espumas"])
    add("junta-espuma", comp["junta-espuma"], "junta", "junta", ["junta"])
    for k in sorted(paraf):
        if k.startswith("parafuso-tampa"):
            add(k, paraf[k], "parafuso", "parafusos-tampa", ["parafusos-tampa"])
    add("tampao", pecas["tampao"], "tampao", "tampao", ["tampao"])
    return objs, comp


# ------------------------------------------------------------------ steps

def S(nome, cap, dur, mv=(), parte=2, shot=None, tampa=None, tela=None, ver=None):
    """A step: its caption and length (s); the tracks that walk; a new camera
    shot; what the lid does (turns over on the bench, goes aside, turns
    back over the shell, comes down); the display (its tracks and turn);
    which groups show from here on (`ver`)."""
    return dict(nome=nome, cap=cap, dur=dur, mv=list(mv), parte=parte, shot=shot, tampa=tampa, tela=tela, ver=ver)


V_TAMPA = dict(d=(-0.30, -0.62, 0.72))
V_CONCHA = dict(d=(-0.42, -0.62, 0.66), alvo="concha")
V_ESQ = dict(d=(-0.78, -0.40, 0.48), alvo="esquerda")
STEPS = [
    S("pecas", "A tampa de face para cima e as peças da face: os dois módulos, cada um com um par de fios "
      "soldado no + e no − do verso, a cobertura e a lente", 2.0, parte=1, shot=V_TAMPA, ver={"tampa": True}),
    S("modulos", "Os dois módulos nos bolsos da faceta, sobre fita de 0,15; os fios descem pelas fendas debaixo "
      "das pontas", 1.8, ["modulos"], parte=1, shot=dict(V_TAMPA, alvo="faceta", trans=0.6)),
    S("cobertura", "Cordão contínuo de silicone neutro em volta do bolso e a cobertura transparente por cima",
      1.6, ["cobertura"], parte=1),
    S("lente", "A lente no rebaixo da face, sobre a fita de 0,15, com a borda preta para baixo; o filme de "
      "proteção de fora fica até o fim", 1.8, ["lente"], parte=1, shot=dict(V_TAMPA, trans=0.6)),
    S("vira", "Vire a tampa sobre um pano limpo: por dentro, os furos das teclas e das janelas e, nas fendas, as "
      "pontas dos fios", 1.8, parte=1, tampa=dict(gira=(0.0, 180.0))),
    S("teclado", "O teclado de TPU por dentro: cada capa no furo da sua tecla e as janelas translúcidas nos "
      "furos dos LEDs e do sensor de luz", 1.8, ["teclado"], parte=1, ver={"teclado": True}),
    S("pinos", "Os três pinos de cabeça para baixo, um sobre cada tecla da manta", 1.4, ["pinos"], parte=1,
      ver={"pinos": True}, shot=dict(V_TAMPA, alvo="teclado", trans=0.6)),
    S("quadro", "O quadro desce sobre a manta: cada pino entra na sua guia, e um tubo de luz fica sob cada "
      "janela", 1.6, ["quadro"], parte=1, ver={"quadro": True}),
    S("parafusos-quadro", "Dois M2 × 5 pelas orelhas do quadro até as bossas da tampa: o friso aperta a borda "
      "da manta", 1.4, ["parafusos-quadro"], parte=1, ver={"parafusos-quadro": True}),
    S("fios", "Os fios presos com fita kapton por dentro da tampa, longe da janela e dos furos; sele as fendas "
      "por dentro", 2.2, parte=1, shot=dict(V_TAMPA, trans=0.6)),
    S("emendas", "Duas emendas com termorretrátil ao lado da placa: os dois + numa, os dois − na outra", 1.6,
      parte=1, shot=dict(V_TAMPA, alvo="emendas", trans=0.6), ver={"fios": True, "emendas": True}),
    S("zhr4", "Das emendas, dois fios de 60 mm crimpados no ZHR-4: o + no pino 1, o − no 4. Meça os painéis "
      "no sol com o multímetro", 1.8, parte=1, ver={"zhr4": True}),
    S("anel", "Fita adesiva de 0,2 em anel, de peça única, em volta da janela; o liner de baixo fica até fechar",
      1.6, ["anel"], parte=1, ver={"anel": True}, shot=dict(V_TAMPA, trans=0.6)),
    S("concha", "A tampa fica à esquerda, de face para baixo, presa só pelo chicote; a concha: o canal da junta, "
      "as torres dos parafusos, as bossas e os pilares da placa", 2.0, tampa=dict(ao_lado=True),
      shot=dict(d=(-0.42, -0.62, 0.66), trans=0.9), ver={"concha": True}),
    S("eptfe", "Os dois adesivos de ePTFE nos rebaixos dos respiros, por dentro: o do buzzer e o do barômetro",
      1.6, ["eptfe"], ver={"eptfe": True}, shot=dict(V_CONCHA, trans=0.6)),
    S("celula", "Fita dupla face no fundo e a célula 705050 entre as paredes, contra a nervura; o cabo, já com "
      "a carcaça SH, sai na ponta livre", 2.0, ["fita2f", "celula"], ver={"celula": True}),
    S("j103", "O ZHR-4 do chicote no J103, por baixo da placa, com a placa ainda fora da concha", 2.2, ["j103"],
      shot=dict(d=(-0.80, -0.45, 0.30), alvo="placa-alta", trans=0.7), ver={"placa": True}),
    S("placa", "A placa desce na vertical sobre os quatro pilares e as duas bossas", 1.8, ["placa"],
      shot=dict(V_CONCHA, trans=0.6)),
    S("parafusos-placa", "Dois M2 × 6, sem apertar demais", 1.2, ["parafusos-placa"],
      ver={"parafusos-placa": True}),
    S("j102", "Plugue da bateria no J102, pela esquerda", 1.8, ["j102"],
      shot=dict(d=(-0.75, -0.55, 0.38), alvo="j102", trans=0.6)),
    S("espumas", "Quatro espumas de 3,5 a 4 mm, 5 × 5, nos cantos debaixo da tela, com o liner de cima", 1.6,
      ["espumas"], shot=dict(V_CONCHA, trans=0.6), ver={"espumas": True}),
    S("tela-pe", "A tela em pé sobre a borda esquerda da placa, com a face para a esquerda; as fitas descem até "
      "o J401 e o J402", 2.0, tela=dict(desce=True), shot=dict(V_ESQ, trans=0.7), ver={"tela": True}),
    S("encaixe", "Abra o atuador de cada conector, empurre a fita até o fim e feche o atuador", 2.2,
      tela=dict(encaixa=True), shot=dict(d=(-0.80, -0.36, 0.48), alvo="conectores", trans=0.8)),
    S("deita", "Deite a tela sobre as espumas: as fitas dobram em C por baixo do vidro", 3.0,
      tela=dict(gira=(90.0, 0.0)), shot=dict(d=(-0.70, -0.50, 0.52), alvo="concha", trans=0.8)),
    S("dobra", "As duas fitas dobradas em C entre a borda da placa e a tela: o reforço da ponta fica reto até "
      "o conector", 2.0, shot=dict(d=(-0.93, -0.22, 0.30), alvo="dobra", trans=0.8)),
    S("junta", "O anel de espuma de silicone no canal da concha, sem esticar nem torcer", 1.8, ["junta"],
      ver={"junta": True}, shot=dict(V_CONCHA, trans=0.7)),
    S("tampa-vira", "Tire o liner da fita da janela e vire a tampa por cima da concha, como a página de um livro: "
      "o chicote dobra junto à borda esquerda", 2.4, tampa=dict(fecha=True),
      shot=dict(d=(-0.42, -0.62, 0.66), trans=0.8)),
    S("tampa", "Baixe a tampa na vertical: a língua entra no canal e aperta a espuma até o batente, as abas "
      "centram a tela e cada pino assenta na sua chave", 2.2, tampa=dict(desce=True),
      shot=dict(V_CONCHA, trans=0.6)),
    S("parafusos-tampa", "Vire a caixa: três M2 × 8 por baixo, nas torres de fora da junta, e o de vedação, com "
      "o anel sob a cabeça, na torre do canto esquerdo do USB-C", 2.0, ["parafusos-tampa"],
      ver={"parafusos-tampa": True}, shot=dict(d=(-0.35, -0.55, -0.76), trans=0.9)),
    S("tampao", "O tampão de TPU entra na abertura do USB-C, rente à face, e a cabeça em T da alça, na fenda do "
      "fundo", 1.8, ["tampao"], shot=dict(d=(-0.30, -0.86, 0.42), alvo="tampao", trans=0.7),
      ver={"tampao": True}),
    S("pronto", "Pronto: 60,2 × 111 × 18 mm", 3.6, shot=dict(d=(-0.42, -0.62, 0.66), gira=True, trans=0.8)),
]
# the lid's groups, which ride on it
GRUPOS_TAMPA = ("tampa", "teclado", "pinos", "quadro", "parafusos-quadro", "anel", "fios", "emendas", "zhr4")
GRUPOS0 = {g: False for g in GRUPOS_TAMPA + ("concha", "eptfe", "celula", "placa", "parafusos-placa",
                                             "espumas", "tela", "junta", "parafusos-tampa", "tampao")}
LEVANTA = 25.0                 # how high the lid rides while it turns over the shell


def trilhas(cx) -> dict:
    """Each track's offsets, the last always zero (where the part goes). The
    battery's plug waits on the floor beside the cell, its underside 0,2
    over the floor, before it goes up and into J102."""
    sobe = C.FUNDO + 0.2 - C.PLACA_Z1
    t = {
        "modulos": [(0, 0, 14), (0, 0, 0)], "cobertura": [(0, 0, 20), (0, 0, 0)], "lente": [(0, 0, 12), (0, 0, 0)],
        "teclado": [(0, 0, -14), (0, 0, 0)], "pinos": [(0, 0, -10), (0, 0, 0)], "quadro": [(0, 0, -16), (0, 0, 0)],
        "parafusos-quadro": [(0, 0, -10), (0, 0, 0)], "anel": [(0, 0, -8), (0, 0, 0)],
        "eptfe": [(0, 0, 12), (0, 0, 0)], "fita2f": [(0, 0, 25), (0, 0, 0)], "celula": [(0, 0, 32), (0, 0, 0)],
        "placa": [(0, 0, 26), (0, 0, 0)], "parafusos-placa": [(0, 0, 14), (0, 0, 0)],
        "j102": [(-12, 0, sobe), (-6, 0, 0), (0, 0, 0)], "espumas": [(0, 0, 12), (0, 0, 0)],
        "junta": [(0, 0, 16), (0, 0, 0)], "j103": [(0, 0, 0), (0, 0, 0)],
        "parafusos-tampa": [(0, 0, -14), (0, 0, 0)], "tampao": [(0, -14, 0), (0, 0, 0)],
    }
    return {k: [np.array(p, float) for p in v] for k, v in t.items()}


def _ease(u: float) -> float:
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def _ao_longo(pts: list, s: float) -> np.ndarray:
    seg = [float(np.linalg.norm(b - a)) for a, b in zip(pts[:-1], pts[1:])]
    tot = sum(seg)
    if tot < 1e-9:
        return pts[-1]
    d = s * tot
    for i, L in enumerate(seg):
        if d <= L or i == len(seg) - 1:
            return pts[i] + (0.0 if L < 1e-9 else min(1.0, d / L)) * (pts[i + 1] - pts[i])
        d -= L
    return pts[-1]


class Tempo:
    """The scene at an instant: each track's offset, the groups shown, the
    lid's turn on the bench, the display's pose."""

    def __init__(self, cx):
        self.trilhas = trilhas(cx)
        self.inicio, t = [], 0.0
        self.janela, self.comeco = {}, {}
        for st in STEPS:
            self.inicio.append(t)
            a, b = t + 0.08 * st["dur"], t + 0.88 * st["dur"]
            for k in st["mv"]:
                self.janela[k] = (a, b)
                self.comeco[k] = t
            t += st["dur"]
        self.total = t

    def passo(self, t: float) -> int:
        i = 0
        for j, s0 in enumerate(self.inicio):
            if t >= s0 - 1e-9:
                i = j
        return i

    def u(self, i: int, t: float) -> float:
        st = STEPS[i]
        return _ease((t - self.inicio[i] - 0.08 * st["dur"]) / (0.80 * st["dur"]))

    def desloc(self, k: str, t: float) -> np.ndarray:
        pts = self.trilhas[k]
        if k not in self.janela:
            return pts[-1]
        t0, t1 = self.janela[k]
        return _ao_longo(pts, _ease((t - t0) / (t1 - t0)))

    def grupos(self, t: float) -> dict:
        g = dict(GRUPOS0)
        for i in range(self.passo(t) + 1):
            g.update(STEPS[i]["ver"] or {})
        return g

    def estado_tampa(self, t: float) -> tuple:
        """(turn about its middle on the bench, how far it went aside, turn
        about the shell's left edge or None, how high it rides)."""
        ang_c, lado, ang_h, alto = 0.0, 0.0, None, 0.0
        for i, st in enumerate(STEPS):
            tg = st["tampa"]
            if not tg or t < self.inicio[i]:
                continue
            u = self.u(i, t)
            if "gira" in tg:
                ang_c = tg["gira"][0] + (tg["gira"][1] - tg["gira"][0]) * u
            if tg.get("ao_lado"):
                lado = u
            if tg.get("fecha"):
                ang_h, alto = 180.0 * (1 - u), LEVANTA * u
            if tg.get("desce"):
                ang_h, alto = 0.0, LEVANTA * (1 - u)
        return ang_c, lado, ang_h, alto

    def janela_de(self, nome: str) -> tuple[float, float]:
        i = [s["nome"] for s in STEPS].index(nome)
        return self.inicio[i], self.inicio[i] + STEPS[i]["dur"]

    def tela(self, t: float) -> tuple[float, float, float]:
        """(drop over the stood pose, how far its tails are in, turn)."""
        desce, encaixe, theta = 30.0, 0.0, 90.0
        for i, st in enumerate(STEPS):
            tl = st["tela"]
            if not tl or t < self.inicio[i]:
                continue
            u = self.u(i, t)
            if tl.get("desce"):
                desce = 30.0 * (1 - u)
            if tl.get("encaixa"):
                desce, encaixe = 0.0, u
            if tl.get("gira"):
                desce, encaixe = 0.0, 1.0
                theta = tl["gira"][0] + (tl["gira"][1] - tl["gira"][0]) * u
        return desce, encaixe, theta


# ------------------------------------------------------------------ the display and its tails

FITA_FORA = 2.0                # how far out of its connector a tail waits before it goes in


class Tela:
    """The JDI and its two tails, posed: stood up over the board's left edge
    (90 degrees) to laid down (0), turning about caixa_cad.pivo_tela. Each
    tail is its stiffened end, straight from inside the connector, and a
    flexible run as long as the rest of it, a Hermite curve from the
    stiffener to the glass's edge."""

    def __init__(self, cx, comp):
        self.cx = cx
        self.p, self.q = K.pivo_tela(cx)
        self.vidro = comp["display"]
        ax, ay = (cx.janela[0] + cx.janela[2]) / 2, (cx.janela[1] + cx.janela[3]) / 2
        self.ativa = caixa_plano(ax - 17.64, ay - 29.4, C.DISPLAY_Z1 - 0.02, ax + 17.64, ay + 29.4, C.DISPLAY_Z1 + 0.02)
        self.fitas = {}
        for ref, f in K.FITAS.items():
            s = f["reforco"][1]
            g = K.fita_geometria(cx, ref, K.FITA_H[1], s)
            self.fitas[ref] = dict(
                s0=np.array([g["x_m"] + K.FITA_ENTRA, g["z_c"]]), s1=np.array([g["x_m"] - (s - K.FITA_ENTRA), g["z_c"]]),
                qf=np.array([g["x_e"], g["z_s"]]), livre=K.FITA_COMP - s, w=f["w"], raiz=f["raiz"],
                y=C.H_C - (C.PLACA_Y0 + cx.pecas[ref]["y"]))

    def matriz(self, desce: float, encaixe: float, theta: float) -> np.ndarray:
        a = math.radians(theta)
        c, s = math.cos(a), math.sin(a)
        r = np.eye(4)
        r[0, 0], r[0, 2], r[2, 0], r[2, 2] = c, -s, s, c          # +x toward +z as theta grows
        t0, t1 = np.eye(4), np.eye(4)
        t0[0, 3], t0[2, 3] = -self.p, -self.q
        t1[0, 3], t1[2, 3] = self.p, self.q
        m = t1 @ r @ t0
        m[0, 3] += -FITA_FORA * (1 - encaixe)
        m[2, 3] += desce
        return m

    def _rot(self, theta: float, v) -> np.ndarray:
        a = math.radians(theta)
        return np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])

    def curva(self, ref: str, theta: float) -> tuple[np.ndarray, np.ndarray]:
        """The tail's centre line in (x, z) with the display turned theta and
        the tail home, from inside the connector to the glass, and its width
        along it: the stiffened end first, then the flexible run."""
        f = self.fitas[ref]
        pv = np.array([self.p, self.q])
        qq = pv + self._rot(theta, f["qf"] - pv)
        tq = self._rot(theta, (1.0, 0.0))
        s1 = f["s1"]
        u = np.linspace(0.0, 1.0, 40)
        h00, h10, h01, h11 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u, -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2

        def pontos(k):
            return (h00[:, None] * s1 + h10[:, None] * k * np.array([-1.0, 0.0])
                    + h01[:, None] * qq + h11[:, None] * k * tq)

        def comp(k):
            p = pontos(k)
            return float(np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1)))
        lo, hi = 0.05, 40.0
        for _ in range(50):
            mid = (lo + hi) / 2
            if comp(mid) < f["livre"]:
                lo = mid
            else:
                hi = mid
        flex = pontos((lo + hi) / 2)
        rigido = np.linspace(f["s0"], s1, 6)
        pts = np.vstack([rigido, flex[1:]])
        larg = np.full(len(pts), f["w"])
        n = len(flex) - 1
        larg[-n:] = f["w"] + (f["raiz"] - f["w"]) * np.clip((np.linspace(0, 1, n) - 0.6) / 0.4, 0, 1) ** 2
        return pts, larg

    def fita_tris(self, ref: str, desce: float, encaixe: float, theta: float) -> tuple[np.ndarray, int]:
        """Triangles of a tail as a strip 0,15 thick (its stiffened end 0,3),
        posed; and how many belong to the stiffened end (drawn black)."""
        pts, larg = self.curva(ref, theta)
        f = self.fitas[ref]
        off = np.array([-FITA_FORA * (1 - encaixe), desce])
        pts = pts + off
        tang = np.gradient(pts, axis=0)
        tang /= np.linalg.norm(tang, axis=1)[:, None]
        nrm = np.stack([-tang[:, 1], tang[:, 0]], axis=1)
        tris, n_rig = [], 0
        for i in range(len(pts) - 1):
            e = 0.15 if i < 5 else 0.075
            quads = []
            for a, b in ((i, i + 1),):
                pa, pb = pts[a], pts[b]
                wa, wb = larg[a] / 2, larg[b] / 2
                ca = [(pa + nrm[a] * e, -wa), (pa + nrm[a] * e, wa), (pa - nrm[a] * e, wa), (pa - nrm[a] * e, -wa)]
                cb = [(pb + nrm[b] * e, -wb), (pb + nrm[b] * e, wb), (pb - nrm[b] * e, wb), (pb - nrm[b] * e, -wb)]
                for k in range(4):
                    quads.append((ca[k], ca[(k + 1) % 4], cb[(k + 1) % 4], cb[k]))
            for q in quads:
                v = [np.array([p[0][0], f["y"] + p[1], p[0][1]]) for p in q]
                tris += [(v[0], v[1], v[2]), (v[0], v[2], v[3])]
            if i < 5:
                n_rig = len(tris)
        return np.array(tris), n_rig


def tubo(pts: np.ndarray, raio: float):
    """A wire along points (n, 3): a VTK tube."""
    import vtk  # noqa: PLC0415
    from vtk.util.numpy_support import numpy_to_vtk  # noqa: PLC0415
    vp = vtk.vtkPoints()
    vp.SetData(numpy_to_vtk(np.ascontiguousarray(pts, dtype=np.float64), deep=1))
    linha = vtk.vtkPolyLine()
    linha.GetPointIds().SetNumberOfIds(len(pts))
    for i in range(len(pts)):
        linha.GetPointIds().SetId(i, i)
    cel = vtk.vtkCellArray()
    cel.InsertNextCell(linha)
    pd = vtk.vtkPolyData()
    pd.SetPoints(vp)
    pd.SetLines(cel)
    tf = vtk.vtkTubeFilter()
    tf.SetInputData(pd)
    tf.SetRadius(raio)
    tf.SetNumberOfSides(10)
    tf.CappingOn()
    tf.Update()
    return tf.GetOutput()


def _ate(pts: np.ndarray, u: float) -> np.ndarray:
    """The first u of a polyline, by length."""
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    alvo, out = u * float(seg.sum()), [pts[0]]
    for a, b, L in zip(pts[:-1], pts[1:], seg):
        if alvo <= 1e-9:
            break
        f = min(1.0, alvo / L) if L > 1e-9 else 1.0
        out.append(a + f * (b - a))
        alvo -= L
    return np.array(out)


def _reamostrar(pts: np.ndarray, n: int) -> np.ndarray:
    """A polyline as n points evenly spaced along it."""
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.r_[0.0, np.cumsum(seg)]
    alvo = np.linspace(0.0, s[-1], n)
    return np.c_[[np.interp(alvo, s, pts[:, k]) for k in range(3)]].T


def bezier(p0, p1, p2, p3, n=30) -> np.ndarray:
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u ** 2 * p2 + u ** 3 * p3


class Cabos:
    """The cell's cable to J102's plug, drawn per frame between the two."""

    def __init__(self, cx, objs):
        por = {o["nome"]: o for o in objs}
        cel = por["celula"]["shape"].BoundingBox()
        self.ini_bat = np.array([cel.xmin + 12.0, cel.ymin + 0.5, (cel.zmin + cel.zmax) / 2])
        b = por["plugue-J102"]["shape"].BoundingBox()
        self.fim_bat = np.array([b.xmin - 0.5, (b.ymin + b.ymax) / 2, (b.zmin + b.zmax) / 2])

    def bateria(self, d_cel: np.ndarray, d_plug: np.ndarray) -> list:
        a, b = self.ini_bat + d_cel, self.fim_bat + d_plug
        out = []
        for dy, cor in ((-0.7, "vermelho"), (0.7, "preto")):
            p = bezier(a + (0, dy, 0), a + (-8, dy, 1.0), b + (-10, dy, 0), b + (0, dy, 0))
            out.append((p, 0.5, cor))
        return out


# ------------------------------------------------------------------ camera

def _base(d):
    d = np.array(d, float)
    d /= np.linalg.norm(d)
    r = np.cross(-d, (0.0, 0.0, 1.0))
    if np.linalg.norm(r) < 1e-6:
        r = np.array([1.0, 0.0, 0.0])
    r /= np.linalg.norm(r)
    return d, r, np.cross(r, -d)


def _precisa(q, d, r, u, w, h):
    tv = math.tan(math.radians(VIEW / 2)) * (1 - TOP_F - BOT_F)
    th = math.tan(math.radians(VIEW / 2)) * w / h * 0.96
    x, y, z = q @ r, q @ u, q @ d
    return max(np.max(z + np.abs(x) / th), np.max(z + np.abs(y) / tv))


def enquadrar(pts, d, w=RW, h=RH, margem=1.08):
    d, r, u = _base(d)
    c = (pts.min(0) + pts.max(0)) / 2
    for _ in range(3):
        q = pts - c
        D = _precisa(q, d, r, u, w, h)
        x, y, z = q @ r, q @ u, q @ d
        sx, sy = x / (D - z), y / (D - z)
        c = c + D * (r * (sx.max() + sx.min()) / 2 + u * (sy.max() + sy.min()) / 2)
    D = _precisa(pts - c, d, r, u, w, h) * margem
    c = c - u * D * math.tan(math.radians(VIEW / 2)) * (BOT_F - TOP_F)
    return c, D


def _rz(d, deg):
    a = math.radians(deg)
    return np.array([d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2]])


# ------------------------------------------------------------------ drawing

def _fonte(sz, negrito=False):
    for f in (("arialbd.ttf" if negrito else "arial.ttf"), "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def _quebrar(d, txt, fonte, w):
    out, linha = [], ""
    for p in txt.split():
        t = (linha + " " + p).strip()
        if d.textlength(t, font=fonte) <= w:
            linha = t
        else:
            out.append(linha)
            linha = p
    return out + [linha]


def legenda(im, n, st):
    w, h = im.size
    k = w / GW
    d = ImageDraw.Draw(im, "RGBA")
    f1, f2, f3 = _fonte(int(17 * k), True), _fonte(int(20 * k)), _fonte(int(14 * k), True)
    d.text((16 * k, 12 * k), "GNSS Bike Computer · montagem da caixa", fill=(30, 30, 36), font=f1)
    d.text((16 * k, 34 * k), "PARTE 1 · A TAMPA, NA BANCADA" if st["parte"] == 1 else "PARTE 2 · NA CONCHA",
           fill=(200, 80, 30), font=f3)
    linhas = _quebrar(d, f"{n}. {st['cap']}", f2, w - 40 * k)
    alt = 14 * k + 26 * k * len(linhas)
    d.rectangle((0, h - alt, w, h), fill=(255, 255, 255, 222))
    for i, ln in enumerate(linhas):
        d.text((20 * k, h - alt + 8 * k + 26 * k * i), ln, fill=(25, 25, 32), font=f2)
    return im


def _luzes(ren, vtk):
    for pos, intens in (((-1.0, 1.2, 1.0), 0.85), ((1.2, 0.2, 0.8), 0.45), ((0.0, 0.0, 1.0), 0.30),
                        ((0.2, -0.6, -1.0), 0.20)):
        lt = vtk.vtkLight()
        lt.SetLightTypeToCameraLight()
        lt.SetPosition(*pos)
        lt.SetFocalPoint(0, 0, 0)
        lt.SetIntensity(intens)
        ren.AddLight(lt)


class Render:
    def __init__(self, objs, w=RW, h=RH):
        import vtk  # noqa: PLC0415
        self.vtk = vtk
        self.win = vtk.vtkRenderWindow()
        self.win.SetOffScreenRendering(1)
        self.win.SetSize(w, h)
        self.ren = vtk.vtkRenderer()
        self.ren.SetBackground(*BG)
        self.ren.AutomaticLightCreationOff()
        _luzes(self.ren, vtk)
        passos = vtk.vtkRenderStepsPass()
        ao = vtk.vtkSSAOPass()
        ao.SetDelegatePass(passos)
        ao.SetRadius(6.0)
        ao.SetBias(0.4)
        ao.SetKernelSize(64)
        ao.BlurOn()
        self.ren.SetPass(ao)
        self.ren.UseFXAAOn()
        self.win.AddRenderer(self.ren)
        self.cam = self.ren.GetActiveCamera()
        self.cam.SetViewAngle(VIEW)
        self.atores = []
        for o in objs:
            a = self._ator(o["shape"], o["cor"], o["opac"])
            self.ren.AddActor(a)
            self.atores.append(a)
        self.dinamicos = []

    def _poly_malha(self, tris, cols):
        vtk = self.vtk
        from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray  # noqa: PLC0415
        n = len(tris)
        vp = vtk.vtkPoints()
        vp.SetData(numpy_to_vtk(np.ascontiguousarray(tris.reshape(-1, 3), dtype=np.float64), deep=1))
        ids = np.empty((n, 4), dtype=np.int64)
        ids[:, 0] = 3
        ids[:, 1:] = np.arange(3 * n).reshape(n, 3)
        cel = vtk.vtkCellArray()
        cel.ImportLegacyFormat(numpy_to_vtkIdTypeArray(ids.reshape(-1), deep=1))
        pd = vtk.vtkPolyData()
        pd.SetPoints(vp)
        pd.SetPolys(cel)
        if cols is not None:
            c = numpy_to_vtk(np.ascontiguousarray((np.clip(cols, 0, 1) * 255).astype(np.uint8)), deep=1)
            c.SetName("cor")
            pd.GetCellData().SetScalars(c)
        return pd

    def _ator(self, shape, cor, opac, brilho=0.25):
        vtk = self.vtk
        if isinstance(shape, tuple):
            pd = self._poly_malha(*shape)
        elif isinstance(shape, np.ndarray):
            pd = self._poly_malha(shape, None)
        elif isinstance(shape, vtk.vtkPolyData):
            pd = shape
        elif isinstance(shape, dict):
            pd = tubo(shape["tubo"], shape["raio"])
        else:
            pd = shape.toVtkPolyData(0.03, 0.12)
        nr = vtk.vtkPolyDataNormals()
        nr.SetInputData(pd)
        nr.SetFeatureAngle(30)
        nr.SplittingOn()
        nr.Update()
        m = vtk.vtkPolyDataMapper()
        m.SetInputConnection(nr.GetOutputPort())
        if isinstance(shape, tuple):
            m.SetScalarModeToUseCellData()
            m.SetColorModeToDirectScalars()
            m.ScalarVisibilityOn()
        else:
            m.ScalarVisibilityOff()
        a = vtk.vtkActor()
        a.SetMapper(m)
        p = a.GetProperty()
        p.SetInterpolationToPhong()
        if cor is not None:
            p.SetColor(*cor)
        p.SetOpacity(opac)
        p.SetSpecular(brilho)
        p.SetSpecularPower(35)
        p.SetAmbient(0.18)
        p.SetDiffuse(0.85)
        return a

    def limpar_dinamicos(self):
        for a in self.dinamicos:
            self.ren.RemoveActor(a)
        self.dinamicos = []

    def dinamico(self, shape, cor, opac=1.0, matriz=None):
        a = self._ator(shape, cor, opac)
        if matriz is not None:
            vm = self.vtk.vtkMatrix4x4()
            vm.DeepCopy(matriz.flatten().tolist())
            a.SetUserMatrix(vm)
        self.ren.AddActor(a)
        self.dinamicos.append(a)

    def quadro(self, mats, vis, olho, foco, tam=None):
        from vtk.util.numpy_support import vtk_to_numpy  # noqa: PLC0415
        if tam and tuple(self.win.GetSize()) != tuple(tam):
            self.win.SetSize(*tam)
        for a, m, v in zip(self.atores, mats, vis):
            a.SetVisibility(bool(v))
            if v:
                vm = self.vtk.vtkMatrix4x4()
                vm.DeepCopy(m.flatten().tolist())
                a.SetUserMatrix(vm)
        self.cam.SetPosition(*olho)
        self.cam.SetFocalPoint(*foco)
        self.cam.SetViewUp(0, 0, 1)
        self.ren.ResetCameraClippingRange()
        self.win.Render()
        w2i = self.vtk.vtkWindowToImageFilter()
        w2i.SetInput(self.win)
        w2i.Update()
        img = w2i.GetOutput()
        w, h, _ = img.GetDimensions()
        arr = vtk_to_numpy(img.GetPointData().GetScalars()).reshape(h, w, -1)[::-1, :, :3]
        return Image.fromarray(arr.copy())


# ------------------------------------------------------------------ the film

def visivel(o, g: dict) -> bool:
    grupos = o["grupo"] if isinstance(o["grupo"], tuple) else (o["grupo"],)
    return all(g.get(k, False) for k in grupos)


def _ry(a_graus: float) -> np.ndarray:
    """A turn about y that takes +x toward +z."""
    a = math.radians(a_graus)
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = math.cos(a), -math.sin(a), math.sin(a), math.cos(a)
    return m


def _t(v) -> np.ndarray:
    m = np.eye(4)
    m[:3, 3] = v
    return m


def _sobre(eixo, a_graus: float) -> np.ndarray:
    """A turn about the line along y through eixo (x, z)."""
    c = np.array([eixo[0], 0.0, eixo[1]])
    return _t(c) @ _ry(a_graus) @ _t(-c)


class Filme:
    def __init__(self):
        self.cx = C.Caixa(C.ler_placa())
        self.objs, comp = cena(self.cx)
        self.tm = Tempo(self.cx)
        self.tela = Tela(self.cx, comp)
        self.cabos = Cabos(self.cx, self.objs)
        for o in self.objs:
            if isinstance(o["shape"], tuple):
                p = o["shape"][0].reshape(-1, 3)
            elif isinstance(o["shape"], dict):
                p = o["shape"]["tubo"]
            else:
                bb = o["shape"].BoundingBox()
                p = np.array([[bb.xmin, bb.ymin, bb.zmin], [bb.xmax, bb.ymax, bb.zmax]])
            o["bb"] = (p.min(0), p.max(0))
        bb = self.tela.vidro.BoundingBox()
        self.bb_tela = (np.array([bb.xmin, bb.ymin, bb.zmin]), np.array([bb.xmax, bb.ymax, bb.zmax]))
        # the lid turns over on the bench about a line along y through its
        # middle, and over the shell about the shell's left edge, at the
        # height that lays it face down on the bench the shell stands on (its
        # Garmin male's foot); the two half turns differ by where it lies aside
        def faixa_z(nomes):
            bbs = [o["bb"] for o in self.objs if o["nome"] in nomes]
            return min(b[0][2] for b in bbs), max(b[1][2] for b in bbs)
        z_tampa, z_topo = faixa_z(("tampa", "teclado", "lente"))
        z_mesa = faixa_z(("concha",))[0]
        self.meio_tampa = (C.W_C / 2, (z_tampa + z_topo) / 2)
        self.dobradica = (0.0, (z_mesa + z_topo) / 2)
        self.aberta = (_sobre(self.dobradica, 180.0) @ np.linalg.inv(_sobre(self.meio_tampa, 180.0)))[:3, 3]
        # the harness: its two wires out of the splices, closed, and the
        # plug they end in, waiting on the lid before it goes into J103: on
        # the lens's back, in the window, near the keys' end
        ch = K.chicote(self.cx)
        self.saida = [(K._plano_para_fisico(pts), sinal) for _n, pts, sinal in ch["saida"]]
        self.fios = {nome: K._plano_para_fisico(pts) for nome, pts, _s in ch["fios"]}
        plug = next(o for o in self.objs if o["nome"] == "plugue-J103")
        self.c_plug = (plug["bb"][0] + plug["bb"][1]) / 2
        alto = plug["bb"][1][2] - plug["bb"][0][2]
        jx0, _jy0, jx1, jy1 = self.cx.janela
        espera = K._plano_para_fisico(np.array([((jx0 + jx1) / 2, jy1 - 10.0,
                                                 C.T_C - C.LENTE_ESP - 0.05 - alto / 2)]))[0]
        self.espera_plug = _t(espera - self.c_plug)
        x0, y0, z0, x1, y1, z1 = K.ROLO
        self.rolo = K._plano_para_fisico(np.array([((x0 + x1) / 2, (y0 + y1) / 2, z0)]))[0], (x1 - x0) / 2 - 0.6, z1 - z0
        self._cameras()

    def pose_tampa(self, t) -> np.ndarray:
        ang_c, lado, ang_h, alto = self.tm.estado_tampa(t)
        if ang_h is None:
            return _t(lado * self.aberta) @ _sobre(self.meio_tampa, ang_c)
        return _t((0.0, 0.0, alto)) @ _sobre(self.dobradica, ang_h)

    def pose_plug(self, t) -> np.ndarray:
        """J103's plug: on the lid, then up into J103 under the board held
        over the shell, then with the board."""
        final = _t(self.tm.desloc("placa", t))
        t0, t1 = self.tm.janela_de("j103")
        a, b = t0 + 0.08 * (t1 - t0), t0 + 0.88 * (t1 - t0)
        if t <= a:
            return self.pose_tampa(t) @ self.espera_plug
        if t >= b:
            return final
        u = _ease((t - a) / (b - a))
        m0 = self.pose_tampa(t) @ self.espera_plug
        p0 = (m0 @ np.append(self.c_plug, 1.0))[:3]
        p1 = (final @ np.append(self.c_plug, 1.0))[:3]
        pos = (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * (p0 + (0, 0, 22.0)) + \
            3 * (1 - u) * u ** 2 * (p1 + (-18.0, 0, 4.0)) + u ** 3 * p1
        return _t(pos) @ _ry(180.0 * (1 - u)) @ _t(-self.c_plug)

    def matriz(self, o, t) -> np.ndarray:
        m = _t(sum((self.tm.desloc(k, t) for k in o["tr"]), np.zeros(3)))
        if o["nome"] == "plugue-J103":
            return self.pose_plug(t)
        if "tampa" in (o["grupo"] if isinstance(o["grupo"], tuple) else (o["grupo"],)):
            m = self.pose_tampa(t) @ m
        return m

    def pontos(self, nomes, t, inclui_tela=False) -> np.ndarray:
        pts = []
        for o in self.objs:
            grupos = o["grupo"] if isinstance(o["grupo"], tuple) else (o["grupo"],)
            if o["nome"] in nomes or grupos[0] in nomes:
                mn, mx = o["bb"]
                q = np.array([(x, y, z, 1.0) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])])
                pts.append((q @ self.matriz(o, t).T)[:, :3])
        if inclui_tela:
            mn, mx = self.bb_tela
            q = np.array([(x, y, z, 1.0) for x in (mn[0], mx[0]) for y in (mn[1], mx[1]) for z in (mn[2], mx[2])])
            pts.append((q @ self.tela.matriz(*self.tm.tela(t)).T)[:, :3])
        return np.vstack(pts)

    def _alvo(self, i, sh):
        """What a shot frames: the bodies shown at the step's end (as they
        move through it), or a named close-up."""
        t0 = self.tm.inicio[i]
        t1 = t0 + STEPS[i]["dur"] * 0.97
        tempos = np.linspace(t0, t1, 5)
        alvo = sh.get("alvo")
        if alvo == "esquerda":           # the display stood over the board's left edge
            p = np.vstack([self.pontos(["placa"], t) for t in tempos])
            p = p[p[:, 0] < C.PLACA_X0 + 14.0]
            return np.vstack([p] + [self.pontos([], t, inclui_tela=True) for t in tempos])
        if alvo == "placa-alta":
            return np.vstack([self.pontos(["placa", "plugue-J103", "concha", "tampa"], t) for t in tempos])
        if alvo in ("faceta", "teclado"):
            nomes = ["modulo-", "cobertura-faceta"] if alvo == "faceta" else ["teclado", "quadro", "pino-"]
            p = np.vstack([self.pontos([o["nome"] for o in self.objs if o["nome"].startswith(tuple(nomes))], t)
                           for t in tempos])
            c = (p.min(0) + p.max(0)) / 2
            r = 20.0 if alvo == "faceta" else 17.0
            return np.vstack([p, c + r, c - r])
        if alvo == "emendas":
            p = np.vstack([self.pontos([o["nome"] for o in self.objs if o["nome"].startswith("emenda-")], t)
                           for t in tempos])
            c = (p.min(0) + p.max(0)) / 2
            return np.vstack([p, c + 18.0, c - 18.0])
        if alvo in ("j102", "tampao"):
            p = np.vstack([self.pontos(["plugue-J102" if alvo == "j102" else "tampao"], t) for t in tempos])
            c = (p.min(0) + p.max(0)) / 2
            r = 14.0 if alvo == "j102" else 24.0
            return np.vstack([p, c + r, c - r])
        if alvo in ("conectores", "dobra"):     # J401, J402 and their tails
            out = []
            for f in self.tela.fitas.values():
                x_m = f["s0"][0] - K.FITA_ENTRA
                z1 = 19.5 if alvo == "conectores" else C.DISPLAY_Z1 + 2.0
                dx, dy = (9.0, 7.0) if alvo == "conectores" else (12.0, 10.0)
                for x in (x_m - dx, x_m + dx - 4.0):
                    for y in (f["y"] - dy, f["y"] + dy):
                        for z in (C.PLACA_Z0, z1):
                            out.append((x, y, z))
            return np.array(out, float)
        g = self.tm.grupos(t1)
        nomes = [k for k, v in g.items() if v]
        if alvo == "concha":            # the shell and what is in it, not the lid aside
            nomes = [k for k in nomes if k not in GRUPOS_TAMPA]
        return np.vstack([self.pontos(nomes, t, inclui_tela=g["tela"]) for t in tempos])

    def _cameras(self):
        self.planos = []
        idx = [i for i, s in enumerate(STEPS) if s["shot"]]
        for n, i in enumerate(idx):
            sh = STEPS[i]["shot"]
            t0 = self.tm.inicio[i]
            pts = self._alvo(i, sh)
            if sh.get("gira"):
                c = (pts.min(0) + pts.max(0)) / 2
                D = max(_precisa(pts - c, *_base(_rz(sh["d"], a)), RW, RH) for a in range(0, 360, 15)) * 1.06
            else:
                c, D = enquadrar(pts, sh["d"])
            self.planos.append(dict(t0=t0, trans=sh.get("trans", 0.0), d=_base(sh["d"])[0], c=c, D=D,
                                    gira=sh.get("gira", False), dur=STEPS[i]["dur"]))

    def camera(self, t):
        k = max(n for n, s in enumerate(self.planos) if t >= s["t0"] - 1e-9)
        s = self.planos[k]
        d, c, D = s["d"], s["c"], s["D"]
        if s["gira"]:
            d = _rz(d, 360.0 * _ease((t - s["t0"] - s["trans"]) / (s["dur"] - s["trans"])))
        if k > 0 and s["trans"] > 0 and t < s["t0"] + s["trans"]:
            p = self.planos[k - 1]
            u = _ease((t - s["t0"]) / s["trans"])
            d = (1 - u) * p["d"] + u * d
            d /= np.linalg.norm(d)
            c = (1 - u) * p["c"] + u * c
            D = math.exp((1 - u) * math.log(p["D"]) + u * math.log(D))
        return c + D * d, c

    def desenhar(self, R: Render, t: float, tam=None) -> Image.Image:
        g = self.tm.grupos(t)
        mats = [self.matriz(o, t) for o in self.objs]
        vis = [visivel(o, g) for o in self.objs]
        R.limpar_dinamicos()
        if g["tela"]:
            desce, encaixe, theta = self.tm.tela(t)
            m = self.tela.matriz(desce, encaixe, theta)
            R.dinamico(self.tela.vidro, COR["vidro"], matriz=m)
            R.dinamico(self.tela.ativa, COR["ativa"], matriz=m)
            for ref in K.FITAS:
                tris, n_rig = self.tela.fita_tris(ref, desce, encaixe, theta)
                R.dinamico(tris[:n_rig], COR["reforco"])
                R.dinamico(tris[n_rig:], COR["fpc"])
        if g["celula"]:
            d_cel = self.tm.desloc("celula", t)
            d_plug = d_cel + self.tm.desloc("j102", t)
            for p, r, cor in self.cabos.bateria(d_cel, d_plug):
                R.dinamico(tubo(p, r), COR[cor])
        if self.tm.passo(t) == [s["nome"] for s in STEPS].index("fios"):
            # the wires laid in, from their slots
            t0, t1 = self.tm.janela_de("fios")
            u = min(1.0, max(0.0, (t - t0) / (0.85 * (t1 - t0))))
            m = self.pose_tampa(t)
            for nome, pts in self.fios.items():
                parte = _ate(pts, u)
                if len(parte) > 1:
                    q = (np.c_[parte, np.ones(len(parte))] @ m.T)[:, :3]
                    cor = next(o["cor"] for o in self.objs if o["nome"] == nome)
                    R.dinamico(tubo(q, K.FIO_D / 2), cor)
        if g["zhr4"]:
            for p, cor in self.chicote_solto(t):
                R.dinamico(tubo(p, K.FIO_D / 2), COR[K.COR_FIO[cor]])
        olho, foco = self.camera(t)
        return R.quadro(mats, vis, olho, foco, tam)

    def chicote_solto(self, t) -> list:
        """The two wires from the splices to J103's plug: a curve between
        the two while the lid is off or moving, the drawn route with its
        slack coiled in the corner once it is closed."""
        fim = self.tm.janela_de("tampa")[1]
        t0, t1 = self.tm.janela_de("j103")
        mt, mp = self.pose_tampa(t), self.pose_plug(t)
        out = []
        if t <= t0 + 0.08 * (t1 - t0):
            # on the lid, under its plate, to the plug lying there
            for pts, sinal in self.saida:
                a = pts[0]
                b = (self.espera_plug @ np.append(pts[-1], 1.0))[:3]
                curva = bezier(a, a + (0.0, 6.0, 0.4), b + (-6.0, 0.0, 0.0), b, n=30)
                curva[:, 2] = np.minimum(curva[:, 2], C.TAMPA_Z0 - K.FIO_D / 2 - 0.05)
                out.append(((np.c_[curva, np.ones(len(curva))] @ mt.T)[:, :3], sinal))
            return out
        v0 = self.tm.janela_de("tampa-vira")[0]
        mistura = _ease((t - v0) / (fim - v0)) if t > v0 else 0.0
        for j, (pts, sinal) in enumerate(self.saida):
            a = (mt @ np.append(pts[0], 1.0))[:3]
            b = (mp @ np.append(pts[-1], 1.0))[:3]
            db = mp[:3, :3] @ np.array([-1.0, 0.0, 0.0])
            # open: up out of the lid lying aside, over the shell's wall, into the plug
            aberto = _reamostrar(bezier(a, a + (0, 0, 14.0), b + 6.0 * db + (0, 0, 12.0), b, n=60), 80)
            if mistura <= 0.0:
                out.append((aberto, sinal))
                continue
            # closed: the drawn route down the wall and the slack coiled in the
            # corner; its splice end rides the lid while it comes down
            c, r, h = self.rolo
            v = np.linspace(0.0, 1.0, 60)
            rr = r - 0.9 * j
            helice = np.c_[c[0] + rr * np.cos(5 * math.pi * v), c[1] + rr * np.sin(5 * math.pi * v),
                           c[2] + 0.6 + (h - 1.2) * (1 - v)]
            fechado = _reamostrar(np.vstack([pts[:2], helice, pts[-1:]]), 80)
            peso = np.clip(1.0 - np.linspace(0.0, 1.0, 80) / 0.15, 0.0, 1.0)[:, None]
            fechado = fechado + peso * (a - pts[0])
            out.append(((1 - mistura) * aberto + mistura * fechado, sinal))
        return out

    def numero(self, i):
        return i + 1


TESTE = ["pecas", "modulos", "lente", "vira", "teclado", "quadro", "parafusos-quadro", "fios", "emendas",
         "zhr4", "anel", "concha", "eptfe", "j103", "j102", "espumas", "deita", "junta", "tampa-vira", "tampa",
         "parafusos-tampa", "tampao", "pronto"]


def renderizar(teste=False):
    f = Filme()
    print(f"{len(f.objs)} corpos, {len(STEPS)} passos, {f.tm.total:.1f} s, {int(round(f.tm.total * FPS))} quadros",
          flush=True)
    R = Render(f.objs)
    QUADROS.mkdir(parents=True, exist_ok=True)
    for q in QUADROS.glob("*.png"):
        q.unlink()
    nomes = [s["nome"] for s in STEPS]
    if teste:
        tempos = [f.tm.inicio[nomes.index(n)] + STEPS[nomes.index(n)]["dur"] * fr for n in TESTE for fr in (0.5, 0.97)]
    else:
        tempos = [i / FPS for i in range(int(round(f.tm.total * FPS)))]
    for n, t in enumerate(tempos):
        im = f.desenhar(R, t).resize((GW, GH), Image.LANCZOS)
        i = f.tm.passo(t)
        legenda(im, f.numero(i), STEPS[i]).save(QUADROS / (f"teste-{n:02d}.png" if teste else f"{n:04d}.png"))
        if n % 60 == 0:
            print(f"  quadro {n}/{len(tempos)} (t = {t:.1f} s)", flush=True)
    if not teste:
        # one picture at the end of each step, for the document
        for i, st in enumerate(STEPS):
            t = f.tm.inicio[i] + st["dur"] * 0.97
            im = f.desenhar(R, t).resize((PW, PH), Image.LANCZOS)
            legenda(im, f.numero(i), st).save(SAIDA / f"passo-{i + 1:02d}.png", optimize=True)
        print(f"  {len(STEPS)} quadros dos passos em {SAIDA.relative_to(RAIZ)}", flush=True)
    return len(tempos)


CORES_FIXAS = [COR["fpc"], COR["vermelho"], COR["amarelo"], COR["azul"], (200 / 255, 80 / 255, 30 / 255),
               COR["cobertura"], (0.10, 0.45, 0.20)]


def paleta():
    """One palette for the whole GIF: 210 colours from a sample of the frames
    and shading ramps of the small colours that must not vanish (the tails,
    the wires, the title)."""
    arqs = sorted(QUADROS.glob("[0-9][0-9][0-9][0-9].png"))
    amostra = [Image.open(a).convert("RGB").resize((GW // 2, GH // 2)) for a in arqs[:: max(1, len(arqs) // 40)]]
    w, h = amostra[0].size
    mos = Image.new("RGB", (w * 8, h * ((len(amostra) + 7) // 8)), (255, 255, 255))
    for i, im in enumerate(amostra):
        mos.paste(im, ((i % 8) * w, (i // 8) * h))
    base = mos.quantize(colors=210, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).getpalette()[:210 * 3]
    extra = []
    for c in CORES_FIXAS:
        for k in (0.35, 0.55, 0.75, 0.9, 1.0):
            extra += [min(255, int(round(255 * v * k))) for v in c]
        extra += [int(round(255 * v + (255 - 255 * v) * 0.45)) for v in c]
    pal = Image.new("P", (1, 1))
    pal.putpalette((base + extra + [0] * 768)[:768])
    return pal, arqs


def fazer_gif():
    pal, todos = paleta()
    arqs = [todos[min(len(todos) - 1, round(k * FPS / GIF_FPS))] for k in range(int(len(todos) * GIF_FPS / FPS))]

    def q(a):
        im = Image.open(a).convert("RGB").resize(GIF_TAM, Image.LANCZOS)
        return im.quantize(palette=pal, dither=Image.Dither.NONE)

    dur = [100] * len(arqs)                             # 10 frames a second (a GIF counts hundredths)
    dur = dur[:len(arqs)]
    dur[-1] = 2500                                       # hold the last frame
    q(arqs[0]).save(GIF, save_all=True, append_images=(q(a) for a in arqs[1:]), duration=dur, loop=0, disposal=1)
    print(f"GIF: {GIF.relative_to(RAIZ)} ({GIF.stat().st_size / 1e6:.1f} MB, {len(arqs)} quadros)")


def main() -> int:
    teste = "--teste" in sys.argv
    if "--so-gif" not in sys.argv:
        renderizar(teste)
    if not teste:
        fazer_gif()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
