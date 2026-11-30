"""Pruebas del código base: verificador, validación, solver y brazo clásico.

    cd code && python -m pytest tests -q
"""
import copy
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))

from brazo_clasico import VARIANTES, resolver_instancia  # noqa: E402
from csp import CSP  # noqa: E402
from instancia import ErrorInstancia, cargar, modelo_formal, validar  # noqa: E402
from verificador import es_correcto, violaciones  # noqa: E402

EJ = AQUI.parent / "data" / "ejemplos"
E1 = cargar(EJ / "E1-001.json")
E2 = cargar(EJ / "E2-001.json")
INF = cargar(EJ / "E1-002-infactible.json")


# --- verificador ---------------------------------------------------------
@pytest.mark.parametrize("inst", [E1, E2])
def test_solucion_a_mano_es_valida(inst):
    assert violaciones(inst, inst["solution"]) == []


def reglas(inst, hor):
    return {v["regla"] for v in violaciones(inst, hor)}


def test_detecta_cada_regla():
    h = copy.deepcopy(E1["solution"])
    h["C4"] = {"slot": "Mon-2", "room": "R1"}           # mismo aula/slot que C1 y mismo día
    assert {"choque_aula", "not_same_day"} <= reglas(E1, h)
    h = copy.deepcopy(E1["solution"])
    h["C3"] = {"slot": "Mon-1", "room": "R1"}           # 55 alumnos en aula de 30
    assert "capacidad" in reglas(E1, h)
    h = copy.deepcopy(E1["solution"])
    h["C2"] = {"slot": "Mon-1", "room": "R1"}           # T1 no disponible, C2 antes que C3
    assert {"unavailable", "before"} <= reglas(E1, h)
    h = copy.deepcopy(E1["solution"])
    del h["C4"]
    h["C9"] = {"slot": "Tue-2", "room": "R1"}
    assert {"falta_curso", "curso_inventado"} <= reglas(E1, h)
    assert reglas(E1, "no soy un dict") == {"formato"}


def test_choque_profesor_y_grupo():
    h = copy.deepcopy(E2["solution"])
    h["C3"] = {"slot": "Mon-1", "room": "R2"}           # T1 ya da C1 a Mon-1; C5 en R2
    r = reglas(E2, h)
    assert "choque_profesor" in r and "choque_aula" in r
    h = copy.deepcopy(E2["solution"])
    h["C6"] = {"slot": "Mon-1", "room": "R1"}
    assert "choque_grupo" in reglas(E2, h)


# --- validación del modelo formal ----------------------------------------
def test_validar_errores_con_categoria():
    m = modelo_formal(E1)
    validar(m)
    malo = copy.deepcopy(m)
    del malo["rooms"]
    with pytest.raises(ErrorInstancia) as e:
        validar(malo)
    assert e.value.categoria == "sintaxis"
    malo = copy.deepcopy(m)
    malo["constraints"].append({"type": "before", "a": "C1", "b": "C99"})
    with pytest.raises(ErrorInstancia) as e:
        validar(malo)
    assert e.value.categoria == "aridad_alcance"


def test_modelo_formal_no_filtra_respuesta():
    m = modelo_formal(E1)
    assert "solution" not in m and "text" not in m


# --- solver --------------------------------------------------------------
def test_csp_pequeno_y_ac3():
    csp = CSP()
    for v in "XYZ":
        csp.variable(v, [1, 2, 3])
    csp.binaria("X", "Y", lambda a, b: a < b)
    csp.binaria("Y", "Z", lambda a, b: a < b)
    r = csp.resolver()
    assert r.estado == "solucion" and r.solucion == {"X": 1, "Y": 2, "Z": 3}
    assert r.podado_ac3 == 6            # AC-3 deja un solo valor por variable (quita 2 de cada una)


@pytest.mark.parametrize("nombre", list(VARIANTES))
@pytest.mark.parametrize("inst", [E1, E2])
def test_brazo_clasico_todas_las_variantes(inst, nombre):
    res, hor = resolver_instancia(inst, **VARIANTES[nombre])
    assert res.estado == "solucion"
    assert es_correcto(inst, hor)


@pytest.mark.parametrize("nombre", list(VARIANTES))
def test_detecta_infactible(nombre):
    res, hor = resolver_instancia(INF, **VARIANTES[nombre])
    assert res.estado == "sin_solucion" and hor is None


def test_timeout_se_reporta():
    res, hor = resolver_instancia(E2, limite_nodos=1, ac3=False, mrv=False, fc=False)
    assert res.estado == "timeout" and hor is None
