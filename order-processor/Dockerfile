FROM public.ecr.aws/amazonlinux/amazonlinux:2023

# Update system packages
RUN dnf update -y && dnf clean all

# Install Python and essential build tools
RUN dnf install -y \
    python3 \
    python3-pip \
    shadow-utils \
    && dnf clean all

# Create application user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy requirements file
COPY order-processor/requirements.txt .

# Install Python dependencies
RUN pip3 install --no-cache-dir --upgrade pip && \
    pip3 install --no-cache-dir -r requirements.txt

# Copy application source
COPY --chown=appuser:appuser order-processor/worker.py .

# Change to non-root user
USER appuser

# Run the application
CMD ["python3", "worker.py"]