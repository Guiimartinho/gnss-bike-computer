"""Vitrine: o aparelho montado, de frente, com as 44 telas da interface na
tela, uma depois da outra, como o emulador do Android mostra um celular no
PC. A caixa e a de caixa_cad.py, so as pecas que se veem de fora, nos
materiais de verdade (nylon MJF preto, teclado de TPU com as janelas
translucidas, as celulas solares sob a cobertura clara, a lente sobre a
JDI); as telas sao as de tools/ui/render_screens.py (docs/telas: a
interface do firmware, o LVGL, desenhada no PC com dados de exemplo), nas
cores de uma tela MIP refletiva. Entre uma tela e a seguinte afunda a tecla
que leva ate ela, pela tabela de teclas de docs/telas/README.md. Gera
docs/img/vitrine/vitrine.gif.

O aparelho nao foi montado: e um render da caixa do gerador.

Uso, num Python com CadQuery 2.x e VTK (o .venv-cad do dono):
  <venv-cad>/python -I hardware_gnssbike/caixa/vitrine.py [--teste] [--reusar]
  --teste: so alguns quadros em build/vitrine/ (luz, cores, enquadramento)
  --reusar: as malhas da ultima execucao (build/vitrine/malhas.npz), sem
            reconstruir a caixa
  --so-gif: so o GIF, dos quadros da ultima execucao (build/vitrine/quadros)
The parts are where caixa_cad.py builds them, in the printer's frame (x
across, y along the case from the USB-C end, z up: the face looks up), so
the camera looks down at the face.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import types

sys.modules.setdefault("fitz", types.ModuleType("fitz"))   # make_caixa wants it for the PDF only
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

RAIZ = HERE.parents[1]
TELAS = RAIZ / "docs" / "telas"
SAIDA = RAIZ / "docs" / "img" / "vitrine"
GIF = SAIDA / "vitrine.gif"
TRAB = RAIZ / "build" / "vitrine"
MALHAS = TRAB / "malhas.npz"
QUADROS = TRAB / "quadros"      # the film's frames, for --so-gif

W, H = 640, 1120                # the GIF
AREA_H = 990                    # the device's band, from the top; the caption below
SS = 2                          # the renders are SS times the GIF, then reduced
VIEW = 11.0                     # vertical view angle (degrees): a long lens
ATIVA = (35.28, 58.8)           # the JDI's active area (mm): 240 x 400 pixels of 0,147
FUNDO_TOPO, FUNDO_BASE = (238, 240, 243), (212, 216, 222)
TOQUE_MS, LONGO_MS = 260, 620   # how long a key stays down before the screen changes

# The parts seen from outside. The lens and the facet's cover are clear: the
# glass shows as a clear coat on what is under it (the display, the cells),
# which keeps the render opaque (no depth peeling under the ambient occlusion).
FORA = ("tampa", "concha", "janelas-teclado", "tampao", "junta-espuma")

# PBR materials: colour in sRGB, roughness, metal, clear coat (the glass over it)
MAT = {
    "tampa": dict(cor=(40, 41, 45), rough=0.66),                # nylon PA12 MJF, dyed black
    "concha": dict(cor=(40, 41, 45), rough=0.66),
    "junta-espuma": dict(cor=(30, 30, 32), rough=0.9),
    "teclado": dict(cor=(22, 22, 24), rough=0.5),                # TPU, black
    "capa": dict(cor=(22, 22, 24), rough=0.46),
    "janelas-teclado": dict(cor=(214, 214, 206), rough=0.32),    # TPU, translucent
    "tampao": dict(cor=(24, 24, 26), rough=0.55),
    "modulo": dict(cor=(255, 255, 255), rough=0.3, coat=1.0),    # the cells (a texture), under the cover
    "parafuso": dict(cor=(160, 162, 168), rough=0.32, metal=1.0),
    "vidro": dict(cor=(8, 9, 11), rough=0.2, coat=1.0),          # the JDI's glass round the pixels
    "ativa": dict(cor=(255, 255, 255), rough=0.55, coat=1.0),    # the pixels, under the lens
}

# The JDI is a reflective memory-in-pixel panel: in daylight its white is a
# light silver and its eight colours are muted. Each colour of the renders
# (one bit a channel) becomes what such a panel shows.
MIP = {
    (0, 0, 0): (34, 36, 41), (1, 1, 1): (208, 212, 205),
    (1, 0, 0): (186, 62, 56), (0, 1, 0): (66, 158, 84), (0, 0, 1): (50, 86, 168),
    (1, 1, 0): (208, 192, 76), (0, 1, 1): (82, 168, 186), (1, 0, 1): (172, 76, 152),
}

# The order of the 44 screens: a ride from the moment it starts, the menu
# and the route, the training, the settings, the system and the end. The key
# is the one that leads to the screen (docs/telas/README.md, Botoes): None
# when the screen comes by itself; a menu item is the centre that picks it.
ROTEIRO = [
    ("01_partida", "centro longo", "Toque longo no centro: liga e mostra a versão do firmware", 2.0),
    ("12_gnss", None, "Procurando satélites: o céu com cada um, colorido pela força do sinal", 2.2),
    ("02_crs1", None, "Pedalando, página 1: distância, potência, velocidade, subida, cadência, FC", 2.8),
    ("09_crs2", "dir", "Página 2: recordes batidos, zonas de FC e a próxima curva do Komoot", 2.3),
    ("10_crs3", "dir", "Página 3: a inclinação, a bússola com o rumo e a rugosidade da via", 2.3),
    ("31_volta", "dir", "Página 4: a volta em curso e os totais do passeio", 2.3),
    ("32_volta_pausada", None, "A bicicleta parou: o cronômetro pausa sozinho", 1.9),
    ("04_crs1_1seg_perto", "dir", "Um segmento do Strava chegando: o mini-mapa marca onde ele começa", 2.3),
    ("03_crs1_1seg", None, "No segmento: o mapa, o quanto já foi e a diferença para o parceiro virtual", 2.5),
    ("07_crs1_2seg_2perto", None, "Dois segmentos: um em curso, o outro chegando", 2.1),
    ("05_crs1_2seg", None, "Os dois ao mesmo tempo, cada um com o seu parceiro virtual", 2.3),
    ("06_crs1_2seg_1perto", None, "Um terminou e outro chega, enquanto o segundo segue", 2.1),
    ("08_crs1_2seg_perto", None, "Dois segmentos chegando, os dois no mesmo mapa", 2.1),
    ("11_notificacao", None, "Notificação por cima da página: segmento terminado, sensor, erro", 2.3),
    ("18_menu", "centro", "Centro: o menu, com os modos, os percursos, o treino e os ajustes", 2.3),
    ("14_prc_sem_percurso", "centro", "Modo PRC, navegação: sem percurso escolhido, a página espera um", 2.0),
    ("18c_sem_percursos", "centro", "Nenhum percurso guardado: o aviso aparece e o modo não muda", 2.1),
    ("18b_percursos", "centro", "Um percurso chegou pelo celular: a lista para escolher", 2.1),
    ("13_prc", "centro", "Navegando: o mapa do percurso, em verde o feito e em azul o que falta", 2.6),
    ("35_radar", None, "Radar traseiro: a faixa da direita marca cada carro pela distância", 2.5),
    ("30_perfil", "dir longo", "Toque longo na direita: o perfil do percurso inteiro", 2.3),
    ("33_subida", None, "Ao pé de uma subida: a categoria, o perfil pela inclinação e o que falta", 2.6),
    ("34_proxima_subida", None, "Entre as subidas: o perfil do trecho que vem pela frente", 2.1),
    ("36_queda", None, "Possível queda: conta os segundos e avisa por Bluetooth; uma tecla cancela", 2.3),
    ("39_treino_sem_arquivo", "centro", "Treino: sem nenhum arquivo .WKT, diz onde pôr um", 2.0),
    ("40_treinos", "centro", "Os treinos estruturados (.WKT) para escolher", 2.0),
    ("38_treino", "centro", "Treino em curso: o passo, quanto falta, o alvo e o valor agora", 2.5),
    ("15_fec_conectando", "centro", "Rolo de treino (FE-C ou FTMS): esperando o primeiro dado", 1.8),
    ("16_fec", None, "No rolo: tempo, cadência, FC, zonas de potência e o vetor do pedal", 2.5),
    ("17_dbg", "centro", "Modo DBG: GNSS, bateria e sensores, para depurar", 2.2),
    ("19_ajustes", "centro", "Ajustes: sensores, FTP, peso, bússola, tela, GNSS, energia", 2.2),
    ("20_sensores", "centro", "Sensores BLE e ANT+: o estado, o rádio e o último dado de cada um", 2.3),
    ("21_parear", "centro", "Parear: procura os sensores por perto, com o sinal de cada um", 2.1),
    ("22_valor", "centro", "Editar valor: FTP ou peso, com −1, +1 e gravar nas três teclas", 2.1),
    ("23_tela_luz", "centro", "Tela, luz e som: luz automática, cores ou preto e branco, o buzzer", 2.1),
    ("41_alertas", "centro", "Alertas: FC, potência, velocidade e cadência, cada uma alta e baixa", 2.1),
    ("42_lembretes", "centro", "Lembretes: distância, tempo, beber e comer", 2.0),
    ("37_alarme", None, "Com o alarme armado nos ajustes, a bicicleta se moveu", 2.0),
    ("24_formatar", "centro", "Formatar o armazenamento, só com a confirmação", 1.9),
    ("26_usb", None, "Cabo USB: o armazenamento aparece no computador como um disco", 2.2),
    ("28_atualizacao", None, "Firmware novo por Bluetooth: a porcentagem recebida", 2.1),
    ("29_atualizacao_pronta", None, "Atualização recebida: reinicie para aplicar", 1.9),
    ("25_energia", "centro", "Energia: carga, tensão, corrente e o que o painel solar dá", 2.4),
    ("27_desligando", "centro longo", "Toque longo no centro: salva a atividade e desliga", 2.6),
]
TECLA_TXT = {"esq": "tecla esquerda", "centro": "tecla do centro", "dir": "tecla direita",
             "centro longo": "toque longo no centro", "dir longo": "toque longo na direita"}

TESTE = [("02_crs1", None), ("02_crs1", "dir"), ("13_prc", None), ("18_menu", None)]


def lin(c):
    """An sRGB colour (0..255) in the linear light PBR works in."""
    return tuple(((v / 255.0 + 0.055) / 1.055) ** 2.4 if v > 10 else v / 255.0 / 12.92 for v in c)


# ------------------------------------------------------------------ the meshes

def triangulos(shape, tol=0.015, ang=0.08):
    import vtk  # noqa: PLC0415
    from vtk.util.numpy_support import vtk_to_numpy  # noqa: PLC0415
    tf = vtk.vtkTriangleFilter()
    tf.SetInputData(shape.toVtkPolyData(tol, ang))
    tf.PassLinesOff()
    tf.PassVertsOff()
    tf.Update()
    o = tf.GetOutput()
    p = vtk_to_numpy(o.GetPoints().GetData()).astype(np.float64)
    t = vtk_to_numpy(o.GetPolys().GetConnectivityArray()).reshape(-1, 3).astype(np.int64)
    return p, t


def construir_malhas() -> tuple[dict, dict]:
    """The outside of the case in triangles, the keypad's three caps apart
    (each one tilts on its own), and what the scene needs to know of it."""
    import animacao as A  # noqa: PLC0415
    import caixa_cad as K  # noqa: PLC0415
    C = K.C
    cx = C.Caixa(C.ler_placa())
    objs, comp = A.cena(cx)
    malhas = {}
    for o in objs:
        n = o["nome"]
        if (n in FORA or n.startswith(("modulo-", "parafuso-tampa"))) and hasattr(o["shape"], "toVtkPolyData"):
            malhas[n] = triangulos(o["shape"])      # a module's wires are tubes, inside: left out
    tec = next(o for o in objs if o["nome"] == "teclado")["shape"]
    a, b = C.TECLA_CAPA
    caixas = []
    for i, (x, y) in enumerate(cx.capas):
        caixa = K.caixote(x - a / 2 - 0.12, y - b / 2 - 0.12, C.T_C - 0.3,
                          x + a / 2 + 0.12, y + b / 2 + 0.12, C.T_C + C.TECLA_SALIENCIA + 0.2)
        malhas[f"capa-{i}"] = triangulos(tec.intersect(caixa))
        caixas.append(caixa)
    malhas["teclado"] = triangulos(tec.cut(*caixas))
    malhas["vidro"] = triangulos(comp["display"])
    # cx gives the plan (y down); the solids are in the printer's frame
    jx0, jy0, jx1, jy1 = cx.janela
    meta = dict(janela=[jx0, C.H_C - jy1, jx1, C.H_C - jy0], capas=[[x, C.H_C - y] for x, y in cx.capas],
                T_C=C.T_C, DISPLAY_Z1=C.DISPLAY_Z1, TECLA_CAPA=list(C.TECLA_CAPA))
    TRAB.mkdir(parents=True, exist_ok=True)
    dados = {f"{k}|p": v[0] for k, v in malhas.items()}
    dados.update({f"{k}|t": v[1] for k, v in malhas.items()})
    np.savez_compressed(MALHAS, meta=json.dumps(meta), **dados)
    return malhas, meta


def ler_malhas() -> tuple[dict, dict]:
    z = np.load(MALHAS)
    meta = json.loads(str(z["meta"]))
    nomes = sorted({k.split("|")[0] for k in z.files if "|" in k})
    return {n: (z[f"{n}|p"], z[f"{n}|t"]) for n in nomes}, meta


# ------------------------------------------------------------------ the screens

def tela_mip(nome: str) -> np.ndarray:
    """A screen as the JDI shows it in daylight: the MIP colours, each pixel
    4 x 4 texels, so the texture stays sharp. The thin gap between the
    panel's pixels is left out: at 0,147 mm a pixel it is finer than the
    GIF's pixel and only came out as noise, which the GIF pays for."""
    a = np.asarray(Image.open(TELAS / f"{nome}_cor.png").convert("RGB"))
    bits = (a > 127).astype(np.int64)
    lut = np.zeros((8, 3), np.float32)
    for (r, g, b), c in MIP.items():
        lut[r * 4 + g * 2 + b] = c
    out = lut[bits[..., 0] * 4 + bits[..., 1] * 2 + bits[..., 2]]
    big = np.repeat(np.repeat(out, 4, axis=0), 4, axis=1)
    return big.clip(0, 255).astype(np.uint8)


def celulas_solares(w=920, h=320) -> np.ndarray:
    """A KXOB25-05X3F from the front, 23 x 8 mm: three monocrystalline cells
    in series along it, the gaps between them, the module's rim, the thin
    fingers across each cell and the busbar along it."""
    mm = w / 23.0
    img = np.empty((h, w, 3), np.float32)
    img[:] = (19, 25, 44)
    yy = np.arange(h)[:, None]
    img *= (0.94 + 0.06 * (yy / h))[..., None]                 # the cells' sheen, a little
    xs = np.arange(w)
    dedos = (np.abs(((xs / mm) % 0.6) - 0.3) < 0.025)          # every 0,6 mm, 0,05 wide
    img[:, dedos] = img[:, dedos] * 0.75 + np.array((80, 86, 100), np.float32) * 0.25
    yb = h // 2
    img[yb - int(0.07 * mm):yb + int(0.07 * mm) + 1] = (66, 72, 86)
    borda = int(0.5 * mm)
    larg = (w - 2 * borda) / 3
    for i in (1, 2):
        x = int(borda + i * larg)
        img[:, x - int(0.2 * mm):x + int(0.2 * mm)] = (40, 42, 48)
    img[:borda] = (36, 37, 41)
    img[-borda:] = (36, 37, 41)
    img[:, :borda] = (36, 37, 41)
    img[:, -borda:] = (36, 37, 41)
    return img.clip(0, 255).astype(np.uint8)


# ------------------------------------------------------------------ the studio

def ambiente(vtk, w=2048, h=1024):
    """A photo studio round the device, in linear light. In VTK's reading of
    an equirectangular map, with the environment's up the picture's up and
    its right the picture's right, longitude +90 looks back at the camera,
    180 to the picture's left, 0 to its right, and latitude + is up
    (measured: a bright patch at each of them, one at a time). A large
    softbox above and to the left, a strip on each side (the left one
    brighter), a dark floor, and in front, behind the camera, a dim board
    brighter at its top: the lens shows it as a soft sheen, stronger at the
    screen's upper left."""
    from vtk.util.numpy_support import numpy_to_vtk  # noqa: PLC0415
    lat = np.degrees(((np.arange(h) + 0.5) / h - 0.5) * math.pi)       # row 0 at the bottom
    lon = np.degrees(((np.arange(w) + 0.5) / w - 0.5) * 2 * math.pi)
    LON, LAT = np.meshgrid(lon, lat)

    def dl(c):
        return (LON - c + 180.0) % 360.0 - 180.0

    def degrau(x, a, b):
        t = np.clip((x - a) / (b - a), 0.0, 1.0)
        return t * t * (3 - 2 * t)

    def caixa(c, meia, lat0, lat1, k, borda=6.0):
        d = np.abs(dl(c))
        return k * degrau(meia - d, 0, borda) * degrau(LAT - lat0, 0, borda) * degrau(lat1 - LAT, 0, borda)

    L = 0.08 + 0.08 * np.clip(LAT / 90.0, 0, 1)
    L = np.where(LAT < -20, 0.03, L)
    L = L + caixa(125, 32, 22, 72, 5.0, 10.0)      # the softbox, above and to the left
    L = L + caixa(178, 22, -12, 42, 2.4)           # the strip on the left
    L = L + caixa(2, 22, -12, 42, 1.0)             # on the right, dimmer
    frente = degrau(LAT, -4.0, 9.0) * (0.55 + 0.45 * degrau(dl(90), -7.0, 7.0))
    L = L + caixa(90, 24, -16, 26, 1.4, 8.0) * (0.12 + 0.88 * frente)
    rgb = np.stack([L, L * 1.0, L * 1.03], axis=-1).astype(np.float32)
    img = vtk.vtkImageData()
    img.SetDimensions(w, h, 1)
    arr = numpy_to_vtk(np.ascontiguousarray(rgb.reshape(-1, 3)), deep=1, array_type=vtk.VTK_FLOAT)
    arr.SetNumberOfComponents(3)
    img.GetPointData().SetScalars(arr)
    t = vtk.vtkTexture()
    t.SetInputData(img)
    t.InterpolateOn()
    t.MipmapOn()
    t.SetColorModeToDirectScalars()
    return t


def textura(vtk, rgb: np.ndarray):
    from vtk.util.numpy_support import numpy_to_vtk  # noqa: PLC0415
    h, w, _ = rgb.shape
    img = vtk.vtkImageData()
    img.SetDimensions(w, h, 1)
    arr = numpy_to_vtk(np.ascontiguousarray(rgb[::-1].reshape(-1, 3)), deep=1, array_type=vtk.VTK_UNSIGNED_CHAR)
    arr.SetNumberOfComponents(3)
    img.GetPointData().SetScalars(arr)
    t = vtk.vtkTexture()
    t.SetInputData(img)
    t.InterpolateOn()
    t.MipmapOn()
    t.SetColorModeToDirectScalars()
    t.UseSRGBColorSpaceOn()
    return t


def montar(vtk, w: int, h: int, s: float = 1.0):
    """The studio off screen, w x h: the environment (its up the picture's
    up, s = -1 when that is -y), the key and fill lights, ambient occlusion
    and a filmic tone curve."""
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetMultiSamples(0)
    win.SetSize(w, h)
    ren = vtk.vtkRenderer()
    ren.SetBackground(0, 0, 0)
    ren.AutomaticLightCreationOff()
    ren.UseImageBasedLightingOn()
    ren.SetEnvironmentTexture(ambiente(vtk), False)
    ren.SetEnvironmentUp(0, s, 0)
    ren.SetEnvironmentRight(s, 0, 0)
    for pos, k in (((-0.75, 1.0, 1.25), 1.6), ((1.0, 0.2, 0.9), 0.35)):
        lt = vtk.vtkLight()
        lt.SetLightTypeToCameraLight()
        lt.SetPosition(*pos)
        lt.SetFocalPoint(0, 0, 0)
        lt.SetIntensity(k)
        ren.AddLight(lt)
    passos = vtk.vtkRenderStepsPass()
    ao = vtk.vtkSSAOPass()
    ao.SetDelegatePass(passos)
    ao.SetRadius(1.4)
    ao.SetBias(0.02)
    ao.SetKernelSize(96)
    ao.BlurOn()
    tm = vtk.vtkToneMappingPass()
    tm.SetToneMappingType(vtk.vtkToneMappingPass.GenericFilmic)
    tm.SetGenericFilmicDefaultPresets()
    tm.SetExposure(1.15)
    tm.SetDelegatePass(ao)
    ren.SetPass(tm)
    ren.UseFXAAOn()
    win.AddRenderer(ren)
    return win, ren


def ler(vtk, win) -> np.ndarray:
    """What the window drew, top row first, RGB as floats 0..255."""
    from vtk.util.numpy_support import vtk_to_numpy  # noqa: PLC0415
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(win)
    w2i.Update()
    img = w2i.GetOutput()
    w, h, _ = img.GetDimensions()
    return vtk_to_numpy(img.GetPointData().GetScalars()).reshape(h, w, -1)[::-1, :, :3].astype(np.float32)


class Estudio:
    """The device on the studio's VTK scene, the camera on its face."""

    def __init__(self, malhas: dict, meta: dict):
        import vtk  # noqa: PLC0415
        self.vtk = vtk
        jx0, jy0, jx1, jy1 = meta["janela"]
        self.ax, self.ay = (jx0 + jx1) / 2, (jy0 + jy1) / 2
        self.capas = meta["capas"]
        ym = sum(c[1] for c in self.capas) / len(self.capas)
        self.s = 1.0 if self.ay > ym else -1.0           # the display is the picture's top
        self.meta = meta
        self.win, self.ren = montar(vtk, W * SS, AREA_H * SS, self.s)
        self.capa_atores = {}
        self.atores = []
        pts = []
        solar = textura(vtk, celulas_solares())
        for nome, (p, t) in malhas.items():
            base = nome.split("-")[0] if nome.startswith(("modulo-", "parafuso-", "capa-")) else nome
            uv = self._uv(p) if base == "modulo" else None
            a = self._ator(p, t, MAT[base], uv)
            if uv is not None:
                a.GetProperty().SetBaseColorTexture(solar)
            self.ren.AddActor(a)
            self.atores.append((a, nome == "vidro"))
            if nome.startswith("capa-"):
                self.capa_atores[int(nome.split("-")[1])] = a
            if nome in ("tampa", "concha"):
                pts.append(p)
        self.tela = self._plano_tela()
        self.ren.AddActor(self.tela)
        self.atores.append((self.tela, True))
        p = np.concatenate(pts)
        x0, y0, z0 = p.min(0)
        x1, y1, z1 = p.max(0)
        alto = (y1 - y0) / 0.90                           # the device fills 90 % of the band
        d = alto / (2 * math.tan(math.radians(VIEW / 2)))
        cam = self.ren.GetActiveCamera()
        cam.SetViewAngle(VIEW)
        cam.SetPosition((x0 + x1) / 2, (y0 + y1) / 2, z1 + d)
        cam.SetFocalPoint((x0 + x1) / 2, (y0 + y1) / 2, z1)
        cam.SetViewUp(0, self.s, 0)
        self.ren.ResetCameraClippingRange()
        # the keys, left to right in the picture
        ordem = sorted(range(len(self.capas)), key=lambda i: self.s * self.capas[i][0])
        self.tecla_idx = {"esq": ordem[0], "centro": ordem[len(ordem) // 2], "dir": ordem[-1]}

    @staticmethod
    def _uv(p: np.ndarray) -> np.ndarray:
        """Texture coordinates over a module's face: u along its length."""
        lo, hi = p.min(0), p.max(0)
        e = np.maximum(hi - lo, 1e-9)
        a, b = (0, 1) if e[0] >= e[1] else (1, 0)
        return np.stack([(p[:, a] - lo[a]) / e[a], (p[:, b] - lo[b]) / e[b]], axis=1)

    def _poly(self, p, t, uv=None):
        vtk = self.vtk
        from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray  # noqa: PLC0415
        vp = vtk.vtkPoints()
        vp.SetData(numpy_to_vtk(np.ascontiguousarray(p, dtype=np.float64), deep=1))
        ids = np.empty((len(t), 4), dtype=np.int64)
        ids[:, 0] = 3
        ids[:, 1:] = t
        cel = vtk.vtkCellArray()
        cel.ImportLegacyFormat(numpy_to_vtkIdTypeArray(ids.reshape(-1), deep=1))
        pd = vtk.vtkPolyData()
        pd.SetPoints(vp)
        pd.SetPolys(cel)
        if uv is not None:
            tc = numpy_to_vtk(np.ascontiguousarray(uv, dtype=np.float32), deep=1)
            tc.SetName("uv")
            pd.GetPointData().SetTCoords(tc)
        return pd

    def _material(self, prop, mat):
        prop.SetInterpolationToPBR()
        prop.SetColor(*lin(mat["cor"]))
        prop.SetMetallic(mat.get("metal", 0.0))
        prop.SetRoughness(mat["rough"])
        if mat.get("coat"):
            prop.SetCoatStrength(mat["coat"])
            prop.SetCoatRoughness(0.04)
            prop.SetCoatIOR(1.5)

    def _ator(self, p, t, mat, uv=None):
        vtk = self.vtk
        nr = vtk.vtkPolyDataNormals()
        nr.SetInputData(self._poly(p, t, uv))
        nr.SetFeatureAngle(35)
        nr.SplittingOn()
        nr.Update()
        m = vtk.vtkPolyDataMapper()
        m.SetInputConnection(nr.GetOutputPort())
        m.ScalarVisibilityOff()
        a = vtk.vtkActor()
        a.SetMapper(m)
        self._material(a.GetProperty(), mat)
        return a

    def _plano_tela(self):
        """The active area, 0,03 over the glass, its picture upright: row 0
        at the end away from the keys, left at the picture's left."""
        vtk, s = self.vtk, self.s
        hw, hh = ATIVA[0] / 2, ATIVA[1] / 2
        z = self.meta["DISPLAY_Z1"] + 0.03
        ps = vtk.vtkPlaneSource()
        ps.SetOrigin(self.ax - s * hw, self.ay - s * hh, z)
        ps.SetPoint1(self.ax + s * hw, self.ay - s * hh, z)
        ps.SetPoint2(self.ax - s * hw, self.ay + s * hh, z)
        ps.Update()
        m = vtk.vtkPolyDataMapper()
        m.SetInputConnection(ps.GetOutputPort())
        a = vtk.vtkActor()
        a.SetMapper(m)
        self._material(a.GetProperty(), MAT["ativa"])
        return a

    def _matriz_capa(self, i: int, longo: bool) -> np.ndarray:
        """A cap pressed: it tilts on the web on the display's side and sinks
        about 0,6 at its far edge, the switch's travel and the air over it."""
        x, y = self.capas[i]
        b = self.meta["TECLA_CAPA"][1]
        yh, zh = y + self.s * (b / 2 + 1.0), self.meta["T_C"]
        phi = math.radians(5.0 if not longo else 5.5) * self.s
        c, sn = math.cos(phi), math.sin(phi)
        r = np.array([[1, 0, 0, 0], [0, c, -sn, 0], [0, sn, c, 0], [0, 0, 0, 1]], float)
        t0, t1 = np.eye(4), np.eye(4)
        t0[1, 3], t0[2, 3] = -yh, -zh
        t1[1, 3], t1[2, 3] = yh, zh - 0.2
        return t1 @ r @ t0

    def mascara_vidro(self) -> np.ndarray:
        """Where the lens is seen, 0 to 1 at the render's size: the same
        scene in a second window, unlit, the JDI's glass and its pixels
        white and every other body black, so the lid hides what it covers."""
        vtk = self.vtk
        win = vtk.vtkRenderWindow()
        win.SetOffScreenRendering(1)
        win.SetMultiSamples(8)
        win.SetSize(W * SS, AREA_H * SS)
        ren = vtk.vtkRenderer()
        ren.SetBackground(0, 0, 0)
        win.AddRenderer(ren)
        ren.SetActiveCamera(self.ren.GetActiveCamera())
        for a, vidro in self.atores:
            m = vtk.vtkPolyDataMapper()
            m.SetInputData(a.GetMapper().GetInput())
            m.ScalarVisibilityOff()
            b = vtk.vtkActor()
            b.SetMapper(m)
            b.GetProperty().LightingOff()
            b.GetProperty().SetColor(*((1.0, 1.0, 1.0) if vidro else (0.0, 0.0, 0.0)))
            ren.AddActor(b)
        win.Render()
        out = ler(vtk, win)[..., 0]
        win.Finalize()
        return out / 255.0

    def quadro(self, tex, tecla: str | None, fundo=(0, 0, 0)) -> np.ndarray:
        vtk = self.vtk
        prop = self.tela.GetProperty()
        prop.SetBaseColorTexture(tex)
        nome = tecla.split()[0] if tecla else None
        alvo = self.tecla_idx.get(nome) if nome else None
        for i, a in self.capa_atores.items():
            m = self._matriz_capa(i, "longo" in (tecla or "")) if i == alvo else np.eye(4)
            vm = vtk.vtkMatrix4x4()
            vm.DeepCopy(m.flatten().tolist())
            a.SetUserMatrix(vm)
        self.ren.SetBackground(*fundo)
        self.win.Render()
        return ler(vtk, self.win)


# ------------------------------------------------------------------ the picture

def _fonte(sz, negrito=False):
    for f in (("segoeuib.ttf" if negrito else "segoeui.ttf"), ("arialbd.ttf" if negrito else "arial.ttf"),
              "DejaVuSans.ttf"):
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


class Fundo:
    """The backdrop and the device's shadow on it, at the render's size, the
    device's coverage (alpha) from one render on black and one on white, and
    the lens's sheen. The sheen is what a softbox behind the camera leaves on
    the glass, a veil strongest at the window's upper left and faint over
    the rest: drawn on the picture, over the glass's mask, because the
    straight-on camera sees almost one direction of the studio in it."""

    def __init__(self, preto: np.ndarray, branco: np.ndarray, vidro: np.ndarray):
        hh, ww, _ = preto.shape
        ref = float(branco[2:12, 2:12].mean())             # the backdrop white after the tone curve
        self.alfa = np.clip(1.0 - (branco - preto).mean(axis=-1) / max(ref, 1.0), 0.0, 1.0)
        g = np.linspace(0.0, 1.0, hh)[:, None, None]
        fundo = np.array(FUNDO_TOPO, np.float32) * (1 - g) + np.array(FUNDO_BASE, np.float32) * g
        fundo = np.broadcast_to(fundo, (hh, ww, 3)).copy()
        sombra = Image.fromarray((self.alfa * 255).astype(np.uint8))
        desloc = Image.new("L", sombra.size, 0)
        desloc.paste(sombra, (0, int(16 * SS)))
        sombra = np.asarray(desloc.filter(ImageFilter.GaussianBlur(20 * SS)), np.float32) / 255.0
        self.fundo = fundo * (1.0 - 0.34 * sombra[..., None])
        ys, xs = np.nonzero(vidro > 0.5)
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
        t = ((xx - x0) / max(x1 - x0, 1) + 1.4 * (yy - y0) / max(y1 - y0, 1)) / 2.4
        t = np.clip((t - 0.04) / 0.5, 0.0, 1.0)
        veu = 0.035 + 0.075 * (1.0 - t * t * (3 - 2 * t))
        self.brilho = (vidro * veu)[..., None]

    def compor(self, preto: np.ndarray) -> Image.Image:
        """The render on black is the device already weighted by its coverage."""
        out = 255.0 - (255.0 - preto) * (1.0 - self.brilho)
        out = out + (1.0 - self.alfa[..., None]) * self.fundo
        im = Image.fromarray(out.clip(0, 255).astype(np.uint8))
        return im.resize((W, AREA_H), Image.LANCZOS)


def legenda(aparelho: Image.Image, n: int, total: int, txt: str, tecla: str | None) -> Image.Image:
    im = Image.new("RGB", (W, H), FUNDO_BASE)
    im.paste(aparelho, (0, 0))
    d = ImageDraw.Draw(im)
    f_t, f_n, f_k, f_c = _fonte(16, True), _fonte(17, True), _fonte(15, True), _fonte(22)
    d.text((18, 14), "GNSS Bike Computer", fill=(70, 74, 82), font=f_t)
    y = AREA_H + 6
    d.text((20, y), f"{n:02d}/{total}", fill=(104, 110, 120), font=f_n)
    if tecla:
        rot = TECLA_TXT[tecla]
        x0 = 82
        tw = d.textlength(rot, font=f_k)
        d.rounded_rectangle((x0, y, x0 + tw + 22, y + 22), radius=11, fill=(48, 52, 60))
        d.text((x0 + 11, y + 2), rot, fill=(238, 240, 243), font=f_k)
    for i, ln in enumerate(_quebrar(d, txt, f_c, W - 40)[:3]):
        d.text((20, y + 32 + 29 * i), ln, fill=(26, 28, 34), font=f_c)
    return im


# ------------------------------------------------------------------ the GIF

def _mosaico(ims: list[Image.Image], cols: int = 8) -> Image.Image:
    w, h = ims[0].size
    mos = Image.new("RGB", (w * cols, h * ((len(ims) + cols - 1) // cols)), FUNDO_BASE)
    for i, im in enumerate(ims):
        mos.paste(im, ((i % cols) * w, (i // cols) * h))
    return mos


def paleta(quadros: list[Image.Image], caixa_tela) -> Image.Image:
    """255 colours; index 255 stays free, for "this pixel did not change".
    104 of them from every screen at full size, so the small coloured text
    (the green of the solar power, the red of a lost sensor) keeps its own
    colour; the other 151 from the whole film, reduced."""
    telas = _mosaico([q.crop(caixa_tela) for q in quadros]) if caixa_tela else None
    todo = _mosaico([q.resize((W // 2, H // 2), Image.BILINEAR) for q in quadros[:: max(1, len(quadros) // 48)]])
    n_tela = 104 if telas else 0
    cores = []
    if telas:
        cores += telas.quantize(colors=n_tela, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).getpalette()[
            : n_tela * 3]
    n_resto = 255 - len(cores) // 3
    cores += todo.quantize(colors=n_resto, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).getpalette()[
        : n_resto * 3]
    cores += [0, 0, 0] * (255 - len(cores) // 3)
    pal = Image.new("P", (1, 1))
    pal.putpalette(cores, rawmode="RGB")
    return pal


def caixa_diferenca(a: Image.Image, b: Image.Image, folga=6):
    d = np.abs(np.asarray(a, np.int16) - np.asarray(b, np.int16)).max(axis=-1) > 2
    ys, xs = np.nonzero(d)
    if len(xs) == 0:
        return None
    return (max(0, xs.min() - folga), max(0, ys.min() - folga), min(W, xs.max() + folga + 1),
            min(H, ys.max() + folga + 1))


def fazer_gif(quadros: list[tuple[Image.Image, int]], caixa_tela, caixa_teclas):
    """One palette for the whole film. The first frame whole and dithered;
    after it, each frame holds only the regions that changed from the one
    before (the screen not dithered: flat colours; the keys dithered: a
    render; the caption) and index 255, transparent, everywhere else, so
    the case between the screen and the caption costs nothing. Checked
    after writing: every frame read back equals what was meant."""
    imgs = [q for q, _ in quadros]
    pal = paleta(imgs, caixa_tela)
    pal_lista = pal.getpalette()[: 255 * 3] + [255, 0, 255]
    atual = np.asarray(imgs[0].quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG)).copy()
    esperado = [atual.copy()]
    saida = [atual.copy()]
    regioes = [(r, d) for r, d in ((caixa_tela, Image.Dither.NONE), (caixa_teclas, Image.Dither.FLOYDSTEINBERG),
                                   ((0, AREA_H, W, H), Image.Dither.NONE)) if r]
    for ant, im in zip(imgs, imgs[1:]):
        f = np.full_like(atual, 255)
        for r, dith in regioes:
            if np.abs(np.asarray(ant.crop(r), np.int16) - np.asarray(im.crop(r), np.int16)).max() > 0:
                x0, y0, x1, y1 = r
                q = np.asarray(im.crop(r).quantize(palette=pal, dither=dith))
                f[y0:y1, x0:x1] = q
                atual[y0:y1, x0:x1] = q
        saida.append(f)
        esperado.append(atual.copy())

    def p_img(a):
        i = Image.fromarray(a, "P")
        i.putpalette(pal_lista)
        return i
    frames = [p_img(a) for a in saida]
    SAIDA.mkdir(parents=True, exist_ok=True)
    frames[0].save(GIF, save_all=True, append_images=frames[1:], duration=[d for _, d in quadros], loop=0,
                   disposal=1, transparency=255, optimize=False)
    lido = Image.open(GIF)
    rgb = np.array(pal_lista, np.uint8).reshape(-1, 3)
    for i, e in enumerate(esperado):
        lido.seek(i)
        if not np.array_equal(np.asarray(lido.convert("RGB")), rgb[e]):
            raise SystemExit(f"GIF: o quadro {i} lido de volta difere do esperado")
    print(f"GIF: {GIF.relative_to(RAIZ)} ({GIF.stat().st_size / 1e6:.1f} MB, {len(frames)} quadros, "
          f"{sum(d for _, d in quadros) / 1000:.0f} s, conferido quadro a quadro)")


# ------------------------------------------------------------------ main

def main() -> int:
    teste = "--teste" in sys.argv
    if "--so-gif" in sys.argv:
        info = json.loads((QUADROS / "quadros.json").read_text(encoding="utf-8"))
        quadros = [(Image.open(QUADROS / f"{i:03d}.png").convert("RGB"), d) for i, d in enumerate(info["duracoes"])]
        fazer_gif(quadros, info["tela"] and tuple(info["tela"]), info["teclas"] and tuple(info["teclas"]))
        return 0
    if "--reusar" in sys.argv and MALHAS.exists():
        malhas, meta = ler_malhas()
    else:
        print("construindo a caixa...", flush=True)
        malhas, meta = construir_malhas()
    print(f"{len(malhas)} pecas", flush=True)
    est = Estudio(malhas, meta)
    texturas = {}

    def tex(nome):
        """A screen's texture; only the last three stay on the GPU."""
        if nome not in texturas:
            if len(texturas) >= 3:
                texturas.pop(next(iter(texturas))).ReleaseGraphicsResources(est.win)
            texturas[nome] = textura(est.vtk, tela_mip(nome))
        return texturas[nome]

    branco = est.quadro(tex("02_crs1"), None, fundo=(1, 1, 1))
    preto = est.quadro(tex("02_crs1"), None)
    fundo = Fundo(preto, branco, est.mascara_vidro())
    TRAB.mkdir(parents=True, exist_ok=True)
    if teste:
        for i, (nome, tecla) in enumerate(TESTE):
            ap = fundo.compor(est.quadro(tex(nome), tecla))
            legenda(ap, i + 1, len(ROTEIRO), "Teste de luz e de cor", tecla).save(TRAB / f"teste-{i}.png")
        print(f"{len(TESTE)} quadros de teste em {TRAB.relative_to(RAIZ)}")
        return 0
    cache = {}

    def aparelho(nome, tecla):
        if (nome, tecla) not in cache:
            cache[(nome, tecla)] = fundo.compor(est.quadro(tex(nome), tecla))
        return cache[(nome, tecla)]

    quadros = []
    anterior = None
    total = len(ROTEIRO)
    for n, (nome, tecla, txt, seg) in enumerate(ROTEIRO, start=1):
        if tecla and anterior:
            p_nome, p_txt, p_n = anterior
            quadros.append((legenda(aparelho(p_nome, tecla), p_n, total, p_txt, None),
                            LONGO_MS if "longo" in tecla else TOQUE_MS))
        quadros.append((legenda(aparelho(nome, None), n, total, txt, tecla), int(seg * 1000)))
        anterior = (nome, txt, n)
        print(f"  {n:2d}/{total} {nome}", flush=True)
    # the screen's and the keys' rectangles, from two screens and a key down
    caixa_tela = caixa_diferenca(aparelho("02_crs1", None), aparelho("18_menu", None))
    teclas = [caixa_diferenca(aparelho("02_crs1", None), aparelho("02_crs1", k)) for k in ("esq", "centro", "dir")]
    teclas = [t for t in teclas if t]
    caixa_teclas = (min(t[0] for t in teclas), min(t[1] for t in teclas), max(t[2] for t in teclas),
                    max(t[3] for t in teclas)) if teclas else None
    QUADROS.mkdir(parents=True, exist_ok=True)
    for i, (im, _) in enumerate(quadros):
        im.save(QUADROS / f"{i:03d}.png")
    def inteiros(r):
        return [int(v) for v in r] if r else None
    (QUADROS / "quadros.json").write_text(json.dumps(dict(duracoes=[d for _, d in quadros], tela=inteiros(caixa_tela),
                                                          teclas=inteiros(caixa_teclas))), encoding="utf-8")
    fazer_gif(quadros, caixa_tela, caixa_teclas)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
