/* Interactive Model-vs-Drawing Overlay & Concrete/Steel Verification Lab */
(function () {
  const ROOT_ID = "drawingCompareLab";
  const MANIFEST_URL = "../_static/drawing_overlays/manifest.json?v=20261212b";

  const state = {
    category: "all",
    viewMode: "overlay", // "overlay" | "swipe" | "drawing" | "model"
    structPreset: "auto", // "auto" | "all" | "conc" | "steel" | "conc_steel"
    layers: { grid: true, arch: true, concrete: true, steel: true },
    modelOpacity: 0.92,
    scanDim: 0.78,
    swipePct: 50,
    showNudge: false,
    nudges: {}, // viewId -> { dx, dy, scale }
    zooms: {}, // viewId -> { scale, tx, ty }
  };

  function resolveUrl(rel) {
    return `../_static/${rel}`;
  }

  function layersForPreset(preset, fallbackDefault) {
    const eff = preset === "auto" ? (fallbackDefault || "all") : preset;
    if (eff === "conc") return { grid: true, arch: false, concrete: true, steel: false };
    if (eff === "steel") return { grid: true, arch: false, concrete: false, steel: true };
    if (eff === "conc_steel") return { grid: true, arch: false, concrete: true, steel: true };
    return { grid: true, arch: true, concrete: true, steel: true };
  }

  function applyStructPreset(preset) {
    state.structPreset = preset;
    if (preset !== "auto") {
      state.layers = layersForPreset(preset, "all");
    }
  }

  function applyLayerVisibility(svgEl, view) {
    if (!svgEl) return;
    const activeLayers = state.structPreset === "auto"
      ? layersForPreset("auto", view && view.default_preset)
      : state.layers;
    svgEl.querySelectorAll("g[data-layer]").forEach((g) => {
      const name = g.getAttribute("data-layer");
      g.style.display = activeLayers[name] === false ? "none" : "";
    });
  }

  function applyCardVisuals(card, view) {
    const stage = card.querySelector(".dc-stage");
    const stageInner = card.querySelector(".dc-stage-inner");
    const img = card.querySelector(".dc-scan-img");
    const svgWrap = card.querySelector(".dc-svg-wrap");
    const svgEl = svgWrap ? svgWrap.querySelector("svg") : null;
    const handle = card.querySelector(".dc-swipe-handle");
    const badgeR = card.querySelector(".dc-badge.right");
    const zoomReadout = card.querySelector(".dc-zoom-readout");
    const nudge = state.nudges[view.id] || { dx: 0, dy: 0, scale: 100 };
    const zState = state.zooms[view.id] || { scale: 1, tx: 0, ty: 0 };

    if (stage) {
      stage.classList.toggle("model-dark", state.viewMode === "model");
      stage.classList.toggle("is-zoomed", zState.scale > 1.01);
    }
    if (stageInner) {
      stageInner.style.transform = `translate(${zState.tx || 0}px, ${zState.ty || 0}px) scale(${zState.scale || 1})`;
    }
    if (zoomReadout) {
      zoomReadout.textContent = `${(zState.scale || 1).toFixed(1)}×`;
    }
    if (img) {
      if (state.viewMode === "model") {
        img.style.opacity = "0.08";
      } else if (state.viewMode === "drawing") {
        img.style.opacity = "1.0";
      } else {
        img.style.opacity = String(state.scanDim);
      }
    }
    if (svgWrap) {
      if (state.viewMode === "drawing") {
        svgWrap.style.opacity = "0";
      } else {
        svgWrap.style.opacity = String(state.modelOpacity);
      }
      if (state.viewMode === "swipe") {
        const rightInset = Math.max(0, 100 - state.swipePct);
        svgWrap.style.clipPath = `inset(0 0 0 ${100 - rightInset}%)`;
      } else {
        svgWrap.style.clipPath = "none";
      }
      const sc = (nudge.scale || 100) / 100.0;
      svgWrap.style.transform = `translate(${nudge.dx || 0}px, ${nudge.dy || 0}px) scale(${sc})`;
    }
    if (handle) {
      handle.style.display = state.viewMode === "swipe" ? "block" : "none";
      handle.style.left = `${state.swipePct}%`;
    }
    if (badgeR) {
      const effPreset = state.structPreset === "auto" ? (view.default_preset || "all") : state.structPreset;
      const tag = effPreset === "conc"
        ? "Concrete Only (Blue)"
        : effPreset === "steel"
        ? "Steel Only (Orange)"
        : effPreset === "conc_steel"
        ? "Concrete + Steel"
        : "Model: Arch + Concrete + Steel";
      badgeR.textContent = tag;
      badgeR.style.opacity = state.viewMode === "drawing" ? "0.25" : "1";
    }
    applyLayerVisibility(svgEl, view);

    const nudgeBar = card.querySelector(".dc-nudge-bar");
    if (nudgeBar) {
      nudgeBar.style.display = state.showNudge ? "flex" : "none";
    }
  }

  function buildCard(view) {
    const card = document.createElement("article");
    card.className = "dc-card";
    card.dataset.viewId = view.id;

    const concHref = `../library-3d.html?cam=${encodeURIComponent(view.cam_preset)}&structure=concrete`;
    const steelHref = `../library-3d.html?cam=${encodeURIComponent(view.cam_preset)}&structure=steel`;
    const fullHref = `../library-3d.html?cam=${encodeURIComponent(view.cam_preset)}&structure=off`;

    const c = view.counts || { arch: {}, concrete: {}, steel: {} };
    const statText = `Arch ${((c.arch.cut || 0) + (c.arch.proj || 0))} · Concrete ${((c.concrete.cut || 0) + (c.concrete.proj || 0))} · Steel ${((c.steel.cut || 0) + (c.steel.proj || 0))} segs`;

    card.innerHTML = `
      <header class="dc-card-hdr">
        <div>
          <h3 class="dc-card-title">${view.sheet} &mdash; ${view.title}</h3>
          <div class="dc-card-meta">${view.width}&times;${view.height} &middot; ${statText}</div>
        </div>
        <div class="dc-group">
          <button type="button" class="dc-btn" data-zoom="out" title="Zoom Out">&minus;</button>
          <span class="dc-zoom-readout">1.0&times;</span>
          <button type="button" class="dc-btn" data-zoom="in" title="Zoom In (1x–6x)">+</button>
          <button type="button" class="dc-btn" data-zoom="reset" title="Reset Zoom">1&times;</button>
          <a class="dc-btn conc active" href="${concHref}" target="_blank" rel="noopener">3D Concrete</a>
          <a class="dc-btn steel active" href="${steelHref}" target="_blank" rel="noopener">3D Steel</a>
          <a class="dc-btn" href="${fullHref}" target="_blank" rel="noopener">3D Full</a>
          <a class="dc-btn" href="${resolveUrl(view.proof)}" target="_blank" rel="noopener">Proof PNG</a>
        </div>
      </header>
      <div class="dc-stage">
        <div class="dc-stage-inner">
          <img class="dc-scan-img" src="${resolveUrl(view.drawing)}" alt="${view.sheet} scan" loading="lazy" />
          <div class="dc-svg-wrap" data-svg-url="${resolveUrl(view.svg)}"></div>
          <div class="dc-swipe-handle"><div class="dc-swipe-knob">&#8644;</div></div>
          <div class="dc-badge left">Archival Drawing (${view.sheet})</div>
          <div class="dc-badge right">Model: Arch + Concrete + Steel</div>
        </div>
      </div>
      <div class="dc-nudge-bar" style="display:none;">
        <span>Reg Cal: scale_x=${view.scale_x} scale_y=${view.scale_y} origin=(${view.origin_x}, ${view.origin_y})</span>
        <label>dX(px) <input type="number" step="1" value="0" data-nudge="dx"></label>
        <label>dY(px) <input type="number" step="1" value="0" data-nudge="dy"></label>
        <label>Scale% <input type="number" step="0.5" value="100" data-nudge="scale"></label>
        <button type="button" class="dc-btn" data-copy-cal="1">Copy Cal JSON</button>
      </div>
      <footer class="dc-card-foot">
        <span>${view.focus_note || ""}</span>
      </footer>
    `;

    const stage = card.querySelector(".dc-stage");
    const stageInner = card.querySelector(".dc-stage-inner");
    const handle = card.querySelector(".dc-swipe-handle");
    let dragging = false;
    function setSwipeFromEvent(e) {
      const rect = stageInner.getBoundingClientRect();
      const clientX = e.touches ? e.touches[0].clientX : e.clientX;
      const pct = Math.max(0, Math.min(100, ((clientX - rect.left) / rect.width) * 100));
      state.swipePct = Math.round(pct);
      card.closest(".dc-lab").querySelectorAll(".dc-card").forEach((el) => {
        const sWrap = el.querySelector(".dc-svg-wrap");
        const hEl = el.querySelector(".dc-swipe-handle");
        if (state.viewMode === "swipe" && sWrap && hEl) {
          sWrap.style.clipPath = `inset(0 0 0 ${state.swipePct}%)`;
          hEl.style.left = `${state.swipePct}%`;
        }
      });
    }
    if (handle) {
      handle.addEventListener("mousedown", (e) => { dragging = true; e.preventDefault(); });
      window.addEventListener("mousemove", (e) => { if (dragging) setSwipeFromEvent(e); });
      window.addEventListener("mouseup", () => { dragging = false; });
    }

    // Per-card synchronized 1x-6x Zoom + Pan (locks scan & SVG overlay together)
    function updateZoom(nextScale) {
      if (!state.zooms[view.id]) state.zooms[view.id] = { scale: 1, tx: 0, ty: 0 };
      const z = state.zooms[view.id];
      z.scale = Math.max(1.0, Math.min(6.0, nextScale));
      if (z.scale <= 1.01) {
        z.scale = 1.0;
        z.tx = 0;
        z.ty = 0;
      }
      applyCardVisuals(card, view);
    }
    card.querySelectorAll("[data-zoom]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cur = (state.zooms[view.id] && state.zooms[view.id].scale) || 1.0;
        if (btn.dataset.zoom === "in") updateZoom(cur * 1.4);
        else if (btn.dataset.zoom === "out") updateZoom(cur / 1.4);
        else updateZoom(1.0);
      });
    });
    if (stage) {
      let panning = false;
      let startX = 0, startY = 0, origTx = 0, origTy = 0;
      stage.addEventListener("wheel", (e) => {
        if (!e.ctrlKey && !e.altKey && ((state.zooms[view.id] && state.zooms[view.id].scale) || 1.0) <= 1.01) return;
        e.preventDefault();
        const cur = (state.zooms[view.id] && state.zooms[view.id].scale) || 1.0;
        updateZoom(cur * (e.deltaY < 0 ? 1.18 : 1 / 1.18));
      }, { passive: false });
      stage.addEventListener("mousedown", (e) => {
        const z = state.zooms[view.id];
        if (!z || z.scale <= 1.01 || e.target.closest(".dc-swipe-handle")) return;
        panning = true;
        startX = e.clientX;
        startY = e.clientY;
        origTx = z.tx || 0;
        origTy = z.ty || 0;
        e.preventDefault();
      });
      window.addEventListener("mousemove", (e) => {
        if (!panning) return;
        const z = state.zooms[view.id];
        z.tx = origTx + (e.clientX - startX);
        z.ty = origTy + (e.clientY - startY);
        applyCardVisuals(card, view);
      });
      window.addEventListener("mouseup", () => { panning = false; });
    }

    card.querySelectorAll("[data-nudge]").forEach((inp) => {
      inp.addEventListener("input", () => {
        if (!state.nudges[view.id]) state.nudges[view.id] = { dx: 0, dy: 0, scale: 100 };
        state.nudges[view.id][inp.dataset.nudge] = parseFloat(inp.value) || 0;
        applyCardVisuals(card, view);
      });
    });

    const copyBtn = card.querySelector("[data-copy-cal]");
    if (copyBtn) {
      copyBtn.addEventListener("click", () => {
        const n = state.nudges[view.id] || { dx: 0, dy: 0, scale: 100 };
        const factor = (n.scale || 100) / 100.0;
        const cal = {
          id: view.id,
          scale_x: Number((view.scale_x * factor).toFixed(3)),
          scale_y: Number((view.scale_y * factor).toFixed(3)),
          origin_x: Number((view.origin_x + (n.dx || 0)).toFixed(1)),
          origin_y: Number((view.origin_y + (n.dy || 0)).toFixed(1)),
        };
        if (navigator.clipboard) navigator.clipboard.writeText(JSON.stringify(cal, null, 2));
        copyBtn.textContent = "Copied!";
        setTimeout(() => { copyBtn.textContent = "Copy Cal JSON"; }, 1400);
      });
    }

    // Fetch inline multi-layer SVG once so Concrete/Steel/Arch <g> toggles work instantaneously
    const svgWrap = card.querySelector(".dc-svg-wrap");
    fetch(svgWrap.dataset.svgUrl)
      .then((r) => r.text())
      .then((svgText) => {
        svgWrap.innerHTML = svgText;
        applyCardVisuals(card, view);
      })
      .catch(() => {
        svgWrap.innerHTML = "";
      });

    applyCardVisuals(card, view);
    return card;
  }

  function mountDrawingCompareLab() {
    const root = document.getElementById(ROOT_ID);
    if (!root) return;

    fetch(MANIFEST_URL)
      .then((r) => r.json())
      .then((data) => {
        const views = data.views || [];
        root.innerHTML = `
          <div class="dc-lab">
            <div class="dc-controls">
              <div class="dc-group" id="dcCatBtns">
                <span class="dc-lbl">Sheets:</span>
                <button type="button" class="dc-btn active" data-cat="all">All (${views.length})</button>
                <button type="button" class="dc-btn" data-cat="plan">Plans</button>
                <button type="button" class="dc-btn" data-cat="elevation">Elevations</button>
                <button type="button" class="dc-btn" data-cat="section">Sections</button>
                <button type="button" class="dc-btn" data-cat="structural">S-Series</button>
              </div>
              <div class="dc-group" id="dcStructBtns">
                <span class="dc-lbl">Focus:</span>
                <button type="button" class="dc-btn active" data-spreset="auto" title="Default per sheet (Concrete Only on S2/S3/S4, Conc+Steel on S5)">Sheet Default</button>
                <button type="button" class="dc-btn" data-spreset="all">All Systems</button>
                <button type="button" class="dc-btn conc" data-spreset="conc">Concrete Only</button>
                <button type="button" class="dc-btn steel" data-spreset="steel">Steel Only</button>
                <button type="button" class="dc-btn" data-spreset="conc_steel">Concrete + Steel</button>
              </div>
              <div class="dc-group" id="dcModeBtns">
                <span class="dc-lbl">View:</span>
                <button type="button" class="dc-btn active" data-vmode="overlay">Overlay</button>
                <button type="button" class="dc-btn" data-vmode="swipe">Swipe</button>
                <button type="button" class="dc-btn" data-vmode="drawing">Drawing</button>
                <button type="button" class="dc-btn" data-vmode="model">Model Blueprint</button>
                <button type="button" class="dc-btn" id="dcNudgeToggle">Cal Adjust</button>
              </div>
              <div class="dc-group" id="dcLayerChecks">
                <label class="dc-chip-check"><input type="checkbox" data-lcheck="arch" checked><span class="dc-swatch" style="background:#dc2626"></span>Arch</label>
                <label class="dc-chip-check"><input type="checkbox" data-lcheck="concrete" checked><span class="dc-swatch" style="background:#0284c7"></span>Concrete</label>
                <label class="dc-chip-check"><input type="checkbox" data-lcheck="steel" checked><span class="dc-swatch" style="background:#ea580c"></span>Steel</label>
                <label class="dc-chip-check"><input type="checkbox" data-lcheck="grid" checked><span class="dc-swatch" style="background:#16a34a"></span>Grid</label>
                <span class="dc-slider-wrap">
                  <span>Model</span>
                  <input type="range" id="dcOpacitySlider" min="0.15" max="1" step="0.05" value="0.92" />
                </span>
              </div>
            </div>
            <div class="dc-grid" id="dcGrid"></div>
          </div>
        `;

        const grid = root.querySelector("#dcGrid");
        const cardEntries = views.map((v) => ({ view: v, card: buildCard(v) }));

        function renderGrid() {
          grid.innerHTML = "";
          cardEntries.forEach(({ view, card }) => {
            const show = state.category === "all" || view.category === state.category;
            if (show) {
              applyCardVisuals(card, view);
              grid.appendChild(card);
            }
          });
        }

        function refreshAllCards() {
          cardEntries.forEach(({ view, card }) => applyCardVisuals(card, view));
          root.querySelectorAll("[data-lcheck]").forEach((cb) => {
            cb.checked = state.layers[cb.dataset.lcheck] !== false;
          });
        }

        root.querySelectorAll("[data-cat]").forEach((btn) => {
          btn.addEventListener("click", () => {
            state.category = btn.dataset.cat;
            root.querySelectorAll("[data-cat]").forEach((b) => b.classList.toggle("active", b === btn));
            renderGrid();
          });
        });

        root.querySelectorAll("[data-spreset]").forEach((btn) => {
          btn.addEventListener("click", () => {
            applyStructPreset(btn.dataset.spreset);
            root.querySelectorAll("[data-spreset]").forEach((b) => b.classList.toggle("active", b === btn));
            refreshAllCards();
          });
        });

        root.querySelectorAll("[data-vmode]").forEach((btn) => {
          btn.addEventListener("click", () => {
            state.viewMode = btn.dataset.vmode;
            root.querySelectorAll("[data-vmode]").forEach((b) => b.classList.toggle("active", b === btn));
            refreshAllCards();
          });
        });

        const nudgeBtn = root.querySelector("#dcNudgeToggle");
        nudgeBtn.addEventListener("click", () => {
          state.showNudge = !state.showNudge;
          nudgeBtn.classList.toggle("active", state.showNudge);
          refreshAllCards();
        });

        root.querySelectorAll("[data-lcheck]").forEach((cb) => {
          cb.addEventListener("change", () => {
            state.layers[cb.dataset.lcheck] = cb.checked;
            state.structPreset = "custom";
            root.querySelectorAll("[data-spreset]").forEach((b) => b.classList.remove("active"));
            refreshAllCards();
          });
        });

        const opSlider = root.querySelector("#dcOpacitySlider");
        opSlider.addEventListener("input", () => {
          state.modelOpacity = parseFloat(opSlider.value);
          refreshAllCards();
        });

        renderGrid();
      })
      .catch((err) => {
        root.innerHTML = `<p style="color:#fca5a5;">Failed to load drawing overlay manifest: ${err}</p>`;
      });
  }

  function mountCyclesWipes() {
    document.querySelectorAll(".dc-sec-wipe-card").forEach((card) => {
      const stage = card.querySelector(".dc-sec-wipe-stage");
      const topLayer = card.querySelector(".dc-sec-wipe-top");
      const handle = card.querySelector(".dc-swipe-handle");
      if (!stage || !topLayer || !handle) return;

      let pct = 50;
      const setPct = (next) => {
        pct = Math.max(0, Math.min(100, next));
        topLayer.style.clipPath = `inset(0 0 0 ${pct}%)`;
        handle.style.left = `${pct}%`;
        card.querySelectorAll("[data-wipe-snap]").forEach((btn) => {
          btn.classList.toggle("active", Math.abs(parseFloat(btn.dataset.wipeSnap) - pct) < 1.0);
        });
      };
      setPct(50);

      let dragging = false;
      const updateFromClientX = (clientX) => {
        const rect = stage.getBoundingClientRect();
        if (rect.width > 0) {
          setPct(((clientX - rect.left) / rect.width) * 100.0);
        }
      };

      stage.addEventListener("pointerdown", (e) => {
        dragging = true;
        stage.setPointerCapture(e.pointerId);
        updateFromClientX(e.clientX);
      });
      stage.addEventListener("pointermove", (e) => {
        if (dragging) updateFromClientX(e.clientX);
      });
      stage.addEventListener("pointerup", () => {
        dragging = false;
      });
      stage.addEventListener("pointercancel", () => {
        dragging = false;
      });

      card.querySelectorAll("[data-wipe-snap]").forEach((btn) => {
        btn.addEventListener("click", () => {
          setPct(parseFloat(btn.dataset.wipeSnap));
        });
      });
    });
  }

  function boot() {
    mountCyclesWipes();
    mountDrawingCompareLab();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
