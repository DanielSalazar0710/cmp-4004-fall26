"""Formato de una instancia de horarios y su validación.

Es el contrato del equipo: el generador (Andretty) escribe instancias con este
formato, el brazo clásico las lee tal cual, y el brazo híbrido le pide al LLM que
escriba exactamente este mismo JSON (sin `text` ni `solution`) a partir del texto.

    {
      "id": "L2-007", "level": 2, "seed": 7,
      "slots": ["Mon-1", "Mon-2", "Tue-1", "Tue-2"],      # en orden cronológico, "Día-Periodo"
      "rooms": {"R1": 30, "R2": 60},                       # aula -> capacidad
      "courses": {
        "C1": {"teacher": "T1", "students": 25, "groups": ["G1"]},
        "C2": {"teacher": "T2", "students": 50, "groups": ["G1", "G2"]}
      },
      "constraints": [
        {"type": "unavailable",  "teacher": "T1", "slot": "Mon-1"},
        {"type": "before",       "a": "C1", "b": "C2"},   # C1 en un slot anterior a C2
        {"type": "fixed_slot",   "course": "C2", "slot": "Tue-1"},
        {"type": "not_same_day", "a": "C1", "b": "C2"},
        {"type": "room_required","course": "C1", "room": "R2"}
      ],
      "text": "...enunciado en inglés...",               # solo en data/, nunca en el modelo del LLM
      "solution": {"C1": {"slot": "Mon-2", "room": "R1"}, ...}   # una solución válida (ground truth)
    }

Reglas implícitas (valen siempre, no van en `constraints`):
  1. cada curso va en exactamente un slot y un aula;
  2. la capacidad del aula alcanza para los estudiantes del curso;
  3. dos cursos no comparten (slot, aula);
  4. un profesor no da dos cursos en el mismo slot;
  5. dos cursos con un grupo en común no van en el mismo slot.

`validar(dic)` lanza ErrorInstancia con una `categoria` que reutiliza el nombre de
la taxonomía del HW2 ("sintaxis" o "aridad_alcance"); el mensaje va en inglés porque
es lo que el bucle de refinamiento del híbrido le devuelve al modelo.
"""
from __future__ import annotations

import json
from pathlib import Path

TIPOS = {
    "unavailable": ("teacher", "slot"),
    "before": ("a", "b"),
    "fixed_slot": ("course", "slot"),
    "not_same_day": ("a", "b"),
    "room_required": ("course", "room"),
}


class ErrorInstancia(Exception):
    def __init__(self, categoria: str, mensaje: str):
        super().__init__(mensaje)
        self.categoria = categoria
        self.mensaje = mensaje


def dia(slot: str) -> str:
    """'Mon-1' -> 'Mon'."""
    return slot.rsplit("-", 1)[0]


def _err(cat, msg):
    raise ErrorInstancia(cat, msg)


def validar(inst) -> dict:
    """Comprueba la estructura y que cada referencia exista. Devuelve la misma
    instancia si está bien. No resuelve nada: un modelo válido puede no tener
    solución (eso lo dice el solver)."""
    if not isinstance(inst, dict):
        _err("sintaxis", "the model is not a JSON object")
    for k in ("slots", "rooms", "courses"):
        if k not in inst:
            _err("sintaxis", f"missing key '{k}'")
    slots, rooms, courses = inst["slots"], inst["rooms"], inst["courses"]
    if not isinstance(slots, list) or not slots or not all(isinstance(s, str) and "-" in s for s in slots):
        _err("sintaxis", "'slots' must be a non-empty list of strings like 'Mon-1'")
    if len(set(slots)) != len(slots):
        _err("sintaxis", "'slots' has repeated entries")
    if not isinstance(rooms, dict) or not rooms:
        _err("sintaxis", "'rooms' must be a non-empty object room -> capacity")
    for r, cap in rooms.items():
        if not isinstance(cap, int) or isinstance(cap, bool) or cap <= 0:
            _err("sintaxis", f"room {r!r} must have a positive integer capacity")
    if not isinstance(courses, dict) or not courses:
        _err("sintaxis", "'courses' must be a non-empty object")
    for c, info in courses.items():
        if not isinstance(info, dict):
            _err("sintaxis", f"course {c!r} must be an object")
        for k in ("teacher", "students", "groups"):
            if k not in info:
                _err("sintaxis", f"course {c!r} is missing '{k}'")
        if not isinstance(info["teacher"], str):
            _err("sintaxis", f"course {c!r}: 'teacher' must be a string")
        if not isinstance(info["students"], int) or isinstance(info["students"], bool) or info["students"] <= 0:
            _err("sintaxis", f"course {c!r}: 'students' must be a positive integer")
        if not isinstance(info["groups"], list) or not all(isinstance(g, str) for g in info["groups"]):
            _err("sintaxis", f"course {c!r}: 'groups' must be a list of strings")
    teachers = {i["teacher"] for i in courses.values()}
    cons = inst.get("constraints", [])
    if not isinstance(cons, list):
        _err("sintaxis", "'constraints' must be a list")
    for i, r in enumerate(cons):
        if not isinstance(r, dict) or r.get("type") not in TIPOS:
            _err("sintaxis", f"constraint #{i}: unknown or missing 'type' (allowed: {sorted(TIPOS)})")
        t = r["type"]
        for campo in TIPOS[t]:
            if campo not in r:
                _err("aridad_alcance", f"constraint #{i} ({t}) needs '{campo}'")
        for campo in TIPOS[t]:
            v = r[campo]
            if campo in ("a", "b", "course") and v not in courses:
                _err("aridad_alcance", f"constraint #{i} ({t}) uses the unknown course {v!r}")
            if campo == "slot" and v not in slots:
                _err("aridad_alcance", f"constraint #{i} ({t}) uses the unknown slot {v!r}")
            if campo == "room" and v not in rooms:
                _err("aridad_alcance", f"constraint #{i} ({t}) uses the unknown room {v!r}")
            if campo == "teacher" and v not in teachers:
                _err("aridad_alcance", f"constraint #{i} ({t}) uses the unknown teacher {v!r}")
        if t in ("before", "not_same_day") and r["a"] == r["b"]:
            _err("aridad_alcance", f"constraint #{i} ({t}) relates {r['a']!r} to itself")
    return inst


def modelo_formal(inst: dict) -> dict:
    """La parte de la instancia que es el modelo formal (lo que el híbrido le pide
    al LLM). Quitamos texto, solución y metadatos para no filtrar nada."""
    return {k: inst[k] for k in ("slots", "rooms", "courses", "constraints") if k in inst}


def metricas(inst: dict) -> dict:
    """Métricas de dificultad que reportamos junto al nivel."""
    return {
        "n_cursos": len(inst["courses"]),
        "n_slots": len(inst["slots"]),
        "n_aulas": len(inst["rooms"]),
        "n_restricciones": len(inst.get("constraints", [])),
        "celdas_por_curso": round(len(inst["slots"]) * len(inst["rooms"]) / len(inst["courses"]), 2),
    }


def cargar(ruta) -> dict:
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def cargar_carpeta(carpeta) -> list[dict]:
    """Todas las instancias *.json de una carpeta (recursivo), ordenadas por id."""
    insts = [cargar(p) for p in sorted(Path(carpeta).rglob("*.json"))]
    return sorted(insts, key=lambda i: (i.get("level", 0), i.get("id", "")))
