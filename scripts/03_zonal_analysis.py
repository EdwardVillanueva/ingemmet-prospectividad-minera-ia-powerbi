import json
import re
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask, rasterize
from rasterio.transform import xy
from rasterio.warp import Resampling, reproject

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


DEPA_STD_MAP = {
    "AMAZONAS": "Amazonas",
    "ANCASH": "Áncash",
    "APURIMAC": "Apurímac",
    "AREQUIPA": "Arequipa",
    "AYACUCHO": "Ayacucho",
    "CAJAMARCA": "Cajamarca",
    "CALLAO": "Callao",
    "CUSCO": "Cusco",
    "HUANCAVELICA": "Huancavelica",
    "HUANUCO": "Huánuco",
    "ICA": "Ica",
    "JUNIN": "Junín",
    "LA LIBERTAD": "La Libertad",
    "LAMBAYEQUE": "Lambayeque",
    "LIMA": "Lima",
    "LORETO": "Loreto",
    "MADRE DE DIOS": "Madre de Dios",
    "MOQUEGUA": "Moquegua",
    "PASCO": "Pasco",
    "PIURA": "Piura",
    "PUNO": "Puno",
    "SAN MARTIN": "San Martín",
    "TACNA": "Tacna",
    "TUMBES": "Tumbes",
    "UCAYALI": "Ucayali",
}

MACROREGION_MAP = {
    "Áncash": "Norte",
    "La Libertad": "Norte",
    "Cajamarca": "Norte",
    "Lima": "Centro",
    "Callao": "Centro",
    "Ica": "Centro",
    "Huancavelica": "Centro",
    "Huánuco": "Centro",
    "Junín": "Centro",
    "Pasco": "Centro",
    "Arequipa": "Sur",
    "Ayacucho": "Sur",
    "Apurímac": "Sur",
    "Cusco": "Sur",
    "Puno": "Sur",
    "Moquegua": "Sur",
    "Tacna": "Sur",
    "Madre de Dios": "Sur",
}

DEMANDA_TRANSICION_MAP = {
    "Au_IRD": "Alta - Activo Refugio / Metales Preciosos",
    "Co": "Alta - Transición Energética (Baterías)",
    "Ni": "Alta - Transición Energética (Baterías)",
    "TREO": "Alta - Transición Energética (Imanes/Tech)",
    "U": "Alta - Energía Nuclear / Transición",
    "As": "Estratégico / Trazador Metalogenético",
    "VMS": "Alta - Metales Base (Cu, Zn, Pb, Ag, Au)",
    "IOCG": "Alta - Cobre, Oro y Hierro Estratégico",
    "Li_Sur": "Crítico - Electromovilidad y Baterías",
    "W_Norte": "Crítico - Aleaciones Industriales / Defensa",
    "Sn_Norte": "Crítico - Electrónica y Soldadura",
    "Mo_Norte": "Alta - Acero Especial y Transición",
    "Li_Norte": "Crítico - Electromovilidad y Baterías",
    "Cu_Norte": "Alta - Electrificación y Cobre Estratégico",
}

MINERAL_ORDER = {mid: i + 1 for i, mid in enumerate(config.ALL_MINERAL_IDS)}

ELEMENT_MAP = {
    "Cu": "Cobre",
    "Au": "Oro",
    "Ag": "Plata",
    "Zn": "Zinc",
    "Pb": "Plomo",
    "Fe": "Hierro",
    "Mo": "Molibdeno",
    "W": "Tungsteno",
    "Sn": "Estaño",
    "Li": "Litio",
    "Co": "Cobalto",
    "Ni": "Níquel",
    "U": "Uranio",
    "As": "Arsénico",
    "Sb": "Antimonio",
    "Bi": "Bismuto",
    "Mn": "Manganeso",
    "Hg": "Mercurio",
    "REE": "Tierras Raras",
}

LOWER_CONNECTORS = {"de", "del", "la", "las", "los", "y", "e", "en", "a", "al", "con", "por", "para"}
ROMAN_RE = re.compile(r"^(?:M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3}))$", re.I)
CORP_SUFFIX_MAP = {
    "S.A.": "S.A.",
    "SA": "S.A.",
    "S.A.C.": "S.A.C.",
    "SAC": "S.A.C.",
    "S.A.A.": "S.A.A.",
    "SAA": "S.A.A.",
    "S.R.L.": "S.R.L.",
    "SRL": "S.R.L.",
    "E.I.R.L.": "E.I.R.L.",
    "EIRL": "E.I.R.L.",
    "S.M.R.L.": "S.M.R.L.",
    "SMRL": "S.M.R.L.",
    "LTDA": "Ltda.",
    "CORP": "Corp.",
    "INC": "Inc.",
}

SPANISH_ACCENT_FIX = {
    "compania": "Compañía",
    "caraveli": "Caravelí",
    "antioquia": "Antioquía",
    "rio": "Río",
    "martin": "Martín",
    "andres": "Andrés",
    "jose": "José",
    "maria": "María",
    "jesus": "Jesús",
    "peru": "Perú",
    "mineria": "Minería",
    "exploracion": "Exploración",
    "union": "Unión",
    "caceres": "Cáceres",
    "canete": "Cañete",
    "cañete": "Cañete",
    "ancash": "Áncash",
    "apurimac": "Apurímac",
    "huanuco": "Huánuco",
    "junin": "Junín",
    "nunoa": "Ñuñoa",
    "nuñoa": "Ñuñoa",
    "ocana": "Ocaña",
    "ocaña": "Ocaña",
    "chaparra": "Cháparra",
    "camana": "Camaná",
    "huarochiri": "Huarochirí",
    "mariscal": "Mariscal",
    "santa": "Santa",
    "lucia": "Lucía",
    "ines": "Inés",
    "leon": "León",
    "angel": "Ángel",
    "raul": "Raúl",
    "cesar": "César",
    "victor": "Víctor",
    "hector": "Héctor",
    "oscar": "Óscar",
    "tomas": "Tomás",
    "nicolas": "Nicolás",
    "ramon": "Ramón",
    "simon": "Simón",
    "felix": "Félix",
    "elias": "Elías",
    "natividad": "Natividad",
    "concepcion": "Concepción",
    "asuncion": "Asunción",
    "encarnacion": "Encarnación",
}

PUBLIC_ENTITY_RE = re.compile(
    r"\b(MINISTERIO|GOBIERNO|MUNICIPALIDAD|PROVIAS|INGEMMET|SEDAPAL|ELECTRO|PETROPERU|AUTORIDAD|INSTITUTO|PROYECTO ESPECIAL|FUERZA AEREA|EJERCITO|MARINA DE GUERRA)\b",
    re.I,
)
COMPANY_RE = re.compile(
    r"(\bS\.?A\.?C\.?\b|\bS\.?A\.?A\.?\b|\bS\.?A\.?\b|\bS\.?R\.?L\.?\b|\bE\.?I\.?R\.?L\.?\b|\bS\.?M\.?R\.?L\.?\b|\bMINERA\b|\bMINING\b|\bRESOURCES\b|\bMETALS\b|\bCOMPANIA\b|\bCOMPAÑIA\b|\bCORPORACION\b|\bINVERSIONES\b|\bEXPLORACIONES\b|\bGROUP\b|\bPERU\b)",
    re.I,
)

ESTADO_PROY_MAP = {
    "Exploracion": "Exploración",
    "ExploracionAvz": "Exploración Avanzada",
    "Produccion": "Producción",
    "Activa": "Operación Activa",
    "Desarrollo": "En Desarrollo",
    "Factibilidad": "Factibilidad",
    "Paralizado": "Paralizado",
    "Inactivo": "Inactivo",
    "Abandonada": "Abandonada",
}

ETAPA_INVERSION_MAP = {
    "Producción": "En Producción",
    "Operación Activa": "En Producción",
    "En Desarrollo": "Construcción / Factibilidad",
    "Factibilidad": "Construcción / Factibilidad",
    "Exploración Avanzada": "Exploración Activa",
    "Exploración": "Exploración Activa",
    "Paralizado": "Paralizado / Inactivo",
    "Inactivo": "Paralizado / Inactivo",
    "Abandonada": "Paralizado / Inactivo",
    "Sin Estado": "Sin Estado",
}

ESTADO_CATASTRO_MAP = {
    "TITULADO": "Titulado",
    "TRAMITE": "En Trámite",
    "OTROS": "Otros Derechos",
    "BLOQUEADO": "Bloqueado",
}

SUSTANCIA_MAP = {
    "M": "Metálica",
    "N": "No Metálica",
}


def standardize_depa(raw: str) -> str:
    clean = re.sub(r"\s+", " ", str(raw or "")).strip().upper()
    return DEPA_STD_MAP.get(clean, clean.title() if clean else "No Especificado")


def format_peru_name(raw: str, is_company: bool = False) -> str:
    txt = re.sub(r"\s+", " ", str(raw or "")).strip()
    if not txt:
        return ""
    tokens = txt.split(" ")
    out = []
    for idx, tok in enumerate(tokens):
        clean_t = tok.strip()
        up = clean_t.upper()
        low = clean_t.lower()
        # Preserve corporate suffixes
        if is_company and up in CORP_SUFFIX_MAP:
            out.append(CORP_SUFFIX_MAP[up])
            continue
        # Preserve Roman numerals (e.g. II, III, IV) if not first word or if clearly Roman > 1 char
        if len(clean_t) >= 2 and ROMAN_RE.match(clean_t) and up not in {"DE", "DEL", "LA", "LAS", "LOS", "EL", "MI", "DI"}:
            out.append(up)
            continue
        # Handle hyphenated tokens
        if "-" in clean_t:
            parts = [format_peru_name(p, is_company=is_company) for p in clean_t.split("-")]
            out.append("-".join(parts))
            continue
        # Spanish accent corrections
        if low in SPANISH_ACCENT_FIX:
            word = SPANISH_ACCENT_FIX[low]
            if idx > 0 and low in LOWER_CONNECTORS:
                word = low
            out.append(word)
            continue
        # Connectors in middle
        if idx > 0 and low in LOWER_CONNECTORS:
            out.append(low)
            continue
        out.append(clean_t.capitalize())
    return " ".join(out)


def translate_elements(raw: str) -> str:
    txt = str(raw or "").strip()
    if not txt or txt in {"No Especificado", "Ninguno"}:
        return txt or "No Especificado"
    parts = [p.strip() for p in re.split(r"[,;/]+", txt) if p.strip()]
    translated = [ELEMENT_MAP.get(p, ELEMENT_MAP.get(p.capitalize(), p)) for p in parts]
    # Deduplicate preserving order
    seen = []
    for x in translated:
        if x not in seen:
            seen.append(x)
    return ", ".join(seen)


def classify_titular(name: str) -> str:
    if not name or name == "Sin Titular Registrado":
        return "Persona Natural / Otros"
    if PUBLIC_ENTITY_RE.search(name):
        return "Entidad Pública / Infraestructura"
    if COMPANY_RE.search(name):
        return "Empresa Minera / Corporativo"
    return "Persona Natural / Otros"


def classify_score(val: float) -> str:
    if val >= config.EXTREMA:
        return "Extrema (95–100%)"
    if val >= config.MUY_ALTA:
        return "Muy Alta (90–95%)"
    if val >= config.ALTA:
        return "Alta (85–90%)"
    if val >= 0.75:
        return "Media-Alta (75–85%)"
    if val >= 0.60:
        return "Media (60–75%)"
    return "Baja (<60%)"


def save_table(df: pd.DataFrame, name: str) -> None:
    csv_path = config.OUTPUT_DIR / f"{name}.csv"
    pq_path = config.PARQUET_DIR / f"{name}.parquet"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    df.to_parquet(pq_path, index=False)
    print(f"[EXPORT] {name}: {len(df):,} filas | CSV={csv_path.stat().st_size / 1e6:.2f} MB")


def load_raster_array(uri: str, ref_meta: dict | None = None):
    with rasterio.open(uri) as src:
        arr = src.read(1).astype(np.float32)
        nodata = src.nodata
        mask = np.zeros(arr.shape, dtype=bool)
        if nodata is not None and not (isinstance(nodata, float) and np.isnan(nodata)):
            mask |= np.isclose(arr, nodata)
        mask |= ~np.isfinite(arr)
        arr[mask] = np.nan

        if ref_meta is not None and (
            src.crs != ref_meta["crs"]
            or src.transform != ref_meta["transform"]
            or src.shape != ref_meta["shape"]
        ):
            dst = np.full(ref_meta["shape"], np.nan, dtype=np.float32)
            reproject(
                source=arr,
                destination=dst,
                src_transform=src.transform,
                src_crs=src.crs,
                src_nodata=np.nan,
                dst_transform=ref_meta["transform"],
                dst_crs=ref_meta["crs"],
                dst_nodata=np.nan,
                resampling=Resampling.bilinear,
            )
            return dst, ref_meta

        meta = {
            "crs": src.crs,
            "transform": src.transform,
            "shape": src.shape,
            "res": src.res,
            "pixel_area_km2": abs(src.res[0] * src.res[1]) / 1_000_000.0,
            "bounds": src.bounds,
        }
        return arr, meta


def main() -> None:
    t_start = time.time()
    inv = json.loads((config.EXTRACTED_DIR / "raster_inventory.json").read_text(encoding="utf-8"))

    # 1. Load & standardize vectors
    print("[LOAD] Cargando y estandarizando capas vectoriales...")
    dist_wgs = gpd.read_file(config.VECTORS_DIR / "distritos.gpkg")
    dist_wgs["CD_DIST"] = dist_wgs["CD_DIST"].astype(str).str.zfill(6)
    dist_wgs["DEPA_STD"] = dist_wgs["NM_DEPA"].map(standardize_depa)
    dist_wgs["PROV_STD"] = dist_wgs["NM_PROV"].map(lambda x: format_peru_name(x, is_company=False))
    dist_wgs["DIST_STD"] = dist_wgs["NM_DIST"].map(lambda x: format_peru_name(x, is_company=False))
    dist_wgs = dist_wgs.drop_duplicates(subset=["CD_DIST"]).reset_index(drop=True)
    dist_wgs["dist_idx"] = np.arange(len(dist_wgs), dtype=np.int32)

    cat_wgs = gpd.read_file(config.VECTORS_DIR / "catastro_minero.gpkg")
    anp_wgs = gpd.read_file(config.VECTORS_DIR / "anp.gpkg")
    anap_wgs = gpd.read_file(config.VECTORS_DIR / "anap.gpkg")
    proy_wgs = gpd.read_file(config.VECTORS_DIR / "proyectos_mineros.gpkg")

    anp_all_wgs = gpd.GeoDataFrame(
        pd.concat([anp_wgs[["geometry"]], anap_wgs[["geometry"]]], ignore_index=True),
        geometry="geometry",
        crs="EPSG:4326",
    )

    # 2. Load all 14 rasters aligned per study group
    print("[LOAD] Cargando los 14 rasters (3 estudios INGEMMET)...")
    franja_arrays: dict[str, np.ndarray] = {}
    franja_meta = None
    for mid in config.FRANJA_MINERAL_IDS:
        arr, meta = load_raster_array(inv["rasters"][mid]["uri"], ref_meta=franja_meta)
        if franja_meta is None:
            franja_meta = meta
        franja_arrays[mid] = arr

    li_arr, li_meta = load_raster_array(inv["rasters"]["Li_Sur"]["uri"])

    ancash_ll_arrays: dict[str, np.ndarray] = {}
    ancash_ll_meta = None
    for mid in config.ANCASH_LL_MINERAL_IDS:
        arr, meta = load_raster_array(inv["rasters"][mid]["uri"], ref_meta=ancash_ll_meta)
        if ancash_ll_meta is None:
            ancash_ll_meta = meta
        ancash_ll_arrays[mid] = arr

    all_rasters = {**franja_arrays, "Li_Sur": li_arr, **ancash_ll_arrays}

    # 3. Rasterize district IDs, Catastro mask, and ANP mask onto all 3 grid contexts
    grid_contexts = {}
    for gname, meta in [("franja", franja_meta), ("litio", li_meta), ("ancash_ll", ancash_ll_meta)]:
        t0 = time.time()
        crs = meta["crs"]
        shape = meta["shape"]
        transform = meta["transform"]

        dist_proj = dist_wgs.to_crs(crs)
        cat_proj = cat_wgs.to_crs(crs)
        anp_proj = anp_all_wgs.to_crs(crs)

        dist_grid = rasterize(
            ((geom, int(idx)) for geom, idx in zip(dist_proj.geometry, dist_proj["dist_idx"]) if geom is not None and not geom.is_empty),
            out_shape=shape,
            transform=transform,
            fill=-1,
            dtype=np.int32,
        )
        mask_conc = rasterize(
            ((geom, 1) for geom in cat_proj.geometry if geom is not None and not geom.is_empty),
            out_shape=shape,
            transform=transform,
            fill=0,
            dtype=np.uint8,
        ).astype(bool)
        mask_anp = rasterize(
            ((geom, 1) for geom in anp_proj.geometry if geom is not None and not geom.is_empty),
            out_shape=shape,
            transform=transform,
            fill=0,
            dtype=np.uint8,
        ).astype(bool)

        grid_contexts[gname] = {
            "meta": meta,
            "dist_grid": dist_grid,
            "mask_conc": mask_conc,
            "mask_anp": mask_anp,
            "dist_proj": dist_proj,
            "cat_proj": cat_proj,
        }
        print(f"[RASTERIZE] {gname:10s} listo en {time.time() - t0:.1f}s | CRS={crs.to_string()} | px={meta['pixel_area_km2']:.4f} km²")

    def mineral_group(mid: str) -> str:
        if mid == "Li_Sur":
            return "litio"
        if mid in config.ANCASH_LL_MINERAL_IDS:
            return "ancash_ll"
        return "franja"

    # 4. Dim_Mineral (14 standardized minerals)
    dim_mineral = pd.DataFrame([
        {
            "Mineral_ID": mid,
            "Nombre_Mineral": config.MINERALS[mid]["Nombre_Mineral"],
            "Nombre_Corto": config.MINERALS[mid]["Nombre_Corto"],
            "Categoria": config.MINERALS[mid]["Categoria"],
            "Alcance_Geografico": config.MINERALS[mid]["Alcance_Geografico"],
            "Algoritmo": config.MINERALS[mid]["Algoritmo"],
            "Demanda_Transicion": DEMANDA_TRANSICION_MAP[mid],
            "Orden_Mineral": MINERAL_ORDER[mid],
            "Descripcion": config.MINERALS[mid]["Descripcion"],
        }
        for mid in config.ALL_MINERAL_IDS
    ])
    save_table(dim_mineral, "Dim_Mineral")

    # 5. Pre-evaluate Proyectos Mineros across all 14 models
    proy_clean = proy_wgs.copy()
    proy_clean["Latitud"] = proy_clean.geometry.y.round(6)
    proy_clean["Longitud"] = proy_clean.geometry.x.round(6)
    proy_joined = gpd.sjoin(
        proy_clean,
        dist_wgs[["CD_DIST", "DEPA_STD", "PROV_STD", "DIST_STD", "geometry"]],
        how="left",
        predicate="within",
    )

    proy_scores: dict[str, list[float]] = {mid: [] for mid in config.ALL_MINERAL_IDS}
    for mid in config.ALL_MINERAL_IDS:
        ctx = grid_contexts[mineral_group(mid)]
        meta = ctx["meta"]
        arr = all_rasters[mid]
        tf_inv = ~meta["transform"]
        H_g, W_g = meta["shape"]
        pts_proj = proy_joined.to_crs(meta["crs"]).geometry
        for pt in pts_proj:
            if pt is None or pt.is_empty:
                proy_scores[mid].append(np.nan)
                continue
            col_f, row_f = tf_inv * (pt.x, pt.y)
            r_i, c_i = int(np.floor(row_f)), int(np.floor(col_f))
            if 0 <= r_i < H_g and 0 <= c_i < W_g:
                val = float(arr[r_i, c_i])
                proy_scores[mid].append(round(val, 4) if np.isfinite(val) else np.nan)
            else:
                proy_scores[mid].append(np.nan)

    inv25 = pd.to_numeric(proy_joined["INV_2025"], errors="coerce").fillna(0.0)
    inv26 = pd.to_numeric(proy_joined["INV_2026"], errors="coerce").fillna(0.0)
    exp25 = pd.to_numeric(proy_joined["EXP_2025"], errors="coerce").fillna(0.0)
    exp26 = pd.to_numeric(proy_joined["EXP_2026"], errors="coerce").fillna(0.0)

    def clean_str_col(s: pd.Series, default: str = "No Especificado") -> pd.Series:
        return s.fillna("").astype(str).str.strip().replace({"": default, "None": default, "nan": default})

    estado_raw = clean_str_col(proy_joined["ESTADO"], "Sin Estado")
    estado_clean = estado_raw.map(lambda x: ESTADO_PROY_MAP.get(x, x))
    etapa_inv = estado_clean.map(lambda x: ETAPA_INVERSION_MAP.get(x, "Sin Estado"))
    elem_raw = clean_str_col(proy_joined["ELE_PRINC"], "No Especificado")
    metales_clean = elem_raw.map(translate_elements)

    proy_df = pd.DataFrame({
        "COD_YACMIN": pd.to_numeric(proy_joined["COD_YACMIN"], errors="coerce").fillna(proy_joined["OBJECTID"]).astype(int),
        "Unidad": clean_str_col(proy_joined["UNIDAD"], "Sin Nombre").map(lambda x: format_peru_name(x, is_company=False)),
        "Tipo_Registro": clean_str_col(proy_joined["COD_TIPO"], "Proyecto"),
        "Estado_Proyecto": estado_clean,
        "Etapa_Inversion": etapa_inv,
        "Categoria": clean_str_col(proy_joined["CATEGORIA"], "No Especificado"),
        "Tipo_Yacimiento": clean_str_col(proy_joined["ST_YACIM"], "No Especificado"),
        "Franja_Metalogenetica": clean_str_col(proy_joined["FRANJAMET"], "No Especificado"),
        "UBIGEO": proy_joined["CD_DIST"].fillna("").astype(str).str.zfill(6),
        "Departamento": proy_joined["DEPA_STD"].fillna("No Especificado").astype(str),
        "Provincia": proy_joined["PROV_STD"].fillna("No Especificado").astype(str),
        "Distrito": proy_joined["DIST_STD"].fillna("No Especificado").astype(str),
        "Elemento_Principal": elem_raw,
        "Metales_Principales": metales_clean,
        "Elementos_Acompanantes": clean_str_col(proy_joined["ELE_ACOMPA"], "Ninguno").map(translate_elements),
        "Cartera_Proy": clean_str_col(proy_joined["CARTERA_PROY"], "Sin Cartera"),
        "Inv_2025_MUSD": inv25.round(2),
        "Inv_2026_MUSD": inv26.round(2),
        "Inversion_25_26_MUSD": (inv25 + inv26).round(2),
        "Exp_2025_MUSD": exp25.round(2),
        "Exp_2026_MUSD": exp26.round(2),
        "Exploracion_25_26_MUSD": (exp25 + exp26).round(2),
        "Latitud": proy_joined["Latitud"].to_numpy(),
        "Longitud": proy_joined["Longitud"].to_numpy(),
    })

    for mid in config.ALL_MINERAL_IDS:
        proy_df[f"Score_{mid}"] = proy_scores[mid]

    score_cols = [f"Score_{mid}" for mid in config.ALL_MINERAL_IDS]
    mat_p = proy_df[score_cols].to_numpy(dtype=float)
    has_any = np.any(np.isfinite(mat_p), axis=1)
    proy_df = proy_df[has_any].reset_index(drop=True)
    mat_p = proy_df[score_cols].to_numpy(dtype=float)
    max_vals = np.nanmax(mat_p, axis=1)
    dom_i = np.nanargmax(np.where(np.isfinite(mat_p), mat_p, -1.0), axis=1)
    dom_ids = [config.ALL_MINERAL_IDS[i] for i in dom_i]
    proy_df["Max_Score_IA"] = np.round(max_vals, 4)
    proy_df["Mineral_IA_Dominante"] = dom_ids
    proy_df["Mineral_IA_Nombre"] = [config.MINERALS[m]["Nombre_Corto"] for m in dom_ids]
    proy_df["En_Anomalia_P90"] = np.where(max_vals >= config.MUY_ALTA, "Sí", "No")

    proy_counts_by_ubigeo = proy_df.groupby("UBIGEO")["COD_YACMIN"].nunique().to_dict()

    # 6. Fact_Prospectividad_Distrito + Fact_Oportunidad_Territorial (across all 14 models!)
    print("[ANALYZE] Calculando estadísticas zonales, partición P90 e IOI para los 14 modelos...")
    fact_dist_rows = []
    fact_opor_rows = []
    valid_dist_indices = set()
    studies_by_depa: dict[str, set[str]] = {}
    minerals_by_depa: dict[str, set[str]] = {}

    idx_to_ubigeo = dist_wgs["CD_DIST"].to_numpy()
    idx_to_depa = dist_wgs["DEPA_STD"].to_numpy()

    for mid in config.ALL_MINERAL_IDS:
        gname = mineral_group(mid)
        ctx = grid_contexts[gname]
        arr = all_rasters[mid]
        px_km2 = ctx["meta"]["pixel_area_km2"]
        dist_grid = ctx["dist_grid"]
        mask_conc = ctx["mask_conc"]
        mask_anp = ctx["mask_anp"]

        valid = np.isfinite(arr) & (dist_grid >= 0)
        d_idx = dist_grid[valid]
        vals = arr[valid]
        c_vals = mask_conc[valid]
        a_vals = mask_anp[valid]

        valid_dist_indices.update(np.unique(d_idx).tolist())

        df_px = pd.DataFrame({
            "dist_idx": d_idx,
            "val": vals,
            "conc": c_vals,
            "anp": a_vals,
        })

        df_px["is_alta"] = df_px["val"] >= config.ALTA
        df_px["is_muy_alta"] = df_px["val"] >= config.MUY_ALTA
        df_px["is_extrema"] = df_px["val"] >= config.EXTREMA
        df_px["p90_libre"] = df_px["is_muy_alta"] & (~df_px["conc"]) & (~df_px["anp"])
        df_px["p90_conc"] = df_px["is_muy_alta"] & df_px["conc"]
        df_px["p90_anp"] = df_px["is_muy_alta"] & (~df_px["conc"]) & df_px["anp"]

        grouped = df_px.groupby("dist_idx", sort=True)["val"]
        stats = grouped.agg(
            Pixel_Count="count",
            Percentil_Promedio="mean",
            Percentil_Mediana="median",
            Percentil_P90=lambda s: float(np.percentile(s, 90)),
            Percentil_Max="max",
        ).reset_index()

        sum_cols = ["is_alta", "is_muy_alta", "is_extrema", "p90_libre", "p90_conc", "p90_anp"]
        thresh = df_px.groupby("dist_idx", sort=True)[sum_cols].sum().reset_index()
        stats = stats.merge(thresh, on="dist_idx", how="left")

        scope_label = config.MINERALS[mid]["Alcance_Geografico"]
        for row in stats.itertuples(index=False):
            ubigeo = idx_to_ubigeo[row.dist_idx]
            depa = idx_to_depa[row.dist_idx]
            studies_by_depa.setdefault(depa, set()).add(scope_label)
            minerals_by_depa.setdefault(depa, set()).add(mid)

            area_eval = float(row.Pixel_Count * px_km2)
            area_alta = float(row.is_alta * px_km2)
            area_muy_alta = float(row.is_muy_alta * px_km2)
            area_extrema = float(row.is_extrema * px_km2)
            area_p90_libre = float(row.p90_libre * px_km2)
            area_p90_conc = float(row.p90_conc * px_km2)
            area_p90_anp = float(row.p90_anp * px_km2)
            pct_muy_alto = (area_muy_alta / area_eval) if area_eval > 0 else 0.0
            pct_p90_libre = (area_p90_libre / area_muy_alta) if area_muy_alta > 0 else 0.0

            fact_dist_rows.append({
                "UBIGEO": ubigeo,
                "Mineral_ID": mid,
                "Pixel_Count": int(row.Pixel_Count),
                "Area_Evaluada_km2": round(area_eval, 4),
                "Percentil_Promedio": round(float(row.Percentil_Promedio), 6),
                "Percentil_Mediana": round(float(row.Percentil_Mediana), 6),
                "Percentil_P90": round(float(row.Percentil_P90), 6),
                "Percentil_Max": round(float(row.Percentil_Max), 6),
                "Area_Alta_km2": round(area_alta, 4),
                "Area_Muy_Alta_km2": round(area_muy_alta, 4),
                "Area_Extrema_km2": round(area_extrema, 4),
                "Area_P90_Libre_km2": round(area_p90_libre, 4),
                "Area_P90_Concesionada_km2": round(area_p90_conc, 4),
                "Area_P90_ANP_km2": round(area_p90_anp, 4),
                "Pct_Distrito_Muy_Alto": round(pct_muy_alto, 6),
                "Pct_P90_Libre": round(pct_p90_libre, 6),
                "Clase_Predominante": classify_score(float(row.Percentil_P90)),
            })

        df_px["Departamento"] = idx_to_depa[df_px["dist_idx"].to_numpy()]
        for umb_label, umb_val in [("Muy Alta (>=0.90)", config.MUY_ALTA), ("Alta (>=0.85)", config.ALTA)]:
            sub = df_px[df_px["val"] >= umb_val]
            if sub.empty:
                continue
            sub = sub.copy()
            sub["b_conc_only"] = sub["conc"] & (~sub["anp"])
            sub["b_conc_anp"] = sub["conc"] & sub["anp"]
            sub["b_anp_only"] = (~sub["conc"]) & sub["anp"]
            sub["b_libre"] = (~sub["conc"]) & (~sub["anp"])

            agg_dep = sub.groupby("Departamento", sort=True)[
                ["b_conc_only", "b_conc_anp", "b_anp_only", "b_libre"]
            ].sum().reset_index()

            for r in agg_dep.itertuples(index=False):
                c_only = float(r.b_conc_only * px_km2)
                c_anp = float(r.b_conc_anp * px_km2)
                a_only = float(r.b_anp_only * px_km2)
                libre = float(r.b_libre * px_km2)
                tot = c_only + c_anp + a_only + libre
                fact_opor_rows.append({
                    "Departamento": r.Departamento,
                    "Mineral_ID": mid,
                    "Umbral": umb_label,
                    "Area_Total_Zona_km2": round(tot, 4),
                    "Area_Concesionada_Vigente_km2": round(c_only, 4),
                    "Area_Concesion_Y_ANP_km2": round(c_anp, 4),
                    "Area_ANP_Restringida_Sin_Concesion_km2": round(a_only, 4),
                    "Area_Libre_Oportunidad_km2": round(libre, 4),
                    "Pct_Libre": round(libre / tot, 6) if tot > 0 else 0.0,
                    "Pct_Concesionado": round((c_only + c_anp) / tot, 6) if tot > 0 else 0.0,
                    "Pct_Restringido_ANP": round((a_only + c_anp) / tot, 6) if tot > 0 else 0.0,
                })

    fact_dist = pd.DataFrame(fact_dist_rows)

    min_p90_counts = (
        fact_dist[fact_dist["Area_Muy_Alta_km2"] > 0]
        .groupby("UBIGEO")["Mineral_ID"]
        .nunique()
        .to_dict()
    )
    fact_dist["Proyectos_Activos_Distrito"] = fact_dist["UBIGEO"].map(lambda u: int(proy_counts_by_ubigeo.get(u, 0)))
    fact_dist["Minerales_P90_En_Distrito"] = fact_dist["UBIGEO"].map(lambda u: int(min_p90_counts.get(u, 0)))

    def classify_exploration(r) -> str:
        tot = r["Area_Muy_Alta_km2"]
        if tot <= 0:
            return "Sin Anomalía P90"
        if (r["Area_P90_ANP_km2"] / tot) >= 0.50:
            return "Restringida (ANP/ANAP)"
        if r["Area_P90_Libre_km2"] >= 5.0 and r["Proyectos_Activos_Distrito"] == 0:
            return "Greenfield Prioritario"
        if r["Area_P90_Libre_km2"] >= 2.0 and r["Proyectos_Activos_Distrito"] > 0:
            return "Expansión Brownfield"
        if r["Pct_P90_Libre"] < 0.20:
            return "Zona Consolidada / Competida"
        return "Oportunidad Secundaria"

    fact_dist["Clasificacion_Exploracion"] = fact_dist.apply(classify_exploration, axis=1)

    ioi_series = np.zeros(len(fact_dist), dtype=float)
    for mid in config.ALL_MINERAL_IDS:
        mask_m = (fact_dist["Mineral_ID"] == mid) & (fact_dist["Area_Muy_Alta_km2"] > 0)
        if not mask_m.any():
            continue
        sub_m = fact_dist.loc[mask_m]
        log_libre = np.log1p(sub_m["Area_P90_Libre_km2"].to_numpy())
        max_log = float(np.max(log_libre)) if np.max(log_libre) > 0 else 1.0
        s_area = log_libre / max_log
        s_geol = np.clip((sub_m["Percentil_Max"].to_numpy() - 0.85) / 0.15, 0.0, 1.0)
        s_open = np.clip(sub_m["Pct_P90_Libre"].to_numpy(), 0.0, 1.0)
        s_poly = np.clip(sub_m["Minerales_P90_En_Distrito"].to_numpy() / 5.0, 0.0, 1.0)
        score = 100.0 * (0.40 * s_area + 0.30 * s_geol + 0.20 * s_open + 0.10 * s_poly)
        ioi_series[mask_m.to_numpy()] = np.round(score, 1)

    fact_dist["Indice_Oportunidad_Inversion"] = ioi_series

    fact_opor = pd.DataFrame(fact_opor_rows)
    save_table(fact_dist, "Fact_Prospectividad_Distrito")
    save_table(fact_opor, "Fact_Oportunidad_Territorial")

    # 7. Dim_Distrito + Dim_Departamento (accented & standardized)
    dist_eval = dist_wgs[dist_wgs["dist_idx"].isin(valid_dist_indices)].copy()
    dist_utm = dist_eval.to_crs("EPSG:32718")
    dist_eval["Area_Distrito_km2"] = (dist_utm.geometry.area / 1_000_000.0).round(4)
    rep_pts = dist_eval.geometry.representative_point()
    dist_eval["Latitud"] = rep_pts.y.round(6)
    dist_eval["Longitud"] = rep_pts.x.round(6)

    dist_completo = dist_eval["DIST_STD"] + " — " + dist_eval["DEPA_STD"]
    dim_distrito = pd.DataFrame({
        "UBIGEO": dist_eval["CD_DIST"],
        "Departamento": dist_eval["DEPA_STD"],
        "Provincia": dist_eval["PROV_STD"],
        "Distrito": dist_eval["DIST_STD"],
        "Distrito_Completo": dist_completo,
        "Region_Natural": dist_eval["REG_NAT"].astype(str).str.strip().str.title(),
        "Area_Distrito_km2": dist_eval["Area_Distrito_km2"],
        "Latitud": dist_eval["Latitud"],
        "Longitud": dist_eval["Longitud"],
    }).sort_values("UBIGEO").reset_index(drop=True)
    save_table(dim_distrito, "Dim_Distrito")

    dep_diss = dist_eval.dissolve(by="DEPA_STD", as_index=False)
    dep_pts = dep_diss.geometry.representative_point()
    dim_departamento = pd.DataFrame({
        "Departamento": dep_diss["DEPA_STD"],
        "Macroregion": dep_diss["DEPA_STD"].map(lambda d: MACROREGION_MAP.get(d, "Otros")),
        "Estudios_IA_Cubiertos": dep_diss["DEPA_STD"].map(
            lambda d: " + ".join(sorted(studies_by_depa.get(d, set())))
        ),
        "Total_Minerales_Evaluados": dep_diss["DEPA_STD"].map(
            lambda d: len(minerals_by_depa.get(d, set()))
        ),
        "Latitud": dep_pts.y.round(6),
        "Longitud": dep_pts.x.round(6),
    }).sort_values("Departamento").reset_index(drop=True)
    save_table(dim_departamento, "Dim_Departamento")

    # Save Fact_Proyectos_Mineros (linked to Dim_Distrito)
    valid_ubigeo_set = set(dim_distrito["UBIGEO"])
    proy_df = proy_df[proy_df["UBIGEO"].isin(valid_ubigeo_set)].reset_index(drop=True)
    save_table(proy_df, "Fact_Proyectos_Mineros")

    # 8. GeoJSON of ALL evaluated districts across the 3 studies (< 2.8 MB)
    dist_geo = dist_eval[["CD_DIST", "DIST_STD", "PROV_STD", "DEPA_STD", "geometry"]].rename(
        columns={"DIST_STD": "NM_DIST", "PROV_STD": "NM_PROV", "DEPA_STD": "NM_DEPA"}
    ).copy()
    tol = 0.002
    geojson_path = config.GEO_DIR / "distritos_franja.geojson"
    while True:
        temp_geo = dist_geo.copy()
        temp_geo["geometry"] = temp_geo.geometry.simplify(tol, preserve_topology=True)
        temp_geo.to_file(geojson_path, driver="GeoJSON", engine="pyogrio")
        size_mb = geojson_path.stat().st_size / 1e6
        if size_mb <= 2.6 or tol >= 0.008:
            print(f"[GEOJSON] distritos_franja.geojson ({len(temp_geo)} distritos, tol={tol}, {size_mb:.2f} MB)")
            break
        tol += 0.001

    # 9. Fact_Grilla_Multimineral (2.5 km x 2.5 km on Franja Costera)
    print("[ANALYZE] Construyendo grilla multimineral 2.5 km x 2.5 km y matriz de correlación...")
    ctx_f = grid_contexts["franja"]
    H, W = ctx_f["meta"]["shape"]
    block = 10
    n_bh = H // block
    n_bw = W // block
    h_trim, w_trim = n_bh * block, n_bw * block

    block_scores = {}
    valid_any = np.zeros((n_bh, n_bw), dtype=bool)
    for mid in config.FRANJA_MINERAL_IDS:
        sub = franja_arrays[mid][:h_trim, :w_trim].reshape(n_bh, block, n_bw, block)
        with np.errstate(invalid="ignore"):
            m = np.nanmean(sub, axis=(1, 3))
        block_scores[mid] = m
        valid_any |= np.isfinite(m)

    dgrid_trim = ctx_f["dist_grid"][:h_trim, :w_trim].reshape(n_bh, block, n_bw, block)
    center_d = dgrid_trim[:, block // 2, :, block // 2]
    max_d = np.max(dgrid_trim, axis=(1, 3))
    cell_didx = np.where(center_d >= 0, center_d, max_d)
    keep_mask = valid_any & (cell_didx >= 0)

    rr, cc = np.where(keep_mask)
    px_rows = rr * block + block / 2.0
    px_cols = cc * block + block / 2.0
    xs_utm, ys_utm = xy(ctx_f["meta"]["transform"], px_rows, px_cols)
    pts_wgs = gpd.GeoSeries(gpd.points_from_xy(xs_utm, ys_utm), crs=ctx_f["meta"]["crs"]).to_crs("EPSG:4326")

    conc_trim = ctx_f["mask_conc"][:h_trim, :w_trim].reshape(n_bh, block, n_bw, block).mean(axis=(1, 3))
    anp_trim = ctx_f["mask_anp"][:h_trim, :w_trim].reshape(n_bh, block, n_bw, block).mean(axis=(1, 3))

    cell_ubigeo = idx_to_ubigeo[cell_didx[rr, cc]]
    cell_depa = dist_wgs["DEPA_STD"].to_numpy()[cell_didx[rr, cc]]
    cell_prov = dist_wgs["PROV_STD"].to_numpy()[cell_didx[rr, cc]]
    cell_dist = dist_wgs["DIST_STD"].to_numpy()[cell_didx[rr, cc]]

    grilla_data = {
        "Celda_ID": [f"FC_{r:03d}_{c:03d}" for r, c in zip(rr, cc)],
        "Latitud": np.round(pts_wgs.y.to_numpy(), 6),
        "Longitud": np.round(pts_wgs.x.to_numpy(), 6),
        "UBIGEO": cell_ubigeo,
        "Departamento": cell_depa,
        "Provincia": cell_prov,
        "Distrito": cell_dist,
    }
    score_matrix = []
    for mid in config.FRANJA_MINERAL_IDS:
        vals_c = block_scores[mid][rr, cc]
        vals_clean = np.where(np.isfinite(vals_c), vals_c, 0.0)
        grilla_data[f"Score_{mid}"] = np.round(vals_clean, 4)
        score_matrix.append(vals_clean)
    score_mat = np.vstack(score_matrix).T

    p85_cnt = np.sum(score_mat >= config.ALTA, axis=1).astype(int)
    p90_cnt = np.sum(score_mat >= config.MUY_ALTA, axis=1).astype(int)
    idx_multi = np.mean(score_mat, axis=1)
    dom_idx = np.argmax(score_mat, axis=1)
    dom_ids_g = [config.FRANJA_MINERAL_IDS[i] for i in dom_idx]

    grilla_data["Conteo_Minerales_P85"] = p85_cnt
    grilla_data["Conteo_Minerales_P90"] = p90_cnt
    grilla_data["Indice_Multimineral"] = np.round(idx_multi, 4)
    grilla_data["Mineral_Dominante"] = [config.MINERALS[m]["Nombre_Corto"] for m in dom_ids_g]

    en_conc = conc_trim[rr, cc] >= 0.5
    en_anp = anp_trim[rr, cc] >= 0.5
    grilla_data["En_Concesion_Vigente"] = np.where(en_conc, "Sí", "No")
    grilla_data["En_ANP_ANAP"] = np.where(en_anp, "Sí", "No")
    estado_terr = np.where(
        en_anp & en_conc,
        "Concesión + ANP",
        np.where(en_anp, "Restringida (ANP/ANAP)", np.where(en_conc, "Concesionada", "Libre / Oportunidad")),
    )
    grilla_data["Estado_Territorial"] = estado_terr
    grilla_data["Es_Oportunidad_Greenfield"] = np.where((p90_cnt >= 1) & (estado_terr == "Libre / Oportunidad"), "Sí", "No")

    cat_conv = np.where(
        p90_cnt >= 3,
        "Hotspot Crítico (>=3 P90)",
        np.where(p90_cnt == 2, "Dual Polimetálico (2 P90)", np.where(p90_cnt == 1, "Anomalía Simple (1 P90)", "Fondo (<P90)")),
    )
    grilla_data["Categoria_Convergencia"] = cat_conv

    fact_grilla = pd.DataFrame(grilla_data)
    fact_grilla = fact_grilla[fact_grilla["UBIGEO"].isin(valid_ubigeo_set)].reset_index(drop=True)
    save_table(fact_grilla, "Fact_Grilla_Multimineral")

    # 10. Fact_Correlacion_Minerales (8x8 matrix with human-readable mineral names)
    corr_rows = []
    for ma in config.FRANJA_MINERAL_IDS:
        va = fact_grilla[f"Score_{ma}"].to_numpy()
        p85_a = va >= config.ALTA
        p90_a = va >= config.MUY_ALTA
        cnt_a85 = int(np.sum(p85_a))
        for mb in config.FRANJA_MINERAL_IDS:
            vb = fact_grilla[f"Score_{mb}"].to_numpy()
            p85_b = vb >= config.ALTA
            p90_b = vb >= config.MUY_ALTA
            r_val = float(np.corrcoef(va, vb)[0, 1])
            co_85 = int(np.sum(p85_a & p85_b))
            co_90 = int(np.sum(p90_a & p90_b))
            pct_ov = (co_85 / cnt_a85) if cnt_a85 > 0 else 0.0
            if ma == mb:
                sinergia = "Autocorrelación (1.00)"
            elif r_val >= 0.65:
                sinergia = "Muy Alta (>=0.65)"
            elif r_val >= 0.45:
                sinergia = "Alta (0.45-0.65)"
            elif r_val >= 0.25:
                sinergia = "Moderada (0.25-0.45)"
            else:
                sinergia = "Baja / Independiente"
            corr_rows.append({
                "Mineral_A": ma,
                "Mineral_A_Nombre": config.MINERALS[ma]["Nombre_Corto"],
                "Mineral_B": mb,
                "Mineral_B_Nombre": config.MINERALS[mb]["Nombre_Corto"],
                "Correlacion_Pearson": round(r_val, 4),
                "Celdas_Coincidencia_P85": co_85,
                "Celdas_Coincidencia_P90": co_90,
                "Pct_Solapamiento_P85": round(pct_ov, 4),
                "Sinergia_Nivel": sinergia,
            })
    fact_corr = pd.DataFrame(corr_rows)
    save_table(fact_corr, "Fact_Correlacion_Minerales")

    # 11. Fact_Catastro_Prospectividad across ALL 3 studies (14 models!)
    print("[ANALYZE] Cruzando y estandarizando Catastro Minero (55,506 concesiones) con los 14 modelos...")
    t_cat = time.time()
    cat_wgs_clean = cat_wgs.copy()
    for col in ["CODIGOU", "CONCESION", "TIT_CONCES", "LEYENDA", "SUSTANCIA", "DEPA", "PROVI", "DISTRI"]:
        if col in cat_wgs_clean.columns:
            cat_wgs_clean[col] = (
                cat_wgs_clean[col]
                .fillna("")
                .astype(str)
                .str.replace(r"\s+", " ", regex=True)
                .str.strip()
                .replace({"None": "", "nan": ""})
            )
    cat_wgs_clean["TIT_RAW"] = cat_wgs_clean["TIT_CONCES"].replace({"": "Sin Titular Registrado"})
    cat_wgs_clean["TIPO_TITULAR"] = cat_wgs_clean["TIT_RAW"].map(classify_titular)
    cat_wgs_clean["TIT_CLEAN"] = cat_wgs_clean["TIT_RAW"].map(
        lambda x: "Sin Titular Registrado" if x == "Sin Titular Registrado" else format_peru_name(x, is_company=True)
    )
    cat_wgs_clean["CONCESION_CLEAN"] = cat_wgs_clean["CONCESION"].map(
        lambda x: format_peru_name(x, is_company=False) or "Sin Denominación"
    )
    cat_wgs_clean["SUSTANCIA_CLEAN"] = cat_wgs_clean["SUSTANCIA"].map(lambda x: SUSTANCIA_MAP.get(x, "Otra / No Especificada"))
    cat_wgs_clean["ESTADO_CLEAN"] = cat_wgs_clean["LEYENDA"].map(lambda x: ESTADO_CATASTRO_MAP.get(x, x.title()))

    cat_reps = cat_wgs_clean.geometry.representative_point()
    cat_wgs_clean["Latitud"] = cat_reps.y.round(6)
    cat_wgs_clean["Longitud"] = cat_reps.x.round(6)

    rep_gdf = gpd.GeoDataFrame(
        {"_row_i": np.arange(len(cat_wgs_clean))},
        geometry=cat_reps,
        crs="EPSG:4326",
    )
    rep_join = gpd.sjoin(rep_gdf, dist_wgs[["DEPA_STD", "PROV_STD", "DIST_STD", "geometry"]], how="left", predicate="within")
    rep_join = rep_join.drop_duplicates(subset=["_row_i"]).sort_values("_row_i")
    valid_depas = set(dim_departamento["Departamento"])

    depa_principal = []
    prov_clean_list = []
    dist_clean_list = []
    for raw_dep, raw_prov, raw_dist, j_dep, j_prov, j_dist in zip(
        cat_wgs_clean["DEPA"].tolist(),
        cat_wgs_clean["PROVI"].tolist(),
        cat_wgs_clean["DISTRI"].tolist(),
        rep_join["DEPA_STD"].fillna("").tolist(),
        rep_join["PROV_STD"].fillna("").tolist(),
        rep_join["DIST_STD"].fillna("").tolist(),
    ):
        if j_dep in valid_depas:
            depa_principal.append(j_dep)
            prov_clean_list.append(j_prov or format_peru_name(raw_prov.split("/")[0]))
            dist_clean_list.append(j_dist or format_peru_name(raw_dist.split("/")[0]))
        else:
            tok = ""
            for part in str(raw_dep).split("/"):
                cand = standardize_depa(part)
                if cand in valid_depas:
                    tok = cand
                    break
            depa_principal.append(tok if tok in valid_depas else "Lima")
            prov_clean_list.append(format_peru_name(str(raw_prov).split("/")[0]) or "No Especificado")
            dist_clean_list.append(format_peru_name(str(raw_dist).split("/")[0]) or "No Especificado")

    cat_wgs_clean["DEPA_PRINCIPAL"] = depa_principal
    cat_wgs_clean["PROVI_CLEAN"] = prov_clean_list
    cat_wgs_clean["DISTRI_CLEAN"] = dist_clean_list

    cat_rows = []
    for gname, mineral_list in [
        ("franja", config.FRANJA_MINERAL_IDS),
        ("litio", ["Li_Sur"]),
        ("ancash_ll", config.ANCASH_LL_MINERAL_IDS),
    ]:
        ctx = grid_contexts[gname]
        meta = ctx["meta"]
        tf = meta["transform"]
        inv_tf = ~tf
        H_g, W_g = meta["shape"]
        px_ha = meta["pixel_area_km2"] * 100.0
        cat_proj = ctx["cat_proj"].assign(
            Latitud=cat_wgs_clean["Latitud"].values,
            Longitud=cat_wgs_clean["Longitud"].values,
            SUSTANCIA_CLEAN=cat_wgs_clean["SUSTANCIA_CLEAN"].values,
            ESTADO_CLEAN=cat_wgs_clean["ESTADO_CLEAN"].values,
            TIPO_TITULAR=cat_wgs_clean["TIPO_TITULAR"].values,
            DEPA_PRINCIPAL=cat_wgs_clean["DEPA_PRINCIPAL"].values,
            PROVI_CLEAN=cat_wgs_clean["PROVI_CLEAN"].values,
            DISTRI_CLEAN=cat_wgs_clean["DISTRI_CLEAN"].values,
            TIT_CLEAN=cat_wgs_clean["TIT_CLEAN"].values,
            CONCESION_CLEAN=cat_wgs_clean["CONCESION_CLEAN"].values,
        )

        bounds_arr = cat_proj.geometry.bounds.to_numpy()
        geoms = cat_proj.geometry.to_numpy()
        codigos = cat_proj["CODIGOU"].astype(str).to_numpy()
        concs = cat_proj["CONCESION_CLEAN"].to_numpy()
        tits = cat_proj["TIT_CLEAN"].to_numpy()
        tipo_tits = cat_proj["TIPO_TITULAR"].to_numpy()
        estados = cat_proj["ESTADO_CLEAN"].to_numpy()
        susts = cat_proj["SUSTANCIA_CLEAN"].to_numpy()
        has = pd.to_numeric(cat_proj["HECTAGIS"], errors="coerce").fillna(0.0).to_numpy()
        depas_pri = cat_proj["DEPA_PRINCIPAL"].to_numpy()
        provs = cat_proj["PROVI_CLEAN"].to_numpy()
        dists = cat_proj["DISTRI_CLEAN"].to_numpy()
        lats = cat_proj["Latitud"].to_numpy()
        lons = cat_proj["Longitud"].to_numpy()

        xmin_g, ymin_g, xmax_g, ymax_g = meta["bounds"]
        in_bbox = (
            (bounds_arr[:, 2] >= xmin_g)
            & (bounds_arr[:, 0] <= xmax_g)
            & (bounds_arr[:, 3] >= ymin_g)
            & (bounds_arr[:, 1] <= ymax_g)
        )
        idxs = np.where(in_bbox)[0]
        for i in idxs:
            geom = geoms[i]
            if geom is None or geom.is_empty:
                continue
            bx0, by0, bx1, by1 = bounds_arr[i]
            c0_f, r1_f = inv_tf * (bx0, by0)
            c1_f, r0_f = inv_tf * (bx1, by1)
            r0 = max(0, int(np.floor(min(r0_f, r1_f))))
            r1 = min(H_g, int(np.ceil(max(r0_f, r1_f))) + 1)
            c0 = max(0, int(np.floor(min(c0_f, c1_f))))
            c1 = min(W_g, int(np.ceil(max(c0_f, c1_f))) + 1)
            if r1 <= r0 or c1 <= c0:
                continue

            hit_any = False
            for mid in mineral_list:
                if np.any(all_rasters[mid][r0:r1, c0:c1] >= config.ALTA):
                    hit_any = True
                    break
            if not hit_any:
                continue

            win_tf = tf * rasterio.Affine.translation(c0, r0)
            try:
                poly_mask = ~geometry_mask([geom], out_shape=(r1 - r0, c1 - c0), transform=win_tf, all_touched=True)
            except Exception:
                continue
            if not np.any(poly_mask):
                continue

            ha_tot = float(has[i])
            tamano = "Grande (>500 ha)" if ha_tot > 500 else ("Mediana (100–500 ha)" if ha_tot >= 100 else "Pequeña (<100 ha)")

            for mid in mineral_list:
                vals_p = all_rasters[mid][r0:r1, c0:c1][poly_mask]
                vals_p = vals_p[np.isfinite(vals_p)]
                if vals_p.size == 0:
                    continue
                p_max = float(np.max(vals_p))
                if p_max < config.ALTA:
                    continue
                p_mean = float(np.mean(vals_p))
                area_p90_ha = float(np.sum(vals_p >= config.MUY_ALTA) * px_ha)
                if ha_tot > 0:
                    area_p90_ha = min(area_p90_ha, ha_tot)
                pct_conc_p90 = min(area_p90_ha / ha_tot, 1.0) if ha_tot > 0 else 0.0
                cat_rows.append({
                    "CODIGOU": codigos[i],
                    "Concesion": concs[i],
                    "Titular": tits[i],
                    "Tipo_Titular": tipo_tits[i],
                    "Estado_Catastro": estados[i],
                    "Sustancia": susts[i],
                    "Tamano_Concesion": tamano,
                    "Hectareas": round(ha_tot, 2),
                    "Departamento_Principal": depas_pri[i],
                    "Provincia": provs[i],
                    "Distrito": dists[i],
                    "Mineral_ID": mid,
                    "Percentil_Promedio": round(p_mean, 4),
                    "Percentil_Max": round(p_max, 4),
                    "Area_En_P90_ha": round(area_p90_ha, 2),
                    "Pct_Concesion_En_P90": round(pct_conc_p90, 4),
                    "Latitud": float(lats[i]),
                    "Longitud": float(lons[i]),
                })

    fact_cat = pd.DataFrame(cat_rows)
    save_table(fact_cat, "Fact_Catastro_Prospectividad")
    print(f"  Catastro completado en {time.time() - t_cat:.1f}s")
    print(f"\n[SUCCESS] ETL v3 (14 modelos + estandarización Perú) completado en {time.time() - t_start:.1f}s")


if __name__ == "__main__":
    main()
