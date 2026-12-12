"""El evaluador de código del capítulo 3: lee el total de la respuesta y lo compara con el importe esperado."""
import importlib.util
from pathlib import Path

import pytest

_RUTA = Path(__file__).parents[1] / "evals" / "evaluators" / "importe_correcto.py"
_spec = importlib.util.spec_from_file_location("importe_correcto", _RUTA)
importe_correcto = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(importe_correcto)
grade = importe_correcto.grade
total_de = importe_correcto.total_de


def _fila(respuesta: str, esperado: str = "1734.06", tolerancia: str | None = None) -> dict:
	fila = {"importe_esperado": esperado, "sample": {"output_text": respuesta}}
	if tolerancia is not None:
		fila["tolerancia"] = tolerancia
	return fila


@pytest.mark.parametrize("linea, total", [
	("**Total mensual:** 1734.06 EUR", 1734.06),
	("**Total mensual:** 1.734,06 EUR", 1734.06),
	("**Total mensual:** 1,734.06 EUR", 1734.06),
	("**Total mensual:** 415,89 EUR", 415.89),
	("Total mensual: 13305.57 €", 13305.57),
	("**Total mensual: 1734.06 EUR**", 1734.06),
	("**Total mensual:** 1.734 EUR", 1734.0),
])
def test_lee_el_total_en_varios_formatos(linea, total):
	assert total_de(f"Arquitectura...\n\n{linea}\n\nSupuestos...") == pytest.approx(total)


def test_vale_la_ultima_linea_de_total():
	assert total_de("**Total mensual:** 10.00 EUR\n...\n**Total mensual:** 20.00 EUR") == pytest.approx(20.0)


def test_el_total_exacto_aprueba():
	assert grade({}, _fila("**Total mensual:** 1734.06 EUR")) == 1.0


def test_dentro_del_dos_por_ciento_aprueba():
	assert grade({}, _fila("**Total mensual:** 1760.00 EUR")) == 1.0


def test_fuera_de_la_tolerancia_suspende():
	assert grade({}, _fila("**Total mensual:** 1800.00 EUR")) == 0.0


def test_multiplicar_por_ocho_los_vcores_suspende():
	"""El fallo de gen-10 en el capítulo 2: el precio del SKU ya incluía los 8 vCores."""
	assert grade({}, _fila("**Total mensual:** 13305.57 EUR")) == 0.0


def test_la_tolerancia_sale_de_la_fila():
	assert grade({}, _fila("**Total mensual:** 1800.00 EUR", tolerancia="0.05")) == 1.0


def test_sin_linea_de_total_suspende():
	assert grade({}, _fila("¿En qué región lo quieres?")) == 0.0


def test_lee_la_respuesta_si_llega_en_sample():
	assert grade({"output_text": "**Total mensual:** 1734.06 EUR"}, {"importe_esperado": "1734.06"}) == 1.0


def test_el_dataset_de_importes_esta_completo():
	"""Cada caso lleva pregunta, importe, tolerancia, fecha del precio y la cuenta para revisarlo en un PR."""
	import json
	ruta = Path(__file__).parents[1] / "evals" / "datasets" / "estimador-importes.jsonl"
	filas = [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines() if linea.strip()]
	assert len({f["id"] for f in filas}) == len(filas)
	for f in filas:
		assert f["query"] and f["calculo"] and f["fecha_precio"]
		assert float(f["importe_esperado"]) > 0
		assert 0 < float(f["tolerancia"]) < 0.1
		# El importe exacto aprueba con su propio evaluador
		assert grade({}, {**f, "sample": {"output_text": f"**Total mensual:** {f['importe_esperado']} EUR"}}) == 1.0
