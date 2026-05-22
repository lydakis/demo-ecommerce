FROM public.ecr.aws/amazonlinux/amazonlinux:2023

# Install Python 3 and build dependencies
RUN dnf update -y && \
    dnf install -y python3 python3-pip python3-devel gcc shadow-utils && \
    dnf clean all

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

WORKDIR /app

# Install Python dependencies
COPY --chown=appuser:appuser order-processor/requirements.txt ./requirements.txt
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy application source
COPY --chown=appuser:appuser order-processor/worker.py ./worker.py

USER appuser

CMD ["python3", "worker.py"]
