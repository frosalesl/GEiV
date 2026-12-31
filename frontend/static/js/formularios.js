const clave = "formulario:" + location.pathname;
const form = document.querySelector("form.formulario[method='post']");

if (form) {
  const campos = [...form.elements].filter(
    (c) => c.name && !["hidden", "password"].includes(c.type)
  );
  const guardado = JSON.parse(sessionStorage.getItem(clave) || "null");
  sessionStorage.removeItem(clave);

  if (guardado && document.querySelector(".aviso.message")) {
    campos.forEach((c) => { c.value = guardado[c.name] ?? c.value; });
    const desplegable = form.closest("details");
    if (desplegable) desplegable.open = true;
  }

  form.addEventListener("submit", () => {
    const datos = Object.fromEntries(campos.map((c) => [c.name, c.value]));
    sessionStorage.setItem(clave, JSON.stringify(datos));
  });
}