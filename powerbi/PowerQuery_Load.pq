// Expresiones Power Query M (UTF-8 + cultura en-US + tipos explícitos + parámetro portable DataFolder)

// === Parámetro DataFolder ===
"C:\ingemmet-prospectividad-minera-ia-powerbi\data\output" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]

// === Dim_Departamento ===
let
                Source = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\") & "\Dim_Departamento.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
                TypedTable = Table.TransformColumnTypes(PromotedHeaders, {{"Departamento", type text}, {"Macroregion", type text}, {"Estudios_IA_Cubiertos", type text}, {"Total_Minerales_Evaluados", Int64.Type}, {"Latitud", type number}, {"Longitud", type number}}, "en-US")
            in
                TypedTable

// === Dim_Mineral ===
let
                Source = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\") & "\Dim_Mineral.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
                TypedTable = Table.TransformColumnTypes(PromotedHeaders, {{"Mineral_ID", type text}, {"Nombre_Mineral", type text}, {"Nombre_Corto", type text}, {"Categoria", type text}, {"Alcance_Geografico", type text}, {"Algoritmo", type text}, {"Demanda_Transicion", type text}, {"Orden_Mineral", Int64.Type}, {"Descripcion", type text}}, "en-US")
            in
                TypedTable

// === Dim_Distrito ===
let
                Source = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\") & "\Dim_Distrito.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
                TypedTable = Table.TransformColumnTypes(PromotedHeaders, {{"UBIGEO", type text}, {"Departamento", type text}, {"Provincia", type text}, {"Distrito", type text}, {"Distrito_Completo", type text}, {"Region_Natural", type text}, {"Area_Distrito_km2", type number}, {"Latitud", type number}, {"Longitud", type number}}, "en-US")
            in
                TypedTable

// === Fact_Prospectividad_Distrito ===
let
                Source = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\") & "\Fact_Prospectividad_Distrito.csv"), [Delimiter=",", Columns=21, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
                TypedTable = Table.TransformColumnTypes(PromotedHeaders, {{"UBIGEO", type text}, {"Mineral_ID", type text}, {"Pixel_Count", Int64.Type}, {"Area_Evaluada_km2", type number}, {"Percentil_Promedio", type number}, {"Percentil_Mediana", type number}, {"Percentil_P90", type number}, {"Percentil_Max", type number}, {"Area_Alta_km2", type number}, {"Area_Muy_Alta_km2", type number}, {"Area_Extrema_km2", type number}, {"Area_P90_Libre_km2", type number}, {"Area_P90_Concesionada_km2", type number}, {"Area_P90_ANP_km2", type number}, {"Pct_Distrito_Muy_Alto", type number}, {"Pct_P90_Libre", type number}, {"Clase_Predominante", type text}, {"Proyectos_Activos_Distrito", Int64.Type}, {"Minerales_P90_En_Distrito", Int64.Type}, {"Clasificacion_Exploracion", type text}, {"Indice_Oportunidad_Inversion", type number}}, "en-US")
            in
                TypedTable

// === Fact_Oportunidad_Territorial ===
let
                Source = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\") & "\Fact_Oportunidad_Territorial.csv"), [Delimiter=",", Columns=11, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
                TypedTable = Table.TransformColumnTypes(PromotedHeaders, {{"Departamento", type text}, {"Mineral_ID", type text}, {"Umbral", type text}, {"Area_Total_Zona_km2", type number}, {"Area_Concesionada_Vigente_km2", type number}, {"Area_Concesion_Y_ANP_km2", type number}, {"Area_ANP_Restringida_Sin_Concesion_km2", type number}, {"Area_Libre_Oportunidad_km2", type number}, {"Pct_Libre", type number}, {"Pct_Concesionado", type number}, {"Pct_Restringido_ANP", type number}}, "en-US")
            in
                TypedTable

// === Fact_Grilla_Multimineral ===
let
                Source = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\") & "\Fact_Grilla_Multimineral.csv"), [Delimiter=",", Columns=24, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
                TypedTable = Table.TransformColumnTypes(PromotedHeaders, {{"Celda_ID", type text}, {"Latitud", type number}, {"Longitud", type number}, {"UBIGEO", type text}, {"Departamento", type text}, {"Provincia", type text}, {"Distrito", type text}, {"Score_Au_IRD", type number}, {"Score_Co", type number}, {"Score_Ni", type number}, {"Score_TREO", type number}, {"Score_U", type number}, {"Score_As", type number}, {"Score_VMS", type number}, {"Score_IOCG", type number}, {"Conteo_Minerales_P85", Int64.Type}, {"Conteo_Minerales_P90", Int64.Type}, {"Indice_Multimineral", type number}, {"Mineral_Dominante", type text}, {"En_Concesion_Vigente", type text}, {"En_ANP_ANAP", type text}, {"Estado_Territorial", type text}, {"Es_Oportunidad_Greenfield", type text}, {"Categoria_Convergencia", type text}}, "en-US")
            in
                TypedTable

// === Fact_Correlacion_Minerales ===
let
                Source = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\") & "\Fact_Correlacion_Minerales.csv"), [Delimiter=",", Columns=9, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
                TypedTable = Table.TransformColumnTypes(PromotedHeaders, {{"Mineral_A", type text}, {"Mineral_A_Nombre", type text}, {"Mineral_B", type text}, {"Mineral_B_Nombre", type text}, {"Correlacion_Pearson", type number}, {"Celdas_Coincidencia_P85", Int64.Type}, {"Celdas_Coincidencia_P90", Int64.Type}, {"Pct_Solapamiento_P85", type number}, {"Sinergia_Nivel", type text}}, "en-US")
            in
                TypedTable

// === Fact_Catastro_Prospectividad ===
let
                Source = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\") & "\Fact_Catastro_Prospectividad.csv"), [Delimiter=",", Columns=18, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
                TypedTable = Table.TransformColumnTypes(PromotedHeaders, {{"CODIGOU", type text}, {"Concesion", type text}, {"Titular", type text}, {"Tipo_Titular", type text}, {"Estado_Catastro", type text}, {"Sustancia", type text}, {"Tamano_Concesion", type text}, {"Hectareas", type number}, {"Departamento_Principal", type text}, {"Provincia", type text}, {"Distrito", type text}, {"Mineral_ID", type text}, {"Percentil_Promedio", type number}, {"Percentil_Max", type number}, {"Area_En_P90_ha", type number}, {"Pct_Concesion_En_P90", type number}, {"Latitud", type number}, {"Longitud", type number}}, "en-US")
            in
                TypedTable

// === Fact_Proyectos_Mineros ===
let
                Source = Csv.Document(File.Contents(Text.TrimEnd(DataFolder, "\") & "\Fact_Proyectos_Mineros.csv"), [Delimiter=",", Columns=42, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
                PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
                TypedTable = Table.TransformColumnTypes(PromotedHeaders, {{"COD_YACMIN", Int64.Type}, {"Unidad", type text}, {"Tipo_Registro", type text}, {"Estado_Proyecto", type text}, {"Etapa_Inversion", type text}, {"Categoria", type text}, {"Tipo_Yacimiento", type text}, {"Franja_Metalogenetica", type text}, {"UBIGEO", type text}, {"Departamento", type text}, {"Provincia", type text}, {"Distrito", type text}, {"Elemento_Principal", type text}, {"Metales_Principales", type text}, {"Elementos_Acompanantes", type text}, {"Cartera_Proy", type text}, {"Inv_2025_MUSD", type number}, {"Inv_2026_MUSD", type number}, {"Inversion_25_26_MUSD", type number}, {"Exp_2025_MUSD", type number}, {"Exp_2026_MUSD", type number}, {"Exploracion_25_26_MUSD", type number}, {"Latitud", type number}, {"Longitud", type number}, {"Score_Au_IRD", type number}, {"Score_Co", type number}, {"Score_Ni", type number}, {"Score_TREO", type number}, {"Score_U", type number}, {"Score_As", type number}, {"Score_VMS", type number}, {"Score_IOCG", type number}, {"Score_Li_Sur", type number}, {"Score_W_Norte", type number}, {"Score_Sn_Norte", type number}, {"Score_Mo_Norte", type number}, {"Score_Li_Norte", type number}, {"Score_Cu_Norte", type number}, {"Max_Score_IA", type number}, {"Mineral_IA_Dominante", type text}, {"Mineral_IA_Nombre", type text}, {"En_Anomalia_P90", type text}}, "en-US")
            in
                TypedTable
