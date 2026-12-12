# Operar la tienda de ensayo

El canal es local, con proveedor simulado y buzón en disco. No se conecta a bancos, adquirentes, servicios de correo ni redes de publicidad. Los pagos, referencias y mensajes son ficticios. Solo admite dominios de correo terminados en `.test`. Los valores de ejemplo, la marca Margen y la modalidad individual sin renovación son provisionales. El importe simulado es 1.000 ARS. No hay precio comercial aprobado.

## Recorrido reproducible

1. Preparar los archivos firmados como se indica en `distribucion.md`. Mantener juntos cada boletín `.json` y su instalador. El operador debe recibir la clave pública por un canal independiente. Iniciar con `.venv/bin/python .agents/scripts/tienda.py <salida> 1.6.3 <clave-publica-base64>`. En Windows usar `.venv/Scripts/python.exe`. El servidor de ensayo utiliza solo la interfaz local y un enlace de sesión privado.
2. Consultar PBA, CABA y un equipo incompatible. Las instalaciones actuales conservan PBA. Ninguno de esos casos habilita venta. El ámbito de prueba `ar-ensayo` existe solo dentro del simulador. Seleccionar «Probar con el caso ficticio», leer costo y requisitos, ingresar `persona@ejemplo.test` y conservar la referencia.
3. Simular espera, rechazo y acreditación. Solo se habilita la descarga después de comprobar el evento contra el proveedor. Cada solicitud de descarga genera una autorización de un uso con vigencia de 15 minutos. Se compara la huella con los metadatos firmados antes de entregar el binario. El instalador verifica además su contenido. Una interrupción se resuelve pidiendo otra descarga de la misma orden.
4. Probar «Mi acceso» en una sesión nueva, con la referencia y el correo de ensayo. El mensaje `.privado/tienda/buzon/<referencia>-codigo.eml` simula la recepción por el titular. Tras verificar el código se rota la autorización y se invalida la anterior. Máximo de cinco intentos por código y cinco solicitudes por ventana activa. El buzón es exclusivamente de desarrollo. Nunca se usa para correspondencia real.
5. Abrir otra instancia con los mismos parámetros más `--operaciones`. Este servidor tiene una sesión independiente. No compartirla. Consultar la orden, conciliar la confirmación guardada por el proveedor, reenviar una entrega fallida o simular un reembolso. Pausar impide nuevas órdenes y conserva la recuperación, descargas válidas y soporte. Cerrar el proceso del servidor cuando termine la sesión.

## Qué valida cada parte

| Operación | Límite |
|---|---|
| Cobertura | El servicio común resuelve territorio, autoridad y cargo. El criterio comercial restringe el ensayo al módulo ficticio. |
| Orden | Importe en centavos, moneda, cuenta, oferta, versión y plataforma se determinan en servidor. La clave de intento deduplica reenvíos. |
| Notificación | El simulador firma el cuerpo canónico con HMAC-SHA256. Se comprueba estado, cuenta, referencia, importe, moneda y secuencia contra una segunda base de cobros. La página de retorno no cambia el pago. |
| Acceso | La comprobación distingue pago, derecho de descarga y entrega del mensaje. Reembolso, baja y contracargo revocan nuevas descargas. Nunca modifican documentos. No hay renovación automática. |
| Correo | La carta local incluye referencia, versión, instalación y contacto de ensayo. El aviso voluntario tiene consentimiento aparte. Reenviar un mensaje no crea una orden ni cobra. |
| Medición | Totales por fecha, zona y campaña para visitas, consultas, interés, inicios, acreditaciones, entregas, errores y descargas. Solo se aceptan campañas conocidas. El contador de visitas no identifica personas únicas. |

La variante `utm_campaign=reel-pba` preselecciona Provincia y `reel-caba` preselecciona Ciudad. No se usan píxeles externos, seguimiento entre sitios ni formularios de expedientes. Se purgan al iniciar los intereses y métricas de más de 30 días. El operador conserva el historial de las órdenes ficticias y el buzón hasta el cierre del ensayo. No copiar estas bases al instalador. El almacenamiento local no certifica que una persona real sea dueña de una dirección.

## Decisiones de lanzamiento

- **Titular y responsable comercial.** Antes de cobrar, identificar al vendedor y su cuenta receptora, definir precio, impuestos, moneda, actualizaciones, baja, restitución, plazos de liquidación y costos. Falta su aprobación. Comparar [Checkout de Mercado Pago](https://www.mercadopago.com.ar/herramientas-para-vender/check-out) con [costos de Ualá](https://www.uala.com.ar/costos) y sus [preguntas de empresas](https://www.uala.com.ar/empresas/preguntas-frecuentes). Registrar la cotización efectiva para la provincia, medio y fecha elegidos antes de anunciar un total. No hay cuenta receptora ni tarifa contratada en este proyecto.
- **Administración y asesoría.** Confirmar con la persona responsable de facturación el régimen, comprobantes y plazos aplicables en [ARCA](https://www.arca.gob.ar/facturacion/comprobantes/emision.asp). Revisar contrato de licencia, publicidad, privacidad, tratamiento de datos, reembolsos y soporte antes de publicar. Una referencia de ensayo no es una factura.
- **Equipo técnico.** Separar cuentas y secretos de producción. Implementar un adaptador oficial con su validación propia, por ejemplo [notificaciones de Mercado Pago](https://www.mercadopago.com.ar/developers/es/docs/checkout-pro-orders/notifications). No reutilizar la firma del simulador. Probar con credenciales de prueba autorizadas, HTTPS, sesiones independientes por comprador, autorización operativa por rol, conciliación periódica, proveedor de correo, baja de avisos, retención y recuperación ante pérdida del equipo. La implementación local no es un servidor público.
- **Responsable jurídico.** Aprobar al menos un circuito de la línea B y verificar las exclusiones por autoridad y conducta antes de habilitar la oferta. Revisar que la comunicación no prometa resultados ni esconda el consumo separado de IA.
- **Distribución y soporte.** Validar la instalación nativa, el acceso y las actualizaciones en los equipos prometidos. Fijar responsables nominales, canal, horarios y plazo de respuesta. Ante un incidente, pausar nuevas órdenes, registrar referencia y estado, conciliar y reintentar la entrega sin pedir actas, contraseñas, datos de tarjeta ni contenido del expediente.
