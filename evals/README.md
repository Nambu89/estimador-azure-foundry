# Evaluación del estimador

Medimos si el agente responde bien con un dataset fijo y evaluadores de Foundry, para comparar versiones con la misma vara. Usa `azd ai eval`, de la extensión `azure.ai.evaluations` (en preview: los comandos pueden cambiar).

| Archivo | Qué es |
| --- | --- |
| `instrucciones-agente.md` | Lo que hace el agente, sus reglas y los casos límite. `generate` lo usa para escribir el dataset y la rúbrica, porque Foundry no conoce las instrucciones de un Hosted Agent con código propio |
| `datasets/estimador-casos.jsonl` | El dataset de la evaluación: 10 filas de las 15 que generó `generate` (quitamos las duplicadas o con premisas dudosas, y una que chivaba la regla) y 5 casos propios, entre ellos el fallo conocido del almacenamiento de SQL |
| `azure.eval.yaml` | La evaluación (la crea `azd ai eval init`) |

## Pasos

Todo se lanza desde la raíz del repo, con la sesión de azd en la cuenta de la suscripción del agente.

1. Instalar la extensión y anotar las versiones:

	```bash
	azd extension install azure.ai.evaluations
	azd version
	azd extension list --installed
	azd ai eval version
	```

2. Generar el dataset y la rúbrica (es un trabajo de pago y tarda unos minutos):

	```bash
	azd ai eval generate --from prompt --target estimador-azure \
		--generation-model gpt-5-mini \
		--agent-instruction-file evals/instrucciones-agente.md \
		--max-samples 15 --no-prompt
	```

	Lee las filas y la rúbrica que deja en `evals/` antes de seguir.

3. El dataset definitivo ya está en `evals/datasets/estimador-casos.jsonl` (revisado a mano). El que deja `generate` se queda como referencia.

4. Configurar y registrar la evaluación. `create` publica la rúbrica como versión nueva si el JSON ha cambiado (no uses `evaluator update` a la vez: deja el proyecto con una versión que la configuración no conoce):

	```bash
	azd ai eval init --path ./evals --source dataset --evaluation-level turn --target estimador-azure \
		--dataset evals/datasets/estimador-casos.jsonl \
		--evaluator estimador-azure-evaluator,builtin.task_completion,builtin.task_adherence \
		--judge-model gpt-5-mini --name estimador-calidad --no-prompt
	azd ai eval create estimador-calidad
	```

5. Medición de partida, antes de tocar el agente:

	```bash
	mkdir -p evals/resultados
	azd ai eval run start --eval estimador-calidad --name baseline
	azd ai eval run output list --eval estimador-calidad --failed-only
	azd ai eval run output export --eval estimador-calidad --output-file evals/resultados/baseline.json
	```

6. Después del cambio en el agente: `azd deploy` y la misma evaluación con otro nombre:

	```bash
	azd deploy
	azd ai eval run start --eval estimador-calidad --name fix
	azd ai eval run output export --eval estimador-calidad --output-file evals/resultados/fix.json
	```

`run start` no fija la versión del agente: evalúa la que esté activa al empezar. Por eso la medición de partida va antes del `azd deploy`.

## Coste

Cada fila llama al agente (que a su vez llama al modelo y a las herramientas) y al juez. Con unas 20 filas, cuenta con algo del orden de un euro por medición. `generate` también consume tokens.
