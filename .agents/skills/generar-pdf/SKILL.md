---
name: generar-pdf
description: Genera el PDF A4 de los .md de un caso (descargo y/o análisis) con PyMuPDF, conservando los hipervínculos a las normas, después de preparar el entorno de Python en cualquier máquina, y revisa visualmente las páginas clave. Usar solo cuando el usuario confirmó que el escrito está bien y eligió generar el PDF al preguntarle (AskUserQuestion en Claude Code; en Codex, pregunta en texto con el turno detenido hasta la respuesta), o cuando pide el PDF directamente.
---

# Generar PDF

Los comandos se ejecutan desde la raíz del proyecto. Antes de empezar, leer y aplicar:
- `.agents/rules/formato-salida.md`: cuándo corresponde generar el PDF y cuándo preguntar con la herramienta de preguntas;
- `.agents/rules/entorno.md`: no asumir nada instalado y cómo preparar el entorno.

## Pasos

1. **Confirmar que corresponde:** el usuario eligió el PDF en la herramienta de preguntas (después de confirmar que todo está bien) o lo pidió directamente. Si no, no generar nada.
2. **Preparar el entorno** con el script de instalación de `entorno.md`. Instala lo que falte y, si ya está todo, solo lo verifica.
3. **Convertir cada `.md` elegido.** El PDF queda junto al `.md`, con el mismo nombre:
   ```bash
   # Windows
   .venv/Scripts/python.exe .agents/skills/generar-pdf/scripts/md_to_pdf.py <carpeta del acta>/descargo.md <carpeta del acta>/descargo.pdf
   # macOS y Linux
   .venv/bin/python .agents/skills/generar-pdf/scripts/md_to_pdf.py <carpeta del acta>/descargo.md <carpeta del acta>/descargo.pdf
   ```
   El script imprime la cantidad de páginas y de URL únicas enlazadas. Comprobar que los destinos únicos coincidan con los enlaces del Markdown: una misma norma puede tener varios enlaces a artículos o pasajes distintos.
4. **Revisar visualmente.** Renderizar la primera página, la del petitorio y la última, y mirarlas:
   ```bash
   <python de .venv> .agents/skills/generar-pdf/scripts/previsualizar_pdf.py <archivo.pdf>
   ```
   Para el análisis, que no tiene petitorio, usar `--buscar "Fuentes normativas"`. Revisar que:
   - las listas no queden pegadas al párrafo anterior;
   - los títulos y subtítulos estén alineados a la izquierda, sin justificar;
   - el cierre no quede partido entre dos páginas;
   - el descargo termine con el cierre, sin anexo de normativa ni página de enlaces;
   - las tablas del análisis interno se lean completas;
   - en el descargo, los enlaces estén en negro y sin subrayado, con la tipografía del texto circundante, y conserven sus destinos oficiales y su funcionamiento.
5. **Informar** al usuario la ruta del PDF, la cantidad de páginas y de links, y cualquier problema visual que no se haya podido corregir.

## Detalles técnicos de `.agents/skills/generar-pdf/scripts/md_to_pdf.py`

- Convierte Markdown a HTML con `markdown`, usando las extensiones `tables` y `nl2br`.
- Maqueta en A4 con `pymupdf.Story`.
- Genera el PDF con `Story.write_with_links()`, que es lo que preserva los hipervínculos clicables. `DocumentWriter` los pierde.
- Normaliza el Markdown antes de convertir: agrega una línea en blanco antes de las listas pegadas a un párrafo y escapa la línea de firma (`_____`) para que no se convierta en una raya horizontal.
- Convierte en links las URL sueltas, como las de la tabla de fuentes del análisis interno, y permite cortar visualmente las URL largas sin alterar el destino clicable.
- **Cada link es un solo rectángulo por renglón.** PyMuPDF crea un rectángulo por palabra y otro por cada espacio, y así un mismo link parece varios distintos. El script los une después de generar el PDF (`merge_link_rectangles`) e informa cuántos rectángulos tenía y cuántos quedaron.
- **El texto de los links cortos no se corta entre renglones:** en textos de hasta 60 caracteres ("Ley 13.927") usa espacios indivisibles.
- **Las tablas de fuentes se presentan como bloques**, solo en el PDF. Son las tablas cuya última columna es "Fuente oficial": "Fuentes normativas verificadas" del análisis interno. MuPDF ignora los anchos de columna, así que en una columna angosta las URL se cortaban en varios renglones. Cada fila pasa a ser la norma y sus artículos en un renglón, con la URL completa debajo, a todo el ancho de la página. El `.md` conserva la tabla.
- Al revisar el PDF, cada URL debería tener un rectángulo por aparición. Si una URL muy larga ocupa dos renglones, son dos rectángulos con el mismo destino.
- Si se ejecuta con un Python sin las dependencias, termina con un mensaje que indica preparar el entorno.
