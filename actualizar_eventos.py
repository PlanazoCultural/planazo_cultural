import csv
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

# Configuración de ventana temporal móvil (relativa a la fecha de ejecución)
DIAS_PASADOS_CONSERVAR = 7
DIAS_FUTURO_VENTANA = 45
MAX_SUBPAGINAS_AGENDA = 3
MAX_ANTIGUEDAD_NOTICIA_DIAS = 90
ARCHIVO_CSV = Path("eventos_nuevos.csv")

COMARCAS_ARCHIVOS = {
    "Málaga Capital": ("data-capital.js", "DATA_CAPITAL"),
    "Costa del Sol": ("data-costa.js", "DATA_COSTA"),
    "Axarquía": ("data-axarquia.js", "DATA_AXARQUIA"),
    "Valle del Guadalhorce": ("data-guadalhorce.js", "DATA_GUADALHORCE"),
    "Serranía de Ronda": ("data-ronda.js", "DATA_RONDA"),
    "Comarca de Antequera": ("data-antequera.js", "DATA_ANTEQUERA"),
}

# Agendas culturales directas (sin fechas fijas; las variantes mensuales se calculan dinámicamente)
AGENDAS_DIRECTAS = {
    "Málaga Capital": [
        "https://cultura.malaga.eu/es/agenda/index.html",
        "https://cultura.malaga.eu/es/agenda/index.html?mas=true&pageNum=2&texto=",
        "https://latermicamalaga.com/agenda/",
        "https://centrepompidou-malaga.eu/agenda/",
        "https://carmenthyssenmalaga.org/actividades",
        "https://www.museosdeandalucia.es/web/museodemalaga/actualidad",
    ],
    "Marbella": [
        "https://turismo.marbella.es/agenda.html",
        "https://www.marbella.es/agenda.html",
    ],
    "Fuengirola": [
        "https://turismo.fuengirola.es/que-hacer/eventos/",
    ],
    "Benalmádena": [
        "https://www.benalmadena.es/pags/agenda.php",
    ],
}

MESES_ES = {
    "enero": 1, "ene": 1,
    "febrero": 2, "feb": 2,
    "marzo": 3, "mar": 3,
    "abril": 4, "abr": 4,
    "mayo": 5, "may": 5,
    "junio": 6, "jun": 6,
    "julio": 7, "jul": 7,
    "agosto": 8, "ago": 8,
    "septiembre": 9, "sep": 9, "setiembre": 9,
    "octubre": 10, "oct": 10,
    "noviembre": 11, "nov": 11,
    "diciembre": 12, "dic": 12,
}

DIAS_SEMANA_ES = {
    "lunes": 0,
    "martes": 1,
    "miércoles": 2,
    "miercoles": 2,
    "jueves": 3,
    "viernes": 4,
    "sábado": 5,
    "sabado": 5,
    "sábados": 5,
    "sabados": 5,
    "domingo": 6,
}

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE


def decodificar_respuesta(contenido: bytes, charset: str | None = None) -> str:
    if charset:
        try:
            return contenido.decode(charset)
        except (LookupError, UnicodeDecodeError):
            pass

    try:
        return contenido.decode("utf-8")
    except UnicodeDecodeError:
        return contenido.decode("cp1252", errors="replace")


def obtener_ventana_ejecucion() -> tuple[date, date, date]:
    """Devuelve (hoy, fecha_min, fecha_max) para los 30 días siguientes a la ejecución."""
    hoy = date.today()
    return hoy, hoy - timedelta(days=DIAS_PASADOS_CONSERVAR), hoy + timedelta(days=DIAS_FUTURO_VENTANA)


def meses_en_ventana(hoy: date, fecha_max: date) -> list[tuple[int, int]]:
    """Devuelve los pares (año, mes) cubiertos desde hoy hasta hoy + 30 días."""
    meses = [(hoy.year, hoy.month)]
    if (fecha_max.year, fecha_max.month) != (hoy.year, hoy.month):
        meses.append((fecha_max.year, fecha_max.month))
    return meses


def limpiar_html(texto: str) -> str:
    sin_tags = re.sub(r"<[^>]+>", " ", unescape(texto or ""))
    limpio = re.sub(r"\s+", " ", sin_tags).strip()
    limpio = re.sub(r"\s*(?:\[\u2026\]|\[\.\.\.\])\s*La entrada.*$", "", limpio, flags=re.IGNORECASE)
    return limpio.strip()


def descargar_url(url: str, timeout: int = 5) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7",
            "Accept-Language": "es-ES,es;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
        return decodificar_respuesta(resp.read(), resp.headers.get_content_charset())


def extraer_fecha_iso(texto: str) -> tuple[str | None, str]:
    hora_m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", texto)
    hora = f"{int(hora_m.group(1)):02d}:{hora_m.group(2)}" if hora_m else "19:00"

    hoy, min_ventana, max_ventana = obtener_ventana_ejecucion()
    limite_inf = hoy - timedelta(days=30)
    limite_sup = hoy + timedelta(days=365)
    fechas_explicitas: list[date] = []
    fechas_con_dia_semana: list[date] = []
    fechas_sin_anio: list[date] = []
    hay_fecha_con_dia_semana = False

    def registrar_fecha(y: int, mes: int, d: int, tipo: str) -> None:
        try:
            f = date(y, mes, d)
            if limite_inf <= f <= limite_sup:
                if tipo == "explicita":
                    fechas_explicitas.append(f)
                elif tipo == "dia_semana":
                    fechas_con_dia_semana.append(f)
                else:
                    fechas_sin_anio.append(f)
        except ValueError:
            pass

    # 1. Formato ISO: 2026-12-20
    for m in re.finditer(r"\b(20\d{2})-(\d{2})-(\d{2})\b", texto):
        registrar_fecha(int(m.group(1)), int(m.group(2)), int(m.group(3)), "explicita")

    # 2. Formato numérico español con barra, guion o punto: 20/12/2026, 20-12-2026 o 18.12.2026
    for m in re.finditer(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d{2})\b", texto):
        registrar_fecha(int(m.group(3)), int(m.group(2)), int(m.group(1)), "explicita")

    # 3. Formato textual en español: "20 de diciembre" o "17 Ene 2027"
    anios_explicitos = [int(a) for a in re.findall(r"\b(20\d{2})\b", texto)]
    tiene_solo_anios_pasados = bool(anios_explicitos) and max(anios_explicitos) < hoy.year

    patron_meses = "|".join(MESES_ES.keys())
    patron_dias = "|".join(DIAS_SEMANA_ES.keys())
    for m in re.finditer(
        rf"\b(?:({patron_dias})\s*,?\s+)?(\d{{1,2}})\s+(?:de\s+)?"
        rf"({patron_meses})\.?(?:\s+(?:de\s+)?(20\d{{2}}))?\b",
        texto,
        re.IGNORECASE,
    ):
        d = int(m.group(2))
        mes = MESES_ES[m.group(3).lower()]
        dia_semana = m.group(1).lower() if m.group(1) else None
        if m.group(4):
            y = int(m.group(4))
            if dia_semana:
                hay_fecha_con_dia_semana = True
                try:
                    coincide = date(y, mes, d).weekday() == DIAS_SEMANA_ES[dia_semana]
                except ValueError:
                    continue
                if not coincide:
                    continue
            registrar_fecha(y, mes, d, "explicita")
        elif dia_semana:
            hay_fecha_con_dia_semana = True
            dia_esperado = DIAS_SEMANA_ES[dia_semana]

            def coincide_dia(anio: int) -> bool:
                try:
                    return date(anio, mes, d).weekday() == dia_esperado
                except ValueError:
                    return False

            anios_futuros = [
                anio for anio in (hoy.year, hoy.year + 1)
                if coincide_dia(anio)
                and date(anio, mes, d) >= hoy
            ]
            if anios_futuros:
                registrar_fecha(min(anios_futuros), mes, d, "dia_semana")
            else:
                anios_pasados = [
                    anio for anio in range(hoy.year - 8, hoy.year)
                    if coincide_dia(anio)
                ]
                if anios_pasados:
                    registrar_fecha(max(anios_pasados), mes, d, "dia_semana")
        elif tiene_solo_anios_pasados:
            continue
        else:
            y = hoy.year + 1 if (hoy.month >= 11 and mes <= 2) else hoy.year
            registrar_fecha(y, mes, d, "sin_anio")

    if fechas_explicitas:
        fechas_encontradas = fechas_explicitas
    elif hay_fecha_con_dia_semana:
        fechas_encontradas = fechas_con_dia_semana
    else:
        fechas_encontradas = fechas_sin_anio

    if not fechas_encontradas:
        return None, hora

    en_ventana = [f for f in fechas_encontradas if min_ventana <= f <= max_ventana]
    if en_ventana:
        return max(en_ventana).isoformat(), hora

    futuras = [f for f in fechas_encontradas if f >= min_ventana]
    elegida = min(futuras) if futuras else max(fechas_encontradas)
    return elegida.isoformat(), hora


def extraer_precio(texto: str) -> str:
    if re.search(r"\b(?:gratuit[oa]|entrada libre|gratis)\b", texto, re.IGNORECASE):
        return "0"
    m = re.search(r"(?<![.\d])(\d{1,3}(?:,\d{1,2})?)\s*(?:€|euros?)\b", texto, re.IGNORECASE)
    if m:
        valor = float(m.group(1).replace(",", "."))
        if valor <= 150:
            return m.group(1).replace(",", ".")
    return "0"


def es_plan_cultural(titulo: str, desc: str) -> bool:
    texto = f"{titulo} {desc}".lower()
    if len(titulo.strip()) < 8:
        return False

    if titulo.strip().lower() in ("noticias", "agenda", "eventos", "actualidad"):
        return False

    descartar = (
        "concurso de escaparates",
        "licitación",
        "pliego",
        "subvenci",
        "pleno ordinario",
        "bolsa de empleo",
        "lista provisional",
        "lista definitiva",
        "edicto",
        "bop",
        "acta de",
        "asfaltado",
        "obras de",
        "urbanismo",
        "inversión",
        "presupuesto",
        "corte de tráfico",
        "línea de autobús",
        "línea de autobuses",
        "transporte público",
        "itv móvil",
        "itv movil",
        "ciclomotor",
        "saneamiento",
        "abastecimiento",
        "contratación",
        "junta local de seguridad",
        "artículos relacionados",
        "ver la programación",
        "#menu-item",
    )
    if any(p in texto for p in descartar):
        return False

    palabras_plan = (
        "concierto", "música", "flamenco", "recital", "banda", "coro", "pastoral", "zambomba", "villancico",
        "orquesta", "ópera", "zarzuela", "gospel", "ballet",
        "teatro", "cuentacuentos", "títeres", "marionetas", "danza", "musical", "espectáculo",
        "monólogo", "humor", "magia", "circo",
        "exposición", "museo", "galería", "cine", "proyección", "taller", "cultura", "festival", "feria",
        "mercadillo", "fiesta", "cabalgata", "romería", "verdiales", "navidad", "reyes", "belén",
        "belén viviente", "cartero real", "campanadas",
        "carnaval", "agrupaciones", "san antón", "conferencia", "certamen", "gala", "presentación", "ciclo",
        "jornadas", "patrimonio", "ruta cultural", "ruta guiada", "ruta turística", "rutas culturales",
        "rutas turísticas", "senderismo", "naturaleza", "visita guiada", "carrera", "trail", "torneo",
        "gastronom", "lectura", "poesía", "literatura", "libro",
        "juego", "lúd", "lud", "ocio", "campamento", "gymkana", "yincana",
        "animación", "animacion", "recreativ", "manualidad", "escape room",
    )
    return any(k in texto for k in palabras_plan)


def clasificar_categoria(texto: str) -> str:
    """Devuelve exactamente una de las 5 categorías definidas en index.html."""
    t = texto.lower()
    if any(k in t for k in ("concierto", "música", "flamenco", "recital", "banda", "coro", "pastoral", "zambomba", "villancico", "orquesta", "ópera", "zarzuela", "gospel")):
        return "Música y Flamenco"
    if any(k in t for k in ("teatro", "cuentacuentos", "títeres", "marionetas", "obra", "danza", "musical", "ballet", "monólogo", "humor", "magia", "circo")):
        return "Teatro y Cuentacuentos"
    if any(k in t for k in ("exposición", "exposiciones", "museo", "galería", "muestra", "colección", "patrimonio")):
        return "Exposiciones y Museos"
    if any(k in t for k in ("fiesta", "cabalgata", "feria", "romería", "verdiales", "navidad", "reyes", "belén", "cartero real", "campanadas", "carnaval", "san antón")):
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


def extraer_eventos_wp_api(base_url: str, comarca: str, municipio: str) -> list[dict]:
    """Consulta la API REST de The Events Calendar usando dinámicamente la ventana de 30 días desde hoy."""
    hoy, _, fecha_max = obtener_ventana_ejecucion()
    query_ventana = urllib.parse.urlencode({
        "start_date": f"{hoy.isoformat()} 00:00:00",
        "end_date": f"{fecha_max.isoformat()} 23:59:59",
        "per_page": 50,
    })

    parsed = urllib.parse.urlparse(base_url)
    raiz = f"{parsed.scheme}://{parsed.netloc}"
    api_url = urllib.parse.urljoin(raiz, f"/wp-json/tribe/events/v1/events?{query_ventana}")

    eventos = []
    vistos = set()
    try:
        raw = descargar_url(api_url, timeout=4)
        data = json.loads(raw)
    except Exception:
        return []

    if not isinstance(data, dict) or not isinstance(data.get("events"), list):
        return []

    for item in data["events"]:
        if not isinstance(item, dict):
            continue
        titulo = limpiar_html(str(item.get("title", "")))
        desc = limpiar_html(str(item.get("description", "") or item.get("excerpt", "")))
        inicio = str(item.get("start_date", "") or item.get("utc_start_date", ""))
        fecha_iso, hora = extraer_fecha_iso(inicio)
        if not titulo or not fecha_iso or not es_plan_cultural(titulo, desc):
            continue
        clave = (titulo.lower(), fecha_iso)
        if clave in vistos:
            continue
        vistos.add(clave)
        coste = str(item.get("cost", ""))
        eventos.append({
            "comarca": comarca,
            "municipio": municipio,
            "title": titulo[:120],
            "date": fecha_iso,
            "time": hora,
            "age": "Todos los públicos",
            "category": clasificar_categoria(f"{titulo} {desc}"),
            "price": extraer_precio(f"{coste} {desc}"),
            "desc": (desc[:220] or f"Actividad oficial en {municipio}."),
        })
    return eventos


def _texto_hijo_xml(elem: ET.Element, nombres: tuple[str, ...]) -> str:
    for hijo in elem:
        tag_local = hijo.tag.split("}")[-1].lower()
        if tag_local in nombres:
            contenido = "".join(hijo.itertext()).strip()
            if contenido:
                return contenido
    return ""


def extraer_eventos_rss(base_url: str, html: str, comarca: str, municipio: str) -> list[dict]:
    eventos = []
    feed_urls = re.findall(
        r'<link[^>]+type=["\']application/(?:rss|atom)\+xml["\'][^>]+href=["\']([^"\']+)["\']',
        html,
        re.IGNORECASE,
    )
    if not feed_urls:
        feed_urls = ["/eventos/feed/", "/feed/"]

    vistos = set()
    for f_url in feed_urls[:2]:
        full_url = urllib.parse.urljoin(base_url, f_url)
        try:
            xml_txt = descargar_url(full_url, timeout=4)
            root = ET.fromstring(xml_txt)
        except Exception:
            continue

        entradas = [
            el for el in root.iter()
            if el.tag.split("}")[-1].lower() in ("item", "entry")
        ]

        for item in entradas:
            titulo = limpiar_html(_texto_hijo_xml(item, ("title",)))
            desc = limpiar_html(_texto_hijo_xml(item, ("description", "summary", "content")))
            if not titulo or not es_plan_cultural(titulo, desc):
                continue
            fecha_iso, hora = extraer_fecha_iso(f"{titulo} {desc}")
            if not fecha_iso:
                continue
            clave = (titulo.lower(), fecha_iso)
            if clave in vistos:
                continue
            vistos.add(clave)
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
    return eventos


class _ExtractorTarjetasHTML(HTMLParser):
    """Extrae bloques estructurales (article, li y contenedores de eventos) respetando el anidamiento."""

    TAGS_ENCABEZADO = {"h1", "h2", "h3", "h4"}
    TAGS_TITULO = {"h1", "h2", "h3", "h4", "a"}
    CLAVES_CONTENEDOR = ("event", "evento", "agenda", "card", "item", "entry", "post", "noticia", "actividad")
    TAGS_VACIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self) -> None:
        super().__init__()
        self.pila: list[dict] = []
        self.etiquetas_abiertas: list[str] = []
        self.bloques: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        profundidad = len(self.etiquetas_abiertas)
        attrs_dict = {k.lower(): (v or "") for k, v in attrs}
        clase_id = f"{attrs_dict.get('class', '')} {attrs_dict.get('id', '')}".lower()

        es_candidato = tag in ("article", "li") or (
            tag in ("div", "section") and any(c in clase_id for c in self.CLAVES_CONTENEDOR)
        )
        if es_candidato:
            self.pila.append({
                "tag": tag,
                "profundidad": profundidad,
                "textos": [],
                "encabezados": [],
                "enlaces": [],
                "en_titulo": 0,
                "titulo_actual": [],
                "contiene_bloque_anidado": False,
            })

        if tag in self.TAGS_TITULO:
            for nodo in self.pila:
                nodo["en_titulo"] += 1

        if tag not in self.TAGS_VACIOS:
            self.etiquetas_abiertas.append(tag)

    def handle_data(self, data: str) -> None:
        for nodo in self.pila:
            nodo["textos"].append(data)
            if nodo["en_titulo"] > 0:
                nodo["titulo_actual"].append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        profundidad = next(
            (i for i in range(len(self.etiquetas_abiertas) - 1, -1, -1)
             if self.etiquetas_abiertas[i] == tag),
            None,
        )
        if profundidad is None:
            return

        if tag in self.TAGS_TITULO:
            for nodo in self.pila:
                if nodo["en_titulo"] > 0:
                    nodo["en_titulo"] -= 1
                    if nodo["en_titulo"] == 0 and nodo["titulo_actual"]:
                        cand = re.sub(r"\s+", " ", " ".join(nodo["titulo_actual"])).strip()
                        if len(cand) >= 8:
                            if tag in self.TAGS_ENCABEZADO:
                                nodo["encabezados"].append(cand)
                            else:
                                nodo["enlaces"].append(cand)
                        nodo["titulo_actual"] = []

        if (
            self.pila
            and self.pila[-1]["tag"] == tag
            and self.pila[-1]["profundidad"] == profundidad
        ):
            nodo = self.pila.pop()
            texto_completo = re.sub(r"\s+", " ", " ".join(nodo["textos"])).strip()
            titulos = nodo["encabezados"] or nodo["enlaces"]
            if (
                not nodo["contiene_bloque_anidado"]
                and 20 <= len(texto_completo) <= 1800
                and titulos
            ):
                self.bloques.append((titulos[0], texto_completo))
                if es_plan_cultural(titulos[0], texto_completo) and extraer_fecha_iso(texto_completo)[0]:
                    for padre in self.pila:
                        padre["contiene_bloque_anidado"] = True

        del self.etiquetas_abiertas[profundidad:]


def extraer_eventos_html(html: str, comarca: str, municipio: str) -> list[dict]:
    parser = _ExtractorTarjetasHTML()
    try:
        parser.feed(html)
    except Exception:
        return []

    eventos = []
    vistos = set()

    for titulo, texto_bloque in parser.bloques:
        if not es_plan_cultural(titulo, texto_bloque):
            continue
        fecha_iso, hora = extraer_fecha_iso(texto_bloque)
        if not fecha_iso:
            continue
        clave = (titulo.lower(), fecha_iso)
        if clave in vistos:
            continue
        vistos.add(clave)
        eventos.append({
            "comarca": comarca,
            "municipio": municipio,
            "title": titulo[:120],
            "date": fecha_iso,
            "time": hora,
            "age": "Todos los públicos",
            "category": clasificar_categoria(texto_bloque),
            "price": extraer_precio(texto_bloque),
            "desc": texto_bloque[:220],
        })
    return eventos


def _fecha_publicacion_pizarra(texto: str, hoy: date) -> date | None:
    patron_meses = "|".join(MESES_ES.keys())
    m = re.search(
        rf"\b(\d{{1,2}})\s+(?:de\s+)?({patron_meses})"
        rf"\.?(?:\s+(?:de\s+)?(20\d{{2}}))?\b",
        limpiar_html(texto),
        re.IGNORECASE,
    )
    if not m:
        return None

    dia = int(m.group(1))
    mes = MESES_ES[m.group(2).lower()]
    anio = int(m.group(3)) if m.group(3) else hoy.year
    try:
        fecha = date(anio, mes, dia)
        if not m.group(3) and fecha > hoy:
            fecha = date(anio - 1, mes, dia)
        return fecha
    except ValueError:
        return None


def extraer_eventos_noticias_pizarra(
    html: str, comarca: str, municipio: str
) -> list[dict]:
    tarjetas = re.findall(
        r"<div\b[^>]*class=[\"'][^\"']*\bcelda-listado-productos\b"
        r"[^\"']*\bcelda-noticias\b[^\"']*[\"'][^>]*>(.*?)"
        r"</div>\s*<!--\s*Fin Actualidad\s*-->",
        html,
        re.IGNORECASE | re.DOTALL,
    )
    hoy = obtener_ventana_ejecucion()[0]
    fecha_minima = hoy - timedelta(days=MAX_ANTIGUEDAD_NOTICIA_DIAS)
    eventos = []
    vistos = set()

    for tarjeta in tarjetas:
        fecha_m = re.search(
            r"<span\b[^>]*class=[\"'][^\"']*\bfecha\b[^\"']*[\"'][^>]*>(.*?)</span>",
            tarjeta,
            re.IGNORECASE | re.DOTALL,
        )
        fecha_publicacion = (
            _fecha_publicacion_pizarra(fecha_m.group(1), hoy) if fecha_m else None
        )
        if not fecha_publicacion or not fecha_minima <= fecha_publicacion <= hoy:
            continue

        titulo_m = re.search(
            r"<h2\b[^>]*>\s*<a\b[^>]*>(.*?)</a\s*>\s*</h2\s*>",
            tarjeta,
            re.IGNORECASE | re.DOTALL,
        )
        if not titulo_m:
            continue
        titulo = limpiar_html(titulo_m.group(1))

        texto = re.sub(
            r"<span\b[^>]*class=[\"'][^\"']*\bfecha\b[^\"']*[\"'][^>]*>.*?</span>",
            "",
            tarjeta,
            flags=re.IGNORECASE | re.DOTALL,
        )
        texto = re.sub(
            r"<h2\b[^>]*>.*?</h2\s*>",
            "",
            texto,
            flags=re.IGNORECASE | re.DOTALL,
        )
        descripcion = limpiar_html(texto)
        if not es_plan_cultural(titulo, descripcion):
            continue

        fecha_iso, hora = extraer_fecha_iso(f"{titulo} {descripcion}")
        if not fecha_iso:
            continue
        clave = (titulo.lower(), fecha_iso)
        if clave in vistos:
            continue
        vistos.add(clave)
        eventos.append({
            "comarca": comarca,
            "municipio": municipio,
            "title": titulo[:120],
            "date": fecha_iso,
            "time": hora,
            "age": "Todos los públicos",
            "category": clasificar_categoria(f"{titulo} {descripcion}"),
            "price": extraer_precio(f"{titulo} {descripcion}"),
            "desc": (descripcion[:220] or f"Actividad publicada por {municipio}."),
        })

    return eventos


def extraer_eventos_html_fuente(
    html: str, comarca: str, municipio: str, url: str
) -> list[dict]:
    host = urllib.parse.urlparse(url).hostname or ""
    if host.lower().endswith("pizarra.es"):
        eventos = extraer_eventos_noticias_pizarra(html, comarca, municipio)
        if eventos or "celda-listado-productos" in html:
            return eventos
    return extraer_eventos_html(html, comarca, municipio)


def _dominio_raiz(netloc: str) -> str:
    partes = netloc.lower().split(":")[0].split(".")
    return ".".join(partes[-2:]) if len(partes) >= 2 else netloc.lower()


def buscar_subpaginas_agenda(base_url: str, html: str) -> list[str]:
    hoy, _, fecha_max = obtener_ventana_ejecucion()
    enlaces = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, re.DOTALL | re.IGNORECASE)
    base_parsed = urllib.parse.urlparse(base_url)
    raiz_base = _dominio_raiz(base_parsed.netloc)
    candidatos: list[tuple[int, str]] = []
    vistos = {base_url.rstrip("/")}

    for href, texto in enlaces:
        href_limpio = href.strip()
        if not href_limpio or href_limpio.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        if re.search(r"\.(?:pdf|jpg|jpeg|png|gif|zip|doc|docx)$", href_limpio, re.IGNORECASE):
            continue

        destino = urllib.parse.urljoin(base_url, href_limpio).split("#")[0]
        dest_parsed = urllib.parse.urlparse(destino)
        if _dominio_raiz(dest_parsed.netloc) != raiz_base:
            continue
        clave_url = destino.rstrip("/")
        if clave_url in vistos:
            continue

        combinado = f"{dest_parsed.netloc} {dest_parsed.path} {limpiar_html(texto)}".lower()
        prioridad = None
        if any(k in combinado for k in ("agenda", "eventos")):
            prioridad = 1
        elif any(k in combinado for k in ("programacion", "actividades", "navidad")):
            prioridad = 2
        elif "cultura" in combinado:
            prioridad = 3

        if prioridad is not None:
            vistos.add(clave_url)
            candidatos.append((prioridad, destino))
            if prioridad == 1 and (fecha_max.year, fecha_max.month) != (hoy.year, hoy.month):
                ruta_mes_sig = f"{destino.rstrip('/')}/{fecha_max.year:04d}-{fecha_max.month:02d}/"
                if ruta_mes_sig.rstrip("/") not in vistos:
                    vistos.add(ruta_mes_sig.rstrip("/"))
                    candidatos.append((1, ruta_mes_sig))

    candidatos.sort(key=lambda item: item[0])
    return [url for _, url in candidatos[:MAX_SUBPAGINAS_AGENDA]]


def urls_directas_dinamicas(municipio: str) -> list[str]:
    """Genera las URLs directas del municipio adaptadas a los meses cubiertos en los próximos 30 días."""
    hoy, _, fecha_max = obtener_ventana_ejecucion()
    urls = list(AGENDAS_DIRECTAS.get(municipio, []))
    if municipio == "Málaga Capital":
        for anio, mes in meses_en_ventana(hoy, fecha_max):
            urls.append(
                f"https://cultura.malaga.eu/es/agenda/detalle-de-agenda/index.html?calYear={anio}&calMonth={mes - 1}"
            )
    return urls


def _rastrear_un_municipio(comarca: str, municipio: str, url: str) -> tuple[str, list[dict]]:
    evs_municipio = []
    urls_visitadas = set()

    # 1. Agendas culturales directas adaptadas a la ventana móvil de 30 días
    for url_directa in urls_directas_dinamicas(municipio):
        if url_directa.rstrip("/") in urls_visitadas:
            continue
        try:
            html_dir = descargar_url(url_directa, timeout=5)
            urls_visitadas.add(url_directa.rstrip("/"))
            evs_municipio.extend(extraer_eventos_jsonld(html_dir, comarca, municipio))
            evs_municipio.extend(
                extraer_eventos_html_fuente(html_dir, comarca, municipio, url_directa)
            )
        except Exception:
            continue

    # 2. Portada oficial, API WordPress (si aplica), RSS y subpáginas de agenda
    try:
        html = descargar_url(url, timeout=5)
        urls_visitadas.add(url.rstrip("/"))

        if "wp-content" in html or "tribe-events" in html:
            evs_municipio.extend(extraer_eventos_wp_api(url, comarca, municipio))

        evs_municipio.extend(extraer_eventos_jsonld(html, comarca, municipio))
        evs_municipio.extend(extraer_eventos_rss(url, html, comarca, municipio))
        evs_municipio.extend(extraer_eventos_html_fuente(html, comarca, municipio, url))

        for url_agenda in buscar_subpaginas_agenda(url, html):
            if url_agenda.rstrip("/") in urls_visitadas:
                continue
            urls_visitadas.add(url_agenda.rstrip("/"))
            try:
                html_agenda = descargar_url(url_agenda, timeout=4)
                evs_municipio.extend(extraer_eventos_jsonld(html_agenda, comarca, municipio))
                evs_municipio.extend(
                    extraer_eventos_html_fuente(html_agenda, comarca, municipio, url_agenda)
                )
            except Exception:
                continue
    except Exception:
        if not evs_municipio:
            return f"   ⚠️  Sin respuesta: {municipio} ({url})", []

    unicos = []
    vistos = set()
    for ev in evs_municipio:
        clave = (ev["title"].lower(), ev["date"])
        if clave not in vistos:
            vistos.add(clave)
            unicos.append(ev)

    if unicos:
        return f"   ✅ {municipio}: {len(unicos)} evento(s) detectado(s)", unicos
    return f"   ➖ {municipio}: sin eventos detectables en ventana", []


def rastrear_fuentes_oficiales(datos_por_comarca: dict) -> list[dict]:
    encontrados = []
    tareas = []
    print("🌐 Consultando fuentes oficiales de los municipios...")

    for comarca, (_, _, data) in datos_por_comarca.items():
        for municipio, info in data.items():
            url = (info.get("oficial") or {}).get("url")
            if url:
                tareas.append((comarca, municipio, url))

    with ThreadPoolExecutor(max_workers=12) as pool:
        futuros = [pool.submit(_rastrear_un_municipio, c, m, u) for c, m, u in tareas]
        for futuro in as_completed(futuros):
            mensaje, evs = futuro.result()
            print(mensaje)
            encontrados.extend(evs)

    return encontrados


def leer_js_data(ruta: Path) -> dict:
    contenido = ruta.read_text(encoding="utf-8")
    match = re.search(r"const\s+[A-Z_]+\s*=\s*(\{.*\})\s*;?\s*$", contenido, re.DOTALL)
    if not match:
        raise ValueError(f"No se pudo interpretar la estructura de {ruta}")
    objeto_str = match.group(1)

    def citar_claves(m: re.Match) -> str:
        if m.group(1) is not None:
            return m.group(1)
        return f'{m.group(2)}"{m.group(3)}":'

    objeto_json = re.sub(
        r'("(?:\\.|[^"\\])*")|([{,]\s*)([a-zA-Z0-9_]+)\s*:',
        citar_claves,
        objeto_str,
    )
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


def _parsear_precio_csv(valor: str | None) -> float:
    limpio = (valor or "").strip().replace(",", ".")
    if not limpio:
        return 0.0
    try:
        return max(0.0, float(limpio))
    except ValueError:
        return 0.0


def main():
    usar_web = "--web" in sys.argv
    _, fecha_min_dt, fecha_max_dt = obtener_ventana_ejecucion()
    fecha_min = fecha_min_dt.isoformat()
    fecha_max = fecha_max_dt.isoformat()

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
            titulo = (fila.get("title") or "").strip()
            fecha = (fila.get("date") or "").strip()
            comarca_fila = (fila.get("comarca") or "").strip()
            municipio_fila = (fila.get("municipio") or "").strip()
            if titulo and fecha and comarca_fila and municipio_fila:
                nuevos_eventos.append({
                    "comarca": comarca_fila,
                    "municipio": municipio_fila,
                    "title": titulo,
                    "date": fecha,
                    "time": (fila.get("time") or "19:00").strip() or "19:00",
                    "age": (fila.get("age") or "Todos los públicos").strip() or "Todos los públicos",
                    "category": (fila.get("category") or "Talleres y Cultura").strip() or "Talleres y Cultura",
                    "price": _parsear_precio_csv(fila.get("price")),
                    "desc": (fila.get("desc") or "").strip(),
                })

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
