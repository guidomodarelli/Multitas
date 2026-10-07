---
name: generar-pdf
description: Genera el PDF A4 de los .md de un caso (descargo y/o análisis) con PyMuPDF, conservando los hipervínculos a las normas, después de preparar el entorno de Python en cualquier máquina, y revisa visualmente las páginas clave. Usar solo cuando el usuario confirmó que el escrito está bien y eligió generar el PDF en la pregunta de AskUserQuestion, o cuando pide el PDF directamente.
---

# Generar PDF

Los comandos se ejecutan desde la raíz del proyecto. Antes de empezar, leer y aplicar:
- `.agents/rules/formato-salida.md`: cuándo corresponde generar el PDF y cuándo preguntar con `AskUserQuestion`;
- `.agents/rules/entorno.md`: no asumir nada instalado y cómo preparar el entorno.

## Pasos

1. **Confirmar que corresponde:** el usuario eligió el PDF en la pregunta de `AskUserQuestion` (después de confirmar que todo está bien) o lo pidió directamente. Si no, no generar nada.
2. **Preparar el entorno** con el script de instalación de `entorno.md`. Instala lo que falte y, si ya está todo, solo lo verifica.
3. **Convertir cada `.md` elegido.** El PDF queda junto al `.md`, con el mismo nombre:
   ```bash
   # Windows
   .venv/Scripts/python.exe .agents/skills/generar-pdf/scripts/md_to_pdf.py <carpeta del acta>/Descargo_<N° de acta>.md <carpeta del acta>/Descargo_<N° de acta>.pdf
   # macOS y Linux
   .venv/bin/python .agents/skills/generar-pdf/scripts/md_to_pdf.py <carpeta del acta>/Descargo_<N° de acta>.md <carpeta del acta>/Descargo_<N° de acta>.pdf
   ```
   El script imprime la cantidad de páginas y de URL únicas enlazadas. Esa cantidad tiene que coincidir con la cantidad de normas del anexo del escrito.
4. **Revisar visualmente.** Renderizar la primera página, la del petitorio y la última, y mirarlas:
   ```bash
   <python de .venv> .agents/skills/generar-pdf/scripts/previsualizar_pdf.py <archivo.pdf>
   ```
   Para el análisis, que no tiene petitorio, usar `--buscar "Fuentes normativas"`. Revisar que:
   - las listas no queden pegadas al párrafo anterior;
   - la firma no quede partida entre dos páginas;
   - las tablas del anexo se lean completas;
   - los links se vean como links.
5. **Informar** al usuario la ruta del PDF, la cantidad de páginas y de links, y cualquier problema visual que no se haya podido corregir.

## Detalles técnicos de `.agents/skills/generar-pdf/scripts/md_to_pdf.py`

- Convierte Markdown a HTML con `markdown`, usando las extensiones `tables` y `nl2br`.
- Maqueta en A4 con `pymupdf.Story`.
- Genera el PDF con `Story.write_with_links()`, que es lo que preserva los hipervínculos clicables. `DocumentWriter` los pierde.
- Normaliza el Markdown antes de convertir: agrega una línea en blanco antes de las listas pegadas a un párrafo y escapa la línea de firma (`_____`) para que no se convierta en una raya horizontal.
- Convierte en links las URL sueltas, como las del anexo.
- Si se ejecuta con un Python sin las dependencias, termina con un mensaje que indica preparar el entorno.
