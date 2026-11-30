"""Brazo híbrido: texto -> LLM escribe el modelo formal (JSON) -> validador + CSP -> horario.

División del trabajo (sección 4 del reporte):
  * el LLM hace lo "desordenado": leer el enunciado en inglés y escribir el JSON
    de `instancia.py` (cursos, profesores, grupos, aulas, slots, restricciones);
  * nosotros hacemos lo combinatorio: validamos el JSON, lo compilamos a CSP y lo
    resolvemos con AC-3 + backtracking (`brazo_clasico.compilar`).
Nunca le pedimos al LLM el horario: si el modelo es fiel, la búsqueda es exacta.

Refinamiento (hasta config.MAX_REFINAMIENTOS reintentos): si el JSON no se puede
leer, no pasa la validación o el solver prueba que NO tiene solución, le devolvemos
al LLM SOLO ese mensaje de error (nunca la respuesta correcta ni el verificador
contra el ground truth: eso sería filtrar la respuesta, como advertía el HW2).

Ablación gratis: el primer intento de cada corrida ES el híbrido sin refinamiento
(misma semilla, mismo prompt), así que lo registramos como variante "sin_refinamiento"
sin gastar llamadas extra.

Uso:
    python brazo_hibrido.py ../data/ejemplos --falso      # prueba sin Ollama (no se reporta)
    python brazo_hibrido.py ../data/instancias --csv ../results/hibrido.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import config  # noqa: E402
from brazo_clasico import a_horario, compilar  # noqa: E402
from extraer_json import extraer_json  # noqa: E402
from instancia import ErrorInstancia, cargar, cargar_carpeta, metricas, modelo_formal, validar  # noqa: E402
from verificador import violaciones  # noqa: E402

EJEMPLO = cargar(AQUI.parent / "data" / "ejemplos" / "E1-001.json")   # fuera del benchmark

PROMPT = """You translate a university timetabling problem written in English into a JSON model.
Do NOT solve the problem. Only write the model.

The JSON model has exactly these keys:
- "slots": list of time slots in chronological order, written exactly as in the text (e.g. "Mon-1").
- "rooms": object room -> capacity (integer).
- "courses": object course -> {{"teacher": str, "students": int, "groups": [str, ...]}}.
- "constraints": list of objects, each one of:
    {{"type": "unavailable", "teacher": T, "slot": S}}      teacher T cannot teach at slot S
    {{"type": "before", "a": C1, "b": C2}}                  C1 is in an earlier slot than C2
    {{"type": "fixed_slot", "course": C, "slot": S}}        C must be at slot S
    {{"type": "not_same_day", "a": C1, "b": C2}}            C1 and C2 on different days
    {{"type": "room_required", "course": C, "room": R}}     C must be in room R
The general rules (one slot and room per course, capacity, no room/teacher/group clashes)
are implicit: do NOT write them as constraints.

Example problem:
{ej_texto}

Example model:
{ej_modelo}

Problem:
{texto}

Answer with the JSON model only."""

PROMPT_ERROR = """{previo}

Your previous model was:
{respuesta}

It was rejected: {error}
Write the corrected JSON model only."""


def prompt_inicial(inst: dict) -> str:
    return PROMPT.format(ej_texto=EJEMPLO["text"], ej_modelo=json.dumps(modelo_formal(EJEMPLO)),
                         texto=inst["text"])


def un_intento(texto_llm: str):
    """Devuelve (modelo, resultado_solver, horario, error, categoria_detectada)."""
    modelo, err = extraer_json(texto_llm)
    if err:
        return None, None, None, err, "sintaxis"
    try:
        validar(modelo)
    except ErrorInstancia as e:
        return modelo, None, None, e.mensaje, e.categoria
    res = compilar(modelo).resolver(limite_nodos=config.LIMITE_NODOS,
                                    limite_segundos=config.LIMITE_SEGUNDOS_SOLVER)
    if res.estado == "sin_solucion":
        return modelo, res, None, ("the solver proved that your model has NO valid timetable; "
                                   "some constraint or number is probably wrong"), "sobre_restringido"
    if res.estado == "timeout":
        return modelo, res, None, "the solver timed out on your model", "timeout_solver"
    return modelo, res, a_horario(res.solucion), None, None


def correr(inst: dict, llm, semilla: int, max_ref: int = config.MAX_REFINAMIENTOS) -> list[dict]:
    """Corre una instancia con una semilla. Devuelve dos filas: la del primer intento
    (variante sin_refinamiento) y la final (variante con_refinamiento)."""
    prompt = prompt_inicial(inst)
    tok_in = tok_out = 0
    t_llm = t_solver = 0.0
    filas = []
    historial = []
    for it in range(max_ref + 1):
        r = llm.llamar(prompt, semilla=semilla)
        tok_in += r.tokens_entrada
        tok_out += r.tokens_salida
        t_llm += r.tiempo_llm_s
        if r.error:
            modelo, res, hor, err, cat = None, None, None, r.error, "no_termina"
        else:
            t0 = time.perf_counter()
            modelo, res, hor, err, cat = un_intento(r.texto)
            t_solver += time.perf_counter() - t0
        historial.append({"iter": it, "categoria": cat, "error": err})
        fila = _fila(inst, semilla, it, hor, cat, tok_in, tok_out, t_llm, t_solver, res, modelo, r.cache)
        if it == 0:
            filas.append(dict(fila, variant="sin_refinamiento"))
        if hor is not None or r.error or it == max_ref:
            filas.append(dict(fila, variant="con_refinamiento", historial=json.dumps(historial)))
            break
        prompt = PROMPT_ERROR.format(previo=prompt_inicial(inst), respuesta=r.texto.strip(), error=err)
    return filas


def _fila(inst, semilla, it, hor, cat, tok_in, tok_out, t_llm, t_solver, res, modelo, cache):
    m = metricas(inst)
    if hor is None:
        status, failure, nv = "no_answer", cat, 0
    else:
        v = violaciones(inst, hor)          # contra la instancia REAL: aquí sí usamos ground truth
        nv = len(v)
        status = "correct" if not v else "incorrect"
        failure = "" if not v else "modelo_infiel"     # silencioso: el solver dijo "ok"
    return {"instance_id": inst.get("id", "?"), "level": inst.get("level", ""),
            "n_cursos": m["n_cursos"], "n_restricciones": m["n_restricciones"],
            "arm": "hybrid", "seed": semilla, "iterations": it, "status": status, "failure": failure,
            "n_violations": nv, "llm_time_s": round(t_llm, 3), "solver_time_s": round(t_solver, 6),
            "total_time_s": round(t_llm + t_solver, 3), "tokens_in": tok_in, "tokens_out": tok_out,
            "nodes": res.nodos if res else 0, "cache": cache,
            "llm_model": json.dumps(modelo, ensure_ascii=False) if modelo is not None else ""}


CAMPOS = ["instance_id", "level", "n_cursos", "n_restricciones", "arm", "variant", "seed", "iterations",
          "status", "failure", "n_violations", "llm_time_s", "solver_time_s", "total_time_s",
          "tokens_in", "tokens_out", "nodes", "cache", "llm_model", "historial"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("carpeta")
    ap.add_argument("--csv")
    ap.add_argument("--semillas", default=",".join(map(str, config.SEMILLAS)))
    ap.add_argument("--falso", action="store_true", help="LLM falso que devuelve el modelo correcto (solo pruebas)")
    a = ap.parse_args(argv)
    insts = [i for i in cargar_carpeta(a.carpeta) if i.get("feasible", True) and i.get("text")]
    if a.falso:
        from llm_cliente import ClienteFalso
        llms = {i["id"]: ClienteFalso(json.dumps(modelo_formal(i))) for i in insts}
    else:
        from llm_cliente import ClienteLLM
        uno = ClienteLLM()
        llms = {i["id"]: uno for i in insts}
    filas = []
    for inst in insts:
        for s in map(int, a.semillas.split(",")):
            for f in correr(inst, llms[inst["id"]], s):
                filas.append(f)
                print(f"{f['instance_id']:>8} s{s} {f['variant']:<17} it={f['iterations']} "
                      f"{f['status']:<9} {f['failure'] or '':<18} llm={f['llm_time_s']}s")
    if a.csv:
        Path(a.csv).parent.mkdir(parents=True, exist_ok=True)
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=CAMPOS, extrasaction="ignore")
            w.writeheader()
            w.writerows(filas)
        print(f"-> {a.csv} ({len(filas)} filas)")
    return filas


if __name__ == "__main__":
    main()
