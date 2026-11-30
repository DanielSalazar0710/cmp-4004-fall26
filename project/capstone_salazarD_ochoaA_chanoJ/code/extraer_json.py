"""Saca el primer objeto JSON de la respuesta de un LLM (lo usan el brazo LLM y el híbrido).

Los modelos pequeños envuelven el JSON en ```json ...```, agregan texto antes o
después, o dejan comas colgando. Aceptamos lo primero y lo segundo; lo tercero NO
lo arreglamos, porque "no se puede leer" es un resultado que reportamos.
"""
from __future__ import annotations

import json
import re

_BLOQUE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)


def extraer_json(texto: str):
    """Devuelve (objeto, None) o (None, mensaje_de_error_en_ingles)."""
    if not texto or not texto.strip():
        return None, "the answer is empty"
    candidatos = [m.strip() for m in _BLOQUE.findall(texto)] + [texto.strip()]
    for c in candidatos:
        try:
            return json.loads(c), None
        except json.JSONDecodeError:
            pass
    # primer '{' hasta su '}' de cierre (contando llaves, respetando strings)
    ini = texto.find("{")
    if ini >= 0:
        prof, en_str, esc = 0, False, False
        for i in range(ini, len(texto)):
            ch = texto[i]
            if en_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    en_str = False
                continue
            if ch == '"':
                en_str = True
            elif ch == "{":
                prof += 1
            elif ch == "}":
                prof -= 1
                if prof == 0:
                    try:
                        return json.loads(texto[ini:i + 1]), None
                    except json.JSONDecodeError as e:
                        return None, f"invalid JSON: {e.msg} at character {e.pos}"
    return None, "no JSON object found in the answer"
