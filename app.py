"""
Statistics Dashboard Application

This module implements a small web application that allows users to select a
chart type, input a series of numeric values, and view both the generated
chart and a table of basic descriptive statistics.  The application prefers
to run with Flask when available, matching the user's specification.  When
Flask is not present (as may be the case in restricted environments), it
falls back to using FastAPI.  The core business logic for processing data
and constructing charts is shared between the two frameworks.
"""

import os
from typing import List, Dict, Any

import pandas as pd
import plotly.graph_objs as go
import plotly.io as pio


def compute_statistics(values: List[float]) -> Dict[str, Any]:
    """Compute basic statistics for a list of numeric values.

    Parameters
    ----------
    values : List[float]
        The list of numbers from which to compute statistics.

    Returns
    -------
    Dict[str, Any]
        A dictionary of statistics including count, mean, median, mode,
        standard deviation, min, max, range, Q1, and Q3.  The mode is
        returned as a list of values.
    """
    series = pd.Series(values)
    stats = {
        'count': int(series.count()),
        'mean': round(series.mean(), 4),
        'median': round(series.median(), 4),
        'mode': list(series.mode().round(4).astype(float)),
        'std': round(series.std(), 4),
        'min': round(series.min(), 4),
        'max': round(series.max(), 4),
        'range': round(series.max() - series.min(), 4),
        'q1': round(series.quantile(0.25), 4),
        'q3': round(series.quantile(0.75), 4),
    }
    return stats


def create_plot(values: List[float], chart_type: str) -> str:
    """Create a Plotly chart based on the given values and chart type.

    This helper constructs a Plotly figure with a dark theme and returns an
    HTML fragment including the Plotly.js library.  Embedding the library
    in the fragment avoids external dependencies and simplifies client-side
    integration.

    Parameters
    ----------
    values : List[float]
        Numeric values to visualise.
    chart_type : str
        One of 'bar', 'pie', 'dot', 'hist', or 'box'.  Determines the type of
        figure produced.

    Returns
    -------
    str
        An HTML fragment containing the Plotly figure and embedded
        Plotly.js library.
    """
    labels = [str(i + 1) for i in range(len(values))]
    colour = '#f16b22'
    if chart_type == 'bar':
        fig = go.Figure([go.Bar(x=labels, y=values, marker_color=colour)])
    elif chart_type == 'pie':
        fig = go.Figure([go.Pie(labels=labels, values=values,
                                marker=dict(colors=[colour] * len(values)))])
    elif chart_type == 'dot':
        fig = go.Figure([go.Scatter(x=labels, y=values, mode='markers',
                                    marker=dict(color=colour, size=10))])
    elif chart_type == 'hist':
        fig = go.Figure([go.Histogram(x=values, marker_color=colour)])
    elif chart_type == 'box':
        fig = go.Figure([go.Box(y=values, marker_color=colour,
                                line_color=colour, fillcolor=colour,
                                boxmean='sd')])
    else:
        raise ValueError('Unknown chart type')

    # Apply dark styling
    fig.update_layout(
        paper_bgcolor='black',
        plot_bgcolor='black',
        font=dict(color='white'),
        margin=dict(l=40, r=40, t=40, b=40)
    )
    # Produce HTML including Plotly.js
    return pio.to_html(fig, include_plotlyjs=True, full_html=False)


def build_stats_table(stats: Dict[str, Any]) -> str:
    """Generate an HTML table representing the computed statistics.

    The keys 'q1' and 'q3' are displayed as 'Q1' and 'Q3' in the table and
    the mode list is rendered as a comma-separated string.  If the mode
    list is empty, a dash is used instead.

    Parameters
    ----------
    stats : Dict[str, Any]
        A dictionary of statistics produced by `compute_statistics`.

    Returns
    -------
    str
        An HTML fragment representing a Bootstrap-styled table.
    """
    mode_values = ', '.join([str(round(v, 4)) for v in stats['mode']]) if stats['mode'] else '-'
    rows = ''
    for key, val in stats.items():
        label = key.upper() if key in ('q1', 'q3') else key.title()
        display_val = mode_values if key == 'mode' else val
        rows += f'<tr><td>{label}</td><td>{display_val}</td></tr>'
    table_html = (
        "<table class='table table-dark table-bordered table-striped'>"
        "<thead><tr><th>Statistic</th><th>Value</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )
    return table_html


def create_flask_app():
    """Create a Flask application if Flask is installed.

    Returns
    -------
    flask.Flask
        A configured Flask app.
    """
    from flask import Flask, render_template, request, jsonify

    app = Flask(__name__)

    @app.route('/')
    def index():
        return render_template('index.html')

    @app.route('/generate', methods=['POST'])
    def generate():
        payload = request.get_json(silent=True) or {}
        values = payload.get('data')
        chart_type = payload.get('chartType')
        if not isinstance(values, list) or not values:
            return jsonify({'error': 'No data provided.'}), 400
        try:
            nums = [float(x) for x in values]
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid data. Please provide numeric values.'}), 400
        try:
            chart_html = create_plot(nums, chart_type)
        except Exception as exc:
            return jsonify({'error': str(exc)}), 400
        stats = compute_statistics(nums)
        stats_html = build_stats_table(stats)
        return jsonify({'chart_html': chart_html, 'stats_html': stats_html})

    return app


def create_fastapi_app():
    """Create a FastAPI application as a fallback when Flask is not available.

    FastAPI is leveraged to serve the same endpoints defined for Flask.

    Returns
    -------
    fastapi.FastAPI
        A configured FastAPI app.
    """
    from fastapi import FastAPI, Request
    from fastapi.responses import HTMLResponse, JSONResponse
    from jinja2 import Environment, FileSystemLoader, select_autoescape

    app = FastAPI()
    # Configure Jinja2 environment to load templates from the 'templates' directory
    templates_path = os.path.join(os.path.dirname(__file__), 'templates')
    jinja_env = Environment(
        loader=FileSystemLoader(templates_path),
        autoescape=select_autoescape(['html', 'xml'])
    )

    @app.get('/', response_class=HTMLResponse)
    async def index():
        template = jinja_env.get_template('index.html')
        return HTMLResponse(template.render())

    @app.post('/generate')
    async def generate(request: Request):
        try:
            payload = await request.json()
        except Exception:
            return JSONResponse({'error': 'Invalid JSON payload.'}, status_code=400)
        values = payload.get('data')
        chart_type = payload.get('chartType')
        if not isinstance(values, list) or not values:
            return JSONResponse({'error': 'No data provided.'}, status_code=400)
        try:
            nums = [float(x) for x in values]
        except (ValueError, TypeError):
            return JSONResponse({'error': 'Invalid data. Please provide numeric values.'}, status_code=400)
        try:
            chart_html = create_plot(nums, chart_type)
        except Exception as exc:
            return JSONResponse({'error': str(exc)}, status_code=400)
        stats = compute_statistics(nums)
        stats_html = build_stats_table(stats)
        return JSONResponse({'chart_html': chart_html, 'stats_html': stats_html})

    return app


def run_debug_server(app):
    """Run the given application in debug mode.

    If the application is a Flask instance, `app.run` is used; if it is a
    FastAPI instance, `uvicorn.run` is called.  This function is invoked
    when the module is executed directly (python app.py).
    """
    try:
        # Flask apps have the run attribute with debug flag
        app.run(debug=True, host='0.0.0.0', port=int(os.getenv('PORT', '5000')))
    except AttributeError:
        # For FastAPI, use uvicorn
        import uvicorn
        uvicorn.run(app, host='0.0.0.0', port=int(os.getenv('PORT', '5000')), reload=False)


# Initialise either a Flask or FastAPI app depending on availability
try:
    # Try to import Flask; if available we'll use it
    import flask  # noqa: F401
    application = create_flask_app()
except ImportError:
    # Fall back to FastAPI
    application = create_fastapi_app()

# When run directly, start the development server
if __name__ == '__main__':
    run_debug_server(application)