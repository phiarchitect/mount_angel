/* ==========================================================================
   Mount Angel Abbey Library — Folio-Style Scriptorium Workbench Controller
   ========================================================================== */

(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const STORAGE_KEY = "ma_scriptorium_reviews_v1";
  const TRACES_STORAGE_KEY = "ma_scriptorium_user_traces_v1";

  const DRAW_TOOLS = [
    { id: "pan", label: "Pan", key: "1", title: "Pan & Inspect Vectors (Key: 1)" },
    { id: "crop", label: "Crop", key: "2", advice: true, title: "Drag or click 2 corners to advise detail bbox_px crop (Key: 2)" },
    { id: "position", label: "Position", key: "3", advice: true, title: "Drag or click From -> To to advise Δpx / Δft position shift (Key: 3)" },
    { id: "callout", label: "Callout", key: "4", title: "Arrow callout with comment (Key: 4)" },
    { id: "polyline", label: "Line", key: "5", title: "Multi-vertex polyline (Key: 5)" },
    { id: "polygon", label: "Polygon", key: "6", title: "Closed polygon (Key: 6)" },
    { id: "circle", label: "Circle", key: "7", title: "Center + radius circle (Key: 7)" },
    { id: "freehand", label: "Draw", key: "8", title: "Freehand red pencil (Key: 8)" },
  ];

  const KIND_GROUPS = [
    {
      id: "walls",
      label: "Walls & Cols",
      color: "#dc2626",
      kinds: ["structural_wall", "h_column", "column_round", "assembly_zone"],
    },
    {
      id: "partitions",
      label: "Partitions & Cores",
      color: "#ea580c",
      kinds: ["interior_partition"],
    },
    {
      id: "glazing",
      label: "Glazing & Millwork",
      color: "#0891b2",
      kinds: ["curtain_glazing", "window_opening", "stair_flight", "millwork_outline", "roof_outline"],
    },
    {
      id: "guidelines",
      label: "Guidelines & Grids",
      color: "#0284c7",
      kinds: ["grid_line", "datum_line", "break_line", "regulating_ray", "construction_arc"],
    },
    {
      id: "wps",
      label: "Working Points",
      color: "#f59e0b",
      kinds: ["working_point"],
    },
    {
      id: "sections",
      label: "Section Cuts",
      color: "#dc2626",
      kinds: ["section_cut"],
    },
    {
      id: "overhead",
      label: "Overhead / RCP",
      color: "#6366f1",
      kinds: ["overhead_line"],
    },
  ];

  const KIND_TO_GROUP = {};
  KIND_GROUPS.forEach((grp) => {
    grp.kinds.forEach((k) => { KIND_TO_GROUP[k] = grp.id; });
  });

  const LEVEL_OVERLAY_GROUPS = [
    {
      id: "level1",
      label: "Level 1",
      primary: "03-a3",
      sheets: [
        { id: "03-a3", label: "03-a3 · Construction Plan", role: "Base" },
        { id: "31-f3", label: "31-f3 · Bookcase Stacks", role: "Stacks" },
        { id: "08-a8", label: "08-a8 · Reflected Ceiling", role: "RCP" },
        { id: "33-s2", label: "33-s2 · Structural Framing", role: "Struct" },
      ],
    },
    {
      id: "level2",
      label: "Level 2",
      primary: "04-a4",
      sheets: [
        { id: "04-a4", label: "04-a4 · Construction Plan", role: "Base" },
        { id: "29-f1", label: "29-f1 · Bookcase Stacks", role: "Stacks" },
        { id: "09-a9", label: "09-a9 · Reflected Ceiling", role: "RCP" },
        { id: "34-s3", label: "34-s3 · Structural Framing", role: "Struct" },
      ],
    },
    {
      id: "level3",
      label: "Level 3",
      primary: "05-a5",
      sheets: [
        { id: "05-a5", label: "05-a5 · Construction Plan", role: "Base" },
        { id: "30-f2", label: "30-f2 · Bookcase Stacks", role: "Stacks" },
        { id: "10-a10", label: "10-a10 · Reflected Ceiling", role: "RCP" },
        { id: "35-s4", label: "35-s4 · Structural Framing", role: "Struct" },
      ],
    },
    {
      id: "roof",
      label: "Roof",
      primary: "07-a7",
      sheets: [
        { id: "07-a7", label: "07-a7 · Roof Plan", role: "Base" },
        { id: "36-s5", label: "36-s5 · Roof Framing", role: "Struct" },
      ],
    },
  ];

  const AUGMENTED_TO_PRIMARY = {
    "29-f1": "04-a4",
    "30-f2": "05-a5",
    "31-f3": "03-a3",
    "08-a8": "03-a3",
    "09-a9": "04-a4",
    "10-a10": "05-a5",
  };

  const PRIMARY_PLAN_IDS = new Set(["03-a3", "04-a4", "05-a5", "07-a7"]);

  const state = {
    bundle: null,
    filteredSheets: [],
    activeSheetId: "21-a21",
    activeDetailId: null,
    viewMode: "full", // "full" | "detail"
    filterMode: "all", // "all" | "atomic" | "grouped" | "vectorized" | "placed3d"
    searchQuery: "",
    activeTab: "vectors",
    scanOpacity: 0.85,
    lastNonZeroScanOpacity: 0.85,
    vecOpacity: 0.95,
    showBoxes: true,
    showFills: true,
    showGrid: true,
    showOrigin: true,
    visibleMaterials: new Set(),
    visibleKindGroups: new Set(KIND_GROUPS.map((g) => g.id)),
    levelOverlays: new Set(),
    hoveredPrimId: null,
    selectedPrimId: null,
    panZoom: { scale: 1, tx: 0, ty: 0 },
    reviews: loadReviews(),
    wfDraft: null,
    drawTool: "pan",
    showUserTraces: true,
    userTraces: loadLocalTraces(),
    resolvedHistory: [],
    draftPointsPx: [],
    draftHoverPx: null,
    selectedTraceId: null,
    traceSyncMode: "checking",
    traceSyncMsg: "Checking repo link...",
    showAllSheetTraces: false,
    showFlaggedOnly: false,
    pendingAdviceContext: null,
  };

  function loadLocalTraces() {
    try {
      const raw = localStorage.getItem(TRACES_STORAGE_KEY);
      const parsed = raw ? JSON.parse(raw) : null;
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  function saveLocalTraces() {
    try {
      localStorage.setItem(TRACES_STORAGE_KEY, JSON.stringify(state.userTraces));
    } catch {
      /* ignore quota errors */
    }
  }

  function loadReviews() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? JSON.parse(raw) : {};
    } catch {
      return {};
    }
  }

  let reviewSyncTimer = null;

  function saveReviews() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state.reviews));
    } catch {
      /* ignore quota errors */
    }
    if (reviewSyncTimer) clearTimeout(reviewSyncTimer);
    reviewSyncTimer = setTimeout(() => { persistReviewsToRepo(); }, 300);
  }

  async function persistReviewsToRepo() {
    try {
      await fetch("/api/review-status", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          version: 1,
          updated_at: new Date().toISOString(),
          reviews: state.reviews,
        }),
      });
    } catch {
      /* silent fallback on static hosting */
    }
  }

  async function syncReviewsFromRepo() {
    try {
      const resp = await fetch("/api/review-status", { cache: "no-store" });
      if (!resp.ok) return;
      const data = await resp.json();
      if (data && data.reviews && typeof data.reviews === "object") {
        state.reviews = { ...data.reviews, ...state.reviews };
        localStorage.setItem(STORAGE_KEY, JSON.stringify(state.reviews));
        renderAllPanels();
      }
    } catch {
      /* static hosting without API */
    }
  }

  function getSheetReview(sid) {
    return state.reviews[sid] || { status: "unreviewed", notes: "" };
  }

  function setSheetReview(sid, patch) {
    state.reviews[sid] = { ...getSheetReview(sid), ...patch };
    saveReviews();
  }

  function svgEl(tag, attrs = {}) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      el.setAttribute(k, String(v));
    }
    return el;
  }

  function getActiveSheet() {
    if (!state.bundle) return null;
    return state.bundle.sheets.find((s) => s.sheet_id === state.activeSheetId) || state.bundle.sheets[0] || null;
  }

  function getActiveDetail(sheet) {
    if (!sheet || !state.activeDetailId) return null;
    return (sheet.details || []).find((d) => d.detail_id === state.activeDetailId) || null;
  }

  function ftToSheetPx(ptFt, detail) {
    const o = detail.origin_px;
    const px = detail.px_per_ft_x;
    const py = detail.px_per_ft_y;
    if (!o || !px || !py) return null;
    const rad = ((detail.rot_deg || 0) * Math.PI) / 180;
    const rx = ptFt[0] * Math.cos(rad) - ptFt[1] * Math.sin(rad);
    const ry = ptFt[0] * Math.sin(rad) + ptFt[1] * Math.cos(rad);
    return [o[0] + rx * px, o[1] - ry * py];
  }

  function sheetPxToFt(ptPx, detail) {
    if (!detail || !detail.origin_px || !detail.px_per_ft_x || !detail.px_per_ft_y) return null;
    const o = detail.origin_px;
    const px = detail.px_per_ft_x;
    const py = detail.px_per_ft_y;
    const rx = (ptPx[0] - o[0]) / px;
    const ry = -(ptPx[1] - o[1]) / py;
    const rad = ((detail.rot_deg || 0) * Math.PI) / 180;
    const c = Math.cos(rad);
    const s = Math.sin(rad);
    return [Number((rx * c + ry * s).toFixed(4)), Number((-rx * s + ry * c).toFixed(4))];
  }

  function resolveDetailForPx(sheet, ptPx, explicitDetailId = null) {
    if (!sheet) return null;
    if (explicitDetailId) {
      const explicit = (sheet.details || []).find((d) => d.detail_id === explicitDetailId);
      if (explicit) return explicit;
    }
    const act = getActiveDetail(sheet);
    if (act && act.origin_px && act.px_per_ft_x && act.px_per_ft_y) return act;
    const dets = (sheet.details || []).filter((d) => d.origin_px && d.px_per_ft_x && d.px_per_ft_y);
    if (ptPx && dets.length) {
      const hit = dets.find((d) => {
        const b = d.bbox_px;
        return b && ptPx[0] >= b[0] && ptPx[0] <= b[2] && ptPx[1] >= b[1] && ptPx[1] <= b[3];
      });
      if (hit) return hit;
    }
    if (ptPx) {
      const anyHit = (sheet.details || []).find((d) => {
        const b = d.bbox_px;
        return b && ptPx[0] >= b[0] && ptPx[0] <= b[2] && ptPx[1] >= b[1] && ptPx[1] <= b[3];
      });
      if (anyHit) return anyHit;
    }
    return dets[0] || act || null;
  }

  function computeTraceMetrics(trace, sheet) {
    const det = resolveDetailForPx(sheet, (trace.points_px || [])[0], trace.detail_id || null);
    const ptsPx = trace.points_px || [];
    const ptsFt = det ? ptsPx.map((p) => sheetPxToFt(p, det)).filter(Boolean) : [];
    const segAngles = [];
    let lengthFt = 0;

    if (trace.kind === "crop" && ptsPx.length >= 2) {
      const x0 = Math.round(Math.min(ptsPx[0][0], ptsPx[1][0]));
      const y0 = Math.round(Math.min(ptsPx[0][1], ptsPx[1][1]));
      const x1 = Math.round(Math.max(ptsPx[0][0], ptsPx[1][0]));
      const y1 = Math.round(Math.max(ptsPx[0][1], ptsPx[1][1]));
      const bboxPx = [x0, y0, x1, y1];
      const out = {
        detail_id: det ? det.detail_id : trace.detail_id || null,
        bbox_px: bboxPx,
        width_px: x1 - x0,
        height_px: y1 - y0,
        points_ft: ptsFt,
      };
      if (det && Array.isArray(det.bbox_px) && det.bbox_px.length === 4) {
        out.current_bbox_px = det.bbox_px;
        out.delta_bbox_px = [
          x0 - det.bbox_px[0],
          y0 - det.bbox_px[1],
          x1 - det.bbox_px[2],
          y1 - det.bbox_px[3],
        ];
      }
      return out;
    }

    if (trace.kind === "position" && ptsPx.length >= 2) {
      const dxPx = Number((ptsPx[1][0] - ptsPx[0][0]).toFixed(2));
      const dyPx = Number((ptsPx[1][1] - ptsPx[0][1]).toFixed(2));
      const out = {
        detail_id: det ? det.detail_id : trace.detail_id || null,
        delta_px: [dxPx, dyPx],
        dist_px: Number(Math.hypot(dxPx, dyPx).toFixed(2)),
        points_ft: ptsFt,
      };
      if (ptsFt.length >= 2) {
        const du = Number((ptsFt[1][0] - ptsFt[0][0]).toFixed(4));
        const dv = Number((ptsFt[1][1] - ptsFt[0][1]).toFixed(4));
        out.delta_ft = [du, dv];
        out.dist_ft = Number(Math.hypot(du, dv).toFixed(4));
        out.angle_deg = Number(((Math.atan2(dv, du) * 180) / Math.PI).toFixed(2));
      }
      if (det && Array.isArray(det.origin_px) && det.origin_px.length === 2) {
        out.suggested_origin_px = [
          Number((det.origin_px[0] + dxPx).toFixed(2)),
          Number((det.origin_px[1] + dyPx).toFixed(2)),
        ];
      }
      return out;
    }

    if (trace.kind === "circle" && ptsPx.length >= 2) {
      const [cx, cy] = ptsPx[0];
      const [ex, ey] = ptsPx[1];
      const radPx = Math.hypot(ex - cx, ey - cy);
      if (ptsFt.length >= 2) {
        const radFt = Math.hypot(ptsFt[1][0] - ptsFt[0][0], ptsFt[1][1] - ptsFt[0][1]);
        return {
          detail_id: det ? det.detail_id : trace.detail_id || null,
          points_ft: ptsFt,
          center_ft: ptsFt[0],
          radius_ft: Number(radFt.toFixed(4)),
          diameter_in: Number((radFt * 24).toFixed(2)),
          radius_px: Number(radPx.toFixed(2)),
        };
      }
      return {
        detail_id: det ? det.detail_id : trace.detail_id || null,
        points_ft: [],
        radius_px: Number(radPx.toFixed(2)),
      };
    }

    const nSeg = trace.kind === "polygon" && ptsFt.length >= 3 ? ptsFt.length : Math.max(0, ptsFt.length - 1);
    for (let i = 0; i < nSeg; i++) {
      const a = ptsFt[i];
      const b = ptsFt[(i + 1) % ptsFt.length];
      const dx = b[0] - a[0];
      const dy = b[1] - a[1];
      lengthFt += Math.hypot(dx, dy);
      segAngles.push(Number(((Math.atan2(dy, dx) * 180) / Math.PI).toFixed(2)));
    }
    return {
      detail_id: det ? det.detail_id : trace.detail_id || null,
      points_ft: ptsFt,
      length_ft: Number(lengthFt.toFixed(4)),
      segment_angles_deg: segAngles,
    };
  }

  function renderTraceToolBar() {
    const bar = document.getElementById("traceToolBar");
    if (!bar) return;
    bar.innerHTML = "";
    const lbl = document.createElement("span");
    lbl.className = "sv-kind-label";
    lbl.textContent = "REDLINE:";
    bar.appendChild(lbl);

    DRAW_TOOLS.forEach((tool) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `sv-tool-btn ${tool.advice ? "is-advice" : ""} ${state.drawTool === tool.id ? "active" : ""}`;
      btn.title = tool.title || `${tool.label} (Key: ${tool.key})`;
      btn.textContent = `${tool.key}:${tool.label}`;
      btn.addEventListener("click", () => setDrawTool(tool.id));
      bar.appendChild(btn);
    });

    const syncPill = document.createElement("span");
    syncPill.id = "traceSyncStatus";
    syncPill.className = `sv-sync-pill ${state.traceSyncMode === "repo" ? "is-live" : "is-local"}`;
    syncPill.title = state.traceSyncMsg;
    syncPill.textContent = state.traceSyncMode === "repo" ? `Repo JSON (${state.userTraces.length})` : state.traceSyncMsg;
    bar.appendChild(syncPill);

    const vp = document.getElementById("canvasViewport");
    if (vp) vp.classList.toggle("is-drawing", state.drawTool !== "pan");
  }

  function setDrawTool(toolId) {
    state.drawTool = toolId;
    state.draftPointsPx = [];
    state.draftHoverPx = null;
    if (toolId !== "pan") hideVectorDetailPopup();
    renderTraceToolBar();
    renderUserDraftLayer();
    const hud = document.getElementById("stageHud");
    if (hud) {
      const hints = {
        pan: "Drag anywhere to pan · Scroll to zoom · Click vector/box to inspect · Shift/Space/Right-drag pans",
        crop: "ADVICE CROP: Drag or click two corners for target detail bbox_px · Esc cancel",
        position: "ADVICE POSITION: Drag or click current point -> target ink for Δpx / Δft shift · Esc cancel",
        polyline: "Click vertices · Double-click or Enter to finish · Backspace undo · Esc cancel",
        polygon: "Click vertices · Click start or Double-click/Enter to close · Esc cancel",
        circle: "Click circle center, then click edge radius · Esc cancel",
        freehand: "Press & drag red pencil · Release to finish & add comment",
        callout: "Click target arrow tip, then click comment anchor · Esc cancel",
      };
      hud.textContent = hints[toolId] || hints.pan;
    }
  }

  async function syncTracesFromRepo() {
    try {
      const resp = await fetch("/api/user-traces", { cache: "no-store" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (data && Array.isArray(data.traces)) {
        state.userTraces = data.traces;
        state.resolvedHistory = Array.isArray(data.resolved_history) ? data.resolved_history : [];
        saveLocalTraces();
        state.traceSyncMode = "repo";
        state.traceSyncMsg = `Repo JSON synced (${state.userTraces.length})`;
      }
    } catch {
      state.traceSyncMode = "local";
      state.traceSyncMsg = "Browser storage only";
    }
    applyFilterList();
    renderTraceToolBar();
    renderUserTracesLayer();
    renderAllPanels();
  }

  async function persistUserTraces() {
    saveLocalTraces();
    applyFilterList();
    renderSidebarTree();
    if (state.traceSyncMode !== "repo") {
      renderTraceToolBar();
      return;
    }
    const payload = {
      version: 1,
      updated_at: new Date().toISOString(),
      resolved_history: state.resolvedHistory || [],
      traces: state.userTraces,
    };
    try {
      const resp = await fetch("/api/user-traces", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      state.traceSyncMsg = `Saved (${state.userTraces.length} active)`;
    } catch {
      state.traceSyncMode = "local";
      state.traceSyncMsg = "Repo save failed (saved locally)";
    }
    const el = document.getElementById("traceSyncStatus");
    if (el) {
      el.className = `sv-sync-pill ${state.traceSyncMode === "repo" ? "is-live" : "is-local"}`;
      el.textContent = state.traceSyncMsg;
    }
  }

  function confirmAndRemoveTrace(traceId) {
    const tr = state.userTraces.find((t) => t.id === traceId);
    if (!tr) return;
    state.resolvedHistory.push({
      id: tr.id,
      sheet_id: tr.sheet_id,
      detail_id: tr.detail_id || null,
      kind: tr.kind,
      comment: tr.comment || "",
      resolution_note: tr.resolution_note || "",
      addressed_commit: tr.addressed_commit || null,
      confirmed_at: new Date().toISOString(),
    });
    state.userTraces = state.userTraces.filter((t) => t.id !== traceId);
    if (state.selectedTraceId === traceId) state.selectedTraceId = null;
    applyFilterList();
    renderUserTracesLayer();
    renderAllPanels();
    persistUserTraces();
  }

  function confirmAddressedForSheet(sheetId) {
    const addressed = state.userTraces.filter((t) => t.sheet_id === sheetId && t.status === "addressed");
    if (!addressed.length) return 0;
    const nowIso = new Date().toISOString();
    addressed.forEach((tr) => {
      state.resolvedHistory.push({
        id: tr.id,
        sheet_id: tr.sheet_id,
        detail_id: tr.detail_id || null,
        kind: tr.kind,
        comment: tr.comment || "",
        resolution_note: tr.resolution_note || "",
        addressed_commit: tr.addressed_commit || null,
        confirmed_at: nowIso,
      });
    });
    const dropIds = new Set(addressed.map((t) => t.id));
    state.userTraces = state.userTraces.filter((t) => !dropIds.has(t.id));
    if (dropIds.has(state.selectedTraceId)) state.selectedTraceId = null;
    applyFilterList();
    renderUserTracesLayer();
    renderAllPanels();
    persistUserTraces();
    return addressed.length;
  }

  function reopenTrace(traceId) {
    const tr = state.userTraces.find((t) => t.id === traceId);
    if (!tr) return;
    tr.status = "open";
    renderUserTracesLayer();
    renderAllPanels();
    persistUserTraces();
    const cmtInput = document.querySelector(`[data-trace-comment="${traceId}"]`);
    if (cmtInput) cmtInput.focus();
  }

  function addCommittedUserTrace(kind, ptsPx) {
    const sheet = getActiveSheet();
    if (!sheet) return;
    const roundedPx = ptsPx.map(([x, y]) => [Number(x.toFixed(2)), Number(y.toFixed(2))]);
    const sheetCount = state.userTraces.filter((t) => t.sheet_id === sheet.sheet_id).length + 1;
    const ctx = state.pendingAdviceContext && state.pendingAdviceContext.sheetId === sheet.sheet_id
      ? state.pendingAdviceContext
      : null;
    state.pendingAdviceContext = null;
    const det = resolveDetailForPx(sheet, roundedPx[0], ctx ? ctx.detailId : null);
    const trace = {
      id: `ut-${sheet.sheet_id}-${Date.now().toString(36)}`,
      sheet_id: sheet.sheet_id,
      detail_id: det ? det.detail_id : (ctx ? ctx.detailId : null),
      status: "open",
      kind,
      label: `Redline ${kind} #${sheetCount}`,
      comment: ctx ? (ctx.defaultComment || "") : "",
      note: "",
      target_prim_id: ctx ? (ctx.targetPrimId || null) : null,
      points_px: roundedPx,
      created_at: new Date().toISOString(),
    };
    trace.metrics = computeTraceMetrics(trace, sheet);
    state.userTraces.push(trace);
    state.selectedTraceId = trace.id;
    state.activeTab = "traces";
    state.draftPointsPx = [];
    state.draftHoverPx = null;
    renderUserTracesLayer();
    renderUserDraftLayer();
    renderInspector(sheet);
    persistUserTraces();
    const cmtInput = document.querySelector(`[data-trace-comment="${trace.id}"]`);
    if (cmtInput) {
      cmtInput.focus();
      if (!cmtInput.value) cmtInput.select();
      else cmtInput.setSelectionRange(cmtInput.value.length, cmtInput.value.length);
    }
  }

  function chooseGridStepFt(pxPerFt) {
    if (pxPerFt >= 200) return 1 / 12;
    if (pxPerFt >= 60) return 0.25;
    if (pxPerFt >= 30) return 0.5;
    if (pxPerFt >= 12) return 1.0;
    if (pxPerFt >= 6) return 2.0;
    return 10.0;
  }

  function formatFtTick(valFt) {
    const totalIn = Math.round(valFt * 12);
    const sign = totalIn < 0 ? "-" : "";
    const absIn = Math.abs(totalIn);
    const feet = Math.floor(absIn / 12);
    const inches = absIn % 12;
    if (feet === 0) return `${sign}${inches}"`;
    if (inches === 0) return `${sign}${feet}'`;
    return `${sign}${feet}'-${inches}"`;
  }

  function applyFilterList() {
    if (!state.bundle) return;
    const q = state.searchQuery.trim().toLowerCase();
    state.filteredSheets = state.bundle.sheets.filter((s) => {
      if (state.filterMode === "atomic" && s.classification !== "atomic") return false;
      if (state.filterMode === "grouped" && s.classification !== "grouped_strips") return false;
      if (state.filterMode === "vectorized" && (s.primitives || []).length === 0) return false;
      if (state.filterMode === "placed3d" && !(s.details || []).some((d) => d.has_3d_placement)) return false;
      if (state.filterMode === "redlines" && !state.userTraces.some((t) => t.sheet_id === s.sheet_id)) return false;

      if (!q) return true;
      if (s.sheet_id.toLowerCase().includes(q)) return true;
      if ((s.title_block || "").toLowerCase().includes(q)) return true;
      if ((s.details || []).some((d) => d.detail_id.toLowerCase().includes(q) || (d.title || "").toLowerCase().includes(q))) {
        return true;
      }
      return (s.facts || []).some((f) => (f.raw_ink_text || "").toLowerCase().includes(q));
    });
  }

  function findLevelOverlayGroup(sheetId) {
    return LEVEL_OVERLAY_GROUPS.find((g) => g.sheets.some((s) => s.id === sheetId)) || null;
  }

  function getPrimaryPlanDetail(sheet) {
    if (!sheet) return null;
    const dets = sheet.details || [];
    return (
      dets.find((d) => String(d.detail_id || "").startsWith("PLAN/") && d.origin_px && d.px_per_ft_x && d.px_per_ft_y) ||
      null
    );
  }

  function resetLevelOverlaysForSheet(sheetId) {
    state.levelOverlays = new Set();
    const baseId = AUGMENTED_TO_PRIMARY[sheetId];
    if (baseId) state.levelOverlays.add(baseId);
  }

  function updateLevelLayersButtonBadge() {
    const btn = document.getElementById("levelLayersMenuBtn");
    if (!btn) return;
    const n = state.levelOverlays.size;
    btn.textContent = n > 0 ? `Level Layers (${n}) \u25be` : "Level Layers \u25be";
    btn.classList.toggle("has-active-filter", n > 0);
  }

  function renderLevelLayersMenu(sheet) {
    const list = document.getElementById("levelLayersList");
    const title = document.getElementById("levelLayersTitle");
    if (!list || !title) return;
    list.innerHTML = "";
    const grp = sheet ? findLevelOverlayGroup(sheet.sheet_id) : null;
    if (!grp) {
      title.textContent = "Level Overlays";
      const hint = document.createElement("div");
      hint.className = "sv-ov-hint";
      hint.textContent = "Open a Level 1–3, Roof, RCP, Furniture, or Framing plan sheet to toggle live sibling overlays.";
      list.appendChild(hint);
      updateLevelLayersButtonBadge();
      return;
    }

    title.textContent = `${grp.label} Overlays`;
    grp.sheets.forEach((entry) => {
      const isCurrent = entry.id === sheet.sheet_id;
      const row = document.createElement("div");
      row.className = `sv-ov-row ${isCurrent ? "is-active-sheet" : ""}`;
      const lbl = document.createElement("label");
      lbl.className = "sv-chk";
      const chk = document.createElement("input");
      chk.type = "checkbox";
      chk.checked = isCurrent || state.levelOverlays.has(entry.id);
      chk.disabled = isCurrent;
      chk.addEventListener("change", () => {
        if (chk.checked) state.levelOverlays.add(entry.id);
        else state.levelOverlays.delete(entry.id);
        updateLevelLayersButtonBadge();
        renderStage();
      });
      lbl.append(chk, document.createTextNode(entry.label));
      const role = document.createElement("span");
      role.className = "sv-ov-role";
      role.textContent = isCurrent ? "active" : entry.role;
      row.append(lbl, role);
      list.appendChild(row);
    });
    updateLevelLayersButtonBadge();
  }

  function renderLevelOverlaysLayer(sheet, focusDet, symScale) {
    const ovLayer = document.getElementById("levelOverlaysLayer");
    if (!ovLayer) return;
    ovLayer.innerHTML = "";
    ovLayer.setAttribute("opacity", String(state.vecOpacity));
    if (!sheet || state.levelOverlays.size === 0) return;

    const hostDet = (
      focusDet &&
      String(focusDet.detail_id || "").startsWith("PLAN/") &&
      focusDet.origin_px &&
      focusDet.px_per_ft_x &&
      focusDet.px_per_ft_y
    ) ? focusDet : getPrimaryPlanDetail(sheet);
    if (!hostDet) return;
    if (state.viewMode === "detail" && focusDet && focusDet.detail_id !== hostDet.detail_id) return;

    const matStyles = state.bundle.material_styles || {};
    const skipKinds = new Set(["working_point", "regulating_ray", "grid_line"]);

    state.levelOverlays.forEach((ovSheetId) => {
      if (ovSheetId === sheet.sheet_id) return;
      const ovSheet = (state.bundle.sheets || []).find((s) => s.sheet_id === ovSheetId);
      if (!ovSheet) return;
      const isBase = PRIMARY_PLAN_IDS.has(ovSheetId);
      const sheetGroup = svgEl("g", {
        class: `sv-overlay-sheet ${isBase ? "is-base-underlay" : "is-discipline-overlay"}`,
        "data-overlay-sheet": ovSheetId,
        opacity: isBase ? "0.72" : "0.95",
      });

      (ovSheet.primitives || []).forEach((prim) => {
        if (!String(prim.detail_id || "").startsWith("PLAN/")) return;
        if (skipKinds.has(prim.kind)) return;
        const matKey = prim.fabrica_material_id && matStyles[prim.fabrica_material_id] ? prim.fabrica_material_id : "datum";
        if (!state.visibleMaterials.has(matKey)) return;
        const grpKey = KIND_TO_GROUP[prim.kind] || "walls";
        if (!state.visibleKindGroups.has(grpKey)) return;

        const pts = (prim.points_ft || []).map((pt) => ftToSheetPx(pt, hostDet)).filter(Boolean);
        if (pts.length < 2) return;

        const cad = resolvePrimCadStyle(prim, matStyles);
        const ptsAttr = pts.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" ");
        const hasFill = Boolean(prim.closed && state.showFills && cad.fillOp > 0);
        const shapeAttrs = {
          points: ptsAttr,
          fill: hasFill ? cad.fill : "none",
          "fill-opacity": hasFill ? (isBase ? (cad.fillOp * 0.65).toFixed(2) : String(cad.fillOp)) : "0",
          stroke: cad.stroke,
          "stroke-width": ((isBase ? 0.9 : 1.0) * cad.widthMul).toFixed(2),
        };
        if (!hasFill) shapeAttrs["pointer-events"] = "stroke";
        if (cad.dash) shapeAttrs["stroke-dasharray"] = cad.dash;

        const grp = svgEl("g", { class: `sv-vec-shape is-overlay ${prim.id === state.selectedPrimId ? "is-selected" : ""}` });
        grp.dataset.primId = prim.id;
        grp.dataset.sourceSheet = ovSheetId;
        if (!hasFill) {
          grp.appendChild(svgEl(prim.closed ? "polygon" : "polyline", {
            points: ptsAttr,
            fill: "none",
            stroke: "transparent",
            "stroke-width": "12",
            "pointer-events": "stroke",
            "vector-effect": "non-scaling-stroke",
          }));
        }
        grp.appendChild(svgEl(prim.closed ? "polygon" : "polyline", shapeAttrs));
        grp.addEventListener("click", (ev) => {
          if (state.drawTool !== "pan") return;
          ev.stopPropagation();
          state.selectedPrimId = prim.id;
          showVectorDetailPopup(prim, sheet, { clientX: ev.clientX, clientY: ev.clientY }, ovSheet, hostDet);
          renderLevelOverlaysLayer(sheet, focusDet, symScale);
        });
        sheetGroup.appendChild(grp);
      });

      ovLayer.appendChild(sheetGroup);
    });
  }

  function updateFilterButtonBadge() {
    const btn = document.getElementById("filtersMenuBtn");
    if (!btn || !state.bundle) return;
    const totalMats = Object.keys(state.bundle.material_styles || {}).length + 1;
    const totalKinds = KIND_GROUPS.length;
    const shownMats = state.visibleMaterials.size;
    const shownKinds = state.visibleKindGroups.size;
    const filtered = shownMats < totalMats || shownKinds < totalKinds;
    btn.textContent = filtered ? `Filters (${shownMats + shownKinds}/${totalMats + totalKinds}) \u25be` : "Filters \u25be";
    btn.classList.toggle("has-active-filter", filtered);
  }

  function closeAllPopovers() {
    document.querySelectorAll(".sv-popover").forEach((p) => { p.hidden = true; });
    document.querySelectorAll(".sv-dropdown-btn").forEach((b) => {
      b.classList.remove("is-open");
      b.setAttribute("aria-expanded", "false");
    });
  }

  function renderMaterialBar() {
    const bar = document.getElementById("materialFilterBar");
    if (!bar) return;
    bar.innerHTML = "";
    const styles = state.bundle.material_styles || {};
    const allMats = [...Object.entries(styles), ["datum", { stroke: "#e11d48", fill: "#e11d48", label: "Datum / Reg." }]];

    allMats.forEach(([matId, st]) => {
      const chip = document.createElement("label");
      chip.className = "sv-mat-chip";
      const chk = document.createElement("input");
      chk.type = "checkbox";
      chk.checked = state.visibleMaterials.has(matId);
      chk.addEventListener("change", () => {
        if (chk.checked) state.visibleMaterials.add(matId);
        else state.visibleMaterials.delete(matId);
        updateFilterButtonBadge();
        renderStage();
      });
      const sw = document.createElement("span");
      sw.className = "sv-swatch";
      sw.style.background = st.fill;
      sw.style.border = `1px solid ${st.stroke}`;
      chip.append(chk, sw, document.createTextNode(st.label));
      bar.appendChild(chip);
    });
    updateFilterButtonBadge();
  }

  function renderKindBar() {
    const bar = document.getElementById("kindFilterBar");
    if (!bar) return;
    bar.innerHTML = "";

    KIND_GROUPS.forEach((grp) => {
      const chip = document.createElement("label");
      chip.className = "sv-mat-chip";
      const chk = document.createElement("input");
      chk.type = "checkbox";
      chk.checked = state.visibleKindGroups.has(grp.id);
      chk.addEventListener("change", () => {
        if (chk.checked) state.visibleKindGroups.add(grp.id);
        else state.visibleKindGroups.delete(grp.id);
        updateFilterButtonBadge();
        renderStage();
      });
      const sw = document.createElement("span");
      sw.className = "sv-swatch";
      sw.style.background = grp.color;
      sw.style.border = `1px solid ${grp.color}`;
      chip.append(chk, sw, document.createTextNode(grp.label));
      bar.appendChild(chip);
    });
    updateFilterButtonBadge();
  }

  function resolvePrimCadStyle(prim, matStyles) {
    const kind = prim.kind || "";
    const matKey = prim.fabrica_material_id && matStyles[prim.fabrica_material_id] ? prim.fabrica_material_id : null;
    if (kind === "datum_line" && prim.ingetrazo_layer === "L-ANNO-FOC") {
      return { stroke: "#0d9488", fill: "#0d9488", widthMul: 1.0, dash: "8,3,2,3", fillOp: 0, bubble: true };
    }
    if (kind === "grid_line" || kind === "datum_line") {
      return { stroke: "#0284c7", fill: "#0284c7", widthMul: 0.9, dash: "5,4", fillOp: 0, bubble: true };
    }
    if (kind === "regulating_ray") {
      return { stroke: "#16a34a", fill: "#16a34a", widthMul: 0.9, dash: "5,4", fillOp: 0, bubble: true };
    }
    if (kind === "construction_arc") {
      return { stroke: "#0ea5e9", fill: "#0ea5e9", widthMul: 0.9, dash: "5,4", fillOp: 0, bubble: false };
    }
    if (kind === "overhead_line") {
      return { stroke: "#6366f1", fill: "#6366f1", widthMul: 0.95, dash: "4,3", fillOp: 0, bubble: false };
    }
    if (kind === "break_line") {
      return { stroke: "#c026d3", fill: "#c026d3", widthMul: 1.05, dash: "5,3", fillOp: 0, bubble: false };
    }
    if (kind === "section_cut") {
      return { stroke: "#dc2626", fill: "#dc2626", widthMul: 1.45, dash: "8,4,2,4", fillOp: 0, bubble: true };
    }
    if (kind === "working_point") {
      return { stroke: "#b45309", fill: "#f59e0b", widthMul: 1.0, dash: null, fillOp: 0.28, bubble: false };
    }
    if (matKey) {
      const st = matStyles[matKey];
      const isHeavy = ["structural_wall", "h_column", "column_round", "assembly_zone"].includes(kind);
      return { stroke: st.stroke, fill: st.fill, widthMul: isHeavy ? 1.35 : 1.0, dash: null, fillOp: isHeavy ? 0.28 : 0.20, bubble: false };
    }
    const fallback = {
      structural_wall: "#dc2626",
      h_column: "#dc2626",
      column_round: "#dc2626",
      interior_partition: "#ea580c",
      curtain_glazing: "#0891b2",
      window_opening: "#0891b2",
      stair_flight: "#9333ea",
      millwork_outline: "#9333ea",
    }[kind] || "#e11d48";
    return { stroke: fallback, fill: fallback, widthMul: 1.0, dash: null, fillOp: 0.16, bubble: false };
  }

  function setScanOpacity(val) {
    const clamped = Math.max(0, Math.min(1, val));
    if (clamped > 0.01) state.lastNonZeroScanOpacity = clamped;
    state.scanOpacity = clamped;
    const pct = Math.round(clamped * 100);
    const slider = document.getElementById("scanOpacitySlider");
    if (slider) slider.value = String(pct);
    const valLbl = document.getElementById("scanOpacityVal");
    if (valLbl) valLbl.textContent = `${pct}%`;
    const pvBtn = document.getElementById("pureVectorBtn");
    if (pvBtn) pvBtn.classList.toggle("active", pct === 0);
  }

  function togglePureVector() {
    if (state.scanOpacity <= 0.01) {
      setScanOpacity(state.lastNonZeroScanOpacity || 0.85);
    } else {
      setScanOpacity(0);
    }
    renderStage();
  }

  function renderSidebarTree() {
    const tree = document.getElementById("sheetTree");
    tree.innerHTML = "";
    const counts = state.bundle.generated_counts || {};
    document.getElementById("sidebarSummary").textContent =
      `Showing ${state.filteredSheets.length} / ${counts.total_sheets} sheets · ${counts.placements_3d} in 3D`;

    const batchNames = {
      1: "Batch 1 · Master Plans",
      2: "Batch 2 · Elevations & Sections",
      3: "Batch 3 · Arch. Details",
      4: "Batch 4 · Structural & Site",
    };

    [1, 2, 3, 4].forEach((b) => {
      const group = state.filteredSheets.filter((s) => Number(s.batch) === b);
      if (group.length === 0) return;
      const hdr = document.createElement("div");
      hdr.className = "sv-batch-hdr";
      hdr.textContent = `${batchNames[b]} (${group.length})`;
      tree.appendChild(hdr);

      group.forEach((s) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `sv-sheet-item ${s.sheet_id === state.activeSheetId ? "active" : ""}`;
        const nVec = (s.primitives || []).length;
        const has3d = (s.details || []).some((d) => d.has_3d_placement);
        const rev = getSheetReview(s.sheet_id);
        const statusDot = rev.status === "verified" ? "✓ " : rev.status === "needs_fix" ? "⚠ " : rev.status === "flagged" ? "⚑ " : "";
        const sTraces = state.userTraces.filter((t) => t.sheet_id === s.sheet_id);
        const nAddr = sTraces.filter((t) => t.status === "addressed").length;
        const nOpen = sTraces.length - nAddr;

        const nFlag = Number(s.eval_flagged_count || 0);
        btn.innerHTML = `
          <div class="sv-sheet-row1">
            <span class="sv-sheet-id">${statusDot}${s.sheet_id}</span>
            <span class="sv-badges">
              ${nAddr > 0 ? `<span class="sv-tag sv-tag-rl-check" title="Addressed redlines ready to confirm">✓${nAddr}</span>` : ""}
              ${nOpen > 0 ? `<span class="sv-tag sv-tag-rl-open" title="Open redlines">!${nOpen}</span>` : ""}
              ${nFlag > 0 ? `<span class="sv-tag" style="color:#fbbf24;border-color:#92400e;" title="${nFlag} flagged ink-distance vector(s)">&#9888;${nFlag}</span>` : ""}
              <span class="sv-tag ${s.classification === "atomic" ? "sv-tag-atomic" : ""}">${(s.details || []).length}d</span>
              ${nVec > 0 ? `<span class="sv-tag">${nVec}v</span>` : ""}
              ${has3d ? `<span class="sv-tag sv-tag-3d">3D</span>` : ""}
            </span>
          </div>
          <div class="sv-sheet-title">${s.title_block || ""}</div>
        `;
        btn.addEventListener("click", () => selectSheet(s.sheet_id, null, "full"));
        tree.appendChild(btn);
      });
    });
  }

  function renderDetailList(sheet) {
    const box = document.getElementById("detailList");
    box.innerHTML = "";
    if (!sheet) return;
    const dets = sheet.details || [];
    document.getElementById("detailListHeader").textContent = `${sheet.sheet_id} Details`;
    document.getElementById("detailListCount").textContent = String(dets.length);

    const primCounts = new Map();
    (sheet.primitives || []).forEach((p) => {
      primCounts.set(p.detail_id, (primCounts.get(p.detail_id) || 0) + 1);
    });

    dets.forEach((d) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `sv-detail-item ${d.detail_id === state.activeDetailId ? "active" : ""}`;
      const nv = primCounts.get(d.detail_id) || 0;
      btn.innerHTML = `
        <div class="sv-sheet-row1">
          <span class="sv-sheet-id">${d.detail_id}</span>
          <span class="sv-badges">
            <span class="sv-tag">${d.scale_label || "N.T.S."}</span>
            ${nv > 0 ? `<span class="sv-tag sv-tag-atomic">${nv}v</span>` : ""}
            ${d.has_3d_placement ? `<span class="sv-tag sv-tag-3d">3D</span>` : ""}
          </span>
        </div>
        <div class="sv-sheet-title">${d.title || ""}</div>
      `;
      btn.addEventListener("click", () => selectDetail(d.detail_id, true));
      box.appendChild(btn);
    });
  }

  function computeStageViewBox(sheet) {
    const det = state.viewMode === "detail" ? getActiveDetail(sheet) : null;
    if (det && det.bbox_px) {
      const [x0, y0, x1, y1] = det.bbox_px;
      const padX = Math.max(12, (x1 - x0) * 0.08);
      const padY = Math.max(12, (y1 - y0) * 0.12);
      return {
        x: x0 - padX,
        y: y0 - padY,
        w: x1 - x0 + 2 * padX,
        h: y1 - y0 + 2 * padY,
      };
    }
    return { x: 0, y: 0, w: sheet.width_px, h: sheet.height_px };
  }

  function updateTransformGroup() {
    const g = document.getElementById("stageTransformGroup");
    const { tx, ty, scale } = state.panZoom;
    g.setAttribute("transform", `translate(${tx.toFixed(2)}, ${ty.toFixed(2)}) scale(${scale.toFixed(4)})`);
  }

  function resetPanZoom() {
    state.panZoom = { scale: 1, tx: 0, ty: 0 };
    updateTransformGroup();
  }

  function renderStage() {
    const sheet = getActiveSheet();
    if (!sheet) return;
    const svg = document.getElementById("stageSvg");
    const vb = computeStageViewBox(sheet);
    svg.setAttribute("viewBox", `${vb.x} ${vb.y} ${vb.w} ${vb.h}`);
    updateTransformGroup();

    const imgEl = document.getElementById("scanImageLayer");
    imgEl.setAttribute("href", sheet.image_url);
    imgEl.setAttribute("width", String(sheet.width_px));
    imgEl.setAttribute("height", String(sheet.height_px));
    imgEl.setAttribute("opacity", String(state.scanOpacity));

    const detMap = new Map();
    (sheet.details || []).forEach((d) => detMap.set(d.detail_id, d));
    const focusDet = getActiveDetail(sheet);
    const symScale = Math.max(0.14, Math.min(1.0, vb.w / 1050));

    // 1. Imperial Coordinate Grid (when focused on a calibrated detail or Sheet 1:1)
    const gridLayer = document.getElementById("imperialGridLayer");
    gridLayer.innerHTML = "";
    if (state.showGrid && focusDet && focusDet.origin_px && focusDet.px_per_ft_x && focusDet.px_per_ft_y) {
      const [ox, oy] = focusDet.origin_px;
      const pxX = focusDet.px_per_ft_x;
      const pxY = focusDet.px_per_ft_y;
      const [x0, y0, x1, y1] = focusDet.bbox_px;
      const stepX = chooseGridStepFt(pxX);
      const stepY = chooseGridStepFt(pxY);
      const fontSize = Math.max(3, Math.min(9.5, vb.w * 0.011));

      for (let k = Math.ceil((x0 - ox) / pxX / stepX); k <= Math.floor((x1 - ox) / pxX / stepX); k++) {
        const gx = ox + k * stepX * pxX;
        gridLayer.appendChild(svgEl("line", {
          x1: gx, y1: y0, x2: gx, y2: y1,
          stroke: "#64748b", "stroke-width": "0.65", "stroke-opacity": "0.45",
        }));
        const t = svgEl("text", {
          x: gx, y: y1 + fontSize * 1.1, fill: "#1e293b", "font-family": "monospace",
          "font-size": fontSize, "text-anchor": "middle",
        });
        t.textContent = formatFtTick(k * stepX);
        gridLayer.appendChild(t);
      }

      for (let k = Math.ceil((oy - y1) / pxY / stepY); k <= Math.floor((oy - y0) / pxY / stepY); k++) {
        const gy = oy - k * stepY * pxY;
        gridLayer.appendChild(svgEl("line", {
          x1: x0, y1: gy, x2: x1, y2: gy,
          stroke: "#64748b", "stroke-width": "0.65", "stroke-opacity": "0.45",
        }));
        const t = svgEl("text", {
          x: x0 - fontSize * 0.35, y: gy + fontSize * 0.3, fill: "#1e293b", "font-family": "monospace",
          "font-size": fontSize, "text-anchor": "end",
        });
        t.textContent = formatFtTick(k * stepY);
        gridLayer.appendChild(t);
      }
    }

    // 2. DetailViewport Boxes
    const boxLayer = document.getElementById("detailBoxesLayer");
    boxLayer.innerHTML = "";
    const viewColors = state.bundle.view_type_colors || {};
    if (state.showBoxes) {
      (sheet.details || []).forEach((d) => {
        if (state.viewMode === "detail" && focusDet && d.detail_id !== focusDet.detail_id) return;
        const [x0, y0, x1, y1] = d.bbox_px;
        const col = viewColors[d.view_type] || "#0284c7";
        const isSel = d.detail_id === state.activeDetailId;
        const g = svgEl("g", { class: `sv-bbox-group ${isSel ? "is-selected" : ""}` });
        g.appendChild(svgEl("rect", {
          x: x0, y: y0, width: x1 - x0, height: y1 - y0,
          fill: col, "fill-opacity": isSel ? "0.14" : "0.06",
          stroke: col, "stroke-width": "1.2",
          class: "sv-bbox-rect",
        }));
        if (state.viewMode === "full") {
          const badge = `${d.detail_id} · ${d.scale_label || "N.T.S."}`;
          const bw = Math.max(54, badge.length * 6.4 + 10);
          const by = y0 < 16 ? y0 : y0 - 15;
          g.appendChild(svgEl("rect", {
            x: x0, y: by, width: Math.min(bw, sheet.width_px - x0), height: "15",
            fill: col, "fill-opacity": "0.9", rx: "2",
          }));
          const txt = svgEl("text", {
            x: x0 + 4, y: by + 11, fill: "#ffffff", "font-family": "monospace",
            "font-size": "9.5", "font-weight": "700",
          });
          txt.textContent = badge;
          g.appendChild(txt);
        }
        g.addEventListener("click", (ev) => {
          ev.stopPropagation();
          selectDetail(d.detail_id, true);
        });
        boxLayer.appendChild(g);
      });
    }

    // 2.5 Cross-sheet Level Layer Overlays
    renderLevelOverlaysLayer(sheet, focusDet, symScale);

    // 3. Semantic Vector Primitives
    const vecLayer = document.getElementById("semanticVectorsLayer");
    vecLayer.innerHTML = "";
    vecLayer.setAttribute("opacity", String(state.vecOpacity));
    const matStyles = state.bundle.material_styles || {};

    (sheet.primitives || []).forEach((prim) => {
      const det = detMap.get(prim.detail_id);
      if (!det) return;
      if (state.viewMode === "detail" && focusDet && det.detail_id !== focusDet.detail_id) return;
      const matKey = prim.fabrica_material_id && matStyles[prim.fabrica_material_id] ? prim.fabrica_material_id : "datum";
      if (!state.visibleMaterials.has(matKey)) return;
      const grpKey = KIND_TO_GROUP[prim.kind] || "walls";
      if (!state.visibleKindGroups.has(grpKey)) return;

      const pts = (prim.points_ft || []).map((pt) => ftToSheetPx(pt, det)).filter(Boolean);
      if (pts.length === 0) return;

      const cad = resolvePrimCadStyle(prim, matStyles);
      const isHi = prim.id === state.hoveredPrimId || prim.id === state.selectedPrimId;
      const baseSw = 1.0;
      const handleSelect = (ev) => {
        if (state.drawTool !== "pan") return;
        ev.stopPropagation();
        selectPrimitive(prim, { clientX: ev.clientX, clientY: ev.clientY });
      };

      if (prim.kind === "working_point") {
        const [wx, wy] = pts[0];
        const rWp = 4.0 * symScale;
        const arm = rWp * 1.75;
        const grp = svgEl("g", { class: `sv-vec-shape ${isHi ? "is-selected" : ""}` });
        grp.dataset.primId = prim.id;
        grp.appendChild(svgEl("circle", {
          cx: wx, cy: wy, r: rWp,
          fill: cad.fill, "fill-opacity": "0.28",
          stroke: cad.stroke, "stroke-width": "1.1",
        }));
        grp.appendChild(svgEl("line", { x1: wx - arm, y1: wy, x2: wx + arm, y2: wy, stroke: cad.stroke, "stroke-width": "1.1" }));
        grp.appendChild(svgEl("line", { x1: wx, y1: wy - arm, x2: wx, y2: wy + arm, stroke: cad.stroke, "stroke-width": "1.1" }));
        if (prim.label) {
          const t = svgEl("text", {
            x: wx + arm + rWp * 0.5, y: wy - rWp * 0.4,
            fill: "#92400e", "font-family": "monospace",
            "font-size": 8.5 * symScale,
            "font-weight": "700",
          });
          t.textContent = prim.label;
          grp.appendChild(t);
        }
        grp.addEventListener("mouseenter", () => setHoveredPrim(prim.id));
        grp.addEventListener("mouseleave", () => setHoveredPrim(null));
        grp.addEventListener("click", handleSelect);
        vecLayer.appendChild(grp);
        return;
      }

      if (pts.length < 2) return;
      let renderPts = pts;
      if (prim.kind === "break_line" && pts.length === 2) {
        const [[x0, y0], [x1, y1]] = pts;
        const dx = x1 - x0;
        const dy = y1 - y0;
        const segLen = Math.hypot(dx, dy);
        if (segLen >= 18 * symScale) {
          const ux = dx / segLen;
          const uy = dy / segLen;
          const nx = -uy;
          const ny = ux;
          const mx = 0.5 * (x0 + x1);
          const my = 0.5 * (y0 + y1);
          const jog = 6.0 * symScale;
          const amp = 5.5 * symScale;
          renderPts = [
            [x0, y0],
            [mx - ux * jog, my - uy * jog],
            [mx - ux * (jog * 0.35) + nx * amp, my - uy * (jog * 0.35) + ny * amp],
            [mx + ux * (jog * 0.35) - nx * amp, my + uy * (jog * 0.35) - ny * amp],
            [mx + ux * jog, my + uy * jog],
            [x1, y1],
          ];
        }
      }
      const ptsAttr = renderPts.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" ");
      const hasFill = Boolean(prim.closed && state.showFills && cad.fillOp > 0);
      const shapeAttrs = {
        points: ptsAttr,
        fill: hasFill ? cad.fill : "none",
        "fill-opacity": hasFill ? String(cad.fillOp) : "0",
        stroke: cad.stroke,
        "stroke-width": (baseSw * cad.widthMul).toFixed(2),
      };
      if (!hasFill) shapeAttrs["pointer-events"] = "stroke";
      if (cad.dash) shapeAttrs["stroke-dasharray"] = cad.dash;

      const grp = svgEl("g", { class: `sv-vec-shape ${isHi ? "is-selected" : ""}` });
      grp.dataset.primId = prim.id;
      if (!hasFill) {
        grp.appendChild(svgEl(prim.closed ? "polygon" : "polyline", {
          points: ptsAttr,
          fill: "none",
          stroke: "transparent",
          "stroke-width": "12",
          "pointer-events": "stroke",
          "vector-effect": "non-scaling-stroke",
        }));
      }
      grp.appendChild(svgEl(prim.closed ? "polygon" : "polyline", shapeAttrs));
      grp.addEventListener("mouseenter", () => setHoveredPrim(prim.id));
      grp.addEventListener("mouseleave", () => setHoveredPrim(null));
      grp.addEventListener("click", handleSelect);
      vecLayer.appendChild(grp);

      if (prim.label && cad.bubble) {
        const [bx, by] = pts[0];
        const lblStr = String(prim.label);
        if (prim.kind === "datum_line" && lblStr.length > 3) {
          const fSz = 7.0 * symScale;
          const pillW = Math.max(22 * symScale, lblStr.length * fSz * 0.62 + 8 * symScale);
          const pillH = 11.5 * symScale;
          vecLayer.appendChild(svgEl("rect", {
            x: bx, y: by - pillH * 0.5, width: pillW, height: pillH, rx: 3 * symScale,
            fill: "#ffffff", "fill-opacity": "0.92",
            stroke: cad.stroke, "stroke-width": "1.1", "vector-effect": "non-scaling-stroke",
          }));
          const bTxt = svgEl("text", {
            x: bx + 4 * symScale, y: by + fSz * 0.35, fill: cad.stroke,
            "font-family": "monospace", "font-size": fSz, "font-weight": "700",
          });
          bTxt.textContent = lblStr;
          vecLayer.appendChild(bTxt);
        } else {
          const rB = (prim.kind === "section_cut" ? 9.5 : 8.0) * symScale;
          const fSz = 8.0 * symScale;
          vecLayer.appendChild(svgEl("circle", {
            cx: bx, cy: by, r: rB, fill: "#ffffff", "fill-opacity": "0.92",
            stroke: cad.stroke, "stroke-width": "1.15", "vector-effect": "non-scaling-stroke",
          }));
          const bTxt = svgEl("text", {
            x: bx, y: by + fSz * 0.35, fill: cad.stroke,
            "font-family": "monospace", "font-size": fSz, "font-weight": "700", "text-anchor": "middle",
          });
          bTxt.textContent = lblStr;
          vecLayer.appendChild(bTxt);
        }
      }
    });

    // 4. Origin Crosshairs
    const orgLayer = document.getElementById("originMarkerLayer");
    orgLayer.innerHTML = "";
    if (state.showOrigin) {
      const list = focusDet ? [focusDet] : (sheet.details || []);
      const rCross = 8.0 * symScale;
      const rDot = 2.6 * symScale;
      list.forEach((d) => {
        if (!d.origin_px) return;
        const [ox, oy] = d.origin_px;
        orgLayer.appendChild(svgEl("circle", { cx: ox, cy: oy, r: rDot, fill: "#f59e0b" }));
        orgLayer.appendChild(svgEl("line", { x1: ox - rCross, y1: oy, x2: ox + rCross, y2: oy, stroke: "#f59e0b", "stroke-width": "1.2", "vector-effect": "non-scaling-stroke" }));
        orgLayer.appendChild(svgEl("line", { x1: ox, y1: oy - rCross, x2: ox, y2: oy + rCross, stroke: "#f59e0b", "stroke-width": "1.2", "vector-effect": "non-scaling-stroke" }));
      });
    }

    const rmsDet = focusDet && focusDet.calibration_rms_px != null
      ? focusDet
      : getPrimaryPlanDetail(sheet);
    const rmsSuffix = rmsDet && rmsDet.calibration_rms_px != null
      ? ` · RMS ${Number(rmsDet.calibration_rms_px).toFixed(2)} px`
      : "";
    const inkMean = focusDet && focusDet.eval_mean_ink_px != null
      ? focusDet.eval_mean_ink_px
      : sheet.eval_mean_ink_px;
    const inkHit = focusDet && focusDet.eval_hit2_pct != null
      ? focusDet.eval_hit2_pct
      : sheet.eval_hit2_pct;
    const inkSuffix = inkMean != null
      ? ` · Ink ${Number(inkMean).toFixed(2)} px${inkHit != null ? ` (${Math.round(Number(inkHit))}%)` : ""}`
      : "";
    const scopeTxt = focusDet
      ? `${sheet.sheet_id} · ${focusDet.detail_id} (${focusDet.scale_label})${rmsSuffix}${inkSuffix}`
      : `${sheet.sheet_id} · Full Sheet (${(sheet.details || []).length} details)${rmsSuffix}${inkSuffix}`;
    document.getElementById("activeScopeBadge").textContent = scopeTxt;

    renderUserTracesLayer();
    renderUserDraftLayer();
  }

  function renderUserTracesLayer() {
    const layer = document.getElementById("userTracesLayer");
    if (!layer) return;
    layer.innerHTML = "";
    if (!state.showUserTraces) return;
    const sheet = getActiveSheet();
    if (!sheet) return;
    const vb = computeStageViewBox(sheet);
    const symScale = Math.max(0.14, Math.min(1.0, vb.w / 1050));

    state.userTraces
      .filter((t) => t.sheet_id === sheet.sheet_id)
      .forEach((tr) => {
        const pts = tr.points_px || [];
        if (!pts.length) return;
        const isSel = tr.id === state.selectedTraceId;
        const isAddressed = tr.status === "addressed";
        const baseCol = isAddressed
          ? "#10b981"
          : (tr.kind === "crop" ? "#f97316" : (tr.kind === "position" ? "#06b6d4" : "#ef4444"));
        const col = isSel ? "#facc15" : baseCol;
        const grp = svgEl("g", { class: `sv-user-shape ${isSel ? "is-selected" : ""} ${isAddressed ? "is-addressed" : ""}` });
        let anchorPx = pts[0];

        if (tr.kind === "crop" && pts.length >= 2) {
          const x0 = Math.min(pts[0][0], pts[1][0]);
          const y0 = Math.min(pts[0][1], pts[1][1]);
          const x1 = Math.max(pts[0][0], pts[1][0]);
          const y1 = Math.max(pts[0][1], pts[1][1]);
          grp.appendChild(svgEl("rect", {
            x: x0, y: y0, width: Math.max(1, x1 - x0), height: Math.max(1, y1 - y0),
            fill: col, "fill-opacity": "0.12",
            stroke: col, "stroke-width": "2.0", "stroke-dasharray": "6,3",
          }));
          [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].forEach(([cx, cy]) => {
            grp.appendChild(svgEl("circle", { cx, cy, r: 2.3 * symScale, fill: col }));
          });
          anchorPx = [x0, y0];
        } else if (tr.kind === "position" && pts.length >= 2) {
          const [x0, y0] = pts[0];
          const [ax, ay] = pts[1];
          grp.appendChild(svgEl("line", {
            x1: x0, y1: y0, x2: ax, y2: y0,
            stroke: col, "stroke-width": "1.0", "stroke-dasharray": "3,3", "stroke-opacity": "0.75",
          }));
          grp.appendChild(svgEl("line", {
            x1: ax, y1: y0, x2: ax, y2: ay,
            stroke: col, "stroke-width": "1.0", "stroke-dasharray": "3,3", "stroke-opacity": "0.75",
          }));
          grp.appendChild(svgEl("line", {
            x1: x0, y1: y0, x2: ax, y2: ay,
            stroke: col, "stroke-width": "2.1", "stroke-linecap": "round",
          }));
          grp.appendChild(svgEl("circle", {
            cx: x0, cy: y0, r: 3.2 * symScale,
            fill: "#0f172a", stroke: col, "stroke-width": "1.8",
          }));
          const ang = Math.atan2(ay - y0, ax - x0);
          const headLen = 9.0 * symScale;
          const a1 = ang + Math.PI * 0.82;
          const a2 = ang - Math.PI * 0.82;
          grp.appendChild(svgEl("polygon", {
            points: `${ax},${ay} ${(ax + headLen * Math.cos(a1)).toFixed(2)},${(ay + headLen * Math.sin(a1)).toFixed(2)} ${(ax + headLen * Math.cos(a2)).toFixed(2)},${(ay + headLen * Math.sin(a2)).toFixed(2)}`,
            fill: col, stroke: col, "stroke-width": "1.0",
          }));
          anchorPx = [0.5 * (x0 + ax), 0.5 * (y0 + ay)];
        } else if (tr.kind === "point") {
          const [px, py] = pts[0];
          const r = 4.2 * symScale;
          grp.appendChild(svgEl("circle", { cx: px, cy: py, r, fill: col, "fill-opacity": "0.35", stroke: col, "stroke-width": "1.6" }));
          grp.appendChild(svgEl("line", { x1: px - r * 1.6, y1: py, x2: px + r * 1.6, y2: py, stroke: col, "stroke-width": "1.4" }));
          grp.appendChild(svgEl("line", { x1: px, y1: py - r * 1.6, x2: px, y2: py + r * 1.6, stroke: col, "stroke-width": "1.4" }));
        } else if (tr.kind === "circle" && pts.length >= 2) {
          const [cx, cy] = pts[0];
          const r = Math.hypot(pts[1][0] - cx, pts[1][1] - cy);
          grp.appendChild(svgEl("circle", { cx, cy, r, fill: col, "fill-opacity": "0.14", stroke: col, "stroke-width": "1.9" }));
          grp.appendChild(svgEl("circle", { cx, cy, r: 2.3 * symScale, fill: col }));
          anchorPx = [cx + r * 0.72, cy - r * 0.72];
        } else if (tr.kind === "callout" && pts.length >= 2) {
          const [ax, ay] = pts[0];
          const [bx, by] = pts[1];
          grp.appendChild(svgEl("line", { x1: bx, y1: by, x2: ax, y2: ay, stroke: col, "stroke-width": "1.9", "stroke-linecap": "round" }));
          const ang = Math.atan2(ay - by, ax - bx);
          const headLen = 8.5 * symScale;
          const a1 = ang + Math.PI * 0.82;
          const a2 = ang - Math.PI * 0.82;
          grp.appendChild(svgEl("polygon", {
            points: `${ax},${ay} ${(ax + headLen * Math.cos(a1)).toFixed(2)},${(ay + headLen * Math.sin(a1)).toFixed(2)} ${(ax + headLen * Math.cos(a2)).toFixed(2)},${(ay + headLen * Math.sin(a2)).toFixed(2)}`,
            fill: col,
            stroke: col,
            "stroke-width": "1.0",
          }));
          grp.appendChild(svgEl("circle", { cx: bx, cy: by, r: 2.2 * symScale, fill: col }));
          anchorPx = [bx, by];
        } else if (pts.length >= 2) {
          const ptsAttr = pts.map(([x, y]) => `${x},${y}`).join(" ");
          const tag = tr.kind === "polygon" && pts.length >= 3 ? "polygon" : "polyline";
          grp.appendChild(svgEl(tag, {
            points: ptsAttr,
            fill: tag === "polygon" ? col : "none",
            "fill-opacity": tag === "polygon" ? "0.14" : "0",
            stroke: col,
            "stroke-width": "1.9",
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
          }));
          if (tr.kind !== "freehand") {
            pts.forEach(([vx, vy]) => {
              grp.appendChild(svgEl("circle", { cx: vx, cy: vy, r: 2.2 * symScale, fill: col }));
            });
          }
          const midIdx = Math.floor(pts.length / 2);
          anchorPx = pts.length === 2
            ? [0.5 * (pts[0][0] + pts[1][0]), 0.5 * (pts[0][1] + pts[1][1])]
            : pts[midIdx];
        }

        let displayTxt = (tr.comment || tr.note || tr.label || "").trim();
        if (tr.kind === "crop" && !(tr.comment || "").trim()) {
          const m = tr.metrics || {};
          displayTxt = `CROP ${tr.detail_id || ""} ${m.bbox_px ? `[${m.bbox_px.join(",")}]` : ""}`.trim();
        } else if (tr.kind === "position" && !(tr.comment || "").trim()) {
          const dx = (pts[1][0] - pts[0][0]).toFixed(1);
          const dy = (pts[1][1] - pts[0][1]).toFixed(1);
          displayTxt = `MOVE Δpx (${dx}, ${dy})`;
        }
        if (displayTxt) {
          const [lx, ly] = anchorPx;
          const lblCol = isAddressed ? "#047857" : (tr.kind === "crop" ? "#c2410c" : (tr.kind === "position" ? "#0e7490" : "#dc2626"));
          const txt = svgEl("text", {
            x: lx + 6 * symScale,
            y: ly - 5 * symScale,
            fill: lblCol,
            stroke: "#ffffff",
            "stroke-width": "2.6",
            "paint-order": "stroke",
            "font-family": "monospace",
            "font-size": 8.8 * symScale,
            "font-weight": "700",
          });
          txt.textContent = isAddressed ? `[CHECK] ${displayTxt}` : displayTxt;
          grp.appendChild(txt);
        }

        grp.addEventListener("click", (ev) => {
          if (state.drawTool !== "pan") return;
          ev.stopPropagation();
          state.selectedTraceId = tr.id;
          state.activeTab = "traces";
          renderUserTracesLayer();
          renderInspector(sheet);
        });
        layer.appendChild(grp);
      });
  }

  function renderUserDraftLayer() {
    const layer = document.getElementById("userDraftLayer");
    if (!layer) return;
    layer.innerHTML = "";
    if (state.drawTool === "pan") return;
    const sheet = getActiveSheet();
    if (!sheet) return;
    const vb = computeStageViewBox(sheet);
    const symScale = Math.max(0.14, Math.min(1.0, vb.w / 1050));

    const pts = [...state.draftPointsPx];
    if (state.draftHoverPx) pts.push(state.draftHoverPx);

    if (state.drawTool === "crop" && state.draftPointsPx.length === 1 && state.draftHoverPx) {
      const x0 = Math.min(state.draftPointsPx[0][0], state.draftHoverPx[0]);
      const y0 = Math.min(state.draftPointsPx[0][1], state.draftHoverPx[1]);
      const x1 = Math.max(state.draftPointsPx[0][0], state.draftHoverPx[0]);
      const y1 = Math.max(state.draftPointsPx[0][1], state.draftHoverPx[1]);
      layer.appendChild(svgEl("rect", {
        x: x0, y: y0, width: Math.max(1, x1 - x0), height: Math.max(1, y1 - y0),
        fill: "#f97316", "fill-opacity": "0.14",
        stroke: "#f97316", "stroke-width": "1.9", "stroke-dasharray": "5,3",
        "vector-effect": "non-scaling-stroke",
      }));
    } else if (state.drawTool === "position" && state.draftPointsPx.length === 1 && state.draftHoverPx) {
      const [x0, y0] = state.draftPointsPx[0];
      const [x1, y1] = state.draftHoverPx;
      layer.appendChild(svgEl("line", {
        x1: x0, y1: y0, x2: x1, y2: y1,
        stroke: "#06b6d4", "stroke-width": "2.0", "stroke-dasharray": "4,3",
        "vector-effect": "non-scaling-stroke",
      }));
      layer.appendChild(svgEl("circle", {
        cx: x0, cy: y0, r: 2.8 * symScale,
        fill: "#0f172a", stroke: "#06b6d4", "stroke-width": "1.6", "vector-effect": "non-scaling-stroke",
      }));
    } else if (state.drawTool === "circle" && state.draftPointsPx.length === 1 && state.draftHoverPx) {
      const [cx, cy] = state.draftPointsPx[0];
      const [hx, hy] = state.draftHoverPx;
      const r = Math.hypot(hx - cx, hy - cy);
      layer.appendChild(svgEl("circle", {
        cx, cy, r,
        fill: "#ef4444", "fill-opacity": "0.14",
        stroke: "#ef4444", "stroke-width": "1.7", "stroke-dasharray": "4,3",
        "vector-effect": "non-scaling-stroke",
      }));
    } else if (pts.length >= 2) {
      const ptsAttr = pts.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(" ");
      layer.appendChild(svgEl("polyline", {
        points: ptsAttr,
        fill: "none",
        stroke: "#ef4444", "stroke-width": "1.7",
        "stroke-dasharray": state.drawTool === "freehand" ? "none" : "4,3",
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
        "vector-effect": "non-scaling-stroke",
      }));
    }
    if (state.drawTool !== "freehand") {
      state.draftPointsPx.forEach(([vx, vy], idx) => {
        layer.appendChild(svgEl("circle", {
          cx: vx, cy: vy, r: (idx === 0 ? 3.2 : 2.2) * symScale,
          fill: idx === 0 ? "#facc15" : "#ef4444",
          stroke: "#111827", "stroke-width": "0.8", "vector-effect": "non-scaling-stroke",
        }));
      });
    }
  }

  function setHoveredPrim(primId) {
    state.hoveredPrimId = primId;
    document.querySelectorAll(".sv-vec-shape").forEach((el) => {
      el.classList.toggle("is-hovered", el.dataset.primId === primId || el.dataset.primId === state.selectedPrimId);
    });
    document.querySelectorAll(".sv-card[data-prim-id]").forEach((el) => {
      el.classList.toggle("is-highlighted", el.dataset.primId === primId || el.dataset.primId === state.selectedPrimId);
    });
  }

  function hideVectorDetailPopup() {
    const pop = document.getElementById("vectorDetailPopup");
    if (pop) pop.hidden = true;
  }

  function scrollSelectedVectorCardIntoView() {
    if (!state.selectedPrimId) return;
    requestAnimationFrame(() => {
      const card = Array.from(document.querySelectorAll("#tabVectors .sv-card[data-prim-id]"))
        .find((el) => el.dataset.primId === state.selectedPrimId);
      if (card) card.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  }

  function projectPrimCentroidToViewport(prim, sheet, hostDetail = null) {
    const vp = document.getElementById("canvasViewport");
    const grp = document.getElementById("stageTransformGroup");
    const det = hostDetail || (sheet.details || []).find((d) => d.detail_id === prim.detail_id);
    if (!vp || !grp || !det) return { x: 180, y: 120 };
    const pts = (prim.points_ft || []).map((pt) => ftToSheetPx(pt, det)).filter(Boolean);
    if (!pts.length) return { x: 180, y: 120 };
    const mx = pts.reduce((a, p) => a + p[0], 0) / pts.length;
    const my = pts.reduce((a, p) => a + p[1], 0) / pts.length;
    const ctm = grp.getScreenCTM();
    const vpRect = vp.getBoundingClientRect();
    if (!ctm) return { x: vpRect.width * 0.5, y: vpRect.height * 0.35 };
    const sp = new DOMPoint(mx, my).matrixTransform(ctm);
    return { x: sp.x - vpRect.left, y: sp.y - vpRect.top };
  }

  function showVectorDetailPopup(prim, sheet, clientPt = null, sourceSheet = null, hostDetail = null) {
    const pop = document.getElementById("vectorDetailPopup");
    const vp = document.getElementById("canvasViewport");
    if (!pop || !vp || !prim || !sheet) return;
    const targetSheet = sourceSheet || sheet;
    const isOverlay = Boolean(sourceSheet && sourceSheet.sheet_id !== sheet.sheet_id);
    const styles = state.bundle.material_styles || {};
    const st = styles[prim.fabrica_material_id];
    const matLabel = st ? st.label : (prim.fabrica_material_id || "Datum / Ref.");
    const swCol = st ? st.fill : "#e11d48";
    const xs = prim.points_ft.map((pt) => pt[0]);
    const ys = prim.points_ft.map((pt) => pt[1]);
    const wFt = (Math.max(...xs) - Math.min(...xs)).toFixed(2);
    const hFt = (Math.max(...ys) - Math.min(...ys)).toFixed(2);
    const thkTxt = prim.thickness_in ? `${prim.thickness_in}"` : "—";

    pop.innerHTML = `
      <div class="sv-vec-popup-hdr">
        <div>
          ${isOverlay ? `<div class="sv-vec-popup-src">Overlay &middot; Source: ${targetSheet.sheet_id}</div>` : ""}
          <div class="sv-vec-popup-id">${prim.id}</div>
          <div class="sv-card-meta" style="margin-top:2px;display:flex;align-items:center;gap:6px;">
            <span class="sv-swatch" style="background:${swCol};"></span>
            <span>${matLabel}</span>
            <span>&middot; ${prim.kind}</span>
          </div>
        </div>
        <button type="button" class="sv-btn-sm" id="closeVecPopupBtn" title="Close popup (Esc)">&#10005;</button>
      </div>
      <div class="sv-vec-popup-grid">
        <span class="sv-vec-popup-k">Source</span><span class="sv-vec-popup-v">${targetSheet.sheet_id}:${prim.detail_id}</span>
        <span class="sv-vec-popup-k">Layer</span><span class="sv-vec-popup-v">${prim.ingetrazo_layer || "—"}</span>
        <span class="sv-vec-popup-k">Extent</span><span class="sv-vec-popup-v">${wFt}' &times; ${hFt}' (${thkTxt})</span>
        <span class="sv-vec-popup-k">Geom</span><span class="sv-vec-popup-v">${prim.closed ? "Closed Poly" : "Open Polyline"} &middot; ${prim.points_ft.length} pts</span>
      </div>
      ${prim.notes ? `<div class="sv-vec-popup-notes">${prim.notes}</div>` : ""}
      <div class="sv-vec-popup-actions">
        ${isOverlay ? `<button type="button" class="sv-btn-sm sv-btn-accent" id="vecPopJumpSrcBtn">Open ${targetSheet.sheet_id} &#8599;</button>` : ""}
        <button type="button" class="sv-btn-sm sv-tool-btn is-advice" id="vecPopPosBtn">Advise Position</button>
        <button type="button" class="sv-btn-sm sv-tool-btn is-advice" id="vecPopCropBtn">Advise Crop</button>
        <button type="button" class="sv-btn-sm" id="vecPopCalloutBtn">Callout</button>
        <button type="button" class="sv-btn-sm" id="vecPopCopyBtn">Copy ID</button>
      </div>
    `;

    pop.hidden = false;
    const vpRect = vp.getBoundingClientRect();
    let localX;
    let localY;
    if (clientPt) {
      localX = clientPt.clientX - vpRect.left + 16;
      localY = clientPt.clientY - vpRect.top + 16;
    } else {
      const cpt = projectPrimCentroidToViewport(prim, sheet, hostDetail);
      localX = cpt.x + 16;
      localY = cpt.y + 16;
    }
    const popW = pop.offsetWidth || 300;
    const popH = pop.offsetHeight || 190;
    if (localX + popW > vpRect.width - 12) localX = Math.max(12, localX - popW - 32);
    if (localY + popH > vpRect.height - 12) localY = Math.max(12, localY - popH - 32);
    pop.style.left = `${Math.round(Math.max(12, Math.min(vpRect.width - popW - 12, localX)))}px`;
    pop.style.top = `${Math.round(Math.max(12, Math.min(vpRect.height - popH - 12, localY)))}px`;

    document.getElementById("closeVecPopupBtn").addEventListener("click", () => hideVectorDetailPopup());
    const jumpSrcBtn = document.getElementById("vecPopJumpSrcBtn");
    if (jumpSrcBtn) {
      jumpSrcBtn.addEventListener("click", () => {
        selectSheet(targetSheet.sheet_id, prim.detail_id, "full");
      });
    }
    document.getElementById("vecPopPosBtn").addEventListener("click", () => {
      state.pendingAdviceContext = {
        sheetId: sheet.sheet_id,
        detailId: hostDetail ? hostDetail.detail_id : prim.detail_id,
        targetPrimId: prim.id,
        defaultComment: `Move ${prim.id} (${targetSheet.sheet_id}): `,
      };
      hideVectorDetailPopup();
      setDrawTool("position");
    });
    document.getElementById("vecPopCropBtn").addEventListener("click", () => {
      state.pendingAdviceContext = {
        sheetId: sheet.sheet_id,
        detailId: hostDetail ? hostDetail.detail_id : prim.detail_id,
        targetPrimId: prim.id,
        defaultComment: `Crop ${prim.detail_id} (${targetSheet.sheet_id}): `,
      };
      hideVectorDetailPopup();
      setDrawTool("crop");
    });
    document.getElementById("vecPopCalloutBtn").addEventListener("click", () => {
      state.pendingAdviceContext = {
        sheetId: sheet.sheet_id,
        detailId: hostDetail ? hostDetail.detail_id : prim.detail_id,
        targetPrimId: prim.id,
        defaultComment: `${prim.id} (${targetSheet.sheet_id}): `,
      };
      hideVectorDetailPopup();
      setDrawTool("callout");
    });
    document.getElementById("vecPopCopyBtn").addEventListener("click", () => {
      navigator.clipboard?.writeText(prim.id);
      const b = document.getElementById("vecPopCopyBtn");
      if (b) {
        b.textContent = "Copied!";
        setTimeout(() => { b.textContent = "Copy ID"; }, 1000);
      }
    });
  }

  function selectPrimitive(prim, clientPt = null) {
    const sheet = getActiveSheet();
    if (!sheet || !prim) return;
    state.selectedPrimId = prim.id;
    state.activeTab = "vectors";
    if (state.activeDetailId && state.activeDetailId !== prim.detail_id) {
      state.activeDetailId = prim.detail_id;
    }
    renderAllPanels();
    renderStage();
    scrollSelectedVectorCardIntoView();
    showVectorDetailPopup(prim, sheet, clientPt);
  }

  function buildWorldFrameFromEditor(draft) {
    const rad = (Number(draft.azimuthDeg) * Math.PI) / 180;
    const ux = Number(Math.cos(rad).toFixed(6));
    const uy = Number(Math.sin(rad).toFixed(6));
    let uAxis = [1, 0, 0];
    let vAxis = [0, 1, 0];
    if (draft.plane === "radial") {
      uAxis = [ux, uy, 0];
      vAxis = [0, 0, 1];
    } else if (draft.plane === "yz") {
      uAxis = [0, 1, 0];
      vAxis = [0, 0, 1];
    } else if (draft.plane === "xz") {
      uAxis = [1, 0, 0];
      vAxis = [0, 0, 1];
    }
    return {
      origin_ft: [Number(draft.x), Number(draft.y), Number(draft.z)],
      u_axis: uAxis,
      v_axis: vAxis,
      section_cut: draft.plane === "radial"
        ? { mode: "radial", radialDeg: Number(draft.azimuthDeg), flip: false }
        : (draft.plane === "xy" ? { mode: "z", pos_m: Number((draft.z * 0.3048 + 0.8).toFixed(2)), flip: false } : null),
      placement_note: draft.note || "",
    };
  }

  function initWfDraft(det) {
    const wf = det && det.world_frame ? det.world_frame : null;
    if (!wf) {
      return { plane: "radial", x: 0, y: 0, z: 0, azimuthDeg: 99.37, note: det ? det.title : "" };
    }
    const [ox, oy, oz] = wf.origin_ft || [0, 0, 0];
    const [ux, uy, uz] = wf.u_axis || [1, 0, 0];
    const vz = (wf.v_axis || [0, 1, 0])[2];
    let plane = "radial";
    if (Math.abs(vz) < 0.2) plane = "xy";
    else if (Math.abs(ux) < 0.01 && Math.abs(uy - 1) < 0.01) plane = "yz";
    else if (Math.abs(uy) < 0.01 && Math.abs(ux - 1) < 0.01 && Math.abs(uz) < 0.01) plane = "xz";
    const az = Number(((Math.atan2(uy, ux) * 180) / Math.PI).toFixed(2));
    return { plane, x: ox, y: oy, z: oz, azimuthDeg: az, note: wf.placement_note || "" };
  }

  function renderInspector(sheet) {
    if (!sheet) return;
    const det = getActiveDetail(sheet);
    const prims = (sheet.primitives || []).filter((p) => !det || p.detail_id === det.detail_id);
    const facts = (sheet.facts || []).filter((f) => !det || f.detail_id === det.detail_id);
    const styles = state.bundle.material_styles || {};

    document.getElementById("cntVectors").textContent = String(prims.length);
    document.getElementById("cntFacts").textContent = String(facts.length);
    const n3d = det ? (det.has_3d_placement ? 1 : 0) : (sheet.details || []).filter((d) => d.has_3d_placement).length;
    document.getElementById("cnt3d").textContent = String(n3d);
    const sheetTraces = state.userTraces.filter((t) => t.sheet_id === sheet.sheet_id);
    const cntTrEl = document.getElementById("cntTraces");
    if (cntTrEl) cntTrEl.textContent = String(sheetTraces.length);

    document.querySelectorAll(".sv-tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === state.activeTab));
    document.querySelectorAll(".sv-tab-body").forEach((el) => el.classList.remove("active"));
    const tabId = { vectors: "tabVectors", facts: "tabFacts", space3d: "tabSpace3d", traces: "tabTraces", review: "tabReview" }[state.activeTab];
    document.getElementById(tabId).classList.add("active");

    // 1. Vectors Tab
    const vBox = document.getElementById("tabVectors");
    vBox.innerHTML = "";
    const nFlaggedInScope = prims.filter((p) => p.eval_flag === "miss" || p.eval_flag === "warn").length;
    if (prims.length > 0) {
      const bar = document.createElement("div");
      bar.style.cssText = "display:flex;align-items:center;justify-content:space-between;padding:4px 2px 8px;font-size:11px;color:#94a3b8;";
      bar.innerHTML = `
        <label class="sv-chk" style="margin:0;cursor:pointer;">
          <input type="checkbox" id="toggleFlaggedOnly" ${state.showFlaggedOnly ? "checked" : ""} />
          Flagged only (${nFlaggedInScope})
        </label>
        <span>${sheet.eval_mean_ink_px != null ? `Avg ink ${Number(sheet.eval_mean_ink_px).toFixed(2)}px` : ""}</span>
      `;
      bar.querySelector("#toggleFlaggedOnly").addEventListener("change", (ev) => {
        state.showFlaggedOnly = Boolean(ev.target.checked);
        renderInspector(sheet);
      });
      vBox.appendChild(bar);
    }
    const visiblePrims = state.showFlaggedOnly
      ? prims.filter((p) => p.eval_flag === "miss" || p.eval_flag === "warn")
      : prims;
    if (visiblePrims.length === 0) {
      vBox.insertAdjacentHTML("beforeend", `<div class="sv-card"><div class="sv-card-meta">${state.showFlaggedOnly ? "No flagged vectors in this scope." : "No vector primitives traced yet for this selection. Check grouped detail scope or start Stage 2 trace."}</div></div>`);
    } else {
      visiblePrims.forEach((p) => {
        const xs = p.points_ft.map((pt) => pt[0]);
        const ys = p.points_ft.map((pt) => pt[1]);
        const wFt = (Math.max(...xs) - Math.min(...xs)).toFixed(2);
        const hFt = (Math.max(...ys) - Math.min(...ys)).toFixed(2);
        const st = styles[p.fabrica_material_id];
        const swCol = st ? st.fill : "#e11d48";
        const lbl = st ? st.label : p.kind;
        const flagBadge = p.eval_flag
          ? `<span class="sv-tag" style="color:${p.eval_flag === "miss" ? "#fb7185" : "#fbbf24"};border-color:${p.eval_flag === "miss" ? "#9f1239" : "#92400e"};" title="Mean ink distance ${Number(p.eval_ink_px || 0).toFixed(2)} px (${p.eval_hit2_pct || 0}% hit@2px)">&#9888; ${Number(p.eval_ink_px || 0).toFixed(1)}px</span>`
          : "";
        const card = document.createElement("div");
        card.className = `sv-card ${p.id === state.selectedPrimId ? "is-highlighted" : ""}`;
        card.dataset.primId = p.id;
        card.innerHTML = `
          <div class="sv-card-hdr">
            <span class="sv-card-id">${p.id}</span>
            <span class="sv-badges">
              ${flagBadge}
              <span class="sv-swatch" style="background:${swCol};"></span>
              <span class="sv-tag">${lbl}</span>
              <span class="sv-tag">${p.closed ? "Poly" : "Line"}</span>
            </span>
          </div>
          <div class="sv-card-meta">
            <strong>Detail:</strong> ${p.detail_id} &middot; <strong>Size:</strong> ${wFt}' &times; ${hFt}'<br>
            <strong>Layer:</strong> ${p.ingetrazo_layer || "—"}<br>
            ${p.notes || ""}
          </div>
        `;
        card.addEventListener("mouseenter", () => setHoveredPrim(p.id));
        card.addEventListener("mouseleave", () => setHoveredPrim(null));
        card.addEventListener("click", () => {
          selectPrimitive(p, null);
        });
        vBox.appendChild(card);
      });
    }

    // 2. Facts Tab
    const fBox = document.getElementById("tabFacts");
    fBox.innerHTML = "";
    if (facts.length === 0) {
      fBox.innerHTML = `<div class="sv-card"><div class="sv-card-meta">No WorkFacts assigned to this detail.</div></div>`;
    } else {
      facts.forEach((f) => {
        const card = document.createElement("div");
        card.className = "sv-card";
        const nom = f.nominal_value !== null && f.nominal_value !== undefined ? `${f.nominal_value} ${f.unit || ""}` : "—";
        const res = f.residual_in !== null && f.residual_in !== undefined ? ` · Res: ${f.residual_in}"` : "";
        card.innerHTML = `
          <div class="sv-card-hdr">
            <span class="sv-card-id">${f.fact_id}</span>
            <span class="sv-tag">${f.category}</span>
          </div>
          <div class="sv-card-meta"><strong>${f.detail_id}</strong> &middot; ${f.subject}</div>
          <div class="sv-ink-quote">${f.raw_ink_text || ""}</div>
          <div class="sv-card-meta">
            <strong>Nominal:</strong> ${nom}${res} &middot; <strong>Verify:</strong> ${f.verification}<br>
            ${f.fabrica_material_id ? `<strong>Material:</strong> ${f.fabrica_material_id}<br>` : ""}
            ${f.model_binding ? `<strong>Binding:</strong> <code>${f.model_binding}</code>` : ""}
          </div>
        `;
        card.addEventListener("click", () => {
          if (f.detail_id && state.activeDetailId !== f.detail_id) selectDetail(f.detail_id, true);
        });
        fBox.appendChild(card);
      });
    }

    // 3. 3D Space Placement Tab
    const sBox = document.getElementById("tabSpace3d");
    sBox.innerHTML = "";
    const targetDet = det || (sheet.details || [])[0];
    if (targetDet) {
      if (!state.wfDraft || state.wfDraft._forKey !== `${sheet.sheet_id}:${targetDet.detail_id}`) {
        state.wfDraft = { ...initWfDraft(targetDet), _forKey: `${sheet.sheet_id}:${targetDet.detail_id}` };
      }
      const d3dUrl = targetDet.has_3d_placement
        ? `scriptorium-3d.html?artifact=${encodeURIComponent(`${sheet.sheet_id}:${targetDet.detail_id}`)}`
        : "scriptorium-3d.html";

      const card = document.createElement("div");
      card.className = "sv-card";
      card.innerHTML = `
        <div class="sv-card-hdr">
          <span class="sv-card-id">${sheet.sheet_id}:${targetDet.detail_id}</span>
          <span class="sv-tag ${targetDet.has_3d_placement ? "sv-tag-3d" : ""}">${targetDet.has_3d_placement ? "Placed in 3D" : "Unplaced"}</span>
        </div>
        <div class="sv-card-meta">${targetDet.world_frame ? (targetDet.world_frame.placement_note || "") : "Configure a world_frame datum in architectural feet below to place this artifact in 3D space."}</div>
        <div style="margin-top:8px;display:flex;gap:6px;flex-wrap:wrap;">
          <a href="${d3dUrl}" class="sv-btn sv-btn-accent">${targetDet.has_3d_placement ? "Inspect in 3D Artifacts ↗" : "Browse 3D Artifacts ↗"}</a>
        </div>
      `;
      sBox.appendChild(card);

      const edCard = document.createElement("div");
      edCard.className = "sv-card";
      edCard.innerHTML = `
        <div class="sv-card-hdr"><span class="sv-card-id">World-Frame Calibration Editor (Feet)</span></div>
        <div class="sv-form-grid">
          <div class="sv-field">
            <label>Plane Orientation</label>
            <select id="wfPlane">
              <option value="radial" ${state.wfDraft.plane === "radial" ? "selected" : ""}>Radial Vertical</option>
              <option value="xy" ${state.wfDraft.plane === "xy" ? "selected" : ""}>Horizontal Plan (XY)</option>
              <option value="yz" ${state.wfDraft.plane === "yz" ? "selected" : ""}>N-S Vertical (YZ)</option>
              <option value="xz" ${state.wfDraft.plane === "xz" ? "selected" : ""}>E-W Vertical (XZ)</option>
            </select>
          </div>
          <div class="sv-field">
            <label>Ray Azimuth (deg CCW)</label>
            <input type="number" step="0.01" id="wfAz" value="${state.wfDraft.azimuthDeg}" />
          </div>
          <div class="sv-field">
            <label>Origin X (ft)</label>
            <input type="number" step="0.05" id="wfX" value="${state.wfDraft.x}" />
          </div>
          <div class="sv-field">
            <label>Origin Y (ft)</label>
            <input type="number" step="0.05" id="wfY" value="${state.wfDraft.y}" />
          </div>
          <div class="sv-field">
            <label>Origin Z (ft)</label>
            <input type="number" step="0.05" id="wfZ" value="${state.wfDraft.z}" />
          </div>
          <div class="sv-field">
            <label>Action</label>
            <button type="button" id="copyWfBtn" class="sv-btn" style="width:100%;justify-content:center;">Copy JSON</button>
          </div>
        </div>
        <pre class="sv-pre" id="wfJsonPreview"></pre>
      `;
      sBox.appendChild(edCard);

      const updatePreview = () => {
        state.wfDraft.plane = document.getElementById("wfPlane").value;
        state.wfDraft.azimuthDeg = Number(document.getElementById("wfAz").value);
        state.wfDraft.x = Number(document.getElementById("wfX").value);
        state.wfDraft.y = Number(document.getElementById("wfY").value);
        state.wfDraft.z = Number(document.getElementById("wfZ").value);
        const obj = buildWorldFrameFromEditor(state.wfDraft);
        document.getElementById("wfJsonPreview").textContent = JSON.stringify({ world_frame: obj }, null, 2);
      };
      ["wfPlane", "wfAz", "wfX", "wfY", "wfZ"].forEach((id) => {
        document.getElementById(id).addEventListener("input", updatePreview);
      });
      document.getElementById("copyWfBtn").addEventListener("click", () => {
        navigator.clipboard?.writeText(document.getElementById("wfJsonPreview").textContent);
        document.getElementById("copyWfBtn").textContent = "Copied!";
        setTimeout(() => { document.getElementById("copyWfBtn").textContent = "Copy JSON"; }, 1200);
      });
      updatePreview();
    }

    // 4. Sketch / Clarify User Traces Tab
    const tBox = document.getElementById("tabTraces");
    if (tBox) {
      tBox.innerHTML = "";
      const actionBar = document.createElement("div");
      actionBar.className = "sv-trace-actions";

      const saveBtn = document.createElement("button");
      saveBtn.type = "button";
      saveBtn.className = "sv-btn sv-btn-accent";
      saveBtn.textContent = "Save to Repo";
      saveBtn.addEventListener("click", () => persistUserTraces());

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "sv-btn";
      copyBtn.textContent = "Copy JSON";
      copyBtn.addEventListener("click", () => {
        navigator.clipboard?.writeText(JSON.stringify({ version: 1, traces: state.userTraces }, null, 2));
        copyBtn.textContent = "Copied!";
        setTimeout(() => { copyBtn.textContent = "Copy JSON"; }, 1200);
      });

      const dlBtn = document.createElement("button");
      dlBtn.type = "button";
      dlBtn.className = "sv-btn";
      dlBtn.textContent = "Download JSON";
      dlBtn.addEventListener("click", () => {
        const blob = new Blob([JSON.stringify({ version: 1, traces: state.userTraces }, null, 2)], { type: "application/json" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "user_traces.json";
        a.click();
      });

      const clrBtn = document.createElement("button");
      clrBtn.type = "button";
      clrBtn.className = "sv-btn";
      clrBtn.textContent = "Clear Sheet";
      clrBtn.addEventListener("click", () => {
        state.userTraces = state.userTraces.filter((t) => t.sheet_id !== sheet.sheet_id);
        state.selectedTraceId = null;
        renderUserTracesLayer();
        renderAllPanels();
        persistUserTraces();
      });

      const addressedCount = sheetTraces.filter((t) => t.status === "addressed").length;

      const allLbl = document.createElement("label");
      allLbl.className = "sv-chk";
      const allChk = document.createElement("input");
      allChk.type = "checkbox";
      allChk.checked = state.showAllSheetTraces;
      allChk.addEventListener("change", () => {
        state.showAllSheetTraces = allChk.checked;
        renderInspector(sheet);
      });
      allLbl.append(allChk, document.createTextNode("All Sheets"));

      actionBar.append(saveBtn, copyBtn, dlBtn, clrBtn);
      if (addressedCount > 0) {
        const confAllBtn = document.createElement("button");
        confAllBtn.type = "button";
        confAllBtn.className = "sv-btn sv-btn-confirm";
        confAllBtn.textContent = `✓ Confirm Addressed (${addressedCount})`;
        confAllBtn.addEventListener("click", () => confirmAddressedForSheet(sheet.sheet_id));
        actionBar.appendChild(confAllBtn);
      }
      actionBar.appendChild(allLbl);
      tBox.appendChild(actionBar);

      const shown = state.showAllSheetTraces ? state.userTraces : sheetTraces;
      if (shown.length === 0) {
        const empty = document.createElement("div");
        empty.className = "sv-card";
        empty.innerHTML = `<div class="sv-card-meta">Pick a tool in the <strong>REDLINE</strong> bar (Crop, Position, Callout, Line, Polygon, Circle, or Draw), mark up the drawing, and remove items once confirmed.${state.resolvedHistory.length ? ` (${state.resolvedHistory.length} confirmed &amp; archived)` : ""}</div>`;
        tBox.appendChild(empty);
      } else {
        shown.forEach((tr) => {
          const tSheet = state.bundle.sheets.find((s) => s.sheet_id === tr.sheet_id) || sheet;
          const m = tr.metrics || computeTraceMetrics(tr, tSheet);
          const card = document.createElement("div");
          const isAddressed = tr.status === "addressed";
          const kindCls = isAddressed ? "is-addressed" : (tr.kind === "crop" ? "is-crop" : (tr.kind === "position" ? "is-position" : ""));
          const tagCls = tr.kind === "crop" ? "sv-tag-crop" : (tr.kind === "position" ? "sv-tag-position" : "");
          const statusTag = isAddressed
            ? `<span class="sv-tag sv-tag-addressed">READY TO CONFIRM</span>`
            : `<span class="sv-tag sv-tag-open">OPEN</span>`;
          card.className = `sv-card sv-trace-card ${kindCls} ${tr.id === state.selectedTraceId ? "is-highlighted" : ""}`;

          let metricSummary = `${(tr.points_px || []).length} pts px`;
          const pxs = tr.points_px || [];
          const dpxStr = pxs.length >= 2
            ? ` · Δpx (${(pxs[pxs.length - 1][0] - pxs[0][0]).toFixed(1)}, ${(pxs[pxs.length - 1][1] - pxs[0][1]).toFixed(1)})`
            : "";
          let adviceHtml = "";
          if (tr.kind === "crop" && m.bbox_px) {
            metricSummary = `Crop [${m.bbox_px.join(", ")}] · ${m.width_px}×${m.height_px} px`;
            const dBoxStr = m.delta_bbox_px ? `<br>Δ vs bbox: [${m.delta_bbox_px.map((v) => (v >= 0 ? `+${v}` : `${v}`)).join(", ")}]` : "";
            adviceHtml = `<div class="sv-advice-box">bbox_px: [${m.bbox_px.join(", ")}]${dBoxStr}</div>`;
          } else if (tr.kind === "position" && m.delta_px) {
            const dftStr = m.delta_ft ? ` · Δft (${m.delta_ft[0] >= 0 ? "+" : ""}${m.delta_ft[0].toFixed(2)}', ${m.delta_ft[1] >= 0 ? "+" : ""}${m.delta_ft[1].toFixed(2)}')` : "";
            const orgStr = m.suggested_origin_px ? `<br>Suggested origin_px: [${m.suggested_origin_px.join(", ")}]` : "";
            metricSummary = `Δpx (${m.delta_px[0] >= 0 ? "+" : ""}${m.delta_px[0]}, ${m.delta_px[1] >= 0 ? "+" : ""}${m.delta_px[1]})${dftStr}`;
            adviceHtml = `<div class="sv-advice-box">${metricSummary}${orgStr}</div>`;
          } else if (tr.kind === "circle" && m.diameter_in !== undefined) {
            metricSummary = `Center (${m.center_ft[0].toFixed(2)}', ${m.center_ft[1].toFixed(2)}') · Dia ${m.diameter_in}" (${(m.radius_ft * 2).toFixed(2)}')`;
          } else if (m.length_ft !== undefined && (m.points_ft || []).length > 0) {
            const angStr = (m.segment_angles_deg || []).slice(0, 3).map((a) => `${a}°`).join(", ");
            metricSummary = `Len ${m.length_ft.toFixed(2)}' (${formatFtTick(m.length_ft)})` + (angStr ? ` · ∠ ${angStr}` : "") + dpxStr;
          } else {
            metricSummary += dpxStr;
          }
          const cmtVal = tr.comment !== undefined ? tr.comment : (tr.note || "");
          const curDid = tr.detail_id || (m && m.detail_id) || "";
          const detOpts = [`<option value="">(Unassigned)</option>`].concat(
            (tSheet.details || []).map((d) => `<option value="${d.detail_id}" ${d.detail_id === curDid ? "selected" : ""}>${d.detail_id}</option>`)
          ).join("");

          const resHtml = isAddressed
            ? `<div class="sv-resolution-box"><strong>Applied${tr.addressed_commit ? ` (${tr.addressed_commit})` : ""}:</strong> ${tr.resolution_note || "Updated in repository."}<div class="sv-confirm-row"><button type="button" class="sv-btn-sm sv-btn-confirm" data-confirm-trace="${tr.id}">&#10003; Confirm &amp; Remove</button><button type="button" class="sv-btn-sm sv-btn-reopen" data-reopen-trace="${tr.id}">&#8634; Reopen</button></div></div>`
            : `<div class="sv-confirm-row"><button type="button" class="sv-btn-sm sv-btn-confirm" data-confirm-trace="${tr.id}" title="Confirm resolved & remove redline">&#10003; Resolve &amp; Remove</button></div>`;

          card.innerHTML = `
            <div class="sv-card-hdr">
              <span style="display:inline-flex;gap:4px;align-items:center;">
                <span class="sv-tag ${tagCls}">${tr.kind.toUpperCase()}</span>
                ${statusTag}
              </span>
              <select class="sv-trace-detail-select" data-trace-det="${tr.id}" title="Assign advice to detail">${detOpts}</select>
              <span style="display:inline-flex;gap:4px;align-items:center;">
                <button type="button" class="sv-btn-sm" data-copy-advice="${tr.id}" title="Copy advice JSON snippet">Copy</button>
                <button type="button" class="sv-btn-sm" data-del-trace="${tr.id}" title="Delete redline">✕</button>
              </span>
            </div>
            ${resHtml}
            ${adviceHtml}
            <input type="text" class="sv-trace-input" data-trace-comment="${tr.id}" value="${cmtVal.replace(/"/g, "&quot;")}" placeholder="Review note on this ${tr.kind}..." />
            <div class="sv-card-meta">${adviceHtml ? `${tr.sheet_id}${tr.target_prim_id ? ` · ${tr.target_prim_id}` : ""}` : metricSummary}</div>
            <textarea class="sv-trace-note" placeholder="Extra detail note for vector / placement analysis...">${tr.note || ""}</textarea>
          `;

          const confirmBtn = card.querySelector("[data-confirm-trace]");
          if (confirmBtn) {
            confirmBtn.addEventListener("click", (ev) => {
              ev.stopPropagation();
              confirmAndRemoveTrace(tr.id);
            });
          }
          const reopenBtn = card.querySelector("[data-reopen-trace]");
          if (reopenBtn) {
            reopenBtn.addEventListener("click", (ev) => {
              ev.stopPropagation();
              reopenTrace(tr.id);
            });
          }

          card.addEventListener("click", (ev) => {
            if (["INPUT", "TEXTAREA", "BUTTON", "SELECT"].includes(ev.target.tagName)) return;
            state.selectedTraceId = tr.id;
            if (tr.sheet_id !== sheet.sheet_id) {
              selectSheet(tr.sheet_id, null, "full");
              state.activeTab = "traces";
            } else {
              renderUserTracesLayer();
              renderInspector(sheet);
            }
          });

          const detSel = card.querySelector("[data-trace-det]");
          detSel.addEventListener("change", (ev) => {
            tr.detail_id = ev.target.value || null;
            tr.metrics = computeTraceMetrics(tr, tSheet);
            renderUserTracesLayer();
            renderInspector(sheet);
            persistUserTraces();
          });

          const copyAdvBtn = card.querySelector("[data-copy-advice]");
          copyAdvBtn.addEventListener("click", (ev) => {
            ev.stopPropagation();
            const snippet = {
              sheet_id: tr.sheet_id,
              detail_id: tr.detail_id || (m && m.detail_id) || null,
              kind: tr.kind,
              target_prim_id: tr.target_prim_id || null,
              comment: tr.comment || "",
              note: tr.note || "",
              metrics: m,
            };
            navigator.clipboard?.writeText(JSON.stringify(snippet, null, 2));
            copyAdvBtn.textContent = "Copied!";
            setTimeout(() => { copyAdvBtn.textContent = "Copy"; }, 1000);
          });

          const cmtEl = card.querySelector("[data-trace-comment]");
          cmtEl.addEventListener("input", (ev) => {
            tr.comment = ev.target.value;
            renderUserTracesLayer();
          });
          cmtEl.addEventListener("change", (ev) => {
            tr.comment = ev.target.value;
            renderUserTracesLayer();
            persistUserTraces();
          });
          cmtEl.addEventListener("keydown", (ev) => {
            if (ev.key === "Enter") {
              ev.preventDefault();
              tr.comment = ev.target.value;
              renderUserTracesLayer();
              persistUserTraces();
              cmtEl.blur();
            }
          });
          card.querySelector(".sv-trace-note").addEventListener("change", (ev) => {
            tr.note = ev.target.value;
            renderUserTracesLayer();
            persistUserTraces();
          });
          card.querySelector("[data-del-trace]").addEventListener("click", (ev) => {
            ev.stopPropagation();
            state.userTraces = state.userTraces.filter((x) => x.id !== tr.id);
            if (state.selectedTraceId === tr.id) state.selectedTraceId = null;
            renderUserTracesLayer();
            renderInspector(sheet);
            persistUserTraces();
          });
          tBox.appendChild(card);
        });
      }
    }

    // 5. Review Tab
    const rBox = document.getElementById("tabReview");
    const rev = getSheetReview(sheet.sheet_id);
    rBox.innerHTML = `
      <div class="sv-card">
        <div class="sv-card-hdr"><span class="sv-card-id">${sheet.sheet_id} Review Notes</span></div>
        <div class="sv-card-meta" style="margin-bottom:6px;">Saved locally in browser storage; export JSON anytime.</div>
        <textarea id="reviewNotesBox" class="sv-textarea" placeholder="Add review notes for details, blurry dimensions, or 3D placement tweaks...">${rev.notes || ""}</textarea>
        <div style="display:flex;gap:6px;margin-top:8px;">
          <button type="button" id="downloadReviewsBtn" class="sv-btn">Download JSON</button>
          <button type="button" id="copyReviewsBtn" class="sv-btn">Copy JSON</button>
        </div>
      </div>
    `;
    document.getElementById("reviewNotesBox").addEventListener("input", (ev) => {
      setSheetReview(sheet.sheet_id, { notes: ev.target.value });
    });
    document.getElementById("downloadReviewsBtn").addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(state.reviews, null, 2)], { type: "application/json" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "scriptorium_reviews.json";
      a.click();
    });
    document.getElementById("copyReviewsBtn").addEventListener("click", () => {
      navigator.clipboard?.writeText(JSON.stringify(state.reviews, null, 2));
    });
  }

  function syncHeader(sheet) {
    if (!sheet) return;
    document.getElementById("jumpSheetInput").value = sheet.sheet_id;
    document.getElementById("headerStatusSelect").value = getSheetReview(sheet.sheet_id).status;

    const det = getActiveDetail(sheet);
    const open3d = document.getElementById("openIn3dBtn");
    if (det && det.has_3d_placement) {
      open3d.href = `scriptorium-3d.html?artifact=${encodeURIComponent(`${sheet.sheet_id}:${det.detail_id}`)}`;
      open3d.innerHTML = `&#9670; ${det.detail_id} in 3D Artifacts &#8599;`;
    } else {
      const firstPlaced = (sheet.details || []).find((d) => d.has_3d_placement);
      if (firstPlaced) {
        open3d.href = `scriptorium-3d.html?artifact=${encodeURIComponent(`${sheet.sheet_id}:${firstPlaced.detail_id}`)}`;
        open3d.innerHTML = `&#9670; ${firstPlaced.detail_id} in 3D Artifacts &#8599;`;
      } else {
        open3d.href = "scriptorium-3d.html";
        open3d.innerHTML = "&#9670; Open 3D Artifacts &#8599;";
      }
    }

    document.getElementById("modeFullSheetBtn").classList.toggle("active", state.viewMode === "full");
    document.getElementById("modeDetailZoomBtn").classList.toggle("active", state.viewMode === "detail");
  }

  function updateUrlQuery() {
    const url = new URL(window.location.href);
    url.searchParams.set("sheet", state.activeSheetId);
    if (state.activeDetailId) url.searchParams.set("detail", state.activeDetailId);
    else url.searchParams.delete("detail");
    window.history.replaceState({}, "", url.toString());
  }

  function renderAllPanels() {
    const sheet = getActiveSheet();
    syncHeader(sheet);
    renderLevelLayersMenu(sheet);
    renderSidebarTree();
    renderDetailList(sheet);
    renderInspector(sheet);
  }

  function selectSheet(sid, detailId = null, viewMode = "full") {
    state.activeSheetId = sid;
    state.activeDetailId = detailId;
    state.selectedPrimId = null;
    state.viewMode = detailId ? viewMode : "full";
    state.wfDraft = null;
    state.draftPointsPx = [];
    state.draftHoverPx = null;
    resetLevelOverlaysForSheet(sid);
    hideVectorDetailPopup();
    resetPanZoom();
    renderAllPanels();
    renderStage();
    updateUrlQuery();
  }

  function selectDetail(detailId, zoomIn = true) {
    state.activeDetailId = detailId;
    state.selectedPrimId = null;
    if (zoomIn) state.viewMode = "detail";
    state.wfDraft = null;
    state.draftPointsPx = [];
    state.draftHoverPx = null;
    hideVectorDetailPopup();
    resetPanZoom();
    renderAllPanels();
    renderStage();
    updateUrlQuery();
  }

  function stepSheet(delta) {
    const list = state.filteredSheets.length ? state.filteredSheets : state.bundle.sheets;
    const idx = list.findIndex((s) => s.sheet_id === state.activeSheetId);
    const nextIdx = Math.max(0, Math.min(list.length - 1, (idx === -1 ? 0 : idx) + delta));
    selectSheet(list[nextIdx].sheet_id, null, "full");
  }

  function setupInteractions() {
    const vp = document.getElementById("canvasViewport");
    let dragging = false;
    let dragMoved = false;
    let freehandActive = false;
    let twoPtDragActive = false;
    let twoPtDownClient = null;
    let suppressNextClick = false;
    let spaceHeld = false;
    let downX = 0;
    let downY = 0;
    let startX = 0;
    let startY = 0;

    function clientToSvgPt(clientX, clientY) {
      const svg = document.getElementById("stageSvg");
      const ctm = svg.getScreenCTM();
      if (ctm) {
        const pt = new DOMPoint(clientX, clientY).matrixTransform(ctm.inverse());
        return { x: pt.x, y: pt.y };
      }
      const vb = svg.viewBox.baseVal;
      const rect = svg.getBoundingClientRect();
      return {
        x: vb.x + ((clientX - rect.left) / Math.max(1, rect.width)) * vb.width,
        y: vb.y + ((clientY - rect.top) / Math.max(1, rect.height)) * vb.height,
      };
    }

    function clientToSheetPx(clientX, clientY) {
      const grp = document.getElementById("stageTransformGroup");
      const ctm = grp ? grp.getScreenCTM() : null;
      if (ctm) {
        const pt = new DOMPoint(clientX, clientY).matrixTransform(ctm.inverse());
        return [pt.x, pt.y];
      }
      const sp = clientToSvgPt(clientX, clientY);
      return [
        (sp.x - state.panZoom.tx) / state.panZoom.scale,
        (sp.y - state.panZoom.ty) / state.panZoom.scale,
      ];
    }

    vp.addEventListener("contextmenu", (ev) => {
      ev.preventDefault();
    });

    vp.addEventListener("click", (ev) => {
      if (suppressNextClick) {
        suppressNextClick = false;
        ev.stopPropagation();
        ev.preventDefault();
      }
    }, true);

    vp.addEventListener("pointerdown", (ev) => {
      closeAllPopovers();
      const panOverride = ev.button === 1 || ev.button === 2 || ev.shiftKey || spaceHeld;
      if (state.drawTool !== "pan" && !panOverride && ev.button === 0) {
        const sheet = getActiveSheet();
        if (!sheet) return;
        const ptPx = clientToSheetPx(ev.clientX, ev.clientY);
        if (state.drawTool === "freehand") {
          freehandActive = true;
          state.draftPointsPx = [ptPx];
          state.draftHoverPx = ptPx;
          renderUserDraftLayer();
        } else if (state.drawTool === "crop" || state.drawTool === "position") {
          if (state.draftPointsPx.length === 0) {
            state.draftPointsPx = [ptPx];
            state.draftHoverPx = ptPx;
            twoPtDragActive = true;
            twoPtDownClient = { x: ev.clientX, y: ev.clientY };
            renderUserDraftLayer();
          } else {
            addCommittedUserTrace(state.drawTool, [state.draftPointsPx[0], ptPx]);
          }
        } else if (state.drawTool === "circle" || state.drawTool === "callout") {
          if (state.draftPointsPx.length === 0) {
            state.draftPointsPx = [ptPx];
            state.draftHoverPx = ptPx;
            renderUserDraftLayer();
          } else {
            addCommittedUserTrace(state.drawTool, [state.draftPointsPx[0], ptPx]);
          }
        } else if (state.drawTool === "polyline" || state.drawTool === "polygon") {
          if (state.drawTool === "polygon" && state.draftPointsPx.length >= 3) {
            const p0 = state.draftPointsPx[0];
            const distScreenPx = Math.hypot(ptPx[0] - p0[0], ptPx[1] - p0[1]) * state.panZoom.scale;
            if (distScreenPx < 6) {
              addCommittedUserTrace("polygon", state.draftPointsPx);
              return;
            }
          }
          state.draftPointsPx.push(ptPx);
          state.draftHoverPx = ptPx;
          renderUserDraftLayer();
        }
        return;
      }

      if (ev.button !== 0 && ev.button !== 1 && ev.button !== 2) return;
      dragging = true;
      dragMoved = false;
      downX = ev.clientX;
      downY = ev.clientY;
      startX = ev.clientX;
      startY = ev.clientY;
    });

    vp.addEventListener("dblclick", (ev) => {
      if (state.drawTool === "polyline" || state.drawTool === "polygon") {
        if (state.draftPointsPx.length >= 2) {
          const n = state.draftPointsPx.length;
          const a = state.draftPointsPx[n - 2];
          const b = state.draftPointsPx[n - 1];
          if (Math.hypot(b[0] - a[0], b[1] - a[1]) < 4) {
            state.draftPointsPx.pop();
          }
        }
        if (state.drawTool === "polyline" && state.draftPointsPx.length >= 2) {
          ev.preventDefault();
          addCommittedUserTrace("polyline", state.draftPointsPx);
        } else if (state.drawTool === "polygon" && state.draftPointsPx.length >= 3) {
          ev.preventDefault();
          addCommittedUserTrace("polygon", state.draftPointsPx);
        }
      }
    });

    window.addEventListener("pointermove", (ev) => {
      if (dragging) {
        if (!dragMoved && Math.hypot(ev.clientX - downX, ev.clientY - downY) > 4) {
          dragMoved = true;
        }
        const p0 = clientToSvgPt(startX, startY);
        const p1 = clientToSvgPt(ev.clientX, ev.clientY);
        startX = ev.clientX;
        startY = ev.clientY;
        if (dragMoved) {
          state.panZoom.tx += p1.x - p0.x;
          state.panZoom.ty += p1.y - p0.y;
          updateTransformGroup();
        }
        return;
      }
      if (freehandActive) {
        const ptPx = clientToSheetPx(ev.clientX, ev.clientY);
        const prev = state.draftPointsPx[state.draftPointsPx.length - 1];
        if (!prev || Math.hypot(ptPx[0] - prev[0], ptPx[1] - prev[1]) >= 2.5) {
          state.draftPointsPx.push(ptPx);
          state.draftHoverPx = ptPx;
          renderUserDraftLayer();
        }
        return;
      }
      if (state.drawTool !== "pan") {
        const ptPx = clientToSheetPx(ev.clientX, ev.clientY);
        state.draftHoverPx = ptPx;
        if (state.draftPointsPx.length > 0) renderUserDraftLayer();

        const sheet = getActiveSheet();
        const det = resolveDetailForPx(sheet, ptPx, state.pendingAdviceContext ? state.pendingAdviceContext.detailId : null);
        const ptFt = det ? sheetPxToFt(ptPx, det) : null;
        let hudTxt = `px (${ptPx[0].toFixed(1)}, ${ptPx[1].toFixed(1)})`;
        if (ptFt) hudTxt += ` · ft (${ptFt[0].toFixed(2)}', ${ptFt[1].toFixed(2)}')`;
        if (state.draftPointsPx.length > 0) {
          const pPrev = state.draftPointsPx[state.draftPointsPx.length - 1];
          if (state.drawTool === "crop") {
            const bx0 = Math.round(Math.min(pPrev[0], ptPx[0]));
            const by0 = Math.round(Math.min(pPrev[1], ptPx[1]));
            const bx1 = Math.round(Math.max(pPrev[0], ptPx[0]));
            const by1 = Math.round(Math.max(pPrev[1], ptPx[1]));
            hudTxt = `Crop bbox_px [${bx0}, ${by0}, ${bx1}, ${by1}] (${bx1 - bx0}×${by1 - by0} px)`;
          } else if (state.drawTool === "position") {
            const dxPx = ptPx[0] - pPrev[0];
            const dyPx = ptPx[1] - pPrev[1];
            hudTxt = `Move Δpx (${dxPx >= 0 ? "+" : ""}${dxPx.toFixed(1)}, ${dyPx >= 0 ? "+" : ""}${dyPx.toFixed(1)})`;
            const prevFt = det ? sheetPxToFt(pPrev, det) : null;
            if (prevFt && ptFt) {
              const dFt = Math.hypot(ptFt[0] - prevFt[0], ptFt[1] - prevFt[1]);
              hudTxt += ` · ${formatFtTick(dFt)} (${dFt.toFixed(2)}')`;
            }
          } else if (det) {
            const prevFt = sheetPxToFt(pPrev, det);
            if (prevFt && ptFt) {
              const dFt = Math.hypot(ptFt[0] - prevFt[0], ptFt[1] - prevFt[1]);
              const ang = (Math.atan2(ptFt[1] - prevFt[1], ptFt[0] - prevFt[0]) * 180) / Math.PI;
              if (state.drawTool === "circle") {
                hudTxt += ` · Dia ${(dFt * 24).toFixed(1)}" (${(dFt * 2).toFixed(2)}')`;
              } else {
                hudTxt += ` · Seg ${formatFtTick(dFt)} (${dFt.toFixed(2)}') @ ${ang.toFixed(1)}°`;
              }
            }
          }
        }
        const hud = document.getElementById("stageHud");
        if (hud) hud.textContent = hudTxt;
      }
    });

    window.addEventListener("pointerup", (ev) => {
      if (dragging && dragMoved) {
        suppressNextClick = true;
        setTimeout(() => { suppressNextClick = false; }, 0);
      }
      dragging = false;
      dragMoved = false;
      if (twoPtDragActive) {
        twoPtDragActive = false;
        const dist = twoPtDownClient ? Math.hypot(ev.clientX - twoPtDownClient.x, ev.clientY - twoPtDownClient.y) : 0;
        twoPtDownClient = null;
        if (dist > 6 && state.draftPointsPx.length === 1) {
          const endPx = clientToSheetPx(ev.clientX, ev.clientY);
          addCommittedUserTrace(state.drawTool, [state.draftPointsPx[0], endPx]);
          return;
        }
      }
      if (freehandActive) {
        freehandActive = false;
        if (state.draftPointsPx.length >= 2) {
          addCommittedUserTrace("freehand", state.draftPointsPx);
        } else {
          state.draftPointsPx = [];
          state.draftHoverPx = null;
          renderUserDraftLayer();
        }
      }
    });

    document.getElementById("stageSvg").addEventListener("click", (ev) => {
      if (state.drawTool !== "pan") return;
      if (ev.target.closest(".sv-vec-shape, .sv-bbox-group, .sv-user-shape")) return;
      if (state.selectedPrimId) {
        state.selectedPrimId = null;
        renderAllPanels();
        renderStage();
      }
      hideVectorDetailPopup();
    });

    const wirePopover = (btnId, popId) => {
      const btn = document.getElementById(btnId);
      const pop = document.getElementById(popId);
      if (!btn || !pop) return;
      btn.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const willOpen = pop.hidden;
        closeAllPopovers();
        pop.hidden = !willOpen;
        btn.classList.toggle("is-open", willOpen);
        btn.setAttribute("aria-expanded", String(willOpen));
      });
    };
    wirePopover("levelLayersMenuBtn", "levelLayersMenuPop");
    wirePopover("displayMenuBtn", "displayMenuPop");
    wirePopover("filtersMenuBtn", "filtersMenuPop");
    document.addEventListener("click", (ev) => {
      if (!ev.target.closest(".sv-dropdown")) closeAllPopovers();
    });

    const clearLvBtn = document.getElementById("levelLayersClearBtn");
    if (clearLvBtn) {
      clearLvBtn.addEventListener("click", () => {
        state.levelOverlays.clear();
        renderLevelLayersMenu(getActiveSheet());
        renderStage();
      });
    }

    const redlineMenuChk = document.getElementById("toggleRedlinesMenu");
    if (redlineMenuChk) {
      redlineMenuChk.checked = state.showUserTraces;
      redlineMenuChk.addEventListener("change", (ev) => {
        state.showUserTraces = ev.target.checked;
        renderTraceToolBar();
        renderUserTracesLayer();
      });
    }

    const bindBatch = (id, fn) => {
      const el = document.getElementById(id);
      if (el) el.addEventListener("click", fn);
    };
    bindBatch("matsAllBtn", () => {
      state.visibleMaterials = new Set([...Object.keys(state.bundle.material_styles || {}), "datum"]);
      renderMaterialBar();
      renderStage();
    });
    bindBatch("matsNoneBtn", () => {
      state.visibleMaterials.clear();
      renderMaterialBar();
      renderStage();
    });
    bindBatch("kindsAllBtn", () => {
      state.visibleKindGroups = new Set(KIND_GROUPS.map((g) => g.id));
      renderKindBar();
      renderStage();
    });
    bindBatch("kindsNoneBtn", () => {
      state.visibleKindGroups.clear();
      renderKindBar();
      renderStage();
    });

    vp.addEventListener("wheel", (ev) => {
      ev.preventDefault();
      const { x: mx, y: my } = clientToSvgPt(ev.clientX, ev.clientY);
      const factor = ev.deltaY < 0 ? 1.18 : 1 / 1.18;
      const nextScale = Math.max(0.5, Math.min(18, state.panZoom.scale * factor));
      const ratio = nextScale / state.panZoom.scale;
      state.panZoom.tx = mx - (mx - state.panZoom.tx) * ratio;
      state.panZoom.ty = my - (my - state.panZoom.ty) * ratio;
      state.panZoom.scale = nextScale;
      updateTransformGroup();
    }, { passive: false });

    document.getElementById("prevSheetBtn").addEventListener("click", () => stepSheet(-1));
    document.getElementById("nextSheetBtn").addEventListener("click", () => stepSheet(1));
    document.getElementById("jumpSheetInput").addEventListener("keydown", (ev) => {
      if (ev.key !== "Enter") return;
      const val = ev.target.value.trim().toLowerCase();
      const hit = state.bundle.sheets.find((s) => s.sheet_id.toLowerCase() === val || s.sheet_id.toLowerCase().includes(val));
      if (hit) selectSheet(hit.sheet_id, null, "full");
    });

    document.getElementById("headerStatusSelect").addEventListener("change", (ev) => {
      const nextStatus = ev.target.value;
      setSheetReview(state.activeSheetId, { status: nextStatus });
      if (nextStatus === "verified") {
        confirmAddressedForSheet(state.activeSheetId);
      }
      renderSidebarTree();
    });

    document.getElementById("sheetSearchInput").addEventListener("input", (ev) => {
      state.searchQuery = ev.target.value;
      applyFilterList();
      renderSidebarTree();
    });

    document.getElementById("filterPills").addEventListener("click", (ev) => {
      const btn = ev.target.closest(".sv-pill[data-filter]");
      if (!btn) return;
      state.filterMode = btn.dataset.filter;
      document.querySelectorAll("#filterPills .sv-pill").forEach((el) => el.classList.toggle("active", el === btn));
      applyFilterList();
      renderSidebarTree();
    });

    document.getElementById("modeFullSheetBtn").addEventListener("click", () => {
      state.viewMode = "full";
      resetPanZoom();
      renderAllPanels();
      renderStage();
    });

    document.getElementById("modeDetailZoomBtn").addEventListener("click", () => {
      const sheet = getActiveSheet();
      if (!sheet) return;
      if (!state.activeDetailId && (sheet.details || []).length) state.activeDetailId = sheet.details[0].detail_id;
      state.viewMode = "detail";
      resetPanZoom();
      renderAllPanels();
      renderStage();
    });

    document.getElementById("fitViewBtn").addEventListener("click", () => {
      resetPanZoom();
    });

    const pvBtn = document.getElementById("pureVectorBtn");
    if (pvBtn) pvBtn.addEventListener("click", () => togglePureVector());

    document.getElementById("scanOpacitySlider").addEventListener("input", (ev) => {
      setScanOpacity(Number(ev.target.value) / 100);
      renderStage();
    });

    document.getElementById("vecOpacitySlider").addEventListener("input", (ev) => {
      state.vecOpacity = Number(ev.target.value) / 100;
      document.getElementById("vecOpacityVal").textContent = `${ev.target.value}%`;
      renderStage();
    });

    [
      ["toggleBoxes", "showBoxes"],
      ["toggleFills", "showFills"],
      ["toggleGrid", "showGrid"],
      ["toggleOrigin", "showOrigin"],
    ].forEach(([id, prop]) => {
      document.getElementById(id).addEventListener("change", (ev) => {
        state[prop] = ev.target.checked;
        renderStage();
      });
    });

    document.getElementById("inspectorTabs").addEventListener("click", (ev) => {
      const btn = ev.target.closest(".sv-tab[data-tab]");
      if (!btn) return;
      state.activeTab = btn.dataset.tab;
      renderInspector(getActiveSheet());
    });

    window.addEventListener("keydown", (ev) => {
      if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
      if (ev.code === "Space") {
        ev.preventDefault();
        spaceHeld = true;
        vp.classList.remove("is-drawing");
        return;
      }
      if (ev.key === "1") setDrawTool("pan");
      else if (ev.key === "2") setDrawTool("crop");
      else if (ev.key === "3") setDrawTool("position");
      else if (ev.key === "4") setDrawTool("callout");
      else if (ev.key === "5") setDrawTool("polyline");
      else if (ev.key === "6") setDrawTool("polygon");
      else if (ev.key === "7") setDrawTool("circle");
      else if (ev.key === "8") setDrawTool("freehand");
      else if (ev.key === "Enter" && state.drawTool !== "pan") {
        if (state.drawTool === "polyline" && state.draftPointsPx.length >= 2) {
          addCommittedUserTrace("polyline", state.draftPointsPx);
        } else if (state.drawTool === "polygon" && state.draftPointsPx.length >= 3) {
          addCommittedUserTrace("polygon", state.draftPointsPx);
        }
      } else if (ev.key === "Backspace" && state.drawTool !== "pan" && state.draftPointsPx.length > 0) {
        ev.preventDefault();
        state.draftPointsPx.pop();
        renderUserDraftLayer();
      } else if (ev.key === "[" || ev.key === "ArrowLeft" || ev.key === "h") stepSheet(-1);
      else if (ev.key === "]" || ev.key === "ArrowRight" || ev.key === "l") stepSheet(1);
      else if (ev.key === "Escape") {
        const anyOpenPop = Array.from(document.querySelectorAll(".sv-popover")).some((p) => !p.hidden);
        if (anyOpenPop) {
          closeAllPopovers();
          return;
        }
        const vecPop = document.getElementById("vectorDetailPopup");
        if (vecPop && !vecPop.hidden) {
          hideVectorDetailPopup();
          return;
        }
        if (state.drawTool !== "pan") {
          if (state.draftPointsPx.length > 0) {
            state.draftPointsPx = [];
            state.draftHoverPx = null;
            renderUserDraftLayer();
          } else {
            setDrawTool("pan");
          }
          return;
        }
        state.viewMode = "full";
        resetPanZoom();
        renderAllPanels();
        renderStage();
      } else if (ev.key === "f") {
        resetPanZoom();
      } else if (ev.key === "v" || ev.key === "V") {
        togglePureVector();
      }
    });

    window.addEventListener("keyup", (ev) => {
      if (ev.code === "Space") {
        spaceHeld = false;
        vp.classList.toggle("is-drawing", state.drawTool !== "pan");
      }
    });
  }

  async function boot() {
    const resp = await fetch("_static/scriptorium/scriptorium_bundle.json", { cache: "no-store" });
    state.bundle = await resp.json();
    state.visibleMaterials = new Set([...Object.keys(state.bundle.material_styles || {}), "datum"]);

    const params = new URLSearchParams(window.location.search);
    const reqSheet = params.get("sheet");
    const reqDetail = params.get("detail");
    if (reqSheet && state.bundle.sheets.some((s) => s.sheet_id === reqSheet)) {
      state.activeSheetId = reqSheet;
    }
    const sheet = getActiveSheet();
    resetLevelOverlaysForSheet(state.activeSheetId);
    if (reqDetail && sheet && (sheet.details || []).some((d) => d.detail_id === reqDetail)) {
      state.activeDetailId = reqDetail;
      state.viewMode = "detail";
    }

    applyFilterList();
    renderMaterialBar();
    renderKindBar();
    renderTraceToolBar();
    setupInteractions();
    renderAllPanels();
    renderStage();
    syncTracesFromRepo();
    syncReviewsFromRepo();
  }

  boot().catch((err) => {
    document.getElementById("sidebarSummary").textContent = `Load error: ${err}`;
  });
})();
