import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform_bounds
import truststore
truststore.inject_into_ssl()
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


def make_session() -> requests.Session:
    s = requests.Session()
    retries = Retry(total=5, backoff_factor=0.6, status_forcelist=[429, 500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retries, pool_connections=20, pool_maxsize=20)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def download_file(url: str, dest: Path, timeout: int = 120) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    head = requests.head(url, timeout=30, allow_redirects=True)
    expected_size = int(head.headers.get("Content-Length", 0) or 0)
    if dest.exists() and expected_size > 0 and dest.stat().st_size == expected_size:
        print(f"[CACHE] {dest.name} ya descargado ({expected_size / 1e6:.2f} MB)")
        return dest

    print(f"[DOWNLOAD] {url} -> {dest}")
    with requests.get(url, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)
    print(f"[OK] {dest.name} ({dest.stat().st_size / 1e6:.2f} MB)")
    return dest


def extract_lpk(lpk_path: Path, extract_dir: Path) -> None:
    extract_dir.mkdir(parents=True, exist_ok=True)
    marker = extract_dir / ".extracted_ok"
    if marker.exists():
        print(f"[CACHE] {lpk_path.name} ya extraído en {extract_dir}")
        return
    print(f"[EXTRACT] {lpk_path.name} -> {extract_dir}")
    res = subprocess.run(
        ["tar", "-xf", str(lpk_path), "-C", str(extract_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Error extrayendo {lpk_path}: {res.stderr}")
    marker.write_text("ok", encoding="utf-8")
    print(f"[OK] Extraído {lpk_path.name}")


def discover_rasters_from_lyr(extract_dir: Path, package_key: str) -> dict[str, Path]:
    mapping: dict[str, Path] = {}
    if package_key == "litio_sur":
        for tif in extract_dir.rglob("BLEND_NONE_NORMAL_probs.tif"):
            mapping["Li_Sur"] = tif
            break
        return mapping

    lyr_dirs = [extract_dir / "v10", extract_dir / "v108"]
    lyr_files: list[Path] = []
    for d in lyr_dirs:
        if d.exists():
            lyr_files = sorted(d.glob("*.lyr"))
            if lyr_files:
                break

    lyr_name_to_id = {
        "arsénico": "As",
        "arsenico": "As",
        "treo": "TREO",
        "uranio": "U",
        "níquel": "Ni",
        "niquel": "Ni",
        "cobalto": "Co",
        "au ird": "Au_IRD",
        "vms": "VMS",
        "iocg": "IOCG",
    }

    for lyr in lyr_files:
        stem = re.sub(r"^\d+", "", lyr.stem).strip().lower()
        mid = lyr_name_to_id.get(stem)
        if not mid:
            continue
        raw_u16 = lyr.read_bytes().decode("utf-16-le", errors="ignore")
        folders = set(re.findall(r"raster_data\d*", raw_u16))
        for folder in folders:
            tif = extract_dir / "commondata" / folder / "BLEND_probs.tif"
            if tif.exists():
                mapping[mid] = tif
                break
    return mapping


def sample_ancash_la_libertad_rasters() -> dict[str, Path]:
    out_dir = config.EXTRACTED_DIR / "ancash_la_libertad"
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {mid: out_dir / f"{mid}_percentiles.tif" for mid in config.ANCASH_LL_MINERAL_IDS}
    if all(p.exists() for p in paths.values()):
        print(f"[CACHE] 5 rasters Áncash–La Libertad ya generados en {out_dir}")
        return paths

    xmin, ymin, xmax, ymax = config.ANCASH_LL_EXTENT_32719
    step = config.ANCASH_LL_STEP_M
    xs = np.arange(xmin + step / 2.0, xmax, step)
    ys = np.arange(ymax - step / 2.0, ymin, -step)  # top-to-bottom rows
    ncols, nrows = len(xs), len(ys)
    print(f"[SAMPLE] Muestreando Áncash–La Libertad ({nrows}x{ncols} = {nrows * ncols:,} pts a {step:.0f}m) desde MapServer/identify...")

    grids = {mid: np.full((nrows, ncols), np.nan, dtype=np.float32) for mid in config.ANCASH_LL_MINERAL_IDS}
    session = make_session()
    id_url = f"{config.IA_MAPSERVER_URL}/identify"
    layers_param = "all:" + ",".join(str(k) for k in config.ANCASH_LL_LAYER_MAP.keys())
    map_ext = f"{xmin},{ymin},{xmax},{ymax}"

    def query_pt(r_i: int, c_i: int, x_val: float, y_val: float):
        params = {
            "geometry": f"{x_val:.2f},{y_val:.2f}",
            "geometryType": "esriGeometryPoint",
            "sr": "32719",
            "layers": layers_param,
            "tolerance": "1",
            "mapExtent": map_ext,
            "imageDisplay": "1000,1000,96",
            "returnGeometry": "false",
            "f": "json",
        }
        resp = session.get(id_url, params=params, timeout=30)
        resp.raise_for_status()
        res_list = resp.json().get("results", [])
        vals = {}
        for item in res_list:
            lid = item.get("layerId")
            mid = config.ANCASH_LL_LAYER_MAP.get(lid)
            if not mid:
                continue
            raw_v = item.get("attributes", {}).get("Classify.Pixel Value")
            if raw_v and raw_v != "NoData":
                try:
                    vals[mid] = float(raw_v)
                except ValueError:
                    pass
        return r_i, c_i, vals

    tasks = [(r_i, c_i, xs[c_i], ys[r_i]) for r_i in range(nrows) for c_i in range(ncols)]
    t0 = time.time()
    done = 0
    with ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(query_pt, r_i, c_i, xv, yv) for r_i, c_i, xv, yv in tasks]
        for fut in as_completed(futs):
            r_i, c_i, vals = fut.result()
            for mid, v in vals.items():
                grids[mid][r_i, c_i] = v
            done += 1
            if done % 500 == 0 or done == len(tasks):
                print(f"  Áncash–La Libertad identify: {done:,}/{len(tasks):,} ({time.time() - t0:.1f}s)")

    # Convert raw RF probabilities to standardized empirical percentiles [0.0, 1.0]
    transform = from_origin(xmin, ymax, step, step)
    for mid, raw_arr in grids.items():
        valid_mask = np.isfinite(raw_arr)
        valid_vals = raw_arr[valid_mask]
        if valid_vals.size == 0:
            raise RuntimeError(f"Sin píxeles válidos para {mid} en Áncash–La Libertad")
        sorted_v = np.sort(valid_vals)
        ranks = np.searchsorted(sorted_v, valid_vals, side="right") / float(valid_vals.size)
        pct_arr = np.full(raw_arr.shape, np.nan, dtype=np.float32)
        pct_arr[valid_mask] = ranks.astype(np.float32)

        tif_p = paths[mid]
        with rasterio.open(
            tif_p,
            "w",
            driver="GTiff",
            height=nrows,
            width=ncols,
            count=1,
            dtype="float32",
            crs="EPSG:32719",
            transform=transform,
            nodata=np.nan,
            compress="lzw",
        ) as dst:
            dst.write(pct_arr, 1)
        print(f"[SAVED] {tif_p.name}: {nrows}x{ncols} | valid={valid_vals.size:,} | raw=[{valid_vals.min():.4f},{valid_vals.max():.4f}] -> pct=[{ranks.min():.4f},{ranks.max():.4f}]")

    return paths


def inspect_raster(uri: Path) -> dict:
    with rasterio.open(uri) as src:
        arr = src.read(1, masked=True)
        valid = arr.compressed()
        valid = valid[np.isfinite(valid)]
        if valid.size == 0:
            raise ValueError(f"Raster sin valores finitos: {uri}")

        res_x, res_y = src.res
        pixel_area_km2 = abs(res_x * res_y) / 1_000_000.0
        b = src.bounds
        wgs84_bounds = transform_bounds(src.crs, "EPSG:4326", b.left, b.bottom, b.right, b.top)
        return {
            "uri": str(uri),
            "crs": src.crs.to_string(),
            "width": int(src.width),
            "height": int(src.height),
            "res_x_m": float(res_x),
            "res_y_m": float(res_y),
            "pixel_area_km2": float(pixel_area_km2),
            "nodata": None if src.nodata is None or (isinstance(src.nodata, float) and np.isnan(src.nodata)) else float(src.nodata),
            "dtype": str(src.dtypes[0]),
            "valid_pixels": int(valid.size),
            "min_val": float(np.min(valid)),
            "max_val": float(np.max(valid)),
            "p50_val": float(np.percentile(valid, 50)),
            "p90_val": float(np.percentile(valid, 90)),
            "bounds_native": [float(b.left), float(b.bottom), float(b.right), float(b.top)],
            "bounds_wgs84": [float(x) for x in wgs84_bounds],
        }


def main() -> None:
    inventory = {"rasters": {}, "packages": {}}
    for pkg_key, pkg in config.LPK_PACKAGES.items():
        lpk_path = config.RAW_DIR / pkg["filename"]
        download_file(pkg["url"], lpk_path)
        extract_lpk(lpk_path, pkg["extract_dir"])
        mapped = discover_rasters_from_lyr(pkg["extract_dir"], pkg_key)
        inventory["packages"][pkg_key] = {k: str(v) for k, v in mapped.items()}
        for mid, tif_path in mapped.items():
            info = inspect_raster(tif_path)
            info["mineral_id"] = mid
            info["package"] = pkg_key
            inventory["rasters"][mid] = info
            print(
                f"[MAPPED] {mid:9s}: {info['width']}x{info['height']} | CRS={info['crs']} | "
                f"res={info['res_x_m']}x{info['res_y_m']}m | val=[{info['min_val']:.4f}, {info['max_val']:.4f}] | "
                f"valid={info['valid_pixels']:,}"
            )

    ancash_ll_paths = sample_ancash_la_libertad_rasters()
    inventory["packages"]["ancash_la_libertad"] = {k: str(v) for k, v in ancash_ll_paths.items()}
    for mid, tif_path in ancash_ll_paths.items():
        info = inspect_raster(tif_path)
        info["mineral_id"] = mid
        info["package"] = "ancash_la_libertad"
        inventory["rasters"][mid] = info
        print(
            f"[MAPPED] {mid:9s}: {info['width']}x{info['height']} | CRS={info['crs']} | "
            f"res={info['res_x_m']}x{info['res_y_m']}m | val=[{info['min_val']:.4f}, {info['max_val']:.4f}] | "
            f"valid={info['valid_pixels']:,}"
        )

    missing = [m for m in config.ALL_MINERAL_IDS if m not in inventory["rasters"]]
    inv_path = config.EXTRACTED_DIR / "raster_inventory.json"
    inv_path.write_text(json.dumps(inventory, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[SAVED] Inventario guardado en {inv_path}")
    if missing:
        print(f"[ERROR] Minerales faltantes: {missing}")
        sys.exit(2)
    print(f"[SUCCESS] Todos los {len(inventory['rasters'])} rasters (3 estudios INGEMMET) mapeados y verificados.")


if __name__ == "__main__":
    main()
