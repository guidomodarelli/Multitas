# Traspaso para implementar CABA y Provincia de Buenos Aires

## Encargo para el próximo modelo

Implementá primero la [#9 · CABA](https://github.com/guidomodarelli/Redaccion-de-actas/issues/9) y después la [#10 · Provincia de Buenos Aires](https://github.com/guidomodarelli/Redaccion-de-actas/issues/10), incluida su [subissue #37 · cobertura municipal](https://github.com/guidomodarelli/Redaccion-de-actas/issues/37). Entregá código, datos verificados, documentación, pruebas reproducibles, PR y evidencia en GitHub. Continuá con el trabajo independiente si una combinación requiere revisión externa.

Las tres issues están abiertas. Pertenecen a la [épica territorial #15](https://github.com/guidomodarelli/Redaccion-de-actas/issues/15), dentro de la [hoja de ruta #16](https://github.com/guidomodarelli/Redaccion-de-actas/issues/16). El alcance de este encargo termina en CABA y PBA. La [#14](https://github.com/guidomodarelli/Redaccion-de-actas/issues/14) quedó cerrada. La tienda y la entrega comercial de #8 están a cargo del titular.

## Punto de partida · 13/12/2026

- Base revisada en `master`: [f9a6fab](https://github.com/guidomodarelli/Redaccion-de-actas/commit/f9a6fab4d7763c58a62a20b71321d98649dab79b), [PR #36](https://github.com/guidomodarelli/Redaccion-de-actas/pull/36). El usuario llama al producto **Multita**. El ZIP y el código aún usan **Margen 2.0.2**. No cambies la marca como parte de estas issues.
- El cliente descomprime el ZIP, abre la carpeta en Claude Code o Codex y escribe «Prepará todo lo necesario para empezar». Todo el trabajo se pide por chat. Conservá este recorrido, la separación entre proyecto y datos, las correcciones, las aprobaciones y la exportación a pedido.
- Solo existe [ar-b](.agents/territorios/ar-b/modulo.json), versión 1.0.0, estado `compatible`. Mantiene el flujo bonaerense de juzgados administrativos provinciales y municipales. La validación integral por partido sigue pendiente. CABA carece de módulo habilitado.
- **Privacidad.** Al revisar, el repositorio era público y contenía expedientes en `juzgados/`. Trabajá con copias aisladas y documentos sintéticos. Nunca adjuntes originales, datos personales, historiales, claves ni rutas personales a commits, issues, PR, registros de CI o al ZIP. No modifiques expedientes existentes ni hagas migraciones en bloque.

## Antes de cambiar código

1. Leé [AGENTS.md](AGENTS.md), todas las reglas de [.agents/rules](.agents/rules), el [registro de decisiones](.agents/decisiones.md), el [contrato de módulos](.agents/docs/modulos.md) y las skills pertinentes. Respetá la paridad entre los dos agentes. Verificá el árbol de trabajo y la versión integrada.
2. Volvé a consultar el cuerpo completo, comentarios, descendientes y dependencias de #9, #10, #37 y los criterios comunes de #15. Al redactar este traspaso había 20 casillas en #9, 20 en #10 y 15 tareas más 9 escenarios en #37. GitHub es la referencia si cambian.
3. Prepará una matriz de trabajo por requisito con estado, prueba, resultado y enlace permanente. Reproducí los problemas antes de corregirlos. Estos comandos son para el modelo desde la raíz con el entorno del proyecto.

```bash
git status -sb
gh issue view 9 --comments
gh issue view 10 --comments
gh issue view 37 --comments
gh api repos/guidomodarelli/Redaccion-de-actas/issues/10/sub_issues
python -m unittest discover -s .agents/tests -p test_territories.py -v
python -c "import sys; sys.path.insert(0,'.agents/scripts'); from motor.territories import catalog,coverage; print(coverage(catalog(),'ar-b','faltas','velocidad','Municipio inventado'))"
```

## Primero, #9 · CABA

**Primera prueba de regresión.** Prepará un expediente sintético de Ciudad con titular domiciliado en Provincia y otro con los datos invertidos. Sumá uno que solo diga «Buenos Aires». La decisión debe seguir al órgano y al procedimiento documentados. Ante información insuficiente o contradictoria, conservar el original, limitar el análisis y pedir juntas las aclaraciones documentales indispensables. No pedirle al usuario que elija el régimen jurídico, el calendario o una opción técnica.

- Revisá [territories.py](.agents/scripts/motor/territories.py), en especial `catalog()`, `coverage()` y `select()`, y la orden `asistente.py alcance`. Contrastá emisor, órgano de juzgamiento, trámite, conducta, página y evidencia. Registrá la selección, el módulo y su versión en el análisis.
- Creá un módulo propio de Ciudad inicialmente pendiente. El identificador propuesto es `ar-c`, sujeto al contrato del proyecto. Investigá las autoridades, instancias, comparecencia, admisión de escritos y canales oficiales. Evaluá por separado velocidad, semáforo y estacionamiento. Documentá qué combinaciones quedan excluidas y por qué. Probá dos procedimientos de una misma conducta.
- **Un JSON nuevo no alcanza.** [formal_check()](.agents/scripts/verificar_escritos.py) rechaza todo módulo distinto de `PBA` y el camino histórico usa `check_pba()`. Incorporá un validador de Ciudad con selección explícita y segura. Conservá la lectura histórica de PBA y probá que un caso nuevo incompleto no caiga en ese camino. Revisá los patrones de [paths.py](.agents/scripts/motor/paths.py), los dominios oficiales de [strategy.py](.agents/scripts/motor/strategy.py), los controles de revisión y exportación, las reglas y las plantillas.
- Separá fuentes, calendarios, cómputos, defensas, prueba técnica, destinatario, petitorio y cierre. Evitá heredar reglas bonaerenses por omisión. Si falta cobertura, explicá qué parte se puede analizar sin emitir un escrito listo ni un vencimiento local.
- Antes de pasar a B2, documentá los cambios necesarios para agregar otra jurisdicción. Dejá pruebas que demuestren el aislamiento con un lote CABA/PBA procesado en los dos órdenes.

## Después, #10 y #37 · Provincia de Buenos Aires

**Error reproducido.** La última orden del bloque anterior devuelve `status='compatible'` y `available=True`. En `coverage()`, la expresión `scope.get("municipio", municipality) == municipality` acepta cualquier nombre cuando falta el filtro local. Tampoco alcanza con agregar filas específicas sobre la genérica, porque dos coincidencias devuelven cobertura parcial.

1. Escribí un test que exija `available=False` para el nombre inventado. Diferenciá partido reconocido, competencia documentada y procedimiento habilitado. Conservá los circuitos provinciales que no requieran municipio. Probá un mismo lugar con juzgado municipal y provincial.
2. Construí un registro trazable de los 135 partidos y sus autoridades a partir del [directorio oficial provincial](https://www.gba.gob.ar/municipios/) y fuentes oficiales de cada organismo. Registrá identificadores, variantes, localidades, vigencias y ambigüedades. Probá Mar del Plata y General Pueyrredón. La localidad sola no determina la competencia.
3. Verificá automáticamente las ordenanzas por partido, conducta y fecha. Contrastá cambios históricos, derogaciones y fuentes inaccesibles. Cubrí cinemómetros, señalización y registros con resultados favorables y adversos. Suspendé solo las combinaciones afectadas.
4. Revisá [asuetos-pba.json](.agents/skills/calcular-plazos/references/asuetos-pba.json) y [calcular_plazo.py](.agents/skills/calcular-plazos/scripts/calcular_plazo.py). El único asueto local registrado en la base es el 19/11/2026 del JAIT de La Plata. Probá dos sedes con la misma fecha inicial y calendarios diferentes. Usá la misma sede en ambos tramos. Conservá hipótesis y controles preventivos separados de vencimientos confirmados.
5. Documentá por órgano canales, firma, adjuntos, formatos, horarios y constancias. Separá instrucciones de presentación y escrito. Nunca enviar ni presentar automáticamente. Conservá expedientes históricos sin análisis y pedidos de solo análisis.
6. Parametrizá las pruebas por partido. Adjuntá la matriz de #37 con cobertura y exclusiones explícitas. Cerrá #37 antes de #10 si toda su evidencia está completa.

## Condiciones comunes de habilitación

- Para cada combinación registrá territorio, emisor, órgano, trámite, conducta, canal y estado. Diferenciá análisis documental, redacción, plazos y seguimiento. Mapeá los estados de la matriz a los permitidos por el catálogo. La mera existencia de un municipio o una plantilla no acredita cobertura.
- Verificá fuentes oficiales y vigencia temporal. Registrá organismo, norma, artículo e inciso, enlace al pasaje, fecha de consulta, responsable de revisión y próxima revisión. Cubrí notificación, hecho disparador, días hábiles o corridos, excepciones, prescripción, descuentos, efectos del pago, recursos y presentación. Usá solo jurisprudencia oficial.
- Por combinación ofrecida, probá un expediente suficiente y uno con impedimento crítico. Incluí fecha límite, otra jurisdicción, fuente indisponible, contradicción y retiro del alcance. Asegurá acceso a expedientes previos sin habilitar reglas retiradas.
- **#9 y #10 exigen revisión jurídica local.** Hace falta una pauta revisada por una persona con conocimiento jurídico de la jurisdicción y constancia de esa revisión. Las aceptaciones anteriores de #6 y #7 fueron específicas de esas issues. No las extiendas. Si falta evidencia, mantené pendiente la habilitación correspondiente y avanzá con lo demás.
- Probá el recorrido completo en Claude Code y Codex con datos sintéticos. Incluí aclaración, análisis, descargo, revisión, corrección, pedido directo de PDF y registro de resolución. [recorrido.py](.agents/tests/recorrido.py) comprueba herramientas sin invocar modelos. Identificá por separado los resultados de scripts, chats reales y revisiones humanas.

## Pruebas, entrega y seguimiento

- Empezá por [test_territories.py](.agents/tests/test_territories.py), [test_calcular_plazo.py](.agents/tests/test_calcular_plazo.py), [test_delivery.py](.agents/tests/test_delivery.py), [test_flow.py](.agents/tests/test_flow.py) y [test_proyecto_zip.py](.agents/tests/test_proyecto_zip.py). Actualizá las pruebas afectadas y ejecutá la suite completa.
- Si cambiás las skills, sincronizá sus entradas de Claude Code. Si cambiás recursos distribuidos, revisá sus orígenes y actualizá las huellas correspondientes en [proyecto.json](.agents/distribucion/proyecto.json) y, cuando corresponda, [archivos.json](.agents/distribucion/archivos.json). Comprobá la inclusión efectiva de los módulos en el ZIP y su funcionamiento tras descomprimir. Seguí el [manual de distribución](.agents/docs/distribucion.md). No empaquetes este traspaso.
- Conservá el flujo de Windows 11 con PowerShell en su configuración predeterminada y los ensayos en Mac Intel y Apple Silicon. La VM de Windows debe conservarse. Usá una copia para ensayos según la [guía local](.agents/docs/windows-desde-linux.md). Referencias de la base anterior: [ZIP y transición](https://github.com/guidomodarelli/Redaccion-de-actas/actions/runs/49071406376) y [regresión nativa](https://github.com/guidomodarelli/Redaccion-de-actas/actions/runs/49071431040). Ejecutá Actions únicamente sin cargos.
- Hacé commits y PR en español según el proyecto, vinculados en Development a las issues correspondientes, sin cierre automático prematuro. Mantené actualizada cada casilla y cada fila con versión, entorno, pasos, resultado y enlace permanente. Revisá los comentarios de los PR y corregí los hallazgos. Antes de cerrar, volvé a consultar GitHub y revisá también los requisitos en prosa y los descendientes.

```bash
python .agents/scripts/sincronizar_skills.py --verificar
python .agents/scripts/verificar_paridad.py
python .agents/scripts/verificar_rutas.py
python -m unittest discover -s .agents/tests
```

Al finalizar, informá por issue qué cambió, qué pruebas pasaron, qué se omitió y por qué, qué queda pendiente, y los enlaces a PR y evidencias. No anuncies cobertura comercial ni modifiques la tienda.
