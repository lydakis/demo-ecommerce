FROM public.ecr.aws/amazonlinux/amazonlinux:2023

# Install Node.js 20 and shadow-utils for user management
RUN dnf update -y && \
    dnf install -y nodejs20 nodejs20-npm shadow-utils && \
    dnf clean all

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Create required directories
RUN mkdir -p /mnt/shared/uploads /var/app/cache && \
    chown -R appuser:appuser /mnt/shared/uploads /var/app/cache

WORKDIR /app

# Copy package files and install production dependencies
COPY --chown=appuser:appuser web-store/package.json ./

RUN npm install --omit=dev && npm cache clean --force

# Copy application source
COPY --chown=appuser:appuser web-store/server.js ./

USER appuser

EXPOSE 3000

CMD ["node", "server.js"]
