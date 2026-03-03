FROM public.ecr.aws/amazonlinux/amazonlinux:2023

# Update system and install Node.js 20
RUN dnf update -y && \
    dnf install -y nodejs npm && \
    dnf clean all

# Install shadow-utils and create appuser
RUN dnf install -y shadow-utils && \
    groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy package.json and install dependencies
COPY web-store/package.json ./
RUN npm install --only=production

# Create application directories
RUN mkdir -p /app/uploads /app/cache && \
    chown -R appuser:appuser /app

# Copy application code
COPY --chown=appuser:appuser web-store/server-container.js ./server.js

# Switch to appuser
USER appuser

# Expose port
EXPOSE 3000

# Health check
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:3000/health || exit 1

# Start the application
CMD ["node", "server.js"]