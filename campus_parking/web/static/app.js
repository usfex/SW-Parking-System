// Optional extras. Every page also works without JavaScript.

// Refresh free spaces every 5 seconds, so nobody has to reload the page.
const live = document.querySelector("[data-live]");
if (live) {
  const address = live.dataset.live === "board" ? "/sign-up" : location.pathname;
  setInterval(async () => {
    if (document.hidden) return;
    try {
      const response = await fetch(address);
      const page = new DOMParser().parseFromString(await response.text(), "text/html");
      const fresh = page.querySelector(`[data-live="${live.dataset.live}"]`);
      if (fresh) live.replaceChildren(...fresh.childNodes);
      live.classList.toggle("stale", !fresh);
    } catch {
      live.classList.add("stale"); // Fade old numbers when the server cannot be reached.
    }
  }, 5000);
}

// Filter every table on the Records page.
document.querySelector("[data-search]")?.addEventListener("input", (event) => {
  const text = event.target.value.trim().toLowerCase();
  for (const row of document.querySelectorAll("tbody tr")) {
    row.hidden = !row.textContent.toLowerCase().includes(text);
  }
});

// Ask before actions that cannot be undone.
for (const form of document.querySelectorAll("[data-confirm]")) {
  form.addEventListener("submit", (event) => {
    if (!confirm(form.dataset.confirm)) event.preventDefault();
  });
}

// On a phone the menu scrolls sideways, so bring the open page's link into view.
const menu = document.querySelector(".menu");
const current = menu?.querySelector("[aria-current]");
if (current) menu.scrollLeft = current.offsetLeft - menu.offsetLeft - 40;

// A guard works at one gate, so keep the chosen parking area between checks.
const gate = document.querySelector("[data-remember-area] select");
if (gate) {
  if (!gate.value) gate.value = sessionStorage.getItem("gate-area") ?? "";
  if (gate.selectedIndex < 0) gate.selectedIndex = 0;
  gate.addEventListener("change", () => sessionStorage.setItem("gate-area", gate.value));
}
