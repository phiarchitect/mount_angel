/* ==========================================================================
   Mount Angel Abbey Library — Scriptorium 3D Artifact Space (Pure Vector & Scan)
   Interactive WebGL2 workbench for spatial artifacts without the legacy 3D model.
   ========================================================================== */

(() => {
  "use strict";

  const CATEGORY_META = [
    { id: "plans", label: "Floor & Site Plans" },
    { id: "rcps", label: "Reflected Ceiling Plans" },
    { id: "structural_plans", label: "Structural Framing Plans" },
    { id: "stacks", label: "Stack & Furniture Plans" },
    { id: "elevations", label: "Exterior Elevations" },
    { id: "sections", label: "Building & Wall Sections" },
    { id: "h_columns", label: "H-Columns & Jambs" },
    { id: "details", label: "Roof, Window & Interior Details" },
  ];

  const MATERIAL_FILTERS = [
    { id: "concrete_board_formed", label: "Concrete", color: "#2563eb" },
    { id: "brick_fired_clay", label: "Brick", color: "#b45309" },
    { id: "steel_a36", label: "Steel", color: "#dc2626" },
    { id: "glass_architectural", label: "Glass", color: "#0891b2" },
    { id: "timber_douglas_fir", label: "Casework/Timber", color: "#d97706" },
    { id: "clt_plywood_laminated", label: "Plaster/Plywood", color: "#ca8a04" },
    { id: "stone_oregon_basalt", label: "Basalt", color: "#475569" },
    { id: "_datum", label: "Rays & Datums", color: "#16a34a" },
  ];

  const canvas = document.getElementById("s3dCanvas");
  const canvasWrap = document.getElementById("s3dCanvasWrap");
  const labelsOverlay = document.getElementById("s3dLabelsOverlay");
  const hoverTip = document.getElementById("s3dHoverTip");
  const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, preserveDrawingBuffer: true });
  if (!gl) {
    document.getElementById("hudTitle").textContent = "WebGL2 Unavailable";
    document.getElementById("hudSub").textContent = "Enable hardware WebGL2 to inspect 3D spatial artifacts.";
    return;
  }

  // ---------- State ----------
  let artifacts = [];
  let scaffold = null;
  let userRedlines = [];
  const visibleKeys = new Set();
  const hiddenMaterials = new Set();
  const collapsedCats = new Set();
  const texCache = new Map();

  const state = {
    preset: "all",
    display: "both", // "both" | "vectors" | "scans"
    scanAlpha: 0.36,
    zSpread: 1.0,
    search: "",
    activeKey: null,
    hoveredKey: null,
    soloSavedKeys: null,
    cutMode: "off", // "off" | "half" | "slice"
    cutPlanePreset: "artifact", // "artifact" | "bay1" | "bay2" | "bay3" | "bay4"
    cutFlip: false,
    cutOffsetM: 0.0,
    sliceHalfM: 2.0,
    measureMode: false,
    measurePts: [],
    showWps: true,
    showRays: true,
    showGrids: true,
    showLabels: true,
    showRedlines: true,
  };

  const DEFAULT_CAM = {
    target: [-6.0, 5.5, -1.5],
    yaw: 0.88,
    pitch: 0.42,
    dist: 66.0,
    ortho: false,
  };

  const cam = {
    target: [...DEFAULT_CAM.target],
    yaw: DEFAULT_CAM.yaw,
    pitch: DEFAULT_CAM.pitch,
    dist: DEFAULT_CAM.dist,
    ortho: DEFAULT_CAM.ortho,
    fovDeg: 40.0,
    anim: null,
  };

  // ---------- WebGL2 Shaders ----------
  const VS_TEX = `#version 300 es
    layout(location=0) in vec3 aPos;
    layout(location=1) in vec2 aUv;
    uniform mat4 uMVP;
    out vec2 vUv;
    out vec3 vWorld;
    void main() {
      vUv = aUv;
      vWorld = aPos;
      gl_Position = uMVP * vec4(aPos, 1.0);
    }
  `;
  const FS_TEX = `#version 300 es
    precision highp float;
    in vec2 vUv;
    in vec3 vWorld;
    uniform sampler2D uTex;
    uniform float uAlpha;
    uniform int uClipMode;
    uniform vec4 uClipPlane;
    uniform float uSliceHalf;
    out vec4 outCol;
    void main() {
      if (uClipMode == 1) {
        float sd = dot(vWorld, uClipPlane.xyz) + uClipPlane.w;
        if (sd < -0.03) discard;
      } else if (uClipMode == 2) {
        float sd = dot(vWorld, uClipPlane.xyz) + uClipPlane.w;
        if (abs(sd) > uSliceHalf) discard;
      }
      vec4 texel = texture(uTex, vUv);
      outCol = vec4(texel.rgb, texel.a * uAlpha);
    }
  `;

  const VS_COL = `#version 300 es
    layout(location=0) in vec3 aPos;
    layout(location=1) in vec4 aCol;
    uniform mat4 uMVP;
    out vec4 vCol;
    out vec3 vWorld;
    void main() {
      vCol = aCol;
      vWorld = aPos;
      gl_Position = uMVP * vec4(aPos, 1.0);
    }
  `;
  const FS_COL = `#version 300 es
    precision highp float;
    in vec4 vCol;
    in vec3 vWorld;
    uniform int uClipMode;
    uniform vec4 uClipPlane;
    uniform float uSliceHalf;
    out vec4 outCol;
    void main() {
      if (uClipMode == 1) {
        float sd = dot(vWorld, uClipPlane.xyz) + uClipPlane.w;
        if (sd < -0.03) discard;
      } else if (uClipMode == 2) {
        float sd = dot(vWorld, uClipPlane.xyz) + uClipPlane.w;
        if (abs(sd) > uSliceHalf) discard;
      }
      outCol = vCol;
    }
  `;

  function compileShader(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(sh) || "Shader compile failed");
    }
    return sh;
  }

  function createProg(vsSrc, fsSrc) {
    const prog = gl.createProgram();
    gl.attachShader(prog, compileShader(gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(prog, compileShader(gl.FRAGMENT_SHADER, fsSrc));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      throw new Error(gl.getProgramInfoLog(prog) || "Program link failed");
    }
    return prog;
  }

  const progTex = createProg(VS_TEX, FS_TEX);
  const progCol = createProg(VS_COL, FS_COL);

  // Quad VAO (pos3 + uv2 = 20 bytes stride)
  const quadVao = gl.createVertexArray();
  const quadBuf = gl.createBuffer();
  gl.bindVertexArray(quadVao);
  gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(6 * 5), gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 20, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 2, gl.FLOAT, false, 20, 12);
  gl.bindVertexArray(null);

  function makeColVao() {
    const vao = gl.createVertexArray();
    const buf = gl.createBuffer();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(7 * 16), gl.DYNAMIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 28, 12);
    gl.bindVertexArray(null);
    return { vao, buf, count: 0 };
  }

  // Separate buffers for active artifact vs remaining artifacts so active never self-clips
  const otherTriMesh = makeColVao();
  const otherLineMesh = makeColVao();
  const activeTriMesh = makeColVao();
  const activeLineMesh = makeColVao();
  const scaffoldMesh = makeColVao();
  const hoverLineMesh = makeColVao();
  const measureMesh = makeColVao();

  const BAY_CUT_PRESETS = {
    bay1: { deg: 150.78, ptM: [-15.2, 7.6, 0.0], label: "Bay 1 Cantilever (150.8°)" },
    bay2: { deg: 118.0, ptM: [-8.5, 15.8, 0.0], label: "Bay 2 Cantilever (118.0°)" },
    bay3: { deg: 81.33, ptM: [3.0, 18.9, 0.0], label: "Bay 3 Cantilever (81.3°)" },
    bay4: { deg: 61.5, ptM: [15.8, 18.3, 0.0], label: "Bay 4 Cantilever (61.5°)" },
  };

  // ---------- Matrix & Geometry Helpers ----------
  function vecSub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
  function vecAdd(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }
  function vecDot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  function vecCross(a, b) {
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  }
  function vecNorm(a) {
    const l = Math.hypot(a[0], a[1], a[2]) || 1e-8;
    return [a[0] / l, a[1] / l, a[2] / l];
  }

  function matMul(a, b) {
    const out = new Float32Array(16);
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) {
        out[c * 4 + r] =
          a[0 * 4 + r] * b[c * 4 + 0] +
          a[1 * 4 + r] * b[c * 4 + 1] +
          a[2 * 4 + r] * b[c * 4 + 2] +
          a[3 * 4 + r] * b[c * 4 + 3];
      }
    }
    return out;
  }

  function invertMat4(m) {
    const inv = new Float32Array(16);
    inv[0] = m[5]*m[10]*m[15] - m[5]*m[11]*m[14] - m[9]*m[6]*m[15] + m[9]*m[7]*m[14] + m[13]*m[6]*m[11] - m[13]*m[7]*m[10];
    inv[4] = -m[4]*m[10]*m[15] + m[4]*m[11]*m[14] + m[8]*m[6]*m[15] - m[8]*m[7]*m[14] - m[12]*m[6]*m[11] + m[12]*m[7]*m[10];
    inv[8] = m[4]*m[9]*m[15] - m[4]*m[11]*m[13] - m[8]*m[5]*m[15] + m[8]*m[7]*m[13] + m[12]*m[5]*m[11] - m[12]*m[7]*m[9];
    inv[12] = -m[4]*m[9]*m[14] + m[4]*m[10]*m[13] + m[8]*m[5]*m[14] - m[8]*m[6]*m[13] - m[12]*m[5]*m[10] + m[12]*m[6]*m[9];
    inv[1] = -m[1]*m[10]*m[15] + m[1]*m[11]*m[14] + m[9]*m[2]*m[15] - m[9]*m[3]*m[14] - m[13]*m[2]*m[11] + m[13]*m[3]*m[10];
    inv[5] = m[0]*m[10]*m[15] - m[0]*m[11]*m[14] - m[8]*m[2]*m[15] + m[8]*m[3]*m[14] + m[12]*m[2]*m[11] - m[12]*m[3]*m[10];
    inv[9] = -m[0]*m[9]*m[15] + m[0]*m[11]*m[13] + m[8]*m[1]*m[15] - m[8]*m[3]*m[13] - m[12]*m[1]*m[11] + m[12]*m[3]*m[9];
    inv[13] = m[0]*m[9]*m[14] - m[0]*m[10]*m[13] - m[8]*m[1]*m[14] + m[8]*m[2]*m[13] + m[12]*m[1]*m[10] - m[12]*m[2]*m[9];
    inv[2] = m[1]*m[6]*m[15] - m[1]*m[7]*m[14] - m[5]*m[2]*m[15] + m[5]*m[3]*m[14] + m[13]*m[2]*m[7] - m[13]*m[3]*m[6];
    inv[6] = -m[0]*m[6]*m[15] + m[0]*m[7]*m[14] + m[4]*m[2]*m[15] - m[4]*m[3]*m[14] - m[12]*m[2]*m[7] + m[12]*m[3]*m[6];
    inv[10] = m[0]*m[5]*m[15] - m[0]*m[7]*m[13] - m[4]*m[1]*m[15] + m[4]*m[3]*m[13] + m[12]*m[1]*m[7] - m[12]*m[3]*m[5];
    inv[14] = -m[0]*m[5]*m[14] + m[0]*m[6]*m[13] + m[4]*m[1]*m[14] - m[4]*m[2]*m[13] - m[12]*m[1]*m[6] + m[12]*m[2]*m[5];
    inv[3] = -m[1]*m[6]*m[11] + m[1]*m[7]*m[10] + m[5]*m[2]*m[11] - m[5]*m[3]*m[10] - m[9]*m[2]*m[7] + m[9]*m[3]*m[6];
    inv[7] = m[0]*m[6]*m[11] - m[0]*m[7]*m[10] - m[4]*m[2]*m[11] + m[4]*m[3]*m[10] + m[8]*m[2]*m[7] - m[8]*m[3]*m[6];
    inv[11] = -m[0]*m[5]*m[11] + m[0]*m[7]*m[9] + m[4]*m[1]*m[11] - m[4]*m[3]*m[9] - m[8]*m[1]*m[7] + m[8]*m[3]*m[5];
    inv[15] = m[0]*m[5]*m[10] - m[0]*m[6]*m[9] - m[4]*m[1]*m[10] + m[4]*m[2]*m[9] + m[8]*m[1]*m[6] - m[8]*m[2]*m[5];
    let det = m[0]*inv[0] + m[1]*inv[4] + m[2]*inv[8] + m[3]*inv[12];
    if (Math.abs(det) < 1e-12) return null;
    det = 1.0 / det;
    for (let i = 0; i < 16; i++) inv[i] *= det;
    return inv;
  }

  function transformVec4(m, v) {
    return [
      m[0]*v[0] + m[4]*v[1] + m[8]*v[2] + m[12]*v[3],
      m[1]*v[0] + m[5]*v[1] + m[9]*v[2] + m[13]*v[3],
      m[2]*v[0] + m[6]*v[1] + m[10]*v[2] + m[14]*v[3],
      m[3]*v[0] + m[7]*v[1] + m[11]*v[2] + m[15]*v[3],
    ];
  }

  function getCameraVectors() {
    const cp = Math.cos(cam.pitch);
    const sp = Math.sin(cam.pitch);
    const cy = Math.cos(cam.yaw);
    const sy = Math.sin(cam.yaw);
    const eye = [
      cam.target[0] + cam.dist * cp * cy,
      cam.target[1] + cam.dist * cp * sy,
      cam.target[2] + cam.dist * sp,
    ];
    const fwd = vecNorm(vecSub(cam.target, eye));
    const worldUp = Math.abs(fwd[2]) > 0.992 ? [0, 1, 0] : [0, 0, 1];
    const right = vecNorm(vecCross(fwd, worldUp));
    const up = vecNorm(vecCross(right, fwd));
    return { eye, fwd, right, up };
  }

  function buildMVP() {
    const w = Math.max(1, canvas.width);
    const h = Math.max(1, canvas.height);
    const aspect = w / h;
    const { eye, fwd, right, up } = getCameraVectors();

    // View matrix (column-major)
    const V = new Float32Array([
      right[0], up[0], -fwd[0], 0,
      right[1], up[1], -fwd[1], 0,
      right[2], up[2], -fwd[2], 0,
      -vecDot(right, eye), -vecDot(up, eye), vecDot(fwd, eye), 1,
    ]);

    let P;
    if (cam.ortho) {
      const halfH = Math.max(0.4, cam.dist * Math.tan((cam.fovDeg * Math.PI) / 360.0));
      const halfW = halfH * aspect;
      const n = -220.0;
      const f = 220.0;
      P = new Float32Array([
        1 / halfW, 0, 0, 0,
        0, 1 / halfH, 0, 0,
        0, 0, -2 / (f - n), 0,
        0, 0, -(f + n) / (f - n), 1,
      ]);
    } else {
      const f = 1.0 / Math.tan((cam.fovDeg * Math.PI) / 360.0);
      const near = 0.2;
      const far = 450.0;
      P = new Float32Array([
        f / aspect, 0, 0, 0,
        0, f, 0, 0,
        0, 0, (far + near) / (near - far), -1,
        0, 0, (2 * far * near) / (near - far), 0,
      ]);
    }
    return matMul(P, V);
  }

  function parseHex01(hex) {
    const s = String(hex || "#e11d48").replace("#", "");
    if (s.length !== 6) return [0.88, 0.11, 0.28];
    return [
      parseInt(s.slice(0, 2), 16) / 255,
      parseInt(s.slice(2, 4), 16) / 255,
      parseInt(s.slice(4, 6), 16) / 255,
    ];
  }

  function triangulatePlanar3D(pts, uAxis, vAxis) {
    const n = pts.length;
    if (n < 3) return [];
    const p0 = pts[0];
    const poly = pts.map(p => {
      const dx = p[0] - p0[0], dy = p[1] - p0[1], dz = p[2] - p0[2];
      return {
        x: dx * uAxis[0] + dy * uAxis[1] + dz * uAxis[2],
        y: dx * vAxis[0] + dy * vAxis[1] + dz * vAxis[2],
      };
    });
    let area = 0;
    for (let i = 0; i < n; i++) {
      const a = poly[i], b = poly[(i + 1) % n];
      area += a.x * b.y - b.x * a.y;
    }
    const idx = Array.from({ length: n }, (_, i) => i);
    if (area < 0) idx.reverse();
    const cross = (a, b, c) => (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
    const inTri = (p, a, b, c) =>
      cross(a, b, p) >= -1e-7 && cross(b, c, p) >= -1e-7 && cross(c, a, p) >= -1e-7;
    const tris = [];
    const rem = idx.slice();
    let guard = 0;
    while (rem.length > 3 && guard++ < n * n + 8) {
      let clipped = false;
      for (let i = 0; i < rem.length; i++) {
        const i0 = rem[(i + rem.length - 1) % rem.length];
        const i1 = rem[i];
        const i2 = rem[(i + 1) % rem.length];
        const a = poly[i0], b = poly[i1], c = poly[i2];
        if (cross(a, b, c) <= 1e-8) continue;
        let hit = false;
        for (let j = 0; j < rem.length; j++) {
          const ij = rem[j];
          if (ij === i0 || ij === i1 || ij === i2) continue;
          if (inTri(poly[ij], a, b, c)) { hit = true; break; }
        }
        if (!hit) {
          tris.push([i0, i1, i2]);
          rem.splice(i, 1);
          clipped = true;
          break;
        }
      }
      if (!clipped) break;
    }
    if (rem.length === 3) tris.push([rem[0], rem[1], rem[2]]);
    else if (tris.length === 0) {
      for (let i = 1; i + 1 < n; i++) tris.push([0, i, i + 1]);
    }
    return tris;
  }

  function applyZSpread(pt, artifact) {
    if (Math.abs(state.zSpread - 1.0) < 1e-4) return pt;
    const nrm = artifact && artifact.normal ? artifact.normal : [0, 0, 1];
    if (Math.abs(nrm[2]) > 0.85) {
      const dz = artifact.center_m[2] * (state.zSpread - 1.0);
      return [pt[0], pt[1], pt[2] + dz];
    }
    return [pt[0], pt[1], pt[2] * state.zSpread];
  }

  function getActiveArtifact() {
    return artifacts.find(a => a.key === state.activeKey) || null;
  }

  function getClipUniforms() {
    if (state.cutMode === "off") {
      return { mode: 0, plane: [0, 0, 1, 0], half: state.sliceHalfM };
    }
    const sgn = state.cutFlip ? -1.0 : 1.0;
    const baySpec = BAY_CUT_PRESETS[state.cutPlanePreset];
    let baseN;
    let ctr;
    if (baySpec) {
      const rad = (baySpec.deg * Math.PI) / 180.0;
      baseN = [-Math.sin(rad), Math.cos(rad), 0.0];
      ctr = baySpec.ptM;
    } else {
      const active = getActiveArtifact();
      if (!active) return { mode: 0, plane: [0, 0, 1, 0], half: state.sliceHalfM };
      baseN = active.normal || [0, 0, 1];
      ctr = applyZSpread(active.center_m, active);
    }
    const n = [baseN[0] * sgn, baseN[1] * sgn, baseN[2] * sgn];
    const px = ctr[0] + n[0] * state.cutOffsetM;
    const py = ctr[1] + n[1] * state.cutOffsetM;
    const pz = ctr[2] + n[2] * state.cutOffsetM;
    const d = -(n[0] * px + n[1] * py + n[2] * pz);
    return {
      mode: state.cutMode === "half" ? 1 : 2,
      plane: [n[0], n[1], n[2], d],
      half: state.sliceHalfM,
    };
  }

  function artifactBoxM(art, padM = 0.0) {
    const cs = (art.quad_corners_m || []).map(pt => applyZSpread(pt, art));
    if (!cs.length) return null;
    let minX = Infinity, minY = Infinity, minZ = Infinity;
    let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
    for (const c of cs) {
      if (c[0] < minX) minX = c[0];
      if (c[1] < minY) minY = c[1];
      if (c[2] < minZ) minZ = c[2];
      if (c[0] > maxX) maxX = c[0];
      if (c[1] > maxY) maxY = c[1];
      if (c[2] > maxZ) maxZ = c[2];
    }
    return [minX - padM, minY - padM, minZ - padM, maxX + padM, maxY + padM, maxZ + padM];
  }

  function boxesOverlap(a, b) {
    return a[0] <= b[3] && a[3] >= b[0] && a[1] <= b[4] && a[4] >= b[1] && a[2] <= b[5] && a[5] >= b[2];
  }

  function rebuildMeasureGeometry() {
    const arr = [];
    const pts = state.measurePts;
    const tick = 0.28;
    for (const p of pts) {
      arr.push(
        p[0] - tick, p[1], p[2], 0.98, 0.75, 0.14, 1.0, p[0] + tick, p[1], p[2], 0.98, 0.75, 0.14, 1.0,
        p[0], p[1] - tick, p[2], 0.98, 0.75, 0.14, 1.0, p[0], p[1] + tick, p[2], 0.98, 0.75, 0.14, 1.0,
        p[0], p[1], p[2] - tick, 0.98, 0.75, 0.14, 1.0, p[0], p[1], p[2] + tick, 0.98, 0.75, 0.14, 1.0
      );
    }
    if (pts.length === 2) {
      const a = pts[0], b = pts[1];
      arr.push(a[0], a[1], a[2], 0.98, 0.75, 0.14, 1.0, b[0], b[1], b[2], 0.98, 0.75, 0.14, 1.0);
    }
    uploadMesh(measureMesh, arr);
  }

  function formatFtIn3d(meters) {
    const neg = meters < 0;
    const totalIn = Math.round(Math.abs(meters) * 39.3700787);
    const ft = Math.floor(totalIn / 12);
    const inch = totalIn % 12;
    return `${neg ? "-" : ""}${ft}'-${inch}"`;
  }

  function getVisibleArtifacts() {
    return artifacts.filter(a => visibleKeys.has(a.key));
  }

  function ensureCropTex(artifact) {
    if (!artifact || !artifact.crop_url) return null;
    const hit = texCache.get(artifact.key);
    if (hit) return hit;
    const tex = gl.createTexture();
    const rec = { tex, loaded: false };
    texCache.set(artifact.key, rec);
    const img = new Image();
    img.onload = () => {
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.bindTexture(gl.TEXTURE_2D, null);
      rec.loaded = true;
      requestRender();
    };
    img.src = artifact.crop_url;
    return rec;
  }

  function uploadMesh(mesh, arr) {
    mesh.count = arr.length / 7;
    gl.bindBuffer(gl.ARRAY_BUFFER, mesh.buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arr), gl.DYNAMIC_DRAW);
  }

  function pushPrimGeometry(p, triArr, lineArr, isActive) {
    const nrm = p.normal || [0, 0, 1];
    const uAxis = p.u_axis || [1, 0, 0];
    const vAxis = p.v_axis || [0, 1, 0];
    const offT = isActive ? 0.014 : 0.008;
    const offL = isActive ? 0.022 : 0.014;
    const fillAlpha = isActive ? 0.36 : 0.24;
    const lineAlpha = isActive ? 0.98 : 0.86;

    // Bounding frame around every visible artifact
    if (p.quad_corners_m && p.quad_corners_m.length === 4) {
      const fc = p.quad_corners_m.map(c => applyZSpread(c, p));
      const [br, bg, bb, ba] = isActive ? [0.98, 0.75, 0.14, 0.95] : [0.38, 0.52, 0.74, 0.36];
      for (let i = 0; i < 4; i++) {
        const a = fc[i], b = fc[(i + 1) % 4];
        lineArr.push(a[0], a[1], a[2], br, bg, bb, ba, b[0], b[1], b[2], br, bg, bb, ba);
      }
    }

    if (state.display === "scans") return;

    for (const prim of p.primitives || []) {
      const matKey = prim.fabrica_material_id || "_datum";
      if (hiddenMaterials.has(matKey)) continue;
      const ptsRaw = prim.points_m || [];
      if (ptsRaw.length < 2) continue;
      const pts = ptsRaw.map(pt => applyZSpread(pt, p));
      const [sr, sg, sb] = parseHex01(prim.stroke);
      const [fr, fg, fb] = parseHex01(prim.fill);

      if (prim.closed && pts.length >= 3 && prim.kind !== "datum_line" && prim.kind !== "break_line") {
        const tris = triangulatePlanar3D(pts, uAxis, vAxis);
        for (const [i0, i1, i2] of tris) {
          for (const q of [pts[i0], pts[i1], pts[i2]]) {
            triArr.push(
              q[0] + nrm[0] * offT, q[1] + nrm[1] * offT, q[2] + nrm[2] * offT,
              fr, fg, fb, fillAlpha
            );
          }
        }
      }

      let renderPts = pts;
      if (prim.kind === "break_line" && pts.length === 2) {
        const a = pts[0], b = pts[1];
        const dVec = vecSub(b, a);
        const segLen = Math.hypot(dVec[0], dVec[1], dVec[2]);
        if (segLen >= 0.4) {
          const dir = [dVec[0] / segLen, dVec[1] / segLen, dVec[2] / segLen];
          const perp = vecNorm(vecCross(nrm, dir));
          const mid = [0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]), 0.5 * (a[2] + b[2])];
          const jog = Math.min(0.28, segLen * 0.08);
          const amp = jog * 0.85;
          renderPts = [
            a,
            [mid[0] - dir[0] * jog, mid[1] - dir[1] * jog, mid[2] - dir[2] * jog],
            [mid[0] - dir[0] * jog * 0.35 + perp[0] * amp, mid[1] - dir[1] * jog * 0.35 + perp[1] * amp, mid[2] - dir[2] * jog * 0.35 + perp[2] * amp],
            [mid[0] + dir[0] * jog * 0.35 - perp[0] * amp, mid[1] + dir[1] * jog * 0.35 - perp[1] * amp, mid[2] + dir[2] * jog * 0.35 - perp[2] * amp],
            [mid[0] + dir[0] * jog, mid[1] + dir[1] * jog, mid[2] + dir[2] * jog],
            b,
          ];
        }
      }

      const segCount = prim.closed ? renderPts.length : renderPts.length - 1;
      for (let i = 0; i < segCount; i++) {
        const a = renderPts[i], b = renderPts[(i + 1) % renderPts.length];
        lineArr.push(
          a[0] + nrm[0] * offL, a[1] + nrm[1] * offL, a[2] + nrm[2] * offL, sr, sg, sb, lineAlpha,
          b[0] + nrm[0] * offL, b[1] + nrm[1] * offL, b[2] + nrm[2] * offL, sr, sg, sb, lineAlpha
        );
      }
    }
  }

  function rebuildArtifactGeometry() {
    const oTri = [], oLine = [], aTri = [], aLine = [];
    for (const p of getVisibleArtifacts()) {
      if (p.key === state.activeKey) pushPrimGeometry(p, aTri, aLine, true);
      else pushPrimGeometry(p, oTri, oLine, false);
    }
    uploadMesh(otherTriMesh, oTri);
    uploadMesh(otherLineMesh, oLine);
    uploadMesh(activeTriMesh, aTri);
    uploadMesh(activeLineMesh, aLine);
  }

  function rebuildScaffoldGeometry() {
    const arr = [];
    if (scaffold) {
      const zMin = scaffold.z_min_m * state.zSpread;
      const zMax = scaffold.z_max_m * state.zSpread;

      if (state.showWps) {
        for (const wp of scaffold.working_points || []) {
          const [x, y] = wp.xy_m;
          const isMain = wp.id === "WP2" || wp.id === "WP3";
          const c = isMain ? [0.96, 0.62, 0.04, 0.72] : [0.96, 0.62, 0.04, 0.35];
          arr.push(x, y, zMin, ...c, x, y, zMax, ...c);
        }
      }
      if (state.showRays) {
        for (const ray of scaffold.rays || []) {
          const zRay = 0.0;
          arr.push(
            ray.p0_m[0], ray.p0_m[1], zRay, 0.13, 0.77, 0.37, 0.55,
            ray.p1_m[0], ray.p1_m[1], zRay, 0.13, 0.77, 0.37, 0.55
          );
        }
      }
      if (state.showGrids) {
        for (const g of scaffold.grids || []) {
          arr.push(
            g.x0_m, g.y_m, 0.0, 0.22, 0.58, 0.88, 0.32,
            g.x1_m, g.y_m, 0.0, 0.22, 0.58, 0.88, 0.32
          );
        }
      }
    }
    if (state.showRedlines && userRedlines.length) {
      for (const rl of userRedlines) {
        const parentArt = artifacts.find(a => a.key === rl.key);
        const pts = (rl.points_m || []).map(pt => parentArt ? applyZSpread(pt, parentArt) : pt);
        for (let i = 0; i + 1 < pts.length; i++) {
          const a = pts[i], b = pts[i + 1];
          arr.push(
            a[0], a[1], a[2] + 0.06, 0.96, 0.25, 0.37, 0.98,
            b[0], b[1], b[2] + 0.06, 0.96, 0.25, 0.37, 0.98
          );
        }
      }
    }
    uploadMesh(scaffoldMesh, arr);
  }

  function rebuildHoverGeometry() {
    const arr = [];
    const hov = artifacts.find(a => a.key === state.hoveredKey);
    if (hov && hov.key !== state.activeKey && hov.quad_corners_m && hov.quad_corners_m.length === 4) {
      const fc = hov.quad_corners_m.map(c => applyZSpread(c, hov));
      for (let i = 0; i < 4; i++) {
        const a = fc[i], b = fc[(i + 1) % 4];
        arr.push(a[0], a[1], a[2], 0.22, 0.74, 0.97, 0.95, b[0], b[1], b[2], 0.22, 0.74, 0.97, 0.95);
      }
    }
    uploadMesh(hoverLineMesh, arr);
  }

  // ---------- Render Loop ----------
  let renderPending = false;
  function requestRender() {
    if (renderPending) return;
    renderPending = true;
    requestAnimationFrame(drawFrame);
  }

  function drawColMesh(mesh, mode, mvp, clip) {
    if (mesh.count <= 0) return;
    gl.useProgram(progCol);
    gl.uniformMatrix4fv(gl.getUniformLocation(progCol, "uMVP"), false, mvp);
    gl.uniform1i(gl.getUniformLocation(progCol, "uClipMode"), clip.mode);
    gl.uniform4fv(gl.getUniformLocation(progCol, "uClipPlane"), clip.plane);
    gl.uniform1f(gl.getUniformLocation(progCol, "uSliceHalf"), clip.half);
    gl.bindVertexArray(mesh.vao);
    gl.drawArrays(mode, 0, mesh.count);
  }

  function updateWpLabels(mvp) {
    if (!scaffold || !state.showLabels || !state.showWps) {
      labelsOverlay.innerHTML = "";
      return;
    }
    const w = canvasWrap.clientWidth;
    const h = canvasWrap.clientHeight;
    const zTop = scaffold.z_max_m * state.zSpread * 0.95;
    let html = "";
    for (const wp of scaffold.working_points || []) {
      const clip = transformVec4(mvp, [wp.xy_m[0], wp.xy_m[1], zTop, 1.0]);
      if (clip[3] <= 0.05) continue;
      const sx = (clip[0] / clip[3] * 0.5 + 0.5) * w;
      const sy = (-clip[1] / clip[3] * 0.5 + 0.5) * h;
      if (sx < -40 || sx > w + 40 || sy < -40 || sy > h + 40) continue;
      html += `<span class="s3d-wp-label" style="left:${sx.toFixed(1)}px;top:${sy.toFixed(1)}px">${wp.label}</span>`;
    }
    labelsOverlay.innerHTML = html;
  }

  function drawFrame() {
    renderPending = false;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const cw = Math.max(1, Math.floor(canvasWrap.clientWidth * dpr));
    const ch = Math.max(1, Math.floor(canvasWrap.clientHeight * dpr));
    if (canvas.width !== cw || canvas.height !== ch) {
      canvas.width = cw;
      canvas.height = ch;
    }
    gl.viewport(0, 0, cw, ch);
    gl.clearColor(0.038, 0.052, 0.088, 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

    const mvp = buildMVP();
    const { eye } = getCameraVectors();
    const clip = getClipUniforms();
    const noClip = { mode: 0, plane: clip.plane, half: clip.half };
    const activeClip = (state.cutPlanePreset !== "artifact" || Math.abs(state.cutOffsetM) > 0.05) ? clip : noClip;

    gl.disable(gl.CULL_FACE);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.enable(gl.DEPTH_TEST);

    // 1. Regulating Geometry Scaffold behind translucent quads
    gl.depthMask(true);
    drawColMesh(scaffoldMesh, gl.LINES, mvp, noClip);

    // 2. Translucent Cropped Scans sorted back-to-front along camera view ray
    if (state.display !== "vectors" && state.scanAlpha > 0.01) {
      const sorted = getVisibleArtifacts().slice().sort((a, b) => {
        const ca = applyZSpread(a.center_m, a);
        const cb = applyZSpread(b.center_m, b);
        const da = (ca[0] - eye[0]) ** 2 + (ca[1] - eye[1]) ** 2 + (ca[2] - eye[2]) ** 2;
        const db = (cb[0] - eye[0]) ** 2 + (cb[1] - eye[1]) ** 2 + (cb[2] - eye[2]) ** 2;
        return db - da;
      });
      gl.useProgram(progTex);
      gl.uniformMatrix4fv(gl.getUniformLocation(progTex, "uMVP"), false, mvp);
      gl.depthMask(false);
      gl.bindVertexArray(quadVao);

      for (const p of sorted) {
        const texRec = ensureCropTex(p);
        const cRaw = p.quad_corners_m;
        if (!texRec || !texRec.loaded || !cRaw || cRaw.length !== 4) continue;
        const c = cRaw.map(pt => applyZSpread(pt, p));
        const isAct = p.key === state.activeKey;
        const pClip = isAct ? activeClip : clip;
        const alpha = isAct ? Math.max(0.74, state.scanAlpha) : state.scanAlpha;
        gl.uniform1f(gl.getUniformLocation(progTex, "uAlpha"), alpha);
        gl.uniform1i(gl.getUniformLocation(progTex, "uClipMode"), pClip.mode);
        gl.uniform4fv(gl.getUniformLocation(progTex, "uClipPlane"), pClip.plane);
        gl.uniform1f(gl.getUniformLocation(progTex, "uSliceHalf"), pClip.half);
        const qVerts = new Float32Array([
          c[0][0], c[0][1], c[0][2], 0.0, 1.0,
          c[1][0], c[1][1], c[1][2], 1.0, 1.0,
          c[2][0], c[2][1], c[2][2], 1.0, 0.0,
          c[0][0], c[0][1], c[0][2], 0.0, 1.0,
          c[2][0], c[2][1], c[2][2], 1.0, 0.0,
          c[3][0], c[3][1], c[3][2], 0.0, 0.0,
        ]);
        gl.activeTexture(gl.TEXTURE0);
        gl.bindTexture(gl.TEXTURE_2D, texRec.tex);
        gl.uniform1i(gl.getUniformLocation(progTex, "uTex"), 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf);
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, qVerts);
        gl.drawArrays(gl.TRIANGLES, 0, 6);
      }
      gl.bindTexture(gl.TEXTURE_2D, null);
    }

    // 3. Translucent Vector Fills & Crisp CAD Vector Lines
    gl.depthMask(false);
    drawColMesh(otherTriMesh, gl.TRIANGLES, mvp, clip);
    drawColMesh(activeTriMesh, gl.TRIANGLES, mvp, activeClip);
    gl.depthMask(true);
    drawColMesh(otherLineMesh, gl.LINES, mvp, clip);
    drawColMesh(activeLineMesh, gl.LINES, mvp, activeClip);
    drawColMesh(hoverLineMesh, gl.LINES, mvp, noClip);
    drawColMesh(measureMesh, gl.LINES, mvp, noClip);

    updateWpLabels(mvp);
  }

  // ---------- 3D Ray-Quad Picking ----------
  function rayTriHit(ro, rd, a, b, c) {
    const e1 = vecSub(b, a);
    const e2 = vecSub(c, a);
    const pvec = vecCross(rd, e2);
    const det = vecDot(e1, pvec);
    if (Math.abs(det) < 1e-8) return null;
    const invDet = 1.0 / det;
    const tvec = vecSub(ro, a);
    const u = vecDot(tvec, pvec) * invDet;
    if (u < 0 || u > 1) return null;
    const qvec = vecCross(tvec, e1);
    const v = vecDot(rd, qvec) * invDet;
    if (v < 0 || u + v > 1) return null;
    const t = vecDot(e2, qvec) * invDet;
    if (t < 0.05) return null;
    return { t, pt: vecAdd(ro, [rd[0] * t, rd[1] * t, rd[2] * t]) };
  }

  function pickHitAt(clientX, clientY) {
    const rect = canvasWrap.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) return null;
    const ndcX = ((clientX - rect.left) / rect.width) * 2.0 - 1.0;
    const ndcY = 1.0 - ((clientY - rect.top) / rect.height) * 2.0;
    const inv = invertMat4(buildMVP());
    if (!inv) return null;

    const near4 = transformVec4(inv, [ndcX, ndcY, -1.0, 1.0]);
    const far4 = transformVec4(inv, [ndcX, ndcY, 1.0, 1.0]);
    const pNear = [near4[0] / near4[3], near4[1] / near4[3], near4[2] / near4[3]];
    const pFar = [far4[0] / far4[3], far4[1] / far4[3], far4[2] / far4[3]];
    const rd = vecNorm(vecSub(pFar, pNear));
    const clip = getClipUniforms();

    const hits = [];
    for (const a of getVisibleArtifacts()) {
      const cRaw = a.quad_corners_m;
      if (!cRaw || cRaw.length !== 4) continue;
      const c = cRaw.map(pt => applyZSpread(pt, a));
      const hit = rayTriHit(pNear, rd, c[0], c[1], c[2]) || rayTriHit(pNear, rd, c[0], c[2], c[3]);
      if (!hit) continue;
      if (clip.mode !== 0 && (state.cutPlanePreset !== "artifact" || a.key !== state.activeKey || Math.abs(state.cutOffsetM) > 0.05)) {
        const sd = hit.pt[0]*clip.plane[0] + hit.pt[1]*clip.plane[1] + hit.pt[2]*clip.plane[2] + clip.plane[3];
        if (clip.mode === 1 && sd < -0.03) continue;
        if (clip.mode === 2 && Math.abs(sd) > clip.half) continue;
      }
      hits.push({ artifact: a, pt: hit.pt, t: hit.t, span: a.span_m || 10.0 });
    }
    if (!hits.length) return null;
    hits.sort((x, y) => {
      if (Math.abs(x.t - y.t) < 0.35) return x.span - y.span;
      return x.t - y.t;
    });
    return hits[0];
  }

  function pickArtifactAt(clientX, clientY) {
    const h = pickHitAt(clientX, clientY);
    return h ? h.artifact : null;
  }

  // ---------- Smooth Camera Fly-To & Perpendicular Alignment ----------
  function animateCamTo(next, durationMs = 320) {
    const start = {
      target: [...cam.target],
      yaw: cam.yaw,
      pitch: cam.pitch,
      dist: cam.dist,
    };
    let dyaw = next.yaw - start.yaw;
    while (dyaw > Math.PI) dyaw -= 2 * Math.PI;
    while (dyaw < -Math.PI) dyaw += 2 * Math.PI;
    const t0 = performance.now();
    if (next.ortho !== undefined) cam.ortho = Boolean(next.ortho);

    function step(now) {
      const raw = Math.min(1.0, (now - t0) / durationMs);
      const ease = 1.0 - Math.pow(1.0 - raw, 3);
      for (let i = 0; i < 3; i++) {
        cam.target[i] = start.target[i] + (next.target[i] - start.target[i]) * ease;
      }
      cam.yaw = start.yaw + dyaw * ease;
      cam.pitch = start.pitch + (next.pitch - start.pitch) * ease;
      cam.dist = start.dist + (next.dist - start.dist) * ease;
      requestRender();
      if (raw < 1.0) cam.anim = requestAnimationFrame(step);
      else cam.anim = null;
    }
    if (cam.anim) cancelAnimationFrame(cam.anim);
    cam.anim = requestAnimationFrame(step);
  }

  function flyToPerpendicular(artifact, { flipSide = false, forceOrtho = false, instant = false } = {}) {
    if (!artifact) return;
    const ctr = applyZSpread(artifact.center_m, artifact);
    const nRaw = artifact.normal || [0, 0, 1];
    const sgn = flipSide ? -1.0 : 1.0;
    const n = [nRaw[0] * sgn, nRaw[1] * sgn, nRaw[2] * sgn];

    let yaw;
    let pitch;
    if (Math.abs(n[2]) > 0.85) {
      yaw = -Math.PI / 2;
      pitch = (n[2] >= 0 ? 1 : -1) * (Math.PI / 2 - 0.0005);
    } else {
      yaw = Math.atan2(n[1], n[0]);
      pitch = Math.asin(Math.max(-0.985, Math.min(0.985, n[2])));
    }
    const dist = Math.max(2.6, (artifact.span_m || 8.0) * 0.92);
    const next = { target: ctr, yaw, pitch, dist, ortho: forceOrtho ? true : cam.ortho };
    if (instant) {
      cam.target = [...next.target];
      cam.yaw = next.yaw;
      cam.pitch = next.pitch;
      cam.dist = next.dist;
      cam.ortho = next.ortho;
      requestRender();
    } else {
      animateCamTo(next);
    }
  }

  // ---------- Artifact Selection, Presets & UI Sync ----------
  function selectArtifact(key, { fly = false, flipSide = false, instant = false } = {}) {
    const art = artifacts.find(a => a.key === key);
    if (!art) return;
    state.activeKey = art.key;
    visibleKeys.add(art.key);
    state.cutOffsetM = 0.0;
    document.getElementById("cutOffsetSlider").value = "0";
    document.getElementById("cutOffsetVal").textContent = "0.00 m";
    if (fly) flyToPerpendicular(art, { flipSide, instant });
    rebuildArtifactGeometry();
    syncUi();
    requestRender();
  }

  function applyPreset(presetId, { resetCam = true } = {}) {
    state.preset = presetId;
    state.soloSavedKeys = null;
    visibleKeys.clear();
    for (const a of artifacts) {
      if (presetId === "all") visibleKeys.add(a.key);
      else if (presetId === "plans_rcp" && ["plans", "rcps", "structural_plans", "stacks"].includes(a.category)) visibleKeys.add(a.key);
      else if (presetId === "elev_sect" && ["elevations", "sections"].includes(a.category)) visibleKeys.add(a.key);
      else if (presetId === "h_columns" && a.category === "h_columns") visibleKeys.add(a.key);
      else if (presetId === "details" && ["details", "h_columns"].includes(a.category)) visibleKeys.add(a.key);
    }
    if (resetCam) {
      if (presetId === "h_columns") {
        animateCamTo({ target: [-2.0, 23.0, 0.5], yaw: 1.45, pitch: 0.28, dist: 42.0, ortho: false });
      } else {
        animateCamTo({ ...DEFAULT_CAM });
      }
    }
    rebuildArtifactGeometry();
    syncUi();
    requestRender();
  }

  function renderTree() {
    const box = document.getElementById("artifactTree");
    box.innerHTML = "";
    const q = state.search.trim().toLowerCase();

    for (const cat of CATEGORY_META) {
      const items = artifacts.filter(a => {
        if (a.category !== cat.id) return false;
        if (!q) return true;
        return `${a.sheet_id} ${a.detail_id} ${a.title} ${a.placement_note || ""}`.toLowerCase().includes(q);
      });
      if (!items.length) continue;

      const wrap = document.createElement("div");
      wrap.className = `s3d-cat${collapsedCats.has(cat.id) ? " is-collapsed" : ""}`;

      const hdr = document.createElement("div");
      hdr.className = "s3d-cat-hdr";
      const allVis = items.every(i => visibleKeys.has(i.key));
      const anyVis = items.some(i => visibleKeys.has(i.key));
      hdr.innerHTML = `
        <input type="checkbox" ${allVis ? "checked" : ""} aria-label="Toggle ${cat.label}" />
        <span class="s3d-cat-title">${cat.label}</span>
        <span class="s3d-badge">${items.length}</span>
      `;
      const catChk = hdr.querySelector("input");
      catChk.indeterminate = anyVis && !allVis;
      catChk.addEventListener("click", ev => ev.stopPropagation());
      catChk.addEventListener("change", ev => {
        for (const it of items) {
          if (ev.target.checked) visibleKeys.add(it.key);
          else visibleKeys.delete(it.key);
        }
        rebuildArtifactGeometry();
        syncUi();
        requestRender();
      });
      hdr.addEventListener("click", () => {
        if (collapsedCats.has(cat.id)) collapsedCats.delete(cat.id);
        else collapsedCats.add(cat.id);
        wrap.classList.toggle("is-collapsed");
      });
      wrap.appendChild(hdr);

      const list = document.createElement("div");
      list.className = "s3d-cat-items";
      for (const a of items) {
        const row = document.createElement("div");
        row.className = `s3d-item${a.key === state.activeKey ? " is-active" : ""}`;
        row.dataset.key = a.key;
        const elev = (a.origin_m[2] / 0.3048).toFixed(1);
        const tag = Math.abs(a.normal[2]) > 0.85 ? `Z=${elev}'` : "Vertical/Cut";
        row.innerHTML = `
          <input type="checkbox" ${visibleKeys.has(a.key) ? "checked" : ""} aria-label="Show ${a.key}" />
          <div class="s3d-item-main">
            <span class="s3d-item-id">${a.sheet_id} &middot; ${a.detail_id}</span>
            <span class="s3d-item-sub">${tag} &middot; ${a.scale_label} &middot; ${(a.primitives || []).length}v</span>
          </div>
        `;
        const rowChk = row.querySelector("input");
        rowChk.addEventListener("click", ev => ev.stopPropagation());
        rowChk.addEventListener("change", ev => {
          if (ev.target.checked) visibleKeys.add(a.key);
          else visibleKeys.delete(a.key);
          rebuildArtifactGeometry();
          syncUi();
          requestRender();
        });
        row.addEventListener("click", () => selectArtifact(a.key, { fly: true }));
        list.appendChild(row);
      }
      wrap.appendChild(list);
      box.appendChild(wrap);
    }
  }

  function renderMaterialBar() {
    const bar = document.getElementById("materialFilterBar");
    bar.innerHTML = "";
    for (const mf of MATERIAL_FILTERS) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `s3d-mat-chip${hiddenMaterials.has(mf.id) ? "" : " active"}`;
      btn.innerHTML = `<span class="s3d-mat-swatch" style="background:${mf.color}"></span><span>${mf.label}</span>`;
      btn.addEventListener("click", () => {
        if (hiddenMaterials.has(mf.id)) hiddenMaterials.delete(mf.id);
        else hiddenMaterials.add(mf.id);
        rebuildArtifactGeometry();
        renderMaterialBar();
        requestRender();
      });
      bar.appendChild(btn);
    }
  }

  function renderInspector() {
    const active = getActiveArtifact();
    const perpBtn = document.getElementById("inspPerpBtn");
    const flipSideBtn = document.getElementById("inspFlipSideBtn");
    const soloBtn = document.getElementById("inspSoloBtn");
    const neighborsBtn = document.getElementById("inspNeighborsBtn");
    const link2d = document.getElementById("insp2dLink");
    const matBox = document.getElementById("inspMatBreakdown");
    const factBox = document.getElementById("inspFactsList");

    perpBtn.disabled = !active;
    flipSideBtn.disabled = !active;
    soloBtn.disabled = !active;
    soloBtn.classList.toggle("active", Boolean(state.soloSavedKeys));
    soloBtn.textContent = state.soloSavedKeys ? "Restore All" : "Solo Artifact";
    if (neighborsBtn) {
      neighborsBtn.disabled = !active;
      neighborsBtn.classList.toggle("active", Boolean(state.soloSavedKeys));
      neighborsBtn.textContent = state.soloSavedKeys ? "Restore All" : "Neighbors";
    }

    if (!active) {
      document.getElementById("inspEyebrow").textContent = "Pure Vector Space";
      document.getElementById("inspTitle").textContent = `${getVisibleArtifacts().length} / ${artifacts.length} Spatial Artifacts`;
      document.getElementById("inspNote").textContent = "Click any drawing artifact in 3D or the sidebar to align Perpendicular and optionally Section Cut at its exact plane.";
      link2d.href = "scriptorium-viewer.html";
      matBox.innerHTML = "";
      factBox.innerHTML = "";
      document.getElementById("inspFactCount").textContent = "0";
      return;
    }

    document.getElementById("inspEyebrow").textContent = `${active.sheet_id} · ${active.detail_id} (${active.scale_label})`;
    document.getElementById("inspTitle").textContent = active.title || active.detail_id;
    document.getElementById("inspNote").textContent = active.placement_note || "";
    link2d.href = `scriptorium-viewer.html?sheet=${encodeURIComponent(active.sheet_id)}&detail=${encodeURIComponent(active.detail_id)}`;

    // Material breakdown counts
    const counts = new Map();
    for (const pr of active.primitives || []) {
      const lbl = pr.label || "Datum";
      counts.set(lbl, { count: (counts.get(lbl)?.count || 0) + 1, color: pr.stroke || "#38bdf8" });
    }
    matBox.innerHTML = "";
    for (const [lbl, info] of counts.entries()) {
      const chip = document.createElement("span");
      chip.className = "s3d-mat-chip active";
      chip.innerHTML = `<span class="s3d-mat-swatch" style="background:${info.color}"></span><span>${lbl} (${info.count})</span>`;
      matBox.appendChild(chip);
    }

    // WorkFacts
    const facts = active.facts || [];
    document.getElementById("inspFactCount").textContent = String(facts.length);
    factBox.innerHTML = facts.length ? "" : `<div class="s3d-insp-note">No direct numeric facts bound to this viewport yet.</div>`;
    for (const f of facts) {
      const card = document.createElement("div");
      card.className = "s3d-fact-card";
      card.innerHTML = `
        <div class="s3d-fact-id">${f.fact_id || ""} &middot; ${f.verification || ""}</div>
        <div class="s3d-fact-subj">${f.subject || ""}</div>
        ${f.raw_ink_text ? `<div class="s3d-fact-ink">${f.raw_ink_text}</div>` : ""}
      `;
      factBox.appendChild(card);
    }
  }

  function syncUi() {
    renderTree();
    renderInspector();

    document.querySelectorAll("#presetBar .s3d-pill").forEach(b => b.classList.toggle("active", b.dataset.preset === state.preset));
    document.querySelectorAll("#displayModePills .s3d-pill").forEach(b => b.classList.toggle("active", b.dataset.display === state.display));
    document.querySelectorAll("#cutModePills .s3d-pill").forEach(b => b.classList.toggle("active", b.dataset.cut === state.cutMode));

    const orthoBtn = document.getElementById("hdrOrthoBtn");
    orthoBtn.classList.toggle("active", cam.ortho);
    orthoBtn.textContent = cam.ortho ? "Ortho: On" : "Persp";

    const cutBtn = document.getElementById("hdrCutBtn");
    cutBtn.classList.toggle("active", state.cutMode !== "off");
    const cutText = state.cutMode === "off" ? "Off" : (state.cutMode === "half" ? "Half-Space" : `Slice ±${state.sliceHalfM.toFixed(1)}m`);
    cutBtn.textContent = `Cut: ${cutText}`;
    document.getElementById("inspCutBadge").textContent = cutText;
    document.getElementById("sliceHalfRow").style.display = state.cutMode === "slice" ? "block" : "none";
    document.getElementById("hdrFlipCutBtn").classList.toggle("active", state.cutFlip);
    document.getElementById("inspFlipCutBtn").classList.toggle("active", state.cutFlip);

    const hdrMeasureBtn = document.getElementById("hdrMeasureBtn");
    if (hdrMeasureBtn) hdrMeasureBtn.classList.toggle("active", state.measureMode);
    const cutPlaneSelect = document.getElementById("cutPlaneSelect");
    if (cutPlaneSelect) cutPlaneSelect.value = state.cutPlanePreset;

    const active = getActiveArtifact();
    if (state.measureMode && state.measurePts.length === 2) {
      const a = state.measurePts[0], b = state.measurePts[1];
      const dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
      const distM = Math.hypot(dx, dy, dz);
      document.getElementById("hudTitle").textContent = `Measure: ${formatFtIn3d(distM)} (${distM.toFixed(2)} m)`;
      document.getElementById("hudSub").textContent = `ΔX ${formatFtIn3d(dx)} · ΔY ${formatFtIn3d(dy)} · ΔZ ${formatFtIn3d(dz)} · Click two points to re-measure · M or Esc to exit`;
    } else if (state.measureMode) {
      document.getElementById("hudTitle").textContent = state.measurePts.length === 1 ? "3D Tape Measure: Click second point" : "3D Tape Measure: Click first point";
      document.getElementById("hudSub").textContent = "Click points on any visible artifact quad · Press M or Esc to exit Measure mode";
    } else {
      document.getElementById("hudTitle").textContent = active
        ? `${active.sheet_id} · ${active.detail_id} (${active.scale_label})`
        : `All Spatial Artifacts (${getVisibleArtifacts().length} / ${artifacts.length})`;
      document.getElementById("hudSub").textContent = `${cam.ortho ? "Orthographic" : "Perspective"} · Section Cut: ${cutText} · Click artifact in 3D for Perpendicular view · O Ortho · P Perp · X Cut · F Flip · M Measure`;
    }
  }

  // ---------- Pointer & Keyboard Interaction ----------
  let dragMode = null; // "orbit" | "pan"
  let dragStart = null;
  let dragDist = 0;

  canvas.addEventListener("contextmenu", ev => ev.preventDefault());

  canvas.addEventListener("pointerdown", ev => {
    canvas.setPointerCapture(ev.pointerId);
    if (cam.anim) { cancelAnimationFrame(cam.anim); cam.anim = null; }
    dragMode = (ev.button === 2 || ev.shiftKey) ? "pan" : "orbit";
    dragStart = { x: ev.clientX, y: ev.clientY, yaw: cam.yaw, pitch: cam.pitch, target: [...cam.target] };
    dragDist = 0;
  });

  canvas.addEventListener("pointermove", ev => {
    if (dragMode && dragStart) {
      const dx = ev.clientX - dragStart.x;
      const dy = ev.clientY - dragStart.y;
      dragDist = Math.max(dragDist, Math.hypot(dx, dy));
      if (dragMode === "orbit") {
        cam.yaw = dragStart.yaw - dx * 0.0065;
        cam.pitch = Math.max(-Math.PI / 2 + 0.0005, Math.min(Math.PI / 2 - 0.0005, dragStart.pitch + dy * 0.0065));
      } else {
        const { right, up } = getCameraVectors();
        const scale = (cam.dist * 1.15) / Math.max(200, canvasWrap.clientHeight);
        for (let i = 0; i < 3; i++) {
          cam.target[i] = dragStart.target[i] - right[i] * dx * scale + up[i] * dy * scale;
        }
      }
      hoverTip.hidden = true;
      requestRender();
      return;
    }

    const hov = pickArtifactAt(ev.clientX, ev.clientY);
    const nextHovKey = hov ? hov.key : null;
    if (nextHovKey !== state.hoveredKey) {
      state.hoveredKey = nextHovKey;
      rebuildHoverGeometry();
      requestRender();
    }
    if (hov) {
      const rect = canvasWrap.getBoundingClientRect();
      hoverTip.hidden = false;
      hoverTip.style.left = `${Math.min(rect.width - 210, ev.clientX - rect.left + 14)}px`;
      hoverTip.style.top = `${Math.max(8, ev.clientY - rect.top - 10)}px`;
      hoverTip.innerHTML = `<strong>${hov.sheet_id} &middot; ${hov.detail_id}</strong><br><span style="color:#94a3b8">${hov.scale_label} &middot; Click for Perpendicular</span>`;
      canvas.style.cursor = "pointer";
    } else {
      hoverTip.hidden = true;
      canvas.style.cursor = "grab";
    }
  });

  canvas.addEventListener("pointerup", ev => {
    const wasClick = dragDist < 4;
    dragMode = null;
    dragStart = null;
    if (wasClick) {
      if (state.measureMode) {
        const hit = pickHitAt(ev.clientX, ev.clientY);
        if (hit) {
          if (state.measurePts.length >= 2) state.measurePts = [];
          state.measurePts.push(hit.pt);
          rebuildMeasureGeometry();
          syncUi();
          requestRender();
        }
        return;
      }
      const picked = pickArtifactAt(ev.clientX, ev.clientY);
      if (picked) selectArtifact(picked.key, { fly: true });
    }
  });

  canvas.addEventListener("wheel", ev => {
    ev.preventDefault();
    if (cam.anim) { cancelAnimationFrame(cam.anim); cam.anim = null; }
    const factor = ev.deltaY > 0 ? 1.12 : 0.89;
    cam.dist = Math.max(1.2, Math.min(240.0, cam.dist * factor));
    requestRender();
  }, { passive: false });

  window.addEventListener("resize", requestRender);

  // ---------- Controls Wiring ----------
  document.getElementById("hdrOrthoBtn").addEventListener("click", () => { cam.ortho = !cam.ortho; syncUi(); requestRender(); });
  document.getElementById("hdrPerpBtn").addEventListener("click", () => { const a = getActiveArtifact(); if (a) flyToPerpendicular(a); });
  document.getElementById("inspPerpBtn").addEventListener("click", () => { const a = getActiveArtifact(); if (a) flyToPerpendicular(a); });
  document.getElementById("inspFlipSideBtn").addEventListener("click", () => { const a = getActiveArtifact(); if (a) flyToPerpendicular(a, { flipSide: true }); });
  document.getElementById("hdrResetCamBtn").addEventListener("click", () => animateCamTo({ ...DEFAULT_CAM }));

  function setCutMode(nextMode) {
    state.cutMode = nextMode;
    if (nextMode !== "off" && !state.activeKey && artifacts.length) {
      const firstVis = getVisibleArtifacts()[0] || artifacts[0];
      state.activeKey = firstVis.key;
    }
    rebuildArtifactGeometry();
    syncUi();
    requestRender();
  }

  document.getElementById("hdrCutBtn").addEventListener("click", () => {
    const order = ["off", "half", "slice"];
    setCutMode(order[(order.indexOf(state.cutMode) + 1) % order.length]);
  });
  document.querySelectorAll("#cutModePills .s3d-pill").forEach(btn => {
    btn.addEventListener("click", () => setCutMode(btn.dataset.cut));
  });

  function toggleFlipCut() {
    state.cutFlip = !state.cutFlip;
    syncUi();
    requestRender();
  }
  document.getElementById("hdrFlipCutBtn").addEventListener("click", toggleFlipCut);
  document.getElementById("inspFlipCutBtn").addEventListener("click", toggleFlipCut);

  document.getElementById("cutOffsetSlider").addEventListener("input", ev => {
    state.cutOffsetM = Number(ev.target.value);
    document.getElementById("cutOffsetVal").textContent = `${state.cutOffsetM.toFixed(2)} m`;
    requestRender();
  });
  document.getElementById("sliceHalfSlider").addEventListener("input", ev => {
    state.sliceHalfM = Number(ev.target.value);
    document.getElementById("sliceHalfVal").textContent = `${state.sliceHalfM.toFixed(2)} m`;
    syncUi();
    requestRender();
  });

  document.getElementById("inspSoloBtn").addEventListener("click", () => {
    const active = getActiveArtifact();
    if (!active) return;
    if (state.soloSavedKeys) {
      visibleKeys.clear();
      state.soloSavedKeys.forEach(k => visibleKeys.add(k));
      state.soloSavedKeys = null;
    } else {
      state.soloSavedKeys = Array.from(visibleKeys);
      visibleKeys.clear();
      visibleKeys.add(active.key);
    }
    rebuildArtifactGeometry();
    syncUi();
    requestRender();
  });

  document.getElementById("inspNeighborsBtn").addEventListener("click", () => {
    const active = getActiveArtifact();
    if (!active) return;
    if (state.soloSavedKeys) {
      visibleKeys.clear();
      state.soloSavedKeys.forEach(k => visibleKeys.add(k));
      state.soloSavedKeys = null;
    } else {
      const aBox = artifactBoxM(active, 2.5);
      state.soloSavedKeys = Array.from(visibleKeys);
      visibleKeys.clear();
      visibleKeys.add(active.key);
      if (aBox) {
        for (const a of artifacts) {
          if (a.key === active.key) continue;
          const bBox = artifactBoxM(a, 0.0);
          if (bBox && boxesOverlap(aBox, bBox)) visibleKeys.add(a.key);
        }
      }
    }
    rebuildArtifactGeometry();
    syncUi();
    requestRender();
  });

  document.getElementById("cutPlaneSelect").addEventListener("change", ev => {
    state.cutPlanePreset = ev.target.value;
    if (state.cutPlanePreset !== "artifact" && state.cutMode === "off") {
      state.cutMode = "half";
    }
    rebuildArtifactGeometry();
    syncUi();
    requestRender();
  });

  function toggleMeasureMode(forceVal) {
    state.measureMode = forceVal !== undefined ? Boolean(forceVal) : !state.measureMode;
    if (!state.measureMode) {
      state.measurePts = [];
      rebuildMeasureGeometry();
    }
    syncUi();
    requestRender();
  }
  document.getElementById("hdrMeasureBtn").addEventListener("click", () => toggleMeasureMode());

  document.querySelectorAll("#presetBar .s3d-pill").forEach(btn => {
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
  });
  document.getElementById("artifactSearchInput").addEventListener("input", ev => {
    state.search = ev.target.value;
    renderTree();
  });
  document.querySelectorAll("#displayModePills .s3d-pill").forEach(btn => {
    btn.addEventListener("click", () => {
      state.display = btn.dataset.display;
      rebuildArtifactGeometry();
      syncUi();
      requestRender();
    });
  });

  document.getElementById("scanAlphaSlider").addEventListener("input", ev => {
    state.scanAlpha = Number(ev.target.value) / 100;
    document.getElementById("scanAlphaVal").textContent = `${ev.target.value}%`;
    requestRender();
  });
  document.getElementById("zSpreadSlider").addEventListener("input", ev => {
    state.zSpread = Number(ev.target.value) / 100;
    document.getElementById("zSpreadVal").textContent = `${state.zSpread.toFixed(1)}\u00d7`;
    rebuildArtifactGeometry();
    rebuildScaffoldGeometry();
    rebuildHoverGeometry();
    requestRender();
  });

  document.getElementById("chkScaffoldWps").addEventListener("change", ev => { state.showWps = ev.target.checked; rebuildScaffoldGeometry(); requestRender(); });
  document.getElementById("chkScaffoldRays").addEventListener("change", ev => { state.showRays = ev.target.checked; rebuildScaffoldGeometry(); requestRender(); });
  document.getElementById("chkScaffoldGrids").addEventListener("change", ev => { state.showGrids = ev.target.checked; rebuildScaffoldGeometry(); requestRender(); });
  document.getElementById("chkScaffoldLabels").addEventListener("change", ev => { state.showLabels = ev.target.checked; requestRender(); });
  document.getElementById("chkScaffoldRedlines").addEventListener("change", ev => { state.showRedlines = ev.target.checked; rebuildScaffoldGeometry(); requestRender(); });

  window.addEventListener("keydown", ev => {
    if (ev.target && ["INPUT", "TEXTAREA", "SELECT"].includes(ev.target.tagName)) return;
    const k = ev.key.toLowerCase();
    if (k === "o") { cam.ortho = !cam.ortho; syncUi(); requestRender(); }
    else if (k === "p") { const a = getActiveArtifact(); if (a) flyToPerpendicular(a); }
    else if (k === "x") { const order = ["off", "half", "slice"]; setCutMode(order[(order.indexOf(state.cutMode) + 1) % order.length]); }
    else if (k === "f") { toggleFlipCut(); }
    else if (k === "m") { toggleMeasureMode(); }
    else if (k === "escape" && state.measureMode) { toggleMeasureMode(false); }
    else if (k === "r") { animateCamTo({ ...DEFAULT_CAM }); }
  });

  // ---------- Bootstrap Load ----------
  renderMaterialBar();
  const params = new URLSearchParams(window.location.search);
  fetch("_static/scriptorium/placements_3d.json", { cache: "no-store" })
    .then(r => {
      if (!r.ok) throw new Error(`HTTP ${r.status} loading placements_3d.json`);
      return r.json();
    })
    .then(doc => {
      artifacts = Array.isArray(doc.placements) ? doc.placements : [];
      scaffold = doc.scaffold || null;
      userRedlines = Array.isArray(doc.user_redlines) ? doc.user_redlines : [];
      document.getElementById("totalArtifactCount").textContent = String(artifacts.length);
      document.getElementById("s3dHeaderSub").textContent = `3D Artifact Space · ${artifacts.length} Spatial Drawing Artifacts`;

      const reqPreset = params.get("preset") || "all";
      const reqDisplay = params.get("display");
      if (reqDisplay && ["both", "vectors", "scans"].includes(reqDisplay)) state.display = reqDisplay;
      if (params.get("ortho") === "1") cam.ortho = true;
      if (params.get("zspread")) {
        const zs = Math.max(1.0, Math.min(2.6, parseFloat(params.get("zspread")) || 1.0));
        state.zSpread = zs;
        document.getElementById("zSpreadSlider").value = String(Math.round(zs * 100));
        document.getElementById("zSpreadVal").textContent = `${zs.toFixed(1)}\u00d7`;
      }

      applyPreset(reqPreset, { resetCam: !params.get("artifact") });
      rebuildScaffoldGeometry();

      const reqArt = params.get("artifact");
      const reqCut = params.get("cut");
      if (reqCut && ["off", "half", "slice"].includes(reqCut)) state.cutMode = reqCut;
      if (reqArt) {
        selectArtifact(reqArt, { fly: true, instant: true });
      } else {
        syncUi();
        requestRender();
      }
    })
    .catch(err => {
      document.getElementById("hudTitle").textContent = "Artifact Load Error";
      document.getElementById("hudSub").textContent = String(err);
    });

  window.__scriptorium3D = {
    getArtifacts: () => artifacts,
    getVisibleArtifacts,
    getState: () => ({ ...state, cam: { ...cam }, visibleCount: visibleKeys.size }),
    selectArtifact,
    flyToPerpendicular,
    setCutMode,
    setPreset: applyPreset,
    setOrtho: v => { cam.ortho = Boolean(v); syncUi(); requestRender(); },
    setZSpread: z => {
      state.zSpread = Math.max(1.0, Math.min(2.6, Number(z)));
      document.getElementById("zSpreadSlider").value = String(Math.round(state.zSpread * 100));
      document.getElementById("zSpreadVal").textContent = `${state.zSpread.toFixed(1)}\u00d7`;
      rebuildArtifactGeometry();
      rebuildScaffoldGeometry();
      requestRender();
    },
    requestRender,
  };
})();
