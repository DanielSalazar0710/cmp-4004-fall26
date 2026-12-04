# HW3 · Optimization: indicaciones del equipo

**Equipo:** Daniel Salazar, Andretty Ochoa, Jalil Chano · **Consigna:** [`homework/hw3/hw-3-optimization.md`](../../hw-3-optimization.md) del repo del profe (manda sobre todo lo de aquí). **Rúbrica:** [`resources/duel-scorecard.md`](../../../../resources/duel-scorecard.md).

## 1. Qué vamos a hacer

Comparamos metaheurísticas **de forma justa** sobre dos clases de problemas y agregamos un brazo con LLM. El profe deja claro que "la comparación justa es donde están las notas": no gana quien tenga el mejor número, gana el experimento más limpio.

| Pieza | Qué es | Quién |
|---|---|---|
| **GA** (desde cero) | Algoritmo genético: real para continuo, permutación para TSP | Andretty |
| **SA** (desde cero) | Simulated annealing: gaussiano para continuo, 2-opt para TSP | Andretty |
| **PSO, ABC** | Enjambre de partículas y colonia de abejas, para continuo (adaptados de la semana 11) | Jalil |
| **ACO** | Colonia de hormigas, para TSP (adaptado de la semana 11) | Jalil |
| **Baselines** | Búsqueda aleatoria (todos los problemas); vecino más cercano + 2-opt (TSP); hill climbing con reinicios (continuo) | Daniel |
| **Estudio de hiperparámetros** | Grilla 4×4 sobre el GA, 5 semillas, tabla + heatmap | Andretty |
| **Figuras** | Convergencia con bandas, escalado, costo del LLM | Jalil |
| **Brazo LLM** | Opción A: el LLM propone *código* de una heurística para TSP y nuestro evaluador la puntúa | Daniel |
| **Base, runner, reporte** | Arnés común, corrida completa, Duel Scorecard, REPORT.md, notebook | Daniel |

Con esto tenemos **5 metaheurísticas** (la consigna pide al menos 3) y dos escritas desde cero (pide al menos 1). Tener ACO y ABC nos permite escribir el párrafo final sobre si "las hormigas le ganaron a las abejas por ser hormigas o por cómo guardan memoria".

## 2. Protocolo (no negociable, viene de la consigna)

| Problema | Tamaños | Dominio | Presupuesto (evaluaciones) |
|---|---|---|---|
| Rastrigin | dim 2, 10, 30 | `[-5.12, 5.12]^d` | 20 000 / 100 000 / 300 000 |
| Rosenbrock | dim 2, 10, 30 | `[-5.12, 5.12]^d` (igual que la semana 11) | 20 000 / 100 000 / 300 000 |
| TSP euclidiano (100×100) | 20, 30, 50 ciudades | permutaciones | 20 000 / 30 000 / 50 000 |

**Por qué esos presupuestos:** en continuo usamos la regla de las competencias CEC de optimización, **10 000 × dimensión** evaluaciones, que es el estándar de la literatura y escala con la dificultad. En TSP usamos la misma idea, **1 000 × número de ciudades**. Así el tope no lo elegimos a favor de ningún algoritmo, y lo podemos defender en el reporte.

- **Mismo número de evaluaciones** para todos: ni iteraciones, ni generaciones, ni tiempo. Se cuenta con el `Budget` de la semana 11 (`studios/week-11/swarm.py`), copiado tal cual en `code/budget.py`.
- **10 semillas** por configuración (`0..9`). Reportamos mediana con IQR (y media ± desviación en la tabla).
- **Instancias TSP fijas** con semilla, generadas por `code/problemas.py`. Todos usamos las mismas.
- **Hiperparámetros por defecto fijados antes de correr** y escritos en el diccionario `DEFAULTS` de cada archivo. No se ajustan mirando los resultados de la corrida principal: eso lo exige la sección "dónde pudimos ser injustos" del reporte. El único algoritmo que se ajusta es el GA, y solo en el estudio de hiperparámetros, que va aparte.
- **LLM:** Ollama local con `qwen2.5:3b`, temperatura 0.7, caché en `.llm_cache/` (se sube al repo).
- **Librerías:** numpy, matplotlib, pytest y requests. **Sin pandas** (está bloqueado en la laptop de Daniel): los CSV se leen y escriben con el módulo `csv`.

## 3. El contrato (lo que todos usamos)

Daniel sube la base con estos archivos. Mientras tanto, pueden programar contra esta descripción, que no va a cambiar sin avisar en el grupo.

**`code/budget.py`**: `Budget(f, max_evals)` y `BudgetExhausted`, copia literal de la semana 11. `budget(x)` devuelve `f(x)` y lanza `BudgetExhausted` cuando se acaba; `budget.trace` guarda el mejor valor hasta cada evaluación.

**`code/problemas.py`**: cada problema es un objeto `Problema` con:

```python
p.nombre      # "rastrigin" | "rosenbrock" | "tsp"
p.tipo        # "continuo" | "tsp"
p.tamano      # dimensión (2, 10, 30) o número de ciudades (20, 30, 50)
p.presupuesto # evaluaciones permitidas (tabla de arriba)
p.f           # función objetivo: f(x) -> float (menor es mejor)
p.bounds      # (lo, hi), solo continuo
p.dist        # matriz numpy n×n de distancias, solo TSP
```

y `todos_los_problemas()` devuelve los 9.

**Firma de todo algoritmo (incluidas las baselines):**

```python
DEFAULTS = {"pop": 50, "pmut": 0.05}   # ejemplo, en la cabecera de cada archivo

def ga(budget, problema, rng, **params):
    """Devuelve la mejor solución encontrada.
    Continuo: np.ndarray de largo problema.tamano dentro de bounds.
    TSP: lista con una permutación de range(problema.tamano)."""
```

Reglas:

1. **Toda solución candidata se evalúa con `budget(x)`**, nunca con `problema.f(x)` directo. Si su algoritmo usa evaluación por delta (por ejemplo en 2-opt), igual cada candidata puntuada cuenta como 1 evaluación: llamen `budget(tour)`.
2. Atrapen `BudgetExhausted` y devuelvan la mejor solución. El algoritmo debe poder gastar **exactamente** el presupuesto.
3. La única fuente de azar es `rng` (un `np.random.default_rng(semilla)` que pasa el runner). Nada de `random` ni `np.random.seed`.
4. Nada de límites de tiempo ni de "si ya llegué a 0 me detengo antes": que corra hasta agotar el presupuesto.
5. Cada archivo termina con un registro, por ejemplo `ALGORITMOS = {"ga": ga}`, para que el runner los encuentre.
6. Si un algoritmo no aplica a un tipo de problema (PSO en TSP, por ejemplo), lanza `NotImplementedError` y el runner lo salta.

**Formato de resultados (lo escribe el runner de Daniel, todo crudo):**

- `results/finales.csv`: `algoritmo, problema, tamano, semilla, presupuesto, evals_usadas, mejor_valor, tiempo_s, params`
- `results/trazas.csv`: `algoritmo, problema, tamano, semilla, eval, mejor_hasta_ahora`, con 100 puntos por corrida (cada 1 % del presupuesto)
- `results/hiper_ga.csv` (Andretty): `problema, tamano, pop, pmut, semilla, mejor_valor`
- `results/llm_*.csv` (Daniel): candidatos, tokens, tiempo y fallos del brazo LLM

## 4. Ramas y entrega

- Carpeta de trabajo: `homework/hw3/hw3_salazarD_ochoaA_chanoJ/` en la rama **`hw3-salazarD`** del fork de Daniel (`DanielSalazar0710/cmp-4004-fall26`).
- Andretty trabaja en `hw3-ochoaA` y Jalil en `hw3-chanoJ`, las dos creadas desde `hw3-salazarD`, y cada uno abre un **PR hacia `hw3-salazarD`**.
- Entrega final, como en la HW2: cada uno abre su propio PR al repo del profe con **solo** su carpeta `homework/hw3/<apellido>/` (`salazar`, `ochoa`, `chano`), con esta estructura:

```
homework/hw3/<apellido>
├── REPORT.md         ≤ 2 500 palabras
├── code/
├── results/*.csv     todas las semillas, todas las configuraciones, crudo
├── fig/*.png         ≥ 4 figuras
├── .llm_cache/
└── AI_LOG.md
```

- El `.gitignore` del profe ignora carpetas que empiezan con punto: `.llm_cache/` se agrega con `git add -f`.

Para empezar:

```
git fetch origin
git checkout -b hw3-ochoaA origin/hw3-salazarD      # Jalil: hw3-chanoJ
python -m venv .venv && .venv\Scripts\activate
pip install numpy matplotlib pytest requests
```

## 5. Andretty: GA, SA y estudio de hiperparámetros

**Archivos:** `code/alg_ga.py`, `code/alg_sa.py`, `code/estudio_hiper.py`, `code/tests/test_ga_sa.py`.

1. **GA desde cero** (no copien `studios/week-10/localsearch.py`; pueden leerlo para entender, pero el código es de ustedes).
   - Continuo: codificación real, selección por torneo, cruce aritmético o BLX-α, mutación gaussiana, elitismo de 1. Recorten al dominio.
   - TSP: permutación, cruce OX (order crossover), mutación por inversión de un segmento, elitismo de 1.
   - `DEFAULTS` sugeridos: `pop=50`, `pmut=0.05` (por gen en continuo, por individuo en TSP), `torneo=3`, `pcruce=0.9`.
2. **SA desde cero.**
   - Continuo: vecino gaussiano con paso proporcional al dominio, enfriamiento exponencial.
   - TSP: vecino 2-opt aleatorio (revertir un segmento), mismo enfriamiento.
   - Calibren la temperatura inicial **con evaluaciones que cuenten** al presupuesto (por ejemplo, 20 vecinos al inicio) y que el enfriamiento dependa de `budget.max_evals`, para que SA use todo el presupuesto en cualquier tamaño.
3. **Estudio de hiperparámetros del GA** (`estudio_hiper.py`):
   - Grilla `pop ∈ {20, 50, 100, 200}` × `pmut ∈ {0.01, 0.05, 0.1, 0.2}`, **5 semillas**, sobre **Rastrigin dim 10** y **TSP 30**.
   - Salida: `results/hiper_ga.csv`, `fig/hiper_ga_rastrigin10.png` y `fig/hiper_ga_tsp30.png` (heatmap de la mediana) y una tabla en markdown.
   - Un párrafo corto: qué parámetro importó, cuál no, y cómo lo saben (comparen la variación entre filas con la variación entre semillas).
4. **Pruebas:** para cada problema de tamaño pequeño, el algoritmo gasta exactamente el presupuesto, devuelve una solución válida (dentro del dominio o permutación completa) y con la misma semilla da el mismo resultado.

**Criterios de aceptación:** `python -m pytest code/tests -q` pasa; el runner de Daniel corre sus dos algoritmos en los 9 problemas sin errores; ningún número sale de una corrida que no esté en el CSV.

## 6. Jalil: PSO, ABC, ACO y figuras

**Archivos:** `code/alg_pso.py`, `code/alg_abc.py`, `code/alg_aco.py`, `code/figuras.py`, `code/tests/test_enjambre.py`.

1. **Adaptar** `pso`, `abc_optimize` y `aco` de `studios/week-11/swarm.py` a la firma común (`budget, problema, rng, **params`). Mantengan los valores por defecto del studio y anoten en el docstring qué cambiaron.
   - PSO y ABC: solo continuo (en TSP, `NotImplementedError`). Dejen `clamp=True` en PSO: el studio demuestra que sin eso empeora.
   - ACO: solo TSP. Debe usar `problema.dist` en lugar de la instancia global del studio. **Cada tour de cada hormiga es 1 evaluación.** Si agregan búsqueda local, cada tour que se puntúe también cuenta.
2. **`figuras.py`** (lee los CSV con el módulo `csv`, dibuja con matplotlib, guarda en `fig/`):
   - `convergencia_<problema>_<tamano>.png`: mediana y banda IQR de las 10 semillas por algoritmo, **eje x = evaluaciones**, eje y en escala log para los continuos. Una figura por problema y tamaño (9).
   - `escalado.png`: mediana del mejor valor final vs. tamaño, una línea por algoritmo (es el eje 6 del scorecard).
   - `caja_finales.png`: boxplot del valor final por algoritmo en Rastrigin 30, Rosenbrock 30 y TSP 50.
   - `llm_costo.png`: tokens y tiempo del brazo LLM por ronda (con el CSV que deja Daniel).
   - Mismo color por algoritmo en todas las figuras, y las baselines con línea punteada.
3. **Mientras la corrida real no exista**, prueben `figuras.py` con un CSV de prueba pequeño que ustedes mismos generen con el runner o a mano. No lo suban a `results/`; déjenlo en `code/tests/datos_prueba/`.

**Criterios de aceptación:** pasan las pruebas; `python figuras.py` regenera todas las figuras desde `results/` sin tocar nada a mano; las bandas de error se ven en todas las curvas.

## 7. Daniel (con Claude): base, baselines, brazo LLM, integración y reporte

1. Base: `budget.py`, `problemas.py`, `correr_todo.py` (runner con 10 semillas, escribe `finales.csv` y `trazas.csv`), `tests/test_contrato.py` que revisa cualquier algoritmo registrado contra las reglas de la sección 3.
2. Baselines: búsqueda aleatoria, vecino más cercano + 2-opt (TSP), hill climbing con reinicios (continuo), todas con la misma firma y el mismo presupuesto.
3. **Brazo LLM, opción A (estilo FunSearch):** el modelo escribe una función de prioridad para construir tours de TSP; la ejecutamos en un proceso aparte con tiempo límite sobre instancias de entrenamiento; las mejores entran al prompt de la siguiente ronda. Se compara contra un GA que ajusta los parámetros numéricos de una heurística paramétrica. **Definición de "presupuesto igual":** mismo número de heurísticas candidatas evaluadas (cada una sobre las mismas instancias), reportando aparte llamadas, tokens y tiempo. La defensa de esa definición va en el reporte. Reportamos la tasa de compilación y de caídas, sin descartar fallos.
4. Integración de los PR, corrida completa, Duel Scorecard, REPORT.md (No Free Lunch, "dónde pudimos ser injustos", párrafo de las metáforas), AI_LOG y el notebook para la clase.

## 8. Fechas internas (tentativas)

| Qué | Quién | Cuándo |
|---|---|---|
| Base y contrato en la rama | Daniel | domingo 6 de diciembre |
| GA, SA y estudio de hiperparámetros (PR) | Andretty | miércoles 9 de diciembre |
| PSO, ABC, ACO y figuras (PR) | Jalil | miércoles 9 de diciembre |
| Brazo LLM, corrida completa y reporte | Daniel | después de integrar |

Las ajustamos cuando confirmemos la fecha de entrega con el profe. Si alguien no alcanza su parte, avise en el grupo con tiempo y la terminamos entre todos al final.

## 9. AI_LOG

Cada uno llena su sección de `AI_LOG.md` con qué le pidió a la IA, qué aceptó, qué corrigió y qué puede explicar sin ayuda. **Nadie marca que revisó algo que no revisó.**
