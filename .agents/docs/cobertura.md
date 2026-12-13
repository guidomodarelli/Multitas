# Matriz de cobertura territorial

Generada con `python .agents/scripts/matriz_cobertura.py`. Consulta de fuentes: 2026-12-13. Próxima revisión: 2027-03-13. Responsable: Agente, con revisión documental aprobada por el titular (issue #39).

La revisión es documental y la hizo el agente con fuentes oficiales, por decisión del titular (issue #39). No es un dictamen de un abogado matriculado. Solo se ofrece para redactar lo marcado como «validada». Lo demás admite análisis documental.

## Correspondencia de estados

| Matriz | Catálogo | Qué permite |
|---|---|---|
| validada | `validado` | Análisis, redacción, plazos con sus salvedades y seguimiento |
| en-prueba | `parcial` | Solo análisis documental |
| pendiente | `pendiente` | Solo análisis documental |
| suspendida | `suspendido` | Solo análisis documental. Los expedientes previos siguen accesibles |
| fuera-de-alcance | `pendiente`, con motivo | Solo análisis documental |

## Ciudad Autónoma de Buenos Aires (`ar-c`, versión 0.1.0)

| Órgano | Trámite | Conducta | Estado | Análisis | Redacción | Plazos | Seguimiento | Canal | Motivo |
|---|---|---|---|---|---|---|---|---|---|
| Unidad Administrativa de Control de Faltas | audiencia | estacionamiento | validada | sí | sí | fecha de control de 40 días corridos | sí | audiencia virtual (Boti) o presencial |  |
| Unidad Administrativa de Control de Faltas | audiencia | semaforo | validada | sí | sí | fecha de control de 40 días corridos | sí | audiencia virtual (Boti) o presencial |  |
| Unidad Administrativa de Control de Faltas | audiencia | velocidad | en-prueba | sí | no | no | no | — | Falta acreditar la norma de la Ciudad sobre verificación de cinemómetros. |
| Justicia Penal, Contravencional y de Faltas | juzgamiento | velocidad | fuera-de-alcance | sí | no | no | no | — | Fuera de alcance: instancia judicial con procedimiento propio (Ley 1217, Título II). |
| Justicia Penal, Contravencional y de Faltas | juzgamiento | semaforo | fuera-de-alcance | sí | no | no | no | — | Fuera de alcance: instancia judicial con procedimiento propio (Ley 1217, Título II). |
| Justicia Penal, Contravencional y de Faltas | juzgamiento | estacionamiento | fuera-de-alcance | sí | no | no | no | — | Fuera de alcance: instancia judicial con procedimiento propio (Ley 1217, Título II). |

## Provincia de Buenos Aires (`ar-b`, versión 1.1.0)

Partidos reconocidos: 135 de 135, cotejados con el directorio provincial y la API Georef. Órganos municipales: 81 validados, 11 en prueba y 43 pendientes. Conductas por órgano: velocidad, semaforo, estacionamiento, alcoholemia, vtv, celular, cinturon, documentacion, otra. Ninguna cifra equivale a cobertura integral del territorio.

### Juzgados Administrativos de Infracciones de Tránsito (provinciales)

| Sede | Estado | Partidos asignados publicados | Canal | Fuente |
|---|---|---|---|---|
| jait-azul | validada | no publicados | presencial, postal (más de 60 km), web InfraccionesBA | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| jait-bahia-blanca | validada | 14 | presencial, postal (más de 60 km), web InfraccionesBA | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| jait-dolores | validada | 13 | presencial, postal (más de 60 km), web InfraccionesBA | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| jait-chivilcoy | validada | no publicados | presencial, postal (más de 60 km), web InfraccionesBA | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| jait-la-plata | validada | 23 | presencial, postal (más de 60 km), web InfraccionesBA | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| jait-lomas-de-zamora | validada | no publicados | presencial, postal (más de 60 km), web InfraccionesBA | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| jait-mar-del-plata | validada | 5 | presencial, postal (más de 60 km), web InfraccionesBA | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| jait-general-pacheco | validada | 19 | presencial, postal (más de 60 km), web InfraccionesBA | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| jait-merlo | validada | no publicados | presencial, postal (más de 60 km), web InfraccionesBA | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |

### Justicia de Faltas por partido

| Partido (INDEC) | Órgano | Estado | Redacción | Plazos | Presentación | JAIT de la zona | Fuente o motivo |
|---|---|---|---|---|---|---|---|
| Adolfo Alsina (06007) | Justicia de Faltas de Adolfo Alsina | pendiente | no | no | consultar notificación | no publicado | https://www.adolfoalsina.gov.ar/renovacion-de-licencia-de-conducir/ |
| Adolfo Gonzales Chaves (06014) | Justicia de Faltas de Adolfo Gonzales Chaves | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-bahia-blanca | https://gonzaleschaves.gob.ar/gobierno/ |
| Alberti (06021) | Justicia de Faltas de Alberti | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: El sitio oficial actual (alberti.gov.ar, contacto y gobierno) no menciona el Juzgado de Faltas; la página 'publicaciones-de-ley' devuelve 404. |
| Almirante Brown (06028) | Justicia de Faltas de Almirante Brown | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://www.brown.gob.ar/tramites/tribunal-de-faltas/ |
| Avellaneda (06035) | Justicia de Faltas de Avellaneda | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-la-plata | https://www.mda.gob.ar |
| Ayacucho (06042) | Justicia de Faltas de Ayacucho | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-mar-del-plata | https://www.ayacucho.gob.ar/?q=juzgado-faltas |
| Azul (06049) | Justicia de Faltas de Azul | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: azuldigital.gob.ar redirige a azul.gob.ar; ni el sitio, ni su sitemap, ni la búsqueda interna ('juzgado de faltas') devuelven una página de faltas o juzgados. |
| Bahía Blanca (06056) | Justicia de Faltas de Bahía Blanca | en-prueba | no | no | consultar notificación | jait-bahia-blanca | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Balcarce (06063) | Justicia de Faltas de Balcarce | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-mar-del-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Baradero (06070) | Justicia de Faltas de Baradero | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Arrecifes (06077) | Justicia de Faltas de Arrecifes | pendiente | no | no | consultar notificación | no publicado | https://arrecifes.gob.ar/category/transito/ |
| Benito Juárez (06084) | Justicia de Faltas de Benito Juárez | pendiente | no | no | consultar notificación | no publicado | https://jfaltas.benitojuarez.gov.ar/ |
| Berazategui (06091) | Justicia de Faltas de Berazategui | en-prueba | no | no | consultar notificación | jait-la-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Berisso (06098) | Justicia de Faltas de Berisso | pendiente | no | no | consultar notificación | jait-la-plata | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Sitio berisso.gov.ar / berisso.gob.ar no resuelve (DNS) desde la máquina de consulta; no se pudo leer una página oficial. |
| Bolívar (06105) | Justicia de Faltas de Bolívar | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Bragado (06112) | Justicia de Faltas de Bragado | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | no publicado | https://www.bragado.gov.ar/juzgado-de-faltas/ |
| Brandsen (06119) | Justicia de Faltas de Brandsen | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Campana (06126) | Justicia de Faltas de Campana | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Cañuelas (06134) | Justicia de Faltas de Cañuelas | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Capitán Sarmiento (06140) | Justicia de Faltas de Capitán Sarmiento | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: El sitio oficial no publica página de faltas en las páginas leídas; sin dato de Juzgado de Faltas. |
| Carlos Casares (06147) | Justicia de Faltas de Carlos Casares | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: El sitio oficial lista 'JUZGADO DE FALTAS (02395) 45-3350' en teléfonos útiles, sin domicilio. |
| Carlos Tejedor (06154) | Justicia de Faltas de Carlos Tejedor | pendiente | no | no | consultar notificación | no publicado | https://carlostejedor.gob.ar/gabinete/ |
| Carmen de Areco (06161) | Justicia de Faltas de Carmen de Areco | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Castelli (06168) | Justicia de Faltas de Castelli | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-dolores | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Colón (06175) | Justicia de Faltas de Colón | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Coronel de Marina Leonardo Rosales (06182) | Justicia de Faltas de Coronel de Marina Leonardo Rosales | pendiente | no | no | consultar notificación | jait-bahia-blanca | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: El sitio rosalesmunicipio.gob.ar no resuelve (DNS) desde la máquina de consulta. |
| Coronel Dorrego (06189) | Justicia de Faltas de Coronel Dorrego | pendiente | no | no | consultar notificación | jait-bahia-blanca | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: El sitio oficial (dorrego.gob.ar) no publica página de Juzgado de Faltas en las páginas leídas ni en la búsqueda. |
| Coronel Pringles (06196) | Justicia de Faltas de Coronel Pringles | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-bahia-blanca | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Coronel Suárez (06203) | Justicia de Faltas de Coronel Suárez | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-bahia-blanca | https://www.coronelsuarez.gob.ar/telefono/ |
| Chacabuco (06210) | Justicia de Faltas de Chacabuco | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Chascomús (06218) | Justicia de Faltas de Chascomús | en-prueba | no | no | sí | jait-dolores | https://www.chascomus.gob.ar/digital/nota/6843/canales-de-acceso-para-realizar-consultas-en-el-juzgado-de-faltas.html |
| Chivilcoy (06224) | Justicia de Faltas de Chivilcoy | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://chivilcoy.gov.ar/secretaria-de-gobierno/ |
| Daireaux (06231) | Justicia de Faltas de Daireaux | pendiente | no | no | consultar notificación | no publicado | https://daireaux.gob.ar/gestion/organigrama/ |
| Dolores (06238) | Justicia de Faltas de Dolores | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-dolores | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Ensenada (06245) | Justicia de Faltas de Ensenada | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-la-plata | https://www.ensenada.gov.ar/secretaria-de-gobierno/ |
| Escobar (06252) | Justicia de Faltas de Escobar | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Esteban Echeverría (06260) | Justicia de Faltas de Esteban Echeverría | pendiente | no | no | consultar notificación | jait-la-plata | https://www.estebanecheverria.gob.ar/secretaria-de-hacienda/ |
| Exaltación de la Cruz (06266) | Justicia de Faltas de Exaltación de la Cruz | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Ezeiza (06270) | Justicia de Faltas de Ezeiza | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-la-plata | https://www.ezeiza.gob.ar/juzgados.php |
| Florencio Varela (06274) | Justicia de Faltas de Florencio Varela | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Florentino Ameghino (06277) | Justicia de Faltas de Florentino Ameghino | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Sin página ni dato de Juzgado de Faltas en el sitio oficial (contacto: 9 de Julio Nº 668 es la Municipalidad). |
| General Alvarado (06280) | Justicia de Faltas de General Alvarado | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-mar-del-plata | https://mga.gov.ar/areas-municipales/ |
| General Alvear (06287) | Justicia de Faltas de General Alvear | pendiente | no | no | consultar notificación | no publicado | https://munialvear.gov.ar/telefonos-utiles/ |
| General Arenales (06294) | Justicia de Faltas de General Arenales | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: El sitio oficial no publica dato de Juzgado de Faltas en las páginas leídas. |
| General Belgrano (06301) | Justicia de Faltas de General Belgrano | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-dolores | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| General Guido (06308) | Justicia de Faltas de General Guido | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-dolores | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| General Juan Madariaga (06315) | Justicia de Faltas de General Juan Madariaga | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-dolores | https://www.madariaga.gob.ar/contacto/direcciones_telefonos |
| General La Madrid (06322) | Justicia de Faltas de General La Madrid | pendiente | no | no | consultar notificación | no publicado | https://www.lamadrid.gob.ar/juzgado-de-faltas/ |
| General Las Heras (06329) | Justicia de Faltas de General Las Heras | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| General Lavalle (06336) | Justicia de Faltas de General Lavalle | pendiente | no | no | consultar notificación | jait-dolores | https://www.generallavalle.gob.ar/nota/informacion-importante-como-y-donde-hacer-reclamos-por-multas-2024-07-18-13-06-32 |
| General Paz (06343) | Justicia de Faltas de General Paz | pendiente | no | no | consultar notificación | jait-la-plata | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: generalpaz.gob.ar corresponde a Estación General Paz (Córdoba) y responde 403/otra localidad; no se encontró sitio oficial del partido de General Paz (Ranchos). |
| General Pinto (06351) | Justicia de Faltas de General Pinto | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: El sitio indicado (mardelplata.gov.ar) corresponde a Mar del Plata, no a General Pinto; no se encontró sitio oficial del partido. |
| General Pueyrredón (06357) | Justicia de Faltas de General Pueyrredón | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-mar-del-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| General Rodríguez (06364) | Justicia de Faltas de General Rodríguez | pendiente | no | no | consultar notificación | jait-general-pacheco | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: El sitio oficial no publica dato de Juzgado de Faltas en las páginas leídas (contacto: 2 de Abril 756 es la Municipalidad). |
| General San Martín (06371) | Justicia de Faltas de General San Martín | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| General Viamonte (06385) | Justicia de Faltas de General Viamonte | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | no publicado | https://www.generalviamonte.gob.ar/juzgadodefaltas |
| General Villegas (06392) | Justicia de Faltas de General Villegas | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Guaminí (06399) | Justicia de Faltas de Guaminí | pendiente | no | no | consultar notificación | no publicado | https://guamini.gob.ar/municipalidad/organigrama/ |
| Hipólito Yrigoyen (06406) | Justicia de Faltas de Hipólito Yrigoyen | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | no publicado | https://www.hipolitoyrigoyen.gob.ar/?q=contacto |
| Hurlingham (06408) | Justicia de Faltas de Hurlingham | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Ituzaingó (06410) | Justicia de Faltas de Ituzaingó | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| José C. Paz (06412) | Justicia de Faltas de José C. Paz | en-prueba | no | no | consultar notificación | jait-general-pacheco | https://josecpaz.gob.ar/1-jornada-de-capacitacion-a-nuevos-inspectores-de-transito/ |
| Junín (06413) | Justicia de Faltas de Junín | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| La Costa (06420) | Justicia de Faltas de La Costa | en-prueba | no | no | consultar notificación | jait-dolores | https://lacosta.gob.ar/habilitacionescomerciales/ |
| La Matanza (06427) | Justicia de Faltas de La Matanza | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Lanús (06434) | Justicia de Faltas de Lanús | en-prueba | no | no | sí | jait-la-plata | https://tramitesweb.lanus.gob.ar/tramites/181/ampliacion-licencia-de-conducir |
| La Plata (06441) | Justicia de Faltas de La Plata | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Laprida (06448) | Justicia de Faltas de Laprida | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | no publicado | https://laprida.gov.ar/contenido/estructura_organica |
| Las Flores (06455) | Justicia de Faltas de Las Flores | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | no publicado | https://lasflores.gob.ar/llms.txt |
| Leandro N. Alem (06462) | Justicia de Faltas de Leandro N. Alem | en-prueba | no | no | consultar notificación | no publicado | https://municipioalem.gob.ar/?q=content/se-oficializo-el-cambio-edificio-del-juzgado-faltas-municipal |
| Lezama (06466) | Justicia de Faltas de Lezama | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Lincoln (06469) | Justicia de Faltas de Lincoln | pendiente | no | no | consultar notificación | no publicado | https://www.lincoln.gob.ar/ |
| Lobería (06476) | Justicia de Faltas de Lobería | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://www.loberia.gov.ar/?q=content%2Fcitaciones-del-juzgado-faltas |
| Lobos (06483) | Justicia de Faltas de Lobos | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-la-plata | https://www.lobos.gob.ar/telefonosUtil |
| Lomas de Zamora (06490) | Justicia de Faltas de Lomas de Zamora | pendiente | no | no | consultar notificación | jait-la-plata | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Guía de trámites enlazada desde lomasdezamora.gov.ar (subdominio eregulations.org, no del dominio municipal); tel 2073-6937 / 2073-4395 |
| Luján (06497) | Justicia de Faltas de Luján | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Magdalena (06505) | Justicia de Faltas de Magdalena | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-la-plata | https://magdalena.gob.ar/guia-de-tramites-y-servicios/juzgado-de-faltas/ |
| Maipú (06511) | Justicia de Faltas de Maipú | pendiente | no | no | consultar notificación | jait-dolores | https://maipu.gob.ar/ |
| Malvinas Argentinas (06515) | Justicia de Faltas de Malvinas Argentinas | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Mar Chiquita (06518) | Justicia de Faltas de Mar Chiquita | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-mar-del-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Marcos Paz (06525) | Justicia de Faltas de Marcos Paz | en-prueba | no | no | sí | jait-general-pacheco | https://www.marcospaz.gov.ar/municipio2/municipio-columna-1/%C3%A1reas-de-trabajo/item/116-justicia-de-faltas.html |
| Mercedes (06532) | Justicia de Faltas de Mercedes | pendiente | no | no | consultar notificación | no publicado | https://nw.mercedes.gob.ar/info/organigrama |
| Merlo (06539) | Justicia de Faltas de Merlo | en-prueba | no | no | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Monte (06547) | Justicia de Faltas de Monte | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Monte Hermoso (06553) | Justicia de Faltas de Monte Hermoso | en-prueba | no | no | consultar notificación | jait-bahia-blanca | https://saucegrande.montehermoso.gov.ar/index.php/2020/02/12/nuevas-oficinas-de-atencion-para-gestionar-licencias-de-conducir-y-por-infracciones-de-transito/ |
| Moreno (06560) | Justicia de Faltas de Moreno | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Morón (06568) | Justicia de Faltas de Morón | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Navarro (06574) | Justicia de Faltas de Navarro | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Necochea (06581) | Justicia de Faltas de Necochea | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://necochea.gov.ar/el-juzgado-de-faltas-no-1-ya-funciona-en-su-nueva-oficina-de-av-59-entre-54-y-56/ |
| 9 de Julio (06588) | Justicia de Faltas de 9 de Julio | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Olavarría (06595) | Justicia de Faltas de Olavarría | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Patagones (06602) | Justicia de Faltas de Patagones | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-bahia-blanca | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Pehuajó (06609) | Justicia de Faltas de Pehuajó | pendiente | no | no | consultar notificación | no publicado | https://www.pehuajo.gba.gob.ar/telefonos.html |
| Pellegrini (06616) | Justicia de Faltas de Pellegrini | pendiente | no | no | consultar notificación | jait-bahia-blanca | https://pellegrini.gov.ar/ |
| Pergamino (06623) | Justicia de Faltas de Pergamino | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Pila (06630) | Justicia de Faltas de Pila | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-dolores | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Pilar (06638) | Justicia de Faltas de Pilar | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://www.pilar.gov.ar/wp-content/uploads/2022/03/Ubicacion-Dependencias-Municipales.pdf |
| Pinamar (06644) | Justicia de Faltas de Pinamar | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-dolores | https://pinamar.gob.ar/retiro-de-vehiculos/ |
| Presidente Perón (06648) | Justicia de Faltas de Presidente Perón | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Puán (06651) | Justicia de Faltas de Puán | pendiente | no | no | consultar notificación | jait-bahia-blanca | https://www.puan.gob.ar/ |
| Punta Indio (06655) | Justicia de Faltas de Punta Indio | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://puntaindio.gov.ar/pages/licencias/paciente.php |
| Quilmes (06658) | Justicia de Faltas de Quilmes | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-la-plata | https://www.quilmes.gov.ar |
| Ramallo (06665) | Justicia de Faltas de Ramallo | pendiente | no | no | consultar notificación | no publicado | https://www.ramallo.gob.ar |
| Rauch (06672) | Justicia de Faltas de Rauch | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Domicilio tomado de la lista de teléfonos útiles |
| Rivadavia (06679) | Justicia de Faltas de Rivadavia | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Sitio con consultas por ?q=; no se halló publicación de Juzgado de Faltas ni domicilio |
| Rojas (06686) | Justicia de Faltas de Rojas | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Roque Pérez (06693) | Justicia de Faltas de Roque Pérez | pendiente | no | no | consultar notificación | jait-la-plata | https://roqueperez.gob.ar/contacto |
| Saavedra (06700) | Justicia de Faltas de Saavedra | pendiente | no | no | consultar notificación | jait-bahia-blanca | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Sitio institucional con respuesta mínima; sin datos. HCD (hcd.saavedra.gov.ar) menciona ordenanza de creación del Juzgado Municipal de Faltas, sin domicilio leído |
| Saladillo (06707) | Justicia de Faltas de Saladillo | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Salto (06714) | Justicia de Faltas de Salto | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Salliqueló (06721) | Justicia de Faltas de Salliqueló | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Existencia acreditada; domicilio no publicado en la página leída |
| San Andrés de Giles (06728) | Justicia de Faltas de San Andrés de Giles | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| San Antonio de Areco (06735) | Justicia de Faltas de San Antonio de Areco | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| San Cayetano (06742) | Justicia de Faltas de San Cayetano | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Sitio sin contenido accesible por curl (respuesta vacía); no verificado |
| San Fernando (06749) | Justicia de Faltas de San Fernando | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-general-pacheco | https://www.sanfernando.gob.ar/municipio/secretarias/secretaria-de-gobierno/juzgado-de-faltas |
| San Isidro (06756) | Justicia de Faltas de San Isidro | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| San Miguel (06760) | Justicia de Faltas de San Miguel | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| San Nicolás (06763) | Justicia de Faltas de San Nicolás | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| San Pedro (06770) | Justicia de Faltas de San Pedro | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| San Vicente (06778) | Justicia de Faltas de San Vicente | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-la-plata | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Suipacha (06784) | Justicia de Faltas de Suipacha | pendiente | no | no | consultar notificación | no publicado | https://suipacha.gob.ar/nomina-de-autoridades/ |
| Tandil (06791) | Justicia de Faltas de Tandil | en-prueba | no | no | consultar notificación | no publicado | El sitio municipal registra los Juzgados de Faltas N° 1 y 2, pero no su sede. |
| Tapalqué (06798) | Justicia de Faltas de Tapalqué | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Existencia y contacto acreditados; sin domicilio publicado |
| Tigre (06805) | Justicia de Faltas de Tigre | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Tordillo (06812) | Justicia de Faltas de Tordillo | pendiente | no | no | consultar notificación | jait-dolores | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Sitio sin contenido accesible por curl; no verificado |
| Tornquist (06819) | Justicia de Faltas de Tornquist | pendiente | no | no | consultar notificación | jait-bahia-blanca | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Existencia mencionada; sin domicilio publicado (municipio: Sarmiento 53) |
| Trenque Lauquen (06826) | Justicia de Faltas de Trenque Lauquen | pendiente | no | no | consultar notificación | no publicado | https://www.trenquelauquen.gov.ar/autoridades/ |
| Tres Arroyos (06833) | Justicia de Faltas de Tres Arroyos | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-bahia-blanca | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Tres de Febrero (06840) | Justicia de Faltas de Tres de Febrero | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Tres Lomas (06847) | Justicia de Faltas de Tres Lomas | pendiente | no | no | consultar notificación | no publicado | Falta acreditar en una fuente oficial la creación y la sede del Juzgado de Faltas. Donde no se creó, juzga el Intendente (DL 8751/77, art. 19). Búsqueda del 2026-12-13: Sin publicación de Juzgado de Faltas con domicilio en el sitio oficial (municipio: Rivadavia 149) |
| 25 de Mayo (06854) | Justicia de Faltas de 25 de Mayo | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | no publicado | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Vicente López (06861) | Justicia de Faltas de Vicente López | validada | sí | feriados nacionales; sin asuetos municipales registrados | sí | jait-general-pacheco | https://www.vicentelopez.gov.ar/tramite/consulta-de-infracciones-de-transito/ |
| Villa Gesell (06868) | Justicia de Faltas de Villa Gesell | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-dolores | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |
| Villarino (06875) | Justicia de Faltas de Villarino | pendiente | no | no | consultar notificación | jait-bahia-blanca | https://www.villarino.gob.ar/ddjj-funcionarios/ |
| Zárate (06882) | Justicia de Faltas de Zárate | validada | sí | feriados nacionales; sin asuetos municipales registrados | consultar notificación | jait-general-pacheco | https://infraccionesba.gba.gob.ar/ubicacion-juzgado |

## Exclusiones explícitas

- Ciudad: velocidad queda **en prueba** por falta de una norma local de verificación de cinemómetros. La Justicia Penal, Contravencional y de Faltas está **fuera de alcance**.
- Provincia: los partidos con órgano pendiente o en prueba solo admiten análisis documental hasta acreditar su Justicia de Faltas en una fuente oficial (DL 8751/77, art. 19).
- Provincia: no hay ordenanzas municipales registradas como verificadas. Las defensas que dependan de una norma local se citan solo después del cotejo de `motor/ordenanzas.py`.
- Provincia: los vencimientos municipales no incluyen asuetos locales, que no están registrados. Informarlos como salvedad.
