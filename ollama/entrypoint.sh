#!/bin/bash
set -e

echo "Starting Ollama server on 0.0.0.0..."
OLLAMA_HOST=0.0.0.0:11434 ollama serve &
OLLAMA_PID=$!

echo "Waiting for Ollama to be ready..."
sleep 10

# Test if Ollama is responding
until curl -f http://localhost:11434/api/tags 2>/dev/null; do
    echo "Waiting for Ollama API..."
    sleep 2
done

echo "Ollama API is ready, pulling models..."
/init_models.sh

echo "All models pulled! Ollama is ready for connections."
wait $OLLAMA_PID
