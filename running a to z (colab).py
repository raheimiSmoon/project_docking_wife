# 1. Enable Colab custom widgets & install dependencies
from google.colab import output, files
output.enable_custom_widget_manager()

!apt-get update -qq && apt-get install -y -qq autodock-vina openbabel
!pip install -q py3Dmol ipywidgets

import os
import subprocess
import numpy as np
import py3Dmol
import ipywidgets as widgets
from IPython.display import display, clear_output, HTML

state = {
    "rec_name": None,
    "rec_data": None,
    "rec_fmt": "pdb",
    "lig_name": None,
    "models": [],
    "rec_pdbqt_data": None,
    "target_res": None  # Stores (resn, resi, chain) when centered on a residue
}

# Reliable native Colab upload buttons
rec_btn = widgets.Button(description="1. Upload Receptor (.pdb/.pdbqt)", button_style="primary", icon="upload")
lig_btn = widgets.Button(description="2. Upload Ligand (.sdf/.pdbqt)", button_style="primary", icon="upload")
upload_status = widgets.Output()

# Optional Residue Centering Controls
res_name_input = widgets.Text(placeholder="e.g. ASP", description="Res Name:", layout=widgets.Layout(width="180px"))
res_num_input = widgets.Text(placeholder="e.g. 142", description="Res Num:", layout=widgets.Layout(width="170px"))
res_chain_input = widgets.Text(placeholder="Optional (e.g. A)", description="Chain:", layout=widgets.Layout(width="190px"))
center_res_btn = widgets.Button(description="Center on Residue", button_style="warning", icon="crosshairs")
res_status = widgets.HTML(value="<i>Leave blank to use whole-protein geometric center.</i>")

cx = widgets.FloatSlider(value=0.0, min=-100.0, max=100.0, step=0.5, description="Center X:")
cy = widgets.FloatSlider(value=0.0, min=-100.0, max=100.0, step=0.5, description="Center Y:")
cz = widgets.FloatSlider(value=0.0, min=-100.0, max=100.0, step=0.5, description="Center Z:")

sx = widgets.FloatSlider(value=20.0, min=4.0, max=60.0, step=1.0, description="Size X:")
sy = widgets.FloatSlider(value=20.0, min=4.0, max=60.0, step=1.0, description="Size Y:")
sz = widgets.FloatSlider(value=20.0, min=4.0, max=60.0, step=1.0, description="Size Z:")
exhaustiveness = widgets.IntSlider(value=8, min=1, max=32, step=1, description="Exhaustiveness:")

export_btn = widgets.Button(description="Save config.txt", button_style="info", icon="save")
dock_btn = widgets.Button(description="Run AutoDock Vina", button_style="success", icon="play")
dl_poses_btn = widgets.Button(description="Download Docked Poses", button_style="warning", icon="download", disabled=True)
pose_slider = widgets.IntSlider(value=1, min=1, max=1, step=1, description="Docked Pose:", disabled=True)

log_out = widgets.Output()
viewer_out = widgets.Output()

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
            return bounds, center, f"<span style='color:green'>Centered on residue: <b>{label}</b> ({len(res_coords)} atoms)</span>"
        else:
            center = all_arr.mean(axis=0)
            return bounds, center, "<span style='color:red'>Residue not found. Reverted to whole-protein center.</span>"

    return bounds, all_arr.mean(axis=0), "<i>Centered on whole-protein geometric mean.</i>"

def apply_center_selection(b=None):
    if not state["rec_data"]:
        res_status.value = "<span style='color:orange'>Upload a receptor first.</span>"
        return

    resn = res_name_input.value.strip().upper()
    resi = res_num_input.value.strip()
    chain = res_chain_input.value.strip().upper()

    bounds, center, msg = compute_center_from_pdb(state["rec_data"], resn, resi, chain)
    res_status.value = msg

    if bounds is not None and center is not None:
        min_c, max_c = bounds
        for s, lo, hi, val in zip([cx, cy, cz], min_c, max_c, center):
            s.min, s.max, s.value = round(float(lo), 1), round(float(hi), 1), round(float(val), 1)

        if (resn or resi) and "Centered on residue" in msg:
            state["target_res"] = (resn, resi, chain)
        else:
            state["target_res"] = None

    render_viewer()

def render_viewer(change=None):
    if not state["rec_data"]:
        return
    with viewer_out:
        clear_output(wait=True)
        view = py3Dmol.view(width=850, height=520)

        if state["models"] and state["rec_pdbqt_data"]:
            idx = pose_slider.value - 1
            affinity = "N/A"
            for line in state["models"][idx].splitlines():
                if "VINA RESULT:" in line:
                    affinity = line.split()[3] + " kcal/mol"
                    break
            print(f"Mode {pose_slider.value}/{len(state['models'])} | Affinity: {affinity}")

            view.addModel(state["rec_pdbqt_data"], "pdbqt")
            view.setStyle({"model": 0}, {"cartoon": {"color": "spectrum", "opacity": 0.85}})
            view.addModel(state["models"][idx], "pdbqt")
            view.setStyle({"model": 1}, {"stick": {"colorscheme": "magentaCarbon", "radius": 0.25}})
            view.addStyle({"model": 0, "within": {"distance": 5.0, "sel": {"model": 1}}}, {"stick": {"colorscheme": "whiteCarbon", "radius": 0.12}})
        else:
            view.addModel(state["rec_data"], state["rec_fmt"])
            view.setStyle({"cartoon": {"color": "spectrum"}})
            view.setStyle({"hetflag": True, "not": {"resn": "HOH"}}, {"stick": {"colorscheme": "greenCarbon"}})

            # Highlight target residue in yellow sticks if specified
            if state["target_res"]:
                resn, resi, chain = state["target_res"]
                sel = {}
                if resn: sel["resn"] = resn
                if resi: sel["resi"] = int(resi) if resi.isdigit() else resi
                if chain: sel["chain"] = chain
                view.addStyle(sel, {"stick": {"colorscheme": "yellowCarbon", "radius": 0.3}})

        view.addBox({
            "center": {"x": cx.value, "y": cy.value, "z": cz.value},
            "dimensions": {"w": sx.value, "h": sy.value, "d": sz.value},
            "color": "red",
            "opacity": 0.35 if state["models"] else 0.5
        })

        view.zoomTo() if not state["models"] else view.zoomTo({"model": 1})
        display(HTML(view._make_html()))

def on_rec_click(b):
    with upload_status:
        clear_output()
        uploaded = files.upload()
        if not uploaded:
            return
        fname = next(iter(uploaded.keys()))
        text = uploaded[fname].decode("utf-8", errors="ignore")
        state["rec_name"] = fname
        state["rec_data"] = text
        state["rec_fmt"] = "pdbqt" if fname.lower().endswith(".pdbqt") else "pdb"
        state["models"] = []
        pose_slider.disabled = True
        dl_poses_btn.disabled = True

        clear_output()
        print(f"Receptor loaded: {fname} | Ligand loaded: {state['lig_name'] or 'None yet'}")

    # Automatically applies either typed residue or default whole-protein center
    apply_center_selection()

def on_lig_click(b):
    with upload_status:
        clear_output()
        uploaded = files.upload()
        if not uploaded:
            return
        fname = next(iter(uploaded.keys()))
        state["lig_name"] = fname
        clear_output()
        print(f"Receptor loaded: {state['rec_name'] or 'None yet'} | Ligand loaded: {fname}")

def write_config(rec_file, lig_file):
    cfg = (
        f"receptor = {rec_file}\nligand = {lig_file}\n\n"
        f"center_x = {cx.value:.2f}\ncenter_y = {cy.value:.2f}\ncenter_z = {cz.value:.2f}\n\n"
        f"size_x = {sx.value:.2f}\nsize_y = {sy.value:.2f}\nsize_z = {sz.value:.2f}\n\n"
        f"exhaustiveness = {exhaustiveness.value}\n"
    )
    with open("config.txt", "w") as f:
        f.write(cfg)
    return cfg

def on_export_click(b):
    cfg = write_config(state["rec_name"] or "receptor.pdbqt", state["lig_name"] or "ligand.pdbqt")
    with log_out:
        clear_output()
        print("Saved config.txt:\n" + cfg)
    files.download("config.txt")

def on_dock_click(b):
    with log_out:
        clear_output()
        if not state["rec_name"] or not state["lig_name"]:
            print("Please upload BOTH a receptor file and a ligand file first.")
            return

        rec_in = state["rec_name"]
        if not rec_in.lower().endswith(".pdbqt"):
            rec_pdbqt = os.path.splitext(rec_in)[0] + "_prep.pdbqt"
            print(f"Converting {rec_in} -> {rec_pdbqt}...")
            subprocess.run(["obabel", rec_in, "-xr", "-xh", "--partialcharge", "gasteiger", "-O", rec_pdbqt], check=True)
        else:
            rec_pdbqt = rec_in

        lig_in = state["lig_name"]
        if not lig_in.lower().endswith(".pdbqt"):
            lig_pdbqt = os.path.splitext(lig_in)[0] + "_prep.pdbqt"
            print(f"Converting {lig_in} -> {lig_pdbqt}...")
            subprocess.run(["obabel", lig_in, "--gen3d", "-xh", "--partialcharge", "gasteiger", "-O", lig_pdbqt], check=True)
        else:
            lig_pdbqt = lig_in

        write_config(rec_pdbqt, lig_pdbqt)
        out_file = "docked_poses.pdbqt"
        print("Running AutoDock Vina...")
        res = subprocess.run(
            ["vina", "--receptor", rec_pdbqt, "--ligand", lig_pdbqt, "--config", "config.txt", "--out", out_file],
            capture_output=True, text=True
        )
        print(res.stdout)
        if res.returncode != 0:
            print("Error:\n", res.stderr)
            return

        with open(out_file) as f:
            models = [m + "ENDMDL\n" for m in f.read().split("ENDMDL") if "ATOM" in m or "HETATM" in m]

        state["models"] = models
        state["rec_pdbqt_data"] = open(rec_pdbqt).read()
        pose_slider.max = len(models)
        pose_slider.value = 1
        pose_slider.disabled = False
        dl_poses_btn.disabled = False

    render_viewer()

rec_btn.on_click(on_rec_click)
lig_btn.on_click(on_lig_click)
center_res_btn.on_click(apply_center_selection)
for s in [cx, cy, cz, sx, sy, sz, pose_slider]:
    s.observe(render_viewer, names="value")
export_btn.on_click(on_export_click)
dock_btn.on_click(on_dock_click)
dl_poses_btn.on_click(lambda b: files.download("docked_poses.pdbqt"))

display(widgets.VBox([
    widgets.HBox([rec_btn, lig_btn]),
    upload_status,
    widgets.HBox([res_name_input, res_num_input, res_chain_input, center_res_btn]),
    res_status,
    widgets.HBox([widgets.VBox([cx, cy, cz]), widgets.VBox([sx, sy, sz, exhaustiveness])]),
    widgets.HBox([export_btn, dock_btn, dl_poses_btn, pose_slider]),
    log_out,
    viewer_out
]))