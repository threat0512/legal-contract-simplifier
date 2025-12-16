FROM debian:bookworm-slim

# Install bash, curl, and dos2unix for Ollama install + scripts
RUN apt-get update && apt-get install -y bash curl ca-certificates dos2unix && rm -rf /var/lib/apt/lists/*

# Install Ollama
RUN curl -fsSL https://ollama.com/install.sh | bash

# Copy scripts
COPY init_models.sh /init_models.sh
COPY entrypoint.sh /entrypoint.sh

# Convert line endings and make executable
RUN dos2unix /init_models.sh /entrypoint.sh && \
    chmod +x /init_models.sh /entrypoint.sh

EXPOSE 11434

# Set default host to bind to all interfaces
ENV OLLAMA_HOST=0.0.0.0:11434

CMD ["/entrypoint.sh"]
