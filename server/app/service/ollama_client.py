import json
import time

import requests

from app.utils.logger import get_logger


class OllamaClient:
    """Client for interacting with Ollama API."""

    def __init__(self, base_url: str = "http://ollama:11434"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.logger = get_logger(__name__)

    def is_available(self, retries: int = 5, delay: int = 3) -> bool:
        """
        Check if Ollama service is available with retry logic.

        Args:
            retries: Number of connection attempts
            delay: Seconds to wait between retries
        """
        for attempt in range(retries):
            try:
                response = requests.get(f"{self.base_url}/", timeout=10)
                if response.status_code == 200:
                    self.logger.info(f"✓ Ollama connection successful on attempt {attempt + 1}")
                    return True
            except Exception as e:
                if attempt < retries - 1:
                    self.logger.warning(
                        f"⚠️ Ollama connection attempt {attempt + 1}/{retries} failed: {e}"
                    )
                    self.logger.info(f"   Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    self.logger.error(f"❌ Ollama connection failed after {retries} attempts: {e}")
        return False

    def list_models(self) -> list[dict]:
        """List all available models in Ollama."""
        try:
            response = requests.get(f"{self.api_url}/tags", timeout=10)
            response.raise_for_status()
            data = response.json()
            return data.get("models", [])
        except Exception as e:
            self.logger.error(f"Error listing models: {e}")
            return []

    def pull_model(self, model_name: str) -> bool:
        """Pull a model if not already available."""
        try:
            response = requests.post(
                f"{self.api_url}/pull", json={"name": model_name}, stream=True, timeout=300
            )

            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    if "status" in data:
                        self.logger.info(f"  {data['status']}")

            return True
        except Exception as e:
            self.logger.error(f"Error pulling model {model_name}: {e}")
            return False

    def generate(
        self,
        model: str,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """
        Generate text using an Ollama model.

        Args:
            model: Model name (e.g., 'llama3.1:latest')
            prompt: User prompt
            system: System prompt (optional)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text
        """
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }

        if system:
            payload["system"] = system

        try:
            response = requests.post(f"{self.api_url}/generate", json=payload, timeout=120)
            response.raise_for_status()

            data = response.json()
            return data.get("response", "")

        except Exception as e:
            self.logger.error(f"Error generating with {model}: {e}")
            raise

    def chat(
        self,
        model: str,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """
        Chat with an Ollama model using message history.

        Args:
            model: Model name
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate

        Returns:
            Generated response
        """
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }

        try:
            response = requests.post(f"{self.api_url}/chat", json=payload, timeout=120)
            response.raise_for_status()

            data = response.json()
            return data.get("message", {}).get("content", "")

        except Exception as e:
            self.logger.error(f"Error chatting with {model}: {e}")
            raise
