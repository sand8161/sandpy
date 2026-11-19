#!/usr/bin/env python3
"""
Build an SPC-style Day 1-3 outlook point text file from an SPC shapefile folder.

Example:
python reverseEngineerSPCoutlookTxt.py \
  /Users/thea.sandmael/Downloads/day1otlk_20250325_1300-shp \
  /Users/thea.sandmael/Downloads/KWNSPTSDY1_202503251300_REBUILT.txt

Notes
- This reconstructs the POINTS sections (probabilistic + categorical) from polygons.
- Narrative paragraphs at the bottom of official SPC text products are not recoverable
  from shapefiles alone.
- Output is parseable by parseSPCoutlook.py style LAT...LON parsing.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
from datetime import datetime
from typing import Iterable, List, Optional, Tuple

import geopandas as gpd
import matplotlib.pyplot as plt
from shapely.geometry import Point
from shapely.geometry import LinearRing, MultiPolygon, Polygon
from shapely.geometry.polygon import orient


CAT_ORDER = ["TSTM", "MRGL", "SLGT", "ENH", "MDT", "HIGH"]
PROB_ORDER = ["0.02", "0.05", "0.10", "0.15", "0.25", "0.30", "0.35", "0.45", "0.60", "SIGN"]


def lon_to_spc_code(lon: float) -> int:
    """Encode west-longitude to SPC 4-digit integer used in LAT...LON strings."""
    w = abs(float(lon))
    if w >= 100:
        code = int(round((w - 100.0) * 100.0))
    else:
        code = int(round(w * 100.0))
    return max(0, min(9999, code))


def lat_to_spc_code(lat: float) -> int:
    code = int(round(float(lat) * 100.0))
    return max(0, min(9999, code))


def xy_to_token(x: float, y: float) -> str:
    lat = lat_to_spc_code(y)
    lon = lon_to_spc_code(x)
    return f"{lat:04d}{lon:04d}"


def dedupe_consecutive(points: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    if not points:
        return points
    out = [points[0]]
    for p in points[1:]:
        if p != out[-1]:
            out.append(p)
    return out


def close_ring(points: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    if len(points) < 3:
        return points
    if points[0] != points[-1]:
        points = points + [points[0]]
    return points


def compress_boundary_runs(
    points: List[Tuple[float, float]],
    boundary_line,
    boundary_tol: float,
) -> List[Tuple[float, float]]:
    """
    Remove interior points that trace along a supplied boundary line.
    Keeps transition points at start/end of each boundary-touching run.
    """
    if boundary_line is None or len(points) < 4:
        return points

    pts = points[:]
    if pts[0] == pts[-1]:
        core = pts[:-1]
    else:
        core = pts

    if len(core) < 3:
        return points

    on_bdy = [Point(x, y).distance(boundary_line) <= boundary_tol for x, y in core]
    if not any(on_bdy):
        return points

    kept: List[Tuple[float, float]] = []
    i = 0
    n = len(core)
    while i < n:
        if not on_bdy[i]:
            kept.append(core[i])
            i += 1
            continue

        j = i
        while j + 1 < n and on_bdy[j + 1]:
            j += 1

        # keep only boundary run endpoints
        kept.append(core[i])
        if j != i:
            kept.append(core[j])
        i = j + 1

    kept = dedupe_consecutive(kept)
    kept = close_ring(kept)
    return kept


def ring_tokens(
    coords: Iterable[Tuple[float, float]],
    conus_boundary_line=None,
    boundary_tol: float = 0.03,
) -> List[str]:
    pts = [(float(x), float(y)) for x, y in coords]
    pts = dedupe_consecutive(pts)
    pts = close_ring(pts)
    pts = compress_boundary_runs(pts, conus_boundary_line, boundary_tol)
    if len(pts) < 4:
        return []
    return [xy_to_token(x, y) for x, y in pts]


def format_coord_block(label: str, tokens: List[str], width: int = 7) -> str:
    if not tokens:
        return ""
    # SPC-like wrapping: first line includes label then a few points, continuation lines indented.
    first_n = 6
    rest_n = 7
    first = tokens[:first_n]
    rest = tokens[first_n:]

    lines = [f"{label:<{width}}" + " ".join(first)]
    for i in range(0, len(rest), rest_n):
        lines.append(" " * width + " ".join(rest[i : i + rest_n]))
    return "\n".join(lines)


def get_scalar(row, candidates: List[str]) -> Optional[str]:
    for c in candidates:
        if c in row and row[c] is not None and str(row[c]).strip() != "":
            return str(row[c]).strip()
    return None


def is_dummy_geom(geom, min_area_deg2: float) -> bool:
    if geom is None or geom.is_empty:
        return True
    try:
        if geom.area <= min_area_deg2:
            return True
    except Exception:
        return True
    return False


def explode_polygon_and_holes(
    geom,
    conus_boundary_line=None,
    boundary_tol: float = 0.03,
) -> List[List[str]]:
    """
    Return list of token-rings for exteriors and holes.
    Exterior rings are oriented clockwise (not ccw), hole rings ccw.
    This matches parseSPCoutlook.py logic where ccw closed rings are treated as subtraction holes.
    """
    out: List[List[str]] = []

    def handle_poly(p: Polygon):
        p = orient(p, sign=-1.0)  # clockwise exterior

        ext_tokens = ring_tokens(list(p.exterior.coords), conus_boundary_line, boundary_tol)
        if ext_tokens:
            out.append(ext_tokens)

        for interior in p.interiors:
            ir = LinearRing(interior.coords)
            if not ir.is_ccw:
                # force ccw for subtraction rings
                coords = list(interior.coords)[::-1]
            else:
                coords = list(interior.coords)
            hole_tokens = ring_tokens(coords, conus_boundary_line, boundary_tol)
            if hole_tokens:
                out.append(hole_tokens)

    if isinstance(geom, Polygon):
        handle_poly(geom)
    elif isinstance(geom, MultiPolygon):
        for p in geom.geoms:
            handle_poly(p)

    return out


def read_best_label(row, fallback_dn: bool = True) -> Optional[str]:
    label = get_scalar(row, ["LABEL", "Label", "label", "PROB", "prob"])
    if label:
        u = label.upper()
        if u in {"SIG", "SIGN"}:
            return "SIGN"
        if re.fullmatch(r"\d{1,2}%", label):
            return f"0.{int(label[:-1]):02d}"
        if re.fullmatch(r"0\.\d{2}", label):
            return label
        if label.upper() in CAT_ORDER:
            return label.upper()

    if fallback_dn and "DN" in row:
        try:
            dn = int(row["DN"])
            if 1 <= dn <= 99:
                return f"0.{dn:02d}"
        except Exception:
            pass

    return None


def read_dt_fields(folder: str) -> Tuple[str, str, str, str, str, str, str]:
    """Return (day, ymd, hhmm, issue, valid, expire, awips_id)."""
    b = os.path.basename(folder.rstrip("/"))
    m = re.search(r"day(\d)otlk_(\d{8})_(\d{4})", b, re.IGNORECASE)
    if not m:
        raise ValueError("Could not parse folder name pattern dayXotlk_YYYYMMDD_HHMM")
    day, ymd, hhmm = m.group(1), m.group(2), m.group(3)

    # Pull ISSUE/VALID/EXPIRE from any shapefile with those fields if possible.
    issue = None
    valid = None
    expire = None
    shp_files = sorted(glob.glob(os.path.join(folder, "*.shp")))
    for shp in shp_files:
        gdf = gpd.read_file(shp)
        if len(gdf) == 0:
            continue
        row = gdf.iloc[0]
        issue = issue or get_scalar(row, ["ISSUE", "Issue", "issue"])
        valid = valid or get_scalar(row, ["VALID", "Valid", "valid"])
        expire = expire or get_scalar(row, ["EXPIRE", "Expire", "expire"])
        if issue and valid and expire:
            break

    if not issue:
        issue = ymd + hhmm
    if not valid:
        valid = ymd + hhmm
    if not expire:
        vdt = datetime.strptime(valid, "%Y%m%d%H%M")
        edt = vdt.replace(hour=12, minute=0)
        if edt <= vdt:
            edt = edt.replace(day=vdt.day + 1)
        expire = edt.strftime("%Y%m%d%H%M")

    awips_id = f"KWNSPTSDY{day}_{ymd}{hhmm}"
    return day, ymd, hhmm, issue, valid, expire, awips_id


def build_prob_section(
    folder: str,
    stem: str,
    min_area_deg2: float,
    conus_boundary_line=None,
    boundary_tol: float = 0.03,
) -> str:
    map_files = {
        "TORNADO": f"{stem}_torn.shp",
        "HAIL": f"{stem}_hail.shp",
        "WIND": f"{stem}_wind.shp",
    }
    sig_files = {
        "TORNADO": f"{stem}_sigtorn.shp",
        "HAIL": f"{stem}_sighail.shp",
        "WIND": f"{stem}_sigwind.shp",
    }

    out_lines = ["PROBABILISTIC OUTLOOK POINTS DAY " + stem.split("day")[1][0], "",]

    for hazard in ["TORNADO", "HAIL", "WIND"]:
        out_lines.append(f"... {hazard} ...")
        out_lines.append("")

        entries: List[Tuple[str, List[str]]] = []

        shp = os.path.join(folder, map_files[hazard])
        if os.path.exists(shp):
            gdf = gpd.read_file(shp)
            for _, row in gdf.iterrows():
                geom = row.geometry
                if is_dummy_geom(geom, min_area_deg2):
                    continue
                label = read_best_label(row)
                if not label or label.upper() in CAT_ORDER or label == "SIGN":
                    continue
                rings = explode_polygon_and_holes(geom, conus_boundary_line, boundary_tol)
                for tokens in rings:
                    if tokens:
                        entries.append((label, tokens))

        sig_shp = os.path.join(folder, sig_files[hazard])
        if os.path.exists(sig_shp):
            gdf = gpd.read_file(sig_shp)
            for _, row in gdf.iterrows():
                geom = row.geometry
                if is_dummy_geom(geom, min_area_deg2):
                    continue
                rings = explode_polygon_and_holes(geom, conus_boundary_line, boundary_tol)
                for tokens in rings:
                    if tokens:
                        entries.append(("SIGN", tokens))

        def prob_key(lbl: str):
            try:
                return PROB_ORDER.index(lbl)
            except ValueError:
                return 999

        entries.sort(key=lambda x: prob_key(x[0]))
        for lbl, tokens in entries:
            out_lines.append(format_coord_block(lbl, tokens, width=7))

        out_lines.append("&&")
        out_lines.append("")

    return "\n".join(out_lines).rstrip() + "\n"


def build_cat_section(
    folder: str,
    stem: str,
    min_area_deg2: float,
    conus_boundary_line=None,
    boundary_tol: float = 0.03,
) -> str:
    cat_shp = os.path.join(folder, f"{stem}_cat.shp")
    out_lines = ["CATEGORICAL OUTLOOK POINTS DAY " + stem.split("day")[1][0], "", "... CATEGORICAL ...", ""]

    if not os.path.exists(cat_shp):
        out_lines.append("&&")
        return "\n".join(out_lines) + "\n"

    gdf = gpd.read_file(cat_shp)
    entries: List[Tuple[str, List[str]]] = []

    for _, row in gdf.iterrows():
        geom = row.geometry
        if is_dummy_geom(geom, min_area_deg2):
            continue
        label = read_best_label(row, fallback_dn=False)
        if not label:
            # DN fallback for some files: 2=TSTM, 3=MRGL, 4=SLGT, ...
            if "DN" in row:
                try:
                    dn = int(row["DN"])
                    idx = dn - 2
                    if 0 <= idx < len(CAT_ORDER):
                        label = CAT_ORDER[idx]
                except Exception:
                    pass
        if label not in CAT_ORDER:
            continue

        rings = explode_polygon_and_holes(geom, conus_boundary_line, boundary_tol)
        for tokens in rings:
            if tokens:
                entries.append((label, tokens))

    entries.sort(key=lambda x: CAT_ORDER.index(x[0]))
    for lbl, tokens in entries:
        out_lines.append(format_coord_block(lbl, tokens, width=7))

    out_lines.append("&&")
    return "\n".join(out_lines) + "\n"


def get_conus_boundary_line(boundary_file: str):
    gdf = gpd.read_file(boundary_file)
    if len(gdf) == 0:
        raise ValueError(f"Boundary file has no rows: {boundary_file}")

    geom = gdf.unary_union
    if isinstance(geom, MultiPolygon):
        # Prefer polygon containing central CONUS anchor point.
        anchor = Point(-98.5, 38.5)
        picked = None
        for p in geom.geoms:
            if p.contains(anchor):
                picked = p
                break
        if picked is None:
            picked = max(list(geom.geoms), key=lambda p: p.area)
        geom = picked
    elif geom.geom_type == "GeometryCollection":
        polys = [g for g in geom.geoms if g.geom_type == "Polygon"]
        if len(polys) == 0:
            raise ValueError(f"No polygon geometry found in boundary file: {boundary_file}")
        geom = max(polys, key=lambda p: p.area)

    if geom.geom_type != "Polygon":
        raise ValueError(f"Expected polygon boundary geometry, got: {geom.geom_type}")

    return geom.boundary


def print_raw_polygon_coords(folder: str):
    shps = sorted(glob.glob(os.path.join(folder, "*.shp")))
    for shp in shps:
        print("\n" + "=" * 90)
        print(f"SHAPEFILE: {os.path.basename(shp)}")
        gdf = gpd.read_file(shp)
        print(f"FEATURES: {len(gdf)}")

        for i, geom in enumerate(gdf.geometry):
            if geom is None or geom.is_empty:
                print(f"  Feature {i}: EMPTY")
                continue

            if isinstance(geom, Polygon):
                polys = [geom]
            elif isinstance(geom, MultiPolygon):
                polys = list(geom.geoms)
            else:
                print(f"  Feature {i}: Unsupported geom type {geom.geom_type}")
                continue

            for j, p in enumerate(polys):
                print(f"\n  Feature {i}, Polygon part {j}, exterior:")
                print(list(p.exterior.coords))
                for k, hole in enumerate(p.interiors):
                    print(f"  Feature {i}, Polygon part {j}, hole {k}:")
                    print(list(hole.coords))


def build_header(day: str, issue: str, valid: str, expire: str, awips_id: str) -> str:
    issue_dt = datetime.strptime(issue, "%Y%m%d%H%M")
    # Keep a lightweight header; users can splice in official narrative manually if needed.
    return (
        f"{awips_id}\n"
        f"\n"
        f"DAY {day} CONVECTIVE OUTLOOK\n"
        f"NWS STORM PREDICTION CENTER NORMAN OK\n"
        f"{issue_dt.strftime('%I%M %p UTC %a %b %d %Y')}\n"
        f"\n"
        f"VALID TIME {valid[6:8]}{valid[8:]}Z - {expire[6:8]}{expire[8:]}Z\n"
        f"\n"
    )


def token_to_xy(token: str) -> Tuple[float, float]:
    lat = 0.01 * int(token[:4])
    lon_code = int(token[4:])
    if lon_code > 6000:
        lon = -0.01 * lon_code
    else:
        lon = (-0.01 * lon_code) - 100.0
    return lon, lat


def parse_generated_point_blocks(txt: str):
    entries = []
    section = None
    current = None

    start_re = re.compile(r"^(SIGN|0\.\d{2}|TSTM|MRGL|SLGT|ENH|MDT|HIGH)\s+((?:\d{8}\s*)+)$")
    cont_re = re.compile(r"^\s{2,}((?:\d{8}\s*)+)$")

    for raw in txt.splitlines():
        line = raw.rstrip("\n")
        up = line.upper().strip()
        if up.startswith("PROBABILISTIC OUTLOOK POINTS"):
            section = "prob"
            current = None
            continue
        if up.startswith("CATEGORICAL OUTLOOK POINTS"):
            section = "cat"
            current = None
            continue
        if up == "&&":
            current = None
            continue
        if section is None:
            continue

        m = start_re.match(line)
        if m:
            label = m.group(1)
            toks = re.findall(r"\d{8}", m.group(2))
            current = {"section": section, "label": label, "tokens": toks}
            entries.append(current)
            continue

        m = cont_re.match(line)
        if m and current is not None:
            current["tokens"].extend(re.findall(r"\d{8}", m.group(1)))

    return entries


def plot_generated_lines(txt: str, title: str, output_png: Optional[str] = None, show: bool = True):
    entries = parse_generated_point_blocks(txt)
    prob = [e for e in entries if e["section"] == "prob"]
    cat = [e for e in entries if e["section"] == "cat"]

    color_map = {
        "0.02": "#fee8c8", "0.05": "#fdbb84", "0.10": "#fc8d59", "0.15": "#ef6548",
        "0.25": "#d7301f", "0.30": "#b30000", "0.35": "#7f0000", "0.45": "#542788",
        "0.60": "#2d004b", "SIGN": "#000000",
        "TSTM": "#55BB55", "MRGL": "#66A366", "SLGT": "#f5d742", "ENH": "#ff8c00",
        "MDT": "#ff00ff", "HIGH": "#ff0000",
    }

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7), sharex=True, sharey=True)

    for ax, group, name in [(ax1, prob, "Probabilistic"), (ax2, cat, "Categorical")]:
        seen = set()
        for e in group:
            coords = [token_to_xy(t) for t in e["tokens"]]
            if len(coords) < 2:
                continue
            x = [c[0] for c in coords]
            y = [c[1] for c in coords]
            lbl = e["label"]
            color = color_map.get(lbl, "#333333")
            legend_label = lbl if lbl not in seen else None
            ax.plot(x, y, color=color, linewidth=1.5, marker='o', markersize=2, label=legend_label)
            seen.add(lbl)

        ax.set_title(name)
        ax.set_xlabel("Longitude")
        ax.grid(True, alpha=0.25)
        if seen:
            ax.legend(loc="best", fontsize=8)

    ax1.set_ylabel("Latitude")
    fig.suptitle(title)
    fig.tight_layout(rect=[0, 0, 1, 0.96])

    if output_png:
        plt.savefig(output_png, dpi=200, bbox_inches="tight")
        print(f"Wrote plot: {output_png}")
    if show:
        plt.show()
    else:
        plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser(description="Reverse engineer SPC outlook point text from SPC shapefile folder.")
    ap.add_argument("shapefileFolder", type=str, help="Folder containing dayXotlk_YYYYMMDD_HHMM-*.shp files")
    ap.add_argument("outputTxt", type=str, help="Output .txt path")
    ap.add_argument("--min-dummy-area", type=float, default=0.01, help="Polygons smaller than this area (deg^2) are treated as no-risk placeholders")
    ap.add_argument("--plot", action="store_true", help="Plot reconstructed linework from generated POINTS blocks")
    ap.add_argument("--plot-output", type=str, default="", help="Optional PNG path to save the plot")
    ap.add_argument("--no-show", action="store_true", help="Do not open an interactive plot window")
    ap.add_argument("--conus-boundary", type=str, default="", help="Optional CONUS polygon boundary file; points tracing this boundary are compressed")
    ap.add_argument("--boundary-tol", type=float, default=0.03, help="Distance threshold in degrees for boundary-point compression")
    ap.add_argument("--print-raw-coords", action="store_true", help="Print raw polygon exterior/hole coordinates from all .shp files in the folder")
    args = ap.parse_args()

    folder = os.path.abspath(args.shapefileFolder)
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"Folder not found: {folder}")

    if args.print_raw_coords:
        print_raw_polygon_coords(folder)

    day, ymd, hhmm, issue, valid, expire, awips_id = read_dt_fields(folder)
    stem = f"day{day}otlk_{ymd}_{hhmm}"

    conus_boundary_line = None
    if args.conus_boundary:
        bpath = os.path.abspath(args.conus_boundary)
        if not os.path.exists(bpath):
            raise FileNotFoundError(f"Boundary file not found: {bpath}")
        conus_boundary_line = get_conus_boundary_line(bpath)

    header = build_header(day, issue, valid, expire, awips_id)
    prob = build_prob_section(folder, stem, args.min_dummy_area, conus_boundary_line, args.boundary_tol)
    cat = build_cat_section(folder, stem, args.min_dummy_area, conus_boundary_line, args.boundary_tol)

    txt = header + prob + "\n" + cat + "\n"

    out_path = os.path.abspath(args.outputTxt)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(txt)

    print(f"Wrote: {out_path}")
    if args.plot:
        png = os.path.abspath(args.plot_output) if args.plot_output else None
        plot_generated_lines(txt, f"Reconstructed SPC POINTS: {stem}", output_png=png, show=not args.no_show)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
