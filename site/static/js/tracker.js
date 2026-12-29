(function () {
  "use strict";

  const STORAGE_KEY = "oreo-flavor-tasting:tried:v1";
  const rows = Array.from(document.querySelectorAll("[data-flavor-id]"));
  const groups = Array.from(document.querySelectorAll(".collection"));
  const controls = document.querySelector("#controls");
  const search = document.querySelector("#search");
  const category = document.querySelector("#category");
  const status = document.querySelector("#tasting-filter");
  const resetFilters = document.querySelector("#reset-filters");
  const resetProgress = document.querySelector("#reset-progress");
  const storageNotice = document.querySelector("#storage-notice");
  const triedCount = document.querySelector("#tried-count");
  const percent = document.querySelector("#percent");
  const progress = document.querySelector("#progress");
  const progressLabel = document.querySelector("#progress-label");
  const resultsCount = document.querySelector("#results-count");
  const empty = document.querySelector("#empty");
  let tried = new Set();

  function restore() {
    try {
      const stored = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || "[]");
      if (Array.isArray(stored)) {
        tried = new Set(stored.filter(function (id) { return typeof id === "string"; }));
      }
    } catch (error) {
      storageNotice.hidden = false;
    }
  }

  function save() {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(Array.from(tried).sort()));
    } catch (error) {
      storageNotice.hidden = false;
    }
  }

  function updateProgress() {
    const count = rows.filter(function (row) { return tried.has(row.dataset.flavorId); }).length;
    const percentage = rows.length ? Math.round(count * 100 / rows.length) : 0;
    triedCount.textContent = count;
    progress.value = count;
    percent.textContent = percentage + "%";
    progressLabel.textContent = count === 0 ? "Your next cookie awaits." : (rows.length - count) + " flavors left to discover.";
    resetProgress.disabled = tried.size === 0;
    resetProgress.hidden = tried.size === 0;
  }

  function normalized(text) {
    return text.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  }

  function applyFilters() {
    const query = normalized(search.value);
    let visible = 0;
    rows.forEach(function (row) {
      const isTried = tried.has(row.dataset.flavorId);
      const matches = normalized(row.dataset.search).includes(query) &&
        (category.value === "all" || row.dataset.category === category.value) &&
        (status.value === "all" || (status.value === "tried" ? isTried : !isTried));
      row.hidden = !matches;
      if (matches) visible++;
    });
    groups.forEach(function (group) {
      const entries = Array.from(group.querySelectorAll("[data-flavor-id]"));
      const count = entries.filter(function (row) { return !row.hidden; }).length;
      group.hidden = count === 0;
      group.querySelector(".collection-count").textContent = count + " flavor" + (count === 1 ? "" : "s");
    });
    resultsCount.textContent = visible + " of " + rows.length + " flavors";
    empty.hidden = visible !== 0;
    resetFilters.hidden = query === "" && category.value === "all" && status.value === "all";
  }

  function syncCheckboxes() {
    rows.forEach(function (row) {
      const checkbox = row.querySelector(".taste-checkbox");
      checkbox.checked = tried.has(row.dataset.flavorId);
      row.dataset.tried = String(checkbox.checked);
      checkbox.disabled = false;
    });
  }

  restore();
  syncCheckboxes();
  rows.forEach(function (row) {
    const checkbox = row.querySelector(".taste-checkbox");
    checkbox.addEventListener("change", function () {
      if (checkbox.checked) tried.add(row.dataset.flavorId);
      else tried.delete(row.dataset.flavorId);
      row.dataset.tried = String(checkbox.checked);
      save();
      updateProgress();
      applyFilters();
      if (row.hidden) status.focus();
    });
  });
  search.addEventListener("input", applyFilters);
  category.addEventListener("change", applyFilters);
  status.addEventListener("change", applyFilters);
  resetFilters.addEventListener("click", function () {
    search.value = "";
    category.value = "all";
    status.value = "all";
    applyFilters();
    search.focus();
  });
  resetProgress.addEventListener("click", function () {
    if (!window.confirm("Clear all your tasting checkmarks on this browser? This cannot be undone.")) return;
    tried.clear();
    save();
    syncCheckboxes();
    updateProgress();
    applyFilters();
    search.focus();
  });
  controls.hidden = false;
  updateProgress();
  applyFilters();
})();
