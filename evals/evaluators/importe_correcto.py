"""Evaluador de código para Foundry: ¿el total mensual del agente coincide con el importe esperado?

Foundry ejecuta grade() en un sandbox sin red, con la biblioteca estándar de Python.
Devuelve 1.0 si el total cae dentro de la tolerancia y 0.0 si no, o si la respuesta no trae total.

Lee de cada fila del dataset:
- importe_esperado: total mensual correcto en EUR, calculado a mano (p. ej. "415.89").
- tolerancia: desvío relativo admitido (p. ej. "0.02" para un 2 %). Por defecto, 0.02.

Y de la respuesta del agente, la línea «**Total mensual:** <importe> EUR». Si hay varias, vale la última.
"""
import re

TOLERANCIA_POR_DEFECTO = 0.02

_LINEA_TOTAL = re.compile(r"total mensual:?\**\s*:?\s*([0-9][0-9.,\s]*[0-9])\s*(?:EUR|€)", re.IGNORECASE)


def _numero(texto):
	"""Convierte «1734.06», «1734,06», «1.734,06» o «1,734.06» en 1734.06."""
	t = re.sub(r"\s", "", texto)
	if "," in t and "." in t:
		decimal = "," if t.rfind(",") > t.rfind(".") else "."
		miles = "." if decimal == "," else ","
		t = t.replace(miles, "").replace(decimal, ".")
	elif "," in t:
		t = t.replace(",", ".") if re.search(r",\d{1,2}$", t) else t.replace(",", "")
	elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
		t = t.replace(".", "")
	return float(t)


def _respuesta(sample, item):
	"""El texto del agente: Foundry lo deja en item["sample"]["output_text"] (o en sample, según la versión de la api)."""
	for origen in (item.get("sample"), sample):
		if isinstance(origen, dict) and origen.get("output_text"):
			return str(origen["output_text"])
	return str(item.get("response") or "")


def total_de(texto):
	"""El último total mensual que aparece en la respuesta, o None si no hay ninguno."""
	encontrados = _LINEA_TOTAL.findall(texto or "")
	return _numero(encontrados[-1]) if encontrados else None


def grade(sample: dict, item: dict) -> float:
	esperado = float(item["importe_esperado"])
	tolerancia = float(item.get("tolerancia") or TOLERANCIA_POR_DEFECTO)
	total = total_de(_respuesta(sample or {}, item))
	if total is None or esperado <= 0:
		return 0.0
	return 1.0 if abs(total - esperado) / esperado <= tolerancia else 0.0
