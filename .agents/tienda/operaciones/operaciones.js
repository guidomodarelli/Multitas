const session = location.hash.slice(1) || sessionStorage.getItem("operaciones");
sessionStorage.setItem("operaciones", session);
history.replaceState(null, "", "/");
const element = (id) => document.getElementById(id);

async function request(route, values) {
  const response = await fetch(route, {
    method: values ? "POST" : "GET",
    headers: { "X-Sesion": session, "Content-Type": "application/json" },
    body: values ? JSON.stringify(values) : undefined,
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}
function node(tag, text) {
  const target = document.createElement(tag);
  target.textContent = text;
  return target;
}
function showError(error) {
  element("message").textContent = error.message;
}

async function change(route, values) {
  await request(route, values);
  await refresh();
  element("message").textContent = "Operación registrada.";
}
function order(item) {
  const row = node("section", "");
  row.append(
    node("strong", item.id),
    node("p", [item.version, item.plataforma, item.pago, item.acceso, item.entrega].join(" · ")),
  );
  for (const [path, label] of [
    ["conciliar", "Conciliar"],
    ["reenviar", "Reenviar al buzón"],
    ["revocar", "Simular reembolso"],
  ]) {
    const button = node("button", label);
    button.onclick = () => {
      if (path === "revocar" && !confirm("¿Revocar las futuras descargas de esta orden de prueba?")) return;
      change("/" + path, { id: item.id }).catch(showError);
    };
    row.append(button);
  }
  return row;
}
async function refresh(id) {
  const summary = await request("/resumen" + (id ? "?id=" + encodeURIComponent(id) : ""));
  element("pause").textContent = summary.pausada ? "Reanudar prueba" : "Pausar nuevas órdenes";
  element("pause").onclick = () => change("/pausa", { pausada: !summary.pausada }).catch(showError);
  element("orders").replaceChildren(...summary.ordenes.map(order));
  element("metrics").replaceChildren(
    ...summary.eventos.map((item) =>
      node(
        "li",
        [item.dia, item.campana, item.territorio, item.evento, item.total].filter(Boolean).join(" · "),
      ),
    ),
  );
}
element("reload").onclick = () => refresh().catch(showError);
element("search").onsubmit = (event) => {
  event.preventDefault();
  refresh(new FormData(event.target).get("id")).catch(showError);
};
refresh().catch(showError);
