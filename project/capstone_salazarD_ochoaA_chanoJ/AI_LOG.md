# AI_LOG · Capstone (horarios de cursos)

Política del curso: [`resources/ai-policy.md`](../../resources/ai-policy.md). Cada integrante anota aquí, con honestidad, qué herramientas de IA usó, para qué y qué revisó o cambió por su cuenta. El LLM que se *evalúa* en el experimento (`qwen2.5:3b`) no va aquí: sus respuestas quedan en `.llm_cache/` y en los CSV.

## Daniel Salazar

### 30 de noviembre · planificación y código base
- **Herramienta.** Claude Code (Anthropic), trabajando en mi computadora sobre este repositorio.
- **Qué pedí.** Leer `project/capstone.md` y lo que enlaza (`setup.md`, `duel-scorecard.md`, `ai-policy.md` y la taxonomía de la HW2), proponer el problema y la división del trabajo, y escribir la base del proyecto.
- **Qué obtuve.** La propuesta de usar horarios de cursos con CSP, que reutiliza la idea de la HW2 (el LLM escribe el modelo y un solver lo resuelve). El código base: el formato de instancia y su validación (`instancia.py`), el verificador (`verificador.py`), el solver con AC-3, MRV y forward checking que se pueden apagar uno por uno (`csp.py`), el brazo clásico, el brazo híbrido con refinamiento, el extractor de JSON, la comparación de modelos para la taxonomía, 3 instancias de ejemplo hechas a mano y 20 pruebas. El cliente del LLM (`llm_cliente.py`, `aicourse/`) lo copiamos de nuestra HW2.
- **Decisiones que tomé yo.** El problema (horarios), que el trabajo sea grupal con una carpeta por estudiante al final, el reparto entre los tres y el protocolo de la HW2 (`qwen2.5:3b`, temperatura 0.7, 3 semillas).
- **Qué revisé y qué puedo explicar.** *(pendiente: lo escribo yo después de revisar el código)*

## Andretty Ochoa

*(pendiente)*

## Jalil Chano

*(pendiente)*
