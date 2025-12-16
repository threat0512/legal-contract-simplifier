# Simple MinIO Dockerfile for Blob Storage
FROM minio/minio:latest

# Install basic networking tools for debugging
USER root

# Expose ports
EXPOSE 9000 9001

# Volume for data
VOLUME ["/data"]

# Simple health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:9000/minio/health/live || exit 1

# Default command
CMD ["server", "/data", "--console-address", ":9001"]
