# Capstone · Horarios de cursos: clásico vs. LLM vs. híbrido

**Equipo:** Daniel Salazar, Andretty Ochoa, Jalil Chano · **Consigna:** [`project/capstone.md`](../capstone.md)

> **Estado (30 de noviembre):** código base, brazo clásico y brazo híbrido listos y probados en los ejemplos. Falta el generador de las 100 instancias, el brazo LLM directo, las corridas completas, las figuras y el reporte. El reparto está en [`equipo/INDICACIONES.md`](equipo/INDICACIONES.md).

## Estructura

```
REPORT.md            reporte (≤ 4 000 palabras)
PROPUESTA.md         propuesta de una página
slides.md            presentación de 8 minutos
code/                todo el código (ver abajo)
data/ejemplos/       3 instancias hechas a mano (fuera del benchmark; sirven para pruebas y prompts)
data/instancias/     las 100 instancias del benchmark, 25 por nivel (las genera code/generador.py)
results/*.csv        todas las corridas, crudas
fig/*.png            figuras
.llm_cache/          respuestas del LLM (caché obligatoria del curso)
AI_LOG.md            uso de IA declarado por cada integrante
equipo/              reparto del trabajo
```

| Archivo en `code/` | Qué hace |
|---|---|
| `config.py` | protocolo: modelo, temperatura, semillas, límites, niveles |
| `instancia.py` | formato de una instancia y su validación |
| `verificador.py` | decide si un horario es correcto (sin LLM) |
| `csp.py` | solver CSP: AC-3 + backtracking con MRV y forward checking |
| `brazo_clasico.py` | brazo clásico y variantes de la ablación del solver |
| `brazo_hibrido.py` | brazo híbrido: el LLM escribe el modelo y el CSP lo resuelve, con refinamiento |
| `extraer_json.py` | saca el JSON de la respuesta del LLM |
| `diferencias_modelo.py` | compara el modelo del LLM con el real (taxonomía) |
| `llm_cliente.py`, `aicourse/` | cliente del curso con caché, tokens y tiempo |

## Reproducir desde un clon limpio

Requisitos: Python 3.10+ y [Ollama](https://ollama.com) con `qwen2.5:3b` (`ollama pull qwen2.5:3b`). No hace falta GPU ni API de pago.

```
python -m venv .venv
.venv\Scripts\activate                # Linux/macOS: source .venv/bin/activate
pip install numpy pandas matplotlib pytest requests
cd project/<carpeta>/code
python -m pytest tests -q
python brazo_clasico.py ../data/ejemplos --variantes todas
python brazo_hibrido.py ../data/ejemplos --falso       # sin Ollama; prueba de cañerías, no se reporta
```

Con `.llm_cache/` del repo, las llamadas al LLM salen de la caché y los números se regeneran sin volver a correr el modelo. Los comandos del benchmark completo (`generador.py --todo`, `correr_todo.py` y `figuras.py`) se agregan aquí cuando estén listos.

`results/pruebas/` tiene corridas de humo sobre los ejemplos; no son resultados del benchmark.
