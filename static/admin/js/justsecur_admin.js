/* Utilitaires d'ergonomie pour l'administration JUST SECUR (aperçu instantané + tri glisser-déposer) */
document.addEventListener("DOMContentLoaded", function () {
  // 1. Aperçu instantané dès qu'une photo est choisie (ordinateur ou smartphone)
  document.querySelectorAll('input[type="file"][accept*="image"], input[type="file"][name$="image"], input[type="file"][name="photo"], input[type="file"][name="logo"]').forEach((input) => {
    input.addEventListener("change", function () {
      if (!this.files || !this.files.length) return;
      let previewBox = this.parentElement.querySelector(".js-live-preview");
      if (!previewBox) {
        previewBox = document.createElement("div");
        previewBox.className = "js-live-preview";
        previewBox.style.cssText = "display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;";
        this.parentElement.appendChild(previewBox);
      }
      previewBox.innerHTML = "";
      Array.from(this.files).slice(0, 8).forEach((file) => {
        if (!file.type.startsWith("image/")) return;
        const img = document.createElement("img");
        img.style.cssText = "width:96px;height:72px;object-fit:cover;border-radius:6px;border:1px solid #cbd5e1;";
        img.src = URL.createObjectURL(file);
        previewBox.appendChild(img);
      });
    });
  });

  // 2. Réordonnancement par glisser-déposer des photos de galerie inline
  const inlineTable = document.querySelector(".js-sortable-inline table tbody");
  if (inlineTable) {
    let draggedRow = null;
    const syncOrderInputs = () => {
      const rows = Array.from(inlineTable.querySelectorAll("tr.form-row:not(.empty-form)"));
      rows.forEach((row, idx) => {
        const orderInput = row.querySelector('input[name$="-display_order"]');
        if (orderInput) orderInput.value = idx + 1;
      });
    };

    inlineTable.querySelectorAll("tr.form-row:not(.empty-form)").forEach((row) => {
      row.setAttribute("draggable", "true");
      row.addEventListener("dragstart", () => {
        draggedRow = row;
        row.style.opacity = "0.5";
      });
      row.addEventListener("dragend", () => {
        row.style.opacity = "";
        draggedRow = null;
        syncOrderInputs();
      });
      row.addEventListener("dragover", (e) => {
        e.preventDefault();
        if (!draggedRow || draggedRow === row) return;
        const rect = row.getBoundingClientRect();
        const after = e.clientY - rect.top > rect.height / 2;
        inlineTable.insertBefore(draggedRow, after ? row.nextSibling : row);
      });
    });
  }
});
