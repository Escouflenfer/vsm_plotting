import os
import numpy as np
import pandas as pd
from scipy.interpolate import interp1d
from typing import Tuple, Optional, Dict

def read_vsm_file(filepath: str) -> pd.DataFrame:
    """
    Read a .dat VSM file into a Pandas DataFrame.

    Args:
        filepath (str): Path to the .dat file.

    Returns:
        pd.DataFrame: DataFrame containing the VSM data.
    """
    in_header = True
    data = []
    with open(filepath, "r") as f:
        for line in f:
            if not in_header:
                data.append(line.strip().split(","))
            if line.startswith("[Data]"):
                in_header = False
    if len(data) <= 1:
        return pd.DataFrame()
    df = pd.DataFrame(data[1:], columns=data[0])
    for col in df.columns:
        try:
            df[col] = df[col].astype(float)
        except ValueError:
            pass
    return df

def split_branches(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Split the data into ascending and descending branches, including the minimum point in both branches.

    Args:
        df (pd.DataFrame): DataFrame containing VSM data.

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Ascending and descending branches.
    """
    field: np.ndarray = np.asarray(df["Magnetic Field (Oe)"].values)
    min_idx = np.argmin(field)
    descending = df.iloc[:min_idx + 1].copy()
    ascending = df.iloc[min_idx:].copy()
    descending = descending.sort_values(by="Magnetic Field (Oe)", ascending=False)
    ascending = ascending.sort_values(by="Magnetic Field (Oe)", ascending=True)
    return ascending, descending

def interpolate_uniform_step(df: pd.DataFrame, step: int = 100) -> pd.DataFrame:
    """
    Interpolate data to a uniform step, preserving the direction of the data.

    Args:
        df (pd.DataFrame): DataFrame containing VSM data.
        step (int): Step size for interpolation. Defaults to 100.

    Returns:
        pd.DataFrame: Interpolated DataFrame with uniform step.
    """
    x: np.ndarray = np.asarray(df["Magnetic Field (Oe)"].values)
    y = df["Moment (emu)"].values

    if len(x) == 1:
        x_uniform = np.array([x[0], x[0] + step])
        y_uniform = np.array([y[0], y[0]])
        return pd.DataFrame({"Magnetic Field (Oe)": x_uniform, "Moment (emu)": y_uniform})

    is_ascending = x[-1] > x[0]
    if is_ascending:
        x_uniform = np.arange(x.min(), x.max(), step)
    else:
        x_uniform = np.arange(x.max(), x.min(), -step)

    f = interp1d(x, y, kind='linear', fill_value='extrapolate') # type: ignore
    y_uniform = f(x_uniform)
    return pd.DataFrame({"Magnetic Field (Oe)": x_uniform, "Moment (emu)": y_uniform})

def calculate_derivative(df: pd.DataFrame, step: int = 100) -> pd.DataFrame:
    """
    Calculate the derivative of the data after interpolating each branch separately.

    Args:
        df (pd.DataFrame): DataFrame containing VSM data.
        step (int): Step size for interpolation. Defaults to 100.

    Returns:
        pd.DataFrame: DataFrame with added 'Derivative' column.
    """
    ascending, descending = split_branches(df)
    ascending_interp = interpolate_uniform_step(ascending, step)
    descending_interp = interpolate_uniform_step(descending, step)
    ascending_interp["Derivative"] = np.gradient(ascending_interp["Moment (emu)"], step)
    descending_interp["Derivative"] = np.gradient(descending_interp["Moment (emu)"], step)
    return pd.concat([descending_interp, ascending_interp])

def extract_coercivity(df: pd.DataFrame, step: int = 100) -> Optional[float]:
    """
    Extract the coercivity (μ₀Hc) from the data.

    Args:
        df (pd.DataFrame): DataFrame containing VSM data.
        step (int): Step size for interpolation. Defaults to 100.

    Returns:
        Optional[float]: Coercivity in Tesla, or None if extraction fails.
    """
    ascending, descending = split_branches(df)
    ascending_interp = interpolate_uniform_step(ascending, step)
    descending_interp = interpolate_uniform_step(descending, step)
    ascending_interp["Derivative"] = np.gradient(ascending_interp["Moment (emu)"], step)
    descending_interp["Derivative"] = np.gradient(descending_interp["Moment (emu)"], step)
    try:
        max_pos = ascending_interp[ascending_interp["Magnetic Field (Oe)"] < 30000]["Derivative"].max()
        max_neg = descending_interp[descending_interp["Magnetic Field (Oe)"] > -30000]["Derivative"].min()
        hc_pos = ascending_interp[ascending_interp["Derivative"] == max_pos]["Magnetic Field (Oe)"].values[0]
        hc_neg = descending_interp[descending_interp["Derivative"] == max_neg]["Magnetic Field (Oe)"].values[0]
        hc_mean = (hc_pos + abs(hc_neg)) / 2
        return np.round(hc_mean / 10000.0, 4)
    except (ValueError, IndexError):
        return None

def normalize_moment(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalize the magnetic moment by the maximum value.

    Args:
        df (pd.DataFrame): DataFrame containing VSM data.

    Returns:
        pd.DataFrame: DataFrame with normalized 'Moment (emu)' column.
    """
    df = df.copy()
    df["Moment (emu)"] = df["Moment (emu)"] / df["Moment (emu)"].max()
    return df

def load_all_data(folderpath: str) -> Dict[str, pd.DataFrame]:
    """
    Load all valid VSM .dat files from a folder.

    Args:
        folderpath (str): Path to the folder containing VSM files.

    Returns:
        Dict[str, pd.DataFrame]: Dictionary mapping filenames to their DataFrames.
    """
    datasets = {}
    for file in sorted(os.listdir(folderpath)):
        if not file.endswith(".dat"):
            continue
        filepath = os.path.join(folderpath, file)
        df = read_vsm_file(filepath)
        if not df.empty:
            datasets[file] = df
    return datasets