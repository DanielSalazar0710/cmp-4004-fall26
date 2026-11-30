"""Taxonomía de fallos del brazo híbrido (y del clásico), en el formato de la HW2.

Lee results/hibrido*.csv y clasifica cada corrida fallida (variante con_refinamiento):

| Categoría                         | ¿Se detecta sin ground truth? |
|-----------------------------------|-------------------------------|
| sintaxis (JSON roto o mal formado) | Sí: el validador lo rechaza   |
| aridad_alcance (referencia a algo inexistente) | Sí: el validador |
| sobre_restringido (el solver prueba que no hay horario) | Sí: el solver |
| timeout_solver / no_termina       | Sí                            |
| modelo_infiel (horario válido para el modelo, inválido para el problema) | **No** |

Los modelo_infiel se explican con `diferencias_modelo.diferencias` (requisito omitido,
requisito inventado, dato numérico o relacional cambiado). Eso usa el modelo real y
por eso es análisis posterior, nunca parte del bucle.

    python taxonomia.py                  # escribe results/taxonomia_hibrido.md
    python taxonomia.py --csv ../results/pruebas/hibrido_humo_3b.csv --datos ../data/ejemplos --salida -
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from diferencias_modelo import diferencias  # noqa: E402
from instancia import cargar_carpeta, modelo_formal  # noqa: E402

DETECTABLE = {"sintaxis": "Sí (validador)", "aridad_alcance": "Sí (validador)",
              "sobre_restringido": "Sí (solver)", "timeout_solver": "Sí", "no_termina": "Sí",
              "modelo_infiel": "**No**"}


def leer(rutas):
    filas = []
    for r in rutas:
        with open(r, encoding="utf-8") as fh:
            filas += list(csv.DictReader(fh))
    return filas


def analizar(filas, insts):
    por_id = {i["id"]: i for i in insts}
    finales = [f for f in filas if f["variant"] == "con_refinamiento"]
    fallos = [f for f in finales if f["status"] != "correct"]
    cats = Counter(f["failure"] for f in fallos)
    subtipos = Counter()
    ejemplos = []
    for f in fallos:
        if f["failure"] == "modelo_infiel" and f["llm_model"] and f["instance_id"] in por_id:
            d = diferencias(modelo_formal(por_id[f["instance_id"]]), json.loads(f["llm_model"]))
            for x in {x["tipo"] for x in d}:
                subtipos[x] += 1
            ejemplos.append((f, d))
    return finales, fallos, cats, subtipos, ejemplos


def markdown(finales, fallos, cats, subtipos, ejemplos) -> str:
    n = len(finales)
    out = ["# Taxonomía de fallos · brazo híbrido", "",
           f"Corridas (instancia × semilla): {n}. Fallidas: {len(fallos)}.", "",
           "| Categoría | Corridas | ¿Se detecta sin ground truth? |", "|---|---|---|"]
    for c, k in cats.most_common():
        out.append(f"| {c} | {k} | {DETECTABLE.get(c, '?')} |")
    silenciosos = cats.get("modelo_infiel", 0)
    out += ["", f"**Fallos silenciosos:** {silenciosos} de {len(fallos)} fallos.", "",
            "## Qué estaba mal en los modelos infieles", "",
            "Una corrida puede tener varias diferencias; se cuenta una vez por tipo.", "",
            "| Diferencia con el modelo real | Corridas |", "|---|---|"]
    for t, k in subtipos.most_common():
        out.append(f"| {t} | {k} |")
    out += ["", "## Ejemplos", ""]
    for f, d in ejemplos[:8]:
        out.append(f"- **{f['instance_id']}**, semilla {f['seed']}, {f['n_violations']} violación(es) del horario:")
        for x in d[:6]:
            out.append(f"  - {x['tipo']}: `{x['detalle']}`")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", nargs="*", default=None)
    ap.add_argument("--datos", default=str(AQUI.parent / "data" / "instancias"))
    ap.add_argument("--salida", default=str(AQUI.parent / "results" / "taxonomia_hibrido.md"))
    a = ap.parse_args(argv)
    rutas = a.csv or sorted((AQUI.parent / "results").glob("hibrido*.csv"))
    md = markdown(*analizar(leer(rutas), cargar_carpeta(a.datos)))
    if a.salida == "-":
        print(md)
    else:
        Path(a.salida).write_text(md, encoding="utf-8")
        print(f"-> {a.salida}")


if __name__ == "__main__":
    main()
