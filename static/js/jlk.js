/* JLK Motion — interacción mínima. Sin cálculos de precio ni de stock. */

document.addEventListener("DOMContentLoaded", function () {
  initMobileMenu();
  initSizePicker();
  initQuantityStepper();
  initModals();
  initCardExpiry();
});

function initMobileMenu() {
  var toggle = document.getElementById("mobile-menu-toggle");
  var menu = document.getElementById("mobile-menu");

  if (!toggle || !menu) {
    return;
  }

  toggle.addEventListener("click", function () {
    var isOpen = menu.classList.toggle("is-open");
    toggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
  });
}

function initSizePicker() {
  var form = document.querySelector("[data-add-to-cart]");

  if (!form) {
    return;
  }

  var input = form.querySelector("[data-variant-input]");
  var button = form.querySelector("[data-add-button]");
  var error = document.getElementById("size-error");
  var radios = document.querySelectorAll('input[type="radio"][name="variant_id"]');

  radios.forEach(function (radio) {
    radio.addEventListener("change", function () {
      input.value = radio.value;
      button.disabled = false;
      if (error) {
        error.hidden = true;
      }
    });
  });

  form.addEventListener("submit", function (event) {
    if (!input.value) {
      event.preventDefault();
      if (error) {
        error.hidden = false;
      }
    }
  });
}

function initModals() {
  var abierto = null;
  var disparador = null;

  function cerrar() {
    if (!abierto) {
      return;
    }
    abierto.hidden = true;
    abierto = null;
    if (disparador) {
      disparador.focus();
      disparador = null;
    }
  }

  document.querySelectorAll("[data-modal-open]").forEach(function (button) {
    button.addEventListener("click", function () {
      var modal = document.getElementById(button.getAttribute("data-modal-open"));
      if (!modal) {
        return;
      }
      abierto = modal;
      disparador = button;
      modal.hidden = false;
      // El scrim también cierra, pero no puede recibir foco: el foco va al botón.
      var cancelar = modal.querySelector("button[data-modal-close]");
      if (cancelar) {
        cancelar.focus();
      }
    });
  });

  document.querySelectorAll("[data-modal-close]").forEach(function (button) {
    button.addEventListener("click", cerrar);
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && abierto) {
      cerrar();
    }
  });
}

function initQuantityStepper() {
  document.querySelectorAll("[data-qty-step]").forEach(function (button) {
    button.addEventListener("click", function () {
      var form = button.closest("form");
      var input = form ? form.querySelector('input[name="quantity"]') : null;

      if (!input) {
        return;
      }

      var step = parseInt(button.getAttribute("data-qty-step"), 10) || 0;
      var value = parseInt(input.value, 10) || 1;
      var max = parseInt(input.max, 10) || 99;

      input.value = Math.min(Math.max(value + step, 1), max);
    });
  });
}

function initCardExpiry() {
  var input = document.querySelector("[data-card-expiry]");

  if (!input) {
    return;
  }

  input.addEventListener("input", function () {
    var digitos = input.value.replace(/\D/g, "").slice(0, 4);
    var formateado = digitos.length > 2
      ? digitos.slice(0, 2) + "/" + digitos.slice(2)
      : digitos;

    if (input.value !== formateado) {
      input.value = formateado;
    }
  });
}
