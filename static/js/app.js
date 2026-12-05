/* Rackmap UI behaviour. No inline scripts anywhere, so the CSP stays strict. */
(function () {
  "use strict";

  function each(selector, handler) {
    Array.prototype.forEach.call(document.querySelectorAll(selector), handler);
  }

  /* 1. Show / hide password ------------------------------------------------ */
  each("[data-password-toggle]", function (button) {
    button.addEventListener("click", function () {
      var target = document.querySelector(button.getAttribute("data-password-toggle"));
      if (!target) return;
      var showing = target.getAttribute("type") === "text";
      target.setAttribute("type", showing ? "password" : "text");
      button.setAttribute("aria-pressed", String(!showing));
      button.textContent = showing ? "show" : "hide";
      button.setAttribute("aria-label", showing ? "Show password" : "Hide password");
    });
  });

  /* 2. One-click demo credential fill -------------------------------------- */
  each("[data-demo-fill]", function (button) {
    button.addEventListener("click", function () {
      var user = document.getElementById("id_username");
      var password = document.getElementById("id_password");
      if (!user || !password) return;
      user.value = button.getAttribute("data-user") || "";
      password.value = button.getAttribute("data-pass") || "";
      password.focus();
    });
  });

  /* 3. Submit guard: one request per form, disabled button while submitting */
  each("form[data-submitting-label]", function (form) {
    form.addEventListener("submit", function (event) {
      if (form.dataset.submitting === "true") {
        event.preventDefault();
        return;
      }
      if (typeof form.checkValidity === "function" && !form.checkValidity()) {
        return; // native validation messages take over
      }
      form.dataset.submitting = "true";
      var button = form.querySelector('button[type="submit"]');
      if (!button) return;
      button.dataset.originalLabel = button.textContent;
      button.disabled = true;
      button.setAttribute("aria-busy", "true");
      button.textContent = form.getAttribute("data-submitting-label") || "Saving…";
    });
  });

  /* 4. Rail row filter for the visible table ------------------------------- */
  var filterInput = document.querySelector("[data-row-filter]");
  var tableBody = document.querySelector(".table tbody");
  if (filterInput && tableBody) {
    var rows = Array.prototype.slice.call(tableBody.querySelectorAll("tr"));
    var filterStatus = document.querySelector("[data-filter-status]");
    var applyFilter = function () {
      var query = filterInput.value.trim().toLowerCase();
      var shown = 0;
      rows.forEach(function (row) {
        var match = query === "" || row.textContent.toLowerCase().indexOf(query) !== -1;
        row.hidden = !match;
        if (match) shown += 1;
      });
      if (filterStatus) {
        if (query === "") {
          filterStatus.textContent = rows.length + " rows";
        } else if (shown === 0) {
          filterStatus.textContent = 'no rows match "' + filterInput.value.trim() + '"';
        } else {
          filterStatus.textContent = shown + " of " + rows.length + " rows";
        }
      }
    };
    filterInput.addEventListener("input", applyFilter);
    applyFilter();
  }

  /* 5. Focus the first field that came back with an error ----------------- */
  var firstError = document.querySelector(".has-error input, .has-error select, .has-error textarea");
  if (firstError && !document.querySelector("input[autofocus]")) {
    firstError.focus();
    if (typeof firstError.select === "function" && firstError.tagName === "INPUT" && firstError.type === "text") {
      firstError.select();
    }
  }

  /* 6. Keyboard: "/" jumps to the filter ----------------------------------- */
  document.addEventListener("keydown", function (event) {
    if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey) return;
    var active = document.activeElement;
    var tag = active ? active.tagName : "";
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (active && active.isContentEditable)) return;
    if (!filterInput) return;
    event.preventDefault();
    filterInput.focus();
    filterInput.select();
  });
})();
