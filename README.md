# Node Network Simulation

This project runs a node network simulation and exports a structured JSON file for visualization in Streamlit.

## How To Run

1. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

1. Install dependencies:

```bash
pip install -r requirements.txt
```

1. Run the simulation to generate `simulation_data.json`:

```bash
./.venv/bin/python main.py
```

1. Launch the viewer:

```bash
./.venv/bin/streamlit run streamlit_app.py
```

## Input File Path

The simulation input path is set in [main.py](main.py). Update the path passed into `run_simulation(...)` if you want to use a different file under `inputs/`.

## Input Format

The input file should contain node data as comma-separated triplets wrapped in parentheses:

```text
(x,y,energy),(x,y,energy),(x,y,energy)
```

Example:

```text
(2,3,345),(12,45,234),(35,45,533)
```

Each triplet represents:

- `x`: node x-coordinate
- `y`: node y-coordinate
- `energy`: initial node energy

## Output Format

`main.py` writes both `simulation_data.json` and `simulation_report.txt`.

`simulation_data.json` contains:

- per-step node snapshots
- a compact event log for important changes
- metadata such as total lifetime and group count

The Streamlit viewer reads that file, lets you step through the run, and visualizes the network with node IDs, energy levels, group colors, and leader edges.

`simulation_report.txt` contains a readable step-by-step text report with the key events and node state summaries for each step.

## Tuning Simulation Behavior

You can adjust values in [classes/globals.py](classes/globals.py) (for example heartbeat timing, transmission cost, election window, and radii) to simulate different algorithm strategies and network behavior.

After changing any simulation logic or constants, you must:

1. Run `python main.py` again to regenerate `simulation_data.json`.
2. Reload the Streamlit app so it reads the updated data.
