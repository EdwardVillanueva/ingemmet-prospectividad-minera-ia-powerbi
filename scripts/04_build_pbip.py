import json
import shutil
import sys
import uuid
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config


def stable_guid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"ingemmet.pbi.v2.{seed}"))


# (Name, DAX, FormatString, DisplayFolder)
MEASURES = [
    # 01. Resumen y Favorabilidad
    ("Área Evaluada (km²)", "VAR v = SUM(Fact_Prospectividad_Distrito[Area_Evaluada_km2]) RETURN IF(v > 0, v, BLANK())", "#,##0.0", "01. Resumen y Favorabilidad"),
    ("Área Alta >=P85 (km²)", "VAR v = SUM(Fact_Prospectividad_Distrito[Area_Alta_km2]) RETURN IF(v > 0, v, BLANK())", "#,##0.0", "01. Resumen y Favorabilidad"),
    ("Área Muy Alta >=P90 (km²)", "VAR v = SUM(Fact_Prospectividad_Distrito[Area_Muy_Alta_km2]) RETURN IF(v > 0, v, BLANK())", "#,##0.0", "01. Resumen y Favorabilidad"),
    ("Área Extrema >=P95 (km²)", "VAR v = SUM(Fact_Prospectividad_Distrito[Area_Extrema_km2]) RETURN IF(v > 0, v, BLANK())", "#,##0.0", "01. Resumen y Favorabilidad"),
    ("% Territorio Top P90", "DIVIDE([Área Muy Alta >=P90 (km²)], [Área Evaluada (km²)], 0)", "0.0%", "01. Resumen y Favorabilidad"),
    ("Percentil Promedio", "AVERAGE(Fact_Prospectividad_Distrito[Percentil_Promedio])", "0.0%", "01. Resumen y Favorabilidad"),
    ("Percentil Máximo", "MAX(Fact_Prospectividad_Distrito[Percentil_Max])", "0.0%", "01. Resumen y Favorabilidad"),
    ("Distritos con Anomalía P90", "CALCULATE(DISTINCTCOUNT(Fact_Prospectividad_Distrito[UBIGEO]), Fact_Prospectividad_Distrito[Area_Muy_Alta_km2] > 0)", "#,##0", "01. Resumen y Favorabilidad"),

    # 02. Radar Greenfield (Terreno Libre)
    ("Área Libre P90 Distrito (km²)", "VAR v = SUM(Fact_Prospectividad_Distrito[Area_P90_Libre_km2]) RETURN IF(v > 0, v, BLANK())", "#,##0.0", "02. Radar Greenfield"),
    ("Área Concesionada P90 Distrito (km²)", "VAR v = SUM(Fact_Prospectividad_Distrito[Area_P90_Concesionada_km2]) RETURN IF(v > 0, v, BLANK())", "#,##0.0", "02. Radar Greenfield"),
    ("Área ANP P90 Distrito (km²)", "VAR v = SUM(Fact_Prospectividad_Distrito[Area_P90_ANP_km2]) RETURN IF(v > 0, v, BLANK())", "#,##0.0", "02. Radar Greenfield"),
    ("% Libre en P90 Distrital", "DIVIDE([Área Libre P90 Distrito (km²)], [Área Muy Alta >=P90 (km²)], 0)", "0.0%", "02. Radar Greenfield"),
    ("Distritos Greenfield Prioritarios", "CALCULATE(DISTINCTCOUNT(Fact_Prospectividad_Distrito[UBIGEO]), Fact_Prospectividad_Distrito[Clasificacion_Exploracion] = \"Greenfield Prioritario\")", "#,##0", "02. Radar Greenfield"),
    ("Área Libre Oportunidad P90 (km²)", "CALCULATE(SUM(Fact_Oportunidad_Territorial[Area_Libre_Oportunidad_km2]), Fact_Oportunidad_Territorial[Umbral] = \"Muy Alta (>=0.90)\")", "#,##0.0", "02. Radar Greenfield"),
    ("Área Concesionada P90 (km²)", "CALCULATE(SUM(Fact_Oportunidad_Territorial[Area_Concesionada_Vigente_km2]) + SUM(Fact_Oportunidad_Territorial[Area_Concesion_Y_ANP_km2]), Fact_Oportunidad_Territorial[Umbral] = \"Muy Alta (>=0.90)\")", "#,##0.0", "02. Radar Greenfield"),
    ("Área ANP/Restringida P90 (km²)", "CALCULATE(SUM(Fact_Oportunidad_Territorial[Area_ANP_Restringida_Sin_Concesion_km2]) + SUM(Fact_Oportunidad_Territorial[Area_Concesion_Y_ANP_km2]), Fact_Oportunidad_Territorial[Umbral] = \"Muy Alta (>=0.90)\")", "#,##0.0", "02. Radar Greenfield"),
    ("Área Total Zona P90 (km²)", "CALCULATE(SUM(Fact_Oportunidad_Territorial[Area_Total_Zona_km2]), Fact_Oportunidad_Territorial[Umbral] = \"Muy Alta (>=0.90)\")", "#,##0.0", "02. Radar Greenfield"),
    ("% Brecha de Oportunidad Libre", "DIVIDE([Área Libre Oportunidad P90 (km²)], [Área Total Zona P90 (km²)], 0)", "0.0%", "02. Radar Greenfield"),

    # 03. Índice de Oportunidad (IOI) & Top 8 Rankings
    ("IOI Promedio", "VAR v = CALCULATE(AVERAGE(Fact_Prospectividad_Distrito[Indice_Oportunidad_Inversion]), Fact_Prospectividad_Distrito[Area_Muy_Alta_km2] > 0) RETURN IF(v > 0, v, BLANK())", "0.0", "03. Índice de Oportunidad (IOI)"),
    ("IOI Máximo", "VAR v = MAX(Fact_Prospectividad_Distrito[Indice_Oportunidad_Inversion]) RETURN IF(v > 0, v, BLANK())", "0.0", "03. Índice de Oportunidad (IOI)"),
    ("Top 8 Distritos — IOI", "VAR v = [IOI Máximo] RETURN IF(ISBLANK(v) || v <= 0, BLANK(), IF(RANKX(ALLSELECTED(Dim_Distrito[Distrito_Completo]), [IOI Máximo], , DESC, Dense) <= 8, v, BLANK()))", "0.0", "03. Índice de Oportunidad (IOI)"),
    ("Top 8 Distritos — Área Libre P90 (km²)", "VAR v = [Área Libre P90 Distrito (km²)] RETURN IF(ISBLANK(v) || v <= 0, BLANK(), IF(RANKX(ALLSELECTED(Dim_Distrito[Distrito_Completo]), [Área Libre P90 Distrito (km²)], , DESC, Dense) <= 8, v, BLANK()))", "#,##0.0", "03. Índice de Oportunidad (IOI)"),
    ("Top 8 Distritos — Área P90 (km²)", "VAR v = [Área Muy Alta >=P90 (km²)] RETURN IF(ISBLANK(v) || v <= 0, BLANK(), IF(RANKX(ALLSELECTED(Dim_Distrito[Distrito_Completo]), [Área Muy Alta >=P90 (km²)], , DESC, Dense) <= 8, v, BLANK()))", "#,##0.0", "03. Índice de Oportunidad (IOI)"),

    # 04. Convergencia Multimineral
    ("Celdas Evaluadas (2.5 km)", "COUNTROWS(Fact_Grilla_Multimineral)", "#,##0", "04. Convergencia Multimineral"),
    ("Celdas Multiminerales (>=3 en P90)", "CALCULATE(COUNTROWS(Fact_Grilla_Multimineral), Fact_Grilla_Multimineral[Conteo_Minerales_P90] >= 3)", "#,##0", "04. Convergencia Multimineral"),
    ("Celdas Polimetálicas (>=2 en P90)", "CALCULATE(COUNTROWS(Fact_Grilla_Multimineral), Fact_Grilla_Multimineral[Conteo_Minerales_P90] >= 2)", "#,##0", "04. Convergencia Multimineral"),
    ("Celdas Greenfield en P90", "CALCULATE(COUNTROWS(Fact_Grilla_Multimineral), Fact_Grilla_Multimineral[Es_Oportunidad_Greenfield] = \"Sí\")", "#,##0", "04. Convergencia Multimineral"),
    ("Minerales P90 en Celda", "MAX(Fact_Grilla_Multimineral[Conteo_Minerales_P90])", "#,##0", "04. Convergencia Multimineral"),
    ("Índice Multimineral Promedio", "AVERAGE(Fact_Grilla_Multimineral[Indice_Multimineral])", "0.000", "04. Convergencia Multimineral"),
    ("Correlación Promedio Pares", "AVERAGE(Fact_Correlacion_Minerales[Correlacion_Pearson])", "0.00", "04. Convergencia Multimineral"),

    # 05. Competencia y Catastro
    ("Concesiones en Zona Alta", "DISTINCTCOUNT(Fact_Catastro_Prospectividad[CODIGOU])", "#,##0", "05. Competencia y Catastro"),
    ("Hectáreas Concesionadas en P90", "VAR v = SUM(Fact_Catastro_Prospectividad[Area_En_P90_ha]) RETURN IF(v > 0, v, BLANK())", "#,##0", "05. Competencia y Catastro"),
    ("Empresas Mineras Activas", "CALCULATE(DISTINCTCOUNT(Fact_Catastro_Prospectividad[Titular]), Fact_Catastro_Prospectividad[Tipo_Titular] = \"Empresa Minera / Corporativo\")", "#,##0", "05. Competencia y Catastro"),
    ("Top 8 Titulares Mineros (ha P90)", "VAR v = CALCULATE([Hectáreas Concesionadas en P90], Fact_Catastro_Prospectividad[Tipo_Titular] <> \"Entidad Pública / Infraestructura\") RETURN IF(ISBLANK(v) || v <= 0, BLANK(), IF(RANKX(ALLSELECTED(Fact_Catastro_Prospectividad[Titular]), CALCULATE([Hectáreas Concesionadas en P90], Fact_Catastro_Prospectividad[Tipo_Titular] <> \"Entidad Pública / Infraestructura\"), , DESC, Dense) <= 8, v, BLANK()))", "#,##0", "05. Competencia y Catastro"),

    # 06. Cartera MINEM 2026
    ("Proyectos Mineros Evaluados", "DISTINCTCOUNT(Fact_Proyectos_Mineros[COD_YACMIN])", "#,##0", "06. Cartera MINEM 2026"),
    ("Proyectos en Anomalía P90", "CALCULATE(DISTINCTCOUNT(Fact_Proyectos_Mineros[COD_YACMIN]), Fact_Proyectos_Mineros[En_Anomalia_P90] = \"Sí\")", "#,##0", "06. Cartera MINEM 2026"),
    ("% Proyectos Validados por IA", "DIVIDE([Proyectos en Anomalía P90], [Proyectos Mineros Evaluados], 0)", "0.0%", "06. Cartera MINEM 2026"),
    ("Score IA Proyecto", "MAX(Fact_Proyectos_Mineros[Max_Score_IA])", "0.0%", "06. Cartera MINEM 2026"),
    ("Inversión Cartera 2025-26 (US$ M)", "SUM(Fact_Proyectos_Mineros[Inversion_25_26_MUSD])", "$#,##0.0", "06. Cartera MINEM 2026"),
    ("Exploración Cartera 2025-26 (US$ M)", "SUM(Fact_Proyectos_Mineros[Exploracion_25_26_MUSD])", "$#,##0.0", "06. Cartera MINEM 2026"),
    ("Título Dinámico Filtro", "\"INGEMMET IA · \" & SELECTEDVALUE(Dim_Mineral[Nombre_Mineral], \"14 Modelos Oficiales\") & \" · \" & SELECTEDVALUE(Dim_Departamento[Departamento], \"14 Departamentos\")", "@", "01. Resumen y Favorabilidad"),
]


# (col_name, tmdl_type, m_type, data_category, hidden, summarize_by, sort_by_col)
TABLE_SCHEMAS = {
    "Dim_Departamento": [
        ("Departamento", "string", "type text", "StateOrProvince", False, "none", None),
        ("Macroregion", "string", "type text", None, False, "none", None),
        ("Estudios_IA_Cubiertos", "string", "type text", None, False, "none", None),
        ("Total_Minerales_Evaluados", "int64", "Int64.Type", None, False, "none", None),
        ("Latitud", "double", "type number", "Latitude", False, "none", None),
        ("Longitud", "double", "type number", "Longitude", False, "none", None),
    ],
    "Dim_Mineral": [
        ("Mineral_ID", "string", "type text", None, False, "none", "Orden_Mineral"),
        ("Nombre_Mineral", "string", "type text", None, False, "none", "Orden_Mineral"),
        ("Nombre_Corto", "string", "type text", None, False, "none", "Orden_Mineral"),
        ("Categoria", "string", "type text", None, False, "none", None),
        ("Alcance_Geografico", "string", "type text", None, False, "none", None),
        ("Algoritmo", "string", "type text", None, False, "none", None),
        ("Demanda_Transicion", "string", "type text", None, False, "none", None),
        ("Orden_Mineral", "int64", "Int64.Type", None, True, "none", None),
        ("Descripcion", "string", "type text", None, False, "none", None),
    ],
    "Dim_Distrito": [
        ("UBIGEO", "string", "type text", None, False, "none", None),
        ("Departamento", "string", "type text", "StateOrProvince", True, "none", None),
        ("Provincia", "string", "type text", "County", False, "none", None),
        ("Distrito", "string", "type text", "City", False, "none", None),
        ("Distrito_Completo", "string", "type text", None, False, "none", None),
        ("Region_Natural", "string", "type text", None, False, "none", None),
        ("Area_Distrito_km2", "double", "type number", None, False, "sum", None),
        ("Latitud", "double", "type number", "Latitude", False, "none", None),
        ("Longitud", "double", "type number", "Longitude", False, "none", None),
    ],
    "Fact_Prospectividad_Distrito": [
        ("UBIGEO", "string", "type text", None, True, "none", None),
        ("Mineral_ID", "string", "type text", None, True, "none", None),
        ("Pixel_Count", "int64", "Int64.Type", None, True, "none", None),
        ("Area_Evaluada_km2", "double", "type number", None, False, "sum", None),
        ("Percentil_Promedio", "double", "type number", None, False, "none", None),
        ("Percentil_Mediana", "double", "type number", None, False, "none", None),
        ("Percentil_P90", "double", "type number", None, False, "none", None),
        ("Percentil_Max", "double", "type number", None, False, "none", None),
        ("Area_Alta_km2", "double", "type number", None, False, "sum", None),
        ("Area_Muy_Alta_km2", "double", "type number", None, False, "sum", None),
        ("Area_Extrema_km2", "double", "type number", None, False, "sum", None),
        ("Area_P90_Libre_km2", "double", "type number", None, False, "sum", None),
        ("Area_P90_Concesionada_km2", "double", "type number", None, False, "sum", None),
        ("Area_P90_ANP_km2", "double", "type number", None, False, "sum", None),
        ("Pct_Distrito_Muy_Alto", "double", "type number", None, False, "none", None),
        ("Pct_P90_Libre", "double", "type number", None, False, "none", None),
        ("Clase_Predominante", "string", "type text", None, False, "none", None),
        ("Proyectos_Activos_Distrito", "int64", "Int64.Type", None, False, "none", None),
        ("Minerales_P90_En_Distrito", "int64", "Int64.Type", None, False, "none", None),
        ("Clasificacion_Exploracion", "string", "type text", None, False, "none", None),
        ("Indice_Oportunidad_Inversion", "double", "type number", None, False, "none", None),
    ],
    "Fact_Oportunidad_Territorial": [
        ("Departamento", "string", "type text", "StateOrProvince", True, "none", None),
        ("Mineral_ID", "string", "type text", None, True, "none", None),
        ("Umbral", "string", "type text", None, False, "none", None),
        ("Area_Total_Zona_km2", "double", "type number", None, False, "sum", None),
        ("Area_Concesionada_Vigente_km2", "double", "type number", None, False, "sum", None),
        ("Area_Concesion_Y_ANP_km2", "double", "type number", None, False, "sum", None),
        ("Area_ANP_Restringida_Sin_Concesion_km2", "double", "type number", None, False, "sum", None),
        ("Area_Libre_Oportunidad_km2", "double", "type number", None, False, "sum", None),
        ("Pct_Libre", "double", "type number", None, False, "none", None),
        ("Pct_Concesionado", "double", "type number", None, False, "none", None),
        ("Pct_Restringido_ANP", "double", "type number", None, False, "none", None),
    ],
    "Fact_Grilla_Multimineral": [
        ("Celda_ID", "string", "type text", None, False, "none", None),
        ("Latitud", "double", "type number", "Latitude", False, "none", None),
        ("Longitud", "double", "type number", "Longitude", False, "none", None),
        ("UBIGEO", "string", "type text", None, True, "none", None),
        ("Departamento", "string", "type text", "StateOrProvince", False, "none", None),
        ("Provincia", "string", "type text", "County", False, "none", None),
        ("Distrito", "string", "type text", "City", False, "none", None),
        ("Score_Au_IRD", "double", "type number", None, False, "none", None),
        ("Score_Co", "double", "type number", None, False, "none", None),
        ("Score_Ni", "double", "type number", None, False, "none", None),
        ("Score_TREO", "double", "type number", None, False, "none", None),
        ("Score_U", "double", "type number", None, False, "none", None),
        ("Score_As", "double", "type number", None, False, "none", None),
        ("Score_VMS", "double", "type number", None, False, "none", None),
        ("Score_IOCG", "double", "type number", None, False, "none", None),
        ("Conteo_Minerales_P85", "int64", "Int64.Type", None, False, "none", None),
        ("Conteo_Minerales_P90", "int64", "Int64.Type", None, False, "none", None),
        ("Indice_Multimineral", "double", "type number", None, False, "none", None),
        ("Mineral_Dominante", "string", "type text", None, False, "none", None),
        ("En_Concesion_Vigente", "string", "type text", None, False, "none", None),
        ("En_ANP_ANAP", "string", "type text", None, False, "none", None),
        ("Estado_Territorial", "string", "type text", None, False, "none", None),
        ("Es_Oportunidad_Greenfield", "string", "type text", None, False, "none", None),
        ("Categoria_Convergencia", "string", "type text", None, False, "none", None),
    ],
    "Fact_Correlacion_Minerales": [
        ("Mineral_A", "string", "type text", None, True, "none", None),
        ("Mineral_A_Nombre", "string", "type text", None, False, "none", None),
        ("Mineral_B", "string", "type text", None, True, "none", None),
        ("Mineral_B_Nombre", "string", "type text", None, False, "none", None),
        ("Correlacion_Pearson", "double", "type number", None, False, "none", None),
        ("Celdas_Coincidencia_P85", "int64", "Int64.Type", None, False, "sum", None),
        ("Celdas_Coincidencia_P90", "int64", "Int64.Type", None, False, "sum", None),
        ("Pct_Solapamiento_P85", "double", "type number", None, False, "none", None),
        ("Sinergia_Nivel", "string", "type text", None, False, "none", None),
    ],
    "Fact_Catastro_Prospectividad": [
        ("CODIGOU", "string", "type text", None, True, "none", None),
        ("Concesion", "string", "type text", None, False, "none", None),
        ("Titular", "string", "type text", None, False, "none", None),
        ("Tipo_Titular", "string", "type text", None, False, "none", None),
        ("Estado_Catastro", "string", "type text", None, False, "none", None),
        ("Sustancia", "string", "type text", None, False, "none", None),
        ("Tamano_Concesion", "string", "type text", None, False, "none", None),
        ("Hectareas", "double", "type number", None, False, "sum", None),
        ("Departamento_Principal", "string", "type text", "StateOrProvince", True, "none", None),
        ("Provincia", "string", "type text", "County", False, "none", None),
        ("Distrito", "string", "type text", "City", False, "none", None),
        ("Mineral_ID", "string", "type text", None, True, "none", None),
        ("Percentil_Promedio", "double", "type number", None, False, "none", None),
        ("Percentil_Max", "double", "type number", None, False, "none", None),
        ("Area_En_P90_ha", "double", "type number", None, False, "sum", None),
        ("Pct_Concesion_En_P90", "double", "type number", None, False, "none", None),
        ("Latitud", "double", "type number", "Latitude", False, "none", None),
        ("Longitud", "double", "type number", "Longitude", False, "none", None),
    ],
    "Fact_Proyectos_Mineros": [
        ("COD_YACMIN", "int64", "Int64.Type", None, True, "none", None),
        ("Unidad", "string", "type text", None, False, "none", None),
        ("Tipo_Registro", "string", "type text", None, False, "none", None),
        ("Estado_Proyecto", "string", "type text", None, False, "none", None),
        ("Etapa_Inversion", "string", "type text", None, False, "none", None),
        ("Categoria", "string", "type text", None, False, "none", None),
        ("Tipo_Yacimiento", "string", "type text", None, False, "none", None),
        ("Franja_Metalogenetica", "string", "type text", None, False, "none", None),
        ("UBIGEO", "string", "type text", None, True, "none", None),
        ("Departamento", "string", "type text", "StateOrProvince", False, "none", None),
        ("Provincia", "string", "type text", "County", False, "none", None),
        ("Distrito", "string", "type text", "City", False, "none", None),
        ("Elemento_Principal", "string", "type text", None, True, "none", None),
        ("Metales_Principales", "string", "type text", None, False, "none", None),
        ("Elementos_Acompanantes", "string", "type text", None, False, "none", None),
        ("Cartera_Proy", "string", "type text", None, False, "none", None),
        ("Inv_2025_MUSD", "double", "type number", None, False, "sum", None),
        ("Inv_2026_MUSD", "double", "type number", None, False, "sum", None),
        ("Inversion_25_26_MUSD", "double", "type number", None, False, "sum", None),
        ("Exp_2025_MUSD", "double", "type number", None, False, "sum", None),
        ("Exp_2026_MUSD", "double", "type number", None, False, "sum", None),
        ("Exploracion_25_26_MUSD", "double", "type number", None, False, "sum", None),
        ("Latitud", "double", "type number", "Latitude", False, "none", None),
        ("Longitud", "double", "type number", "Longitude", False, "none", None),
        ("Score_Au_IRD", "double", "type number", None, False, "none", None),
        ("Score_Co", "double", "type number", None, False, "none", None),
        ("Score_Ni", "double", "type number", None, False, "none", None),
        ("Score_TREO", "double", "type number", None, False, "none", None),
        ("Score_U", "double", "type number", None, False, "none", None),
        ("Score_As", "double", "type number", None, False, "none", None),
        ("Score_VMS", "double", "type number", None, False, "none", None),
        ("Score_IOCG", "double", "type number", None, False, "none", None),
        ("Score_Li_Sur", "double", "type number", None, False, "none", None),
        ("Score_W_Norte", "double", "type number", None, False, "none", None),
        ("Score_Sn_Norte", "double", "type number", None, False, "none", None),
        ("Score_Mo_Norte", "double", "type number", None, False, "none", None),
        ("Score_Li_Norte", "double", "type number", None, False, "none", None),
        ("Score_Cu_Norte", "double", "type number", None, False, "none", None),
        ("Max_Score_IA", "double", "type number", None, False, "none", None),
        ("Mineral_IA_Dominante", "string", "type text", None, True, "none", None),
        ("Mineral_IA_Nombre", "string", "type text", None, False, "none", None),
        ("En_Anomalia_P90", "string", "type text", None, False, "none", None),
    ],
}


def build_m_expression(table_name: str, cols: list[tuple]) -> str:
    type_pairs = ", ".join(f'{{"{c}", {m_t}}}' for c, _, m_t, *_ in cols)
    return (
        "let\n"
        f'\t\t\t\tSource = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\\") & "\\{table_name}.csv"), [Delimiter=",", Columns={len(cols)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n'
        '\t\t\t\tPromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),\n'
        f'\t\t\t\tTypedTable = Table.TransformColumnTypes(PromotedHeaders, {{{type_pairs}}}, "en-US")\n'
        "\t\t\tin\n"
        "\t\t\t\tTypedTable"
    )


PORTABLE_DATA_FOLDER = r"C:\ingemmet-prospectividad-minera-ia-powerbi\data\output"


def write_expressions_tmdl(sm_def: Path, data_folder: str) -> None:
    lines = [
        f'expression DataFolder = "{data_folder}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        f"\tlineageTag: {stable_guid('expr.DataFolder')}",
        "",
        "\tannotation PBI_NavigationStepName = Navigation",
        "",
        "\tannotation PBI_ResultType = Text",
        "",
    ]
    (sm_def / "expressions.tmdl").write_text("\n".join(lines), encoding="utf-8")


def write_tmdl_table(tables_dir: Path, table_name: str, cols: list[tuple]) -> None:
    lines = [
        f"table {table_name}",
        f"\tlineageTag: {stable_guid('tbl.' + table_name)}",
        "",
    ]
    for cname, dtype, _, cat, hidden, summ, sort_col in cols:
        lines.append(f"\tcolumn {cname}")
        lines.append(f"\t\tdataType: {dtype}")
        if hidden:
            lines.append("\t\tisHidden")
        if cname in ("Percentil_Promedio", "Percentil_Mediana", "Percentil_P90", "Percentil_Max", "Pct_Distrito_Muy_Alto", "Pct_P90_Libre", "Pct_Libre", "Pct_Concesionado", "Pct_Restringido_ANP", "Pct_Solapamiento_P85", "Pct_Concesion_En_P90", "Max_Score_IA") or cname.startswith("Score_"):
            lines.append("\t\tformatString: 0.0%")
        elif cname in ("Indice_Oportunidad_Inversion", "Correlacion_Pearson"):
            lines.append("\t\tformatString: 0.00")
        elif cname in ("Area_En_P90_ha", "Hectareas", "Area_Evaluada_km2", "Area_Muy_Alta_km2", "Area_P90_Libre_km2"):
            lines.append("\t\tformatString: #,##0.0")
        elif cname in ("Inv_2025_MUSD", "Inv_2026_MUSD", "Inversion_25_26_MUSD", "Exp_2025_MUSD", "Exp_2026_MUSD", "Exploracion_25_26_MUSD"):
            lines.append("\t\tformatString: $#,##0.0")
        if cat:
            lines.append(f"\t\tdataCategory: {cat}")
        if sort_col:
            lines.append(f"\t\tsortByColumn: {sort_col}")
        lines.append(f"\t\tsummarizeBy: {summ}")
        lines.append(f"\t\tlineageTag: {stable_guid('col.' + table_name + '.' + cname)}")
        lines.append(f"\t\tsourceColumn: {cname}")
        lines.append("")

    m_expr = build_m_expression(table_name, cols)
    lines.extend([
        f"\tpartition '{table_name}' = m",
        "\t\tmode: import",
        "\t\tsource =",
        f"\t\t\t{m_expr}",
        "",
    ])
    (tables_dir / f"{table_name}.tmdl").write_text("\n".join(lines), encoding="utf-8")


def write_medidas_tmdl(tables_dir: Path) -> None:
    lines = [
        "table _Medidas",
        f"\tlineageTag: {stable_guid('tbl._Medidas')}",
        "",
    ]
    for mname, dax, fmt, folder in MEASURES:
        qname = f"'{mname}'" if any(ch in mname for ch in " ()%>=/áéíóúÁÉÍÓÚ²—$-·") else mname
        lines.append(f"\tmeasure {qname} = {dax}")
        lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tdisplayFolder: {folder}")
        lines.append(f"\t\tlineageTag: {stable_guid('msr.' + mname)}")
        lines.append("")

    lines.extend([
        "\tcolumn _Dummy",
        "\t\tdataType: string",
        "\t\tisHidden",
        "\t\tsummarizeBy: none",
        f"\t\tlineageTag: {stable_guid('col._Medidas._Dummy')}",
        "\t\tsourceColumn: [Value]",
        "",
        "\tpartition '_Medidas' = calculated",
        "\t\tmode: import",
        '\t\tsource = { "" }',
        "",
    ])
    (tables_dir / "_Medidas.tmdl").write_text("\n".join(lines), encoding="utf-8")


# ---------------- PBIR v4.0 Helpers ----------------

SCHEMA_VISUAL = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
SCHEMA_PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
SCHEMA_PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"
SCHEMA_REPORT = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json"
SCHEMA_VERSION = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json"
SCHEMA_PBIR = "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json"


def col_proj(entity: str, prop: str, active: bool = False, display_name: str | None = None) -> dict:
    p: dict = {
        "field": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
    }
    if active:
        p["active"] = True
    if display_name:
        p["displayName"] = display_name
    return p


def msr_proj(entity: str, prop: str, display_name: str | None = None) -> dict:
    p: dict = {
        "field": {
            "Measure": {
                "Expression": {"SourceRef": {"Entity": entity}},
                "Property": prop,
            }
        },
        "queryRef": f"{entity}.{prop}",
    }
    if display_name:
        p["displayName"] = display_name
    return p


def sort_by_msr(entity: str, prop: str, direction: str = "Descending") -> dict:
    return {
        "sort": [
            {
                "field": {
                    "Measure": {
                        "Expression": {"SourceRef": {"Entity": entity}},
                        "Property": prop,
                    }
                },
                "direction": direction,
            }
        ]
    }


def sort_by_col(entity: str, prop: str, direction: str = "Descending") -> dict:
    return {
        "sort": [
            {
                "field": {
                    "Column": {
                        "Expression": {"SourceRef": {"Entity": entity}},
                        "Property": prop,
                    }
                },
                "direction": direction,
            }
        ]
    }


def lit_str(s: str) -> dict:
    esc = s.replace("'", "''")
    return {"expr": {"Literal": {"Value": f"'{esc}'"}}}


def lit_bool(b: bool) -> dict:
    return {"expr": {"Literal": {"Value": "true" if b else "false"}}}


def lit_num(n: str) -> dict:
    return {"expr": {"Literal": {"Value": n}}}


def make_vc_container(
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    vtype: str,
    title: str | None = None,
    query_state: dict | None = None,
    sort_def: dict | None = None,
    objects: dict | None = None,
    vc_objects: dict | None = None,
    filters: list[dict] | None = None,
) -> dict:
    visual: dict = {
        "visualType": vtype,
        "drillFilterOtherVisuals": True,
    }
    if query_state:
        q: dict = {"queryState": query_state}
        if sort_def:
            q["sortDefinition"] = sort_def
        visual["query"] = q
    if objects:
        visual["objects"] = objects

    vc_objs = dict(vc_objects) if vc_objects else {}
    if title is not None:
        vc_objs["title"] = [
            {
                "properties": {
                    "show": lit_bool(True),
                    "text": lit_str(title),
                    "fontSize": lit_num("11D"),
                    "fontColor": {"solid": {"color": lit_str("#0F172A")}},
                }
            }
        ]
    if vc_objs:
        visual["visualContainerObjects"] = vc_objs

    doc: dict = {
        "$schema": SCHEMA_VISUAL,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": visual,
    }
    if filters:
        doc["filterConfig"] = {"filters": filters}
    return doc


def make_header_banner(name: str, z: int, title_text: str, subtitle_text: str) -> dict:
    return make_vc_container(
        name=name,
        x=0,
        y=0,
        w=1280,
        h=56,
        z=z,
        vtype="textbox",
        objects={
            "general": [
                {
                    "properties": {
                        "paragraphs": [
                            {
                                "textRuns": [
                                    {
                                        "value": title_text,
                                        "textStyle": {
                                            "fontWeight": "bold",
                                            "fontSize": "15pt",
                                            "fontFamily": "Segoe UI",
                                            "color": "#FFFFFF",
                                        },
                                    }
                                ]
                            },
                            {
                                "textRuns": [
                                    {
                                        "value": subtitle_text,
                                        "textStyle": {
                                            "fontSize": "9.5pt",
                                            "fontFamily": "Segoe UI",
                                            "color": "#CBD5E1",
                                        },
                                    }
                                ]
                            },
                        ]
                    }
                }
            ]
        },
        vc_objects={
            "background": [{"properties": {"show": lit_bool(True), "color": {"solid": {"color": lit_str("#0F172A")}}, "transparency": lit_num("0D")}}],
            "border": [{"properties": {"show": lit_bool(False)}}],
        },
    )


def make_footer_banner(name: str, z: int) -> dict:
    return make_vc_container(
        name=name,
        x=16,
        y=694,
        w=1248,
        h=22,
        z=z,
        vtype="textbox",
        objects={
            "general": [
                {
                    "properties": {
                        "paragraphs": [
                            {
                                "textRuns": [
                                    {
                                        "value": "Fuente oficial: INGEMMET / GEOCATMIN (Nov 2026) · Modelos IA (Random Forest, SVM y Redes Neuronales) · Percentiles de favorabilidad predictiva: orientan exploración e inversión; no constituyen reservas ni reemplazan validación en campo.",
                                        "textStyle": {
                                            "fontSize": "8pt",
                                            "fontFamily": "Segoe UI",
                                            "color": "#475569",
                                        },
                                    }
                                ]
                            }
                        ]
                    }
                }
            ]
        },
        vc_objects={
            "background": [{"properties": {"show": lit_bool(False)}}],
            "border": [{"properties": {"show": lit_bool(False)}}],
        },
    )


def make_slicer(name: str, x: float, y: float, w: float, h: float, z: int, title: str, entity: str, prop: str) -> dict:
    return make_vc_container(
        name=name,
        x=x,
        y=y,
        w=w,
        h=h,
        z=z,
        vtype="slicer",
        title=None,
        query_state={"Values": {"projections": [col_proj(entity, prop, active=True)]}},
        objects={
            "data": [{"properties": {"mode": lit_str("Dropdown")}}],
            "header": [{"properties": {"show": lit_bool(True), "text": lit_str(title), "fontSize": lit_num("9D"), "fontColor": {"solid": {"color": lit_str("#334155")}}}}],
        },
    )


def make_card(name: str, x: float, y: float, w: float, h: float, z: int, title: str, msr_name: str, accent_hex: str = "#0F172A") -> dict:
    return make_vc_container(
        name=name,
        x=x,
        y=y,
        w=w,
        h=h,
        z=z,
        vtype="card",
        title=title,
        query_state={"Values": {"projections": [msr_proj("_Medidas", msr_name)]}},
        objects={
            "categoryLabels": [{"properties": {"show": lit_bool(False)}}],
            "labels": [
                {
                    "properties": {
                        "fontSize": lit_num("18D"),
                        "labelDisplayUnits": lit_num("1D"),
                        "color": {"solid": {"color": lit_str(accent_hex)}},
                    }
                }
            ],
        },
    )


def make_azure_map(
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    title: str,
    lat_entity: str,
    lon_entity: str,
    size_proj: dict,
    series_proj: dict | None = None,
    tooltips: list[dict] | None = None,
    filters: list[dict] | None = None,
) -> dict:
    # CRITICAL: No "Category" projection alongside Lat/Lon so Azure Maps renders cleanly without any aggregation error!
    qs: dict = {
        "Y": {"projections": [col_proj(lat_entity, "Latitud")]},
        "X": {"projections": [col_proj(lon_entity, "Longitud")]},
        "Size": {"projections": [size_proj]},
    }
    if series_proj:
        qs["Series"] = {"projections": [series_proj]}
    if tooltips:
        qs["Tooltips"] = {"projections": tooltips}

    return make_vc_container(
        name=name,
        x=x,
        y=y,
        w=w,
        h=h,
        z=z,
        vtype="azureMap",
        title=title,
        query_state=qs,
        objects={
            "mapControls": [
                {
                    "properties": {
                        "defaultStyle": lit_str("grayscale_light"),
                        "showStylePicker": lit_bool(True),
                        "showNavigationControls": lit_bool(True),
                        "showSelectionControl": lit_bool(False),
                    }
                }
            ],
            "bubbleLayer": [
                {
                    "properties": {
                        "show": lit_bool(True),
                        "minBubbleRadius": lit_num("5L"),
                        "maxRadius": lit_num("20L"),
                        "bubbleStrokeWidth": lit_num("1L"),
                        "autoStrokeColor": lit_bool(True),
                    }
                }
            ],
        },
        filters=filters,
    )


def make_bar_chart(
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    title: str,
    vtype: str,
    cat_entity: str,
    cat_prop: str,
    y_projs: list[dict],
    sort_msr_name: str,
    color_hex: str | None = None,
    series_proj: dict | None = None,
) -> dict:
    objs: dict = {
        "labels": [{"properties": {"show": lit_bool(True), "fontSize": lit_num("9D")}}],
        "categoryAxis": [
            {
                "properties": {
                    "fontSize": lit_num("9D"),
                    "showAxisTitle": lit_bool(False),
                    "maxMarginFactor": lit_num("38L"),
                }
            }
        ],
        "valueAxis": [{"properties": {"fontSize": lit_num("9D"), "showAxisTitle": lit_bool(False)}}],
    }
    if color_hex and len(y_projs) == 1 and not series_proj:
        objs["dataPoint"] = [{"properties": {"fill": {"solid": {"color": lit_str(color_hex)}}}}]

    qs: dict = {
        "Category": {"projections": [col_proj(cat_entity, cat_prop, active=True)]},
        "Y": {"projections": y_projs},
    }
    if series_proj:
        qs["Series"] = {"projections": [series_proj]}

    return make_vc_container(
        name=name,
        x=x,
        y=y,
        w=w,
        h=h,
        z=z,
        vtype=vtype,
        title=title,
        query_state=qs,
        sort_def=sort_by_msr("_Medidas", sort_msr_name, "Descending"),
        objects=objs,
    )


def make_table(
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    title: str,
    values_projs: list[dict],
    sort_def: dict | None = None,
) -> dict:
    return make_vc_container(
        name=name,
        x=x,
        y=y,
        w=w,
        h=h,
        z=z,
        vtype="tableEx",
        title=title,
        query_state={"Values": {"projections": values_projs}},
        sort_def=sort_def,
        objects={
            "columnHeaders": [{"properties": {"fontSize": lit_num("9D"), "bold": lit_bool(True)}}],
            "values": [{"properties": {"fontSize": lit_num("9D")}}],
        },
    )


def raw_lit_str(s: str) -> dict:
    esc = s.replace("'", "''")
    return {"Literal": {"Value": f"'{esc}'"}}


def filter_cat_not_equal(entity: str, prop: str, val: str) -> dict:
    return {
        "name": stable_guid(f"flt.{entity}.{prop}.{val}")[:20],
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": entity, "Type": 0}],
            "Where": [
                {
                    "Condition": {
                        "Not": {
                            "Expression": {
                                "In": {
                                    "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                                    "Values": [[raw_lit_str(val)]],
                                }
                            }
                        }
                    }
                }
            ],
        },
    }


def filter_cat_in(entity: str, prop: str, vals: list[str]) -> dict:
    return {
        "name": stable_guid(f"fltin.{entity}.{prop}.{'_'.join(vals)}")[:20],
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}},
        "type": "Categorical",
        "filter": {
            "Version": 2,
            "From": [{"Name": "t", "Entity": entity, "Type": 0}],
            "Where": [
                {
                    "Condition": {
                        "In": {
                            "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                            "Values": [[raw_lit_str(v)] for v in vals],
                        }
                    }
                }
            ],
        },
    }


def build_theme_json() -> dict:
    return {
        "name": "IngemmetInvestorEditorial",
        "dataColors": [
            "#059669",  # Emerald - Libre / Oportunidad
            "#1E40AF",  # Cobalt - Concesionado / Corporativo
            "#D97706",  # Mining Gold - Alta Favorabilidad / Oro
            "#DC2626",  # Coral Red - ANP / Restricción
            "#0891B2",  # Cyan - Polimetálico
            "#7C3AED",  # Violet - Críticos
            "#475569",  # Slate
            "#0D9488",  # Teal
        ],
        "background": "#FFFFFF",
        "foreground": "#0F172A",
        "tableAccent": "#1E40AF",
        "good": "#059669",
        "neutral": "#D97706",
        "bad": "#DC2626",
        "textClasses": {
            "callout": {"fontSize": 20, "fontFace": "Segoe UI Bold", "color": "#0F172A"},
            "title": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": "#0F172A"},
            "header": {"fontSize": 10, "fontFace": "Segoe UI Semibold", "color": "#1E293B"},
            "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": "#334155"},
        },
        "visualStyles": {
            "page": {
                "*": {
                    "background": [{"color": {"solid": {"color": "#F1F5F9"}}, "transparency": 0}]
                }
            },
            "*": {
                "*": {
                    "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                    "border": [{"show": True, "color": {"solid": {"color": "#E2E8F0"}}, "radius": 8}],
                    "visualHeader": [{"foreground": {"solid": {"color": "#64748B"}}}],
                }
            },
        },
    }


def write_pbir_v4_report(rep_dir: Path) -> None:
    # Clean any stale legacy report.json or old pages
    legacy_rep = rep_dir / "report.json"
    if legacy_rep.exists():
        legacy_rep.unlink()
    pages_root = rep_dir / "definition" / "pages"
    if pages_root.exists():
        shutil.rmtree(pages_root)

    res_dir = rep_dir / "StaticResources" / "RegisteredResources"
    def_dir = rep_dir / "definition"
    res_dir.mkdir(parents=True, exist_ok=True)
    pages_root.mkdir(parents=True, exist_ok=True)

    # 1. definition.pbir v4.0
    pbir = {
        "$schema": SCHEMA_PBIR,
        "version": "4.0",
        "datasetReference": {"byPath": {"path": "../INGEMMET_Prospectividad_IA.SemanticModel"}},
    }
    (rep_dir / "definition.pbir").write_text(json.dumps(pbir, indent=2), encoding="utf-8")

    # 2. definition/version.json
    (def_dir / "version.json").write_text(
        json.dumps({"$schema": SCHEMA_VERSION, "version": "2.0.0"}, indent=2),
        encoding="utf-8",
    )

    # 3. Custom theme
    theme_name = "IngemmetInvestorTheme.json"
    (res_dir / theme_name).write_text(json.dumps(build_theme_json(), indent=2, ensure_ascii=False), encoding="utf-8")

    # 4. definition/report.json
    report_def = {
        "$schema": SCHEMA_REPORT,
        "themeCollection": {
            "baseTheme": {
                "name": "CY24SU10",
                "reportVersionAtImport": {"visual": "1.8.95", "report": "2.0.95", "page": "1.3.95"},
                "type": "SharedResources",
            },
            "customTheme": {
                "name": theme_name,
                "reportVersionAtImport": {"visual": "2.15.0", "report": "3.4.0", "page": "2.1.0"},
                "type": "RegisteredResources",
            },
        },
        "resourcePackages": [
            {
                "name": "SharedResources",
                "type": "SharedResources",
                "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}],
            },
            {
                "name": "RegisteredResources",
                "type": "RegisteredResources",
                "items": [{"name": theme_name, "path": theme_name, "type": "CustomTheme"}],
            },
        ],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "exportDataMode": "AllowSummarized",
            "defaultDrillFilterOtherVisuals": True,
            "allowChangeFilterTypes": True,
            "useEnhancedTooltips": False,
        },
        "linguisticSchemaSyncVersion": 2,
    }
    (def_dir / "report.json").write_text(json.dumps(report_def, indent=2), encoding="utf-8")

    # ---------------- Define 5 Pages ----------------
    pages_spec = []

    # PAGE 1: Resumen Ejecutivo
    p1_vcs = [
        make_header_banner(
            "p1_hdr", 100,
            "PROSPECTIVIDAD MINERAL CON IA EN EL PERÚ — RESUMEN EJECUTIVO",
            "3 estudios oficiales INGEMMET: Franja Costera (8), Áncash–La Libertad (5) y Litio Sur (1) · 14 modelos estandarizados (0–100%)",
        ),
        make_slicer("p1_sl_min", 16, 60, 340, 64, 200, "Mineral / Sistema IA", "Dim_Mineral", "Nombre_Mineral"),
        make_slicer("p1_sl_dep", 368, 60, 240, 64, 300, "Departamento", "Dim_Departamento", "Departamento"),
        make_slicer("p1_sl_cat", 620, 60, 240, 64, 400, "Categoría de Recurso", "Dim_Mineral", "Categoria"),
        make_slicer("p1_sl_cls", 872, 60, 392, 64, 500, "Estrategia Exploratoria", "Fact_Prospectividad_Distrito", "Clasificacion_Exploracion"),

        make_card("p1_k1", 16, 130, 240, 76, 600, "Área Muy Alta >=P90 (km²)", "Área Muy Alta >=P90 (km²)", "#1E40AF"),
        make_card("p1_k2", 268, 130, 240, 76, 700, "Área Libre P90 (km²)", "Área Libre Oportunidad P90 (km²)", "#059669"),
        make_card("p1_k3", 520, 130, 240, 76, 800, "% Brecha Terreno Libre", "% Brecha de Oportunidad Libre", "#059669"),
        make_card("p1_k4", 772, 130, 240, 76, 900, "Distritos con Anomalía P90", "Distritos con Anomalía P90", "#D97706"),
        make_card("p1_k5", 1024, 130, 240, 76, 1000, "Distritos Greenfield Prior.", "Distritos Greenfield Prioritarios", "#0F172A"),

        make_azure_map(
            "p1_map", 16, 214, 616, 474, 1100,
            "Mapa Distrital: Áreas >= P90 y Estrategia Exploratoria",
            "Dim_Distrito", "Dim_Distrito",
            msr_proj("_Medidas", "Área Muy Alta >=P90 (km²)"),
            series_proj=col_proj("Fact_Prospectividad_Distrito", "Clasificacion_Exploracion"),
            tooltips=[
                col_proj("Dim_Distrito", "Distrito_Completo", display_name="Distrito"),
                msr_proj("_Medidas", "Área Libre P90 Distrito (km²)", display_name="Libre P90 (km²)"),
                msr_proj("_Medidas", "IOI Máximo", display_name="IOI"),
            ],
        ),
        make_bar_chart(
            "p1_bar_ioi", 644, 214, 620, 232, 1200,
            "Top 8 Distritos por Índice de Oportunidad de Inversión (IOI 0-100)",
            "clusteredBarChart",
            "Dim_Distrito", "Distrito_Completo",
            [msr_proj("_Medidas", "Top 8 Distritos — IOI")],
            "Top 8 Distritos — IOI",
            color_hex="#059669",
        ),
        make_bar_chart(
            "p1_bar_op", 644, 454, 620, 234, 1300,
            "Brecha Territorial >= P90 por Mineral (Libre vs. Concesionado vs. ANP)",
            "barChart",
            "Dim_Mineral", "Nombre_Mineral",
            [
                msr_proj("_Medidas", "Área Libre Oportunidad P90 (km²)", display_name="Libre (km²)"),
                msr_proj("_Medidas", "Área Concesionada P90 (km²)", display_name="Concesionado (km²)"),
                msr_proj("_Medidas", "Área ANP/Restringida P90 (km²)", display_name="ANP (km²)"),
            ],
            "Área Total Zona P90 (km²)",
        ),
        make_footer_banner("p1_ftr", 1400),
    ]
    pages_spec.append(("Page01_Resumen", "01 | Resumen Ejecutivo", p1_vcs))

    # PAGE 2: Radar Greenfield
    p2_vcs = [
        make_header_banner(
            "p2_hdr", 100,
            "RADAR GREENFIELD — ZONAS >= P90 LIBRES DE CONCESIÓN Y FUERA DE ANP",
            "Priorización de terreno libre con alta favorabilidad geológica predictiva para nuevas campañas de exploración",
        ),
        make_slicer("p2_sl_min", 16, 60, 340, 64, 200, "Mineral / Sistema IA", "Dim_Mineral", "Nombre_Mineral"),
        make_slicer("p2_sl_dep", 368, 60, 260, 64, 300, "Departamento", "Dim_Departamento", "Departamento"),
        make_slicer("p2_sl_mac", 640, 60, 240, 64, 400, "Macrorregión", "Dim_Departamento", "Macroregion"),
        make_slicer("p2_sl_cls", 892, 60, 372, 64, 500, "Estrategia Exploratoria", "Fact_Prospectividad_Distrito", "Clasificacion_Exploracion"),

        make_card("p2_k1", 16, 130, 302, 76, 600, "Superficie Libre >=P90 (km²)", "Área Libre Oportunidad P90 (km²)", "#059669"),
        make_card("p2_k2", 330, 130, 302, 76, 700, "% Terreno Libre vs Total P90", "% Brecha de Oportunidad Libre", "#059669"),
        make_card("p2_k3", 644, 130, 302, 76, 800, "Hotspots Grilla 2.5km Libres P90", "Celdas Greenfield en P90", "#D97706"),
        make_card("p2_k4", 958, 130, 306, 76, 900, "IOI Máximo del Filtro", "IOI Máximo", "#1E40AF"),

        make_azure_map(
            "p2_map", 16, 214, 560, 474, 1000,
            "Mapa de Celdas Greenfield (>= P90 y 100% Libres de Concesión)",
            "Fact_Grilla_Multimineral", "Fact_Grilla_Multimineral",
            msr_proj("_Medidas", "Índice Multimineral Promedio"),
            series_proj=col_proj("Fact_Grilla_Multimineral", "Mineral_Dominante"),
            tooltips=[
                col_proj("Fact_Grilla_Multimineral", "Distrito"),
                col_proj("Fact_Grilla_Multimineral", "Departamento"),
                msr_proj("_Medidas", "Minerales P90 en Celda", display_name="Minerales P90"),
            ],
            filters=[filter_cat_in("Fact_Grilla_Multimineral", "Es_Oportunidad_Greenfield", ["Sí"])],
        ),
        make_bar_chart(
            "p2_bar_lib", 588, 214, 676, 232, 1100,
            "Top 8 Distritos por Superficie Libre en >= P90 (km²)",
            "clusteredBarChart",
            "Dim_Distrito", "Distrito_Completo",
            [msr_proj("_Medidas", "Top 8 Distritos — Área Libre P90 (km²)")],
            "Top 8 Distritos — Área Libre P90 (km²)",
            color_hex="#059669",
        ),
        make_table(
            "p2_tbl", 588, 454, 676, 234, 1200,
            "Ranking Accionable de Distritos para Exploración Greenfield",
            [
                col_proj("Dim_Distrito", "Distrito_Completo", display_name="Distrito — Departamento"),
                col_proj("Dim_Mineral", "Nombre_Corto", display_name="Mineral"),
                col_proj("Fact_Prospectividad_Distrito", "Clasificacion_Exploracion", display_name="Estrategia"),
                msr_proj("_Medidas", "Área Libre P90 Distrito (km²)", display_name="Libre (km²)"),
                msr_proj("_Medidas", "% Libre en P90 Distrital", display_name="% Libre"),
                msr_proj("_Medidas", "Percentil Máximo", display_name="Fav. IA"),
                msr_proj("_Medidas", "IOI Máximo", display_name="IOI"),
            ],
            sort_def=sort_by_msr("_Medidas", "IOI Máximo", "Descending"),
        ),
        make_footer_banner("p2_ftr", 1300),
    ]
    pages_spec.append(("Page02_Greenfield", "02 | Radar Greenfield", p2_vcs))

    # PAGE 3: Minerales Críticos & Polimetálicos
    p3_vcs = [
        make_header_banner(
            "p3_hdr", 100,
            "MINERALES CRÍTICOS & CONVERGENCIA POLIMETÁLICA (FRANJA COSTERA)",
            "Grilla regular 2.5 km × 2.5 km · Co-ocurrencia simultánea de Au, Co, Ni, TREO, U, As, VMS e IOCG",
        ),
        make_slicer("p3_sl_dep", 16, 60, 280, 64, 200, "Departamento", "Dim_Departamento", "Departamento"),
        make_slicer("p3_sl_est", 308, 60, 300, 64, 300, "Estado Territorial", "Fact_Grilla_Multimineral", "Estado_Territorial"),
        make_slicer("p3_sl_dom", 620, 60, 280, 64, 400, "Mineral Dominante", "Fact_Grilla_Multimineral", "Mineral_Dominante"),
        make_slicer("p3_sl_conv", 912, 60, 352, 64, 500, "Nivel de Convergencia", "Fact_Grilla_Multimineral", "Categoria_Convergencia"),

        make_card("p3_k1", 16, 130, 302, 76, 600, "Celdas Evaluadas (2.5×2.5 km)", "Celdas Evaluadas (2.5 km)", "#0F172A"),
        make_card("p3_k2", 330, 130, 302, 76, 700, "Celdas Polimetálicas (>=2 P90)", "Celdas Polimetálicas (>=2 en P90)", "#0891B2"),
        make_card("p3_k3", 644, 130, 302, 76, 800, "Hotspots Críticos (>=3 P90)", "Celdas Multiminerales (>=3 en P90)", "#D97706"),
        make_card("p3_k4", 958, 130, 306, 76, 900, "Índice Multimineral Promedio", "Índice Multimineral Promedio", "#1E40AF"),

        make_azure_map(
            "p3_map", 16, 214, 616, 474, 1000,
            "Convergencia Polimetálica en la Franja Costera (>= 1 Mineral en P90)",
            "Fact_Grilla_Multimineral", "Fact_Grilla_Multimineral",
            msr_proj("_Medidas", "Minerales P90 en Celda"),
            series_proj=col_proj("Fact_Grilla_Multimineral", "Mineral_Dominante"),
            tooltips=[
                col_proj("Fact_Grilla_Multimineral", "Distrito"),
                col_proj("Fact_Grilla_Multimineral", "Estado_Territorial", display_name="Estado"),
                msr_proj("_Medidas", "Índice Multimineral Promedio", display_name="Índ. Multimineral"),
            ],
            filters=[filter_cat_not_equal("Fact_Grilla_Multimineral", "Categoria_Convergencia", "Fondo (<P90)")],
        ),
        make_bar_chart(
            "p3_bar_dom", 644, 214, 620, 224, 1100,
            "Celdas Polimetálicas (>= 2 en P90) por Mineral Dominante",
            "clusteredBarChart",
            "Fact_Grilla_Multimineral", "Mineral_Dominante",
            [msr_proj("_Medidas", "Celdas Polimetálicas (>=2 en P90)")],
            "Celdas Polimetálicas (>=2 en P90)",
            color_hex="#0891B2",
        ),
        make_table(
            "p3_tbl_corr", 644, 446, 620, 242, 1200,
            "Sinergias Polimetálicas: Correlación entre Pares de Minerales (8×8)",
            [
                col_proj("Fact_Correlacion_Minerales", "Mineral_A_Nombre", display_name="Mineral A"),
                col_proj("Fact_Correlacion_Minerales", "Mineral_B_Nombre", display_name="Mineral B"),
                col_proj("Fact_Correlacion_Minerales", "Correlacion_Pearson", display_name="Correlación"),
                col_proj("Fact_Correlacion_Minerales", "Celdas_Coincidencia_P85", display_name="Celdas P85"),
                col_proj("Fact_Correlacion_Minerales", "Sinergia_Nivel", display_name="Sinergia"),
            ],
            sort_def=sort_by_col("Fact_Correlacion_Minerales", "Correlacion_Pearson", "Descending"),
        ),
        make_footer_banner("p3_ftr", 1300),
    ]
    p3_vcs[-2]["filterConfig"] = {
        "filters": [filter_cat_not_equal("Fact_Correlacion_Minerales", "Sinergia_Nivel", "Autocorrelación (1.00)")]
    }
    pages_spec.append(("Page03_Multimineral", "03 | Minerales Críticos", p3_vcs))

    # PAGE 4: Catastro y Competencia
    p4_vcs = [
        make_header_banner(
            "p4_hdr", 100,
            "COMPETENCIA Y CATASTRO MINERO EN ZONAS DE ALTA FAVORABILIDAD (>= P85)",
            "Derechos mineros vigentes limpios · Separación entre corporaciones mineras y entidades públicas de infraestructura",
        ),
        make_slicer("p4_sl_min", 16, 60, 300, 64, 200, "Mineral / Sistema IA", "Dim_Mineral", "Nombre_Mineral"),
        make_slicer("p4_sl_dep", 328, 60, 240, 64, 300, "Departamento", "Dim_Departamento", "Departamento"),
        make_slicer("p4_sl_est", 580, 60, 220, 64, 400, "Estado Catastral", "Fact_Catastro_Prospectividad", "Estado_Catastro"),
        make_slicer("p4_sl_sus", 812, 60, 200, 64, 500, "Sustancia", "Fact_Catastro_Prospectividad", "Sustancia"),
        make_slicer("p4_sl_tip", 1024, 60, 240, 64, 600, "Tipo de Titular", "Fact_Catastro_Prospectividad", "Tipo_Titular"),

        make_card("p4_k1", 16, 130, 302, 76, 700, "Concesiones en Zona Alta (>=P85)", "Concesiones en Zona Alta", "#1E40AF"),
        make_card("p4_k2", 330, 130, 302, 76, 800, "Hectáreas Acumuladas en >=P90", "Hectáreas Concesionadas en P90", "#D97706"),
        make_card("p4_k3", 644, 130, 302, 76, 900, "Empresas Mineras Activas", "Empresas Mineras Activas", "#0F172A"),
        make_card("p4_k4", 958, 130, 306, 76, 1000, "Área Concesionada P90 (km²)", "Área Concesionada P90 (km²)", "#1E40AF"),

        make_bar_chart(
            "p4_bar_tit", 16, 214, 620, 256, 1100,
            "Top 8 Titulares Mineros (Hectáreas en >= P90, excl. Entidades Públicas)",
            "clusteredBarChart",
            "Fact_Catastro_Prospectividad", "Titular",
            [msr_proj("_Medidas", "Top 8 Titulares Mineros (ha P90)")],
            "Top 8 Titulares Mineros (ha P90)",
            color_hex="#1E40AF",
        ),
        make_bar_chart(
            "p4_bar_est", 648, 214, 616, 256, 1200,
            "Hectáreas en >= P90 por Estado Catastral y Sustancia",
            "barChart",
            "Fact_Catastro_Prospectividad", "Estado_Catastro",
            [msr_proj("_Medidas", "Hectáreas Concesionadas en P90")],
            "Hectáreas Concesionadas en P90",
            series_proj=col_proj("Fact_Catastro_Prospectividad", "Sustancia"),
        ),
        make_table(
            "p4_tbl", 16, 478, 1248, 210, 1300,
            "Explorador de Concesiones en Zonas de Alta Favorabilidad (>= P85)",
            [
                col_proj("Fact_Catastro_Prospectividad", "Concesion", display_name="Concesión"),
                col_proj("Fact_Catastro_Prospectividad", "Titular", display_name="Titular"),
                col_proj("Fact_Catastro_Prospectividad", "Tipo_Titular", display_name="Tipo Titular"),
                col_proj("Fact_Catastro_Prospectividad", "Estado_Catastro", display_name="Estado"),
                col_proj("Fact_Catastro_Prospectividad", "Sustancia", display_name="Sustancia"),
                col_proj("Fact_Catastro_Prospectividad", "Tamano_Concesion", display_name="Tamaño"),
                col_proj("Dim_Mineral", "Nombre_Corto", display_name="Mineral"),
                col_proj("Fact_Catastro_Prospectividad", "Area_En_P90_ha", display_name="Ha en P90"),
                col_proj("Fact_Catastro_Prospectividad", "Percentil_Max", display_name="Fav. IA"),
            ],
            sort_def=sort_by_col("Fact_Catastro_Prospectividad", "Area_En_P90_ha", "Descending"),
        ),
        make_footer_banner("p4_ftr", 1400),
    ]
    pages_spec.append(("Page04_Catastro", "04 | Catastro y Competencia", p4_vcs))

    # PAGE 5: Cartera MINEM 2026
    p5_vcs = [
        make_header_banner(
            "p5_hdr", 100,
            "VALIDACIÓN EMPÍRICA — CARTERA DE PROYECTOS MINEROS INGEMMET / MINEM",
            "Contraste de los modelos de IA frente a minas en producción y proyectos de inversión/exploración 2025–2026",
        ),
        make_slicer("p5_sl_dep", 16, 60, 280, 64, 200, "Departamento", "Dim_Departamento", "Departamento"),
        make_slicer("p5_sl_est", 308, 60, 300, 64, 300, "Etapa de Inversión", "Fact_Proyectos_Mineros", "Etapa_Inversion"),
        make_slicer("p5_sl_anom", 620, 60, 260, 64, 400, "¿Validado en P90 IA?", "Fact_Proyectos_Mineros", "En_Anomalia_P90"),
        make_slicer("p5_sl_tipo", 892, 60, 372, 64, 500, "Tipo de Registro", "Fact_Proyectos_Mineros", "Tipo_Registro"),

        make_card("p5_k1", 16, 130, 240, 76, 600, "Proyectos Evaluados", "Proyectos Mineros Evaluados", "#0F172A"),
        make_card("p5_k2", 268, 130, 240, 76, 700, "Proyectos en Anomalía P90", "Proyectos en Anomalía P90", "#059669"),
        make_card("p5_k3", 520, 130, 240, 76, 800, "% Validados por IA (>=P90)", "% Proyectos Validados por IA", "#059669"),
        make_card("p5_k4", 772, 130, 240, 76, 900, "Inversión 2025-26 (US$ M)", "Inversión Cartera 2025-26 (US$ M)", "#1E40AF"),
        make_card("p5_k5", 1024, 130, 240, 76, 1000, "Exploración 2025-26 (US$ M)", "Exploración Cartera 2025-26 (US$ M)", "#D97706"),

        make_azure_map(
            "p5_map", 16, 214, 560, 474, 1100,
            "Mapa de Proyectos MINEM/INGEMMET por Favorabilidad IA",
            "Fact_Proyectos_Mineros", "Fact_Proyectos_Mineros",
            msr_proj("_Medidas", "Score IA Proyecto"),
            series_proj=col_proj("Fact_Proyectos_Mineros", "En_Anomalia_P90"),
            tooltips=[
                col_proj("Fact_Proyectos_Mineros", "Unidad"),
                col_proj("Fact_Proyectos_Mineros", "Etapa_Inversion", display_name="Etapa"),
                col_proj("Fact_Proyectos_Mineros", "Mineral_IA_Nombre", display_name="Mineral IA"),
                msr_proj("_Medidas", "Inversión Cartera 2025-26 (US$ M)", display_name="Inv. 25-26 (US$ M)"),
            ],
        ),
        make_table(
            "p5_tbl", 588, 214, 676, 474, 1200,
            "Detalle de Operaciones y Proyectos Evaluados por los 14 Modelos IA",
            [
                col_proj("Fact_Proyectos_Mineros", "Unidad", display_name="Unidad"),
                col_proj("Fact_Proyectos_Mineros", "Etapa_Inversion", display_name="Etapa"),
                col_proj("Fact_Proyectos_Mineros", "Departamento", display_name="Depto."),
                col_proj("Fact_Proyectos_Mineros", "Metales_Principales", display_name="Metales"),
                col_proj("Fact_Proyectos_Mineros", "Mineral_IA_Nombre", display_name="Modelo IA"),
                col_proj("Fact_Proyectos_Mineros", "Max_Score_IA", display_name="Fav. IA"),
                col_proj("Fact_Proyectos_Mineros", "En_Anomalia_P90", display_name="P90"),
                col_proj("Fact_Proyectos_Mineros", "Inversion_25_26_MUSD", display_name="Inv. US$M"),
            ],
            sort_def=sort_by_col("Fact_Proyectos_Mineros", "Max_Score_IA", "Descending"),
        ),
        make_footer_banner("p5_ftr", 1300),
    ]
    pages_spec.append(("Page05_Proyectos", "05 | Cartera MINEM 2026", p5_vcs))

    # Write pages.json and each page/visual JSON
    pages_meta = {
        "$schema": SCHEMA_PAGES,
        "pageOrder": [p[0] for p in pages_spec],
        "activePageName": pages_spec[0][0],
    }
    (pages_root / "pages.json").write_text(json.dumps(pages_meta, indent=2), encoding="utf-8")

    for pid, disp_name, vcs in pages_spec:
        pdir = pages_root / pid
        vdir = pdir / "visuals"
        vdir.mkdir(parents=True, exist_ok=True)
        page_obj = {
            "$schema": SCHEMA_PAGE,
            "name": pid,
            "displayName": disp_name,
            "displayOption": "FitToPage",
            "height": 720,
            "width": 1280,
        }
        (pdir / "page.json").write_text(json.dumps(page_obj, indent=2, ensure_ascii=False), encoding="utf-8")
        for vc in vcs:
            vc_dir = vdir / vc["name"]
            vc_dir.mkdir(parents=True, exist_ok=True)
            (vc_dir / "visual.json").write_text(json.dumps(vc, indent=2, ensure_ascii=False), encoding="utf-8")


def generate_executive_summary() -> None:
    dim_m = pd.read_csv(config.OUTPUT_DIR / "Dim_Mineral.csv")
    dim_d = pd.read_csv(config.OUTPUT_DIR / "Dim_Distrito.csv", dtype={"UBIGEO": str})
    f_dist = pd.read_csv(config.OUTPUT_DIR / "Fact_Prospectividad_Distrito.csv", dtype={"UBIGEO": str})
    f_opor = pd.read_csv(config.OUTPUT_DIR / "Fact_Oportunidad_Territorial.csv")
    f_grilla = pd.read_csv(config.OUTPUT_DIR / "Fact_Grilla_Multimineral.csv", dtype={"UBIGEO": str})
    f_corr = pd.read_csv(config.OUTPUT_DIR / "Fact_Correlacion_Minerales.csv")
    f_cat = pd.read_csv(config.OUTPUT_DIR / "Fact_Catastro_Prospectividad.csv")
    f_proy = pd.read_csv(config.OUTPUT_DIR / "Fact_Proyectos_Mineros.csv", dtype={"UBIGEO": str})

    m_names = dict(zip(dim_m["Mineral_ID"], dim_m["Nombre_Mineral"]))
    f_dist_m = f_dist.merge(dim_d[["UBIGEO", "Departamento", "Provincia", "Distrito", "Distrito_Completo"]], on="UBIGEO", how="left")

    # Summary Markdown
    lines = [
        "# Resumen Ejecutivo para Inversionistas: Prospectividad Mineral con IA (INGEMMET / GEOCATMIN)",
        "",
        "> **Nota metodológica:** Los puntajes corresponden a **percentiles de favorabilidad geológica predictiva (0–100%)** publicados oficialmente por INGEMMET en sus **3 estudios de Inteligencia Artificial**: Franja Costera Central (nov 2026, 8 modelos), Sur del Perú (Litio RF-MLP) y **Áncash–La Libertad** (5 modelos Random Forest estandarizados a percentiles). Orientan la priorización exploratoria y de capital; no constituyen reservas ni reemplazan confirmación en campo.",
        "",
        "## 1. Cobertura Oficial del Modelo (14 Modelos · 3 Estudios)",
        f"- **Modelos evaluados:** {len(dim_m)} (`{', '.join(dim_m['Nombre_Corto'].tolist())}`)",
        f"- **Territorio cubierto:** {len(dim_d):,} distritos en {dim_d['Departamento'].nunique()} departamentos *(Nota: los demás departamentos del Perú aún no cuentan con rasters de IA publicados por INGEMMET en GEOCATMIN)*",
        f"- **Grilla multimineral (2.5 km × 2.5 km, Franja Costera Central):** {len(f_grilla):,} celdas ({len(f_grilla[f_grilla['Es_Oportunidad_Greenfield'] == 'Sí']):,} celdas Greenfield >= P90 libres)",
        f"- **Catastro Minero en zonas >= P85:** {f_cat['CODIGOU'].nunique():,} derechos mineros vigentes ({f_cat[f_cat['Tipo_Titular'] == 'Empresa Minera / Corporativo']['Titular'].nunique():,} empresas mineras identificadas separadas de entidades públicas)",
        f"- **Cartera MINEM/INGEMMET evaluada:** {len(f_proy):,} proyectos (US$ {f_proy['Inversion_25_26_MUSD'].sum():,.1f} M en inversión 2025–2026)",
        "",
        "## 2. Brecha de Oportunidad Territorial (Zonas Muy Altas >= P90)",
        "",
        "| Mineral | Área Total >= P90 (km²) | Concesionado (km²) | ANP sin Concesión (km²) | Libre / Oportunidad (km²) | % Libre |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    p90_op = f_opor[f_opor["Umbral"] == "Muy Alta (>=0.90)"].groupby("Mineral_ID", sort=False)[
        ["Area_Total_Zona_km2", "Area_Concesionada_Vigente_km2", "Area_Concesion_Y_ANP_km2", "Area_ANP_Restringida_Sin_Concesion_km2", "Area_Libre_Oportunidad_km2"]
    ].sum().reindex(config.ALL_MINERAL_IDS).dropna(how="all")

    for mid, r in p90_op.iterrows():
        tot = r["Area_Total_Zona_km2"]
        conc = r["Area_Concesionada_Vigente_km2"] + r["Area_Concesion_Y_ANP_km2"]
        anp = r["Area_ANP_Restringida_Sin_Concesion_km2"]
        lib = r["Area_Libre_Oportunidad_km2"]
        pct_l = (lib / tot * 100.0) if tot > 0 else 0.0
        lines.append(f"| **{m_names.get(mid, mid)}** | {tot:,.1f} | {conc:,.1f} | {anp:,.1f} | {lib:,.1f} | **{pct_l:.1f}%** |")

    # Top Greenfield IOI opportunities
    lines.extend([
        "",
        "## 3. Top 15 Oportunidades Greenfield por Índice de Oportunidad de Inversión (IOI)",
        "",
        "| # | Distrito — Departamento | Mineral | Clasificación | Área Libre P90 (km²) | % Libre | Favorabilidad IA | IOI (0-100) |",
        "| ---: | :--- | :--- | :--- | ---: | ---: | ---: | ---: |",
    ])
    gf = f_dist_m[f_dist_m["Clasificacion_Exploracion"] == "Greenfield Prioritario"].sort_values(
        ["Indice_Oportunidad_Inversion", "Area_P90_Libre_km2"], ascending=[False, False]
    ).head(15)
    for idx, (_, r) in enumerate(gf.iterrows(), 1):
        lines.append(
            f"| {idx} | {r['Distrito_Completo']} | {m_names.get(r['Mineral_ID'], r['Mineral_ID'])} | {r['Clasificacion_Exploracion']} | "
            f"{r['Area_P90_Libre_km2']:,.2f} | {r['Pct_P90_Libre']*100:.1f}% | {r['Percentil_Max']*100:.1f}% | **{r['Indice_Oportunidad_Inversion']:.1f}** |"
        )

    # Top Mineral Synergies
    lines.extend([
        "",
        "## 4. Top Sinergias Polimetálicas (Franja Costera Central)",
        "",
        "| Par de Minerales | Correlación (Pearson) | Celdas Coincidentes >= P85 | Celdas Coincidentes >= P90 | Nivel de Sinergia |",
        "| :--- | ---: | ---: | ---: | :--- |",
    ])
    top_corr = f_corr[f_corr["Mineral_A"] < f_corr["Mineral_B"]].sort_values("Correlacion_Pearson", ascending=False).head(10)
    for _, r in top_corr.iterrows():
        lines.append(
            f"| **{r['Mineral_A_Nombre']} ↔ {r['Mineral_B_Nombre']}** | {r['Correlacion_Pearson']:.3f} | {int(r['Celdas_Coincidencia_P85']):,} | {int(r['Celdas_Coincidencia_P90']):,} | {r['Sinergia_Nivel']} |"
        )

    # Clean Top Mining Companies (excluding Public Entities)
    lines.extend([
        "",
        "## 5. Top 10 Empresas / Titulares Mineros (Excluyendo Entidades Públicas)",
        "",
        "| # | Titular Minero | Tipo | Concesiones >= P85 | Hectáreas en >= P90 | Mineral Principal |",
        "| ---: | :--- | :--- | ---: | ---: | :--- |",
    ])
    cat_priv = f_cat[f_cat["Tipo_Titular"] != "Entidad Pública / Infraestructura"]
    top_tit = (
        cat_priv.groupby(["Titular", "Tipo_Titular"], as_index=False)
        .agg(
            Concesiones=("CODIGOU", "nunique"),
            Ha_P90=("Area_En_P90_ha", "sum"),
            Mineral=("Mineral_ID", lambda s: s.mode().iloc[0] if not s.mode().empty else ""),
        )
        .sort_values("Ha_P90", ascending=False)
        .head(10)
    )
    for idx, (_, r) in enumerate(top_tit.iterrows(), 1):
        lines.append(f"| {idx} | {r['Titular']} | {r['Tipo_Titular']} | {int(r['Concesiones']):,} | {r['Ha_P90']:,.1f} | {m_names.get(r['Mineral'], r['Mineral'])} |")

    (config.BASE_DIR / "RESUMEN_HALLAZGOS.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    pbi_dir = config.POWERBI_DIR
    proj_name = "INGEMMET_Prospectividad_IA"
    sm_dir = pbi_dir / f"{proj_name}.SemanticModel"
    sm_def = sm_dir / "definition"
    sm_tables = sm_def / "tables"
    rep_dir = pbi_dir / f"{proj_name}.Report"

    if sm_tables.exists():
        shutil.rmtree(sm_tables)
    sm_tables.mkdir(parents=True, exist_ok=True)
    rep_dir.mkdir(parents=True, exist_ok=True)

    # 1. .pbip & definition.pbism
    (pbi_dir / f"{proj_name}.pbip").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
                "version": "1.0",
                "artifacts": [{"report": {"path": f"{proj_name}.Report"}}],
                "settings": {"enableAutoRecovery": True},
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (sm_dir / "definition.pbism").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                "version": "4.2",
                "settings": {},
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 2. database.tmdl & model.tmdl
    (sm_def / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1606\n", encoding="utf-8")
    model_lines = [
        "model Model",
        "\tculture: es-PE",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: es-PE",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
    ]
    for tname in list(TABLE_SCHEMAS.keys()) + ["_Medidas"]:
        model_lines.append(f"ref table {tname}")
    model_lines.append("")
    (sm_def / "model.tmdl").write_text("\n".join(model_lines), encoding="utf-8")

    # 3. relationships.tmdl (10 clean unidirectional star relationships)
    rels = [
        ("Dim_Distrito", "Departamento", "Dim_Departamento", "Departamento"),
        ("Fact_Oportunidad_Territorial", "Departamento", "Dim_Departamento", "Departamento"),
        ("Fact_Catastro_Prospectividad", "Departamento_Principal", "Dim_Departamento", "Departamento"),
        ("Fact_Prospectividad_Distrito", "UBIGEO", "Dim_Distrito", "UBIGEO"),
        ("Fact_Grilla_Multimineral", "UBIGEO", "Dim_Distrito", "UBIGEO"),
        ("Fact_Proyectos_Mineros", "UBIGEO", "Dim_Distrito", "UBIGEO"),
        ("Fact_Prospectividad_Distrito", "Mineral_ID", "Dim_Mineral", "Mineral_ID"),
        ("Fact_Oportunidad_Territorial", "Mineral_ID", "Dim_Mineral", "Mineral_ID"),
        ("Fact_Catastro_Prospectividad", "Mineral_ID", "Dim_Mineral", "Mineral_ID"),
        ("Fact_Correlacion_Minerales", "Mineral_A", "Dim_Mineral", "Mineral_ID"),
    ]
    rel_lines = []
    for ft, fc, tt, tc in rels:
        rid = stable_guid(f"rel.{ft}.{fc}->{tt}.{tc}")
        rel_lines.extend([
            f"relationship {rid}",
            f"\tfromColumn: {ft}.{fc}",
            f"\ttoColumn: {tt}.{tc}",
            "",
        ])
    (sm_def / "relationships.tmdl").write_text("\n".join(rel_lines), encoding="utf-8")

    # 4. Write expressions.tmdl (portable DataFolder parameter) & all 9 table TMDLs + _Medidas
    portable = "--portable" in sys.argv
    data_folder = PORTABLE_DATA_FOLDER if portable else str(config.OUTPUT_DIR.resolve())
    write_expressions_tmdl(sm_def, data_folder)
    for tname, cols in TABLE_SCHEMAS.items():
        write_tmdl_table(sm_tables, tname, cols)
    write_medidas_tmdl(sm_tables)

    # 5. Write PBIR v4.0 Report
    write_pbir_v4_report(rep_dir)

    # 6. Helper docs & summaries
    dax_lines = ["// Medidas DAX v2 — Proyecto Inversionista INGEMMET Prospectividad IA\n"]
    for mname, dax, fmt, folder in MEASURES:
        dax_lines.append(f"// [{folder}] Formato: {fmt}")
        dax_lines.append(f"{mname} = {dax}\n")
    (pbi_dir / "DAX_Measures.dax").write_text("\n".join(dax_lines), encoding="utf-8")

    pq_lines = [
        "// Expresiones Power Query M (UTF-8 + cultura en-US + tipos explícitos + parámetro portable DataFolder)\n",
        "// === Parámetro DataFolder ===",
        f'"{data_folder}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
        "",
    ]
    for tname, cols in TABLE_SCHEMAS.items():
        pq_lines.append(f"// === {tname} ===")
        pq_lines.append(build_m_expression(tname, cols).replace("\t", "    "))
        pq_lines.append("")
    (pbi_dir / "PowerQuery_Load.pq").write_text("\n".join(pq_lines), encoding="utf-8")

    guide = f"""# Guía de Apertura y Actualización en Power BI Desktop

1. **Cierra** Power BI Desktop si estaba abierto con la versión anterior (sin guardar cambios antiguos).
2. Abre: `powerbi/{proj_name}.pbip`
3. **Si clonaste el repositorio en otra ruta/PC**, elige una de estas 2 opciones portables:
   - **Opción A (1 clic en Power BI Desktop):** Ve a **Transformar datos → Editar parámetros → `DataFolder`**, pega tu ruta local a `data\\output` y haz clic en **Actualizar (Refresh)**.
   - **Opción B (1 comando):** Ejecuta `python scripts/04_build_pbip.py` para regenerar automáticamente `DataFolder` con la ruta local de tu máquina.
4. *(Opcional en Azure Maps)*: Puedes añadir `data/output/geo/distritos_franja.geojson` como **Capa de referencia** para mostrar los límites de los 630 distritos.
5. Revisa `RESUMEN_HALLAZGOS.md` para consultar las tablas ejecutivas de resultados verificados.
"""
    (pbi_dir / "GUIA_APERTURA_POWERBI.md").write_text(guide, encoding="utf-8")

    generate_executive_summary()
    print("[SUCCESS] Proyecto PBIR v4.0 + TMDL v2 + RESUMEN_HALLAZGOS.md generados.")


if __name__ == "__main__":
    main()
