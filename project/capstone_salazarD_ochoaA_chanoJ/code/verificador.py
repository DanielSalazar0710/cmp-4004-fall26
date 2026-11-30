"""Verificador de horarios: decide si una respuesta es correcta SIN preguntarle a un LLM.

Es la propiedad 1 de la consigna ("a checkable notion of correctness"). Un horario
es correcto si y solo si `violaciones(instancia, horario)` devuelve una lista vacía.
No comparamos contra `solution`: una instancia suele tener muchos horarios válidos
y cualquiera de ellos cuenta como correcto.

Formato del horario (lo devuelven los tres brazos):
    {"C1": {"slot": "Mon-1", "room": "R1"}, "C2": {"slot": "Tue-2", "room": "R2"}, ...}

Cada violación es un dict {"regla": ..., "detalle": ...}. Las reglas son:
    formato, falta_curso, curso_inventado, slot_desconocido, aula_desconocida,
    capacidad, choque_aula, choque_profesor, choque_grupo,
    unavailable, before, fixed_slot, not_same_day, room_required
Las agrupamos así en la taxonomía de fallos de los brazos.
"""
from __future__ import annotations

from itertools import combinations

from instancia import dia


def violaciones(inst: dict, horario) -> list[dict]:
    v: list[dict] = []

    def mal(regla, detalle):
        v.append({"regla": regla, "detalle": detalle})

    if not isinstance(horario, dict):
        mal("formato", "the timetable is not a JSON object")
        return v
    slots, rooms, courses = inst["slots"], inst["rooms"], inst["courses"]
    pos = {s: i for i, s in enumerate(slots)}

    asig = {}
    for c, celda in horario.items():
        if c not in courses:
            mal("curso_inventado", f"{c} is not a course of this instance")
            continue
        if not isinstance(celda, dict) or "slot" not in celda or "room" not in celda:
            mal("formato", f"{c}: expected {{'slot': ..., 'room': ...}}")
            continue
        s, r = celda["slot"], celda["room"]
        ok = True
        if s not in pos:
            mal("slot_desconocido", f"{c} in unknown slot {s!r}")
            ok = False
        if r not in rooms:
            mal("aula_desconocida", f"{c} in unknown room {r!r}")
            ok = False
        if ok:
            asig[c] = (s, r)
    for c in courses:
        if c not in horario:
            mal("falta_curso", f"{c} has no slot/room")

    for c, (s, r) in asig.items():
        if courses[c]["students"] > rooms[r]:
            mal("capacidad", f"{c} has {courses[c]['students']} students but {r} holds {rooms[r]}")

    for a, b in combinations(sorted(asig), 2):
        (sa, ra), (sb, rb) = asig[a], asig[b]
        if sa != sb:
            continue
        if ra == rb:
            mal("choque_aula", f"{a} and {b} both in {ra} at {sa}")
        if courses[a]["teacher"] == courses[b]["teacher"]:
            mal("choque_profesor", f"{courses[a]['teacher']} teaches {a} and {b} at {sa}")
        comunes = set(courses[a]["groups"]) & set(courses[b]["groups"])
        if comunes:
            mal("choque_grupo", f"group {sorted(comunes)[0]} has {a} and {b} at {sa}")

    for r in inst.get("constraints", []):
        t = r["type"]
        if t == "unavailable":
            for c, (s, _) in asig.items():
                if courses[c]["teacher"] == r["teacher"] and s == r["slot"]:
                    mal(t, f"{r['teacher']} is unavailable at {s} but teaches {c}")
        elif t == "fixed_slot":
            if r["course"] in asig and asig[r["course"]][0] != r["slot"]:
                mal(t, f"{r['course']} must be at {r['slot']}")
        elif t == "room_required":
            if r["course"] in asig and asig[r["course"]][1] != r["room"]:
                mal(t, f"{r['course']} must be in {r['room']}")
        elif t == "before":
            a, b = r["a"], r["b"]
            if a in asig and b in asig and not pos[asig[a][0]] < pos[asig[b][0]]:
                mal(t, f"{a} must be before {b}")
        elif t == "not_same_day":
            a, b = r["a"], r["b"]
            if a in asig and b in asig and dia(asig[a][0]) == dia(asig[b][0]):
                mal(t, f"{a} and {b} must be on different days")
    return v


def es_correcto(inst: dict, horario) -> bool:
    return not violaciones(inst, horario)
