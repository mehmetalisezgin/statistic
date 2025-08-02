// Client-side logic for the statistics dashboard
document.addEventListener('DOMContentLoaded', () => {
    const chartSelect = document.getElementById('chartType');
    const dataInputContainer = document.getElementById('dataInputContainer');
    const dataInput = document.getElementById('dataInput');
    const runButton = document.getElementById('runButton');
    const errorMessage = document.getElementById('error-message');
    const chartContainer = document.getElementById('chart-container');
    const statsContainer = document.getElementById('stats-container');

    // Show the data input field when a chart type is selected
    chartSelect.addEventListener('change', () => {
        if (chartSelect.value) {
            dataInputContainer.style.display = 'block';
        } else {
            dataInputContainer.style.display = 'none';
            runButton.disabled = true;
        }
        validateData();
    });

    // Validate user input on the fly
    dataInput.addEventListener('input', validateData);

    function validateData() {
        const val = dataInput.value.trim();
        if (!val) {
            errorMessage.textContent = '';
            runButton.disabled = true;
            return;
        }
        const parts = val.split(',').map(p => p.trim()).filter(p => p !== '');
        if (parts.length === 0) {
            errorMessage.textContent = 'Please enter one or more numeric values.';
            runButton.disabled = true;
            return;
        }
        const invalid = parts.some(p => isNaN(Number(p)));
        if (invalid) {
            errorMessage.textContent = 'Please enter valid numbers separated by commas.';
            runButton.disabled = true;
        } else {
            errorMessage.textContent = '';
            runButton.disabled = false;
        }
    }

    // Handle the run button click: send data to the backend and display results
    runButton.addEventListener('click', () => {
        // Disable button to prevent multiple submissions
        runButton.disabled = true;
        chartContainer.innerHTML = '';
        statsContainer.innerHTML = '';

        const dataArray = dataInput.value
            .split(',')
            .map(p => p.trim())
            .filter(p => p !== '')
            .map(p => Number(p));
        const payload = {
            chartType: chartSelect.value,
            data: dataArray
        };

        fetch('/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(err => { throw err; });
                }
                return response.json();
            })
            .then(data => {
                // Inject the chart and statistics HTML into the page
                chartContainer.innerHTML = data.chart_html;
                statsContainer.innerHTML = data.stats_html;
            })
            .catch(err => {
                errorMessage.textContent = err.error || 'An unexpected error occurred.';
            })
            .finally(() => {
                runButton.disabled = false;
            });
    });
});