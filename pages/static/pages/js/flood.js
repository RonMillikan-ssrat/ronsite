/* The flood mapping section: image sliders, and live figures from the project's public
 * status.json. Everything from that file is inserted as text, never as HTML. */
(function () {
  "use strict";

  document.querySelectorAll("[data-compare]").forEach(function (box) {
    var input = box.querySelector("input");
    function update() { box.style.setProperty("--split", input.value + "%"); }
    input.addEventListener("input", update);
    update();
  });

  var root = document.getElementById("flood-status");
  if (!root) return;
  var note = root.querySelector("[data-note]");
  var figures = root.querySelector("[data-figures]");

  function day(iso) {
    var t = new Date(iso || "");
    return isNaN(t) ? "Unknown" : t.toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });
  }

  function add(label, value, detail) {
    var item = document.createElement("div");
    [["dt", "", label], ["dd", "", value], ["dd", "flood-detail", detail]].forEach(function (part) {
      if (!part[2]) return;
      var e = document.createElement(part[0]);
      e.className = part[1];
      e.textContent = part[2];
      item.appendChild(e);
    });
    figures.appendChild(item);
  }

  function show(status) {
    var run = status.last_run, model = status.model || {}, tags = model.tags || {};
    var counts = run.counts || {}, monitoring = run.monitoring || {}, found = monitoring.counts || {};
    var refused = counts.gate_failed || 0, failed = counts.failed || 0;

    add("Last run", day(run.finished),
      typeof run.seconds === "number" ? "took " + Math.max(1, Math.round(run.seconds / 60)) + " min" : "");
    add("Scenes mapped", (counts.mapped || 0) + (counts.reused || 0) + " of " + (run.scenes || 0),
      refused + " refused by the calibration check, " + failed + " failed");
    if (tags.best_valid_iou) {
      add("Model score (IoU)", Number(tags.best_valid_iou).toFixed(2),
        "version " + model.version + ", on Sentinel-1 validation data; 1.00 is a perfect match");
    }
    var label = { ok: "OK", warnings: "Warnings", alerts: "Alerts" }[monitoring.status] || "Not checked";
    var parts = [];
    if (found.alert) parts.push(found.alert + (found.alert === 1 ? " alert" : " alerts"));
    if (found.warn) parts.push(found.warn + (found.warn === 1 ? " warning" : " warnings"));
    add("Monitoring", label, parts.length ? parts.join(", ") + " in the last run"
      : monitoring.status === "ok" ? "results are in the expected range" : "");
    figures.hidden = false;
    note.hidden = true;
  }

  note.textContent = "Loading the latest run…";
  fetch(root.dataset.src, { cache: "no-cache" })
    .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
    .then(show)
    .catch(function () {
      figures.textContent = "";
      figures.hidden = true;
      note.hidden = false;
      note.textContent = "The live figures can’t be loaded right now.";
    });
})();
