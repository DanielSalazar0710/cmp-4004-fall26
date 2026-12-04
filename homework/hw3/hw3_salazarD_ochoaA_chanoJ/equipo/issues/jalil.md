@jalile2005, esta es tu parte de la HW3 (Optimization). Te tocan los **algoritmos de enjambre** (PSO, ABC y ACO) y **todas las figuras**. Entrega interna tentativa: **miércoles 9 de diciembre**. El detalle completo (contrato común, firma de los algoritmos, formato de CSV y criterios) está en la sección 6 de [INDICACIONES.md](https://github.com/DanielSalazar0710/cmp-4004-fall26/blob/hw3-salazarD/homework/hw3/hw3_salazarD_ochoaA_chanoJ/equipo/INDICACIONES.md).

Trabajas en la rama `hw3-chanoJ`, creada desde `hw3-salazarD`, y abres un PR hacia `hw3-salazarD`. Mientras subo la base puedes programar contra la sección 3 (el contrato).

- [ ] `code/alg_pso.py` y `code/alg_abc.py`: adaptados de `studios/week-11/swarm.py` a la firma común, solo continuo, PSO con `clamp=True`
- [ ] `code/alg_aco.py`: adaptado para usar `problema.dist`, solo TSP, cada tour = 1 evaluación
- [ ] Docstring de cada uno con lo que cambiaron respecto al studio
- [ ] `code/figuras.py` (solo `csv` + numpy + matplotlib, sin pandas): 9 curvas de convergencia con banda IQR y eje x = evaluaciones
- [ ] `fig/escalado.png`, `fig/caja_finales.png` y `fig/llm_costo.png`
- [ ] Colores fijos por algoritmo y baselines punteadas; todo se regenera con `python figuras.py`
- [ ] `code/tests/test_enjambre.py` (datos de prueba en `code/tests/datos_prueba/`, no en `results/`)
- [ ] Tu sección en `AI_LOG.md`
- [ ] PR hacia `hw3-salazarD`
