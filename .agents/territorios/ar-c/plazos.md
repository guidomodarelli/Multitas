# Plazos de la Ciudad Autónoma de Buenos Aires (módulo ar-c)

| Tramo | Hecho disparador | Unidad | Norma | Estado |
|---|---|---|---|---|
| Notificación del acta | Fecha de la infracción | 60 días corridos | Ley 1217, art. 13 | Control de nulidad. No es un vencimiento para la persona |
| Pago voluntario con 50 % o pedido de audiencia ante la UACF | Notificación fehaciente | 40 días corridos | Ley 1217, art. 13; Ley 451, art. 18 | Se calcula como **fecha de control**. No está acreditado si se traslada al día hábil siguiente |
| Consentir o pedir el pase a la Justicia | Notificación de la resolución del controlador | 5 días | Ley 1217, arts. 24 y 25 | **Sin cómputo local**: falta el calendario de días inhábiles de la Ciudad |
| Informe técnico antes de la audiencia | Fecha de la audiencia | 5 días hábiles hacia atrás | Ley 1217, art. 21, inc. d | Sin cómputo local, por la misma razón |
| Prescripción de la acción | Fecha de la falta | 5 años, interrumpidos por la citación notificada | Ley 451, arts. 15 y 16 | Limitación: no usar como defensa principal |

`calcular_plazo.py --territorio ar-c --desde <notificación>` informa la fecha de control de 40 días corridos y explica qué tramos no se computan. Nunca usa el calendario bonaerense ni el registro `asuetos-pba.json`.
