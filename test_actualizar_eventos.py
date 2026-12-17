import unittest
from datetime import date, timedelta
from unittest.mock import patch

import actualizar_eventos


class ExtraerEventosSinPerdidasTests(unittest.TestCase):
    def test_decodifica_html_legacy_sin_charset_http(self):
        contenido = "Pizarra, Málaga y canción".encode("cp1252")

        self.assertEqual(
            actualizar_eventos.decodificar_respuesta(contenido),
            "Pizarra, Málaga y canción",
        )

    def test_no_asigna_ano_futuro_a_fechas_con_dia_semana_historico(self):
        hoy = date(2026, 12, 16)
        with patch.object(
            actualizar_eventos,
            "obtener_ventana_ejecucion",
            return_value=(hoy, hoy - timedelta(days=7), hoy + timedelta(days=45)),
        ):
            fecha, _ = actualizar_eventos.extraer_fecha_iso(
                "03 Ene Pizarra. Mañana miércoles 4 de enero se explicará la ruta."
            )

        self.assertIsNone(fecha)

    def test_acepta_fecha_futura_con_dia_semana_correcto(self):
        hoy = date(2026, 12, 16)
        with patch.object(
            actualizar_eventos,
            "obtener_ventana_ejecucion",
            return_value=(hoy, hoy - timedelta(days=7), hoy + timedelta(days=45)),
        ):
            fecha, _ = actualizar_eventos.extraer_fecha_iso(
                "El sábado 2 de enero habrá una actividad."
            )

        self.assertEqual(fecha, "2027-01-02")

    def test_reconoce_actividades_ludicas(self):
        actividades = (
            ("Jornada de juegos cooperativos", "Encuentro abierto a familias."),
            ("Encuentro lúdico familiar", "Programa abierto a todas las edades."),
            ("Jornada de ocio familiar", "Propuesta para disfrutar con niños."),
            ("Gymkana infantil", "Recorrido de pistas por el municipio."),
            ("Campamento urbano", "Actividad para niños durante las vacaciones."),
            ("Sesión recreativa", "Encuentro abierto a todas las edades."),
            ("Creación de manualidades", "Actividad abierta al público."),
            ("Escape room familiar", "Resolución de acertijos por equipos."),
            ("Animación infantil", "Jornada para familias y público infantil."),
        )

        for titulo, descripcion in actividades:
            with self.subTest(titulo=titulo):
                self.assertTrue(actualizar_eventos.es_plan_cultural(titulo, descripcion))

    def test_ignora_contenedor_que_agrega_varias_tarjetas(self):
        fecha = (date.today() + timedelta(days=5)).isoformat()
        html = (
            '<section class="event-list"><h2>Agenda municipal</h2>'
            f"<article><h3>Juegos tradicionales</h3><p>Actividad el {fecha}.</p></article>"
            "</section>"
        )

        eventos = actualizar_eventos.extraer_eventos_html(
            html, "Comarca", "Municipio"
        )

        self.assertEqual([evento["title"] for evento in eventos], ["Juegos tradicionales"])

    def test_conserva_tarjeta_con_fecha_fuera_del_bloque_anidado(self):
        fecha = (date.today() + timedelta(days=5)).isoformat()
        html = (
            '<div class="filaagenda"><p class="fechaagenda">'
            f"{fecha}</p><div class=\"eventotop\"><a>Juegos tradicionales</a>"
            "<p>Actividad familiar</p></div></div>"
        )

        eventos = actualizar_eventos.extraer_eventos_html(
            html, "Comarca", "Municipio"
        )

        self.assertEqual([evento["title"] for evento in eventos], ["Juegos tradicionales"])

    def test_no_confunde_fecha_de_publicacion_de_pizarra_con_fecha_de_evento(self):
        html = (
            '<div class="celda-listado-productos celda-noticias">'
            '<p class="datos-noticia"><span class="fecha">02&nbsp;Ene</span></p>'
            "<h2><a>Concierto de invierno en Pizarra</a></h2>"
            "<p>Una actividad cultural para todos los públicos.</p>"
            "</div><!-- Datos noticia --></div><!-- Fin Actualidad -->"
        )

        hoy = date(2026, 12, 16)
        with patch.object(
            actualizar_eventos,
            "obtener_ventana_ejecucion",
            return_value=(hoy, hoy - timedelta(days=7), hoy + timedelta(days=45)),
        ):
            eventos = actualizar_eventos.extraer_eventos_html_fuente(
                html, "Valle del Guadalhorce", "Pizarra", "https://www.pizarra.es/noticias"
            )

        self.assertEqual(eventos, [])

    def test_pizarra_conserva_noticia_reciente_con_fecha_de_evento(self):
        html = (
            '<div class="celda-listado-productos celda-noticias">'
            '<p class="datos-noticia"><span class="fecha">11&nbsp;Dic</span></p>'
            "<h2><a>Concierto de invierno en Pizarra</a></h2>"
            "<p>El concierto será el sábado 2 de enero de 2027.</p>"
            "</div><!-- Datos noticia --></div><!-- Fin Actualidad -->"
        )

        hoy = date(2026, 12, 16)
        with patch.object(
            actualizar_eventos,
            "obtener_ventana_ejecucion",
            return_value=(hoy, hoy - timedelta(days=7), hoy + timedelta(days=45)),
        ):
            eventos = actualizar_eventos.extraer_eventos_noticias_pizarra(
                html, "Valle del Guadalhorce", "Pizarra"
            )

        self.assertEqual(len(eventos), 1)
        self.assertEqual(eventos[0]["date"], "2027-01-02")

    def test_no_duplica_el_contenedor_de_agenda_de_marbella(self):
        html = (
            '<section class="agenda-list"><div class="el-item">'
            "<a>San Pedro brilla en Navidad</a>"
            "<p>27 Noviembre 2026 - 05 Enero 2027</p></div>"
            '<div class="el-item"><a>Circo Berlín Zirkus</a>'
            "<p>4 Diciembre 2026 - 17 Enero 2027</p></div></section>"
        )

        eventos = actualizar_eventos.extraer_eventos_html(
            html, "Costa del Sol", "Marbella"
        )

        self.assertEqual(
            {evento["title"] for evento in eventos},
            {"San Pedro brilla en Navidad", "Circo Berlín Zirkus"},
        )
        self.assertEqual(
            next(evento["date"] for evento in eventos if evento["title"] == "San Pedro brilla en Navidad"),
            "2027-01-05",
        )

    def test_separa_entradas_de_actualidad_institucional(self):
        fecha = (date.today() + timedelta(days=5)).strftime("%d/%m/%Y")
        titulos = (
            "Visita guiada temática",
            "Taller de cerámica para adultos",
            "Visita guiada de Arqueología",
        )
        entradas = "".join(
            '<div class="type-colleccion-entry"><h4 class="title-type-collection">'
            f"<a>{titulo}</a></h4><p class=\"fecha\"><span>{fecha}</span></p></div>"
            for titulo in titulos
        )
        html = f'<div class="type-colleccion actualidad-noticias">{entradas}</div>'

        eventos = actualizar_eventos.extraer_eventos_html(
            html, "Comarca", "Municipio"
        )

        self.assertEqual([evento["title"] for evento in eventos], list(titulos))

    def test_limita_subpaginas_de_agenda_para_evitar_ruido(self):
        hoy = date(2026, 1, 1)
        html = "".join(
            f'<a href="/agenda/{numero}">Agenda cultural {numero}</a>'
            for numero in range(12)
        )

        with patch.object(
            actualizar_eventos,
            "obtener_ventana_ejecucion",
            return_value=(hoy, hoy, date(2026, 1, 6)),
        ):
            urls = actualizar_eventos.buscar_subpaginas_agenda(
                "https://municipio.test/", html
            )

        self.assertEqual(len(urls), 3)

    def test_incluye_agendas_oficiales_adicionales_de_malaga(self):
        urls = actualizar_eventos.urls_directas_dinamicas("Málaga Capital")

        self.assertTrue({
            "https://latermicamalaga.com/agenda/",
            "https://centrepompidou-malaga.eu/agenda/",
            "https://carmenthyssenmalaga.org/actividades",
            "https://www.museosdeandalucia.es/web/museodemalaga/actualidad",
        }.issubset(urls))

    def test_no_incluye_texto_sin_indicios_de_evento(self):
        self.assertFalse(
            actualizar_eventos.es_plan_cultural(
                "Horario de atención municipal",
                "Información sobre oficinas y trámites administrativos.",
            )
        )

    def test_descarta_ruta_de_autobus_y_conserva_ruta_cultural(self):
        self.assertFalse(
            actualizar_eventos.es_plan_cultural(
                "En marcha la nueva ruta M-104 Pizarra-Zalea-Cerralba",
                "La nueva ruta inicia servicios como línea de autobús.",
            )
        )
        self.assertTrue(
            actualizar_eventos.es_plan_cultural(
                "Ruta guiada por el casco histórico",
                "Recorrido cultural abierto al público.",
            )
        )
        self.assertFalse(
            actualizar_eventos.es_plan_cultural(
                "ITV Móvil para ciclomotores en Pizarra",
                "Inspección de ciclomotores en el polígono industrial.",
            )
        )

    def test_extrae_todas_las_tarjetas_html(self):
        fecha = (date.today() + timedelta(days=5)).isoformat()
        tarjetas = "".join(
            f"<article><h2>Concierto número {numero}</h2>"
            f"<p>Evento cultural programado para {fecha}.</p></article>"
            for numero in range(25)
        )

        eventos = actualizar_eventos.extraer_eventos_html(
            tarjetas, "Comarca", "Municipio"
        )

        self.assertEqual(len(eventos), 25)

    def test_extrae_todas_las_entradas_rss(self):
        entradas = "".join(
            f"<item><title>Concierto número {numero}</title>"
            f"<description>{(date.today() + timedelta(days=60 + numero)).isoformat()}</description>"
            "</item>"
            for numero in range(31)
        )
        xml = f"<rss><channel>{entradas}</channel></rss>"

        with patch.object(actualizar_eventos, "descargar_url", return_value=xml):
            eventos = actualizar_eventos.extraer_eventos_rss(
                "https://municipio.test/", "", "Comarca", "Municipio"
            )

        self.assertEqual(len(eventos), 31)

    def test_combina_jsonld_rss_y_tarjetas_en_portada(self):
        evento = {
            "comarca": "Comarca",
            "municipio": "Municipio",
            "title": "Evento de prueba",
            "date": (date.today() + timedelta(days=1)).isoformat(),
            "time": "19:00",
            "age": "Todos los públicos",
            "category": "Talleres y Cultura",
            "price": "0",
            "desc": "Prueba",
        }
        datos = {
            "Comarca": (
                None,
                None,
                {
                    "Municipio": {
                        "oficial": {"url": "https://municipio.test/"},
                    }
                },
            )
        }

        with (
            patch.object(actualizar_eventos, "AGENDAS_DIRECTAS", {}),
            patch.object(actualizar_eventos, "descargar_url", return_value="<html></html>"),
            patch.object(actualizar_eventos, "buscar_subpaginas_agenda", return_value=[]),
            patch.object(actualizar_eventos, "extraer_eventos_jsonld", return_value=[{**evento, "title": "Evento JSON-LD"}]),
            patch.object(actualizar_eventos, "extraer_eventos_rss", return_value=[{**evento, "title": "Evento RSS"}]),
            patch.object(actualizar_eventos, "extraer_eventos_html", return_value=[{**evento, "title": "Evento HTML"}]),
        ):
            encontrados = actualizar_eventos.rastrear_fuentes_oficiales(datos)

        self.assertEqual(
            {evento["title"] for evento in encontrados},
            {"Evento JSON-LD", "Evento RSS", "Evento HTML"},
        )


if __name__ == "__main__":
    unittest.main()
