/* JLK Motion — interacción mínima. Sin cálculos de precio ni de stock. */

document.addEventListener("DOMContentLoaded", function () {
  initMobileMenu();
  initSizePicker();
  initQuantityStepper();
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
