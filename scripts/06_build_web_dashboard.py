import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


def round_coords_geojson(geom_dict: dict, precision: int = 4) -> dict:
    def _rec(coords):
        if isinstance(coords[0], (int, float)):
            return [round(float(coords[0]), precision), round(float(coords[1]), precision)]
        return [_rec(c) for c in coords]

    if "coordinates" in geom_dict and geom_dict["coordinates"]:
        geom_dict["coordinates"] = _rec(geom_dict["coordinates"])
    return geom_dict


def main() -> None:
    out_dir = config.OUTPUT_DIR
    docs_data = config.BASE_DIR / "docs" / "data"
    docs_data.mkdir(parents=True, exist_ok=True)

    dim_dep = pd.read_csv(out_dir / "Dim_Departamento.csv")
    dim_min = pd.read_csv(out_dir / "Dim_Mineral.csv").sort_values("Orden_Mineral")
    dim_dis = pd.read_csv(out_dir / "Dim_Distrito.csv", dtype={"UBIGEO": str})
    f_dist = pd.read_csv(out_dir / "Fact_Prospectividad_Distrito.csv", dtype={"UBIGEO": str})
    f_opor = pd.read_csv(out_dir / "Fact_Oportunidad_Territorial.csv")
    f_grid = pd.read_csv(out_dir / "Fact_Grilla_Multimineral.csv", dtype={"UBIGEO": str})
    f_corr = pd.read_csv(out_dir / "Fact_Correlacion_Minerales.csv")
    f_cat = pd.read_csv(out_dir / "Fact_Catastro_Prospectividad.csv", dtype={"CODIGOU": str})
    f_proy = pd.read_csv(out_dir / "Fact_Proyectos_Mineros.csv", dtype={"UBIGEO": str, "COD_YACMIN": str})

    # 1. core.json
    distritos_dict = {}
    for _, r in dim_dis.iterrows():
        distritos_dict[str(r["UBIGEO"])] = {
            "dep": str(r["Departamento"]),
            "prov": str(r["Provincia"]),
            "dist": str(r["Distrito"]),
            "full": str(r["Distrito_Completo"]),
            "reg": str(r["Region_Natural"]),
            "area": round(float(r["Area_Distrito_km2"]), 2),
            "lat": round(float(r["Latitud"]), 4),
            "lon": round(float(r["Longitud"]), 4),
        }

    prospectividad_rows = [
        {
            "u": str(r["UBIGEO"]),
            "m": str(r["Mineral_ID"]),
            "ev": round(float(r["Area_Evaluada_km2"]), 2),
            "p90": round(float(r["Area_Muy_Alta_km2"]), 2),
            "lib": round(float(r["Area_P90_Libre_km2"]), 2),
            "con": round(float(r["Area_P90_Concesionada_km2"]), 2),
            "anp": round(float(r["Area_P90_ANP_km2"]), 2),
            "pmax": round(float(r["Percentil_Max"]), 4),
            "ioi": round(float(r["Indice_Oportunidad_Inversion"]), 1),
            "pl": round(float(r["Pct_P90_Libre"]), 4),
            "cls": str(r["Clasificacion_Exploracion"]),
            "proy": int(r["Proyectos_Activos_Distrito"]),
            "m_cnt": int(r["Minerales_P90_En_Distrito"]),
        }
        for _, r in f_dist.iterrows()
    ]

    oportunidad_rows = [
        {
            "dep": str(r["Departamento"]),
            "m": str(r["Mineral_ID"]),
            "um": str(r["Umbral"]),
            "tot": round(float(r["Area_Total_Zona_km2"]), 2),
            "con": round(float(r["Area_Concesionada_Vigente_km2"]), 2),
            "canp": round(float(r["Area_Concesion_Y_ANP_km2"]), 2),
            "anp": round(float(r["Area_ANP_Restringida_Sin_Concesion_km2"]), 2),
            "lib": round(float(r["Area_Libre_Oportunidad_km2"]), 2),
        }
        for _, r in f_opor.iterrows()
    ]

    correlacion_rows = [
        {
            "a": str(r["Mineral_A"]),
            "an": str(r["Mineral_A_Nombre"]),
            "b": str(r["Mineral_B"]),
            "bn": str(r["Mineral_B_Nombre"]),
            "r": round(float(r["Correlacion_Pearson"]), 3),
            "c85": int(r["Celdas_Coincidencia_P85"]),
            "c90": int(r["Celdas_Coincidencia_P90"]),
            "p85": round(float(r["Pct_Solapamiento_P85"]), 4),
            "niv": str(r["Sinergia_Nivel"]),
        }
        for _, r in f_corr.iterrows()
    ]

    proyectos_rows = [
        {
            "id": str(r["COD_YACMIN"]),
            "u": str(r["UBIGEO"]),
            "un": str(r["Unidad"]),
            "tr": str(r["Tipo_Registro"]),
            "est": str(r["Estado_Proyecto"]),
            "et": str(r["Etapa_Inversion"]),
            "dep": str(r["Departamento"]),
            "met": str(r["Metales_Principales"]),
            "mi": str(r["Mineral_IA_Dominante"]),
            "mn": str(r["Mineral_IA_Nombre"]),
            "sc": round(float(r["Max_Score_IA"]), 4),
            "p90": str(r["En_Anomalia_P90"]),
            "inv": round(float(r["Inversion_25_26_MUSD"]), 2),
            "exp": round(float(r["Exploracion_25_26_MUSD"]), 2),
            "lat": round(float(r["Latitud"]), 4),
            "lon": round(float(r["Longitud"]), 4),
        }
        for _, r in f_proy.iterrows()
    ]

    core = {
        "meta": {
            "modelos": int(len(dim_min)),
            "distritos": int(len(dim_dis)),
            "departamentos": int(len(dim_dep)),
            "celdas_grilla": int(len(f_grid)),
            "concesiones_unicas_p85": int(f_cat["CODIGOU"].nunique()),
            "proyectos_total": int(len(f_proy)),
            "proyectos_p90": int((f_proy["En_Anomalia_P90"] == "Sí").sum()),
            "inversion_total_musd": round(float(f_proy["Inversion_25_26_MUSD"].sum()), 1),
            "exploracion_total_musd": round(float(f_proy["Exploracion_25_26_MUSD"].sum()), 1),
        },
        "departamentos": dim_dep.to_dict(orient="records"),
        "minerales": dim_min.to_dict(orient="records"),
        "distritos": distritos_dict,
        "prospectividad": prospectividad_rows,
        "oportunidad": oportunidad_rows,
        "correlacion": correlacion_rows,
        "proyectos": proyectos_rows,
    }
    core_path = docs_data / "core.json"
    core_path.write_text(json.dumps(core, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # 2. distritos.geojson (simplificado y liviano)
    gdf = gpd.read_file(config.GEO_DIR / "distritos_franja.geojson")
    gdf = gdf.rename(columns={
        "CD_DIST": "UBIGEO",
        "NM_DEPA": "Departamento",
        "NM_PROV": "Provincia",
        "NM_DIST": "Distrito",
    })
    gdf["UBIGEO"] = gdf["UBIGEO"].astype(str).str.zfill(6)
    gdf = gdf[["UBIGEO", "Departamento", "Provincia", "Distrito", "geometry"]].copy()
    gdf["geometry"] = gdf["geometry"].simplify(0.002, preserve_topology=True)
    gj_dict = json.loads(gdf.to_json())
    for feat in gj_dict.get("features", []):
        if feat.get("geometry"):
            round_coords_geojson(feat["geometry"], 4)
    gj_path = docs_data / "distritos.geojson"
    gj_path.write_text(json.dumps(gj_dict, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # 3. grilla.json (indexed compact arrays)
    g_deps = sorted(f_grid["Departamento"].dropna().unique().tolist())
    g_mins = sorted(f_grid["Mineral_Dominante"].dropna().unique().tolist())
    g_ests = sorted(f_grid["Estado_Territorial"].dropna().unique().tolist())
    g_convs = sorted(f_grid["Categoria_Convergencia"].dropna().unique().tolist())

    dep_idx = {v: i for i, v in enumerate(g_deps)}
    min_idx = {v: i for i, v in enumerate(g_mins)}
    est_idx = {v: i for i, v in enumerate(g_ests)}
    conv_idx = {v: i for i, v in enumerate(g_convs)}

    grilla_rows = [
        [
            round(float(r["Latitud"]), 4),
            round(float(r["Longitud"]), 4),
            dep_idx[str(r["Departamento"])],
            str(r["Distrito"]),
            int(r["Conteo_Minerales_P85"]),
            int(r["Conteo_Minerales_P90"]),
            round(float(r["Indice_Multimineral"]), 3),
            min_idx[str(r["Mineral_Dominante"])],
            est_idx[str(r["Estado_Territorial"])],
            1 if str(r["Es_Oportunidad_Greenfield"]) == "Sí" else 0,
            conv_idx[str(r["Categoria_Convergencia"])],
        ]
        for _, r in f_grid.iterrows()
    ]
    grilla_obj = {
        "deps": g_deps,
        "mins": g_mins,
        "ests": g_ests,
        "convs": g_convs,
        "rows": grilla_rows,
    }
    grilla_path = docs_data / "grilla.json"
    grilla_path.write_text(json.dumps(grilla_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # 4. catastro.json (indexed compact arrays)
    c_tits = sorted(f_cat["Titular"].fillna("").unique().tolist())
    c_tipos = sorted(f_cat["Tipo_Titular"].fillna("").unique().tolist())
    c_ests = sorted(f_cat["Estado_Catastro"].fillna("").unique().tolist())
    c_susts = sorted(f_cat["Sustancia"].fillna("").unique().tolist())
    c_tams = sorted(f_cat["Tamano_Concesion"].fillna("").unique().tolist())
    c_deps = sorted(f_cat["Departamento_Principal"].fillna("").unique().tolist())
    c_mins = sorted(f_cat["Mineral_ID"].fillna("").unique().tolist())

    tit_i = {v: i for i, v in enumerate(c_tits)}
    tipo_i = {v: i for i, v in enumerate(c_tipos)}
    est_i = {v: i for i, v in enumerate(c_ests)}
    sust_i = {v: i for i, v in enumerate(c_susts)}
    tam_i = {v: i for i, v in enumerate(c_tams)}
    dep_i = {v: i for i, v in enumerate(c_deps)}
    min_i = {v: i for i, v in enumerate(c_mins)}

    cat_rows = [
        [
            str(r["CODIGOU"]),
            str(r["Concesion"]),
            tit_i[str(r["Titular"])],
            tipo_i[str(r["Tipo_Titular"])],
            est_i[str(r["Estado_Catastro"])],
            sust_i[str(r["Sustancia"])],
            tam_i[str(r["Tamano_Concesion"])],
            dep_i[str(r["Departamento_Principal"])],
            min_i[str(r["Mineral_ID"])],
            round(float(r["Area_En_P90_ha"]), 2),
            round(float(r["Percentil_Max"]), 3),
        ]
        for _, r in f_cat.iterrows()
    ]
    cat_obj = {
        "tits": c_tits,
        "tipos": c_tipos,
        "ests": c_ests,
        "susts": c_susts,
        "tams": c_tams,
        "deps": c_deps,
        "mins": c_mins,
        "rows": cat_rows,
    }
    cat_path = docs_data / "catastro.json"
    cat_path.write_text(json.dumps(cat_obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    total_bytes = 0
    for p in [core_path, gj_path, grilla_path, cat_path]:
        sz = p.stat().st_size
        total_bytes += sz
        print(f"[OK] {p.name}: {sz / 1024:.1f} KB")
    print(f"[TOTAL docs/data] {total_bytes / (1024 * 1024):.2f} MB")


if __name__ == "__main__":
    main()
