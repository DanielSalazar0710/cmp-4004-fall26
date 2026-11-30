"""Solver CSP binario del grupo: AC-3 + backtracking con MRV y forward checking.

Es la técnica de la semana 6 (studios/week-06/csp.py), reescrita para restricciones
binarias arbitrarias (predicados) porque en horarios el valor de una variable es un
par (slot, aula). En el HW2 nuestro `csp_motor.py` solo aceptaba valores simples.

Garantía (eje 2 del scorecard), escrita como condicional:
    Sobre dominios finitos, el backtracking es SÓLIDO (toda asignación que devuelve
    cumple todas las restricciones del modelo) y COMPLETO (si existe una solución la
    encuentra; si dice "sin_solucion", no existe ninguna), SIEMPRE QUE no se alcance
    el límite de nodos o de tiempo. AC-3 no cambia el conjunto de soluciones: solo
    borra valores sin soporte. Nada de esto dice que el MODELO sea el problema
    correcto: si el modelo omite una restricción, la solución es "correcta" para el
    modelo y puede ser incorrecta para el problema real.

Componentes que se pueden apagar (los usamos para medir qué aporta cada uno):
    ac3=True/False    propagación AC-3 antes de buscar
    mrv=True/False    elegir la variable con menos valores (si no, orden fijo)
    fc=True/False     forward checking después de cada asignación
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Hashable

Pred = Callable[[Hashable, Hashable], bool]


@dataclass
class ResultadoCSP:
    estado: str                 # "solucion" | "sin_solucion" | "timeout"
    solucion: dict | None
    nodos: int                  # asignaciones intentadas en la búsqueda
    revisiones: int             # revisiones de arco de AC-3
    chequeos: int               # evaluaciones de predicados
    tiempo_s: float
    podado_ac3: int = 0         # valores que AC-3 eliminó antes de buscar
    info: dict = field(default_factory=dict)


class CSP:
    def __init__(self):
        self.dominios: dict[str, list] = {}
        self.restr: dict[tuple[str, str], list[Pred]] = {}   # (x, y) -> preds f(vx, vy)
        self.vecinos: dict[str, set] = {}

    def variable(self, nombre: str, dominio):
        self.dominios[nombre] = list(dominio)
        self.vecinos.setdefault(nombre, set())

    def binaria(self, x: str, y: str, f: Pred):
        """Agrega la restricción f(valor_x, valor_y) en las dos direcciones."""
        self.restr.setdefault((x, y), []).append(f)
        self.restr.setdefault((y, x), []).append(lambda vy, vx, f=f: f(vx, vy))
        self.vecinos[x].add(y)
        self.vecinos[y].add(x)

    # ------------------------------------------------------------------
    def resolver(self, ac3=True, mrv=True, fc=True, limite_nodos=500_000,
                 limite_segundos=30.0) -> ResultadoCSP:
        t0 = time.perf_counter()
        dom = {v: list(d) for v, d in self.dominios.items()}
        cont = {"nodos": 0, "rev": 0, "chk": 0}

        def ok(x, vx, y, vy):
            for f in self.restr.get((x, y), ()):
                cont["chk"] += 1
                if not f(vx, vy):
                    return False
            return True

        # --- AC-3 -------------------------------------------------------
        podado = 0
        if ac3:
            cola = deque(self.restr.keys())
            while cola:
                x, y = cola.popleft()
                cont["rev"] += 1
                antes = len(dom[x])
                dom[x] = [vx for vx in dom[x] if any(ok(x, vx, y, vy) for vy in dom[y])]
                if len(dom[x]) < antes:
                    podado += antes - len(dom[x])
                    if not dom[x]:
                        return ResultadoCSP("sin_solucion", None, 0, cont["rev"], cont["chk"],
                                            time.perf_counter() - t0, podado, {"vacio": x})
                    for z in self.vecinos[x]:
                        if z != y:
                            cola.append((z, x))
        if any(not d for d in dom.values()):
            return ResultadoCSP("sin_solucion", None, 0, cont["rev"], cont["chk"],
                                time.perf_counter() - t0, podado)

        orden = list(self.dominios)
        asig: dict = {}

        class _Corte(Exception):
            pass

        def elegir():
            libres = [v for v in orden if v not in asig]
            if not mrv:
                return libres[0]
            return min(libres, key=lambda v: (len(dom[v]), -len(self.vecinos[v])))

        def buscar() -> bool:
            if len(asig) == len(orden):
                return True
            var = elegir()
            for val in list(dom[var]):
                cont["nodos"] += 1
                if cont["nodos"] > limite_nodos or time.perf_counter() - t0 > limite_segundos:
                    raise _Corte
                if not all(ok(var, val, o, asig[o]) for o in self.vecinos[var] if o in asig):
                    continue
                asig[var] = val
                quitados = []
                vacio = False
                if fc:
                    for o in self.vecinos[var]:
                        if o in asig:
                            continue
                        for x in list(dom[o]):
                            if not ok(var, val, o, x):
                                dom[o].remove(x)
                                quitados.append((o, x))
                        if not dom[o]:
                            vacio = True
                            break
                if not vacio and buscar():
                    return True
                for o, x in quitados:
                    dom[o].append(x)
                del asig[var]
            return False

        try:
            hay = buscar()
            estado = "solucion" if hay else "sin_solucion"
        except _Corte:
            estado = "timeout"
        return ResultadoCSP(estado, dict(asig) if estado == "solucion" else None, cont["nodos"],
                            cont["rev"], cont["chk"], time.perf_counter() - t0, podado)
