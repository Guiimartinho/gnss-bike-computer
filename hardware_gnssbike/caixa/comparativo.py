"""Comparativo em escala: o GNSS Bike Computer de frente, ao lado dos
ciclocomputadores comerciais de hoje, todos na mesma escala, no mesmo
estudio da vitrine (vitrine.py). O nosso e a caixa do gerador, com a tela
mostrando a pagina 1 do CRS; os comerciais sao volumes simplificados nas
medidas publicadas pelos fabricantes: o corpo com os cantos arredondados, o
vidro e a area da tela pela diagonal e pela resolucao, centrada e perto do
topo, sem botoes nem marcas (as fotos dos fabricantes nao podem entrar num
repositorio publico). Gera docs/img/vitrine/comparativo.png.

Os dados de cada aparelho, com a fonte, estao em APARELHOS: lidos nos sites
dos fabricantes em 2026-12-10. O nosso nao foi montado: o peso fica em
aberto, a autonomia e calculo (docs/13) e o preco e so o das pecas.

Uso, no Python da vitrine (o .venv-cad do dono), depois de uma execucao da
vitrine que deixou build/vitrine/malhas.npz:
  <venv-cad>/python -I hardware_gnssbike/caixa/comparativo.py           # a imagem
  <venv-cad>/python -I hardware_gnssbike/caixa/comparativo.py --tabela  # a tabela do README
"""
from __future__ import annotations

import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

import vitrine as V  # noqa: E402

SAIDA = V.SAIDA / "comparativo.png"
PX_MM = 3.0                     # the picture's scale, pixels a millimetre
SS = 2                          # rendered SS times larger, then reduced
LARG = 1240                     # the picture's width
VAO = 26.0                      # between two devices (mm)
FUNDO = (240, 242, 245)
ACENTO = (0, 98, 160)

G = "https://www.garmin.com/en-US/p/"
NOSSO = dict(
    chave="nosso", nome="GNSS Bike Computer", ano="em projeto", dim=(60.2, 111.0, 18.0), peso=None,
    tela_pol=2.7, res=(240, 400), tela="MIP JDI LPM027M128C, 8 cores, com luz, sem toque",
    bateria="≈ 113 a 143 h, cálculo", bateria_tab="≈ 113 a 143 h, cálculo para a célula de 2500 mAh "
    "([docs/13](docs/13-placa-nova.md#orçamento-de-energia)), sem medir",
    gnss="L1 + L5 (u-blox MAX-F10S)", radios="ANT+, BLE", solar=True, preco="peças ≈ US$ 225",
    preco_tab="só as peças: ≈ US$ 225 ([docs/19](docs/19-lista-de-compras.md#custo), estimativa de "
    "2026-09-23, sem bateria, placa e montagem)", fontes=[])
APARELHOS = [
    dict(chave="edge550", nome="Garmin Edge 550", ano=2025, dim=(54.6, 92.2, 16.8), peso=110, tela_pol=2.7,
         res=(420, 600), tela="LCD em cores, sem toque", bateria="12 a 36 h", gnss="multibanda",
         radios="ANT+, BLE, Wi-Fi", solar=False, preco="US$ 499,99", fontes=[G + "1630737/#specs"]),
    dict(chave="edgeexplore3", nome="Garmin Edge Explore 3", ano=2026, dim=(53.8, 104.5, 18.0), peso=118.8,
         tela_pol=3.0, res=(360, 640), tela="LCD em cores, toque", bateria="16 a 48 h", gnss="banda única",
         radios="ANT+, BLE", solar=False, preco="US$ 399,99", fontes=[G + "1980980/#specs"]),
    dict(chave="edge1060", nome="Garmin Edge 1060", ano=2026, dim=(58.5, 107.0, 16.3), peso=142, tela_pol=3.5,
         res=(480, 800), tela="LCD em cores, toque", bateria="20 a 60 h", gnss="multibanda",
         radios="ANT+, BLE, Wi-Fi", solar=False, preco="US$ 799,99", fontes=[G + "1967830/#specs"]),
    dict(chave="edge1050", nome="Garmin Edge 1050", ano=2024, dim=(60.2, 118.5, 16.3), peso=161, tela_pol=3.5,
         res=(480, 800), tela="LCD em cores, toque", bateria="20 a 60 h", gnss="multibanda",
         radios="ANT+, BLE, Wi-Fi", solar=False, preco="US$ 699,99", fontes=[G + "1196129/#specs"]),
    dict(chave="bolt3", nome="Wahoo ELEMNT BOLT 3", ano=2025, dim=(47.0, 83.0, 24.0), peso=84, tela_pol=2.3,
         res=(240, 360), tela="TFT em cores, sem toque", bateria="20 h", gnss="multibanda",
         radios="ANT+, BLE, Wi-Fi", solar=False, preco="US$ 349,99",
         fontes=["https://support.wahoofitness.com/hc/en-us/articles/26243351942290-ELEMNT-BOLT-3-2025-Product-Information",
                 "https://www.wahoofitness.com/devices/bike-computers/elemnt-bolt-buy"]),
    dict(chave="roam3", nome="Wahoo ELEMNT ROAM 3", ano=2025, dim=(53.0, 96.0, 24.0), peso=109, tela_pol=2.8,
         res=(320, 480), tela="TFT em cores, toque", bateria="25 h", gnss="multibanda",
         radios="ANT+, BLE, Wi-Fi", solar=False, preco="US$ 464,99",
         fontes=["https://support.wahoofitness.com/hc/en-us/articles/26243291046034-ELEMNT-ROAM-3-2025-Product-Information",
                 "https://www.wahoofitness.com/devices/bike-computers/elemnt-roam-buy"]),
    dict(chave="karoo", nome="Hammerhead Karoo", ano=2024, dim=(61.7, 102.8, 19.9), peso=118.1, tela_pol=3.2,
         res=(480, 800), tela="LCD transflexivo em cores, toque", bateria="15 a 35 h", gnss="multibanda",
         radios="ANT+, BLE, Wi-Fi", solar=False, preco="US$ 525,00*",
         preco_tab="US$ 525,00 (a loja da SRAM não abriu para leitura; valor do índice de busca)",
         fontes=["https://support.hammerhead.io/hc/en-us/articles/25687624385691-Karoo-Hardware-Specifications",
                 "https://support.hammerhead.io/hc/en-us/articles/25696850944795-Karoo-Display",
                 "https://www.sram.com/en/learn/road/how-to-guides/personalize-your-karoo"]),
    dict(chave="dura2", nome="COROS DURA 2 SOLAR", ano=2026, dim=(58.0, 117.0, 17.0), peso=99, tela_pol=3.5,
         res=(336, 620), tela="MIP Sharp, toque", bateria="70 a 120 h + sol", gnss="L1 + L5",
         radios="ANT+, BLE, Wi-Fi", solar=True, preco="US$ 499,00",
         fontes=["https://coros.com/us/dura2solar/specs", "https://coros.com/us/buy/dura2solar"]),
    dict(chave="bsc300t", nome="iGPSPORT BSC300T", ano=None, dim=(53.0, 82.0, 14.1), peso=67, tela_pol=2.4,
         res=(240, 320), tela="transflexiva em cores, toque", bateria="20 h", gnss="banda única",
         radios="ANT+, BLE", solar=False, preco="US$ 109,90", fontes=["https://www.igpsport.com/product/bsc300t"]),
    dict(chave="binavi", nome="iGPSPORT BiNavi", ano=2025, dim=(60.0, 101.0, 14.5), peso=103, tela_pol=3.5,
         res=(320, 480), tela="transflexiva em cores, toque", bateria="35 h", gnss="L1 + L5",
         radios="ANT+, BLE", solar=False, preco="US$ 239,90", fontes=["https://www.igpsport.com/product/binavi"]),
    dict(chave="s810", nome="Bryton Rider S810", ano=2025, dim=(57.6, 102.5, 15.8), peso=116, tela_pol=3.5,
         res=None, tela="TFT em cores, toque", bateria="50 h", gnss="multibanda não declarada",
         radios="ANT+, BLE", solar=False, preco="—", preco_tab="n/d (o site da Bryton não abriu para leitura)",
         fontes=["https://cdn.shopify.com/s/files/1/0875/4508/6234/files/UM_S810_EN.pdf"]),
]
FILAS = [
    ("Garmin", ["nosso", "edge550", "edgeexplore3", "edge1060", "edge1050"]),
    ("Wahoo, Hammerhead e COROS", ["nosso", "bolt3", "roam3", "karoo", "dura2"]),
    ("iGPSPORT e Bryton", ["nosso", "bsc300t", "binavi", "s810"]),
]
POR_CHAVE = {a["chave"]: a for a in [NOSSO, *APARELHOS]}
CORPO = dict(cor=(36, 37, 41), rough=0.48)                     # a commercial body: dark plastic
TELA = dict(cor=(208, 212, 205), rough=0.55, coat=1.0)        # a screen, blank, in daylight


def num(v: float) -> str:
    """A measure as Brazil writes it: a comma, no trailing zero."""
    return f"{v:.1f}".rstrip("0").rstrip(".").replace(".", ",")


def tela_mm(a: dict) -> tuple[float, float]:
    """The active area from the diagonal and the resolution (square pixels);
    2:3 when the maker does not give the resolution."""
    rw, rh = a["res"] or (2, 3)
    k = a["tela_pol"] * 25.4 / math.hypot(rw, rh)
    return rw * k, rh * k


# ------------------------------------------------------------------ the scene

def generico(a: dict):
    """A commercial device as a plain volume: its body, the glass over the
    screen and the screen, in the picture's frame (x across, y up, the face
    up), its left edge at x 0 and its bottom at y 0."""
    import cadquery as cq  # noqa: PLC0415
    w, h, d = a["dim"]
    sw, sh = tela_mm(a)
    corpo = (cq.Workplane("XY").box(w, h, d, centered=(True, False, False))
             .edges("|Z").fillet(0.16 * w).faces(">Z").edges().fillet(min(2.2, 0.2 * d)).val())
    lado = (w - sw) / 2
    topo = max(lado, 4.5)
    y1 = h - topo
    y0 = y1 - sh
    gw, gh = min(sw + 4.0, w - 3.0), sh + 4.0
    vidro = (cq.Workplane("XY", origin=(0, 0, d - 0.2)).center(0, (y0 + y1) / 2).rect(gw, gh).extrude(0.26)
             .edges("|Z").fillet(min(3.0, 0.08 * w)).val())
    return dict(corpo=corpo, vidro=vidro, tela=(-sw / 2, y0, sw / 2, y1, d + 0.07), w=w, h=h)


class Fila(V.Estudio):
    """One row of the picture: the devices side by side, their bottoms on one
    line, under a parallel camera at PX_MM * SS pixels a millimetre. It
    borrows the vitrine's studio and its way of building the actors."""

    def __init__(self, chaves: list[str], malhas: dict, meta: dict):  # noqa: PLR0915 (no super: another camera)
        import vtk  # noqa: PLC0415
        self.vtk = vtk
        self.slots = []
        x = VAO / 2
        alturas = []
        for c in chaves:
            a = POR_CHAVE[c]
            self.slots.append((a, x))
            x += a["dim"][0] + VAO
            alturas.append(a["dim"][1])
        self.larg_mm = x - VAO / 2
        self.alto_mm = max(alturas) + 14.0
        self.w_px = int(round(self.larg_mm * PX_MM * SS))
        self.h_px = int(round(self.alto_mm * PX_MM * SS))
        self.win, self.ren = V.montar(vtk, self.w_px, self.h_px)
        solar = V.textura(vtk, V.celulas_solares())
        nossa_tela = V.textura(vtk, V.tela_mip("02_crs1"))
        pts = np.concatenate([malhas[n][0] for n in ("tampa", "concha")])
        lo = pts.min(0)
        for a, x0 in self.slots:
            if a["chave"] == "nosso":
                dx, dy = x0 - lo[0], 7.0 - lo[1]
                for nome, (p, t) in malhas.items():
                    base = nome.split("-")[0] if nome.startswith(("modulo-", "parafuso-", "capa-")) else nome
                    uv = self._uv(p) if base == "modulo" else None
                    at = self._ator(p, t, V.MAT[base], uv)
                    if uv is not None:
                        at.GetProperty().SetBaseColorTexture(solar)
                    at.SetPosition(dx, dy, 0.0)
                    self.ren.AddActor(at)
                jx0, jy0, jx1, jy1 = meta["janela"]
                cx, cy = (jx0 + jx1) / 2 + dx, (jy0 + jy1) / 2 + dy
                hw, hh = V.ATIVA[0] / 2, V.ATIVA[1] / 2
                self._plano(cx - hw, cy - hh, cx + hw, cy + hh, meta["DISPLAY_Z1"] + 0.03, V.MAT["ativa"], nossa_tela)
                continue
            g = generico(a)
            dx = x0 + g["w"] / 2
            for shape, mat in ((g["corpo"], CORPO), (g["vidro"], V.MAT["vidro"])):
                p, t = V.triangulos(shape)
                at = self._ator(p, t, mat)
                at.SetPosition(dx, 7.0, 0.0)
                self.ren.AddActor(at)
            sx0, sy0, sx1, sy1, z = g["tela"]
            self._plano(sx0 + dx, sy0 + 7.0, sx1 + dx, sy1 + 7.0, z, TELA, None)
        cam = self.ren.GetActiveCamera()
        cam.ParallelProjectionOn()
        cam.SetParallelScale(self.alto_mm / 2)
        cam.SetFocalPoint(self.larg_mm / 2, self.alto_mm / 2, 0.0)
        cam.SetPosition(self.larg_mm / 2, self.alto_mm / 2, 800.0)
        cam.SetViewUp(0, 1, 0)
        self.ren.ResetCameraClippingRange()

    def _plano(self, x0, y0, x1, y1, z, mat, tex):
        vtk = self.vtk
        ps = vtk.vtkPlaneSource()
        ps.SetOrigin(x0, y0, z)
        ps.SetPoint1(x1, y0, z)
        ps.SetPoint2(x0, y1, z)
        m = vtk.vtkPolyDataMapper()
        m.SetInputConnection(ps.GetOutputPort())
        at = vtk.vtkActor()
        at.SetMapper(m)
        self._material(at.GetProperty(), mat)
        if tex is not None:
            at.GetProperty().SetBaseColorTexture(tex)
        self.ren.AddActor(at)

    def imagem(self) -> Image.Image:
        """The row on the backdrop, each device with its soft shadow."""
        vtk = self.vtk
        self.ren.SetBackground(1, 1, 1)
        self.win.Render()
        branco = V.ler(vtk, self.win)
        self.ren.SetBackground(0, 0, 0)
        self.win.Render()
        preto = V.ler(vtk, self.win)
        ref = float(branco[2:12, 2:12].mean())
        alfa = np.clip(1.0 - (branco - preto).mean(axis=-1) / max(ref, 1.0), 0.0, 1.0)
        sombra = Image.fromarray((alfa * 255).astype(np.uint8))
        desloc = Image.new("L", sombra.size, 0)
        desloc.paste(sombra, (0, int(5 * PX_MM * SS)))
        sombra = np.asarray(desloc.filter(ImageFilter.GaussianBlur(5 * PX_MM * SS)), np.float32) / 255.0
        fundo = np.array(FUNDO, np.float32) * (1.0 - 0.30 * sombra[..., None])
        out = preto + (1.0 - alfa[..., None]) * fundo
        im = Image.fromarray(out.clip(0, 255).astype(np.uint8))
        return im.resize((self.w_px // SS, self.h_px // SS), Image.LANCZOS)


# ------------------------------------------------------------------ the picture

def nome_linhas(d: ImageDraw.ImageDraw, a: dict) -> list[str]:
    """The name in one line, or in two when it is wider than its slot."""
    f = V._fonte(19, True)
    larg = (a["dim"][0] + VAO) * PX_MM - 10
    if d.textlength(a["nome"], font=f) <= larg:
        return [a["nome"]]
    p = a["nome"].split()
    return [" ".join(p[:1]), " ".join(p[1:])]


def rotulos(d: ImageDraw.ImageDraw, a: dict, cx: float, y: float, n_nome: int) -> None:
    """Under a device: its name (in blue for ours), size, weight and year,
    screen, battery and price. n_nome is the most lines a name takes in the
    row, so the rows of figures line up."""
    nosso = a["chave"] == "nosso"
    f_n, f_l = V._fonte(19, True), V._fonte(16)
    w, h, p = a["dim"]
    linhas = [
        f"{num(w)} × {num(h)} × {num(p)} mm",
        "não montado" if nosso else f"{num(a['peso'])} g · {a['ano'] or 'ano n/d'}",
        f"tela {num(a['tela_pol'])}″" + (f" · {a['res'][0]} × {a['res'][1]}" if a["res"] else ""),
        f"bateria {a['bateria']}",
        a["preco"],
    ]
    for i, nome in enumerate(nome_linhas(d, a)):
        d.text((cx - d.textlength(nome, font=f_n) / 2, y + 24 * i), nome, fill=ACENTO if nosso else (30, 32, 38),
               font=f_n)
    y += 24 * n_nome + 4
    for i, ln in enumerate(linhas):
        cor = (40, 44, 52) if i < 3 else (70, 76, 86)
        d.text((cx - d.textlength(ln, font=f_l) / 2, y + 22 * i), ln, fill=cor, font=f_l)


def regua(d: ImageDraw.ImageDraw, x1: float, y: float) -> None:
    """A 50 mm bar ending at x1, its label on its left."""
    x0 = x1 - 50 * PX_MM
    d.line([(x0, y), (x1, y)], fill=(90, 96, 106), width=2)
    for x in (x0, x0 + 25 * PX_MM, x1):
        d.line([(x, y - 5), (x, y + 5)], fill=(90, 96, 106), width=2)
    f = V._fonte(15)
    d.text((x0 - 10 - d.textlength("50 mm", font=f), y - 10), "50 mm", fill=(90, 96, 106), font=f)


def montar_imagem(malhas: dict, meta: dict) -> Image.Image:
    filas = []
    for titulo, chaves in FILAS:
        f = Fila(chaves, malhas, meta)
        filas.append((titulo, f, f.imagem()))
        print(f"  {titulo}: {len(chaves)} aparelhos", flush=True)
    f_r = V._fonte(15)
    notas = [
        "Os comerciais são volumes simplificados nas medidas publicadas: a tela pela diagonal e pela resolução, "
        "centrada e perto do topo; botões e detalhes de cada marca não são desenhados. O nosso é a caixa do "
        "gerador com a tela da página 1, ainda não montada nem impressa.",
        "Bateria: o número do fabricante, do uso exigente ao econômico; a nossa é cálculo para a célula de "
        "2500 mAh, sem medir. Preço: loja dos EUA, sem promoção (* a da SRAM não abriu; valor do índice de "
        "busca); o nosso, só as peças, estimativa de 2026-09-23 sem bateria, placa e montagem.",
    ]
    medida = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    notas = [ln for n in notas for ln in V._quebrar(medida, n, f_r, LARG - 64)]
    n_nome = [max(len(nome_linhas(medida, POR_CHAVE[c])) for c in chaves) for _, chaves in FILAS]
    tit_h, rodape_h = 118, 24 + 24 * len(notas)
    alto = tit_h + sum(26 + im.size[1] + 24 * n + 4 + 22 * 5 + 30 for (_, _, im), n in zip(filas, n_nome)) + rodape_h
    img = Image.new("RGB", (LARG, alto), FUNDO)
    d = ImageDraw.Draw(img)
    d.text((32, 24), "Em escala, de frente: o GNSS Bike Computer e os ciclocomputadores comerciais",
           fill=(24, 26, 32), font=V._fonte(27, True))
    d.text((32, 66), "Medidas, telas, baterias e preços publicados pelos fabricantes (lidos em 2026-12-10). "
           "O nosso, em azul, abre cada fila.", fill=(70, 76, 86), font=V._fonte(17))
    y = tit_h
    for (titulo, f, im), n in zip(filas, n_nome):
        d.text((32, y), titulo, fill=(56, 60, 70), font=V._fonte(18, True))
        regua(d, LARG - 34, y + 12)
        y += 26
        x = 32 - int(VAO / 2 * PX_MM)                 # ours at the same place in every row
        img.paste(im, (x, y))
        for a, x0 in f.slots:
            cx = x + (x0 + a["dim"][0] / 2) * PX_MM
            rotulos(d, a, cx, y + im.size[1] + 2, n)
        y += im.size[1] + 24 * n + 4 + 22 * 5 + 30
    for i, ln in enumerate(notas):
        d.text((32, y + 4 + 24 * i), ln, fill=(84, 90, 100), font=f_r)
    return img


def tabela() -> str:
    """The README's table, from the same data, with each maker's page."""
    cab = "| Aparelho | Ano | L × A × P (mm) | Peso | Tela | Bateria | GNSS | Rádios | Solar | Preço (EUA) |"
    out = [cab, "|---|---|---|---|---|---|---|---|---|---|"]
    for a in [NOSSO, *APARELHOS]:
        w, h, p = a["dim"]
        nome = a["nome"] if not a["fontes"] else f"[{a['nome']}]({a['fontes'][0]})"
        if a["chave"] == "nosso":
            nome = "**GNSS Bike Computer** (este projeto)"
        tela = f"{num(a['tela_pol'])}″" + (f" {a['res'][0]} × {a['res'][1]}" if a["res"] else "") + f", {a['tela']}"
        out.append("| " + " | ".join([
            nome, str(a["ano"] or "n/d"), f"{num(w)} × {num(h)} × {num(p)}",
            "não montado" if a["peso"] is None else f"{num(a['peso'])} g", tela,
            a.get("bateria_tab", a["bateria"]), a["gnss"], a["radios"], "sim" if a["solar"] else "não",
            a.get("preco_tab", a["preco"]),
        ]) + " |")
    return "\n".join(out)


def main() -> int:
    if "--tabela" in sys.argv:
        sys.stdout.reconfigure(encoding="utf-8")       # -I ignores PYTHONIOENCODING
        print(tabela())
        return 0
    if not V.MALHAS.exists():
        print("falta build/vitrine/malhas.npz: rode a vitrine antes")
        return 1
    malhas, meta = V.ler_malhas()
    img = montar_imagem(malhas, meta)
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    img.save(SAIDA, optimize=True)
    print(f"{SAIDA.relative_to(V.RAIZ)}: {img.size[0]} x {img.size[1]}, {SAIDA.stat().st_size / 1e3:.0f} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
