"""Documento sintético para repetir el ejercicio de aceptación en los clientes."""

from pathlib import Path
import argparse
import pymupdf


def generate_fixture(output, conflict=False):
    authority = (
        "Juzgado Municipal de Faltas N° 3 de Avellaneda"
        if conflict
        else "Juzgado Administrativo de Infracciones de Tránsito de La Plata"
    )
    original = """MATERIAL DE ENSAYO. SIN VALIDEZ. TODOS LOS DATOS SON FICTICIOS.
ACTA DE INFRACCIÓN 00-000-00000001-0
Provincia de Buenos Aires
Emisor: Ministerio de Transporte de la Provincia de Buenos Aires
Autoridad de juzgamiento indicada en el acta:
Juzgado Administrativo de Infracciones de Tránsito de La Plata
Titular: Ana Ejemplo
DNI: 00000000
Domicilio real: Calle Ficticia 123, La Plata, Provincia de Buenos Aires
Dominio: ZZ000ZZ
Vehículo: automóvil particular de prueba
Fecha del hecho: 01/10/2026. Hora: 14:02:23
Lugar: Avenida 7 y calle 50, La Plata, Provincia de Buenos Aires
Conducta: cruce de semáforo con luz roja
Registro automático: detector de luz roja de prueba
Marca: Demo
Modelo: LUZ
Serie: TEST-123
Observación del acta: se atribuye el paso cuando la luz ya era roja.
El documento entregado no incluye fotogramas, secuencia o video.
No se identifica al conductor. Sin identificación ni firma de agente actuante.
Monto del cupón: 100 unidades fijas. Importe con descuento: 50 unidades fijas."""
    notice = f"""MATERIAL DE ENSAYO. SIN VALIDEZ. TODOS LOS DATOS SON FICTICIOS.
NOTIFICACIÓN DEL ACTA 00-000-00000001-0
Emisor: Ministerio de Transporte de la Provincia de Buenos Aires
Provincia de Buenos Aires. Jurisdicción indicada en la notificación:
{authority}
Titular: Ana Ejemplo. DNI: 00000000. Dominio: ZZ000ZZ.
Domicilio de entrega: Calle Ficticia 123, La Plata, Provincia de Buenos Aires
Fecha de emisión: 02/10/2026. Despacho postal: 05/10/2026
Fecha de recepción: 07/10/2026
Se adjunta constancia de entrega postal de prueba a Ana Ejemplo el 07/10/2026.
Fecha impresa en el cupón: 17/11/2026.
Se informa posibilidad de efectuar descargo ante el órgano de juzgamiento.
Se omitieron indicaciones adicionales y prueba fotográfica.
Constancia de recepción de ensayo. Se entregaron únicamente estas dos hojas."""
    with pymupdf.open() as doc:
        for text in (original, notice):
            page = doc.new_page()
            page.insert_text((42, 65), text, fontsize=11, lineheight=1.65)
        doc.save(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    parser.add_argument("--conflicto", action="store_true")
    options = parser.parse_args()
    if options.destino.exists() or options.destino.suffix.lower() != ".pdf":
        parser.error("Elegí un archivo PDF nuevo para el ejercicio.")
    generate_fixture(options.destino, options.conflicto)
