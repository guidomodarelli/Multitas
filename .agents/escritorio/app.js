const byId = (id) => document.getElementById(id);
const token = location.hash.slice(1) || sessionStorage.getItem("session");
sessionStorage.setItem("session", token);
history.replaceState(null, "", "/");
const message = byId("message");
const headers = { "X-Sesion": token, "Content-Type": "application/json" };

/** Usar solo el servicio del equipo que abrió esta sesión. */
async function request(route, values) {
  const response = await fetch(route, {
    method: values ? "POST" : "GET",
    headers,
    body: values ? JSON.stringify(values) : undefined,
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}

/**
 * Mantiene la recuperación accesible aunque la ubicación configurada no esté conectada.
 * @returns {Promise<void>} Finaliza al mostrar el estado de la instalación.
 */
async function load() {
  const state = await request("/estado");
  byId("heading").textContent = state.version ? "Tu espacio de trabajo" : "Instalá Margen";
  byId("description").textContent = state.version
    ? "El programa está instalado en " + state.programa
    : "La instalación incluye el intérprete. No requiere Git ni una terminal.";
  byId("system").textContent =
    state.plataforma + " · " + (state.agentes.join(", ") || "No se detectó un agente en el sistema");
  byId("location").textContent = state.datos_disponibles
    ? state.datos
    : state.datos + " · Ubicación inaccesible. Reconectá la unidad o recuperá un respaldo.";
  byId("recovery").hidden = !state.version && state.datos_disponibles;
  if (!state.datos_disponibles) byId("recovery").open = true;
  byId("data").hidden = !state.datos_disponibles;
  byId("practice").hidden = !state.datos_disponibles || state.requiere_reapertura;
  byId("reopen").hidden = !state.requiere_reapertura;
  byId("reopen-help").hidden = !state.requiere_reapertura;
  byId("version").textContent =
    "Versión activa " +
    (state.version || "sin instalar") +
    " · Asistente abierto " +
    state.candidata +
    " · Conexión " +
    state.conexion +
    " · Última consulta " +
    (state.ultima_consulta || "sin registrar");
  byId("news").textContent =
    Object.entries(state.modulos)
      .map(([name, status]) => name + " · " + status)
      .join("\n") +
    "\n" +
    state.novedades;
  byId("install").hidden = !state.instalador || !state.datos_disponibles;
  byId("remove").hidden = !state.instalador || !state.version;
  byId("install").textContent = state.version ? "Comprobar e instalar versión" : "Instalar y comprobar";
  byId("back").hidden = !state.anterior;
  byId("work").hidden = !state.version;
}

function bind(id, route, payload = () => ({})) {
  byId(id).onclick = async () => {
    const data = payload();
    if (!data) return;
    byId("busy").hidden = false;
    document.querySelectorAll("button").forEach((button) => (button.disabled = true));
    const abort = byId("abort");
    abort.hidden = !["/instalar", "/actualizar"].includes(route);
    abort.disabled = abort.hidden;
    message.textContent = "Comprobando…";
    try {
      const result = await request(route, data);
      message.textContent = result.mensaje || "Ejemplo listo en entrada/ejemplo.pdf.";
      if (id !== "cancel") await load();
    } catch (error) {
      message.textContent = error.message;
    } finally {
      abort.hidden = true;
      byId("busy").hidden = true;
      if (id !== "cancel") document.querySelectorAll("button").forEach((button) => (button.disabled = false));
      message.scrollIntoView({ block: "nearest" });
    }
  };
}
byId("abort").onclick = async () => {
  byId("abort").disabled = true;
  try {
    const result = await request("/cancelar", {});
    if (!byId("abort").hidden) message.textContent = result.mensaje;
  } catch (error) {
    if (!byId("abort").hidden) message.textContent = error.message;
  }
};
bind("identify", "/otra-copia", () => ({ carpeta: byId("previous").value }));
bind("install", "/instalar");
bind("cancel", "/salir");
bind("program", "/abrir");
bind("data", "/abrir", () => ({ datos: true }));
bind("reopen", "/reabrir");
bind("panel", "/panel");
bind("example", "/ejemplo");
bind(
  "back",
  "/volver",
  () =>
    confirm(
      "La versión anterior puede tener reglas retiradas. ¿Volver y revisar su cobertura antes de redactar?",
    ) && { confirmar: true },
);
bind("update", "/instalar", () => byId("package").value && { ruta: byId("package").value });
byId("diagnose").onclick = async () => {
  try {
    const data = await request("/diagnostico");
    const link = document.createElement("a");
    link.download = "diagnostico.json";
    link.href = URL.createObjectURL(new Blob([JSON.stringify(data)]));
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 2000);
  } catch (error) {
    message.textContent = error.message;
  }
};
load().catch((error) => (message.textContent = error.message));

let bulletin;
byId("check").onclick = async () => {
  byId("online").hidden = true;
  try {
    bulletin = await request("/consultar", { url: byId("channel").value });
    byId("available").textContent = "Versión firmada " + bulletin.version + " · " + bulletin.plataforma;
    byId("online").hidden = false;
    await load();
  } catch (error) {
    byId("available").textContent = error.message;
  }
};
bind("online", "/actualizar", () => ({ url: byId("download").value, boletin: bulletin }));
bind("restore", "/restaurar", () => {
  const password = byId("password");
  const payload = { archivo: byId("backup").value, destino: byId("restored").value, clave: password.value };
  password.value = "";
  return payload;
});
bind(
  "recover",
  "/recuperar",
  () =>
    confirm("¿Usar la carpeta restaurada y conservar los datos previos?") && {
      datos: byId("restored").value,
    },
);
bind(
  "remove",
  "/desinstalar",
  () =>
    confirm("¿Quitar las versiones instaladas y conservar todos los datos privados?") && { confirmar: true },
);
