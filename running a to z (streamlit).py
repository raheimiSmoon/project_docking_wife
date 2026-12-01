import os
import subprocess
import tempfile
import numpy as np
import py3Dmol
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="AutoDock Vina & 3Dmol Workbench", layout="wide")

# Initialize persistent session state
defaults = {
    "rec_name": None,
    "rec_data": None,
    "rec_fmt": "pdb",
    "lig_name": None,
    "lig_bytes": None,
    "models": [],
    "rec_pdbqt_data": None,
    "docked_pdbqt_data": None,
    "vina_log": "",
    "target_res": None,
    "res_msg": "Leave blank to use whole-protein geometric center.",
    "bounds_min": [-100.0, -100.0, -100.0],
    "bounds_max": [100.0, 100.0, 100.0],
    "cx": 0.0,
    "cy": 0.0,
    "cz": 0.0,
    "sx": 20.0,
    "sy": 20.0,
    "sz": 20.0,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def compute_center_from_pdb(text, resn="", resi="", chain=""):
    """Computes centroid for a specific residue, or falls back to whole protein."""
    resn = resn.strip().upper()
    resi = resi.strip()
    chain = chain.strip().upper()

    all_coords = []
    res_coords = []

    for line in text.splitlines():
        if line.startswith(("ATOM", "HETATM")):
            try:
                x = float(line[30:38])
                y = float(line[38:46])
                z = float(line[46:54])
                all_coords.append([x, y, z])

                if resn or resi:
                    line_resn = line[17:20].strip().upper()
                    line_chain = line[21:22].strip().upper()
                    line_resi = line[22:26].strip()

                    match_name = (not resn) or (line_resn == resn)
                    match_num = (not resi) or (line_resi == resi)
                    match_chain = (not chain) or (line_chain == chain)

                    if match_name and match_num and match_chain:
                        res_coords.append([x, y, z])
            except ValueError:
                continue

    if not all_coords:
        return None, None, "No atomic coordinates found in receptor."

    all_arr = np.array(all_coords)
    bounds = (all_arr.min(axis=0) - 15.0, all_arr.max(axis=0) + 15.0)

    if resn or resi:
        if res_coords:
            center = np.array(res_coords).mean(axis=0)
            label = f"{resn or 'Any'} {resi or 'Any'}" + (f" (Chain {chain})" if chain else "")
            return bounds, center, f"Centered on residue: **{label}** ({len(res_coords)} atoms)"
        else:
            center = all_arr.mean(axis=0)
            return bounds, center, "Residue not found. Reverted to whole-protein center."

    return bounds, all_arr.mean(axis=0), "Centered on whole-protein geometric mean."


def apply_center_selection(resn="", resi="", chain=""):
    if not st.session_state.rec_data:
        st.session_state.res_msg = "Upload a receptor first."
        return

    bounds, center, msg = compute_center_from_pdb(st.session_state.rec_data, resn, resi, chain)
    st.session_state.res_msg = msg

    if bounds is not None and center is not None:
        min_c, max_c = bounds
        st.session_state.bounds_min = [round(float(v), 1) for v in min_c]
        st.session_state.bounds_max = [round(float(v), 1) for v in max_c]
        st.session_state.cx = round(float(center[0]), 1)
        st.session_state.cy = round(float(center[1]), 1)
        st.session_state.cz = round(float(center[2]), 1)

        if (resn or resi) and "Centered on residue" in msg:
            st.session_state.target_res = (resn.strip().upper(), resi.strip(), chain.strip().upper())
        else:
            st.session_state.target_res = None


def build_config_text(rec_file, lig_file, exhaustiveness):
    return (
        f"receptor = {rec_file}\n"
        f"ligand = {lig_file}\n\n"
        f"center_x = {st.session_state.cx:.2f}\n"
        f"center_y = {st.session_state.cy:.2f}\n"
        f"center_z = {st.session_state.cz:.2f}\n\n"
        f"size_x = {st.session_state.sx:.2f}\n"
        f"size_y = {st.session_state.sy:.2f}\n"
        f"size_z = {st.session_state.sz:.2f}\n\n"
        f"exhaustiveness = {exhaustiveness}\n"
    )


def run_vina_docking(exhaustiveness):
    with tempfile.TemporaryDirectory() as tmpdir:
        rec_path = os.path.join(tmpdir, st.session_state.rec_name)
        with open(rec_path, "w", encoding="utf-8") as f:
            f.write(st.session_state.rec_data)

        lig_path = os.path.join(tmpdir, st.session_state.lig_name)
        with open(lig_path, "wb") as f:
            f.write(st.session_state.lig_bytes)

        logs = []

        # Prepare receptor with OpenBabel if needed
        if not rec_path.lower().endswith(".pdbqt"):
            rec_pdbqt = os.path.join(tmpdir, "receptor_prep.pdbqt")
            logs.append(f"Converting {st.session_state.rec_name} -> receptor_prep.pdbqt...")
            res_r = subprocess.run(
                ["obabel", rec_path, "-xr", "-xh", "--partialcharge", "gasteiger", "-O", rec_pdbqt],
                capture_output=True, text=True
            )
            if res_r.returncode != 0:
                st.session_state.vina_log = "\n".join(logs) + "\nReceptor Prep Error:\n" + res_r.stderr
                return
        else:
            rec_pdbqt = rec_path

        # Prepare ligand with OpenBabel if needed
        if not lig_path.lower().endswith(".pdbqt"):
            lig_pdbqt = os.path.join(tmpdir, "ligand_prep.pdbqt")
            logs.append(f"Converting {st.session_state.lig_name} -> ligand_prep.pdbqt...")
            res_l = subprocess.run(
                ["obabel", lig_path, "--gen3d", "-xh", "--partialcharge", "gasteiger", "-O", lig_pdbqt],
                capture_output=True, text=True
            )
            if res_l.returncode != 0:
                st.session_state.vina_log = "\n".join(logs) + "\nLigand Prep Error:\n" + res_l.stderr
                return
        else:
            lig_pdbqt = lig_path

        cfg_path = os.path.join(tmpdir, "config.txt")
        with open(cfg_path, "w") as f:
            f.write(build_config_text(rec_pdbqt, lig_pdbqt, exhaustiveness))

        out_file = os.path.join(tmpdir, "docked_poses.pdbqt")
        logs.append("Running AutoDock Vina...")
        res = subprocess.run(
            ["vina", "--receptor", rec_pdbqt, "--ligand", lig_pdbqt, "--config", cfg_path, "--out", out_file],
            capture_output=True, text=True
        )
        logs.append(res.stdout)

        if res.returncode != 0 or not os.path.exists(out_file):
            logs.append("Vina Error:\n" + res.stderr)
            st.session_state.vina_log = "\n".join(logs)
            return

        with open(out_file, "r", encoding="utf-8", errors="ignore") as f:
            docked_raw = f.read()

        with open(rec_pdbqt, "r", encoding="utf-8", errors="ignore") as f:
            rec_pdbqt_raw = f.read()

        models = [m + "ENDMDL\n" for m in docked_raw.split("ENDMDL") if "ATOM" in m or "HETATM" in m]

        st.session_state.models = models
        st.session_state.rec_pdbqt_data = rec_pdbqt_raw
        st.session_state.docked_pdbqt_data = docked_raw
        st.session_state.vina_log = "\n".join(logs)


# --- UI LAYOUT ---
st.title("AutoDock Vina & 3Dmol Docking Workbench")

col_left, col_right = st.columns([1, 2], gap="large")

with col_left:
    st.subheader("1. Upload Structures")
    rec_up = st.file_uploader("Receptor (.pdb / .pdbqt)", type=["pdb", "pdbqt"])
    if rec_up is not None and rec_up.name != st.session_state.rec_name:
        st.session_state.rec_name = rec_up.name
        st.session_state.rec_data = rec_up.getvalue().decode("utf-8", errors="ignore")
        st.session_state.rec_fmt = "pdbqt" if rec_up.name.lower().endswith(".pdbqt") else "pdb"
        st.session_state.models = []
        st.session_state.docked_pdbqt_data = None
        apply_center_selection()

    lig_up = st.file_uploader("Ligand (.sdf / .pdbqt / .mol2 / .pdb)", type=["sdf", "pdbqt", "mol2", "pdb"])
    if lig_up is not None and lig_up.name != st.session_state.lig_name:
        st.session_state.lig_name = lig_up.name
        st.session_state.lig_bytes = lig_up.getvalue()

    st.divider()
    st.subheader("2. Grid Box & Residue Centering")
    r_col1, r_col2, r_col3 = st.columns(3)
    res_name = r_col1.text_input("Res Name", placeholder="e.g. ASP")
    res_num = r_col2.text_input("Res Num", placeholder="e.g. 142")
    res_chain = r_col3.text_input("Chain", placeholder="e.g. A")

    if st.button("Center on Residue", use_container_width=True):
        apply_center_selection(res_name, res_num, res_chain)

    st.caption(st.session_state.res_msg)

    b_min = st.session_state.bounds_min
    b_max = st.session_state.bounds_max

    st.session_state.cx = st.slider("Center X (Å)", b_min[0], b_max[0], float(st.session_state.cx), 0.5)
    st.session_state.cy = st.slider("Center Y (Å)", b_min[1], b_max[1], float(st.session_state.cy), 0.5)
    st.session_state.cz = st.slider("Center Z (Å)", b_min[2], b_max[2], float(st.session_state.cz), 0.5)

    s_col1, s_col2, s_col3 = st.columns(3)
    st.session_state.sx = s_col1.number_input("Size X", 4.0, 60.0, float(st.session_state.sx), 1.0)
    st.session_state.sy = s_col2.number_input("Size Y", 4.0, 60.0, float(st.session_state.sy), 1.0)
    st.session_state.sz = s_col3.number_input("Size Z", 4.0, 60.0, float(st.session_state.sz), 1.0)

    exhaustiveness = st.slider("Exhaustiveness", 1, 32, 8, 1)

    st.divider()
    st.subheader("3. Run & Export")
    btn_c1, btn_c2 = st.columns(2)
    cfg_text = build_config_text(
        st.session_state.rec_name or "receptor.pdbqt",
        st.session_state.lig_name or "ligand.pdbqt",
        exhaustiveness,
    )
    btn_c1.download_button("Save config.txt", data=cfg_text, file_name="config.txt", use_container_width=True)

    if btn_c2.button("Run AutoDock Vina", type="primary", use_container_width=True):
        if not st.session_state.rec_data or not st.session_state.lig_bytes:
            st.error("Upload both a receptor and a ligand file first.")
        else:
            with st.spinner("Preparing files & running AutoDock Vina..."):
                run_vina_docking(exhaustiveness)

    if st.session_state.docked_pdbqt_data:
        st.download_button(
            "Download Docked Poses (.pdbqt)",
            data=st.session_state.docked_pdbqt_data,
            file_name="docked_poses.pdbqt",
            use_container_width=True,
        )

with col_right:
    st.subheader("3D Molecular Viewer")

    if st.session_state.models:
        pose_num = st.slider("Docked Pose", 1, len(st.session_state.models), 1, 1)
        idx = pose_num - 1
        affinity = "N/A"
        for line in st.session_state.models[idx].splitlines():
            if "VINA RESULT:" in line:
                parts = line.split()
                if len(parts) >= 4:
                    affinity = parts[3] + " kcal/mol"
                break
        st.info(f"**Mode {pose_num} / {len(st.session_state.models)}** | Binding Affinity: **{affinity}**")

    if st.session_state.rec_data:
        view = py3Dmol.view(width=820, height=560)

        if st.session_state.models and st.session_state.rec_pdbqt_data:
            idx = pose_num - 1
            view.addModel(st.session_state.rec_pdbqt_data, "pdbqt")
            view.setStyle({"model": 0}, {"cartoon": {"color": "spectrum", "opacity": 0.85}})
            view.addModel(st.session_state.models[idx], "pdbqt")
            view.setStyle({"model": 1}, {"stick": {"colorscheme": "magentaCarbon", "radius": 0.25}})
            view.addStyle(
                {"model": 0, "within": {"distance": 5.0, "sel": {"model": 1}}},
                {"stick": {"colorscheme": "whiteCarbon", "radius": 0.12}},
            )
        else:
            view.addModel(st.session_state.rec_data, st.session_state.rec_fmt)
            view.setStyle({"cartoon": {"color": "spectrum"}})
            view.setStyle({"hetflag": True, "not": {"resn": "HOH"}}, {"stick": {"colorscheme": "greenCarbon"}})

            if st.session_state.target_res:
                resn, resi, chain = st.session_state.target_res
                sel = {}
                if resn:
                    sel["resn"] = resn
                if resi:
                    sel["resi"] = int(resi) if resi.isdigit() else resi
                if chain:
                    sel["chain"] = chain
                view.addStyle(sel, {"stick": {"colorscheme": "yellowCarbon", "radius": 0.3}})

        view.addBox({
            "center": {"x": st.session_state.cx, "y": st.session_state.cy, "z": st.session_state.cz},
            "dimensions": {"w": st.session_state.sx, "h": st.session_state.sy, "d": st.session_state.sz},
            "color": "red",
            "opacity": 0.35 if st.session_state.models else 0.5,
        })

        view.zoomTo()
        html_str = view._make_html()
        if st.session_state.models:
            html_str = html_str.replace("viewer.zoomTo();", "viewer.zoomTo({model: 1});")
        components.html(html_str, height=580)
    else:
        st.info("Upload a receptor file on the left to inspect the protein and configure the Vina grid box.")

    if st.session_state.vina_log:
        with st.expander("AutoDock Vina & OpenBabel Logs", expanded=True):
            st.code(st.session_state.vina_log, language="text")
