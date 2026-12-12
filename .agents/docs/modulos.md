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
