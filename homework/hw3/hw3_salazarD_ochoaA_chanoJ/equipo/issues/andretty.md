@oandretty010, esta es tu parte de la HW3 (Optimization). Te tocan los **dos algoritmos escritos desde cero** (la consigna exige al menos uno) y el **estudio de hiperparámetros**. Entrega interna tentativa: **miércoles 9 de diciembre**. El detalle completo (contrato común, firma de los algoritmos, formato de CSV y criterios) está en la sección 5 de [INDICACIONES.md](https://github.com/DanielSalazar0710/cmp-4004-fall26/blob/hw3-salazarD/homework/hw3/hw3_salazarD_ochoaA_chanoJ/equipo/INDICACIONES.md).

Trabajas en la rama `hw3-ochoaA`, creada desde `hw3-salazarD`, y abres un PR hacia `hw3-salazarD`. Mientras subo la base puedes programar contra la sección 3 (el contrato).

- [ ] `code/alg_ga.py`: GA desde cero, real para continuo (torneo, BLX-α o aritmético, mutación gaussiana, elitismo) y permutación para TSP (OX + inversión)
- [ ] `code/alg_sa.py`: SA desde cero, gaussiano para continuo y 2-opt para TSP, con enfriamiento que dependa del presupuesto
- [ ] `DEFAULTS` fijados antes de correr y toda evaluación pasando por `budget(x)`
- [ ] `code/estudio_hiper.py`: grilla pop {20, 50, 100, 200} × pmut {0.01, 0.05, 0.1, 0.2}, 5 semillas, en Rastrigin dim 10 y TSP 30
- [ ] `results/hiper_ga.csv` + heatmaps `fig/hiper_ga_rastrigin10.png` y `fig/hiper_ga_tsp30.png` + tabla en markdown
- [ ] Párrafo: qué parámetro importó y cuál no (comparado contra la variación entre semillas)
- [ ] `code/tests/test_ga_sa.py`: gasta exactamente el presupuesto, solución válida, misma semilla = mismo resultado
- [ ] Tu sección en `AI_LOG.md`
- [ ] PR hacia `hw3-salazarD`
