(() => {
  "use strict";

  const key = "fdb-theme";
  const system = window.matchMedia("(prefers-color-scheme: dark)");
  let choice;
  try {
    choice = localStorage.getItem(key);
  } catch {
    // The switch still works when browser storage is blocked.
  }

  function render() {
    const dark = choice ? choice === "dark" : system.matches;
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    const toggle = document.getElementById("dark-mode");
    if (toggle) toggle.checked = dark;
  }

  render();
  system.addEventListener("change", render);
  document.addEventListener("DOMContentLoaded", () => {
    render();
    document.getElementById("dark-mode").addEventListener("change", (event) => {
      choice = event.target.checked ? "dark" : "light";
      render();
      try {
        localStorage.setItem(key, choice);
      } catch {
        // Keep this tab's selection for the rest of the session.
      }
    });
  });
})();
