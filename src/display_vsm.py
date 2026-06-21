import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import ipywidgets as widgets
from IPython.display import display, clear_output
from src.vsm_data import load_all_data, normalize_moment, extract_coercivity, calculate_derivative

class VsmDisplay:
    """
    A class for displaying and interacting with VSM data.

    Attributes:
        folderpath (str): Path to the folder containing VSM data files.
        step (int): Step size for interpolation.
        fig (go.FigureWidget): The Plotly figure widget.
        hc_values (dict): Dictionary to store coercivity values for each trace.
    """

    def __init__(self, folderpath: str, step: int = 100):
        """
        Initialize the VSMDisplay with the given folderpath and step size.

        Args:
            folderpath (str): Path to the folder containing VSM data files.
            step (int): Step size for interpolation. Defaults to 100.
        """
        self.folderpath = folderpath
        self.step = step
        self.fig = None
        self.hc_values = {}

        # Initialize widgets
        self.plot_type = widgets.Dropdown(
            options=["M(H)", "M(T)"],
            value="M(H)",
            description="Plot:"
        )
        self.normalize_toggle = widgets.ToggleButton(
            value=False,
            description="Normalize",
            button_style=""
        )
        self.coercivity_toggle = widgets.ToggleButton(
            value=False,
            description="Extract Hc",
            button_style=""
        )
        self.derivative_toggle = widgets.ToggleButton(
            value=False,
            description="Show dM/dx",
            button_style=""
        )

        # Set up widget callbacks
        for widget in [self.plot_type, self.normalize_toggle, self.coercivity_toggle, self.derivative_toggle]:
            widget.observe(self.update_plot, names='value')

        # Display widgets and initial plot
        self.show()

    def update_annotation(self, trace=None, points=None, state=None) -> None:
        """
        Update the coercivity annotation based on visible traces.
        """
        if self.fig is None:
            raise ValueError("FigureWidget object is None type, something went wrong.")
        if not self.coercivity_toggle.value or self.plot_type.value != "M(H)":
            self.fig.layout.annotations = []
            return
        visible_hc = []
        for tr in self.fig.data:
            if tr.visible is None or tr.visible is True:
                if tr.name in self.hc_values:
                    visible_hc.append(
                        f"{tr.name.split('.')[0]} μ<sub>0</sub>H<sub>c</sub> = {np.round(self.hc_values[tr.name], 2)} T"
                    )
        if visible_hc:
            self.fig.layout.annotations = [dict(
                text="<br>".join(visible_hc),
                x=0.01,
                y=0.98,
                xref="paper",
                yref="paper",
                showarrow=False,
                align="left",
                bordercolor="black",
                borderwidth=1,
                bgcolor="white",
                opacity=0.90,
                font=dict(size=18)
            )]
        else:
            self.fig.layout.annotations = []

    def update_plot(self, *args) -> None:
        """
        Update the plot based on the current widget values.
        """
        clear_output(wait=True)
        display(self.plot_type, self.normalize_toggle, self.coercivity_toggle, self.derivative_toggle)

        datasets = load_all_data(self.folderpath)
        self.fig = go.FigureWidget()
        self.hc_values = {}
        color_map = {}

        for i, (name, df) in enumerate(datasets.items()):
            df_plot = df.copy()

            if self.normalize_toggle.value:
                df_plot = normalize_moment(df_plot)

            # Compute Hc only for M(H) mode
            if self.coercivity_toggle.value and self.plot_type.value == "M(H)":
                hc = extract_coercivity(df_plot, step=self.step)
                if hc is not None:
                    self.hc_values[name] = hc

            # Axis selection
            if self.plot_type.value == "M(H)":
                x = df_plot["Magnetic Field (Oe)"] / 10000
                x_label = "Magnetic Field (T)"
            else:
                x = df_plot["Temperature (K)"]
                x_label = "Temperature (K)"

            y = df_plot["Moment (emu)"]
            y_label = "M/Ms" if self.normalize_toggle.value else "Moment (emu)"

            # Main trace (moment)
            self.fig.add_trace(
                go.Scatter(
                    x=x,
                    y=y,
                    mode="lines+markers",
                    name=name,
                    line=dict(color=px.colors.qualitative.Plotly[i%10]),
                    yaxis="y1"
                )
            )

            # Derivative trace
            if self.derivative_toggle.value:
                if self.plot_type.value == "M(H)":
                    df_deriv = calculate_derivative(df_plot, step=self.step)
                    x_deriv = df_deriv["Magnetic Field (Oe)"] / 10000
                    deriv_label = f"{name} (dM/dH)"
                else:  # M(T) mode
                    df_deriv = df_plot.copy()
                    df_deriv["Derivative"] = np.gradient(
                        df_deriv["Moment (emu)"], df_deriv["Temperature (K)"]
                    )
                    x_deriv = df_deriv["Temperature (K)"]
                    deriv_label = f"{name} (dM/dT)"

                self.fig.add_trace(go.Scatter(
                    x=x_deriv,
                    y=df_deriv["Derivative"],
                    mode="lines",
                    name=deriv_label,
                    line=dict(dash="dot", color=px.colors.qualitative.Plotly[i%10]),
                    yaxis="y2"
                ))

                self.fig.update_layout(
                    yaxis2=dict(
                        title=dict(text="Derivative", font=dict(size=24)),
                        overlaying="y",
                        side="right",
                        tickfont=dict(size=24),
                        visible=self.derivative_toggle.value
                    ),
                )

        self.fig.update_layout(
            xaxis=dict(
                title=dict(text=x_label, font=dict(size=24)),
                tickfont=dict(size=24),
            ),
            yaxis=dict(
                title=dict(text=y_label, font=dict(size=24)),
                side="left",
                position=0,
                tickfont=dict(size=24),
            ),
            width=1600,
            height=800,
            legend=dict(
                x=1.10,
                y=1,
                font=dict(size=16)
            )
        )

        # Set up annotation updates
        for tr in self.fig.data:
            tr.on_change(self.update_annotation, 'visible')

        self.update_annotation()
        display(self.fig)

    def show(self) -> None:
        """
        Display the widgets and initial plot.
        """
        display(self.plot_type, self.normalize_toggle, self.coercivity_toggle, self.derivative_toggle)
        self.update_plot()