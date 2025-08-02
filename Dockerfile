FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Expose the port the app runs on
ENV PORT=5000
EXPOSE 5000

# Default command to run the Flask application
CMD ["python", "app.py"]