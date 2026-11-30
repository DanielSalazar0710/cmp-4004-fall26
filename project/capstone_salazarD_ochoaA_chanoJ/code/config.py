"""Protocolo experimental común del capstone (un solo lugar para todos los brazos).

Todo lo que cambia un número del reporte vive aquí, para que el README pueda decir
"corre esto" y salga lo mismo.
"""
MODELO = "qwen2.5:3b"          # el del curso (resources/setup.md); 3 mil millones de parámetros
MODELO_GRANDE = "qwen2.5:7b"   # solo para la comparación de tamaño (sección "injustos")
TEMPERATURA = 0.7              # > 0 para que las semillas midan varianza de verdad
SEMILLAS = (0, 1, 2)           # 3 semillas por instancia y brazo con LLM
MAX_REFINAMIENTOS = 3          # híbrido: hasta 3 reintentos con el error del validador/solver
LIMITE_LLM_S = 300.0           # una llamada que pasa de 300 s cuenta como "no_termina"

# Solver clásico (CSP)
LIMITE_NODOS = 500_000         # nodos de búsqueda antes de declarar timeout
LIMITE_SEGUNDOS_SOLVER = 30.0

# Niveles de dificultad (la perilla es el número de cursos; el resto escala con ella).
# Andretty los usa en el generador; los demás los leen para las figuras.
NIVELES = {
    1: {"cursos": 4,  "dias": 2, "periodos": 2, "aulas": 2, "profesores": 3, "grupos": 2, "extra": 3},
    2: {"cursos": 6,  "dias": 3, "periodos": 2, "aulas": 2, "profesores": 4, "grupos": 3, "extra": 5},
    3: {"cursos": 9,  "dias": 3, "periodos": 3, "aulas": 2, "profesores": 5, "grupos": 3, "extra": 8},
    4: {"cursos": 12, "dias": 4, "periodos": 3, "aulas": 2, "profesores": 6, "grupos": 4, "extra": 12},
}
INSTANCIAS_POR_NIVEL = 25      # 4 x 25 = 100 instancias (mínimo de la consigna)
