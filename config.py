from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
EXTRACTED_DIR = DATA_DIR / "extracted"
VECTORS_DIR = DATA_DIR / "vectors"
OUTPUT_DIR = DATA_DIR / "output"
PARQUET_DIR = OUTPUT_DIR / "parquet"
GEO_DIR = OUTPUT_DIR / "geo"
POWERBI_DIR = BASE_DIR / "powerbi"

for _d in [RAW_DIR, EXTRACTED_DIR, VECTORS_DIR, OUTPUT_DIR, PARQUET_DIR, GEO_DIR, POWERBI_DIR]:
    _d.mkdir(parents=True, exist_ok=True)

LPK_PACKAGES = {
    "franja_costera": {
        "item_id": "46a5fd92d4c14cd59e970bbfa4bde8a3",
        "url": "https://geocatmin.ingemmet.gob.pe/portal/sharing/rest/content/items/46a5fd92d4c14cd59e970bbfa4bde8a3/data",
        "filename": "franja_costera_nov2026.lpk",
        "extract_dir": EXTRACTED_DIR / "franja_costera",
    },
    "litio_sur": {
        "item_id": "472705d2845543f889eceed71d71fe58",
        "url": "https://geocatmin.ingemmet.gob.pe/portal/sharing/rest/content/items/472705d2845543f889eceed71d71fe58/data",
        "filename": "litio_sur.lpk",
        "extract_dir": EXTRACTED_DIR / "litio_sur",
    },
}

IA_MAPSERVER_URL = "https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_Prospectividad_Minera_con_IA/MapServer"
ANCASH_LL_EXTENT_32719 = (-516423.13894658163, 9008394.296210093, -423060.04727741564, 9118171.492832402)
ANCASH_LL_LAYER_MAP = {
    5: "W_Norte",
    6: "Sn_Norte",
    7: "Mo_Norte",
    8: "Li_Norte",
    9: "Cu_Norte",
}
ANCASH_LL_STEP_M = 2000.0

VECTOR_ENDPOINTS = {
    "distritos": "https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_CARTOGRAFIA_DEMARCACION_WGS84/MapServer/2",
    "catastro_minero": "https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_CATASTRO_MINERO_WGS84/MapServer/0",
    "proyectos_mineros": "https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_CARTERA_PROYECTOS_MINEROS/MapServer/0",
    "anp": "https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_AREA_RESERVADA/MapServer/10",
    "anap": "https://geocatmin.ingemmet.gob.pe/arcgis/rest/services/SERV_AREA_RESERVADA/MapServer/4",
}

ALTA = 0.85
MUY_ALTA = 0.90
EXTREMA = 0.95

FRANJA_MINERAL_IDS = ["Au_IRD", "Co", "Ni", "TREO", "U", "As", "VMS", "IOCG"]
ANCASH_LL_MINERAL_IDS = ["W_Norte", "Sn_Norte", "Mo_Norte", "Li_Norte", "Cu_Norte"]
ALL_MINERAL_IDS = FRANJA_MINERAL_IDS + ["Li_Sur"] + ANCASH_LL_MINERAL_IDS

MINERALS = {
    "Au_IRD": {
        "Mineral_ID": "Au_IRD",
        "Nombre_Mineral": "Oro en Vetas (Au)",
        "Nombre_Corto": "Oro (Au)",
        "Categoria": "Oro",
        "Alcance_Geografico": "Franja Costera Central",
        "Algoritmo": "Ensemble ML/DL (RF + SVM + Redes Neuronales)",
        "Descripcion": "Favorabilidad geológica para yacimientos de vetas de oro relacionadas a intrusivos (IRD) en la Franja Costera Central.",
        "keywords": ["au_ird", "au"],
    },
    "Co": {
        "Mineral_ID": "Co",
        "Nombre_Mineral": "Cobalto (Co)",
        "Nombre_Corto": "Cobalto",
        "Categoria": "Mineral Crítico",
        "Alcance_Geografico": "Franja Costera Central",
        "Algoritmo": "Ensemble ML/DL (RF + SVM + Redes Neuronales)",
        "Descripcion": "Prospectividad de cobalto como mineral crítico estratégico para almacenamiento energético y aleaciones.",
        "keywords": ["co_blend", "_co_", "cobalto"],
    },
    "Ni": {
        "Mineral_ID": "Ni",
        "Nombre_Mineral": "Níquel (Ni)",
        "Nombre_Corto": "Níquel",
        "Categoria": "Mineral Crítico",
        "Alcance_Geografico": "Franja Costera Central",
        "Algoritmo": "Ensemble ML/DL (RF + SVM + Redes Neuronales)",
        "Descripcion": "Prospectividad de níquel en la Franja Costera Central, asociado a baterías y transición energética.",
        "keywords": ["ni_blend", "_ni_", "niquel"],
    },
    "TREO": {
        "Mineral_ID": "TREO",
        "Nombre_Mineral": "Tierras Raras (TREO)",
        "Nombre_Corto": "Tierras Raras",
        "Categoria": "Mineral Crítico",
        "Alcance_Geografico": "Franja Costera Central",
        "Algoritmo": "Ensemble ML/DL (RF + SVM + Redes Neuronales)",
        "Descripcion": "Óxidos totales de tierras raras (TREO), críticos para imanes permanentes, electrónica y energías limpias.",
        "keywords": ["treo"],
    },
    "U": {
        "Mineral_ID": "U",
        "Nombre_Mineral": "Uranio (U)",
        "Nombre_Corto": "Uranio",
        "Categoria": "Mineral Crítico",
        "Alcance_Geografico": "Franja Costera Central",
        "Algoritmo": "Ensemble ML/DL (RF + SVM + Redes Neuronales)",
        "Descripcion": "Áreas geológicamente favorables para ocurrencias de uranio en la Franja Costera Central.",
        "keywords": ["u_blend", "uranio"],
    },
    "As": {
        "Mineral_ID": "As",
        "Nombre_Mineral": "Arsénico (As)",
        "Nombre_Corto": "Arsénico",
        "Categoria": "Mineral Crítico",
        "Alcance_Geografico": "Franja Costera Central",
        "Algoritmo": "Ensemble ML/DL (RF + SVM + Redes Neuronales)",
        "Descripcion": "Distribución predictiva de arsénico como mineral crítico y elemento trazador metalogenético.",
        "keywords": ["as_blend", "arsenico"],
    },
    "VMS": {
        "Mineral_ID": "VMS",
        "Nombre_Mineral": "Polimetálico VMS (Cu-Zn-Pb-Ag)",
        "Nombre_Corto": "VMS (Cu-Zn)",
        "Categoria": "Sistema Polimetálico",
        "Alcance_Geografico": "Franja Costera Central",
        "Algoritmo": "Ensemble ML/DL (RF + SVM + Redes Neuronales)",
        "Descripcion": "Modelamiento actualizado en franja costera central para sistemas VMS con potencial en cobre, zinc, plomo, oro y plata.",
        "keywords": ["vms"],
    },
    "IOCG": {
        "Mineral_ID": "IOCG",
        "Nombre_Mineral": "Cobre-Oro-Hierro (IOCG)",
        "Nombre_Corto": "IOCG (Cu-Au)",
        "Categoria": "Sistema Polimetálico",
        "Alcance_Geografico": "Franja Costera Central",
        "Algoritmo": "Ensemble ML/DL (RF + SVM + Redes Neuronales)",
        "Descripcion": "Modelamiento actualizado en franja costera central para sistemas IOCG con potencial en cobre, oro, hierro y críticos asociados.",
        "keywords": ["iocg"],
    },
    "Li_Sur": {
        "Mineral_ID": "Li_Sur",
        "Nombre_Mineral": "Litio — Sur del Perú (Li)",
        "Nombre_Corto": "Litio (Sur)",
        "Categoria": "Litio",
        "Alcance_Geografico": "Sur del Perú",
        "Algoritmo": "Modelo Integrado RF-MLP",
        "Descripcion": "Prospectividad integrada de litio (Random Forest + Perceptrón Multicapa) en el sur del territorio peruano.",
        "keywords": ["rf-mlp", "integrado"],
    },
    "W_Norte": {
        "Mineral_ID": "W_Norte",
        "Nombre_Mineral": "Tungsteno — Áncash / La Libertad (W)",
        "Nombre_Corto": "Tungsteno",
        "Categoria": "Mineral Crítico",
        "Alcance_Geografico": "Áncash – La Libertad",
        "Algoritmo": "Random Forest (estandarizado a percentiles)",
        "Descripcion": "Prospectividad de tungsteno (W) en la franja norte Áncash–La Libertad (zona Pasto Bueno / Santiago de Chuco).",
        "keywords": ["random forest_w"],
    },
    "Sn_Norte": {
        "Mineral_ID": "Sn_Norte",
        "Nombre_Mineral": "Estaño — Áncash / La Libertad (Sn)",
        "Nombre_Corto": "Estaño",
        "Categoria": "Mineral Crítico",
        "Alcance_Geografico": "Áncash – La Libertad",
        "Algoritmo": "Random Forest (estandarizado a percentiles)",
        "Descripcion": "Prospectividad de estaño (Sn) en la franja Áncash–La Libertad.",
        "keywords": ["random forest_sn"],
    },
    "Mo_Norte": {
        "Mineral_ID": "Mo_Norte",
        "Nombre_Mineral": "Molibdeno — Áncash / La Libertad (Mo)",
        "Nombre_Corto": "Molibdeno",
        "Categoria": "Mineral Crítico",
        "Alcance_Geografico": "Áncash – La Libertad",
        "Algoritmo": "Random Forest (estandarizado a percentiles)",
        "Descripcion": "Prospectividad de molibdeno (Mo) en sistemas porfiríticos y greisen de Áncash–La Libertad.",
        "keywords": ["random forest_mo"],
    },
    "Li_Norte": {
        "Mineral_ID": "Li_Norte",
        "Nombre_Mineral": "Litio — Áncash / La Libertad (Li)",
        "Nombre_Corto": "Litio (Norte)",
        "Categoria": "Litio",
        "Alcance_Geografico": "Áncash – La Libertad",
        "Algoritmo": "Random Forest (estandarizado a percentiles)",
        "Descripcion": "Prospectividad de litio (Li) en la franja norte Áncash–La Libertad.",
        "keywords": ["random forest_li"],
    },
    "Cu_Norte": {
        "Mineral_ID": "Cu_Norte",
        "Nombre_Mineral": "Cobre — Áncash / La Libertad (Cu)",
        "Nombre_Corto": "Cobre (Norte)",
        "Categoria": "Sistema Polimetálico",
        "Alcance_Geografico": "Áncash – La Libertad",
        "Algoritmo": "Random Forest (estandarizado a percentiles)",
        "Descripcion": "Prospectividad de cobre (Cu) en la franja Áncash–La Libertad.",
        "keywords": ["random forest_cu"],
    },
}
