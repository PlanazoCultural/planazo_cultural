import csv
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from html import unescape
from pathlib import Path

# Configuración de ventana temporal
DIAS_PASADOS_CONSERVAR = 7
DIAS_FUTURO_VENTANA = 30
ARCHIVO_CSV = Path("eventos_nuevos.csv")

COMARCAS_ARCHIVOS = {
    "Málaga Capital": ("data-capital.js", "DATA_CAPITAL"),
    "Costa del Sol": ("data-costa.js", "DATA_COSTA"),
    "Axarquía": ("data-axarquia.js", "DATA_AXARQUIA"),
    "Valle del Guadalhorce": ("data-guadalhorce.js", "DATA_GUADALHORCE"),
    "Serranía de Ronda": ("data-ronda.js", "DATA_RONDA"),
    "Comarca de Antequera": ("data-antequera.js", "DATA_ANTEQUERA"),
}

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE


def limpiar_html(texto: str) -> str:
    sin_tags = re.sub(r"<[^>]+>", " ", unescape(texto or ""))
    limpio = re.sub(r"\s+", " ", sin_tags).strip()
    # Elimina el pie automático que añade WordPress en los feeds RSS
    limpio = re.sub(r"\s*(?:\[\u2026\]|\[\.\.\.\])\s*La entrada.*$", "", limpio, flags=re.IGNORECASE)
    return limpio.strip()


def descargar_url(url: str, timeout: int = 8) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (PlanazoCulturalBot/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


def extraer_fecha_iso(texto: str) -> tuple[str | None, str]:
    hora_m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", texto)
    hora = f"{int(hora_m.group(1)):02d}:{hora_m.group(2)}" if hora_m else "19:00"

    fechas_encontradas = []

    for m in re.finditer(r"\b(20\d{2})-(\d{2})-(\d{2})\b", texto):
        fechas_encontradas.append(f"{m.group(1)}-{m.group(2)}-{m.group(3)}")

    for m in re.finditer(r"\b(\d{1,2})[/-](\d{1,2})[/-](20\d{2})\b", texto):
        d, mes, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            fechas_encontradas.append(date(y, mes, d).isoformat())
        except ValueError:
            pass

    if not fechas_encontradas:
        return None, hora

    # Si hay varias fechas (publicación + fecha del evento), prioriza la más reciente/futura
    return max(fechas_encontradas), hora


def extraer_precio(texto: str) -> str:
    if re.search(r"\b(?:gratuit[oa]|entrada libre|gratis)\b", texto, re.IGNORECASE):
        return "0"
    m = re.search(r"\b(\d+(?:[.,]\d{1,2})?)\s*(?:€|euros?)\b", texto, re.IGNORECASE)
    if m:
        return m.group(1).replace(",", ".")
    return "0"


def es_plan_cultural(titulo: str, desc: str) -> bool:
    texto = f"{titulo} {desc}".lower()
    # Descarta notas administrativas que no son eventos para asistir
    descartar = ("concurso de escaparates", "licitación", "pliego", "convocatoria de subvenciones", "pleno ordinario")
    return not any(p in texto for p in descartar)


def clasificar_categoria(texto: str) -> str:
    t = texto.lower()
    if any(k in t for k in ("concierto", "música", "flamenco", "recital", "banda", "coro", "pastoral", "zambomba")):
        return "Música y Flamenco"
    if any(k in t for k in ("teatro", "cuentacuentos", "títeres", "marionetas", "obra", "danza")):
        return "Teatro y Cuentacuentos"
    if any(k in t for k in ("ruta", "senderismo", "naturaleza", "parque", "monte", "playa")):
        return "Naturaleza y Aire Libre"
    if any(k in t for k in ("fiesta", "cabalgata", "feria", "romería", "verdiales", "navidad")):
        return "Fiestas y Tradiciones"
    return "Talleres y Cultura"


def extraer_eventos_jsonld(html: str, comarca: str, municipio: str) -> list[dict]:
    eventos = []
    bloques = re.findall(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html,
        re.DOTALL | re.IGNORECASE,
    )
    for bloque in bloques:
        try:
            data = json.loads(bloque.strip())
        except json.JSONDecodeError:
            continue
        items = data if isinstance(data, list) else data.get("@graph", [data])
        for item in items:
            if not isinstance(item, dict):
                continue
            tipo = str(item.get("@type", ""))
            if "Event" not in tipo:
                continue
            titulo = limpiar_html(item.get("name", ""))
            inicio = str(item.get("startDate", ""))
            fecha_iso, hora = extraer_fecha_iso(inicio)
            if not titulo or not fecha_iso:
                continue
            desc = limpiar_html(item.get("description", ""))[:220] or f"Evento oficial en {municipio}."
            if not es_plan_cultural(titulo, desc):
                continue
            eventos.append({
                "comarca": comarca,
                "municipio": municipio,
                "title": titulo[:120],
                "date": fecha_iso,
                "time": hora,
                "age": "Todos los públicos",
                "category": clasificar_categoria(f"{titulo} {desc}"),
                "price": extraer_precio(f"{titulo} {desc}"),
                "desc": desc,
            })
    return eventos


def extraer_eventos_rss(base_url: str, html: str, comarca: str, municipio: str) -> list[dict]:
    eventos = []
    feed_urls = re.findall(
        r'<link[^>]+type=["\']application/(?:rss|atom)\+xml["\'][^>]+href=["\']([^"\']+)["\']',
        html,
        re.IGNORECASE,
    )
    if not feed_urls:
        feed_urls = [urllib.parse.urljoin(base_url, "/feed/")]

    for f_url in feed_urls[:2]:
        full_url = urllib.parse.urljoin(base_url, f_url)
        try:
            xml_txt = descargar_url(full_url, timeout=6)
            root = ET.fromstring(xml_txt)
        except Exception:
            continue

        for item in root.findall(".//item")[:15]:
            titulo = limpiar_html(item.findtext("title") or "")
            desc = limpiar_html(item.findtext("description") or "")
            if not titulo or not es_plan_cultural(titulo, desc):
                continue
            fecha_iso, hora = extraer_fecha_iso(f"{titulo} {desc}")
            if not fecha_iso:
                continue
            eventos.append({
                "comarca": comarca,
                "municipio": municipio,
                "title": titulo[:120],
                "date": fecha_iso,
                "time": hora,
                "age": "Todos los públicos",
                "category": clasificar_categoria(f"{titulo} {desc}"),
                "price": extraer_precio(f"{titulo} {desc}"),
                "desc": (desc[:220] or f"Actividad publicada por {municipio}."),
            })
        if eventos:
            break
    return eventos


def rastrear_fuentes_oficiales(datos_por_comarca: dict) -> list[dict]:
    encontrados = []
    print("🌐 Consultando fuentes oficiales de los municipios...")
    for comarca, (_, _, data) in datos_por_comarca.items():
        for municipio, info in data.items():
            url = (info.get("oficial") or {}).get("url")
            if not url:
                continue
            try:
                html = descargar_url(url)
            except Exception:
                print(f"   ⚠️  Sin respuesta: {municipio} ({url})")
                continue

            evs = extraer_eventos_jsonld(html, comarca, municipio)
            if not evs:
                evs = extraer_eventos_rss(url, html, comarca, municipio)

            if evs:
                print(f"   ✅ {municipio}: {len(evs)} evento(s) detectado(s)")
                encontrados.extend(evs)
    return encontrados


def leer_js_data(ruta: Path) -> dict:
    contenido = ruta.read_text(encoding="utf-8")
    match = re.search(r"const\s+[A-Z_]+\s*=\s*(\{.*\})\s*;?\s*$", contenido, re.DOTALL)
    if not match:
        raise ValueError(f"No se pudo interpretar la estructura de {ruta}")
    objeto_str = match.group(1)
    objeto_json = re.sub(r'([{,]\s*)([a-zA-Z0-9_]+)\s*:', r'\1"\2":', objeto_str)
    objeto_json = re.sub(r",\s*([}\]])", r"\1", objeto_json)
    return json.loads(objeto_json)


def guardar_js_data(ruta: Path, var_name: str, data: dict) -> None:
    lineas = [f"const {var_name} = {{"]
    municipios = list(data.items())

    for idx_m, (municipio, info) in enumerate(municipios):
        coma_m = "," if idx_m < len(municipios) - 1 else ""
        lineas.append(f'  {json.dumps(municipio, ensure_ascii=False)}: {{')
        lineas.append(f'    comarca: {json.dumps(info["comarca"], ensure_ascii=False)},')

        if "oficial" in info and info["oficial"]:
            oficial = info["oficial"]
            lineas.append(
                f'    oficial: {{ label: {json.dumps(oficial["label"], ensure_ascii=False)}, '
                f'url: {json.dumps(oficial["url"], ensure_ascii=False)} }},'
            )

        lineas.append("    eventos: [")
        eventos = info.get("eventos", [])
        for idx_e, ev in enumerate(eventos):
            coma_e = "," if idx_e < len(eventos) - 1 else ""
            precio = int(ev["price"]) if float(ev["price"]).is_integer() else float(ev["price"])
            ev_str = (
                f'      {{ title: {json.dumps(ev["title"], ensure_ascii=False)}, '
                f'date: {json.dumps(ev["date"], ensure_ascii=False)}, '
                f'time: {json.dumps(ev["time"], ensure_ascii=False)}, '
                f'age: {json.dumps(ev["age"], ensure_ascii=False)}, '
                f'category: {json.dumps(ev["category"], ensure_ascii=False)}, '
                f'price: {precio}, '
                f'desc: {json.dumps(ev["desc"], ensure_ascii=False)} }}{coma_e}'
            )
            lineas.append(ev_str)
        lineas.append("    ]")
        lineas.append(f"  }}{coma_m}")

    lineas.append("};\n")
    ruta.write_text("\n".join(lineas), encoding="utf-8")


def crear_plantilla_csv() -> None:
    cabeceras = ["comarca", "municipio", "title", "date", "time", "age", "category", "price", "desc"]
    with ARCHIVO_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(cabeceras)


def main():
    usar_web = "--web" in sys.argv
    hoy = date.today()
    fecha_min = (hoy - timedelta(days=DIAS_PASADOS_CONSERVAR)).isoformat()
    fecha_max = (hoy + timedelta(days=DIAS_FUTURO_VENTANA)).isoformat()

    if not ARCHIVO_CSV.exists():
        crear_plantilla_csv()

    datos_por_comarca = {}
    for comarca, (archivo, var_name) in COMARCAS_ARCHIVOS.items():
        ruta = Path(archivo)
        if ruta.exists():
            datos_por_comarca[comarca] = (ruta, var_name, leer_js_data(ruta))

    nuevos_eventos = []
    if usar_web:
        nuevos_eventos.extend(rastrear_fuentes_oficiales(datos_por_comarca))

    with ARCHIVO_CSV.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, delimiter=";")
        for fila in reader:
            if fila.get("title") and fila.get("date"):
                nuevos_eventos.append(fila)

    añadidos = 0
    eliminados_antiguos = 0

    for comarca, (ruta, var_name, data) in datos_por_comarca.items():
        for municipio, info in data.items():
            antes = len(info["eventos"])
            info["eventos"] = [ev for ev in info["eventos"] if ev["date"] >= fecha_min]
            eliminados_antiguos += antes - len(info["eventos"])

        for fila in nuevos_eventos:
            if fila["comarca"].strip() != comarca:
                continue
            fecha_ev = fila["date"].strip()
            if not (fecha_min <= fecha_ev <= fecha_max):
                continue

            municipio = fila["municipio"].strip()
            if municipio not in data:
                data[municipio] = {"comarca": comarca, "eventos": []}

            titulo = fila["title"].strip()
            ya_existe = any(
                ev["title"].lower() == titulo.lower() and ev["date"] == fecha_ev
                for ev in data[municipio]["eventos"]
            )
            if not ya_existe:
                data[municipio]["eventos"].append({
                    "title": titulo,
                    "date": fecha_ev,
                    "time": fila["time"].strip(),
                    "age": fila["age"].strip(),
                    "category": fila["category"].strip(),
                    "price": float(str(fila["price"]).replace(",", ".") or 0),
                    "desc": fila["desc"].strip(),
                })
                añadidos += 1

        for municipio, info in data.items():
            info["eventos"].sort(key=lambda e: (e["date"], e["time"]))

        guardar_js_data(ruta, var_name, data)

    print(f"\n✅ Actualización completada (ventana: {fecha_min} a {fecha_max})")
    print(f"   • Eventos nuevos añadidos: {añadidos}")
    print(f"   • Eventos antiguos purgados: {eliminados_antiguos}")


if __name__ == "__main__":
    main()
