"""Brazo clásico: instancia (modelo formal) -> CSP -> AC-3 + backtracking -> horario.

Variables: un curso = una variable. Valor: un par (slot, aula).
Unarias (filtran el dominio al construir): capacidad, unavailable, fixed_slot,
room_required. Binarias (una por par de cursos que se relacionan): no compartir
(slot, aula), mismo profesor o grupo -> slot distinto, before, not_same_day.

El mismo `compilar` lo usa el híbrido con el modelo que escribe el LLM; por eso
vive aquí y no dentro del runner.

Uso:
    python brazo_clasico.py ../data/ejemplos          # resuelve y verifica cada instancia
    python brazo_clasico.py ../data/instancias --csv ../results/clasico.csv
"""
from __future__ import annotations

import argparse
import csv
import sys
from itertools import combinations
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import config  # noqa: E402
from csp import CSP, ResultadoCSP  # noqa: E402
from instancia import cargar_carpeta, dia, metricas, validar  # noqa: E402
from verificador import violaciones  # noqa: E402


def compilar(inst: dict) -> CSP:
    """Traduce una instancia YA validada a un CSP binario."""
    slots, rooms, courses = inst["slots"], inst["rooms"], inst["courses"]
    pos = {s: i for i, s in enumerate(slots)}
    cons = inst.get("constraints", [])
    csp = CSP()

    for c, info in courses.items():
        dom = [(s, r) for s in slots for r in rooms if rooms[r] >= info["students"]]
        for k in cons:
            t = k["type"]
            if t == "unavailable" and info["teacher"] == k["teacher"]:
                dom = [(s, r) for s, r in dom if s != k["slot"]]
            elif t == "fixed_slot" and k["course"] == c:
                dom = [(s, r) for s, r in dom if s == k["slot"]]
            elif t == "room_required" and k["course"] == c:
                dom = [(s, r) for s, r in dom if r == k["room"]]
        csp.variable(c, dom)

    for a, b in combinations(courses, 2):
        mismo_prof = courses[a]["teacher"] == courses[b]["teacher"]
        grupo = bool(set(courses[a]["groups"]) & set(courses[b]["groups"]))
        if mismo_prof or grupo:
            csp.binaria(a, b, lambda x, y: x[0] != y[0])          # slots distintos
        else:
            csp.binaria(a, b, lambda x, y: x != y)                # no misma (slot, aula)

    for k in cons:
        t = k["type"]
        if t == "before":
            csp.binaria(k["a"], k["b"], lambda x, y: pos[x[0]] < pos[y[0]])
        elif t == "not_same_day":
            csp.binaria(k["a"], k["b"], lambda x, y: dia(x[0]) != dia(y[0]))
    return csp


def a_horario(sol: dict) -> dict:
    return {c: {"slot": s, "room": r} for c, (s, r) in sol.items()}


def resolver_instancia(inst: dict, **opciones) -> tuple[ResultadoCSP, dict | None]:
    validar(inst)
    res = compilar(inst).resolver(limite_nodos=opciones.pop("limite_nodos", config.LIMITE_NODOS),
                                  limite_segundos=opciones.pop("limite_segundos", config.LIMITE_SEGUNDOS_SOLVER),
                                  **opciones)
    return res, (a_horario(res.solucion) if res.solucion else None)


CAMPOS = ["instance_id", "level", "n_cursos", "n_restricciones", "arm", "variant", "seed",
          "status", "failure", "n_violations", "solver_time_s", "nodes", "arc_revisions",
          "checks", "pruned_ac3"]


def fila(inst, res, horario, variante="ac3+mrv+fc"):
    v = violaciones(inst, horario) if horario is not None else []
    if res.estado == "solucion":
        status = "correct" if not v else "incorrect"
        failure = "" if not v else "solucion_invalida"
    else:
        status, failure = "no_answer", res.estado
    m = metricas(inst)
    return {"instance_id": inst.get("id", "?"), "level": inst.get("level", ""),
            "n_cursos": m["n_cursos"], "n_restricciones": m["n_restricciones"],
            "arm": "classical", "variant": variante, "seed": 0, "status": status, "failure": failure,
            "n_violations": len(v), "solver_time_s": round(res.tiempo_s, 6), "nodes": res.nodos,
            "arc_revisions": res.revisiones, "checks": res.chequeos, "pruned_ac3": res.podado_ac3}


VARIANTES = {
    "ac3+mrv+fc": dict(ac3=True, mrv=True, fc=True),
    "mrv+fc": dict(ac3=False, mrv=True, fc=True),
    "fc": dict(ac3=False, mrv=False, fc=True),
    "plain": dict(ac3=False, mrv=False, fc=False),
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("carpeta", help="carpeta con instancias *.json")
    ap.add_argument("--csv", help="escribe una fila por instancia y variante")
    ap.add_argument("--variantes", default="ac3+mrv+fc", help="lista separada por comas, o 'todas'")
    a = ap.parse_args(argv)
    nombres = list(VARIANTES) if a.variantes == "todas" else a.variantes.split(",")
    filas = []
    for inst in cargar_carpeta(a.carpeta):
        for nom in nombres:
            res, hor = resolver_instancia(inst, **VARIANTES[nom])
            f = fila(inst, res, hor, nom)
            filas.append(f)
            print(f"{f['instance_id']:>8}  L{f['level']}  {nom:<11} {f['status']:<9} "
                  f"nodos={f['nodes']:<7} t={f['solver_time_s']:.4f}s")
    if a.csv:
        Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=CAMPOS)
            w.writeheader()
            w.writerows(filas)
        print(f"-> {a.csv} ({len(filas)} filas)")
    return filas


if __name__ == "__main__":
    main()
