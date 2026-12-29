(function () {
  "use strict";

  const THEME_KEY = "oreo-flavor-tasting:theme:v1";
  const themeSelect = document.querySelector("#theme-select");
  const root = document.documentElement;
  themeSelect.value = ["light", "dark"].includes(root.dataset.theme) ? root.dataset.theme : "system";
  themeSelect.addEventListener("change", function () {
    const preference = themeSelect.value;
    if (preference === "system") delete root.dataset.theme;
    else root.dataset.theme = preference;
    try {
      if (preference === "system") window.localStorage.removeItem(THEME_KEY);
      else window.localStorage.setItem(THEME_KEY, preference);
    } catch (error) { /* The selected theme still works for this session. */ }
  });
  document.querySelector("#theme-controls").hidden = false;
  const printButton = document.querySelector("#print-checklist");
  printButton.addEventListener("click", function () { window.print(); });
  printButton.hidden = false;
  const printRows = Array.from(document.querySelectorAll("[data-print-id]"));
  const printProgress = document.querySelector("#print-progress");

  const STORAGE_KEY = "oreo-flavor-tasting:tried:v1";
  const BACKUP_FORMAT = "oreo-flavor-tasting";
  const BACKUP_VERSION = 2;
  const JOURNAL_KEY = "oreo-flavor-tasting:journal:v1";
  const MAX_NOTES = 1000;
  const MAX_BACKUP_BYTES = 1024 * 1024;
  const VALID_ID = /^oreo-[a-z0-9]+(?:-[a-z0-9]+)*$/;
  const rows = Array.from(document.querySelectorAll("[data-flavor-id]"));
  const categoryGroups = Array.from(document.querySelectorAll("#category-view .collection"));
  const categoryView = document.querySelector("#category-view");
  const historyView = document.querySelector("#history-view");
  const categoryLists = new Map(categoryGroups.map(function (group) {
    return [group.dataset.category, group.querySelector(".flavor-list")];
  }));
  const yearLists = new Map();
  let groups = categoryGroups;
  const controls = document.querySelector("#controls");
  const search = document.querySelector("#search");
  const category = document.querySelector("#category");
  const status = document.querySelector("#tasting-filter");
  const journalFilter = document.querySelector("#journal-filter");
  const journalDialog = document.querySelector("#journal-dialog");
  const journalForm = document.querySelector("#journal-form");
  const journalTitle = document.querySelector("#journal-title");
  const journalRating = document.querySelector("#journal-rating");
  const journalDate = document.querySelector("#journal-date");
  const journalBuy = document.querySelector("#journal-buy");
  const journalNotes = document.querySelector("#journal-notes");
  const journalError = document.querySelector("#journal-error");
  const journalDelete = document.querySelector("#journal-delete");
  let editingRow = null;
  let journal = new Map();
  const country = document.querySelector("#country");
  const releaseYear = document.querySelector("#release-year");
  const availability = document.querySelector("#availability");
  const catalogView = document.querySelector("#catalog-view");
  const resetFilters = document.querySelector("#reset-filters");
  const resetProgress = document.querySelector("#reset-progress");
  const storageNotice = document.querySelector("#storage-notice");
  const backupControls = document.querySelector("#backup-controls");
  const exportProgress = document.querySelector("#export-progress");
  const importProgress = document.querySelector("#import-progress");
  const progressFile = document.querySelector("#progress-file");
  const backupStatus = document.querySelector("#backup-status");
  const triedCount = document.querySelector("#tried-count");
  const percent = document.querySelector("#percent");
  const progress = document.querySelector("#progress");
  const progressLabel = document.querySelector("#progress-label");
  const resultsCount = document.querySelector("#results-count");
  const shareControls = document.querySelector("#share-controls");
  const shareDialog = document.querySelector("#share-dialog");
  const shareCanvas = document.querySelector("#share-card");
  const shareText = document.querySelector("#share-text");
  const shareStatus = document.querySelector("#share-status");
  const shareNative = document.querySelector("#native-share");
  const shareDownload = document.querySelector("#download-share");
  const trackerUrl = document.querySelector('link[rel="canonical"]').href;
  let shareSnapshot = null;
  const empty = document.querySelector("#empty");
  let tried = new Set();

  function validDate(value) {
    if (value === "") return true;
    if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value) || value.startsWith("0000")) return false;
    const date = new Date(value + "T00:00:00Z");
    return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
  }

  function validRecord(record) {
    return record && typeof record === "object" && !Array.isArray(record) &&
      Object.keys(record).length === 4 &&
      [null, "up", "down"].includes(record.rating) &&
      validDate(record.date) &&
      typeof record.notes === "string" && record.notes.length <= MAX_NOTES &&
      ["", "yes", "no", "unsure"].includes(record.buyAgain) &&
      (record.rating !== null || record.date || record.notes.trim() || record.buyAgain);
  }

  function parseJournal(records) {
    if (!records || typeof records !== "object" || Array.isArray(records)) throw new Error("Invalid journal");
    const result = new Map();
    Object.entries(records).forEach(function ([id, record]) {
      if (!VALID_ID.test(id) || !validRecord(record)) throw new Error("Invalid journal entry");
      result.set(id, {rating: record.rating, date: record.date, notes: record.notes, buyAgain: record.buyAgain});
    });
    return result;
  }

  function journalObject() {
    return Object.fromEntries(Array.from(journal).sort(function (a, b) { return a[0].localeCompare(b[0]); }));
  }

  function restore() {
    try {
      const stored = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || "[]");
      if (Array.isArray(stored)) {
        tried = new Set(stored.filter(function (id) { return typeof id === "string" && VALID_ID.test(id); }));
      }
    } catch (error) {
      storageNotice.hidden = false;
    }
    try {
      journal = parseJournal(JSON.parse(window.localStorage.getItem(JOURNAL_KEY) || "{}"));
    } catch (error) {
      storageNotice.hidden = false;
    }
  }

  function saveJournal() {
    try {
      window.localStorage.setItem(JOURNAL_KEY, JSON.stringify(journalObject()));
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

  function collectionStatistics() {
    const total = rows.length;
    const count = rows.filter(function (row) { return tried.has(row.dataset.flavorId); }).length;
    return {count: count, total: total, percentage: total ? Math.round(count * 100 / total) : 0};
  }

  const achievementSection = document.querySelector("#achievements");
  const achievementCards = Array.from(achievementSection.querySelectorAll("[data-achievement]"));
  const achievementDialog = document.querySelector("#achievement-dialog");
  const achievementMarkdown = document.querySelector("#achievement-markdown");
  const achievementStatus = document.querySelector("#achievement-share-status");
  const achievementPreview = document.querySelector("#achievement-badge-preview");

  function updateAchievements(count) {
    const markets = new Set(rows.filter(function (row) {
      return tried.has(row.dataset.flavorId) && row.dataset.marketVerified === "true" &&
        /^[A-Z]{2}$/.test(row.dataset.country);
    }).map(function (row) { return row.dataset.country; }));
    let unlocked = 0;
    achievementCards.forEach(function (card) {
      const goal = Number(card.dataset.goal);
      const value = card.dataset.unit === "markets" ? markets.size : count;
      const earned = value >= goal;
      if (earned) unlocked++;
      card.dataset.unlocked = String(earned);
      card.querySelector(".achievement-state").textContent = earned ? "Unlocked" : "In progress";
      card.querySelector("progress").value = Math.min(value, goal);
      card.querySelector(".achievement-progress").textContent = Math.min(value, goal) + " / " + goal + " " + card.dataset.unit;
      card.querySelector(".achievement-share").disabled = !earned;
    });
    document.querySelector("#achievement-count").textContent = unlocked + " of " + achievementCards.length + " unlocked";
  }

  achievementCards.forEach(function (card) {
    const button = card.querySelector(".achievement-share");
    button.addEventListener("click", function () {
      if (card.dataset.unlocked !== "true") return;
      const title = card.querySelector("h3").textContent;
      achievementPreview.src = button.dataset.badgePreview;
      achievementPreview.alt = "Oreo collector: " + title;
      achievementMarkdown.value = "[![Oreo collector: " + title + "](" + button.dataset.badgeUrl + ")](" + trackerUrl + ")";
      achievementStatus.textContent = "";
      achievementDialog.showModal();
    });
  });
  document.querySelector("#close-achievement").addEventListener("click", function () { achievementDialog.close(); });
  document.querySelector("#copy-achievement").addEventListener("click", async function () {
    try {
      if (!navigator.clipboard || typeof navigator.clipboard.writeText !== "function") throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(achievementMarkdown.value);
      achievementStatus.textContent = "Badge Markdown copied.";
    } catch (error) {
      achievementMarkdown.focus();
      achievementMarkdown.select();
      achievementStatus.textContent = "Copy the selected Markdown using your browser's copy command.";
    }
  });
  achievementSection.hidden = false;

  function updateProgress() {
    const {count, total, percentage} = collectionStatistics();
    updateAchievements(count);
    printRows.forEach(function (row) {
      row.dataset.checked = String(tried.has(row.dataset.printId));
    });
    printProgress.textContent = count + " of " + total + " flavors tasted";
    triedCount.textContent = count;
    progress.value = count;
    percent.textContent = percentage + "%";
    progressLabel.textContent = count === 0 ? "Your next cookie awaits." : (rows.length - count) + " flavors left to discover.";
    resetProgress.disabled = tried.size === 0;
    resetProgress.hidden = tried.size === 0;
  }

  function shareSentence(stats) {
    return "I've tasted " + stats.count + " of " + stats.total + " Oreo flavors (" + stats.percentage + "%)! Track your own cookie collection.";
  }

  function paintShareCard(stats) {
    // The canvas consumes only aggregate counts and the canonical public URL.
    // All artwork is already bundled with the site; no third-party service is called.
    const ctx = shareCanvas.getContext("2d");
    if (!ctx) return false;
    ctx.fillStyle = "#321c13";
    ctx.fillRect(0, 0, 1200, 630);
    ctx.fillStyle = "#f8f2e8";
    ctx.fillRect(20, 20, 1160, 590);
    ctx.fillStyle = "#321c13";
    ctx.fillRect(670, 20, 510, 510);
    const art = document.querySelector(".hero-image");
    if (art && art.complete && art.naturalWidth > 0) {
      // Crop to the cartoon mascots, avoiding the lettering on the left.
      ctx.drawImage(art, art.naturalWidth * 0.56, 0, art.naturalWidth * 0.44, art.naturalHeight, 690, 38, 467, 492);
    } else {
      // A decorative cookie fallback keeps the offline card complete.
      ctx.fillStyle = "#b66a39";
      ctx.beginPath();
      ctx.arc(925, 265, 145, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#fff0ce";
      ctx.beginPath();
      ctx.arc(925, 275, 123, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#74402b";
      ctx.beginPath();
      ctx.arc(925, 255, 123, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#321c13";
      [[880,215],[970,230],[920,295],[1000,285],[859,300]].forEach(function (point) {
        ctx.beginPath(); ctx.arc(point[0], point[1], 9, 0, Math.PI * 2); ctx.fill();
      });
    }
    ctx.fillStyle = "#803409";
    ctx.font = "bold 24px system-ui, sans-serif";
    ctx.fillText("OREO FLAVOR TASTING", 58, 72);
    ctx.fillStyle = "#2c1912";
    ctx.font = "bold 43px Georgia, serif";
    ctx.fillText("My cookie collection", 58, 132, 570);
    ctx.font = "bold 104px system-ui, sans-serif";
    ctx.fillText(stats.count + " / " + stats.total, 58, 265, 570);
    ctx.fillStyle = "#705a4f";
    ctx.font = "30px system-ui, sans-serif";
    ctx.fillText("flavors tasted", 64, 310);
    ctx.fillStyle = "#31674c";
    ctx.font = "bold 42px system-ui, sans-serif";
    ctx.fillText(stats.percentage + "% complete", 58, 378);
    ctx.fillStyle = "#e0d2c2";
    ctx.fillRect(58, 405, 558, 18);
    ctx.fillStyle = "#31674c";
    ctx.fillRect(58, 405, stats.total ? 558 * stats.count / stats.total : 0, 18);
    ctx.fillStyle = "#705a4f";
    ctx.font = "23px system-ui, sans-serif";
    ctx.fillText((stats.total - stats.count) + " flavors left to discover", 58, 473, 558);
    ctx.fillStyle = "#321c13";
    ctx.fillRect(20, 530, 1160, 80);
    ctx.fillStyle = "#f8f2e8";
    ctx.font = "bold 25px system-ui, sans-serif";
    ctx.fillText("Start your own collection", 58, 563);
    ctx.font = "23px system-ui, sans-serif";
    ctx.fillText(trackerUrl, 58, 592, 1110);
    ctx.font = "18px system-ui, sans-serif";
    ctx.textAlign = "right";
    ctx.fillText("Independent fan project · Cafecito Software", 1140, 563, 570);
    ctx.textAlign = "left";
    shareCanvas.setAttribute("aria-label", stats.count + " of " + stats.total + " flavors tasted, " + stats.percentage + " percent complete. " + trackerUrl);
    return true;
  }

  function openShare() {
    shareSnapshot = collectionStatistics();
    shareText.value = shareSentence(shareSnapshot) + " " + trackerUrl;
    shareStatus.textContent = "";
    shareNative.hidden = typeof navigator.share !== "function";
    shareCanvas.hidden = true;
    shareDownload.hidden = true;
    try {
      if (paintShareCard(shareSnapshot)) {
        shareCanvas.hidden = false;
        shareDownload.hidden = false;
      }
    } catch (error) {
      // The text share remains available even if canvas is blocked.
    }
    shareDialog.showModal();
  }

  async function copyShare() {
    try {
      if (!navigator.clipboard || typeof navigator.clipboard.writeText !== "function") throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(shareText.value);
      shareStatus.textContent = "Shareable text copied.";
    } catch (error) {
      shareText.focus();
      shareText.select();
      // Readonly selected text is a dependable manual fallback on restricted browsers.
      shareStatus.textContent = "Copy the selected text using your browser's copy command.";
    }
  }

  async function nativeShare() {
    if (!shareSnapshot) return;
    try {
      await navigator.share({title: "Oreo Flavor Tasting", text: shareSentence(shareSnapshot), url: trackerUrl});
      shareStatus.textContent = "Share request completed.";
    } catch (error) {
      shareStatus.textContent = error && error.name === "AbortError" ? "Sharing canceled." : "Native sharing unavailable. Use Copy text or Download PNG card.";
    }
  }

  function downloadShare() {
    try {
      const png = shareCanvas.toDataURL("image/png");
      if (!png.startsWith("data:image/png;base64,")) throw new Error("PNG unavailable");
      const link = document.createElement("a");
      link.href = png;
      link.download = "oreo-collection-progress.png";
      document.body.appendChild(link);
      link.click();
      link.remove();
      shareStatus.textContent = "Progress card download started.";
    } catch (error) {
      shareStatus.textContent = "Image export unavailable. You can still copy the shareable text.";
    }
  }

  document.querySelector("#open-share").addEventListener("click", openShare);
  document.querySelector("#close-share").addEventListener("click", function () { shareDialog.close(); });
  document.querySelector("#copy-share").addEventListener("click", copyShare);
  shareNative.addEventListener("click", nativeShare);
  shareDownload.addEventListener("click", downloadShare);
  shareControls.hidden = false;

  function exportBackup() {
    const backup = {
      format: BACKUP_FORMAT,
      version: BACKUP_VERSION,
      triedIds: Array.from(tried).sort(),
      journal: journalObject()
    };
    const url = URL.createObjectURL(new Blob([JSON.stringify(backup, null, 2) + "\n"], {
      type: "application/json"
    }));
    const link = document.createElement("a");
    link.href = url;
    link.download = "oreo-tasting-progress.json";
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    backupStatus.textContent = "Backup download started.";
  }

  async function importBackup(file) {
    if (file.size > MAX_BACKUP_BYTES) {
      backupStatus.textContent = "Backup is too large (maximum 1 MB). No changes were made.";
      return;
    }
    try {
      const backup = JSON.parse(await file.text());
      if (!backup || backup.format !== BACKUP_FORMAT || ![1, BACKUP_VERSION].includes(backup.version) ||
          !Array.isArray(backup.triedIds) ||
          !backup.triedIds.every(function (id) { return typeof id === "string" && VALID_ID.test(id); })) {
        throw new Error("Invalid backup format");
      }
      // Validate the complete backup before changing either store.
      const importedJournal = backup.version === 2 ? parseJournal(backup.journal) : new Map();
      const before = tried.size;
      let addedEntries = 0;
      let conflicts = 0;
      backup.triedIds.forEach(function (id) { tried.add(id); });
      importedJournal.forEach(function (record, id) {
        if (!journal.has(id)) {
          journal.set(id, record);
          addedEntries++;
        } else if (JSON.stringify(journal.get(id)) !== JSON.stringify(record)) {
          conflicts++;
        }
      });
      save();
      if (addedEntries) saveJournal();
      syncCheckboxes();
      syncJournal();
      updateProgress();
      applyFilters();
      const added = tried.size - before;
      backupStatus.textContent = "Backup merged: " + added + " new checkmark" +
        (added === 1 ? "" : "s") + " added; " + addedEntries + " journal entries added. Existing progress and notes kept." +
        (conflicts ? " " + conflicts + " conflicting journal entries skipped." : "") +
        (storageNotice.hidden ? "" : " Changes may only last for this session.");
    } catch (error) {
      backupStatus.textContent = "Could not read a valid version 1 or 2 progress backup. No changes were made.";
    }
  }

  function normalized(text) {
    return text.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
  }

  function yearOrder(a, b) {
    if (a === b) return 0;
    if (a === "unknown") return 1;
    if (b === "unknown") return -1;
    return Number(b) - Number(a);
  }

  function setupDiscovery() {
    const countries = Array.from(new Set(rows.map(function (row) { return row.dataset.country; })));
    const years = Array.from(new Set(rows.map(function (row) { return row.dataset.year; }))).sort(yearOrder);
    let regions;
    try {
      regions = new Intl.DisplayNames(["en"], {type: "region"});
    } catch (error) {
      regions = null;
    }
    const countryOptions = countries.map(function (code) {
      return {code: code, label: code === "unknown" ? "Unknown / regional" : (regions ? regions.of(code) : code)};
    }).sort(function (a, b) {
      if (a.code === "unknown") return 1;
      if (b.code === "unknown") return -1;
      return a.label.localeCompare(b.label);
    });
    countryOptions.forEach(function (item) { country.add(new Option(item.label, item.code)); });
    years.forEach(function (year) {
      const title = year === "unknown" ? "Year unknown" : year;
      releaseYear.add(new Option(title, year));
      const group = document.createElement("section");
      group.className = "collection";
      group.dataset.historyYear = year;
      group.setAttribute("aria-labelledby", "history-" + year);
      const heading = document.createElement("div");
      heading.className = "collection-heading";
      const name = document.createElement("h3");
      name.id = "history-" + year;
      name.textContent = title;
      const count = document.createElement("span");
      count.className = "collection-count";
      heading.append(name, count);
      const list = document.createElement("ul");
      list.className = "flavor-list";
      group.append(heading, list);
      historyView.append(group);
      yearLists.set(year, list);
    });
  }

  function updateView() {
    const byYear = catalogView.value === "year";
    rows.forEach(function (row) {
      const list = byYear ? yearLists.get(row.dataset.year) : categoryLists.get(row.dataset.category);
      list.append(row);
    });
    categoryView.hidden = byYear;
    historyView.hidden = !byYear;
    groups = byYear ? Array.from(historyView.querySelectorAll(".collection")) : categoryGroups;
    applyFilters();
  }

  function applyFilters() {
    const query = normalized(search.value);
    let visible = 0;
    rows.forEach(function (row) {
      const isTried = tried.has(row.dataset.flavorId);
      const record = journal.get(row.dataset.flavorId);
      const journalMatch = journalFilter.value === "all" ||
        (journalFilter.value === "recorded" && !!record) ||
        (journalFilter.value === "favorites" && record && record.buyAgain === "yes") ||
        (journalFilter.value === "liked" && record && record.rating === "up") ||
        (journalFilter.value === "disliked" && record && record.rating === "down");
      const matches = journalMatch && normalized(row.dataset.search).includes(query) &&
        (category.value === "all" || row.dataset.category === category.value) &&
        (country.value === "all" || row.dataset.country === country.value) &&
        (releaseYear.value === "all" || row.dataset.year === releaseYear.value) &&
        (availability.value === "all" || row.dataset.availability === availability.value) &&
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
    resetFilters.hidden = query === "" && [category, country, releaseYear, availability, status, journalFilter].every(function (filter) {
      return filter.value === "all";
    }) && catalogView.value === "collection";
  }

  function syncCheckboxes() {
    rows.forEach(function (row) {
      const checkbox = row.querySelector(".taste-checkbox");
      checkbox.checked = tried.has(row.dataset.flavorId);
      row.dataset.tried = String(checkbox.checked);
      checkbox.disabled = false;
    });
  }

  function syncJournal() {
    rows.forEach(function (row) {
      const record = journal.get(row.dataset.flavorId);
      const button = row.querySelector(".journal-edit");
      const name = row.querySelector(".flavor-info strong").textContent;
      const parts = [];
      if (record) {
        if (record.rating !== null) parts.push(record.rating === "up" ? "👍 Thumbs up" : "👎 Thumbs down");
        if (record.date) parts.push(record.date);
        if (record.buyAgain) parts.push({yes: "Would buy again", no: "Would not buy again", unsure: "Maybe buy again"}[record.buyAgain]);
        if (record.notes.trim()) parts.push("Notes saved");
      }
      button.textContent = record ? "Edit tasting notes" : "Add tasting notes";
      button.setAttribute("aria-label", button.textContent + " for " + name);
      row.querySelector(".journal-summary").textContent = parts.join(" · ");
      row.querySelector(".journal-row").hidden = false;
    });
  }

  function openJournal(row) {
    editingRow = row;
    const record = journal.get(row.dataset.flavorId);
    journalTitle.textContent = "Tasting notes: " + row.querySelector(".flavor-info strong").textContent;
    journalRating.querySelectorAll("input").forEach(function (option) {
      option.checked = option.value === (record && record.rating !== null ? record.rating : "");
    });
    journalDate.value = record ? record.date : "";
    journalBuy.value = record ? record.buyAgain : "";
    journalNotes.value = record ? record.notes : "";
    journalError.hidden = true;
    journalDelete.hidden = !record;
    journalDialog.showModal();
  }

  function finishJournal() {
    const row = editingRow;
    journalDialog.close();
    syncJournal();
    applyFilters();
    if (row && row.hidden) {
      const next = Array.from(document.querySelectorAll("[data-flavor-id]")).find(function (entry) {
        return !entry.hidden && entry.getBoundingClientRect().bottom > 0 && entry.getBoundingClientRect().top < window.innerHeight;
      });
      (next ? next.querySelector(".journal-edit") : journalFilter).focus({preventScroll: true});
    }
    editingRow = null;
  }

  journalForm.addEventListener("submit", function (event) {
    event.preventDefault();
    if (!editingRow) return;
    const id = editingRow.dataset.flavorId;
    const record = {rating: journalRating.querySelector("input:checked").value || null,
      date: journalDate.value, notes: journalNotes.value.trim(), buyAgain: journalBuy.value};
    if (!validRecord(record)) {
      journalError.textContent = "Enter at least one valid field, or use Delete entry to remove saved notes.";
      journalError.hidden = false;
      return;
    }
    journal.set(id, record);
    saveJournal();
    finishJournal();
  });
  document.querySelector("#journal-cancel").addEventListener("click", function () { journalDialog.close(); editingRow = null; });
  journalDialog.addEventListener("cancel", function () { editingRow = null; });
  journalDelete.addEventListener("click", function () {
    if (!editingRow || !window.confirm("Delete this tasting journal entry? Your checkmark will stay unchanged.")) return;
    journal.delete(editingRow.dataset.flavorId);
    saveJournal();
    finishJournal();
  });

  setupDiscovery();
  restore();
  syncCheckboxes();
  syncJournal();
  rows.forEach(function (row) {
    row.querySelector(".journal-edit").addEventListener("click", function () { openJournal(row); });
    const checkbox = row.querySelector(".taste-checkbox");
    checkbox.addEventListener("change", function () {
      if (checkbox.checked) tried.add(row.dataset.flavorId);
      else tried.delete(row.dataset.flavorId);
      row.dataset.tried = String(checkbox.checked);
      // Keep nearby flavors in view and move keyboard focus without scrolling
      // to the filters when a checked/unchecked row disappears.
      const visible = Array.from(document.querySelectorAll("[data-flavor-id]")).filter(function (entry) {
        return !entry.hidden;
      });
      const index = visible.indexOf(row);
      const next = visible[index + 1];
      const previous = visible[index - 1];
      const anchor = next && next.getBoundingClientRect().top < window.innerHeight ? next : (previous || next);
      const before = anchor ? anchor.getBoundingClientRect().top : 0;
      save();
      updateProgress();
      applyFilters();
      if (row.hidden) {
        if (anchor && !anchor.hidden) {
          anchor.querySelector(".taste-checkbox").focus({preventScroll: true});
          window.scrollBy({top: anchor.getBoundingClientRect().top - before, behavior: "instant"});
        } else {
          status.focus({preventScroll: true});
        }
      }
    });
  });
  search.addEventListener("input", applyFilters);
  category.addEventListener("change", applyFilters);
  status.addEventListener("change", applyFilters);
  journalFilter.addEventListener("change", applyFilters);
  country.addEventListener("change", applyFilters);
  releaseYear.addEventListener("change", applyFilters);
  availability.addEventListener("change", applyFilters);
  catalogView.addEventListener("change", updateView);
  resetFilters.addEventListener("click", function () {
    search.value = "";
    [category, country, releaseYear, availability, status, journalFilter].forEach(function (filter) { filter.value = "all"; });
    catalogView.value = "collection";
    updateView();
    search.focus();
  });
  resetProgress.addEventListener("click", function () {
    if (!window.confirm("Clear all your tasting checkmarks on this browser? Your journal entries will be kept.")) return;
    tried.clear();
    save();
    syncCheckboxes();
    updateProgress();
    applyFilters();
    search.focus();
  });
  exportProgress.addEventListener("click", exportBackup);
  importProgress.addEventListener("click", function () { progressFile.click(); });
  progressFile.addEventListener("change", async function () {
    const file = progressFile.files[0];
    progressFile.value = "";
    if (!file) return;
    importProgress.disabled = true;
    try {
      await importBackup(file);
    } finally {
      importProgress.disabled = false;
    }
  });
  backupControls.hidden = false;
  controls.hidden = false;
  updateProgress();
  applyFilters();
})();
