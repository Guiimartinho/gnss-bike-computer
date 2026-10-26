"""The parts order without Mouser: LCSC and DigiKey, from the BOM make_fab.py wrote.

The board was drawn for parts LCSC sells, and some of them (the HRO USB-C,
the TUOZHAN LED, the XunPu keys, the 18 M resistor) sell nowhere else; the
module, the solar cells and the Sharp's light are at DigiKey and not at
LCSC. So two stores are the least an order takes, and this script splits it
between them: each line is asked at the store named first, and goes to the
other when the first has no stock for the boards. LCSC is asked by the code
the BOM carries, through the product API LCSC's own pages use, and its
minimum and multiple round the quantity up. DigiKey is asked by the
manufacturer part number (mpn.py), with Mouser's same-spec swap
(mpn.MOUSER) as the second try, through its Product Information API v4;
the order takes cut tape or what sells single pieces, never a full reel.
The lines mpn.py sends to DigiKey (DIGIKEY, SEM_LCSC, FORA_DA_PLACA) go
there whichever store is first, and what the owner has bought already
(mpn.JA_COMPRADO) goes to none. What neither has is printed, and so is the
other split's total, to choose between the two. Prices are the stores' own,
in US$, without freight or import tax.

DigiKey's client ID and secret are personal: they are read from
DIGIKEY_CLIENT_ID and DIGIKEY_CLIENT_SECRET or from
.claude/local/digikey_api.json, which git does not see, and never printed.

    python make_fab.py                                         # first: the BOMs
    python lcsc_digikey.py [jdi|sharp] [boards] [lcsc|digikey] # default: jdi, 2, lcsc
"""
from __future__ import annotations

import csv
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mouser as MO  # noqa: E402
import mpn as MPN  # noqa: E402

# the order the owner buys (2026-10-26), next to the fab files
SAIDA = MO.SAIDA
LCSC = "https://wmsc.lcsc.com/ftps/wm/product/detail?productCode="
DK = "https://api.digikey.com"
UA = {"User-Agent": "gnssbike-pedido/1.0"}
# what DigiKey's ProductStatus says of a part on its way out
SAINDO = ("obsolete", "discontinued", "last time", "not for new designs")


def credenciais() -> tuple[str, str]:
    cid = os.environ.get("DIGIKEY_CLIENT_ID", "").strip()
    seg = os.environ.get("DIGIKEY_CLIENT_SECRET", "").strip()
    arq = HERE.parents[1] / ".claude" / "local" / "digikey_api.json"
    if not (cid and seg) and arq.exists():
        d = json.loads(arq.read_text(encoding="utf-8"))
        cid, seg = d.get("client_id", "").strip(), d.get("client_secret", "").strip()
    if not (cid and seg):
        raise SystemExit("sem as credenciais da DigiKey: DIGIKEY_CLIENT_ID e DIGIKEY_CLIENT_SECRET "
                         "ou .claude/local/digikey_api.json")
    return cid, seg


def pedir(url: str, corpo: bytes | None = None, cab: dict | None = None) -> dict | None:
    """JSON from a store's API, None where it knows nothing of the part."""
    for tentativa in range(3):
        req = urllib.request.Request(url, data=corpo, headers={**UA, **(cab or {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 429 and tentativa < 2:
                time.sleep(30)  # over DigiKey's calls a minute
                continue
            raise SystemExit(f"{url.split('?')[0]}: HTTP {e.code}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            # a dropped connection, as LCSC's gave once in seventy calls
            if tentativa < 2:
                time.sleep(5)
                continue
            raise SystemExit(f"{url.split('?')[0]}: {e}")
    return None


def limpo(num: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", num.upper())


def no_degrau(degraus: list[tuple[int, float]], q: int) -> float:
    """Unit price at the break the quantity reaches."""
    un = degraus[0][1] if degraus else 0.0
    for n, p in degraus:
        if n <= q:
            un = p
    return un


class DigiKey:
    """The Product Information API v4, with the two-legged token it takes,
    which lasts ten minutes."""

    def __init__(self) -> None:
        self.cid, self.seg = credenciais()
        self.vence = 0.0
        self.vistos: dict[str, dict | None] = {}

    def cabecalho(self) -> dict:
        if time.time() > self.vence:
            corpo = urllib.parse.urlencode({"client_id": self.cid, "client_secret": self.seg,
                                            "grant_type": "client_credentials"}).encode()
            t = pedir(DK + "/v1/oauth2/token", corpo, {"Content-Type": "application/x-www-form-urlencoded"})
            self.token = t["access_token"]
            self.vence = time.time() + int(t.get("expires_in") or 600) - 60
        return {"X-DIGIKEY-Client-Id": self.cid, "Authorization": "Bearer " + self.token,
                "X-DIGIKEY-Locale-Site": "US", "X-DIGIKEY-Locale-Language": "en",
                "X-DIGIKEY-Locale-Currency": "USD", "Content-Type": "application/json"}

    def produto(self, chave: str, fab: str) -> dict | None:
        """The product a manufacturer or DigiKey part number names: an exact
        match, or one whose number differs only in punctuation, as DigiKey
        writes Molex's 503480-0440 as 5034800440. Of several, the maker's."""
        if chave not in self.vistos:
            d = pedir(DK + "/products/v4/search/keyword",
                      json.dumps({"Keywords": chave, "Limit": 10, "Offset": 0}).encode(), self.cabecalho()) or {}
            time.sleep(0.6)  # 120 calls a minute
            lista = d.get("ExactMatches") or [
                p for p in d.get("Products") or []
                if limpo(p.get("ManufacturerProductNumber") or "") == limpo(chave)
                or any(v.get("DigiKeyProductNumber") == chave for v in p.get("ProductVariations") or [])]
            marca = (fab.split() or [""])[0].lower()
            do_fab = [p for p in lista if marca in ((p.get("Manufacturer") or {}).get("Name") or "").lower()]
            self.vistos[chave] = (do_fab or lista or [None])[0]
        return self.vistos[chave]


def embalagem(p: dict, q: int) -> dict | None:
    """The packaging to buy q of: cut tape or a single-piece pack first, then
    a Digi-Reel (it carries a reeling fee), the Marketplace last, and no
    reel whose minimum is above q."""
    vs = [v for v in p.get("ProductVariations") or [] if int(v.get("MinimumOrderQuantity") or 1) <= q]
    vs.sort(key=lambda v: (bool(v.get("MarketPlace")),
                           "digi-reel" in ((v.get("PackageType") or {}).get("Name") or "").lower(),
                           -int(v.get("QuantityAvailableforPackageType") or 0)))
    return vs[0] if vs else None


def oferta_lcsc(codigo: str, q: int) -> dict | None:
    d = (pedir(LCSC + codigo) or {}).get("result") or {}
    time.sleep(0.3)
    if not d:
        return None
    q = max(q, int(d.get("minBuyNumber") or 1))
    passo = int(d.get("split") or 1)
    q = -(-q // passo) * passo
    degraus = [(int(x["ladder"]), float(x["usdPrice"])) for x in d.get("productPriceList") or []]
    return {"codigo": codigo, "fab": d.get("brandNameEn") or "", "mpn": d.get("productModel") or "",
            "q": q, "degraus": degraus, "un": no_degrau(degraus, q), "estoque": int(d.get("stockNumber") or 0),
            "ciclo": d.get("productCycle") or "", "prazo": ""}


def oferta_digikey(dk: DigiKey, chaves: list[tuple[str, str]], q: int) -> dict | None:
    """The first number (code or MPN, with its maker) DigiKey has q of;
    failing that, the first it lists at all, to tell why it is not bought."""
    visto = None
    for chave, fab in chaves:
        p = dk.produto(chave, fab)
        if not p:
            continue
        v = embalagem(p, q)
        if not v:
            # listed, but only on reels far above the quantity: none to sell
            visto = visto or {"codigo": "", "q": q, "un": 0.0, "estoque": 0,
                              "prazo": p.get("ManufacturerLeadWeeks") or ""}
            continue
        qv = max(q, int(v.get("MinimumOrderQuantity") or 1))
        degraus = [(int(b["BreakQuantity"]), float(b["UnitPrice"])) for b in v.get("StandardPricing") or []]
        o = {"codigo": v["DigiKeyProductNumber"], "fab": (p.get("Manufacturer") or {}).get("Name") or fab,
             "mpn": p.get("ManufacturerProductNumber") or chave, "q": qv, "degraus": degraus,
             "un": no_degrau(degraus, qv), "estoque": int(v.get("QuantityAvailableforPackageType") or 0),
             "ciclo": (p.get("ProductStatus") or {}).get("Status") or "",
             "prazo": p.get("ManufacturerLeadWeeks") or ""}
        if o["estoque"] >= o["q"]:
            return o
        visto = visto or o
    return visto


def dividir(linhas: list[dict], primeira: str) -> tuple[dict[str, list], list[dict]]:
    lojas: dict[str, list] = {"lcsc": [], "digikey": []}
    fora = []
    for ln in linhas:
        ordem = ("lcsc", "digikey") if primeira == "lcsc" and not ln["digikey_antes"] else ("digikey", "lcsc")
        for loja in ordem:
            o = ln[loja]
            if o and o["estoque"] >= o["q"]:
                lojas[loja].append((ln, o))
                break
        else:
            fora.append(ln)
    return lojas, fora


def total(itens: list) -> float:
    return sum(o["q"] * o["un"] for _, o in itens)


def motivo(ln: dict, foi: str, primeira: str) -> str:
    """mpn.py's note for a line at the store it goes to first, and for one
    that went to the other store, why."""
    if foi == ("digikey" if ln["digikey_antes"] else primeira):
        return ln["nota"]
    o = ln["digikey" if foi == "lcsc" else "lcsc"]
    nome = "DigiKey" if foi == "lcsc" else "LCSC"
    if not o:
        return f"nao achado na {nome}"
    return f"{nome} sem estoque ({o['estoque']}{', prazo ' + str(o['prazo']) + ' semanas' if o['prazo'] else ''})"


def main() -> int:
    a = sys.argv[1:]
    variante = a[0] if a else "jdi"
    placas = int(a[1]) if len(a) > 1 else 2
    primeira = a[2] if len(a) > 2 else "lcsc"
    if primeira not in ("lcsc", "digikey"):
        raise SystemExit("a primeira loja e lcsc ou digikey")
    bom = MO.SAIDA / f"bom-{variante}.csv"
    if not bom.exists():
        raise SystemExit(f"falta {bom.name}: rode make_fab.py antes")
    linhas: list[dict] = []
    comprados: list[str] = []
    for b in csv.DictReader(open(bom, encoding="utf-8")):
        refs = b["Designator"].split(",")
        comprados += [r for r in refs if r in MPN.JA_COMPRADO]
        refs = [r for r in refs if r not in MPN.JA_COMPRADO]
        if not refs:
            continue
        c = b["LCSC Part #"]
        if not c:
            for ref in refs:
                if ref in MPN.SEM_LCSC:
                    fab, num, codigo, nota = MPN.SEM_LCSC[ref]
                    linhas.append({"refs": [ref], "codigo": "", "chaves": [(codigo, fab)] if codigo else [],
                                   "fab": fab, "mpn": num, "q": placas, "digikey_antes": True, "nota": nota})
            continue
        # BOM lines that differ only by footprint name are one part to buy
        igual = next((ln for ln in linhas if ln["codigo"] == c), None)
        if igual:
            igual["refs"] += refs
            continue
        fab, num = MPN.MPN[c]
        chaves = [(num, fab)]
        if c in MPN.MOUSER:
            chaves.append((MPN.MOUSER[c][1], MPN.MOUSER[c][0]))
        antes, nota = c in MPN.DIGIKEY, ""
        if antes:
            chaves.insert(0, (MPN.DIGIKEY[c][0], fab))
            nota = MPN.DIGIKEY[c][2]
        linhas.append({"refs": refs, "codigo": c, "chaves": chaves, "fab": fab, "mpn": num, "q": 0,
                       "digikey_antes": antes, "nota": nota})
    for ln in linhas:
        if ln["codigo"]:
            ln["q"] = MO.quantidade(ln["refs"], placas, None)
    for refs, fab, num, por_placa, codigo, nota, telas in MPN.FORA_DA_PLACA:
        if variante not in telas:
            continue
        if refs.split()[0] in MPN.JA_COMPRADO:
            comprados.append(refs.split()[0])
            continue
        linhas.append({"refs": [refs], "codigo": "", "chaves": [(codigo, fab)] if codigo else [],
                       "fab": fab, "mpn": num, "q": por_placa * placas, "digikey_antes": True, "nota": nota})
    dk = DigiKey()
    for ln in linhas:
        ln["lcsc"] = oferta_lcsc(ln["codigo"], ln["q"]) if ln["codigo"] else None
        ln["digikey"] = oferta_digikey(dk, ln["chaves"], ln["q"]) if ln["chaves"] else None

    lojas, fora = dividir(linhas, primeira)
    SAIDA.mkdir(exist_ok=True)
    # the customer number goes on the order and on the bags: the project's
    # name and the designators
    saida_lcsc = SAIDA / f"lcsc-{variante}.xlsx"
    MO.planilha(saida_lcsc, ["LCSC Part Number", "Quantity", "Manufacturer", "Manufacturer Part Number",
                             "Customer Part Number", "Unit Price (USD)", "Ext. Price (USD)", "Stock", "Note"],
                [[o["codigo"], o["q"], o["fab"], o["mpn"], f"GNSS Bike {','.join(ln['refs'])}", round(o["un"], 4),
                  round(o["un"] * o["q"], 2), o["estoque"], motivo(ln, "lcsc", primeira)]
                 for ln, o in lojas["lcsc"]])
    saida_dk = SAIDA / f"digikey-{variante}.xlsx"
    MO.planilha(saida_dk, ["Digi-Key Part Number", "Manufacturer Part Number", "Manufacturer", "Quantity",
                           "Customer Reference", "Reference Designator", "Unit Price (USD)", "Ext. Price (USD)",
                           "Stock", "Note"],
                [[o["codigo"], o["mpn"], o["fab"], o["q"], f"GNSS Bike {','.join(ln['refs'])}", ",".join(ln["refs"]),
                  round(o["un"], 4), round(o["un"] * o["q"], 2), o["estoque"], motivo(ln, "digikey", primeira)]
                 for ln, o in lojas["digikey"]])

    outra = "digikey" if primeira == "lcsc" else "lcsc"
    print(f"{variante}, {placas} placa(s), {'LCSC' if primeira == 'lcsc' else 'DigiKey'} primeiro; "
          f"precos das lojas em US$, sem frete nem imposto")
    for loja, saida in ((primeira, saida_lcsc if primeira == "lcsc" else saida_dk),
                        (outra, saida_dk if primeira == "lcsc" else saida_lcsc)):
        print(f"  {saida.name}: {len(lojas[loja])} linhas, US$ {total(lojas[loja]):.2f}")
        if loja == outra:
            for ln, o in lojas[loja]:
                print(f"    {','.join(ln['refs'])[:32]}: {o['codigo']} {o['mpn']} x{o['q']} - {motivo(ln, loja, primeira)}")
    for loja in ("lcsc", "digikey"):
        for ln, o in lojas[loja]:
            if (loja == "lcsc" and o["ciclo"] not in ("", "normal")) or \
                    (loja == "digikey" and any(s in o["ciclo"].lower() for s in SAINDO)):
                print(f"  ATENCAO {','.join(ln['refs'])}: {o['mpn']} esta '{o['ciclo']}' na "
                      f"{'LCSC' if loja == 'lcsc' else 'DigiKey'}")
    print("  Fora das duas planilhas:")
    for ln in fora:
        print(f"    {','.join(ln['refs'])}: {ln['fab']} {ln['mpn']} x{ln['q']}"
              f"{' - ' + ln['nota'] if ln['nota'] else ''}")
    for ref in comprados:
        print(f"    {ref}: ja comprado, {MPN.JA_COMPRADO[ref]}")
    lj, _ = dividir(linhas, outra)
    print(f"  Com a {'DigiKey' if outra == 'digikey' else 'LCSC'} primeiro: "
          f"LCSC {len(lj['lcsc'])} linhas, US$ {total(lj['lcsc']):.2f}; "
          f"DigiKey {len(lj['digikey'])} linhas, US$ {total(lj['digikey']):.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
