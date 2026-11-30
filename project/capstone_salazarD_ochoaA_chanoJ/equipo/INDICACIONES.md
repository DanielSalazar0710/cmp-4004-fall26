# Capstone · Horarios de cursos: indicaciones del equipo

**Equipo:** Daniel Salazar, Andretty Ochoa, Jalil Chano · **Consigna:** [`project/capstone.md`](../../capstone.md) del repo del profe (manda sobre todo lo de aquí).

## 1. Qué vamos a hacer

Elegimos **horarios de cursos** (course timetabling), uno de los problemas sugeridos. Un departamento describe en inglés sus cursos, profesores, grupos, aulas, franjas horarias y algunos requisitos, y hay que devolver un horario válido. Lo resolvemos de tres formas y las comparamos con el Duel Scorecard:

| Brazo | Qué hace | Quién |
|---|---|---|
| **Clásico** | Recibe el modelo formal (JSON) y lo resuelve con un CSP: AC-3 + backtracking con MRV y forward checking (semana 6). | Daniel |
| **LLM** | `qwen2.5:3b` lee el enunciado y escribe el horario directamente. | Jalil |
| **Híbrido** | El LLM lee el enunciado y escribe el **modelo formal** (no el horario); nosotros lo validamos y lo resolvemos con el mismo CSP. Si el validador o el solver lo rechazan, le devolvemos solo el mensaje de error (hasta 3 veces). | Daniel |

**Ablación:** el híbrido sin el bucle de refinamiento (su primer intento). También medimos qué aporta cada pieza del solver (AC-3, MRV, forward checking) en nodos y tiempo.

**Cómo sabemos si un horario es correcto sin preguntarle a un LLM:** `code/verificador.py` revisa todas las reglas. Una instancia tiene muchos horarios válidos y cualquiera cuenta.

**Perilla de dificultad:** el número de cursos (4, 6, 9 y 12). Con él suben las franjas, los profesores, los grupos y los requisitos extra (`code/config.py`, `NIVELES`).

**Protocolo (igual que en la HW2):** `qwen2.5:3b` en Ollama local, temperatura 0.7, semillas 0, 1 y 2, 300 s como límite por llamada. Son 100 instancias (25 por nivel). La caché `.llm_cache/` se sube al repo.

## 2. Reglas del problema (el contrato)

El formato completo de una instancia está en `code/instancia.py` y hay dos ejemplos hechos a mano en `data/ejemplos/` (más uno sin solución). En resumen:

- `slots` (en orden cronológico, `"Día-Periodo"`), `rooms` (aula → capacidad), `courses` (profesor, estudiantes, grupos) y `constraints`.
- Reglas implícitas, que valen siempre: cada curso va en un slot y un aula, el aula alcanza para los estudiantes, dos cursos no comparten aula y slot, y un profesor o un grupo no tienen dos cursos en el mismo slot.
- Requisitos extra (`constraints`): `unavailable` (profesor no disponible en un slot), `before` (un curso antes que otro), `fixed_slot`, `not_same_day` y `room_required`.
- El horario que devuelve cualquier brazo tiene la forma `{"C1": {"slot": "Mon-1", "room": "R1"}, ...}`.

**No cambien estos formatos sin avisar en el grupo**, porque los tres brazos dependen de ellos.

## 3. Ramas y carpeta

- Carpeta de trabajo: `project/capstone_salazarD_ochoaA_chanoJ/` en la rama **`capstone-salazarD`** del fork de Daniel (`DanielSalazar0710/cmp-4004-fall26`).
- Andretty trabaja en la rama `capstone-ochoaA` y Jalil en `capstone-chanoJ`, las dos creadas desde `capstone-salazarD`, y cada uno abre un **PR hacia `capstone-salazarD`**.
- Entrega final: cada uno abre su PR limpio al repo del profe con la carpeta `project/<apellido>/` (`project/salazar`, `project/ochoa`, `project/chano`), como en la HW2.
- El `.gitignore` del profe ignora las carpetas que empiezan con punto: `.llm_cache/` se agrega con `git add -f`.

Para empezar:

```
git fetch origin
git checkout -b capstone-ochoaA origin/capstone-salazarD     # Jalil: capstone-chanoJ
python -m venv .venv && .venv\Scripts\activate
pip install numpy pandas matplotlib pytest requests
cd project/capstone_salazarD_ochoaA_chanoJ/code
python -m pytest tests -q                                    # deben pasar todas
python brazo_clasico.py ../data/ejemplos --variantes todas
```

## 4. Andretty: el dataset (issue en GitHub)

**Entrega interna propuesta: miércoles 2 de diciembre**, porque el resto del benchmark corre sobre estas instancias.

1. **`code/generador.py`** con `generar(nivel: int, semilla: int) -> dict`, que devuelve una instancia completa con el formato de `instancia.py`: `id` (`L2-007`), `level`, `seed`, `feasible: true`, `slots`, `rooms`, `courses`, `constraints`, `text` y `solution`.
   - **Solución plantada:** primero sorteen un horario que cumpla las reglas implícitas, y después saquen los requisitos extra de ese horario (por ejemplo, si C3 quedó antes que C5, pueden escribir `before C3 C5`). Así toda instancia tiene solución sin tener que buscarla, y `solution` es el ground truth.
   - Usen los tamaños de `config.NIVELES` (cursos, días, periodos, aulas, profesores, grupos y cuántos requisitos `extra`). Si un nivel sale trivial o imposible, propongan el ajuste en el grupo antes de cambiarlo.
   - Mezclen los cinco tipos de requisitos y varíen las capacidades y los estudiantes, para que la capacidad sí importe.
   - Usen `random.Random(semilla)`, nunca el `random` global: la misma semilla tiene que dar el mismo archivo.
2. **El enunciado (`text`) en inglés**, generado desde la instancia, con el mismo esquema que `data/ejemplos/E1-001.json`: slots, aulas, un renglón por curso, las reglas generales y los requisitos numerados. Para cada tipo de requisito usen **al menos dos redacciones distintas** (por ejemplo "T1 is not available at Mon-1" y "T1 cannot teach at Mon-1"). Todo dato del JSON tiene que estar en el texto y el texto no puede contener nada que no esté en el JSON.
3. **`data/instancias/L{n}/L{n}-{k:03d}.json`**: 25 por nivel, 100 en total. `python generador.py --todo` las regenera todas, idénticas.
4. **`code/verificar_dataset.py`**: para cada instancia, que pase `instancia.validar`, que `verificador.violaciones(inst, inst["solution"])` salga vacío, que el brazo clásico la resuelva, y que cada curso, profesor, aula, slot y requisito aparezca en el texto. Al final, una tabla de métricas por nivel (`instancia.metricas`).
5. **`data/README.md`** con cómo se generan las instancias, las semillas y la tabla de métricas por nivel, más **`data/VERIFICACION_MANUAL.md`** con 3 instancias (una de L1, una de L2 y una de L3) revisadas a mano contra su texto.
6. Pruebas en `code/tests/test_generador.py`: determinismo, que la solución plantada sea válida y que el texto cubra todos los datos.

**Criterio de aceptación:** `python generador.py --todo && python verificar_dataset.py` termina sin errores y `python brazo_clasico.py ../data/instancias` da 100/100 correctas.

## 5. Jalil: brazo LLM, figuras y slides (issue en GitHub)

**Entregas internas propuestas: el brazo LLM probado en los ejemplos para el miércoles 2 de diciembre, las corridas completas para el viernes 4 y las figuras y el borrador de slides para el domingo 6.**

1. **`code/respuesta_llm.py`** con al menos **tres redacciones del prompt** (v1, v2, v3) que le piden a `qwen2.5:3b` el horario en JSON con la forma `{"C1": {"slot": ..., "room": ...}}`. **Pruébenlas solo con `data/ejemplos/`** (las instancias del benchmark no se usan para elegir el prompt), elijan una y congélenla. Anoten en `results/prompts_llm.md` qué probaron, qué salió y por qué eligieron esa redacción (la consigna lo pide explícitamente).
2. **`code/brazo_llm.py`**: por cada instancia y semilla, llama al LLM con `llm_cliente.ClienteLLM` (que ya guarda la caché, los tokens y el tiempo), saca el JSON con `extraer_json.extraer_json` y lo verifica con `verificador.violaciones`. Escribe `results/llm.csv` con las mismas columnas que `brazo_hibrido.CAMPOS` (con `arm = "llm"` y `variant = "directo"`). El prompt **nunca** recibe `solution`. Que tenga una función `main(argv)` que acepte `[carpeta, "--csv", ruta]`, igual que `brazo_hibrido.py`, porque `correr_todo.py` la llama así.
3. **Taxonomía del brazo LLM** (`results/taxonomia_llm.md`), con el mismo formato de la HW2: por cada categoría, el conteo, si se detecta sin ground truth y al menos dos ejemplos textuales de la salida del modelo anotados. Categorías iniciales: sin JSON o JSON roto, curso faltante o inventado, slot o aula inexistente, choque (aula, profesor o grupo), capacidad, requisito extra violado y timeout. La regla `regla` de `verificador.py` ya da casi todas.
4. **`code/figuras.py`** que lea `results/*.csv` y genere en `fig/` al menos 5 figuras con barras de error:
   1. `escalamiento.png`: % de correctas por nivel, una línea por brazo (la figura obligatoria de la presentación);
   2. `latencia.png`: mediana y p95 por nivel y brazo;
   3. `costo.png`: tokens por instancia (LLM e híbrido) y nodos del solver (clásico);
   4. `ablacion.png`: híbrido con y sin refinamiento por nivel, y nodos del clásico por variante (ac3+mrv+fc, mrv+fc, fc, plain);
   5. `taxonomia.png`: barras apiladas de fallos por categoría y brazo;
   6. (opcional) `reproducibilidad.png`: cuántos horarios distintos da cada brazo entre semillas.
   Barras de error: media ± desviación estándar entre las 3 semillas para los brazos con LLM, e intervalo de Wilson al 95 % sobre las instancias para el clásico, que es determinista. Mientras no existan los CSV reales, prueben con datos falsos marcados como tales (como `datos_falsos.py` en la HW2) y nunca los suban como resultados.
5. **Borrador de `slides.md`** (Marp, 8 minutos) con las secciones de la sesión 14B: la tarea (1 min), el clásico y su garantía (2), el LLM (1), el híbrido y dónde está la división (1), los resultados con el escalamiento obligatorio (2) y dónde pudimos ser injustos (1).

**Criterio de aceptación:** `python brazo_llm.py ../data/instancias --csv ../results/llm.csv` corre de punta a punta (con la caché ya llena, en minutos), `python figuras.py` produce las figuras sin errores y la taxonomía cubre todos los fallos del brazo LLM.

## 6. Daniel: base, brazos clásico e híbrido, reporte

- Base del proyecto: formato de instancia, verificador, solver CSP, cliente LLM con caché y pruebas (**hecho**).
- Brazo clásico con la garantía escrita y la ablación de AC-3, MRV y forward checking (**hecho en los ejemplos**).
- Brazo híbrido con refinamiento y ablación sin refinamiento (**hecho, probándose con el modelo**).
- `correr_todo.py`, que corre todo y deja `results/*.csv`; la taxonomía del clásico y del híbrido; el Duel Scorecard; `REPORT.md`, `README.md` (reproducir desde un clon limpio), `AI_LOG.md` e integración de las partes.

## 7. Reglas para todos

- **AI_LOG honesto:** cada uno escribe su sección en `AI_LOG.md` con qué herramienta usó, para qué y qué revisó y puede explicar. Usar IA está permitido; lo que no se permite es no declararlo (`resources/ai-policy.md`).
- No usen ni copien archivos `solution.*` del repo del profe.
- El prompt del LLM nunca ve la respuesta correcta, y el bucle de refinamiento solo ve el mensaje del validador o del solver.
- Si algo no cuadra con la consigna, pregunten en el grupo antes de decidirlo.
