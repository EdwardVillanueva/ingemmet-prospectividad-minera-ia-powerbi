import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


def main() -> None:
    errors: list[str] = []

    def check(cond: bool, msg: str) -> None:
        if cond:
            print(f"[PASS] {msg}")
        else:
            print(f"[FAIL] {msg}")
            errors.append(msg)

    # 1. Raster inventory
    inv_path = config.EXTRACTED_DIR / "raster_inventory.json"
    check(inv_path.exists(), "raster_inventory.json existe")
    inv = json.loads(inv_path.read_text(encoding="utf-8"))
    rasters = inv.get("rasters", {})
    check(set(rasters.keys()) == set(config.ALL_MINERAL_IDS), f"14 rasters mapeados ({len(rasters)}/14)")

    # 2. 9 CSV + 9 Parquet existence and row count parity
    tables = [
        "Dim_Departamento",
        "Dim_Mineral",
        "Dim_Distrito",
        "Fact_Prospectividad_Distrito",
        "Fact_Oportunidad_Territorial",
        "Fact_Grilla_Multimineral",
        "Fact_Correlacion_Minerales",
        "Fact_Catastro_Prospectividad",
        "Fact_Proyectos_Mineros",
    ]
    dfs: dict[str, pd.DataFrame] = {}
    for t in tables:
        csv_p = config.OUTPUT_DIR / f"{t}.csv"
        pq_p = config.PARQUET_DIR / f"{t}.parquet"
        check(csv_p.exists() and pq_p.exists(), f"{t}: CSV y Parquet existen")
        df_c = pd.read_csv(csv_p, dtype={"UBIGEO": str})
        df_p = pd.read_parquet(pq_p)
        for col in ["UBIGEO"]:
            if col in df_c.columns:
                df_c[col] = df_c[col].astype(str).str.zfill(6)
            if col in df_p.columns:
                df_p[col] = df_p[col].astype(str).str.zfill(6)
        check(len(df_c) > 0 and len(df_c) == len(df_p), f"{t}: no vacío y paridad CSV/Parquet ({len(df_c):,} filas)")
        dfs[t] = df_c

    # 3. Referential integrity across all 10 star relationships
    valid_depas = set(dfs["Dim_Departamento"]["Departamento"].dropna().astype(str))
    valid_minerals = set(dfs["Dim_Mineral"]["Mineral_ID"].dropna().astype(str))
    valid_ubigeos = set(dfs["Dim_Distrito"]["UBIGEO"].dropna().astype(str))

    check(len(valid_depas) == 14, f"Dim_Departamento completo ({len(valid_depas)} departamentos)")
    check("La Libertad" in valid_depas and "Áncash" in valid_depas and "ANCASH" not in valid_depas and "LA LIBERTAD" not in valid_depas, "Departamentos estandarizados en español con tildes (sin MAYÚSCULAS)")
    check(len(valid_minerals) == 14, f"Dim_Mineral completo ({len(valid_minerals)}/14 minerales)")
    check(len(valid_ubigeos) == len(dfs["Dim_Distrito"]), f"Dim_Distrito PK única ({len(valid_ubigeos)} UBIGEOs)")
    ll_min_cnt = int(dfs["Dim_Departamento"].loc[dfs["Dim_Departamento"]["Departamento"] == "La Libertad", "Total_Minerales_Evaluados"].iloc[0])
    check(ll_min_cnt == 13, f"La Libertad cubre los 13 modelos (8 Franja + 5 Norte: {ll_min_cnt})")

    check((set(dfs["Dim_Distrito"]["Departamento"]) - valid_depas) == set(), "Dim_Distrito.Departamento -> Dim_Departamento")
    check((set(dfs["Fact_Oportunidad_Territorial"]["Departamento"]) - valid_depas) == set(), "Fact_Oportunidad_Territorial.Departamento -> Dim_Departamento")
    check((set(dfs["Fact_Catastro_Prospectividad"]["Departamento_Principal"]) - valid_depas) == set(), "Fact_Catastro_Prospectividad.Departamento_Principal -> Dim_Departamento")

    for t in ["Fact_Prospectividad_Distrito", "Fact_Grilla_Multimineral", "Fact_Proyectos_Mineros"]:
        orphans = set(dfs[t]["UBIGEO"].astype(str)) - valid_ubigeos
        check(dfs[t]["UBIGEO"].isna().sum() == 0 and len(orphans) == 0, f"{t}.UBIGEO -> Dim_Distrito (0 huérfanos)")

    for t in ["Fact_Prospectividad_Distrito", "Fact_Oportunidad_Territorial", "Fact_Catastro_Prospectividad"]:
        orphans = set(dfs[t]["Mineral_ID"].astype(str)) - valid_minerals
        check(dfs[t]["Mineral_ID"].isna().sum() == 0 and len(orphans) == 0, f"{t}.Mineral_ID -> Dim_Mineral (0 huérfanos)")

    check((set(dfs["Fact_Correlacion_Minerales"]["Mineral_A"]) - valid_minerals) == set(), "Fact_Correlacion_Minerales.Mineral_A -> Dim_Mineral")

    # 4. Data cleanup assertions
    cat = dfs["Fact_Catastro_Prospectividad"]
    check(set(cat["Sustancia"].unique()).issubset({"Metálica", "No Metálica", "Otra / No Especificada"}), "Catastro: Sustancia decodificada (sin 'M'/'N' crudos)")
    check(not cat["Departamento_Principal"].str.contains("/").any(), "Catastro: Departamento_Principal limpio (sin '/')")
    check(cat["Titular"].isna().sum() == 0, "Catastro: 0 Titular nulos")
    check(set(cat["Tipo_Titular"].unique()) <= {"Empresa Minera / Corporativo", "Entidad Pública / Infraestructura", "Persona Natural / Otros"}, "Catastro: Tipo_Titular clasificado")

    gr = dfs["Fact_Grilla_Multimineral"]
    check(gr["Score_VMS"].isna().sum() == 0 and gr["Score_IOCG"].isna().sum() == 0, "Grilla: 0 nulos en Score_VMS / Score_IOCG")

    # 5. Monotonic + Exact District P90 Partition + IOI bounds
    fd = dfs["Fact_Prospectividad_Distrito"]
    mono_ok = (
        (fd["Area_Extrema_km2"] <= fd["Area_Muy_Alta_km2"] + 1e-4).all()
        and (fd["Area_Muy_Alta_km2"] <= fd["Area_Alta_km2"] + 1e-4).all()
        and (fd["Area_Alta_km2"] <= fd["Area_Evaluada_km2"] + 1e-4).all()
    )
    check(bool(mono_ok), "Fact_Prospectividad_Distrito: invariante monotónica")

    dist_sum = fd["Area_P90_Libre_km2"] + fd["Area_P90_Concesionada_km2"] + fd["Area_P90_ANP_km2"]
    dist_diff = float((dist_sum - fd["Area_Muy_Alta_km2"]).abs().max())
    check(dist_diff < 0.01, f"Fact_Prospectividad_Distrito: partición P90 exacta (max_diff={dist_diff:.6f} km²)")

    ioi_ok = (fd["Indice_Oportunidad_Inversion"] >= 0.0).all() and (fd["Indice_Oportunidad_Inversion"] <= 100.0).all()
    check(bool(ioi_ok), "Fact_Prospectividad_Distrito: IOI en [0.0, 100.0]")

    # 6. Territorial partition invariant
    fo = dfs["Fact_Oportunidad_Territorial"]
    sum_parts = (
        fo["Area_Concesionada_Vigente_km2"]
        + fo["Area_Concesion_Y_ANP_km2"]
        + fo["Area_ANP_Restringida_Sin_Concesion_km2"]
        + fo["Area_Libre_Oportunidad_km2"]
    )
    max_diff = float((sum_parts - fo["Area_Total_Zona_km2"]).abs().max())
    check(max_diff < 0.01, f"Fact_Oportunidad_Territorial: partición exacta (max_diff={max_diff:.6f} km²)")

    # 7. Coordinates within Peru
    for t in ["Dim_Departamento", "Dim_Distrito", "Fact_Grilla_Multimineral", "Fact_Catastro_Prospectividad", "Fact_Proyectos_Mineros"]:
        d = dfs[t]
        lat_ok = (d["Latitud"] >= -19.0).all() and (d["Latitud"] <= 0.0).all()
        lon_ok = (d["Longitud"] >= -82.0).all() and (d["Longitud"] <= -68.0).all()
        check(bool(lat_ok and lon_ok), f"{t}: coordenadas dentro de Perú")

    # 8. GeoJSON
    geo_p = config.GEO_DIR / "distritos_franja.geojson"
    geo_mb = geo_p.stat().st_size / 1e6
    geo_obj = json.loads(geo_p.read_text(encoding="utf-8"))
    geo_ubigeos = {str(ft["properties"]["CD_DIST"]).zfill(6) for ft in geo_obj.get("features", [])}
    check(geo_mb < 3.0 and geo_ubigeos == valid_ubigeos, f"distritos_franja.geojson válido ({len(geo_ubigeos)} distritos, {geo_mb:.2f} MB)")

    # 9. PBIR v4.0 + TMDL structural validation
    proj = "INGEMMET_Prospectividad_IA"
    rep_dir = config.POWERBI_DIR / f"{proj}.Report"
    pbir = json.loads((rep_dir / "definition.pbir").read_text(encoding="utf-8"))
    check(pbir.get("version") == "4.0", "definition.pbir está en formato PBIR v4.0")
    check(not (rep_dir / "report.json").exists(), "Sin report.json legacy obsoleto")

    theme_p = rep_dir / "StaticResources" / "RegisteredResources" / "IngemmetInvestorTheme.json"
    check(theme_p.exists() and isinstance(json.loads(theme_p.read_text(encoding="utf-8")), dict), "Tema editorial IngemmetInvestorTheme.json válido")

    rep_def = json.loads((rep_dir / "definition" / "report.json").read_text(encoding="utf-8"))
    check("customTheme" in rep_def.get("themeCollection", {}), "definition/report.json activa el customTheme")

    pages_meta = json.loads((rep_dir / "definition" / "pages" / "pages.json").read_text(encoding="utf-8"))
    check(len(pages_meta.get("pageOrder", [])) == 5, f"5 páginas registradas en pages.json ({len(pages_meta.get('pageOrder', []))})")

    azure_ok = True
    card_ok = True
    sort_ok = True
    filter_ok = True
    bar_type_ok = True
    vcount = 0
    for pid in pages_meta.get("pageOrder", []):
        pdir = rep_dir / "definition" / "pages" / pid
        json.loads((pdir / "page.json").read_text(encoding="utf-8"))
        for vfile in (pdir / "visuals").glob("*/visual.json"):
            vcount += 1
            vobj = json.loads(vfile.read_text(encoding="utf-8"))
            vis = vobj["visual"]
            vt = vis["visualType"]
            if vt == "stackedBarChart":
                bar_type_ok = False
            if vt == "azureMap":
                qs = vis.get("query", {}).get("queryState", {})
                size_projs = qs.get("Size", {}).get("projections", [])
                has_msr_size = bool(size_projs) and ("Measure" in size_projs[0].get("field", {}))
                if "Category" in qs or "X" not in qs or "Y" not in qs or not has_msr_size:
                    azure_ok = False
            if vt == "card":
                cl = vis.get("objects", {}).get("categoryLabels", [{}])[0].get("properties", {}).get("show", {}).get("expr", {}).get("Literal", {}).get("Value")
                if cl != "false":
                    card_ok = False
            if vt in ("clusteredBarChart", "barChart", "tableEx"):
                if "sortDefinition" not in vis.get("query", {}):
                    sort_ok = False
            for flt in vobj.get("filterConfig", {}).get("filters", []):
                for w in flt.get("filter", {}).get("Where", []):
                    cond = w.get("Condition", {})
                    in_obj = cond.get("In") or cond.get("Not", {}).get("Expression", {}).get("In")
                    if in_obj:
                        for row_vals in in_obj.get("Values", []):
                            for item in row_vals:
                                if "expr" in item or "Literal" not in item:
                                    filter_ok = False

    check(vcount >= 50, f"Visuales PBIR v4.0 generados y válidos ({vcount} visuales)")
    check(bar_type_ok, "Cero visuales inválidos 'stackedBarChart' (solo 'barChart' / 'clusteredBarChart' nativos)")
    check(azure_ok, "Todos los Azure Maps omiten Category y usan Measure en Size (0 conflictos)")
    check(card_ok, "Todas las tarjetas KPI desactivan categoryLabels (sin texto recortado)")
    check(sort_ok, "Todos los gráficos de barras y tablas tienen sortDefinition descendente")
    check(filter_ok, "Todos los filterConfig usan Literal directo en In.Values (sin wrapper expr)")

    sm_def = config.POWERBI_DIR / f"{proj}.SemanticModel" / "definition"
    expr_file = sm_def / "expressions.tmdl"
    expected_out = str(config.OUTPUT_DIR.resolve())
    portable_out = r"C:\ingemmet-prospectividad-minera-ia-powerbi\data\output"
    expr_txt = expr_file.read_text(encoding="utf-8") if expr_file.exists() else ""
    expr_ok = (
        expr_file.exists()
        and "expression DataFolder =" in expr_txt
        and (expected_out in expr_txt or portable_out in expr_txt)
    )
    check(expr_ok, "expressions.tmdl define el parámetro portable DataFolder")

    missing_refs = []
    invalid_m_types = []
    for t in tables:
        txt = (sm_def / "tables" / f"{t}.tmdl").read_text(encoding="utf-8")
        if "DataFolder" not in txt or f"\\{t}.csv" not in txt or '"en-US"' not in txt:
            missing_refs.append(t)
        if ", text}" in txt or ", number}" in txt or "type text" not in txt:
            invalid_m_types.append(t)
    check(len(missing_refs) == 0, "Todos los TMDL usan DataFolder hacia CSV existentes con cultura en-US")
    check(len(invalid_m_types) == 0, "Todos los TMDL usan tipos Power Query M válidos")

    bad_format_tmdl = [
        p.name for p in (sm_def / "tables").glob("*.tmdl")
        if "formatString: US$" in p.read_text(encoding="utf-8")
    ]
    check(len(bad_format_tmdl) == 0, "Ningún TMDL usa 'formatString: US$' sin comillas (evita U%s$)")

    check((config.BASE_DIR / "RESUMEN_HALLAZGOS.md").exists(), "RESUMEN_HALLAZGOS.md existe")

    print(f"\n=== RESULTADO VALIDACIÓN: {len(errors)} errores ===")
    if errors:
        sys.exit(1)
    print("[SUCCESS] Todas las validaciones v2 pasaron al 100%.")


if __name__ == "__main__":
    main()
