# Prospectividad Mineral con IA en Perú — Pipeline Geo-ETL + Power BI as Code (INGEMMET / GEOCATMIN)

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%7C%20TMDL%20v2%20%7C%20PBIR%20v4.0-F2C811?logo=powerbi&logoColor=black)
![GeoPandas](https://img.shields.io/badge/GeoSpatial-GeoPandas%20%7C%20Rasterio%20%7C%20Shapely-2E7D32)
![Source](https://img.shields.io/badge/Fuente-INGEMMET%20GEOCATMIN-0F172A)
![License](https://img.shields.io/badge/License-MIT-blue)
[![Live Demo](https://img.shields.io/badge/Demo%20Interactiva-GitHub%20Pages-059669?logo=githubpages&logoColor=white)](https://edwardvillanueva.github.io/ingemmet-prospectividad-minera-ia-powerbi/)

> 🌐 **Dashboard Interactivo en Vivo (sin instalar nada):** **[Explorar las 5 vistas interactivas en GitHub Pages](https://edwardvillanueva.github.io/ingemmet-prospectividad-minera-ia-powerbi/)**

Pipeline geoespacial **100% reproducible en código** que descarga, limpia, estandariza y cruza los **14 modelos oficiales de Prospectividad Minera con Inteligencia Artificial de INGEMMET** contra el **Catastro Minero Nacional**, **Áreas Naturales Protegidas (ANP/ANAP)** y la **Cartera de Proyectos MINEM 2025–2026**, generando automáticamente un proyecto **Power BI Desktop (`.pbip`)** y un **Dashboard Web Interactivo** listo para análisis de inversión y exploración minera.

---

## 1. Hallazgos Ejecutivos para Inversionistas (Cifras Verificadas)

| Indicador Clave | Resultado |
| :--- | :--- |
| **Cobertura Oficial Analizada** | **14 modelos IA** (3 estudios INGEMMET) · **630 distritos** en **14 departamentos** |
| **Superficie acumulada en anomalía Muy Alta (`>= P90`)** | **30,327.1 km²** acumulados entre los 14 modelos (`11,248.1 km²` libres = **37.1%**)\* |
| **Franja Costera Central (8 modelos, `250 m`)** | **12,985.9 km²** en `>= P90` · **4,302.6 km² libres (33.1%)** fuera de concesiones y ANP |
| **Litio — Sur del Perú (RF-MLP, `500 m`)** | **14,181.2 km²** en `>= P90` · **6,457.5 km² libres (45.5%)** |
| **Áncash – La Libertad (5 modelos RF, `2,000 m`)** | **3,160.0 km²** en `>= P90` · **488.0 km² libres (15.4%)** — franja altamente concesionada |
| **Radar Greenfield Distrital** | **141 distritos únicos "Greenfield Prioritarios"** (`>= 5 km²` libres `>= P90` y `0` proyectos activos) |
| **Grilla Polimetálica (`2.5 × 2.5 km`, Costa Central)** | **13,882 celdas** · **341 celdas Greenfield** · **10 Hotspots Críticos** (`>= 3` minerales en `>= P90`) |
| **Catastro Minero Depurado (`>= P85`)** | **12,654 concesiones únicas** vigentes (`23,079` registros mineral-concesión, entidades públicas separadas) |
| **Validación Empírica Cartera MINEM 2025–2026** | **15 de 56 proyectos** (`26.8%`) en `>= P90` (**US\$ 3,994.0 M** respaldados de **US\$ 24,280.3 M** totales) |

*\*Nota metodológica: El acumulado por modelo suma la superficie favorable de cada mapa; distintos minerales pueden superponerse sobre el mismo territorio. Los puntajes corresponden a percentiles de favorabilidad geológica predictiva (`0–100%`): orientan la priorización exploratoria y no constituyen reservas certificadas.*

---

## 2. Arquitectura del Pipeline (Geo-ETL + Power BI as Code)

```mermaid
flowchart LR
    A["GEOCATMIN / INGEMMET<br/>(LPK Rasters + ArcGIS REST)"] --> B["01_download_extract.py<br/>14 Rasters IA + Percentiles Norte"]
    A --> C["02_fetch_vectors.py<br/>Distritos, Catastro, ANP, Proyectos"]
    B --> D["03_zonal_analysis.py<br/>Cruce Métrico EPSG:32718/32719<br/>Limpieza + IOI + Grilla 2.5km"]
    C --> D
    D --> E["data/output/<br/>9 CSV + 9 Parquet + GeoJSON"]
    E --> F["04_build_pbip.py<br/>TMDL v2 (DataFolder + 41 DAX)<br/>+ PBIR v4.0 (5 Páginas, 67 Visuales)"]
    E --> H["06_build_web_dashboard.py<br/>JSON + GeoJSON Compacto"]
    H --> I["docs/ (GitHub Pages)<br/>Dashboard Web Interactivo"]
    F --> G["05_validate_outputs.py<br/>QA Integral + Power BI Modeling MCP<br/>(0 Errores)"]
```

---

## 3. Cobertura de los 14 Modelos IA y Estructura del Dashboard

### Estudios y Modelos Incluidos (`Dim_Mineral`)
1. **Franja Costera Central (`250 m`, Ensemble ML/DL — RF + SVM + Redes Neuronales):**
   `Oro en Vetas (Au_IRD)`, `Cobalto (Co)`, `Níquel (Ni)`, `Tierras Raras (TREO)`, `Uranio (U)`, `Arsénico (As)`, `Polimetálico VMS (Cu-Zn-Pb-Ag)`, `Cobre-Oro-Hierro (IOCG)`.
2. **Sur del Perú (`500 m`, Modelo Integrado RF-MLP):**
   `Litio — Sur del Perú (Li_Sur)`.
3. **Áncash – La Libertad (`2,000 m`, Random Forest estandarizados a percentiles `[0, 1]`):**
   `Tungsteno (W_Norte)`, `Estaño (Sn_Norte)`, `Molibdeno (Mo_Norte)`, `Litio (Li_Norte)`, `Cobre (Cu_Norte)`.

### 5 Páginas Ejecutivas en Power BI (`PBIR v4.0` + `Azure Maps`)
| Página | Enfoque Analítico | Visuales Clave |
| :--- | :--- | :--- |
| **`01 \| Resumen Ejecutivo`** | Visión macro nacional de oportunidad | 5 KPIs, Azure Map de estrategia distrital, Top 12 por IOI, brecha Libre vs. Concesionado |
| **`02 \| Radar Greenfield`** | Dónde explorar sin competencia directa | Filtro por mineral/departamento, mapa distrital libre `>= P90`, tabla de distritos `IOI` |
| **`03 \| Minerales Críticos`** | Sinergias polimetálicas y *hotspots* | Grilla `2.5 × 2.5 km` (`13,882` celdas), matriz de correlación Pearson `8×8` (`Co ↔ IOCG r=0.52`) |
| **`04 \| Catastro y Competencia`** | Jugadores dominantes y derechos limpios | Separación Corporaciones vs. Entidades Públicas, Top 12 titulares por Ha en `>= P90`, buscador |
| **`05 \| Cartera MINEM 2026`** | Validación empírica contra operaciones | Contraste de 56 proyectos (`Mina Justa 95.0%`, `Marcona 94.4%`, `Magistral 98.7%`, `Pasto Bueno 98.5%`) |

### Capturas del Dashboard (5 Vistas Interactivas)

| 01 · Resumen Ejecutivo | 02 · Radar Greenfield |
| :---: | :---: |
| ![01 Resumen Ejecutivo](docs/images/01_resumen_ejecutivo.png) | ![02 Radar Greenfield](docs/images/02_radar_greenfield.png) |

| 03 · Minerales Críticos & Sinergias 8×8 | 04 · Catastro y Competencia |
| :---: | :---: |
| ![03 Minerales Críticos](docs/images/03_minerales_criticos.png) | ![04 Catastro y Competencia](docs/images/04_catastro_competencia.png) |

**05 · Validación Empírica — Cartera MINEM 2025–2026**  
![05 Cartera MINEM 2026](docs/images/05_cartera_minem.png)

---

## 4. Fuentes Oficiales de Datos (GEOCATMIN — INGEMMET)

- **Visor oficial GEOCATMIN (acceso libre y exploración directa):** https://geocatmin.ingemmet.gob.pe/geocatmin/
- **Fichas descargables en el Portal GEOCATMIN (LPK):**
  - [Franja Costera Central (8 modelos IA)](https://geocatmin.ingemmet.gob.pe/portal/home/item.html?id=46a5fd92d4c14cd59e970bbfa4bde8a3)
  - [Litio — Sur del Perú (RF-MLP)](https://geocatmin.ingemmet.gob.pe/portal/home/item.html?id=472705d2845543f889eceed71d71fe58)

### Endpoints Técnicos (ArcGIS REST / Datos Directos)
- **Servicio MapServer de Prospectividad Minera con IA (incluye capas 5–9 Áncash–La Libertad):**
  `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_Prospectividad_Minera_con_IA/MapServer`
- **Paquete LPK — Franja Costera Central (8 modelos):**
  `https://geocatmin.ingemmet.gob.pe/portal/sharing/rest/content/items/46a5fd92d4c14cd59e970bbfa4bde8a3/data`
- **Paquete LPK — Litio del Sur del Perú (`Li_Sur`):**
  `https://geocatmin.ingemmet.gob.pe/portal/sharing/rest/content/items/472705d2845543f889eceed71d71fe58/data`
- **Catastro Minero Nacional (WGS84):**
  `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_CATASTRO_MINERO_WGS84/MapServer/0`
- **Cartera de Proyectos Mineros (MINEM / INGEMMET):**
  `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_CARTERA_PROYECTOS_MINEROS/MapServer/0`
- **Demarcación Política Distrital (WGS84):**
  `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_CARTOGRAFIA_DEMARCACION_WGS84/MapServer/2`
- **Áreas Naturales Protegidas (ANP) y ANAP:**
  `https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_AREA_RESERVADA/MapServer/10` y `/4`

---

## 5. Cómo Usar este Repositorio

### Opción Rápida: Abrir directamente en Power BI Desktop
Los datasets procesados y limpios ya están incluidos en `data/output/` (`~11 MB`), por lo que no necesitas descargar rasters pesados para explorar el reporte:

1. Clona el repositorio:
   ```bash
   git clone https://github.com/EdwardVillanueva/ingemmet-prospectividad-minera-ia-powerbi.git
   cd ingemmet-prospectividad-minera-ia-powerbi
   ```
2. Abre `powerbi/INGEMMET_Prospectividad_IA.pbip` en **Power BI Desktop**.
3. Actualiza la ruta portable del parámetro `DataFolder` eligiendo **una** de estas dos vías:
   - **En Power BI Desktop (sin ejecutar Python):** ve a **Transformar datos → Editar parámetros → `DataFolder`**, pega tu ruta local a `data\output` y haz clic en **Actualizar (Refresh)**.
   - **Con Python:** ejecuta `python scripts/04_build_pbip.py` para reescribir `DataFolder` automáticamente con la ruta de tu máquina.

### Opción Completa: Re-ejecutar todo el pipeline Geo-ETL desde cero
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python scripts/01_download_extract.py
python scripts/02_fetch_vectors.py
python scripts/03_zonal_analysis.py
python scripts/04_build_pbip.py
python scripts/05_validate_outputs.py
```

---

## 6. Estructura del Proyecto

```text
ingemmet_powerbi/
├── config.py                         # Endpoints oficiales, constantes de proyección y diccionario de 14 minerales
├── requirements.txt                  # Dependencias Python (geopandas, rasterio, shapely, pyarrow, etc.)
├── RESUMEN_HALLAZGOS.md              # Informe ejecutivo autogenerado con tablas verificadas
├── docs/
│   ├── index.html                    # Dashboard web interactivo para GitHub Pages (5 vistas)
│   ├── styles.css & app.js           # Mapa coroplético Leaflet, gráficos Chart.js y filtros en tiempo real
│   ├── data/                         # Datasets JSON/GeoJSON compactos (core, distritos, grilla, catastro)
│   └── images/                       # 5 capturas 16:9 del dashboard
├── scripts/
│   ├── 01_download_extract.py        # Descarga de LPKs + muestreo MapServer Áncash-La Libertad
│   ├── 02_fetch_vectors.py           # Extracción paginada ArcGIS REST (55,506 derechos, ANP, distritos, cartera)
│   ├── 03_zonal_analysis.py          # Analítica espacial EPSG:32718/32719, IOI, limpieza y exportación CSV/Parquet
│   ├── 04_build_pbip.py              # Generador Power BI as Code (TMDL v2 + PBIR v4.0 + tema + parámetro DataFolder)
│   ├── 05_validate_outputs.py        # Suite automatizada de QA (integridad referencial, física y esquema PBIR/TMDL)
│   └── 06_build_web_dashboard.py     # Exportador JSON/GeoJSON optimizado para la web interactiva en docs/
├── data/output/                      # 9 tablas estrella limpias (CSV + Parquet) + distritos_franja.geojson
└── powerbi/
    ├── INGEMMET_Prospectividad_IA.pbip
    ├── INGEMMET_Prospectividad_IA.SemanticModel/   # Modelo tabular TMDL (10 tablas, 41 medidas DAX, DataFolder)
    ├── INGEMMET_Prospectividad_IA.Report/          # Definición PBIR v4.0 (5 páginas, 67 visuales, tema editorial)
    ├── DAX_Measures.dax
    ├── PowerQuery_Load.pq
    └── GUIA_APERTURA_POWERBI.md
```

---

## Autor

**Edward Joel Villanueva Zavaleta**  
GitHub: [@EdwardVillanueva](https://github.com/EdwardVillanueva)

Proyecto publicado bajo licencia [MIT](LICENSE).
