const element = (id) => document.getElementById(id);
const session = location.hash.slice(1) || sessionStorage.getItem("sesion");
sessionStorage.setItem("sesion", session);
history.replaceState({}, "", "/");
const filters = element("filters");
const detail = element("detail");
const eventForm = element("event");
let page = 1;
let opened;
let requestNumber = 0;

/** Mantiene el identificador de sesión fuera de los enlaces y de los registros del navegador. */
async function request(url, data, file = false) {
  const response = await fetch(url, {
    method: data ? "POST" : "GET",
    headers: { "X-Sesion": session, "Content-Type": "application/json" },
    body: data ? JSON.stringify(data) : undefined,
  });
  if (!response.ok) throw new Error((await response.json()).error);
  return file ? response.blob() : response.json();
}

function node(tag, text) {
  const result = document.createElement(tag);
  result.textContent = text;
  return result;
}

function action(label, handler) {
  const button = node("button", label);
  button.type = "button";
  button.onclick = () => perform(handler, button);
  return button;
}

async function perform(handler, button) {
  if (button) button.disabled = true;
  try {
    await handler();
  } catch (error) {
    element(detail.open ? "feedback" : "message").textContent = error.message;
  } finally {
    if (button) button.disabled = false;
  }
}

function rowFor(item) {
  const row = node("tr", "");
  const person = item.persona
    .split("-")
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
  const first = node("td", "");
  first.append(
    action(person, () => showCase(item)),
    node("span", item.acta),
  );
  row.append(first);
  const labels = ["Juzgado", "Infracción", "Estado", "Próxima acción"];
  const names = {
    "en-preparacion": "En preparación",
    analisis: "Análisis",
    revision: "Revisión",
    redaccion: "Redacción",
    semaforo: "Semáforo",
    cinturon: "Cinturón",
  };
  const columns = [
    item.juzgado.replace(/^jait/, "JAIT").replaceAll("-", " "),
    names[item.cargo] || item.cargo,
    [item.estado, item.etapa]
      .filter(Boolean)
      .map((key) => names[key] || key.replaceAll("-", " "))
      .join(" · "),
    item.accion,
  ];
  columns.forEach((text, index) => {
    const cell = node("td", text || "Sin datos");
    cell.dataset.label = labels[index];
    if (item.alerta && index === 3) cell.prepend(node("strong", "Requiere atención"));
    row.append(cell);
  });
  return row;
}

/** Una respuesta anterior no puede reemplazar una búsqueda más reciente. */
async function refresh() {
  const serial = ++requestNumber;
  const query = new URLSearchParams(new FormData(filters));
  query.set("pagina", page);
  const report = await request("/casos?" + query);
  if (serial !== requestNumber) return;
  element("message").textContent = "";
  element("count").textContent =
    report.total === 1
      ? "1 expediente"
      : report.total
        ? report.total + " expedientes · Ordenados por urgencia"
        : "No hay expedientes para estos filtros.";
  element("records").replaceChildren(...report.casos.map(rowFor));
  element("page").textContent = "Página " + page;
  element("next").disabled = report.total <= page * 25;
  element("previous").disabled = page === 1;
  const backup = report.respaldos;
  element("copies").textContent =
    "Última copia · " +
    (backup.ultima_copia || "Sin registrar") +
    " / Restauración · " +
    (backup.ultima_restauracion || "Sin registrar") +
    " / Prueba de recuperación · " + (backup.ultima_prueba || "Sin registrar");
  if (!element("results").hidden) {
    const stats = await request("/estadisticas?" + query);
    if (serial !== requestNumber) return;
    const result = element("results");
    result.replaceChildren(node("h2", "Resultados sobre " + stats.total + " expedientes"));
    for (const [name, counts] of Object.entries(stats.conteos)) {
      result.append(
        node("h3", name.toUpperCase()),
        node(
          "p",
          Object.entries(counts)
            .map(([key, total]) => key + " · " + total)
            .join("    /    ") || "Sin resultados",
        ),
      );
    }
    result.append(
      node(
        "p",
        "Se cuenta la última resolución de cada expediente filtrado. Los resultados anteriores no predicen un caso nuevo.",
      ),
    );
  }
}

async function download(item, name) {
  const blob = await request(
    "/casos/" + item.id + "/archivo?nombre=" + encodeURIComponent(name),
    undefined,
    true,
  );
  const link = node("a", "");
  link.href = URL.createObjectURL(blob);
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
}

function write(actionName, data) {
  return request("/casos/" + opened.item.id + "/" + actionName, { ...data, version: opened.version });
}

async function exportFile(format, draft) {
  const item = opened.item;
  const result = await write("exportaciones", { formato: format, borrador: draft });
  await download(item, result.archivo);
  await showCase(item);
}

function addPackage(info) {
  if (!info.adjuntos.length || !info.exportaciones.length) return;
  const group = node("fieldset", "");
  group.append(node("legend", "Paquete de presentación"));
  const selector = node("select", "");
  selector.setAttribute("aria-label", "Escrito para el paquete");
  info.exportaciones.forEach((name) => selector.add(new Option(name, name)));
  group.append(selector);
  for (const name of info.adjuntos) {
    const label = node("label", name);
    const check = node("input", "");
    check.type = "checkbox";
    check.value = name;
    label.prepend(check);
    group.append(label);
  }
  group.append(
    action("Revisar ZIP", async () => {
      const data = {
        archivo: selector.value,
        adjuntos: Array.from(group.querySelectorAll("input:checked"), (input) => input.value),
      };
      const preview = await write("paquete", data);
      if (confirm("¿Generar un ZIP con estos archivos?\n" + preview.seleccion.join("\n"))) {
        const result = await write("paquete", { ...data, confirmado: true });
        await download(opened.item, result.seleccion);
        await showCase(opened.item);
      }
    }),
  );
  element("actions").append(group);
}

async function showCase(item) {
  const info = await request("/casos/" + item.id);
  opened = { item, version: info.version };
  element("caseTitle").textContent = item.acta;
  element("feedback").textContent = [
    info.problemas.length ? "Borrador" : info.aprobado ? "Aprobado" : "Revisado",
    info.huella ? "Versión del escrito · " + info.huella.slice(0, 12) : "Sin escrito",
    ...info.problemas,
    ...info.avisos,
  ].join("\n");
  element("nextAction").textContent = info.accion;
  const sources = info.fechas.length ? info.fechas : ["Sin fuente registrada. Revisá el análisis interno."];
  element("dateSources").replaceChildren(...sources.map(source => node("li", source)));
  const actions = element("actions");
  actions.replaceChildren(
    action("Revisar de nuevo", async () => {
      await write("revision", {});
      await showCase(item);
    }),
  );
  if (info.escrito) {
    for (const format of ["pdf", "docx"]) {
      const draft = Boolean(info.problemas.length);
      actions.append(
        action((draft ? "Borrador " : "Descargar ") + format.toUpperCase(), () => exportFile(format, draft)),
      );
    }
    addPackage(info);
  }
  element("brief").textContent = info.escrito || "Sin escrito";
  element("analysis").textContent = info.analisis || "Sin análisis";
  element("files").replaceChildren(...info.archivos.map((name) => action(name, () => download(item, name))));
  element("events").replaceChildren(
    ...info.actuaciones.map((event) =>
      node("li", [event.fecha, event.tipo, event.resultado, event.accion].filter(Boolean).join(" · ")),
    ),
  );
  eventForm.reset();
  element("points").replaceChildren();
  addPoint();
  eventForm.elements.tipo.onchange();
  for (const key of ["cargo", "presentado", "documento", "constancia"]) {
    const selector = eventForm.elements[key];
    selector.replaceChildren(new Option("Sin seleccionar", ""));
    info.archivos
      .filter((name) => !name.endsWith(".md"))
      .forEach((name) => selector.add(new Option(name, name)));
  }
  if (!detail.open) detail.showModal();
  detail.scrollTop = 0;
}

function addPoint() {
  const group = node("fieldset", "");
  group.append(node("legend", "Tratamiento de un planteo"));
  for (const field of ["id", "pagina", "pasaje", "resultado"]) {
    const label = node(
      "label",
      { id: "Identificador", pagina: "Página", pasaje: "Pasaje", resultado: "Tratamiento" }[field],
    );
    const input = node(field === "resultado" ? "select" : "input", "");
    input.dataset.field = field;
    input.required = true;
    if (field === "resultado") {
      for (const value of ["acogido", "rechazado", "omitido", "indeterminado"])
        input.add(new Option(value, value));
    }
    label.append(input);
    group.append(label);
  }
  element("points").append(group);
}

element("addPoint").onclick = addPoint;
eventForm.elements.tipo.onchange = () => {
  for (const [id, name] of Object.entries({
    presentation: "presentacion",
    resolution: "resolucion",
    closing: "cierre",
  })) {
    element(id).hidden = element(id).disabled = eventForm.elements.tipo.value !== name;
  }
};
eventForm.onsubmit = (event) => {
  event.preventDefault();
  perform(async () => {
    const entry = Object.fromEntries(new FormData(eventForm));
    if (entry.tipo === "resolucion") {
      entry.planteos = Array.from(element("points").children, (group) =>
        Object.fromEntries(
          Array.from(group.querySelectorAll("[data-field]"), (input) => [input.dataset.field, input.value]),
        ),
      );
    }
    await write("actuaciones", { evento: entry });
    await showCase(opened.item);
    await refresh();
  }, event.submitter);
};
filters.onsubmit = (event) => {
  event.preventDefault();
  page = 1;
  perform(refresh);
};
filters.onreset = () => {
  page = 1;
  queueMicrotask(() => perform(refresh));
};
element("close").onclick = () => detail.close();
element("previous").onclick = () => {
  page--;
  perform(refresh);
};
element("next").onclick = () => {
  page++;
  perform(refresh);
};
element("stats").onclick = () => {
  const results = element("results");
  results.hidden = !results.hidden;
  element("stats").setAttribute("aria-expanded", String(!results.hidden));
  element("stats").textContent = results.hidden ? "Ver resultados" : "Ocultar resultados";
  perform(refresh);
};
element("intake").onclick = () =>
  perform(async () => {
    const report = await request("/entrada", {});
    element("message").textContent =
      report.archivos +
      " archivos · " +
      report.actas +
      " actas · " +
      report.duplicados +
      " duplicados · " +
      report.errores +
      " errores · " +
      report.pendientes.length +
      " páginas pendientes. Continuá en el chat con el lote panel.";
  }, element("intake"));
perform(refresh);

const backupForm = element("backup");
backupForm.elements.operacion.onchange = () => {
  const restore = backupForm.elements.operacion.value === "restaurar";
  const closing = backupForm.elements.operacion.value === "cerrar-jornada";
  element("policy").hidden = !closing;
  element("backupPathLabel").textContent = closing ? "Carpeta privada de copias en otra unidad" : "Ruta completa del archivo de respaldo";
  backupForm.elements.archivo.value = "";
  element("repeat").hidden = restore;
  element("restoreTarget").hidden = !restore;
  backupForm.elements.destino.required = restore;
};
backupForm.onsubmit = (event) => {
  event.preventDefault();
  const status = element("backupStatus");
  const values = Object.fromEntries(new FormData(backupForm));
  backupForm.elements.clave.value = backupForm.elements.confirmacion.value = "";
  perform(async () => {
    status.textContent = "Verificando archivos…";
    try {
      const result = await request("/respaldos", values);
      if (values.operacion === "cerrar-jornada") {
        const message = result.cambio ? "Copia cifrada y verificada." : "Sin cambios. Se omitió la copia.";
        status.textContent = message + " Copias diarias · " + result.diarias + ". Semanales · " + result.semanales + "." +
          (result.prueba ? " Prueba de restauración completada." : "");
      } else {
        status.textContent =
        "Operación verificada · " + result.archivos + " archivos. Se conserva la ubicación activa.";
      }
      await refresh();
    } catch (error) {
      status.textContent = error.message;
    }
  }, event.submitter);
};
