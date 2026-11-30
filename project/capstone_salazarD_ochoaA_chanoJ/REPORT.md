# Capstone · Horarios de cursos: clásico vs. LLM vs. híbrido

**Equipo:** Daniel Salazar, Andretty Ochoa, Jalil Chano · **Modelo: `qwen2.5:3b`** (Ollama local), temperatura 0.7, semillas 0, 1 y 2.

> Borrador. Las secciones se llenan con los números de `results/` cuando terminen las corridas.

## 1. Problema y motivación

## 2. Enfoque clásico

CSP con una variable por curso y valores (franja, aula); AC-3 antes de buscar y backtracking con MRV y forward checking (`code/csp.py`, `code/brazo_clasico.py`).

**Garantía.** Sobre dominios finitos, el backtracking es sólido (todo horario que devuelve cumple el modelo) y completo (si existe un horario lo encuentra; si dice "sin solución", no existe), **siempre que** no se alcance el límite de nodos ni de tiempo. AC-3 no cambia el conjunto de soluciones. **Condición:** el modelo formal tiene que ser fiel al problema; el solver no puede saber si falta un requisito.

## 3. Enfoque LLM

## 4. Arquitectura híbrida

## 5. Diseño experimental

## 6. Resultados

### Duel Scorecard

| Eje | Clásico | LLM | Híbrido | Evidencia |
|---|---|---|---|---|
| Correctness | | | | |
| Guarantee | | | | |
| Cost | | | | |
| Latency | | | | |
| Reproducibility | | | | |
| Scaling | | | | |
| Interpretability | | | | |
| Failure mode | | | | |

### Escalamiento

### Ablación

## 7. Análisis de fallos

## 8. Dónde pudimos ser injustos

## 9. Recomendación de despliegue

## 10. Qué haríamos con tres meses más
