const element = (id) => document.getElementById(id);
const source = new URLSearchParams(location.search);
const session = location.hash.slice(1) || sessionStorage.getItem("canal");
sessionStorage.setItem("canal", session);
history.replaceState(null, "", "/");
const campaign = source.get("utm_campaign") || "directo";
const search = element("search");
let offer, requestId, buyer;
let scopeRevision = 0;
const randomId = () => crypto.randomUUID().replaceAll("-", "");
const headers = { "Content-Type": "application/json", "X-Sesion": session };

/** Solo envía los datos de cobertura o de la operación seleccionada al servicio de ensayo. */
async function post(route, values, binary = false) {
  const response = await fetch(route, { method: "POST", headers, body: JSON.stringify(values) });
  if (!response.ok) throw new Error((await response.json()).error);
  return binary ? response : response.json();
}

function bind(id, eventName, handler) {
  const control = element(id);
  control.addEventListener(eventName, async (event) => {
    event.preventDefault();
    const button = event.submitter || control;
    button.disabled = true;
    element("error").textContent = "";
    try {
      await handler();
    } catch (error) {
      element("error").textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
}

const slides = ["pageOne", "pageTwo", "pageThree"];
const subtitles = [
  "Adjuntás el acta en tu chat.",
  "Revisás qué dato falta para controlar el plazo.",
  "Corregís el escrito antes de exportarlo.",
];
let slide = 0;
let timer;
function advance() {
  slide = (slide + 1) % slides.length;
  slides.forEach((id, index) => (element(id).hidden = index !== slide));
  element("subtitle").textContent = slide + 1 + " de 3 · " + subtitles[slide];
}
function playback() {
  if (timer) {
    clearInterval(timer);
    timer = null;
  } else {
    timer = setInterval(advance, 4100);
  }
  element("play").textContent = timer ? "Ⅱ" : "▶";
  element("play").setAttribute("aria-label", timer ? "Pausar demostración" : "Reproducir demostración");
}
element("play").onclick = playback;
element("step").onclick = () => {
  if (timer) playback();
  advance();
};
const fields = (form) => Object.fromEntries(new FormData(form));
function resetScope() {
  scopeRevision++;
  offer = null;
  element("order").hidden = element("interest").hidden = true;
  element("scope").textContent = "";
  element("notice").hidden = false;
}
search.onchange = () => {
  if (search.elements.territorio.value === "ar-ensayo") {
    search.elements.autoridad.value = "demo";
    search.elements.cargo.value = "ejemplo";
  }
  resetScope();
};
async function checkScope() {
  resetScope();
  const revision = scopeRevision;
  const values = { ...fields(search), campana: campaign };
  const result = await post("/cobertura", values);
  if (revision !== scopeRevision) return;
  const descriptions = {
    compatible: "El flujo bonaerense actual se conserva. La habilitación comercial está pendiente.",
    validado: "Cobertura de prueba completa.",
    pendiente: "Cobertura pendiente.",
    parcial: "Cobertura parcial.",
    suspendido: "El alcance está suspendido.",
  };
  element("scope").textContent =
    descriptions[result.estado] +
    (result.plataforma === "incompatible" ? " Elegí un equipo compatible." : "") +
    (result.pausada ? " La prueba de compra está pausada." : "");
  element("order").hidden = !result.habilitado;
  element("notice").hidden = result.habilitado;
  element("interest").hidden = result.habilitado;
  element("price").textContent = new Intl.NumberFormat("es-AR", {
    style: "currency",
    currency: result.moneda,
    currencyDisplay: "code",
  }).format(result.importe / 100);
  if (result.habilitado) {
    offer = { ...values, oferta: result.oferta };
    requestId = randomId();
    element("oferta").scrollIntoView();
  }
}
bind("search", "submit", checkScope);
bind("trial", "click", async () => {
  search.elements.territorio.value = "ar-ensayo";
  search.onchange();
  await checkScope();
});
bind("interest", "submit", async () => {
  await post("/avisos", {
    territorio: search.elements.territorio.value,
    contacto: fields(element("interest")).contacto,
    consentimiento: true,
    campana: campaign,
  });
  element("interest").hidden = true;
  element("scope").textContent = "Interés de prueba registrado. No se envió ningún correo.";
});

/** El retorno del navegador no se usa como confirmación de pago. */
async function refreshPayment() {
  const result = await post("/estado", buyer);
  element("payment").hidden = false;
  element("reference").textContent =
    "Referencia " + result.id + " · " + result.plataforma + " · " + result.version;
  element("paymentState").textContent =
    "Pago " +
    result.pago +
    " · Acceso " +
    result.acceso +
    " · Correo " +
    result.entrega +
    (result.pago === "pendiente" ? ". Esperá la confirmación y consultá el estado. No repitas el pago." : "");
  element("download").hidden = result.acceso !== "activo";
  element("simulate").hidden = result.acceso !== "inactivo";
}
bind("order", "submit", async () => {
  if (!offer) throw new Error("Volvé a comprobar la cobertura.");
  const result = await post("/orden", {
    ...offer,
    solicitud: requestId,
    contacto: fields(element("order")).contacto,
  });
  buyer = { id: result.id, propietario: result.acceso };
  element("order").hidden = true;
  await refreshPayment();
});
for (const button of document.querySelectorAll("[data-status]")) {
  button.id = button.dataset.status;
  bind(button.id, "click", async () => {
    await post("/simular", { ...buyer, estado: button.dataset.status });
    await refreshPayment();
  });
}
bind("check", "click", refreshPayment);
bind("download", "click", async () => {
  const grant = await post("/enlace", buyer);
  const response = await post("/descargar", { ...buyer, ...grant }, true);
  const link = document.createElement("a");
  link.download = decodeURIComponent(response.headers.get("Content-Disposition").split("''").pop());
  link.href = URL.createObjectURL(await response.blob());
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
});
bind("challenge", "submit", async () => {
  element("recovery").textContent = (await post("/recuperar", fields(element("challenge")))).mensaje;
  element("recover").hidden = false;
});
bind("recover", "submit", async () => {
  const id = fields(element("challenge")).id;
  const result = await post("/verificar", { id, ...fields(element("recover")) });
  buyer = { id, propietario: result.acceso };
  element("recover").reset();
  await refreshPayment();
  element("payment").scrollIntoView();
});
if (["reel-caba", "reel-pba"].includes(campaign))
  search.elements.territorio.value = campaign === "reel-caba" ? "ar-c" : "ar-b";
post("/precio", {})
  .then((result) => {
    element("price").textContent = new Intl.NumberFormat("es-AR", {
      style: "currency",
      currency: result.moneda,
      currencyDisplay: "code",
    }).format(result.importe / 100);
  })
  .catch((error) => (element("error").textContent = error.message));
post("/visita", { campana: campaign }).catch((error) => (element("error").textContent = error.message));
