"""The manufacturer part number of every fitted part, by its LCSC code: what
a distributor other than LCSC (Mouser, DigiKey) is asked for.

Most come from docs/19-lista-de-compras.md, validated twice. The ones it
gave only as a series or a value were completed on 2026-10-19 with the same
value, size and tolerance (resistors 0402 1 % thick film in Yageo's RC
series, the antenna's C0G tuning caps in Murata's GJM15 at +-0.1 pF), and
checked to exist at Mouser through its search API (mouser.py).

MOUSER holds the parts swapped for that one distributor, same spec, because
the maker of the part above had no stock there on 2026-10-19. DIGIKEY holds
the parts bought at DigiKey instead. FORA_DA_MOUSER holds what Mouser does
not sell at all, and where it comes from instead: the board was drawn for
parts LCSC sells, and some of those makers sell nowhere else. Their
footprints are those parts' own, so they are not swapped here.
"""
from __future__ import annotations

MPN: dict[str, tuple[str, str]] = {
    "C11702": ("Yageo", "RC0402FR-071KL"),
    "C124205": ("Diodes", "BAT54WS-7-F"),
    "C127355": ("Molex", "503480-1000"),
    "C138714": ("TI", "TPD4E05U06DQAR"),
    "C15195": ("Samsung", "CL05B103KB5NNNC"),
    "C1588": ("Samsung", "CL10B102KB8NNNC"),
    "C1591": ("Samsung", "CL10B104KB8NNNC"),
    "C160405": ("JST", "SM06B-SRSS-TB"),
    "C161320": ("Murata", "GJM1555C1H3R6BB01D"),
    "C165948": ("HRO", "TYPE-C-31-M-12"),
    "C17168": ("Panasonic", "ERJ-2GE0R00X"),
    "C172116": ("Yageo", "RC0402FR-076M65L"),
    "C18184976": ("Bosch", "BMP585"),
    "C190124": ("Vishay", "CRCW12060000Z0EA"),
    "C19666": ("Samsung", "CL10A475KO8NNNC"),
    "C20512": ("Diodes", "DMG1012T-7"),
    "C2072359": ("TI", "TPS610997YFFR"),
    "C209959": ("TDK", "NTCG103JF103FT1"),
    "C227115": ("Yageo", "RC0402FR-074M3L"),
    "C23733": ("Samsung", "CL05A475MP5NRNC"),
    "C25076": ("Yageo", "RC0402FR-07100RL"),
    "C25082": ("Yageo", "RC0402FR-07150RL"),
    "C25105": ("Yageo", "RC0402FR-0733RL"),
    "C25741": ("Yageo", "RC0402FR-07100KL"),
    "C25744": ("Yageo", "RC0402FR-0710KL"),
    "C25745": ("Yageo", "RC0402FR-07110KL"),
    "C25755": ("Yageo", "RC0402FR-07150KL"),
    "C25760": ("Yageo", "RC0402FR-07180KL"),
    "C25785": ("Yageo", "RC0402FR-07402KL"),
    "C25792": ("Yageo", "RC0402FR-0747KL"),
    "C25900": ("Panasonic", "ERJ-2RKF4701X"),
    "C25902": ("Yageo", "RC0402FR-074K87L"),
    "C2802844": ("Macronix", "MX25R6435FM2IL0-TR"),      # SOP-8 209 mil, the footprint's
    "C2827321": ("TUOZHAN", "S4-3528RGBTA-A"),
    "C2836813": ("Bosch", "BMI270"),
    "C2862166": ("TI", "TPS7A0218PDQNR"),
    "C2863637": ("TI", "TLV7031DCKR"),
    "C2998090": ("Yageo", "RC0402FR-073M32L"),
    "C30005563": ("u-blox", "MAX-F10S-00B"),
    "C3170007": ("Molex", "503480-0440"),
    "C337891": ("Murata", "DFE201610E-2R2M=P2"),
    "C3812179": ("Same Sky", "CPT-12123-81-SMT-TR"),
    "C386081": ("Taiyo Yuden", "TMK107BBJ106MA-T"),
    "C404328": ("Memsic", "MMC5603NJ"),
    "C423169": ("Yageo", "RC0402FR-074M32L"),
    "C423222": ("UNI-ROYAL", "0402WGF1805TCE"),
    "C45323": ("Yageo", "RC0402FR-0739R2L"),
    "C455280": ("XunPu", "TS-1088R-02026"),
    "C477658": ("Yageo", "RC0402FR-072M67L"),
    "C477994": ("Nexperia", "PESD24VS1UL,315"),
    "C485354": ("JST", "S4B-ZR-SM4A-TF"),
    "C52923": ("Samsung", "CL05A105KA5NQNC"),
    "C5328777": ("Analog Devices", "MAX17262REWL+T"),
    "C5527934": ("Molex", "503480-0540"),
    "C579259": ("Analog Devices", "ADP5091ACPZ-2-R7"),
    "C5875723": ("Kingbright", "APT1608SURCK"),
    "C6569550": ("Unictron", "H2UJ4U1H2Q0100"),
    "C6600230": ("Taiyo Yuden", "MSASL168BB5226MTNA01"),
    "C71687": ("Murata", "GRM155R71A104KA01D"),
    "C7423886": ("Samsung", "CL05A226MQ5N6J8"),
    "C7466043": ("Nordic", "nPM1300-QEAA-R"),
    "C76900": ("Murata", "GJM1555C1H1R5BB01D"),
    "C76904": ("Murata", "GJM1555C1H2R7BB01D"),
    "C77003": ("Murata", "GRM155R61A474KE15D"),
    "C88374": ("Hirose", "U.FL-R-SMT-1"),
    "C88896": ("Murata", "GJM1555C1H6R8BB01D"),
    "C88980": ("Murata", "BLM18KG221SN1D"),
    "C90462": ("TI", "OPT3001DNPR"),
    "C920299": ("BORN", "PESD3V3S1UB-N"),            # LCSC's maker, checked 2026-10-19
    "C98385": ("Sunlord", "SPH252012H220MT"),
}

# Swapped at Mouser only, same value, size and tolerance (2026-10-19)
MOUSER: dict[str, tuple[str, str, str]] = {
    "C25902": ("Panasonic", "ERJ-2RKF4871X", "4,87 k 1 % 0402: a Yageo sem estoque na Mouser"),
    "C477658": ("Vishay", "CRCW04022M67FKED", "2,67 M 1 % 0402: a Yageo sem estoque na Mouser"),
    # Murata's NCP15XH103F03RC took the TDK's place first, and Mouser gives
    # it as end of life on 2026-10-19: the NCU15 series is its successor
    "C209959": ("Murata", "NCU15XH103F60RC",
                "NTC 10 k 1 %, B25/50 3380 K 1 %, 0402: o TDK sem estoque na Mouser, "
                "e o NCP15XH103F03RC da Murata em fim de vida"),
    "C23733": ("TDK", "C1005X5R1A475M050BC", "4,7 uF 10 V X5R 20 % 0402: o Samsung sem estoque na Mouser"),
    "C1591": ("TDK", "C1608X7R1H104K080AA", "100 nF 50 V X7R 10 % 0603: o Samsung sem estoque na Mouser"),
    # Mouser does not sell the Sunlord. The Murata sits on the board's 1008
    # land as it is: its electrodes (0.65 mm at each end of 2.5 mm) fall on
    # the 1.25 x 2.2 pads at +-1.075, and its datasheet's own land (0.625 x
    # 2.0 at +-0.94) lies inside them. Isat 530 mA against the 390 the
    # ADP5091 asks, DCR 0.84 ohm against the Sunlord's 0.91.
    "C98385": ("Murata", "LQH2HPZ220MJRL",
               "22 uH 20 %, Isat 530 mA, DCR 0,84 ohm, 2,5 x 2,0 mm: o Sunlord nao existe na Mouser"),
    # BORN's PESD3V3S1UB-N is a copy of Nexperia's: Mouser has the original
    "C920299": ("Nexperia", "PESD3V3S1UB,115", "o original do PESD3V3S1UB-N da BORN: 3,3 V em SOD-523, 1 uA de fuga"),
    # the same parts, under the codes Mouser sells them by
    "C160405": ("JST", "SM06B-SRSS-TB(LF)(SN)", "codigo da Mouser"),
    "C485354": ("JST", "S4B-ZR-SM4A-TF(LF)(SN)", "codigo da Mouser"),
    "C88374": ("Hirose", "U.FL-R-SMT-1(10)", "codigo da Mouser"),
}

# Bought at DigiKey whatever Mouser shows: the MX25R6435F, of which Mouser
# had none and LCSC 2, at US$ 6.30, on 2026-10-19.
#
# The ADP5091ACPZ-2-R7 and the MAX17262REWL+T stay at Mouser, though its
# BOM tool flagged them obsolete on 2026-10-19: its search API gives them
# no lifecycle status, ADI lists them in production, DigiKey as active, and
# the owner kept them there on 2026-10-20, with 9 and 722 in stock. The
# swaps Mouser has change the board: the MAX17262HEWL senses with 30 mOhm,
# not 7 (0.69 A continuous, for cells up to 2 Ah, where ours is 2000 mAh
# charged at 600 mA, and the driver's current scale changes), and the
# ADP5091ACPZ-1 peaks at 200 mA of input against the -2's 300.
# (DigiKey code, the part number DigiKey sells under it, note)
DIGIKEY: dict[str, tuple[str, str, str]] = {
    "C2802844": ("1092-1200-ND", "MX25R6435FM2IL0",
                 "em tubo; 2.438 na DigiKey em 2026-10-20, a US$ 3,29; a LCSC tinha 2, a US$ 6,30"),
}

# Not sold by Mouser: why, and LCSC is where it comes from. On 2026-10-19
# the owner kept the project's parts for these rather than the Mouser
# substitutes, which change the firmware, the key force or the MPPT values
# (docs/19, "Substitutos que a Mouser tem e que mudam alguma coisa")
FORA_DA_MOUSER: dict[str, str] = {
    "C423222": "18 M 1 % 0402 nao existe na Mouser em marca nenhuma; LCSC (UNI-ROYAL)",
    "C2827321": "LED RGB TUOZHAN, o footprint e dele; LCSC",
    "C455280": "chave XunPu, o footprint e dela; LCSC",
    "C165948": "USB-C HRO, o footprint e dele; LCSC",
    "C6569550": "antena de chip Unictron; LCSC",
}

# Parts with no LCSC code: maker, part, DigiKey code and the note
SEM_LCSC: dict[str, tuple[str, str, str, str]] = {
    "U201": ("MinewSemi", "ME54BS13-1Y20TI", "6024-ME54BS13-1Y20TITR-ND",
             "Marketplace da DigiKey, enviado pela MinewSemi em uns 9 dias (45 em 2026-10-20); "
             "ou a loja da MinewSemi"),
}
# The parts that live off the board: refs, maker, part, per board, DigiKey
# code ("" where DigiKey is not the place), the note, and the display
# builds that take it. The Sharp build takes the Azumo module, which is the
# Sharp with its front light in one part; the bare Sharp is only for a
# build without the light.
FORA_DA_PLACA: list[tuple[str, str, str, int, str, str, tuple[str, ...]]] = [
    ("PV101 a PV106", "ANYSOLAR", "KXOB25-05X3F-TR", 6, "KXOB25-05X3FCT-ND", "", ("jdi", "sharp")),
    ("DS401 (tela JDI)", "JDI", "LPM027M128C", 1, "", "fora de venda: AliExpress, sem garantia", ("jdi",)),
    ("DS402 (Sharp com luz)", "Azumo", "11103-06", 1, "2004-11103-06_A1-ND", "", ("sharp",)),
    ("DS402 (Sharp sem luz)", "Sharp", "LS027B7DH01A", 1, "",
     "DigiKey 425-2908-ND, so numa montagem sem a luz, no lugar do Azumo", ("sharp",)),
]
# What the owner has bought already, by designator: no order takes it
JA_COMPRADO: dict[str, str] = {
    "DS401": "tela JDI LPM027M128C, comprada pelo dono no AliExpress (2026-10-21)",
    "U201": "modulo MinewSemi ME54BS13, comprado pelo dono (2026-10-26)",
}
