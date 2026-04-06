# Use Python 3.10 slim image as base
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Set environment variables
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy the entire application
COPY . .

# Create results directory for storing evaluation results
RUN mkdir -p /app/results

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash app && \
    chown -R app:app /app
USER app

# Expose port for web interface
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import delivery_env; print('OK')" || exit 1

# Default command - run web dashboard
CMD ["python", "frontend/app.py"]

# Alternative commands for different use cases:
# Run baseline evaluation: CMD ["python", "scripts/baseline.py"]
# Run full evaluation: CMD ["python", "-c", "from scripts.baseline import run_baseline_evaluation; run_baseline_evaluation()"]
# Run single case demo: CMD ["python", "-c", "from scripts.baseline import run_single_case_demo; run_single_case_demo('EASY_001')"]
# Interactive shell: CMD ["python"]
