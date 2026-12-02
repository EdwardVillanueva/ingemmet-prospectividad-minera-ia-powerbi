import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import geopandas as gpd
import pandas as pd
from shapely.geometry import MultiPolygon, Point, Polygon
import truststore
truststore.inject_into_ssl()
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


def make_session() -> requests.Session:
    s = requests.Session()
    retries = Retry(
        total=5,
        backoff_factor=1.0,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
    )
    adapter = HTTPAdapter(max_retries=retries, pool_connections=16, pool_maxsize=16)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def esri_geom_to_shapely(geom: dict | None, geom_type: str):
    if not geom:
        return None
    if geom_type == "esriGeometryPoint":
        x, y = geom.get("x"), geom.get("y")
        if x is None or y is None:
            return None
        return Point(x, y)
    if geom_type == "esriGeometryPolygon":
        rings = geom.get("rings") or []
        if not rings:
            return None
        # Classify outer rings (CW in Esri = negative signed area in shoelace, or positive depending on orientation)
        # Shapely polygon from each ring, group holes inside exteriors via area sign
        polys = []
        holes = []
        for r in rings:
            if len(r) < 3:
                continue
            # Signed area: > 0 means CCW, < 0 means CW (Esri exterior rings are CW)
            area2 = sum((r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1]) for i in range(len(r)))
            if area2 <= 0:
                polys.append([r, []])
            else:
                holes.append(r)
        if not polys and holes:
            polys = [[h, []] for h in holes]
            holes = []
        for h in holes:
            hp = Polygon(h)
            placed = False
            for ext in polys:
                if Polygon(ext[0]).contains(hp.representative_point()):
                    ext[1].append(h)
                    placed = True
                    break
            if not placed:
                polys.append([h, []])
        built = [Polygon(ext, hlist).buffer(0) for ext, hlist in polys]
        built = [g for g in built if g and not g.is_empty]
        if not built:
            return None
        return built[0] if len(built) == 1 else MultiPolygon([g for p in built for g in (p.geoms if p.geom_type == "MultiPolygon" else [p])])
    return None


def fetch_chunk_geojson(session: requests.Session, url: str, oids: list[int], out_fields: str, oid_field: str) -> gpd.GeoDataFrame:
    oid_str = ",".join(map(str, oids))
    # Try GeoJSON first (POST avoids URL length limits)
    data = {
        "objectIds": oid_str,
        "outFields": out_fields,
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "geojson",
    }
    r = session.post(f"{url}/query", data=data, timeout=60)
    r.raise_for_status()
    payload = r.json()
    if "features" in payload and "error" not in payload:
        feats = payload["features"]
        if not feats:
            return gpd.GeoDataFrame()
        return gpd.GeoDataFrame.from_features(feats, crs="EPSG:4326")

    # Fallback to Esri JSON
    data["f"] = "json"
    r = session.post(f"{url}/query", data=data, timeout=60)
    r.raise_for_status()
    payload = r.json()
    if "error" in payload:
        raise RuntimeError(f"ArcGIS error: {payload['error']}")
    gtype = payload.get("geometryType", "esriGeometryPolygon")
    rows = []
    geoms = []
    for ft in payload.get("features", []):
        rows.append(ft.get("attributes", {}))
        geoms.append(esri_geom_to_shapely(ft.get("geometry"), gtype))
    if not rows:
        return gpd.GeoDataFrame()
    return gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326")


def fetch_layer_for_bboxes(
    name: str,
    url: str,
    bboxes: list[list[float]],
    out_fields: str,
    where: str = "1=1",
    dedup_col: str = "OBJECTID",
    chunk_size: int = 400,
    max_workers: int = 4,
) -> gpd.GeoDataFrame:
    out_path = config.VECTORS_DIR / f"{name}.gpkg"
    if out_path.exists():
        gdf = gpd.read_file(out_path)
        print(f"[CACHE] {name}.gpkg ya existe ({len(gdf):,} registros)")
        return gdf

    session = make_session()
    all_oids: list[int] = []
    oid_field = "OBJECTID"
    for idx, bb in enumerate(bboxes):
        params = {
            "where": where,
            "geometry": ",".join(map(str, bb)),
            "geometryType": "esriGeometryEnvelope",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "returnIdsOnly": "true",
            "f": "json",
        }
        r = session.get(f"{url}/query", params=params, timeout=60)
        r.raise_for_status()
        res = r.json()
        if "error" in res:
            raise RuntimeError(f"{name} returnIdsOnly error: {res['error']}")
        oid_field = res.get("objectIdFieldName", "OBJECTID")
        oids = res.get("objectIds") or []
        print(f"[IDS] {name} bbox[{idx}]: {len(oids):,} objectIds")
        all_oids.extend(oids)

    unique_oids = sorted(set(all_oids))
    print(f"[FETCH] {name}: descargando {len(unique_oids):,} registros únicos en chunks de {chunk_size}...")
    if not unique_oids:
        return gpd.GeoDataFrame()

    chunks = [unique_oids[i : i + chunk_size] for i in range(0, len(unique_oids), chunk_size)]
    frames: list[gpd.GeoDataFrame] = []
    done = 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = {pool.submit(fetch_chunk_geojson, session, url, ch, out_fields, oid_field): idx for idx, ch in enumerate(chunks)}
        for fut in as_completed(futs):
            gdf_part = fut.result()
            if not gdf_part.empty:
                frames.append(gdf_part)
            done += 1
            if done % 20 == 0 or done == len(chunks):
                print(f"  {name}: {done}/{len(chunks)} chunks ({time.time() - t0:.1f}s)")

    gdf = pd.concat(frames, ignore_index=True)
    gdf = gpd.GeoDataFrame(gdf, geometry="geometry", crs="EPSG:4326")
    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty].copy()
    if dedup_col in gdf.columns:
        gdf = gdf.drop_duplicates(subset=[dedup_col]).reset_index(drop=True)
    gdf.to_file(out_path, driver="GPKG", engine="pyogrio")
    print(f"[SAVED] {name}.gpkg: {len(gdf):,} registros ({out_path.stat().st_size / 1e6:.2f} MB)")
    return gdf


def main() -> None:
    inv = json.loads((config.EXTRACTED_DIR / "raster_inventory.json").read_text(encoding="utf-8"))
    b_franja = inv["rasters"]["Au_IRD"]["bounds_wgs84"]
    b_litio = inv["rasters"]["Li_Sur"]["bounds_wgs84"]
    b_ancash_ll = inv["rasters"]["W_Norte"]["bounds_wgs84"]
    bboxes = [b_franja, b_litio, b_ancash_ll]

    sig_file = config.VECTORS_DIR / ".bboxes_sig.json"
    sig_str = json.dumps(bboxes)
    if not sig_file.exists() or sig_file.read_text(encoding="utf-8") != sig_str:
        for old_gpkg in config.VECTORS_DIR.glob("*.gpkg"):
            old_gpkg.unlink()
        print("[REFRESH] BBOX ampliados (incluye Áncash–La Libertad): refrescando capas vectoriales...")

    dist = fetch_layer_for_bboxes(
        name="distritos",
        url=config.VECTOR_ENDPOINTS["distritos"],
        bboxes=bboxes,
        out_fields="OBJECTID,CD_DIST,NM_DIST,NM_PROV,NM_DEPA,REG_NAT,CAP_DIST,CD_PROV,CD_DEPA",
        dedup_col="CD_DIST",
        chunk_size=300,
    )

    proy = fetch_layer_for_bboxes(
        name="proyectos_mineros",
        url=config.VECTOR_ENDPOINTS["proyectos_mineros"],
        bboxes=bboxes,
        out_fields="OBJECTID,COD_YACMIN,COD_UNICO,UNIDAD,COD_TIPO,ESTADO,CATEGORIA,T_YACIM,ST_YACIM,FRANJAMET,REGION,PROVINCIA,DISTRITO,ELE_PRINC,ELE_ACOMPA,LATITUD,LONGITUD,CARTERA_PROY,INV_2025,INV_2026,EXP_2025,EXP_2026",
        dedup_col="OBJECTID",
        chunk_size=200,
    )

    anp = fetch_layer_for_bboxes(
        name="anp",
        url=config.VECTOR_ENDPOINTS["anp"],
        bboxes=bboxes,
        out_fields="*",
        dedup_col="OBJECTID",
        chunk_size=100,
    )

    anap = fetch_layer_for_bboxes(
        name="anap",
        url=config.VECTOR_ENDPOINTS["anap"],
        bboxes=bboxes,
        out_fields="*",
        dedup_col="OBJECTID",
        chunk_size=100,
    )

    cat = fetch_layer_for_bboxes(
        name="catastro_minero",
        url=config.VECTOR_ENDPOINTS["catastro_minero"],
        bboxes=bboxes,
        out_fields="OBJECTID,CODIGOU,CONCESION,TIT_CONCES,HECTAGIS,ESTADO,D_ESTADO,LEYENDA,ESTADO_MINEM,SUSTANCIA,DEPA,PROVI,DISTRI,FEC_DENU",
        where="LEYENDA <> 'EXTINGUIDO'",
        dedup_col="CODIGOU",
        chunk_size=400,
        max_workers=4,
    )

    sig_file.write_text(sig_str, encoding="utf-8")
    print("\n=== RESUMEN VECTORIAL ===")
    print(f"Distritos        : {len(dist):,}")
    print(f"Proyectos Mineros: {len(proy):,}")
    print(f"ANP              : {len(anp):,}")
    print(f"ANAP             : {len(anap):,}")
    print(f"Catastro (no ext): {len(cat):,}")
    if "LEYENDA" in cat.columns:
        print("Catastro por LEYENDA:\n", cat["LEYENDA"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
