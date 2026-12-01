!pip install -q py3Dmol ipywidgets
import py3Dmol
import numpy as np
import ipywidgets as widgets
from IPython.display import display, clear_output
from google.colab import files

# 1. Upload PDB or PDBQT file
uploaded = files.upload()

if not uploaded:
    print("No file uploaded. Run the cell again and select your receptor file.")
else:
    filename = next(iter(uploaded.keys()))
    pdb_data = uploaded[filename].decode('utf-8')
    file_format = 'pdbqt' if filename.lower().endswith('.pdbqt') else 'pdb'
    print(f"Loaded: {filename}")

    # 2. Extract atom coordinates to set realistic slider boundaries
    coords = []
    for line in pdb_data.splitlines():
        if line.startswith(("ATOM", "HETATM")):
            try:
                coords.append([float(line[30:38]), float(line[38:46]), float(line[46:54])])
            except ValueError:
                continue

    coords = np.array(coords) if coords else np.zeros((1, 3))
    min_c = coords.min(axis=0) - 15.0
    max_c = coords.max(axis=0) + 15.0
    init_c = coords.mean(axis=0)

    # 3. Create interactive sliders for Center (X, Y, Z) and Size (X, Y, Z)
    cx = widgets.FloatSlider(value=round(float(init_c[0]), 1), min=round(float(min_c[0]), 1), max=round(float(max_c[0]), 1), step=0.5, description='Center X:')
    cy = widgets.FloatSlider(value=round(float(init_c[1]), 1), min=round(float(min_c[1]), 1), max=round(float(max_c[1]), 1), step=0.5, description='Center Y:')
    cz = widgets.FloatSlider(value=round(float(init_c[2]), 1), min=round(float(min_c[2]), 1), max=round(float(max_c[2]), 1), step=0.5, description='Center Z:')

    sx = widgets.FloatSlider(value=20.0, min=4.0, max=60.0, step=1.0, description='Size X:')
    sy = widgets.FloatSlider(value=20.0, min=4.0, max=60.0, step=1.0, description='Size Y:')
    sz = widgets.FloatSlider(value=20.0, min=4.0, max=60.0, step=1.0, description='Size Z:')

    # 4. Create Export Button & Output Areas
    export_btn = widgets.Button(description="Save & Download config.txt", button_style='success', icon='download')
    viewer_out = widgets.Output()
    status_out = widgets.Output()

    # Render function triggered whenever any slider moves
    def update_viewer(change=None):
        with viewer_out:
            clear_output(wait=True)
            view = py3Dmol.view(width=800, height=500)
            view.addModel(pdb_data, file_format)
            view.setStyle({'cartoon': {'color': 'spectrum'}})
            # Highlight co-crystallized ligands in green sticks
            view.setStyle({'hetflag': True, 'not': {'resn': 'HOH'}}, {'stick': {'colorscheme': 'greenCarbon'}})
            # Draw adjustable grid box
            view.addBox({
                'center': {'x': cx.value, 'y': cy.value, 'z': cz.value},
                'dimensions': {'w': sx.value, 'h': sy.value, 'd': sz.value},
                'color': 'red',
                'opacity': 0.5
            })
            view.zoomTo()
            view.show()

    # Export function triggered when clicking the green button
    def export_config(b):
        config_text = (
            f"receptor = {filename}\n"
            f"ligand = ligand.pdbqt\n\n"
            f"center_x = {cx.value:.2f}\n"
            f"center_y = {cy.value:.2f}\n"
            f"center_z = {cz.value:.2f}\n\n"
            f"size_x = {sx.value:.2f}\n"
            f"size_y = {sy.value:.2f}\n"
            f"size_z = {sz.value:.2f}\n\n"
            f"exhaustiveness = 8\n"
        )
        with open("config.txt", "w") as f:
            f.write(config_text)

        with status_out:
            clear_output()
            print("Saved 'config.txt' in Colab workspace with:\n")
            print(config_text)

        files.download("config.txt")

    # Connect sliders & button to their functions
    for slider in [cx, cy, cz, sx, sy, sz]:
        slider.observe(update_viewer, names='value')
    export_btn.on_click(export_config)

    # Display UI layout
    controls = widgets.HBox([widgets.VBox([cx, cy, cz]), widgets.VBox([sx, sy, sz])])
    display(controls, export_btn, status_out, viewer_out)
    update_viewer()