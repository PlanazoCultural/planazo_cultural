import unittest
from datetime import date, timedelta
from unittest.mock import patch

import actualizar_eventos


class ExtraerEventosSinPerdidasTests(unittest.TestCase):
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
