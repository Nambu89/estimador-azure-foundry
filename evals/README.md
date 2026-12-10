# Evaluación del estimador

Medimos si el agente responde bien con un dataset fijo y evaluadores de Foundry, para comparar versiones con la misma vara. Usa `azd ai eval`, de la extensión `azure.ai.evaluations` (en preview: los comandos pueden cambiar).

| Archivo | Qué es |
| --- | --- |
| `instrucciones-agente.md` | Lo que hace el agente, sus reglas y los casos límite. `generate` lo usa para escribir el dataset y la rúbrica, porque Foundry no conoce las instrucciones de un Hosted Agent con código propio |
| `datasets/estimador-casos.jsonl` | El dataset de la evaluación: 10 filas de las 15 que generó `generate` (quitamos las duplicadas o con premisas dudosas, y una que chivaba la regla) y 5 casos propios, entre ellos el fallo conocido del almacenamiento de SQL. Las filas que solo provocaban una pregunta traen ahora todos los datos (versión 2.0) |
| `evaluators/estimador-azure-evaluator.json` | La rúbrica (v5): siete dimensiones con peso y umbral de aprobado 0,7 |
| `azure.eval.yaml` | Las evaluaciones (las crea `azd ai eval init`) |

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

4. Configurar y registrar la evaluación. `azure.eval.yaml` ya trae dos: `estimador-calidad` (la rúbrica más `builtin.task_completion` y `builtin.task_adherence`) y `estimador-rubrica` (solo la rúbrica). Usa `estimador-rubrica`: en `1.0.0-beta.2` los dos evaluadores de serie dan error en las filas con llamadas a herramientas («The 'arguments' field must be a dictionary»).

	`create` publica el dataset y la rúbrica como versiones nuevas si los ficheros han cambiado. No uses `evaluator update` a la vez: deja en el proyecto una versión que la configuración no conoce y `create` falla.

	```bash
	azd ai eval create estimador-rubrica
	```

	Para generar y para evaluar, tu usuario necesita el rol Foundry User en la cuenta de Foundry, no solo en el proyecto.

5. Medición de partida, antes de tocar el agente. `run start` imprime el id de la evaluación y el del run; los necesitas para exportar:

	```bash
	mkdir -p evals/resultados
	azd ai eval run start --eval estimador-rubrica --name baseline
	azd ai eval run output list --eval <id-de-la-eval> --run <id-del-run> --failed-only
	azd ai eval run output export --eval <id-de-la-eval> --run <id-del-run> --output-file evals/resultados/baseline.json
	```

6. Después del cambio en el agente: `azd deploy` y la misma evaluación con otro nombre:

	```bash
	azd deploy estimador-azure
	azd ai eval run start --eval estimador-rubrica --name fix
	azd ai eval run output export --eval <id-de-la-eval> --run <id-del-run> --output-file evals/resultados/fix.json
	```

`run start` no fija la versión del agente: evalúa la que esté activa al empezar. Por eso la medición de partida va antes del `azd deploy`. Y si cambias la rúbrica o el dataset, repite la medición de partida con el agente de antes: si cambian el juez y el agente a la vez, no sabes qué ha movido la nota.

## Resultados del capítulo 2

| Run | Agente | Rúbrica | Aprobados |
| --- | --- | --- | --- |
| baseline | v6 | v4 | 73,3 % (11 de 15) |
| baseline-v5 | v6 | v5 | 60,0 % (9 de 15) |
| fix | v7 | v5 | 93,3 % (14 de 15) |

La rúbrica v5 exige que la cantidad tenga sentido (la v4 aprobó 4.162 € por una web pequeña que cuesta unos 270 €) y el dataset trae los datos completos en los casos que solo provocaban una pregunta. La v7 pasa a precio por hora los medidores que la api cobra por día: el modelo confundía días con horas.

Lo que el 93,3 % no dice: gen-10 aprueba con 13.305,57 € cuando son unos 1.734 € (multiplica por 8 un precio de «8 vCore» que ya cubre los 8 vCores), y con 15 casos la comparación del portal da la mejora como no concluyente.

## Coste

Cada fila llama al agente (que a su vez llama al modelo y a las herramientas) y al juez. En nuestras mediciones, un run de 15 filas usó unos 5,7 millones de tokens del agente, unos 80.000 del juez y unos 15 minutos. `generate` también consume tokens.
