"""Builds data.js for the Supply Chain Dice from the GLM (Globale Lieferketten-Matrix).

One scenario per HS6 good: half of the exports of the good from its main
supplier country are lost. The loss is distributed product-specifically:

  tier 1   intermediate flow of good k from (country i, sector s) to (country j, sector t)
           = A[is, jt] * x[jt] * product_share(i, j, k)
  tier 2+  supply-side propagation through the Ghosh inverse of the GLM 2022.

No rerouting, no inventories, no alternative suppliers: the values are upper
bounds and not validated.

Inputs (not part of this repository, see README): GLM_ROOT must point to a GLM
working directory with data/processed/{A_matrix.npy, x_vector.npy,
sector_labels.txt, product_shares_2022.parquet} and the BACI product codes.

  GLM_ROOT=/path/to/glm python tools/export_data.py
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ["GLM_ROOT"]) if os.environ.get("GLM_ROOT") else None
PROC = ROOT / "data" / "processed" if ROOT else None
HS_NAMES = ROOT / "data" / "raw" / "BACI_HS07_V202601" / "product_codes_HS07_V202601.csv" if ROOT else None
NAMES_DE = HERE / "hs_namen_de.json"
NAMES_EN = HERE / "hs_namen_en.json"
OUT = HERE.parent / "data.js"

SEVERITY = 0.5          # Anteil der Exporte, der ausfällt
MIN_WORLD_MUSD = 2000   # Mindest-Welthandel des Guts
MIN_SHARE = 0.25        # Mindestanteil des Hauptlieferlands am Welthandel
MAX_PER_EXPORTER = 45   # sonst stammt mehr als die Hälfte des Pools aus China
TOP_NODES = 70
TOP_REL = 25
MIN_X_REL = 200.0       # Mio USD Output, darunter kein Rang nach relativem Verlust
MIN_DIRECT_SHARE = 0.05 # Stufe 1 muss mindestens diesen Anteil des Exportausfalls erreichen
N_EDGES = (28, 30, 30)  # Kanten je Stufe 1 bis 3

EU27 = {
    "AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA", "DEU",
    "GRC", "HUN", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT", "NLD", "POL", "PRT",
    "ROU", "SVK", "SVN", "ESP", "SWE",
}

LONLAT = {
    "AGO": (17.9, -12.3), "ARE": (54, 24), "ARG": (-64, -34), "AUS": (134, -25),
    "AUT": (14.5, 47.6), "BEL": (4.6, 50.6), "BGD": (90, 24), "BGR": (25.3, 42.7),
    "BLR": (28, 53.5), "BRA": (-52, -10), "BRN": (114.7, 4.5), "CAN": (-105, 57),
    "CHE": (8.2, 46.8), "CHL": (-71, -33), "CHN": (104, 35), "CIV": (-5.5, 7.5),
    "CMR": (12.5, 5.5), "COD": (23.5, -3), "COL": (-73, 4), "CRI": (-84, 10),
    "CYP": (33, 35), "CZE": (15.5, 49.8), "DEU": (10.4, 51.2), "DNK": (10, 56),
    "EGY": (30, 27), "ESP": (-3.7, 40.2), "EST": (25.5, 58.7), "FIN": (26, 63),
    "FRA": (2.5, 46.6), "GBR": (-2, 54), "GRC": (22, 39), "HKG": (114.2, 22.3),
    "HRV": (16, 45.2), "HUN": (19.5, 47), "IDN": (117, -2), "IND": (79, 22),
    "IRL": (-8, 53.2), "ISL": (-19, 65), "ISR": (35, 31.3), "ITA": (12.5, 42.8),
    "JOR": (36.5, 31), "JPN": (138, 36.5), "KAZ": (67, 48), "KHM": (105, 12.5),
    "KOR": (127.8, 36.3), "LAO": (103, 18.5), "LTU": (24, 55.3), "LUX": (6.1, 49.8),
    "LVA": (25, 57), "MAR": (-6.5, 32), "MEX": (-102, 23.5), "MLT": (14.4, 35.9),
    "MMR": (96.5, 21), "MYS": (102, 4), "NGA": (8, 9.5), "NLD": (5.5, 52.3),
    "NOR": (9, 61.5), "NZL": (173, -41.5), "PAK": (69.5, 30), "PER": (-75.5, -9.5),
    "PHL": (122, 12.5), "POL": (19.3, 52), "PRT": (-8.2, 39.6), "ROU": (25, 46),
    "RUS": (55, 58), "SAU": (45, 24), "SEN": (-14.5, 14.5), "SGP": (103.8, 1.3),
    "STP": (6.6, 0.3), "SVK": (19.5, 48.7), "SVN": (14.8, 46.1), "SWE": (16, 61),
    "THA": (101, 15.5), "TUN": (9.5, 34), "TUR": (35, 39), "TWN": (121, 23.7),
    "UKR": (31.5, 49), "USA": (-98, 39), "VNM": (107, 15), "ZAF": (24, -29),
    "ROW": (-28, -30),
}


COUNTRY_EN = {
    "AGO": "Angola", "ARE": "United Arab Emirates", "ARG": "Argentina", "AUS": "Australia", "AUT": "Austria",
    "BEL": "Belgium", "BGD": "Bangladesh", "BGR": "Bulgaria", "BLR": "Belarus", "BRA": "Brazil", "BRN": "Brunei",
    "CAN": "Canada", "CHE": "Switzerland", "CHL": "Chile", "CHN": "China", "CIV": "Côte d'Ivoire", "CMR": "Cameroon",
    "COD": "DR Congo", "COL": "Colombia", "CRI": "Costa Rica", "CYP": "Cyprus", "CZE": "Czechia", "DEU": "Germany",
    "DNK": "Denmark", "EGY": "Egypt", "ESP": "Spain", "EST": "Estonia", "FIN": "Finland", "FRA": "France",
    "GBR": "United Kingdom", "GRC": "Greece", "HKG": "Hong Kong", "HRV": "Croatia", "HUN": "Hungary",
    "IDN": "Indonesia", "IND": "India", "IRL": "Ireland", "ISL": "Iceland", "ISR": "Israel", "ITA": "Italy",
    "JOR": "Jordan", "JPN": "Japan", "KAZ": "Kazakhstan", "KHM": "Cambodia", "KOR": "South Korea", "LAO": "Laos",
    "LTU": "Lithuania", "LUX": "Luxembourg", "LVA": "Latvia", "MAR": "Morocco", "MEX": "Mexico", "MLT": "Malta",
    "MMR": "Myanmar", "MYS": "Malaysia", "NGA": "Nigeria", "NLD": "Netherlands", "NOR": "Norway",
    "NZL": "New Zealand", "PAK": "Pakistan", "PER": "Peru", "PHL": "Philippines", "POL": "Poland",
    "PRT": "Portugal", "ROU": "Romania", "RUS": "Russia", "SAU": "Saudi Arabia", "SEN": "Senegal",
    "SGP": "Singapore", "STP": "São Tomé and Príncipe", "SVK": "Slovakia", "SVN": "Slovenia", "SWE": "Sweden",
    "THA": "Thailand", "TUN": "Tunisia", "TUR": "Türkiye", "TWN": "Taiwan", "UKR": "Ukraine", "USA": "USA",
    "VNM": "Vietnam", "ZAF": "South Africa", "ROW": "Rest of the world",
}

SECTOR_EN = {
    "A01": "Agriculture", "A02": "Forestry", "A03": "Fishing/aquaculture",
    "B05": "Coal mining", "B06": "Oil and gas extraction", "B07": "Metal ore mining",
    "B08": "Other mining", "B09": "Mining services",
    "C10T12": "Food and beverages", "C13T15": "Textiles/apparel/leather",
    "C16": "Wood products", "C17_18": "Paper/printing", "C19": "Petroleum refining",
    "C20": "Chemicals", "C21": "Pharmaceuticals", "C22": "Rubber/plastics",
    "C23": "Glass/ceramics/stone", "C24A": "Iron and steel", "C24B": "Non-ferrous metals",
    "C25": "Fabricated metal products", "C26": "Electronics/optics", "C27": "Electrical equipment",
    "C28": "Machinery", "C29": "Motor vehicles and parts", "C301": "Shipbuilding",
    "C302T309": "Other transport equipment", "C31T33": "Furniture/repair",
    "D": "Energy supply", "E": "Water/waste", "F": "Construction",
    "G": "Trade/vehicle repair", "H49": "Land transport", "H50": "Shipping",
    "H51": "Aviation", "H52": "Warehousing/logistics", "H53": "Postal/courier",
    "I": "Accommodation/food service", "J58T60": "Publishing/film/broadcasting", "J61": "Telecommunications",
    "J62_63": "IT services", "K": "Finance/insurance", "L": "Real estate",
    "M": "Professional services", "N": "Other business services", "O": "Public administration",
    "P": "Education", "Q": "Health/social work", "R": "Arts/entertainment", "S": "Other services",
}


def load_names():
    import glm_names
    return {n: getattr(glm_names, n) for n in ("SECTOR_GROUP", "ISO3_ISO2", "SECTOR_DE", "COUNTRY_DE")}


def flag(iso3, iso2map):
    if iso3 == "ROW":
        return "\U0001F310"
    iso2 = iso2map.get(iso3)
    return "".join(chr(0x1F1E6 + ord(c) - 65) for c in iso2) if iso2 else ""


def build_pool(ps):
    g = ps.groupby(["hs6", "exporter", "icio_sector"], as_index=False).value_1000usd.sum()
    g["musd"] = g.value_1000usd / 1000.0
    world = g.groupby("hs6").musd.sum().rename("world")
    top = g.sort_values("musd", ascending=False).drop_duplicates("hs6").set_index("hs6").join(world)
    top["share"] = top.musd / top.world
    top = top[(top.world >= MIN_WORLD_MUSD) & (top.share >= MIN_SHARE) & (top.exporter != "ROW")]
    top = top.sort_values("world", ascending=False)
    top = top.groupby("exporter").head(MAX_PER_EXPORTER)
    return top.reset_index()


def main():
    if ROOT is None:
        sys.exit("GLM_ROOT is not set, see README (section Data)")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump-pool", help="nur die Güterliste (hs6 -> englische Bezeichnung) schreiben")
    args = ap.parse_args()

    labels = [l for l in (PROC / "sector_labels.txt").read_text().split("\n") if l.strip()]
    n = len(labels)
    idx = {l: i for i, l in enumerate(labels)}
    ctry = [l.split("_", 1)[0] for l in labels]
    sect = [l.split("_", 1)[1] for l in labels]
    countries = list(dict.fromkeys(ctry))
    sectors = list(dict.fromkeys(sect))
    cidx = {c: i for i, c in enumerate(countries)}
    node_c = np.array([cidx[c] for c in ctry])

    ps = pd.read_parquet(PROC / "product_shares_2022.parquet")
    pool = build_pool(ps)
    en = pd.read_csv(HS_NAMES, dtype=str).set_index("code").description.to_dict()

    if args.dump_pool:
        Path(args.dump_pool).write_text(
            json.dumps({h: en.get(h, h) for h in pool.hs6}, ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"{len(pool)} Güter -> {args.dump_pool}")
        return

    de = json.loads(NAMES_DE.read_text(encoding="utf-8")) if NAMES_DE.exists() else {}
    en_short = json.loads(NAMES_EN.read_text(encoding="utf-8")) if NAMES_EN.exists() else {}
    if any(h not in en_short for h in pool.hs6):
        print("Hinweis: englische Kurznamen fehlen teilweise, BACI-Bezeichnung wird verwendet")
    missing = [h for h in pool.hs6 if h not in de]
    if missing:
        print(f"Hinweis: {len(missing)} Güter ohne deutschen Namen, englische Bezeichnung wird verwendet")

    A = np.load(PROC / "A_matrix.npy")
    x = np.load(PROC / "x_vector.npy")
    xs = np.where(x > 0, x, np.nan)
    B = np.nan_to_num(A * (x[None, :] / xs[:, None]))
    G = np.linalg.inv(np.eye(n) - B)
    Z = A * x[None, :]

    names = load_names()
    xc = np.bincount(node_c, weights=x, minlength=len(countries))

    # Hintergrundnetz: stärkste Vorleistungsströme zwischen Ländern
    Zc = np.zeros((len(countries), len(countries)))
    np.add.at(Zc, (node_c[:, None].repeat(n, 1), node_c[None, :].repeat(n, 0)), Z)
    np.fill_diagonal(Zc, 0)
    flat = np.argsort(Zc, axis=None)[::-1][:260]
    links = [[int(k // len(countries)), int(k % len(countries)), int(round(Zc.flat[k]))] for k in flat]

    pk = ps[ps.hs6.isin(set(pool.hs6))]
    by_key = {key: df for key, df in pk.groupby(["hs6", "exporter"])}
    c_nodes = {c: np.where(node_c == cidx[c])[0] for c in countries}

    scen = []
    for row in pool.itertuples():
        s = idx.get(f"{row.exporter}_{row.icio_sector}")
        if s is None:
            continue
        r1 = np.zeros(n)
        df = by_key[(row.hs6, row.exporter)]
        df = df[df.icio_sector == row.icio_sector]
        for imp, share in zip(df.importer, df.product_share):
            js = c_nodes.get(imp)
            if js is None or imp == row.exporter:
                continue
            r1[js] += Z[s, js] * share
        r1 = np.minimum(r1 * SEVERITY, x)
        shock = float(row.musd) * SEVERITY
        # ICIO-Fluss und BACI-Handel sind zwei Grundlagen: Stufe 1 darf den Exportausfall nicht
        # übersteigen. Güter, von denen fast nichts als Vorleistung ankommt (Schrotte), entfallen.
        if r1.sum() > shock:
            r1 *= shock / r1.sum()
        if r1.sum() < MIN_DIRECT_SHARE * shock:
            continue
        r2 = r1 @ B
        r3 = r2 @ B
        tot = r1 @ G
        rest = np.maximum(tot - r1 - r2 - r3, 0)
        hop = np.argmax(np.vstack([r1, r2, r3, rest]), axis=0) + 1
        rel = np.divide(tot, x, out=np.zeros(n), where=x > 0)

        pick = set(np.argsort(tot)[::-1][:TOP_NODES].tolist())
        relm = np.where(x >= MIN_X_REL, rel, 0)
        pick |= set(np.argsort(relm)[::-1][:TOP_REL].tolist())
        pick = sorted((i for i in pick if tot[i] > 0), key=lambda i: -tot[i])
        nodes = [[int(i), round(float(tot[i]), 1), round(float(rel[i]) * 100, 3), int(hop[i])] for i in pick]

        e1 = [[int(s), int(j), round(float(r1[j]), 1)] for j in np.argsort(r1)[::-1][:N_EDGES[0]] if r1[j] > 0]
        edges = [e1]
        for r, k in ((r1, N_EDGES[1]), (r2, N_EDGES[2])):
            us = np.argsort(r)[::-1][:60]
            M = r[us][:, None] * B[us, :]
            M[np.arange(len(us)), us] = 0
            f = np.argsort(M, axis=None)[::-1][:k]
            edges.append([[int(us[q // n]), int(q % n), round(float(M.flat[q]), 1)] for q in f if M.flat[q] > 0])

        ct = np.bincount(node_c, weights=tot, minlength=len(countries))
        scen.append({
            "hs": row.hs6,
            "name": de.get(row.hs6) or en.get(row.hs6, row.hs6),
            "name_en": en_short.get(row.hs6) or en.get(row.hs6, row.hs6),
            "src": int(s),
            "world": round(float(row.world), 0),
            "share": round(float(row.share) * 100, 1),
            "exp": round(float(row.musd), 0),
            "shock": round(float(row.musd) * SEVERITY, 0),
            "direct": round(float(r1.sum()), 0),
            "total": round(float(tot.sum()), 0),
            "eu": round(float(sum(ct[cidx[c]] for c in EU27 if c in cidx)), 1),
            "nodes": nodes,
            "edges": edges,
            "ct": [round(float(v), 1) for v in ct],
            # cumulative loss of the twelve hardest-hit countries after tier 1, 2 and 3 (for the staged reveal)
            "cs": [[int(c)] + [round(float(np.bincount(node_c, weights=r, minlength=len(countries))[c]), 1)
                               for r in (r1, r1 + r2, r1 + r2 + r3)]
                   for c in np.argsort(ct)[::-1][:12] if ct[c] > 0],
        })

    data = {
        "meta": {"severity": SEVERITY, "year": 2022, "min_world_musd": MIN_WORLD_MUSD,
                 "min_share": MIN_SHARE, "n_nodes": n},
        "countries": [{"iso": c, "name": names["COUNTRY_DE"].get(c, c), "name_en": COUNTRY_EN.get(c, c), "flag": flag(c, names["ISO3_ISO2"]),
                       "lon": LONLAT[c][0], "lat": LONLAT[c][1], "x": int(round(xc[cidx[c]])),
                       "eu": c in EU27} for c in countries],
        "sectors": [{"code": s, "name": names["SECTOR_DE"].get(s, s), "name_en": SECTOR_EN.get(s, s),
                     "group": names["SECTOR_GROUP"].get(s[0], ("Sonstige", "#cccccc"))[0],
                     "color": names["SECTOR_GROUP"].get(s[0], ("Sonstige", "#cccccc"))[1]} for s in sectors],
        "nc": node_c.tolist(),
        "ns": [sectors.index(s) for s in sect],
        "x": [int(round(v)) for v in x],
        "links": links,
        "scen": scen,
    }
    OUT.write_text("window.WUERFEL=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
                   encoding="utf-8")
    print(f"{len(scen)} Szenarien, {OUT.stat().st_size / 1e6:.2f} MB -> {OUT}")
    ex = pd.Series([countries[node_c[s['src']]] for s in scen]).value_counts()
    print("Lieferländer:", ex.head(10).to_dict())


if __name__ == "__main__":
    main()
