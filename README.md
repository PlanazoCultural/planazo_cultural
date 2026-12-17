# Planazo Cultural — Agenda Cultural de la Provincia de Málaga

Aplicación web interactiva y accesible diseñada para reunir y difundir la oferta cultural de **toda la provincia de Málaga** (capital, costa y municipios del interior) dirigida a **todas las edades** (infantil, juvenil, adultos y mayores de 65 años), cubriendo la programación desde **diciembre de 2026 hasta Reyes (6 de enero de 2027)**.

## Características principales
- **Exploración territorial por Comarcas y Municipios:** Barra visual interactiva de las 6 comarcas malagueñas (*Málaga Capital, Costa del Sol, Axarquía, Valle del Guadalhorce, Serranía de Ronda y Comarca de Antequera*) sincronizada con un selector dinámico de **38 municipios** y **105 actividades**.
- **Arquitectura modular por Comarca:** Datos divididos en 6 archivos territoriales independientes (`data-capital.js`, `data-costa.js`, `data-axarquia.js`, `data-guadalhorce.js`, `data-ronda.js` y `data-antequera.js`), agrupados por municipio ordenado alfabéticamente.
- **Transparencia y verificación oficial:** Enlace directo a portales municipales, *Culturama* y agendas de centros oficiales como *La Térmica*, *Centre Pompidou*, *Museo Carmen Thyssen* y *Museo de Málaga*.
- **Mapa interactivo provincial:** Marcadores por municipio sincronizados con los filtros de la cartelera, con resumen de actividades y acceso directo a sus eventos. Utiliza Leaflet, cartografía Esri y OpenStreetMap como fuente alternativa si falla la carga.
- **Inclusión y accesibilidad:** Filtros por edad, filtro rápido de gratuidad y selector tipográfico (**`Aa Letra Grande`**).
- **Planificación personal:** Permite construir **"Mi Planazo"** con cálculo automático de presupuesto e impresión limpia, además de publicar nuevas actividades en tiempo real.

## Estructura del Proyecto (11 archivos)
- `index.html` y `styles.css`: Interfaz semántica y diseño responsivo mediterráneo.
- `data-capital.js`, `data-costa.js`, `data-axarquia.js`, `data-guadalhorce.js`, `data-ronda.js`, `data-antequera.js`: Catálogos territoriales por comarca y municipio.
- `data.js`: Unificador automático que combina los 6 archivos en `TOWN_SOURCES` y `DEFAULT_EVENTS`.
- `app.js`: Motor de filtrado, calendario mensual interactivo, favoritos en `localStorage` y alta dinámica.
- `README.md`: Documentación del proyecto y guía de equipo.
