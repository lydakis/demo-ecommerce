FROM public.ecr.aws/amazonlinux/amazonlinux:2023

# Update system and install Node.js 20
RUN dnf update -y && \
    dnf install -y nodejs npm shadow-utils && \
    dnf clean all

# Create appuser
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy package files
COPY --chown=appuser:appuser web-store/package*.json ./

# Install dependencies
RUN npm install --production

# Copy application code
COPY --chown=appuser:appuser web-store/ ./

# Create required directories
RUN mkdir -p /mnt/shared/uploads /var/app/cache && \
    chown -R appuser:appuser /mnt/shared/uploads /var/app/cache

# Switch to non-root user
USER appuser

# Expose application port
EXPOSE 3000

# Start the application
CMD ["npm", "start"]
