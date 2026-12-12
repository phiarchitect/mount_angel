/* Interactive Photo vs. Model Lab (Swipe / Onion-Skin / Flip / Side-by-Side) */
(() => {
  const SHOT_NOTES = {
    "01": {
      solar: "Sep 21 · 3:15 PM PST · Aerial SW",
      note: "<strong>Verified:</strong> South quad walkway axis, 32° rotated canopy footprint, 3-tier roof hierarchy, and 110 ft Bell Tower skyline alignment."
    },
    "02": {
      solar: "Jun 21 · 11:36 AM PST · Aerial Nadir",
      note: "<strong>Verified:</strong> 14 conical roof skylight lanterns, 3 exhaust hoods, 52.4° North Daylight Scoop + 19.5° copper back slope, and 2'-4\" step parapet gutter."
    },
    "03": {
      solar: "Jun 21 · 9:30 AM PST · Level 3 Throat",
      note: "<strong>Calibrated &amp; Sheet 10-a10 Fixed:</strong> Lock of Peninsula rail, glazed Director's Office, and flat +11'-4\" soffit now meets the Phase 2 slatted wood drum extended to true R = 22'-0\" from WP #3 all the way to the East brick wall."
    },
    "05": {
      solar: "Jun 21 · 9:00 AM PST · Level 3 Bench",
      note: "<strong>Verified:</strong> Curved matte-black linoleum workbench, mushroom reading lamps, 3-legged Artek Stool 60s, and 3-shelf Mezzanine reference bookwall."
    },
    "06": {
      solar: "Jun 21 · 10:30 AM PST · Mezzanine",
      note: "<strong>Verified:</strong> Bronze 3-rail peninsula guardrail, 52.4° skylight scoop, R = 7'-4\" concave plaster vault, and two-zone open-tip slatted hemlock drum."
    },
    "07": {
      solar: "Jun 21 · 10:00 AM PST · West Well Stair",
      note: "<strong>Verified:</strong> 16-riser lower switchback along Ray 151.3°, upper return soffit, round core column, birch bookwall, and circular oculus above."
    },
    "08": {
      solar: "Jun 21 · 11:30 AM PST · Telephoto 53.8mm",
      note: "<strong>Verified:</strong> Telephoto alignment of 52.4° steep glazing mullions, 18WF50 plaster-cased header beams, R = 7'-4\" vault, and 1'-0\" × 10\" uplight cove."
    },
    "CD-13": {
      solar: "Nov 20, 2026 · 12:18 PM · Galaxy S25 FE 23mm eq",
      note: "<strong>Verified &amp; Sheet 27-a26 Fixed:</strong> Entry steps, curved apron, and the tightened ~9'-4\" South Nose &amp; smooth-bent birch counter profile lock cleanly after Phase 2 validation."
    },
    "CD-10": {
      solar: "Nov 20, 2026 · 12:18 PM · Galaxy S25 FE 23mm eq",
      note: "<strong>Verified + Audit Catch:</strong> Aligns West carpeted steps, rounded plaster bullnose, and 7-fin birch screen while surfacing security-gate post spacing &amp; landing picket elevation."
    },
    "ST-12": {
      solar: "Nov 20, 2026 · 12:42 PM · Galaxy S25 FE 23mm eq",
      note: "<strong>Verified &amp; Sheet 45-s14 Fixed:</strong> Aligning Level 2 Bay C–D now shows the solid white-plaster inner face on H-Pier C (Sheet 45-s14 Row 3), leaving frosted-glass cubicles (04-a4) &amp; stack light canopies (29-f1) as interior fit-out items."
    },
    "EX-10": {
      solar: "Nov 20, 2026 · 1:14 PM · Galaxy S25 FE 23mm eq",
      note: "<strong>Verified &amp; Sheet 49-s18 Fixed:</strong> Lobby mullions, canopy steel fascia, pure cruciform pergola posts, and the 2×2 5\"Ø pipe-column Entry Canopy grid lock cleanly, with only finer ~14-bay white egg-crate louvers left as architectural detail."
    },
    "AU-01": {
      solar: "Nov 20, 2026 · 12:13 PM · Galaxy S25 FE 23mm eq",
      note: "<strong>Audit Catch Exposed:</strong> SE corner, pendant height, and South slope align, isolating Auditorium slatted-wood ceiling panels, flared horizontal-slat stage shell, and high louvered South clerestory windows."
    }
  };

  function fovToFocalMm(fovDeg, width, height) {
    const aspect = width / Math.max(1, height);
    const tanH = aspect * Math.tan(((fovDeg * Math.PI) / 180) * 0.5);
    return tanH > 1e-6 ? 18.0 / tanH : 50.0;
  }

  function computeEye(s) {
    const cp = Math.cos(s.pitch), sp = Math.sin(s.pitch);
    return [
      s.tx + s.dist * cp * Math.cos(s.yaw),
      s.ty + s.dist * cp * Math.sin(s.yaw),
      s.tz + s.dist * sp
    ];
  }

  function build3dUrl(s) {
    const q = new URLSearchParams({
      tx: s.tx,
      ty: s.ty,
      tz: s.tz,
      yaw: s.yaw,
      pitch: s.pitch,
      dist: s.dist,
      fov: s.fov,
      doy: s.doy,
      hour: s.hour,
      hide: s.hide || "0_Regulating_Grid"
    });
    if (Math.abs(s.shiftx || 0) > 1e-6) q.set("shiftx", s.shiftx);
    if (Math.abs(s.shifty || 0) > 1e-6) q.set("shifty", s.shifty);
    return `../library-3d.html?${q.toString()}`;
  }

  function mountPhotoCompareLab() {
    const root = document.getElementById("pmCompareLab");
    if (!root) return;

    root.innerHTML = `
      <div class="pm-lab">
        <div class="pm-controls">
          <div class="pm-group">
            <span class="pm-lbl">Filter:</span>
            <button type="button" class="pm-btn cyan active" data-filter="all">All (12)</button>
            <button type="button" class="pm-btn cyan" data-filter="archival">Archival (7)</button>
            <button type="button" class="pm-btn cyan" data-filter="visit">2026 Visit (5)</button>
          </div>

          <div class="pm-group">
            <span class="pm-lbl">Mode:</span>
            <button type="button" class="pm-btn active" data-global-mode="wipe">&#8644; Swipe</button>
            <button type="button" class="pm-btn" data-global-mode="onion">&#9673; Onion Skin</button>
            <button type="button" class="pm-btn" data-global-mode="flip">&#8645; Flip</button>
            <button type="button" class="pm-btn" data-global-mode="split">&#9636; Side-by-Side</button>
          </div>

          <div class="pm-group" id="pmSliderWrap">
            <div class="pm-slider-wrap">
              <span id="pmSliderLabel">Swipe %</span>
              <input id="pmGlobalSlider" type="range" min="0" max="100" value="50" />
              <span id="pmSliderVal">50%</span>
            </div>
          </div>

          <div class="pm-group" id="pmBlendWrap" style="display:none;">
            <span class="pm-lbl">Blend:</span>
            <button type="button" class="pm-btn active" data-blend="normal">Normal</button>
            <button type="button" class="pm-btn" data-blend="difference">Difference</button>
            <button type="button" class="pm-btn" data-blend="multiply">Multiply</button>
          </div>

          <div class="pm-group" id="pmFlipWrap" style="display:none;">
            <button type="button" class="pm-btn" id="pmFlipAllBtn">Toggle Photo / Model [Space]</button>
            <button type="button" class="pm-btn cyan" id="pmAutoFlipBtn">Auto-Flip Off</button>
          </div>
        </div>

        <div class="pm-grid" id="pmCardsGrid">
          <div style="padding:24px;text-align:center;color:#94a3b8;">Loading calibrated shots from <code>photo_match_shots.json</code>...</div>
        </div>
      </div>

      <div class="pm-lightbox" id="pmLightbox">
        <div class="pm-lb-hdr">
          <strong id="pmLbTitle">Full-Resolution Inspection</strong>
          <button type="button" class="pm-btn" id="pmLbClose">&#10005; Close [Esc]</button>
        </div>
        <div class="pm-lb-grid">
          <div class="pm-lb-pane"><img id="pmLbPhoto" alt="Reference Photograph" /><span class="pm-badge pm-badge-left">Photograph</span></div>
          <div class="pm-lb-pane"><img id="pmLbRender" alt="Model Render" /><span class="pm-badge pm-badge-left">Blender 5.2 Cycles (Broad-Site)</span></div>
        </div>
      </div>
    `;

    let allShots = [];
    let activeFilter = "all";
    let globalMode = "wipe";
    let sliderVal = 50;
    let onionBlend = "normal";
    let flipShowModel = false;
    let autoFlipTimer = null;
    const renderTs = Date.now();

    const grid = document.getElementById("pmCardsGrid");
    const slider = document.getElementById("pmGlobalSlider");
    const sliderValEl = document.getElementById("pmSliderVal");
    const sliderLabel = document.getElementById("pmSliderLabel");
    const sliderWrap = document.getElementById("pmSliderWrap");
    const blendWrap = document.getElementById("pmBlendWrap");
    const flipWrap = document.getElementById("pmFlipWrap");

    function renderStageHtml(card, s, mode) {
      const w = s.cycles_width || Math.min(1600, s.width);
      const h = s.cycles_height || Math.round(s.height * (w / Math.max(1, s.width)));
      const pSrc = `../_static/${s.photo.replace(/^_static\//, "")}`;
      const rName = (s.render || `renders/photo_match_${String(s.id).toLowerCase()}.png`).split("/").pop();
      const rSrc = `../_static/renders/${rName}?_ts=${renderTs}`;
      card.dataset.pSrc = pSrc;
      card.dataset.rSrc = rSrc;
      card.dataset.mode = mode;

      const stage = card.querySelector(".pm-stage");
      stage.style.aspectRatio = `${w} / ${h}`;

      if (mode === "wipe") {
        stage.className = "pm-stage pm-stage-wipe";
        stage.innerHTML = `
          <img class="pm-img-base" src="${rSrc}" alt="${s.name} Model" />
          <div class="pm-clip" style="clip-path: polygon(0 0, ${sliderVal}% 0, ${sliderVal}% 100%, 0 100%);">
            <img src="${pSrc}" alt="${s.name} Photograph" />
          </div>
          <div class="pm-wipe-divider" style="left:${sliderVal}%;"><div class="pm-wipe-handle">&#8644;</div></div>
          <span class="pm-badge pm-badge-left">Photograph</span>
          <span class="pm-badge pm-badge-right">Blender 5.2 Cycles (${w}×${h})</span>
        `;
      } else if (mode === "onion") {
        stage.className = `pm-stage pm-stage-onion blend-${onionBlend}`;
        stage.innerHTML = `
          <img class="pm-img-base" src="${pSrc}" alt="${s.name} Photograph" />
          <img class="pm-img-overlay" src="${rSrc}" style="opacity:${sliderVal / 100};" alt="${s.name} Overlay" />
          <span class="pm-badge pm-badge-left">Underlay: Photograph</span>
          <span class="pm-badge pm-badge-right">Cycles Overlay: ${sliderVal}% (${onionBlend})</span>
        `;
      } else if (mode === "flip") {
        const showModel = card.dataset.flipModel ? card.dataset.flipModel === "1" : flipShowModel;
        stage.className = "pm-stage pm-stage-flip";
        stage.innerHTML = `
          <img class="pm-img-base" src="${pSrc}" style="opacity:${showModel ? 0 : 1};" alt="${s.name} Photograph" />
          <img class="pm-img-overlay" src="${rSrc}" style="opacity:${showModel ? 1 : 0};" alt="${s.name} Model" />
          <span class="pm-badge pm-badge-top">Click Image or Press [Space] to Flip</span>
          <span class="pm-badge pm-badge-left">${showModel ? "Showing: Blender 5.2 Cycles" : "Showing: Reference Photograph"}</span>
        `;
      } else {
        stage.className = "pm-stage pm-stage-split";
        stage.innerHTML = `
          <div class="pm-split-pane"><img src="${pSrc}" alt="${s.name} Photograph" /><span class="pm-badge pm-badge-left">Photograph</span></div>
          <div class="pm-split-pane"><img src="${rSrc}" alt="${s.name} Model" /><span class="pm-badge pm-badge-left">Blender 5.2 Cycles (${w}×${h})</span></div>
        `;
      }
    }

    function wireCardEvents(card, s) {
      card.querySelectorAll("[data-card-mode]").forEach(btn => {
        btn.addEventListener("click", () => {
          card.querySelectorAll("[data-card-mode]").forEach(b => b.classList.remove("active"));
          btn.classList.add("active");
          renderStageHtml(card, s, btn.dataset.cardMode);
          wireStagePointer(card, s);
        });
      });
      wireStagePointer(card, s);
    }

    function wireStagePointer(card, s) {
      const stage = card.querySelector(".pm-stage");
      const mode = card.dataset.mode;
      if (mode === "wipe") {
        let down = false;
        const move = clientX => {
          const rect = stage.getBoundingClientRect();
          const pct = Math.max(0, Math.min(100, ((clientX - rect.left) / Math.max(1, rect.width)) * 100));
          const clip = stage.querySelector(".pm-clip");
          const div = stage.querySelector(".pm-wipe-divider");
          if (clip) clip.style.clipPath = `polygon(0 0, ${pct}% 0, ${pct}% 100%, 0 100%)`;
          if (div) div.style.left = `${pct}%`;
        };
        stage.onpointerdown = e => {
          down = true;
          stage.setPointerCapture(e.pointerId);
          move(e.clientX);
        };
        stage.onpointermove = e => { if (down) move(e.clientX); };
        stage.onpointerup = () => { down = false; };
      } else if (mode === "flip") {
        stage.onpointerdown = null;
        stage.onclick = () => {
          const cur = card.dataset.flipModel ? card.dataset.flipModel === "1" : flipShowModel;
          card.dataset.flipModel = cur ? "0" : "1";
          renderStageHtml(card, s, "flip");
          wireStagePointer(card, s);
        };
      } else if (mode === "split") {
        stage.onpointerdown = null;
        stage.querySelectorAll(".pm-split-pane").forEach(p => {
          p.onclick = () => {
            document.getElementById("pmLbTitle").textContent = `Shot ${s.id} — ${s.name}`;
            document.getElementById("pmLbPhoto").src = card.dataset.pSrc;
            document.getElementById("pmLbRender").src = card.dataset.rSrc;
            document.getElementById("pmLightbox").classList.add("open");
          };
        });
      } else {
        stage.onpointerdown = null;
        stage.onclick = null;
      }
    }

    function renderGrid() {
      const filtered = allShots.filter(s => activeFilter === "all" || s.group === activeFilter);
      grid.innerHTML = "";
      filtered.forEach(s => {
        const info = SHOT_NOTES[s.id] || { solar: `DOY ${s.doy} · Hr ${s.hour}`, note: "" };
        const [ex, ey, ez] = computeEye(s);
        const focal = fovToFocalMm(s.fov, s.width, s.height);
        const card = document.createElement("article");
        card.className = "pm-card";
        card.id = `shot-${String(s.id).toLowerCase()}`;
        card.innerHTML = `
          <div class="pm-card-hdr">
            <div>
              <h3 class="pm-card-title">Shot ${s.id} &mdash; ${s.name}</h3>
              <div class="pm-card-meta">
                ${info.solar} &middot; V-FOV ${Number(s.fov).toFixed(1)}&deg; (${focal.toFixed(1)} mm eq) &middot;
                Eye (${ex.toFixed(2)}, ${ey.toFixed(2)}, ${ez.toFixed(2)}) m
              </div>
            </div>
            <div class="pm-card-actions">
              <button type="button" class="pm-btn ${globalMode === "wipe" ? "active" : ""}" data-card-mode="wipe">Swipe</button>
              <button type="button" class="pm-btn ${globalMode === "onion" ? "active" : ""}" data-card-mode="onion">Onion</button>
              <button type="button" class="pm-btn ${globalMode === "flip" ? "active" : ""}" data-card-mode="flip">Flip</button>
              <button type="button" class="pm-btn ${globalMode === "split" ? "active" : ""}" data-card-mode="split">Side</button>
              <a class="pm-btn cyan" href="../photo-match-calibrator.html?shot=${encodeURIComponent(s.id)}">Calibrate</a>
              <a class="pm-btn" href="${build3dUrl(s)}">3D View</a>
            </div>
          </div>
          <div class="pm-stage"></div>
          <div class="pm-card-foot">${info.note}</div>
        `;
        grid.appendChild(card);
        card._shot = s;
        renderStageHtml(card, s, globalMode);
        wireCardEvents(card, s);
      });
    }

    function syncGlobalToolbar() {
      sliderWrap.style.display = (globalMode === "wipe" || globalMode === "onion") ? "flex" : "none";
      blendWrap.style.display = globalMode === "onion" ? "flex" : "none";
      flipWrap.style.display = globalMode === "flip" ? "flex" : "none";
      sliderLabel.textContent = globalMode === "onion" ? "Overlay %" : "Swipe %";
    }

    root.querySelectorAll("[data-filter]").forEach(btn => {
      btn.addEventListener("click", () => {
        root.querySelectorAll("[data-filter]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        activeFilter = btn.dataset.filter;
        renderGrid();
      });
    });

    root.querySelectorAll("[data-global-mode]").forEach(btn => {
      btn.addEventListener("click", () => {
        root.querySelectorAll("[data-global-mode]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        globalMode = btn.dataset.globalMode;
        syncGlobalToolbar();
        renderGrid();
      });
    });

    slider.addEventListener("input", e => {
      sliderVal = parseInt(e.target.value, 10);
      sliderValEl.textContent = `${sliderVal}%`;
      document.querySelectorAll(".pm-card").forEach(card => {
        const mode = card.dataset.mode;
        const stage = card.querySelector(".pm-stage");
        if (mode === "wipe") {
          const clip = stage.querySelector(".pm-clip");
          const div = stage.querySelector(".pm-wipe-divider");
          if (clip) clip.style.clipPath = `polygon(0 0, ${sliderVal}% 0, ${sliderVal}% 100%, 0 100%)`;
          if (div) div.style.left = `${sliderVal}%`;
        } else if (mode === "onion") {
          const ov = stage.querySelector(".pm-img-overlay");
          const badge = stage.querySelector(".pm-badge-right");
          if (ov) ov.style.opacity = String(sliderVal / 100);
          if (badge) badge.textContent = `Model Overlay: ${sliderVal}% (${onionBlend})`;
        }
      });
    });

    root.querySelectorAll("[data-blend]").forEach(btn => {
      btn.addEventListener("click", () => {
        root.querySelectorAll("[data-blend]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        onionBlend = btn.dataset.blend;
        document.querySelectorAll(".pm-card").forEach(card => {
          if (card.dataset.mode === "onion") renderStageHtml(card, card._shot, "onion");
        });
      });
    });

    function toggleAllFlip() {
      flipShowModel = !flipShowModel;
      document.querySelectorAll(".pm-card").forEach(card => {
        if (card.dataset.mode === "flip") {
          delete card.dataset.flipModel;
          renderStageHtml(card, card._shot, "flip");
          wireStagePointer(card, card._shot);
        }
      });
    }

    document.getElementById("pmFlipAllBtn").addEventListener("click", toggleAllFlip);
    document.getElementById("pmAutoFlipBtn").addEventListener("click", e => {
      if (autoFlipTimer) {
        clearInterval(autoFlipTimer);
        autoFlipTimer = null;
        e.target.textContent = "Auto-Flip Off";
        e.target.classList.remove("active");
      } else {
        autoFlipTimer = setInterval(toggleAllFlip, 1150);
        e.target.textContent = "Auto-Flip On";
        e.target.classList.add("active");
      }
    });

    document.getElementById("pmLbClose").addEventListener("click", () => {
      document.getElementById("pmLightbox").classList.remove("open");
    });
    document.getElementById("pmLightbox").addEventListener("click", e => {
      if (e.target.id === "pmLightbox") e.target.classList.remove("open");
    });

    window.addEventListener("keydown", e => {
      if (e.key === "Escape") {
        document.getElementById("pmLightbox").classList.remove("open");
      } else if (e.code === "Space" && globalMode === "flip") {
        e.preventDefault();
        toggleAllFlip();
      }
    });

    fetch(`../photo_match_shots.json?_ts=${Date.now()}`, { cache: "no-store" })
      .then(r => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(data => {
        allShots = Array.isArray(data) ? data : [];
        syncGlobalToolbar();
        renderGrid();
      })
      .catch(err => {
        grid.innerHTML = `<div style="padding:24px;color:#fca5a5;">Failed to load photo_match_shots.json: ${String(err)}</div>`;
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountPhotoCompareLab);
  } else {
    mountPhotoCompareLab();
  }
})();
