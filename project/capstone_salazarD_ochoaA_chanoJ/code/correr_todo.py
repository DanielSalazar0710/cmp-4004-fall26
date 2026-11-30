"""Corre el benchmark completo y deja los CSV crudos en results/.

    python correr_todo.py                       # clásico + híbrido (+ LLM si existe brazo_llm.py)
    python correr_todo.py --solo clasico
    python correr_todo.py --niveles 1,2         # para correr por partes (la caché evita repetir llamadas)

Con `.llm_cache/` llena, todo sale de la caché y los números se regeneran en minutos.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import brazo_clasico  # noqa: E402
import brazo_hibrido  # noqa: E402
import config  # noqa: E402
from instancia import cargar_carpeta  # noqa: E402

DATOS = AQUI.parent / "data" / "instancias"
RES = AQUI.parent / "results"


def escribir(ruta: Path, campos, filas):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)
    print(f"-> {ruta.relative_to(AQUI.parent)} ({len(filas)} filas)")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--datos", default=str(DATOS))
    ap.add_argument("--solo", choices=["clasico", "hibrido", "llm"])
    ap.add_argument("--niveles", help="p. ej. 1,2 (por defecto todos)")
    a = ap.parse_args(argv)
    insts = cargar_carpeta(a.datos)
    if a.niveles:
        quiero = {int(x) for x in a.niveles.split(",")}
        insts = [i for i in insts if i.get("level") in quiero]
    if not insts:
        sys.exit(f"No hay instancias en {a.datos}. Primero: python generador.py --todo")
    sufijo = f"_L{a.niveles.replace(',', '')}" if a.niveles else ""
    print(f"{len(insts)} instancias")

    if a.solo in (None, "clasico"):
        filas = []
        for inst in insts:
            for nom, op in brazo_clasico.VARIANTES.items():
                res, hor = brazo_clasico.resolver_instancia(inst, **op)
                filas.append(brazo_clasico.fila(inst, res, hor, nom))
        escribir(RES / f"clasico{sufijo}.csv", brazo_clasico.CAMPOS, filas)

    if a.solo in (None, "hibrido"):
        from llm_cliente import ClienteLLM
        llm = ClienteLLM()
        filas = []
        for inst in insts:
            for s in config.SEMILLAS:
                for f in brazo_hibrido.correr(inst, llm, s):
                    filas.append(f)
                    print(f"  {f['instance_id']} s{s} {f['variant']:<17} {f['status']}")
        escribir(RES / f"hibrido{sufijo}.csv", brazo_hibrido.CAMPOS, filas)

    if a.solo in (None, "llm"):
        try:
            import brazo_llm  # parte de Jalil
        except ImportError:
            print("brazo_llm.py todavía no existe; se salta el brazo LLM")
        else:
            brazo_llm.main([a.datos, "--csv", str(RES / f"llm{sufijo}.csv")])


if __name__ == "__main__":
    main()
