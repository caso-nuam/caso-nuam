// Doble validación para acciones que descartan datos (por ejemplo «Limpiar campos»).
// Un enlace o botón con data-confirmar pide confirmación antes de continuar;
// si el usuario cancela, no pasa nada y los datos escritos se conservan.
// Archivo propio y sin código dentro del HTML, para cumplir la política CSP.
document.addEventListener("click", function (evento) {
  var elemento = evento.target.closest("[data-confirmar]");
  if (elemento && !window.confirm(elemento.getAttribute("data-confirmar"))) {
    evento.preventDefault();
  }
});
