#!/bin/bash

echo "Waiting for Ollama to start..."
sleep 5

# Evaluation Lab models (3)
echo "Pulling llama3.1:latest..."
ollama pull llama3.1:latest

echo "Pulling mistral:7b..."
ollama pull mistral:7b

echo "Pulling gemma2:9b..."
ollama pull gemma2:9b

# Prompt Lab models (5)
echo "Pulling llama3.2:latest..."
ollama pull llama3.2:latest

# echo "Pulling qwen2.5:7b..."
# ollama pull qwen2.5:7b

# echo "Pulling openchat:7b..."
# ollama pull openchat:7b

# echo "Pulling starling-lm:7b..."
# ollama pull starling-lm:7b

# echo "Pulling solar:10.7b..."
# ollama pull solar:10.7b

echo "All models downloaded!"
