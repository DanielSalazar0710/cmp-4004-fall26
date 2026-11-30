# Propuesta del capstone (una página)

**Equipo:** Daniel Salazar, Andretty Ochoa, Jalil Chano · **Problema:** horarios de cursos (course timetabling)

**El problema y cómo comprobamos la corrección.** Un departamento describe en inglés sus cursos (profesor, número de estudiantes, grupos que lo toman), sus aulas con capacidad, las franjas horarias de la semana y algunos requisitos: un profesor no disponible en una franja, un curso antes que otro, un curso fijo en una franja, dos cursos en días distintos o un curso en un aula concreta. Hay que asignar a cada curso una franja y un aula. Un horario es correcto si cumple todas las reglas, y eso lo decide un verificador determinista (`code/verificador.py`) sin preguntarle nada a un LLM. Como una instancia admite muchos horarios válidos, no comparamos contra una única respuesta.

**Perilla de dificultad.** El número de cursos: 4, 6, 9 y 12 (cuatro niveles). Con él escalan las franjas, los profesores, los grupos y el número de requisitos extra (de 3 a 12).

**Instancias.** Generadas: 25 por nivel, 100 en total, con un generador con semilla. Cada instancia se construye a partir de una solución plantada, así que siempre tiene solución, y esa solución es el ground truth. El enunciado en inglés se escribe desde el JSON con varias redacciones por tipo de requisito.

**Técnica clásica y su garantía.** CSP (semana 6): una variable por curso con valores (franja, aula), AC-3 antes de buscar y backtracking con MRV y forward checking. El backtracking es sólido y completo sobre dominios finitos: si existe un horario lo encuentra, y si dice que no hay, no lo hay, siempre que no se alcance el límite de nodos. La condición de la que depende es que el modelo formal sea fiel al problema.

**División del híbrido.** El LLM (`qwen2.5:3b`) hace lo desordenado: leer el enunciado y escribir el modelo formal en JSON. Nuestro CSP hace lo combinatorio: resolverlo. Si el JSON no se puede leer, falla la validación o el solver prueba que no tiene solución, le devolvemos solo ese mensaje al LLM, hasta 3 veces. La ablación es quitar ese bucle de refinamiento. Trazamos la línea ahí porque la búsqueda combinatoria es justo donde un modelo pequeño falla sin avisar, y la lectura del texto es justo donde un solver no sirve.

**La parte más riesgosa.** Que el LLM escriba un modelo válido pero infiel (que omita un requisito o cambie un número): el solver devuelve un horario "correcto" para el modelo equivocado y el fallo es silencioso. Ya lo vimos en una prueba de humo con un ejemplo de 6 cursos. Otro riesgo es el tiempo de cómputo: 100 instancias × 3 semillas × 2 brazos con LLM en CPU son muchas horas, así que corremos con caché y por niveles.
