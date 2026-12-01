import hmac
import streamlit as st
import streamlit.components.v1 as components

# 1. st.set_page_config MUST be the very first Streamlit call
st.set_page_config(
    page_title="FarizahHanim 3D Visualizer",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. Authentication Gate
def check_password():
    """Returns `True` if the user had a correct password."""

    def login_form():
        # Center the login box cleanly on the wide screen
        _, col2, _ = st.columns([1, 1.5, 1])
        with col2:
            st.markdown("### 🔒 FarizahHanim 3D Visualizer")
            with st.form("Credentials"):
                st.text_input("Username", key="username")
                st.text_input("Password", type="password", key="password")
                st.form_submit_button("Log in", on_click=password_entered, use_container_width=True)

    def password_entered():
        username = st.session_state["username"]
        password = st.session_state["password"]

        if (
            username in st.secrets["passwords"]
            and hmac.compare_digest(password, st.secrets["passwords"][username])
        ):
            st.session_state["password_correct"] = True
            del st.session_state["password"]
            del st.session_state["username"]
        else:
            st.session_state["password_correct"] = False

    if st.session_state.get("password_correct", False):
        return True

    login_form()
    if "password_correct" in st.session_state:
        _, col2, _ = st.columns([1, 1.5, 1])
        with col2:
            st.error("😕 User not known or password incorrect")
    return False

# Stop execution here if not logged in
if not check_password():
    st.stop()

# 3. Main App Layout & Styling (Only runs after login)
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 0.75rem;
            padding-bottom: 0rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }
        header {visibility: hidden;}
        footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

# Top bar with right-aligned Log out button (since header/sidebar toggle is hidden)
_, logout_col = st.columns([11, 1])
with logout_col:
    if st.button("Log out", use_container_width=True):
        st.session_state["password_correct"] = False
        st.rerun()

html_code = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Vina & BINANA-Style 3D Docking Visualizer</title>
  <script src="https://3Dmol.org/build/3Dmol-min.js"></script>
  <style>
    :root {
      --bg: #0f172a;
      --panel: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    html, body {
      width: 100%;
      background: var(--bg);
      color: var(--text);
    }
    #app-wrapper {
      display: flex;
      flex-direction: column;
      width: 100%;
      height: 920px;
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      background: var(--bg);
    }
    header {
      background: var(--panel);
      border-bottom: 1px solid var(--border);
      padding: 10px 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      justify-content: space-between;
      flex-shrink: 0;
    }
    .title { font-size: 15px; font-weight: 700; color: var(--accent); letter-spacing: 0.3px; }
    .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
    .file-box {
      background: #0f172a; border: 1px solid var(--border); border-radius: 6px; padding: 4px 8px;
      font-size: 12px; display: flex; align-items: center; gap: 6px;
    }
    .file-box label { color: var(--muted); font-weight: 600; }
    input[type="file"] { color: var(--text); font-size: 11px; max-width: 145px; }
    select, button {
      background: #0f172a; color: var(--text); border: 1px solid var(--border);
      border-radius: 6px; padding: 6px 9px; font-size: 12px; cursor: pointer;
    }
    button.primary { background: var(--accent); color: #0f172a; font-weight: 600; border: none; }
    button.pocket-btn { background: #14b8a6; color: #0f172a; font-weight: 600; border: none; }
    button.active-drag { background: #f59e0b; color: #0f172a; font-weight: 700; border-color: #f59e0b; }
    button:disabled, select:disabled { opacity: 0.45; cursor: not-allowed; }
    button:hover:not(:disabled) { opacity: 0.9; }
    .main {
      display: flex;
      flex: 1;
      width: 100%;
      min-height: 0;
      overflow: hidden;
    }
    #viewer-container {
      flex: 1;
      min-width: 0;
      height: 100%;
      position: relative;
      background: #0b1120;
      touch-action: none;
      user-select: none;
      -webkit-user-select: none;
    }
    #glviewer {
      width: 100%;
      height: 100%;
      position: absolute;
      inset: 0;
      touch-action: none;
    }
    #glviewer canvas {
      touch-action: none !important;
    }
    .drag-hint {
      position: absolute; bottom: 12px; left: 12px; background: rgba(15, 23, 42, 0.88);
      border: 1px solid var(--border); padding: 6px 10px; border-radius: 6px;
      font-size: 11px; color: var(--muted); pointer-events: none; z-index: 20;
    }
    .sidebar {
      width: 315px;
      flex-shrink: 0;
      background: var(--panel);
      border-left: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    .section { padding: 10px 12px; border-bottom: 1px solid var(--border); }
    .section h3 { font-size: 11px; text-transform: uppercase; letter-spacing: 0.8px; color: var(--muted); margin-bottom: 7px; }
    .toggles { display: grid; grid-template-columns: 1fr 1fr; gap: 5px; font-size: 11px; }
    .toggles label { display: flex; align-items: center; gap: 5px; cursor: pointer; }
    .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
    .pocket-card {
      background: #0f172a;
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 8px 10px;
      font-size: 11px;
      line-height: 1.45;
      color: var(--text);
    }
    .pocket-card code {
      display: block;
      margin-top: 4px;
      padding: 5px 6px;
      background: #020617;
      border-radius: 4px;
      color: #2dd4bf;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 10.5px;
      user-select: all;
    }
    .pocket-residues {
      margin-top: 5px;
      color: var(--muted);
      font-size: 10.5px;
      max-height: 44px;
      overflow-y: auto;
    }
    .table-wrap { flex: 1; overflow-y: auto; padding: 0 10px 12px; }
    table { width: 100%; border-collapse: collapse; font-size: 11px; margin-top: 6px; }
    th { text-align: left; color: var(--muted); padding: 6px 3px; border-bottom: 1px solid var(--border); position: sticky; top: 0; background: var(--panel); }
    td { padding: 6px 3px; border-bottom: 1px solid #283548; }
    .badge { padding: 2px 5px; border-radius: 4px; font-weight: 600; font-size: 10px; color: #0f172a; white-space: nowrap; }
    .empty-msg { padding: 20px 8px; text-align: center; color: var(--muted); font-size: 12px; line-height: 1.5; }
  </style>
</head>
<body>

<div id="app-wrapper">
  <header>
    <div class="title">FarizahHanim 3D Visualizer</div>
    <div class="controls">
      <div class="file-box">
        <label>1. Receptor:</label>
        <input type="file" id="recFile" accept=".pdb,.pdbqt" />
      </div>
      <button class="pocket-btn" id="findPocketBtn" disabled>🔍 Find Pockets</button>
      <select id="pocketSelect" disabled>
        <option value="-1">No Pockets Detected</option>
      </select>
      <div class="file-box">
        <label>2. Poses:</label>
        <input type="file" id="ligFile" accept=".pdbqt,.pdb" />
      </div>
      <select id="poseSelect" disabled>
        <option>Pose 1 (Load poses)</option>
      </select>
      <button id="dragModeBtn" disabled>✋ Move Ligand: OFF</button>
      <button id="resetPoseBtn" disabled>Reset</button>
      <button id="zoomBtn" disabled>Center</button>
      <button id="sizeBtn">↕ Taller</button>
      <button class="primary" id="snapBtn" disabled>Save PNG</button>
    </div>
  </header>

  <div class="main">
    <div id="viewer-container">
      <div id="glviewer"></div>
      <div class="drag-hint" id="dragHint">Load a receptor to <b>Find Pockets</b>, or load Vina poses to inspect &amp; drag the ligand.</div>
    </div>

    <div class="sidebar">
      <div class="section">
        <h3>Detected Binding Pocket (Vina Box)</h3>
        <div class="pocket-card" id="pocketInfo">
          Load a receptor and click <b>🔍 Find Pockets</b> to detect binding cavities &amp; Vina grid coordinates.
        </div>
      </div>

      <div class="section">
        <h3>Interaction Filters &amp; View</h3>
        <div class="toggles">
          <label><input type="checkbox" id="chkHbond" checked /><span class="dot" style="background:#00e5ff"></span> H-Bonds (&le;3.5 &Aring;)</label>
          <label><input type="checkbox" id="chkSalt" checked /><span class="dot" style="background:#fb923c"></span> Salt Bridges (&le;4.0 &Aring;)</label>
          <label><input type="checkbox" id="chkPi" checked /><span class="dot" style="background:#c084fc"></span> &pi;-&pi; Aromatic (&le;4.0 &Aring;)</label>
          <label><input type="checkbox" id="chkHydro" checked /><span class="dot" style="background:#a3e635"></span> Hydrophobic (&le;4.0 &Aring;)</label>
          <label><input type="checkbox" id="chkClash" checked /><span class="dot" style="background:#f87171"></span> Steric Clash (&lt;2.2 &Aring;)</label>
          <label><input type="checkbox" id="chkLabels" checked /> Residue Labels</label>
          <label><input type="checkbox" id="chkSurface" checked /> Pocket Surface</label>
          <label><input type="checkbox" id="chkPocketBox" checked /> Show Pocket Box</label>
          <label><input type="checkbox" id="chkDist" checked /> Bond Distances</label>
        </div>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Type</th>
              <th>Residue</th>
              <th>Atoms</th>
              <th>Dist</th>
            </tr>
          </thead>
          <tbody id="interactionTable">
            <tr><td colspan="4" class="empty-msg">Upload receptor (.pdb/.pdbqt) and Vina poses (.pdbqt) to inspect 3D interactions.</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</div>

<script>
  let viewer = null;
  let recText = "";
  let recFmt = "pdb";
  let recAtoms = [];
  let poseModels = [];
  let detectedPockets = [];
  let dragMode = false;
  let isDraggingLigand = false;
  let lastPointer = { x: 0, y: 0 };
  let isTall = false;

  function initViewer() {
    const el = document.getElementById("glviewer");
    viewer = $3Dmol.createViewer(el, { backgroundColor: "#0b1120" });
    viewer.resize();
    viewer.render();
  }

  function parseAtoms(text) {
    const atoms = [];
    const lines = text.split(/\r?\n/);
    for (const line of lines) {
      if (line.startsWith("ATOM") || line.startsWith("HETATM")) {
        const record = line.slice(0, 6).trim();
        const name = line.slice(12, 16).trim();
        const resn = line.slice(17, 20).trim();
        const chain = line.slice(21, 22).trim() || "A";
        const resi = line.slice(22, 26).trim();
        const x = parseFloat(line.slice(30, 38));
        const y = parseFloat(line.slice(38, 46));
        const z = parseFloat(line.slice(46, 54));
        if (isNaN(x) || isNaN(y) || isNaN(z)) continue;
        const adType = line.length >= 78 ? line.slice(76, 79).trim() : "";
        const elem = adType || name.replace(/[^A-Za-z]/g, "").slice(0, 2);
        atoms.push({ record, name, resn, chain, resi, x, y, z, type: elem.toUpperCase() });
      }
    }
    return atoms;
  }

  function computeBindingPockets(atoms) {
    const heavy = atoms.filter(a => a.type !== "H" && a.type !== "HD" && a.resn !== "HOH" && a.record === "ATOM");
    const proteinAtoms = heavy.length ? heavy : atoms.filter(a => a.type !== "H" && a.type !== "HD" && a.resn !== "HOH");
    if (!proteinAtoms.length) return [];

    let minX = Infinity, minY = Infinity, minZ = Infinity;
    let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
    for (const a of proteinAtoms) {
      if (a.x < minX) minX = a.x; if (a.x > maxX) maxX = a.x;
      if (a.y < minY) minY = a.y; if (a.y > maxY) maxY = a.y;
      if (a.z < minZ) minZ = a.z; if (a.z > maxZ) maxZ = a.z;
    }

    const step = 2.0;
    const nx = Math.ceil((maxX - minX) / step) + 1;
    const ny = Math.ceil((maxY - minY) / step) + 1;
    const nz = Math.ceil((maxZ - minZ) / step) + 1;

    const dirs = [
      [1,0,0], [-1,0,0], [0,1,0], [0,-1,0], [0,0,1], [0,0,-1],
      [0.577,0.577,0.577], [-0.577,0.577,0.577], [0.577,-0.577,0.577], [-0.577,-0.577,0.577],
      [0.577,0.577,-0.577], [-0.577,0.577,-0.577], [0.577,-0.577,-0.577], [-0.577,-0.577,-0.577]
    ];

    const pocketPoints = [];
    for (let ix = 1; ix < nx - 1; ix++) {
      const gx = minX + ix * step;
      for (let iy = 1; iy < ny - 1; iy++) {
        const gy = minY + iy * step;
        for (let iz = 1; iz < nz - 1; iz++) {
          const gz = minZ + iz * step;

          const local = [];
          let clash = false;
          for (const a of proteinAtoms) {
            const dx = a.x - gx, dy = a.y - gy, dz = a.z - gz;
            const d2 = dx * dx + dy * dy + dz * dz;
            if (d2 < 9.61) {
              clash = true;
              break;
            }
            if (d2 < 121.0) {
              local.push({ dx, dy, dz, d: Math.sqrt(d2), atom: a });
            }
          }
          if (clash || local.length < 8) continue;

          let hits = 0;
          for (const [ux, uy, uz] of dirs) {
            for (const item of local) {
              const proj = item.dx * ux + item.dy * uy + item.dz * uz;
              if (proj > 2.5 && proj < 10.5) {
                const perp2 = item.d * item.d - proj * proj;
                if (perp2 < 6.25) {
                  hits++;
                  break;
                }
              }
            }
          }

          if (hits >= 10) {
            pocketPoints.push({ x: gx, y: gy, z: gz, hits, visited: false });
          }
        }
      }
    }

    const clusters = [];
    for (let i = 0; i < pocketPoints.length; i++) {
      if (pocketPoints[i].visited) continue;
      const queue = [pocketPoints[i]];
      pocketPoints[i].visited = true;
      const cluster = [];

      while (queue.length) {
        const curr = queue.shift();
        cluster.push(curr);
        for (let j = 0; j < pocketPoints.length; j++) {
          if (pocketPoints[j].visited) continue;
          const dx = curr.x - pocketPoints[j].x;
          const dy = curr.y - pocketPoints[j].y;
          const dz = curr.z - pocketPoints[j].z;
          if (dx * dx + dy * dy + dz * dz <= 8.5) {
            pocketPoints[j].visited = true;
            queue.push(pocketPoints[j]);
          }
        }
      }

      if (cluster.length >= 4) {
        let sx = 0, sy = 0, sz = 0, totalHits = 0;
        let cMinX = Infinity, cMinY = Infinity, cMinZ = Infinity;
        let cMaxX = -Infinity, cMaxY = -Infinity, cMaxZ = -Infinity;

        for (const p of cluster) {
          sx += p.x; sy += p.y; sz += p.z;
          totalHits += p.hits;
          if (p.x < cMinX) cMinX = p.x; if (p.x > cMaxX) cMaxX = p.x;
          if (p.y < cMinY) cMinY = p.y; if (p.y > cMaxY) cMaxY = p.y;
          if (p.z < cMinZ) cMinZ = p.z; if (p.z > cMaxZ) cMaxZ = p.z;
        }

        const cx = sx / cluster.length;
        const cy = sy / cluster.length;
        const cz = sz / cluster.length;
        const volume = Math.round(cluster.length * (step ** 3));

        const resSet = new Map();
        for (const p of cluster) {
          for (const a of proteinAtoms) {
            const dx = a.x - p.x, dy = a.y - p.y, dz = a.z - p.z;
            if (dx * dx + dy * dy + dz * dz <= 20.25) {
              const key = `${a.resn}${a.resi}:${a.chain}`;
              resSet.set(key, { resn: a.resn, resi: a.resi, chain: a.chain, label: key });
            }
          }
        }

        clusters.push({
          center: { x: +cx.toFixed(2), y: +cy.toFixed(2), z: +cz.toFixed(2) },
          boxSize: {
            x: Math.max(14, Math.ceil((cMaxX - cMinX) + 8)),
            y: Math.max(14, Math.ceil((cMaxY - cMinY) + 8)),
            z: Math.max(14, Math.ceil((cMaxZ - cMinZ) + 8))
          },
          volume,
          score: +(volume * (totalHits / cluster.length)).toFixed(0),
          points: cluster,
          residues: Array.from(resSet.values())
        });
      }
    }

    return clusters.sort((a, b) => b.volume - a.volume).slice(0, 5);
  }

  function translatePdbText(text, dx, dy, dz) {
    return text.split(/\r?\n/).map(line => {
      if (line.startsWith("ATOM") || line.startsWith("HETATM")) {
        const x = parseFloat(line.slice(30, 38));
        const y = parseFloat(line.slice(38, 46));
        const z = parseFloat(line.slice(46, 54));
        if (isNaN(x) || isNaN(y) || isNaN(z)) return line;
        const nx = (x + dx).toFixed(3).padStart(8, " ");
        const ny = (y + dy).toFixed(3).padStart(8, " ");
        const nz = (z + dz).toFixed(3).padStart(8, " ");
        return line.slice(0, 30) + nx + ny + nz + line.slice(54);
      }
      return line;
    }).join("\n");
  }

  function splitModels(text) {
    const rawBlocks = text.split("ENDMDL");
    const models = [];
    for (const block of rawBlocks) {
      if (block.includes("ATOM") || block.includes("HETATM")) {
        let affinity = "N/A";
        for (const line of block.split(/\r?\n/)) {
          if (line.includes("VINA RESULT:")) {
            const parts = line.trim().split(/\s+/);
            if (parts.length >= 4) affinity = parts[3] + " kcal/mol";
            break;
          }
        }
        const fullBlock = block + "\nENDMDL\n";
        models.push({ originalPdbqt: fullBlock, pdbqt: fullBlock, affinity });
      }
    }
    return models.length ? models : [{ originalPdbqt: text, pdbqt: text, affinity: "Single Pose" }];
  }

  function detectInteractions(rec, lig) {
    const hbondTypes = new Set(["N", "NA", "O", "OA", "S", "SA"]);
    const hydroTypes = new Set(["C", "A"]);
    const chargedRes = new Set(["ARG", "LYS", "HIS", "ASP", "GLU"]);
    const chargedAtoms = new Set(["NZ", "NH1", "NH2", "OD1", "OD2", "OE1", "OE2"]);

    const contacts = [];
    for (const r of rec) {
      if (r.type === "H" || r.type === "HD" || r.resn === "HOH") continue;
      for (const l of lig) {
        if (l.type === "H" || l.type === "HD") continue;
        const dx = r.x - l.x, dy = r.y - l.y, dz = r.z - l.z;
        if (Math.abs(dx) > 4.2 || Math.abs(dy) > 4.2 || Math.abs(dz) > 4.2) continue;
        const d = Math.sqrt(dx * dx + dy * dy + dz * dz);
        if (d > 4.0) continue;

        let type = null, color = null, badgeBg = null;
        if (d < 2.2) {
          type = "Steric Clash"; color = "#f87171"; badgeBg = "#f87171";
        } else if (chargedRes.has(r.resn) && chargedAtoms.has(r.name) && hbondTypes.has(l.type)) {
          type = "Salt Bridge"; color = "#fb923c"; badgeBg = "#fb923c";
        } else if (d <= 3.5 && hbondTypes.has(r.type) && hbondTypes.has(l.type)) {
          type = "Hydrogen Bond"; color = "#00e5ff"; badgeBg = "#00e5ff";
        } else if (r.type === "A" && l.type === "A") {
          type = "Pi-Pi Aromatic"; color = "#c084fc"; badgeBg = "#c084fc";
        } else if (hydroTypes.has(r.type) && hydroTypes.has(l.type)) {
          type = "Hydrophobic"; color = "#a3e635"; badgeBg = "#a3e635";
        }

        if (type) {
          contacts.push({
            type, color, badgeBg,
            resLabel: `${r.resn}${r.resi}:${r.chain}`,
            resi: r.resi, chain: r.chain,
            recAtom: r.name, ligAtom: l.name,
            dist: d.toFixed(2),
            rPos: { x: r.x, y: r.y, z: r.z },
            lPos: { x: l.x, y: l.y, z: l.z }
          });
        }
      }
    }
    return contacts.sort((a, b) => parseFloat(a.dist) - parseFloat(b.dist));
  }

  function updatePocketOverlay() {
    const pIdx = parseInt(document.getElementById("pocketSelect").value, 10);
    const infoEl = document.getElementById("pocketInfo");
    const showBox = document.getElementById("chkPocketBox").checked;
    const showSurface = document.getElementById("chkSurface").checked;

    if (pIdx < 0 || !detectedPockets[pIdx]) {
      if (detectedPockets.length === 0 && recText) {
        infoEl.innerHTML = `Click <b>🔍 Find Pockets</b> to scan for binding cavities.`;
      }
      return;
    }

    const p = detectedPockets[pIdx];
    const resNames = p.residues.slice(0, 14).map(r => r.label).join(", ") + (p.residues.length > 14 ? "..." : "");
    infoEl.innerHTML = `
      <div><strong>Pocket ${pIdx + 1}</strong> &bull; Est. Volume: <strong>${p.volume} &Aring;&sup3;</strong></div>
      <code>center_x = ${p.center.x}<br>center_y = ${p.center.y}<br>center_z = ${p.center.z}<br>size_x = ${p.boxSize.x} | size_y = ${p.boxSize.y} | size_z = ${p.boxSize.z}</code>
      <div class="pocket-residues"><strong>Lining (${p.residues.length}):</strong> ${resNames || "N/A"}</div>
    `;

    if (!poseModels.length) {
      for (const r of p.residues) {
        viewer.addStyle({ model: 0, resi: r.resi, chain: r.chain }, { stick: { colorscheme: "cyanCarbon", radius: 0.14 } });
      }
      if (showSurface) {
        viewer.addSurface($3Dmol.SurfaceType.VDW, { opacity: 0.28, color: "#14b8a6" }, {
          model: 0,
          within: { distance: 5.5, sel: { x: p.center.x, y: p.center.y, z: p.center.z } }
        });
      }
    }

    if (showBox) {
      for (const pt of p.points) {
        viewer.addSphere({
          center: { x: pt.x, y: pt.y, z: pt.z },
          radius: 1.05,
          color: "#14b8a6",
          alpha: 0.25
        });
      }
      viewer.addBox({
        center: p.center,
        dimensions: { w: p.boxSize.x, h: p.boxSize.y, d: p.boxSize.z },
        color: "#2dd4bf",
        wireframe: true
      });
    }
  }

  function updateInteractionsOnly() {
    if (!viewer) return;
    viewer.removeAllShapes();
    viewer.removeAllLabels();
    viewer.removeAllSurfaces();
    viewer.setStyle({ model: 0 }, { cartoon: { color: "#64748b", opacity: 0.7 } });

    updatePocketOverlay();

    const tbody = document.getElementById("interactionTable");
    if (!poseModels.length) return;

    const idx = parseInt(document.getElementById("poseSelect").value, 10) || 0;
    const pose = poseModels[idx];
    const ligAtoms = parseAtoms(pose.pdbqt);
    const allContacts = detectInteractions(recAtoms, ligAtoms);

    const filters = {
      "Hydrogen Bond": document.getElementById("chkHbond").checked,
      "Salt Bridge": document.getElementById("chkSalt").checked,
      "Pi-Pi Aromatic": document.getElementById("chkPi").checked,
      "Hydrophobic": document.getElementById("chkHydro").checked,
      "Steric Clash": document.getElementById("chkClash").checked
    };
    const showLabels = document.getElementById("chkLabels").checked;
    const showDist = document.getElementById("chkDist").checked;
    const showSurface = document.getElementById("chkSurface").checked;

    const visibleContacts = allContacts.filter(c => filters[c.type]);
    const activeResidues = new Set();
    const labeledResidues = new Set();

    tbody.innerHTML = visibleContacts.length ? "" : `<tr><td colspan="4" class="empty-msg">No interactions match current filters.</td></tr>`;

    for (const c of visibleContacts) {
      activeResidues.add(`${c.resi}|${c.chain}`);

      viewer.addCylinder({
        start: c.rPos,
        end: c.lPos,
        radius: c.type === "Hydrophobic" ? 0.03 : 0.06,
        color: c.color,
        dashed: true
      });

      if (showDist && c.type !== "Hydrophobic") {
        viewer.addLabel(`${c.dist} Å`, {
          position: {
            x: (c.rPos.x + c.lPos.x) / 2,
            y: (c.rPos.y + c.lPos.y) / 2,
            z: (c.rPos.z + c.lPos.z) / 2
          },
          fontSize: 10, fontColor: c.color, backgroundColor: "#0f172a", backgroundOpacity: 0.75
        });
      }

      if (showLabels && !labeledResidues.has(c.resLabel)) {
        labeledResidues.add(c.resLabel);
        viewer.addLabel(c.resLabel, {
          position: c.rPos,
          fontSize: 11, fontColor: "#ffffff", backgroundColor: "#1e293b", backgroundOpacity: 0.85
        });
      }

      const row = document.createElement("tr");
      row.innerHTML = `
        <td><span class="badge" style="background:${c.badgeBg}">${c.type}</span></td>
        <td><strong>${c.resLabel}</strong></td>
        <td>${c.recAtom}&ndash;${c.ligAtom}</td>
        <td>${c.dist}</td>
      `;
      tbody.appendChild(row);
    }

    for (const key of activeResidues) {
      const [resi, chain] = key.split("|");
      viewer.addStyle({ model: 0, resi, chain }, { stick: { colorscheme: "whiteCarbon", radius: 0.15 } });
    }

    if (showSurface) {
      viewer.addSurface($3Dmol.SurfaceType.VDW, { opacity: 0.25, color: "#94a3b8" }, { model: 0, within: { distance: 6.0, sel: { model: 1 } } });
    }
  }

  function renderScene(recenter = false) {
    if (!viewer) initViewer();
    viewer.resize();
    viewer.removeAllModels();
    if (!recText) return;

    viewer.addModel(recText, recFmt);
    viewer.setStyle({ model: 0 }, { cartoon: { color: "#64748b", opacity: 0.7 } });

    if (!poseModels.length) {
      viewer.setStyle({ model: 0, hetflag: true, not: { resn: "HOH" } }, { stick: { colorscheme: "greenCarbon" } });
      updateInteractionsOnly();
      const pIdx = parseInt(document.getElementById("pocketSelect").value, 10);
      if (recenter) {
        if (pIdx >= 0 && detectedPockets[pIdx]) {
          viewer.zoomTo({ within: { distance: 10, sel: detectedPockets[pIdx].center } });
        } else {
          viewer.zoomTo();
        }
      }
      viewer.render();
      return;
    }

    const idx = parseInt(document.getElementById("poseSelect").value, 10) || 0;
    const pose = poseModels[idx];
    viewer.addModel(pose.pdbqt, "pdbqt");
    viewer.setStyle({ model: 1 }, {
      stick: { colorscheme: "yellowCarbon", radius: 0.22 },
      sphere: { scale: 0.24, colorscheme: "yellowCarbon" }
    });

    updateInteractionsOnly();
    if (recenter) viewer.zoomTo({ model: 1 });
    viewer.render();
  }

  function moveLigandByScreenDelta(dxPx, dyPx) {
    if (!poseModels.length || !viewer) return;
    const idx = parseInt(document.getElementById("poseSelect").value, 10) || 0;
    const pose = poseModels[idx];
    const ligModel = viewer.getModel(1);
    if (!ligModel) return;

    const view = viewer.getView();
    const zoom = Math.abs(view[3]) || 50;
    const qx = view[4], qy = view[5], qz = view[6], qw = view[7];
    const scale = Math.max(0.012, 1.8 / zoom);

    const rightX = (1 - 2 * (qy * qy + qz * qz)) * dxPx * scale;
    const rightY = (2 * (qx * qy - qw * qz)) * dxPx * scale;
    const rightZ = (2 * (qx * qz + qw * qy)) * dxPx * scale;

    const upX = (2 * (qx * qy + qw * qz)) * (-dyPx) * scale;
    const upY = (1 - 2 * (qx * qx + qz * qz)) * (-dyPx) * scale;
    const upZ = (2 * (qy * qz - qw * qx)) * (-dyPx) * scale;

    const wx = rightX + upX;
    const wy = rightY + upY;
    const wz = rightZ + upZ;

    const atoms = ligModel.selectedAtoms({});
    for (const a of atoms) {
      a.x += wx;
      a.y += wy;
      a.z += wz;
    }

    pose.pdbqt = translatePdbText(pose.pdbqt, wx, wy, wz);
    updateInteractionsOnly();
    viewer.render();
  }

  const viewerContainer = document.getElementById("viewer-container");

  function getClientXY(e) {
    if (e.touches && e.touches.length > 0) {
      return { x: e.touches[0].clientX, y: e.touches[0].clientY };
    }
    return { x: e.clientX, y: e.clientY };
  }

  function onDragStart(e) {
    if (!poseModels.length) return;
    if (dragMode || e.shiftKey) {
      isDraggingLigand = true;
      lastPointer = getClientXY(e);
      viewerContainer.style.cursor = "grabbing";
      e.stopImmediatePropagation();
      e.preventDefault();
    }
  }

  function onDragMove(e) {
    if (!isDraggingLigand) return;
    const pos = getClientXY(e);
    const dx = pos.x - lastPointer.x;
    const dy = pos.y - lastPointer.y;
    lastPointer = pos;
    moveLigandByScreenDelta(dx, dy);
    e.stopImmediatePropagation();
    e.preventDefault();
  }

  function onDragEnd(e) {
    if (isDraggingLigand) {
      isDraggingLigand = false;
      viewerContainer.style.cursor = dragMode ? "grab" : "default";
      e.stopImmediatePropagation();
    }
  }

  viewerContainer.addEventListener("pointerdown", onDragStart, true);
  window.addEventListener("pointermove", onDragMove, true);
  window.addEventListener("pointerup", onDragEnd, true);

  viewerContainer.addEventListener("mousedown", onDragStart, true);
  window.addEventListener("mousemove", onDragMove, true);
  window.addEventListener("mouseup", onDragEnd, true);

  viewerContainer.addEventListener("touchstart", onDragStart, { capture: true, passive: false });
  window.addEventListener("touchmove", onDragMove, { capture: true, passive: false });
  window.addEventListener("touchend", onDragEnd, true);

  document.getElementById("findPocketBtn").addEventListener("click", () => {
    if (!recAtoms.length) return;
    const btn = document.getElementById("findPocketBtn");
    btn.textContent = "Scanning...";
    setTimeout(() => {
      detectedPockets = computeBindingPockets(recAtoms);
      const pSel = document.getElementById("pocketSelect");
      pSel.innerHTML = "";
      if (!detectedPockets.length) {
        pSel.innerHTML = `<option value="-1">No Pockets Found</option>`;
        pSel.disabled = true;
        document.getElementById("pocketInfo").innerHTML = "No deep enclosed cavities detected in this structure.";
      } else {
        detectedPockets.forEach((p, i) => {
          const opt = document.createElement("option");
          opt.value = i;
          opt.textContent = `Pocket ${i + 1} (${p.volume} Å³)`;
          pSel.appendChild(opt);
        });
        pSel.disabled = false;
      }
      btn.textContent = "🔍 Find Pockets";
      renderScene(true);
    }, 30);
  });

  document.getElementById("pocketSelect").addEventListener("change", () => renderScene(true));

  document.getElementById("dragModeBtn").addEventListener("click", () => {
    dragMode = !dragMode;
    const btn = document.getElementById("dragModeBtn");
    btn.textContent = dragMode ? "✋ Move Ligand: ON" : "✋ Move Ligand: OFF";
    btn.classList.toggle("active-drag", dragMode);
    viewerContainer.style.cursor = dragMode ? "grab" : "default";
  });

  document.getElementById("resetPoseBtn").addEventListener("click", () => {
    if (!poseModels.length) return;
    const idx = parseInt(document.getElementById("poseSelect").value, 10) || 0;
    poseModels[idx].pdbqt = poseModels[idx].originalPdbqt;
    renderScene(true);
  });

  document.getElementById("sizeBtn").addEventListener("click", () => {
    isTall = !isTall;
    const wrap = document.getElementById("app-wrapper");
    wrap.style.height = isTall ? "1300px" : "920px";
    document.getElementById("sizeBtn").textContent = isTall ? "↕ Normal" : "↕ Taller";
    setTimeout(() => {
      if (viewer) {
        viewer.resize();
        viewer.render();
      }
    }, 50);
  });

  window.addEventListener("resize", () => {
    if (viewer) {
      viewer.resize();
      viewer.render();
    }
  });

  document.getElementById("recFile").addEventListener("change", e => {
    const file = e.target.files[0];
    if (!file) return;
    recFmt = file.name.toLowerCase().endsWith(".pdbqt") ? "pdbqt" : "pdb";
    const reader = new FileReader();
    reader.onload = ev => {
      recText = ev.target.result;
      recAtoms = parseAtoms(recText);
      detectedPockets = [];
      const pSel = document.getElementById("pocketSelect");
      pSel.innerHTML = `<option value="-1">Click Find Pockets</option>`;
      pSel.disabled = true;
      document.getElementById("findPocketBtn").disabled = false;
      document.getElementById("snapBtn").disabled = false;
      renderScene(true);
    };
    reader.readAsText(file);
  });

  document.getElementById("ligFile").addEventListener("change", e => {
    const file = e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = ev => {
      poseModels = splitModels(ev.target.result);
      const sel = document.getElementById("poseSelect");
      sel.innerHTML = "";
      poseModels.forEach((m, i) => {
        const opt = document.createElement("option");
        opt.value = i;
        opt.textContent = `Mode ${i + 1} (${m.affinity})`;
        sel.appendChild(opt);
      });
      sel.disabled = false;
      document.getElementById("dragModeBtn").disabled = false;
      document.getElementById("resetPoseBtn").disabled = false;
      document.getElementById("zoomBtn").disabled = false;
      document.getElementById("snapBtn").disabled = false;
      renderScene(true);
    };
    reader.readAsText(file);
  });

  document.getElementById("poseSelect").addEventListener("change", () => renderScene(true));
  document.getElementById("zoomBtn").addEventListener("click", () => { if (viewer) { viewer.zoomTo({ model: 1 }); viewer.render(); } });
  document.getElementById("snapBtn").addEventListener("click", () => {
    if (!viewer) return;
    const link = document.createElement("a");
    link.download = "vina_docking_pose.png";
    link.href = viewer.pngURI();
    link.click();
  });

  document.querySelectorAll(".toggles input").forEach(cb => cb.addEventListener("change", () => renderScene(false)));

  setTimeout(initViewer, 100);
</script>
</body>
</html>"""

# Render the HTML component inside Streamlit
components.html(html_code, height=960, scrolling=True)
