# VSM-SQUID Data Visualizer

![Python](https://img.shields.io/badge/python-3.12%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Version](https://img.shields.io/badge/version-0.1.0-orange)

**VSM-SQUID Data Visualizer** is a Python package for **interactive visualization and analysis** of VSM-SQUID (Vibrating Sample Magnetometer - Superconducting Quantum Interference Device) data. It enables plotting hysteresis loops, calculating derivatives, and extracting magnetic properties like coercivity.

---

## Features

- **Interactive Plotting**: Visualize VSM-SQUID data with **Plotly** for dynamic exploration.
- **Hysteresis Analysis**: Split data into ascending/descending branches for accurate analysis.
- **Coercivity Extraction**: Automatically extract coercive field (μ₀Hc) from hysteresis loops.
- **Derivative Calculation**: Compute and display **dM/dH** or **dM/dT** curves.
- **Data Normalization**: Normalize magnetic moment data for comparative analysis.
- **Multi-File Support**: Load and visualize multiple VSM data files in a single plot.

---

## Installation

Clone the repository and install in editable mode:

```bash
git clone https://github.com/your-repo/vsm-squid-visualizer.git
cd vsm-squid-visualizer
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e .
```

Dependencies are managed through pyproject.toml. This package requires Python 3.12.2 or higher.

---

## Basic Usage

A Jupyter Notebook is provided for interactive data exploration.

Basic usage:

```python

from display_vsm import VSMDisplay

# Initialize with your data folder and interpolation step
vsm_display = VSMDisplay(
    folderpath="/path/to/your/vsm/data",
    step=100  # Step size for interpolation (Oe)
)
```

## Widget Controls

- **Plot Type**: Switch between **M(H)** and **M(T)** modes.
- **Normalize**: Toggle moment normalization.
- **Extract Hc**: Show coercivity values on the plot.
- **Show dM/dx**: Display derivative curves on a secondary y-axis.

## Data Processing

The package includes a modular data processing pipeline:

```python
from vsm import load_all_data, normalize_moment, extract_coercivity, calculate_derivative

# Load data
datasets = load_all_data("/path/to/data/folder")

# Process a single dataset
df = datasets["your_file.dat"]
normalized_df = normalize_moment(df)
hc = extract_coercivity(df, step=100)
derivative_df = calculate_derivative(df, step=100)
```