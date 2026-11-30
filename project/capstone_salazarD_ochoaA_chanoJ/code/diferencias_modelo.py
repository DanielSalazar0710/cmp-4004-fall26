"""Compara el modelo que escribió el LLM con el modelo formal real (para la taxonomía).

Solo se usa DESPUÉS de correr, para explicar por qué un horario del híbrido salió
mal. Nunca entra al bucle de refinamiento: ahí el LLM solo ve errores del validador
o del solver.

Tipos de diferencia:
    requisito_omitido      un requisito real que no aparece en el modelo del LLM
    requisito_inventado    un requisito del LLM que no existe en el problema
    dato_numerico          capacidad o número de estudiantes cambiado
    dato_relacional        profesor o grupos de un curso cambiados
    slots_distintos / aulas_distintas / cursos_distintos
"""
from __future__ import annotations

import json


def _clave(r: dict) -> str:
    if r.get("type") == "not_same_day" and "a" in r and "b" in r:   # simétrica: el orden no importa
        r = dict(r, a=min(r["a"], r["b"]), b=max(r["a"], r["b"]))
    return json.dumps(r, sort_keys=True)


def diferencias(real: dict, llm: dict) -> list[dict]:
    d = []
    if list(real["slots"]) != list(llm.get("slots", [])):
        d.append({"tipo": "slots_distintos", "detalle": f"{llm.get('slots')}"})
    for r, cap in real["rooms"].items():
        otra = llm.get("rooms", {}).get(r)
        if otra is None:
            d.append({"tipo": "aulas_distintas", "detalle": f"falta {r}"})
        elif otra != cap:
            d.append({"tipo": "dato_numerico", "detalle": f"capacidad de {r}: {cap} -> {otra}"})
    for c, info in real["courses"].items():
        o = llm.get("courses", {}).get(c)
        if o is None:
            d.append({"tipo": "cursos_distintos", "detalle": f"falta {c}"})
            continue
        if o.get("students") != info["students"]:
            d.append({"tipo": "dato_numerico", "detalle": f"estudiantes de {c}: {info['students']} -> {o.get('students')}"})
        if o.get("teacher") != info["teacher"]:
            d.append({"tipo": "dato_relacional", "detalle": f"profesor de {c}: {info['teacher']} -> {o.get('teacher')}"})
        if sorted(o.get("groups", [])) != sorted(info["groups"]):
            d.append({"tipo": "dato_relacional", "detalle": f"grupos de {c}: {info['groups']} -> {o.get('groups')}"})
    for c in llm.get("courses", {}):
        if c not in real["courses"]:
            d.append({"tipo": "cursos_distintos", "detalle": f"curso inventado {c}"})
    reales = {_clave(r) for r in real.get("constraints", [])}
    suyas = {_clave(r) for r in llm.get("constraints", []) if isinstance(r, dict)}
    for k in sorted(reales - suyas):
        d.append({"tipo": "requisito_omitido", "detalle": k})
    for k in sorted(suyas - reales):
        d.append({"tipo": "requisito_inventado", "detalle": k})
    return d
