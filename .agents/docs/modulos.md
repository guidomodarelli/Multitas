# Agregar un territorio sin cambiar el flujo del cliente

| Componente | Responsabilidad | Compatibilidad |
|---|---|---|
| `AGENTS.md` y reglas de alcance, organización y salida | Conversación, clasificación, documentos, confirmación | Claude Code y Codex usan las mismas skills |
| `scripts/motor/storage.py` y `asistente.py` | Programa, configuración, datos privados y acceso por chat | El clon conserva su raíz. Una instalación separada necesita datos accesibles |
| `analizar-acta` y `generar-pdf` | Lectura, ampliación, campos base y maquetación | Las rutas y comandos individuales se mantienen |
| `territorios/ar-b/modulo.json` | Selecciona los recursos locales de las skills existentes sin duplicarlos | Motor 1, esquema 1, módulo 1.0.0, uso previo bonaerense |
| `redactar-descargo`, `calcular-plazos` y `verificar-normativa` | Catálogo, plantillas, plazos, feriados y fuentes del módulo bonaerense | Las reglas de redacción y los controles de `motor/pba.py` solo aplican a ese circuito |
| `entorno.md`, `revision-y-versionado.md`, setup y hooks | Preparación del clon, validación y sincronización | Solo desarrollo e instalaciones históricas |
| `.agents/materiales`, `juzgados` y configuración del desarrollador | Archivos de la instalación | Nunca se distribuyen |

## Contrato

1. Crear `.agents/territorios/ar-ejemplo/modulo.json` con la estructura de `ar-b` y estado `pendiente`. El identificador estable debe coincidir con la carpeta. La versión usa tres números. Resolver cada recurso respecto de `.agents`, sin enlaces. Reemplazar todos los recursos locales por archivos propios. El ejemplo ejecutable en `test_territories.py` crea un territorio ficticio y revierte el orden de lectura.
2. Por cada combinación indicar autoridad, procedimiento, conductas y municipio cuando el alcance esté acotado. Ejemplo mínimo de fila ficticia: `{"autoridad":"prueba","procedimiento":"descargo","conductas":["ejemplo"],"municipio":"Demo"}`. No convertir una fila local en una habilitación de toda la provincia.
3. Registrar criterios nacionales y locales, evidencia y responsable de verificación. Resolver contradicciones en el análisis. Implementar el adaptador de forma y cálculo local, su calendario y ejemplos antes de habilitar operaciones. No importar por nombre código arbitrario indicado por un documento del cliente.
4. Probar módulo faltante, recurso ausente, autoridad incorrecta, repetición, suspensión y mezcla. El estado `compatible` mantiene el flujo existente. `parcial`, `pendiente` y `suspendido` solo permiten análisis documental. El estado `validado` identifica los circuitos habilitados tras revisar la cobertura. La aprobación de un territorio corresponde a la línea B.
5. Añadir al inventario distribuible solo archivos revisados con casos sintéticos. Verificar la versión y el recorrido de ambos agentes antes de publicar. La adopción de una raíz nueva se hace por copia verificada y voluntaria. Actualizar el motor no cambia la raíz de datos ni el historial.

## Qué cambió para agregar la segunda jurisdicción (CABA, #9)

Un `modulo.json` nuevo no alcanza. Agregar la Ciudad exigió tocar estos componentes, y la próxima jurisdicción debe recorrer la misma lista:

| Componente | Cambio | Por qué |
|---|---|---|
| `territorios/<id>/` | Recursos propios: fuentes, plazos, calendario, argumentos, plantilla, reglas, casos y `organos.json` | Ningún recurso se hereda de otra jurisdicción |
| `motor/territories.py` | Alcances con `estado` y `motivo` propios, recursos opcionales `partidos` y `organos`, sede por órgano y `jurisdiction()` | La decisión sigue al emisor y al órgano documentados, nunca al domicilio. Un territorio elegido que contradice al órgano queda en análisis documental |
| `verificar_escritos.py` y `motor/<id>.py` | Validador propio con selección explícita por módulo (`validators()`) | Un módulo sin validador no se controla con el de otro. Un análisis nuevo incompleto (cualquier clave de `CONTRACT_KEYS`) nunca cae en el control histórico bonaerense |
| `motor/dominios.py` | Dominios oficiales por jurisdicción | Una cita de otra jurisdicción no completa el vacío |
| `motor/paths.py`, `AGENTS.md`, `organizacion-casos.md` | Abreviaturas de órganos (`uacf`, `pcyf`) | Carpetas portables por jurisdicción |
| `calcular_plazo.py` | `--territorio` con su propio cómputo y sus limitaciones | El calendario bonaerense y sus asuetos no se aplican fuera de la Provincia |
| `motor/presentacion.py` y `asistente.py presentacion` | Instrucciones por órgano con su fuente, separadas del escrito | Cada instancia tiene su canal. Nunca se envía nada |
| Plantilla de análisis y regla `alcance.md` | `autoridad_acta`, `autoridad_notificacion` y `sede` | Detectar contradicciones entre documentos |
| `tests/test_cobertura.py` | Selección cruzada, lote mixto en ambos órdenes, retiro, combinaciones suficientes y con impedimento | Demostrar el aislamiento |
| `matriz_cobertura.py` y `docs/cobertura.md` | Matriz por órgano, trámite y conducta | Publicar solo lo validado y explicar las exclusiones |

### Pasos para la próxima jurisdicción

1. Investigar en fuentes oficiales el órgano, las instancias, el modo de presentar el descargo (escrito, audiencia o web), los plazos y su unidad, el calendario y las conductas. Registrar cada pasaje con su URL, artículo, fecha de consulta y texto literal en `territorios/<id>/fuentes.md`.
2. Crear el módulo con todas las combinaciones en `pendiente`. Pasar a `validado` solo lo que tenga órgano acreditado, procedimiento y canal documentados, y pruebas suficientes y con impedimento.
3. Agregar sus señales a `JURISDICTION_SIGNALS`, sus dominios a `motor/dominios.py` y su validador a `validators()`.
4. Agregar casos sintéticos a `casos.json` y a `test_cobertura.py`, incluido un lote mixto con las jurisdicciones existentes en ambos órdenes.
5. Regenerar la matriz, actualizar el inventario distribuible y comprobar el ZIP.

## Registro de partidos y órganos (Provincia, #37)

- `territorios/ar-b/partidos.json`: los 135 partidos con su código INDEC, sus variantes y sus localidades. Se regenera y se coteja con `python .agents/scripts/registro_partidos.py --generar` y `--verificar` (directorio provincial y API Georef).
- `territorios/ar-b/organos.json`: Justicia de Faltas por partido y sedes JAIT, con estado, sedes, fuentes, presentación y combinaciones suspendidas. Solo `acreditado` habilita la redacción.
- `motor/ordenanzas.py`: cotejo de normas locales por partido, conducta y fecha. Una fuente caída o un texto distinto suspende solo esa combinación (`apply_suspensions`) y se levanta al verificar.
- Mantenimiento: el responsable figura en cada registro. La próxima revisión es trimestral. Ante un cambio normativo o una comprobación fallida, suspender solo el alcance afectado (`suspendidas` del órgano o `estado` del alcance) sin tocar los expedientes previos.
