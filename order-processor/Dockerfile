FROM public.ecr.aws/amazonlinux/amazonlinux:2023

# Update system and install Python 3
RUN dnf update -y && \
    dnf install -y python3 python3-pip python3-devel gcc postgresql-devel && \
    dnf clean all

# Create non-root user
RUN dnf install -y shadow-utils && \
    groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy requirements file
COPY order-processor/requirements.txt ./requirements.txt

# Install Python dependencies
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy application code
COPY --chown=appuser:appuser order-processor/worker.py ./worker.py

# Switch to non-root user
USER appuser

# Run the worker
CMD ["python3", "worker.py"]
