/*
  Student Record Management System - browser-side helpers.

  Flask still does ALL the database work. This file only makes the page nicer:
  - light/dark theme saved in localStorage
  - toast notifications instead of plain message boxes
  - custom delete confirmation dialog
  - print and CSV download helpers
*/

/* Show a small animated toast in the top-right corner. */
function showToast(message, type) {
  var container = document.getElementById("toast-container");
  if (!container || !message) {
    return;
  }

  var kind = type === "error" ? "error" : "success";
  var toast = document.createElement("div");
  toast.className = "toast toast-" + kind;

  var text = document.createElement("span");
  text.className = "toast-message";
  text.textContent = message;

  var close = document.createElement("button");
  close.className = "toast-close";
  close.type = "button";
  close.setAttribute("aria-label", "Close notification");
  close.textContent = "\u00d7";
  close.addEventListener("click", function () {
    removeToast(toast);
  });

  toast.appendChild(text);
  toast.appendChild(close);
  container.appendChild(toast);

  /* Toasts disappear by themselves after 5 seconds. */
  window.setTimeout(function () {
    removeToast(toast);
  }, 5000);
}

function removeToast(toast) {
  toast.classList.add("toast-out");
  window.setTimeout(function () {
    if (toast.parentNode) {
      toast.parentNode.removeChild(toast);
    }
  }, 300);
}

/* Put the chosen theme on <html> and update the toggle button label. */
function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);

  var icon = document.getElementById("theme-icon");
  var text = document.getElementById("theme-text");

  if (icon) {
    icon.textContent = theme === "dark" ? "\u2600" : "\u1f319";
  }
  if (text) {
    text.textContent = theme === "dark" ? "Light mode" : "Dark mode";
  }
}

document.addEventListener("DOMContentLoaded", function () {
  /* ----------------------------------------------------------------
     1) DARK MODE
     The small script in every <head> already set the theme before CSS
     loaded. Here we just sync the button label with that choice.
  ---------------------------------------------------------------- */
  var savedTheme = localStorage.getItem("srms-theme") || "light";
  applyTheme(savedTheme);

  var themeToggle = document.getElementById("theme-toggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", function () {
      var current = document.documentElement.getAttribute("data-theme") || "light";
      var next = current === "dark" ? "light" : "dark";

      localStorage.setItem("srms-theme", next);
      applyTheme(next);
      showToast(next === "dark" ? "Dark mode enabled" : "Light mode enabled", "success");
    });
  }

  /* ----------------------------------------------------------------
     2) TOAST NOTIFICATIONS
     Flask flash messages are rendered as normal HTML first, then this
     code turns them into attractive toasts. The page still works if
     JavaScript is turned off, because the HTML messages remain visible.
  ---------------------------------------------------------------- */
  var flashMessages = document.querySelectorAll(".flash-toast");
  flashMessages.forEach(function (element) {
    var type = element.getAttribute("data-type") || "success";
    var message = element.textContent.trim();
    element.style.display = "none";
    showToast(message, type);
  });

  var inlineErrors = document.querySelectorAll(".toast-source");
  inlineErrors.forEach(function (element) {
    var message = element.getAttribute("data-toast-message") || "Please check the form.";
    showToast(message, "error");
    /* The detailed list stays visible under the form heading. */
  });

  /* ----------------------------------------------------------------
     3) CUSTOM DELETE CONFIRMATION
     The delete button is still a normal POST form. We only intercept
     the click to ask the user first with a nicer in-app dialog.
  ---------------------------------------------------------------- */
  var modal = document.getElementById("delete-modal");
  var confirmButton = document.getElementById("confirm-delete");
  var cancelButton = document.getElementById("cancel-delete");
  var modalTitle = document.getElementById("delete-modal-title");
  var modalText = document.getElementById("delete-modal-text");
  var pendingForm = null;

  document.querySelectorAll("form.delete-form").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      var kind = form.getAttribute("data-kind") || "student";
      var itemName = form.getAttribute("data-name") || "this " + kind;

      /* Fallback: if the modal is missing, keep the old confirm box. */
      if (!modal || !confirmButton || !cancelButton) {
        if (!window.confirm("Are you sure you want to delete " + itemName + "?")) {
          event.preventDefault();
        }
        return;
      }

      event.preventDefault();
      pendingForm = form;

      if (modalTitle) {
        modalTitle.textContent = "Delete this " + kind + "?";
      }
      modalText.textContent =
        'Are you sure you want to delete "' + itemName + '"? This cannot be undone.';
      modal.hidden = false;
      confirmButton.focus();
    });
  });

  function closeModal() {
    modal.hidden = true;
    pendingForm = null;
  }

  if (confirmButton) {
    confirmButton.addEventListener("click", function () {
      if (pendingForm) {
        /* form.submit() skips the submit event, so it posts straight away. */
        pendingForm.submit();
      }
    });
  }

  if (cancelButton) {
    cancelButton.addEventListener("click", closeModal);
  }

  if (modal) {
    modal.addEventListener("click", function (event) {
      if (event.target === modal) {
        closeModal();
      }
    });
  }

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && modal && !modal.hidden) {
      closeModal();
    }
  });

  /* ----------------------------------------------------------------
     4) SEARCH CLEAR BUTTON
  ---------------------------------------------------------------- */
  var clearButton = document.getElementById("clear-search");
  if (clearButton) {
    clearButton.addEventListener("click", function () {
      var input = document.getElementById("search-input");
      if (input) {
        input.value = "";
        input.focus();
      }
      window.location.href = clearButton.getAttribute("data-url");
    });
  }

  /* ----------------------------------------------------------------
     5) TODAY'S DATE ON THE DASHBOARD
  ---------------------------------------------------------------- */
  var dateElement = document.getElementById("today-date");
  if (dateElement) {
    var options = { weekday: "long", year: "numeric", month: "long", day: "numeric" };
    dateElement.textContent = new Date().toLocaleDateString("en-IN", options);
  }

  /* ----------------------------------------------------------------
     6) EXPORT AND PRINT HELPERS
  ---------------------------------------------------------------- */
  var downloadButton = document.getElementById("download-csv");
  if (downloadButton) {
    downloadButton.addEventListener("click", function () {
      showToast("Preparing CSV download...", "success");
    });
  }

  var printButton = document.getElementById("print-records");
  if (printButton) {
    printButton.addEventListener("click", function () {
      showToast("Opening print preview...", "success");
      window.print();
    });
  }

  /* ----------------------------------------------------------------
     7) AUTOMATIC LOGOUT AFTER INACTIVITY
     The sidebar stores the timeout configured in app.py. Any real
     activity restarts the countdown. The server also checks the
     timeout, so this still works if JavaScript is disabled.
  ---------------------------------------------------------------- */
  var sessionTimeout = document.getElementById("session-timeout");
  if (sessionTimeout) {
    var idleSeconds = parseInt(sessionTimeout.getAttribute("data-seconds"), 10);
    var logoutUrl = sessionTimeout.getAttribute("data-logout-url") || "/logout";

    if (idleSeconds > 0) {
      var idleTimer = null;

      var resetIdleTimer = function () {
        window.clearTimeout(idleTimer);
        idleTimer = window.setTimeout(function () {
          window.location.href = logoutUrl + "?timeout=1";
        }, idleSeconds * 1000);
      };

      ["mousemove", "mousedown", "keydown", "scroll", "touchstart", "click"].forEach(
        function (eventName) {
          document.addEventListener(eventName, resetIdleTimer, { passive: true });
        }
      );

      resetIdleTimer();
    }
  }
});
