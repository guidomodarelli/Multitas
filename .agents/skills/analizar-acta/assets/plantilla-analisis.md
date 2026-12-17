---
esquema: 1
acta:
titular:
dni:
dominio:
territorio:                       # ar-b (Provincia) o ar-c (Ciudad), según el órgano documentado, nunca el domicilio
municipio:                        # partido del órgano municipal; vacío en circuitos provinciales o de la Ciudad
autoridad:                        # faltas | jait | uacf | pcyf
autoridad_acta:                   # código del órgano que indica el acta: faltas | jait | uacf | pcyf
autoridad_notificacion:           # código del órgano que indica la notificación: faltas | jait | uacf | pcyf
sede:                             # identificador del órgano (jait-la-plata, uacf-caba); faltas lo toma del partido
emisor:
juzgado:
documento_competencia:
pagina_competencia:
evidencia_competencia:
conflicto_competencia:
conflicto_normativo:
procedimiento: descargo
alcance: descargo
etapa: recibido
estado: en-preparacion            # en-preparacion | presentado | resuelto | archivado
tipo_infraccion:  # conductas del módulo separadas por comas
fecha_hecho: <AAAA-MM-DD>
fecha_emision:
fecha_despacho:
fecha_cupon:
fecha_presentacion:
fecha_resolucion:
fecha_notificacion_resolucion:
vencimiento_recurso:
fecha_notificacion:               # AAAA-MM-DD de la notificación fehaciente; vacío si no consta
vencimiento_pago_voluntario:      # calculado con la skill calcular-plazos; vacío si falta la notificación
vencimiento_descargo:
observaciones: <qué falta y primera fecha de control si hay escenarios alternativos, o vacío>
---

# Análisis previo y notas internas — NO PRESENTAR

**Acta N° <N° de acta> · Causa <N° de causa>**

> **Advertencia:** <solo si el acta no coincide con lo que anticipó el usuario: tipo de infracción, juzgado, etc. Si coincide, borrar este bloque.>

## 1. Datos del acta

| Dato | Valor según acta / notificación |
|---|---|
| N° de acta / causa | |
| Fecha y hora del hecho | |
| Lugar | |
| Dominio / vehículo | |
| Conductor | |
| "Infractor" consignado | |
| Titular registral | |
| Licencia / categoría / otorgante | |
| Infracción (nomenclador y Ley 24.449) | |
| Datos de la medición | <velocidad registrada, límite y diferencia; o tiempos de luz roja y amarilla y lo que muestran las imágenes> |
| Equipo (marca, modelo, serie) | |
| Homologación / autorización | |
| Verificación primitiva / periódica | |
| Autoridad constatante (nombre, cargo, legajo) | |
| Firma | |
| Fecha de emisión | |
| Notificación (medio y fecha de recepción) | |
| Multa | |
| Juzgado | |
| Plazos (pago voluntario y descargo) | |

### Fuente y motivo de cada fecha conocida

<Identificar los supuestos alternativos por separado. Dejar vacío el vencimiento incierto del bloque inicial, indicar la salvedad en observaciones y conservar las fechas ya verificadas.>

| Campo | Documento y página o norma y cálculo | Motivo |
|---|---|---|
| | | |

### Notificaciones en la etapa del descargo

<Registrar una fila por actuación. Distinguir noticia informal, diligencia acreditada y comparecencia. Si una fecha del DVE queda en discusión, anotar aquí sus hipótesis y dejar vacío el campo confirmado en el seguimiento.>

| Actuación y medio | Acta, destinatario, domicilio y contenido | Documento/página e identificador común | Despacho o disponibilidad | Entrega, receptor o perfeccionamiento | Resultado, perjuicio concreto y oportunidad efectivamente ejercida |
|---|---|---|---|---|---|
| Aviso inicial | | | | | |
| Emplazamiento para descargo, si corresponde | | | | | |

Para DVE registrar alta, instrumento íntegro y destinatario, disponibilidad, fecha que informa el sistema, fecha calculada, calendario y, si corresponde, prueba del inicio y rehabilitación de la caída. Identificar aparte el correo de cortesía.

### Cotejo del acta y sus anexos

| Control | Documento, página y campo exacto (original, copia o ampliación) | Resultado y efecto en la defensa |
|---|---|---|
| Medición y circunstancias | | |
| Atribución del evento | | |
| Identidad y datos esenciales | | |
| Equipo | | |
| Imagen y dominio | | |
| Operador | | |
| Autoridad y firma | | |
| Figura imputada | | |
| Coherencia entre piezas | | |

### Titularidad, custodia y conductor a la fecha del hecho

| Dominio y fecha del hecho | Imputado, titular histórico y titular actual | Transferencia, denuncia de venta o custodia | Conductor y respaldo de la identificación | Documento/página, personería si aplica y efecto |
|---|---|---|---|---|
| | | | | |

### Atribución fotográfica por cargo

| Cargo y evento | Archivo/página y cuadro original, recorte y hora | Carril, zona o línea de detención | Vehículo, dominio o fase y posición | Resultado, limitación y cotejo útil |
|---|---|---|---|---|
| | | | | |

### Congruencia entre conducta, figura y unidades fijas

| Cargo y conducta literal | Qué acredita la prueba | Norma, inciso, anexo y escala aplicable al hecho | UF imputadas y documento · pesos, cupón, gastos y beneficio por separado | Diferencia documentada y efecto |
|---|---|---|---|---|
| | | | | |

## 2. Vicios detectados (de más fuerte a más débil)

1. **<Vicio>:** <dato concreto del acta> (<norma verificada>).

**Argumentos descartados por la verificación:**
- *<Argumento>:* <qué dice la norma y por qué no aplica>.

### Matriz interna por cargo

<Una fila por argumento, incluidos los descartados. Distinguir hecho documentado, manifestación del interesado, ausencia en la copia e hipótesis. Si se redacta, mantener los mismos identificadores en la segunda revisión.>

| Cargo y ficha | Planteo | Hecho y página | Prueba y fuente | Evidencia adversa y objeción | Solidez y motivo | Decisión | Apartado y pedido |
|---|---|---|---|---|---|---|---|
| | | | | | | | |

## 3. Notas para el presentante

<Máximo 10 viñetas: plazo para presentar, qué completar, qué documentación adjuntar, riesgos de algún argumento, domicilio constituido o patrocinio si conviene (nunca dentro del escrito).>

1. **Plazo:** …

## 4. Fuentes normativas verificadas

| Norma | Artículos usados | Fuente oficial |
|---|---|---|
| | | |

Consulta realizada el <fecha>.
