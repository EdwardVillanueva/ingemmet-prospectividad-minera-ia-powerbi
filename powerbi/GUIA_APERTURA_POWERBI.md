# Guía de Apertura y Actualización en Power BI Desktop

1. **Cierra** Power BI Desktop si estaba abierto con la versión anterior (sin guardar cambios antiguos).
2. Abre: `powerbi/INGEMMET_Prospectividad_IA.pbip`
3. **Si clonaste el repositorio en otra ruta/PC**, elige una de estas 2 opciones portables:
   - **Opción A (1 clic en Power BI Desktop):** Ve a **Transformar datos → Editar parámetros → `DataFolder`**, pega tu ruta local a `data\output` y haz clic en **Actualizar (Refresh)**.
   - **Opción B (1 comando):** Ejecuta `python scripts/04_build_pbip.py` para regenerar automáticamente `DataFolder` con la ruta local de tu máquina.
4. *(Opcional en Azure Maps)*: Puedes añadir `data/output/geo/distritos_franja.geojson` como **Capa de referencia** para mostrar los límites de los 630 distritos.
5. Revisa `RESUMEN_HALLAZGOS.md` para consultar las tablas ejecutivas de resultados verificados.
