"""Registra en Foundry el evaluador de código importe-correcto (evals/evaluators/importe_correcto.py).

azd ai eval publica rúbricas, pero los evaluadores de código están en preview y piden una cabecera de
opt-in que la extensión no envía. Por eso este se registra con el SDK y azure.eval.yaml lo usa por nombre.
Cada ejecución crea una versión nueva: después, sube «version» en azure.eval.yaml.

Uso, desde la raíz del repo y con la sesión de azd o az iniciada:
	FOUNDRY_PROJECT_ENDPOINT=https://<cuenta>.services.ai.azure.com/api/projects/<proyecto> \
	uv run --with "azure-ai-projects>=2.8.0" --with azure-identity python evals/registrar_evaluador.py
"""
import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import EvaluatorCategory, EvaluatorDefinitionType
from azure.identity import DefaultAzureCredential

NOMBRE = "importe-correcto"
CODIGO = Path(__file__).parent / "evaluators" / "importe_correcto.py"


def main() -> None:
	cliente = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
	version = cliente.evaluators.create_version(
		name=NOMBRE,
		evaluator_version={
			"name": NOMBRE,
			"categories": [EvaluatorCategory.QUALITY],
			"display_name": "Importe correcto",
			"description": "1 si el total mensual del agente está dentro de la tolerancia del importe esperado; 0 si no.",
			"definition": {
				"type": EvaluatorDefinitionType.CODE,
				"code_text": CODIGO.read_text(encoding="utf-8"),
				"init_parameters": {
					"type": "object",
					"properties": {
						"deployment_name": {"type": "string"},
						"pass_threshold": {"type": "number"},
					},
					"required": ["deployment_name", "pass_threshold"],
				},
				"metrics": {
					"result": {
						"type": "continuous",
						"desirable_direction": "increase",
						"min_value": 0.0,
						"max_value": 1.0,
					}
				},
				"data_schema": {
					"type": "object",
					"required": ["item"],
					"properties": {
						"item": {
							"type": "object",
							"properties": {
								"importe_esperado": {"type": "string"},
								"tolerancia": {"type": "string"},
							},
						},
					},
				},
			},
		},
		# Los evaluadores personalizados están en preview y piden esta cabecera
		headers={"Foundry-Features": "Evaluations=V1Preview"},
	)
	print(f"{NOMBRE}: versión {version.version}")


if __name__ == "__main__":
	main()
