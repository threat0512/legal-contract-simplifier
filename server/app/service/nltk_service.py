"""
NLTK Service with Singleton Pattern for text processing operations.
"""

import os
import re

from app.utils.logger import get_logger

# Importing nltk tokenizers dynamically to allow graceful fallback when data is missing
try:
    from nltk.tokenize import sent_tokenize, word_tokenize
except Exception:
    sent_tokenize = None
    word_tokenize = None


class NLTKService:
    """Singleton service for NLTK operations with lazy initialization."""

    _instance = None
    _initialized = False

    def __new__(cls):
        """Implement singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize NLTK service only once."""
        # Initialize logger for this class
        self.logger = get_logger(self.__class__.__name__)

        if not NLTKService._initialized:
            # Flags to indicate availability of heavy NLTK resources
            self._punkt_available = False
            self._stopwords_available = False
            self._vader_available = False

            self._setup_nltk()
            NLTKService._initialized = True

    def _setup_nltk(self):
        """Download and setup necessary NLTK resources."""
        import nltk

        # Set NLTK data path to avoid permission issues and prefer a local folder
        nltk_data_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "nltk_data")
        )
        os.environ.setdefault("NLTK_DATA", nltk_data_dir)
        if not os.path.exists(nltk_data_dir):
            try:
                os.makedirs(nltk_data_dir, exist_ok=True)
                self.logger.info(f"Created local NLTK data directory at: {nltk_data_dir}")
            except Exception as e:
                self.logger.error(f"Could not create NLTK data dir {nltk_data_dir}: {e}")

        # Ensure the path is visible to nltk
        if nltk_data_dir not in nltk.data.path:
            nltk.data.path.insert(0, nltk_data_dir)

        # Download required packages if not already present; mark availability flags
        required_packages = ["punkt", "punkt_tab", "stopwords", "vader_lexicon"]

        for package in required_packages:
            try:
                if package == "punkt":
                    nltk.data.find("tokenizers/punkt")
                    self._punkt_available = True
                elif package == "punkt_tab":
                    nltk.data.find("tokenizers/punkt_tab")
                    self._punkt_tab_available = True
                elif package == "stopwords":
                    nltk.data.find("corpora/stopwords")
                    self._stopwords_available = True
                elif package == "vader_lexicon":
                    nltk.data.find("sentiment/vader_lexicon")
                    self._vader_available = True
                else:
                    nltk.data.find(package)
            except LookupError:
                self.logger.info(
                    f"NLTK package '{package}' not found locally; attempting download..."
                )
                try:
                    nltk.download(package, quiet=True)
                    self.logger.info(f"Successfully downloaded {package}")
                    # Re-check availability
                    try:
                        if package == "punkt":
                            nltk.data.find("tokenizers/punkt")
                            self._punkt_available = True
                        elif package == "punkt_tab":
                            nltk.data.find("tokenizers/punkt_tab")
                            self._punkt_tab_available = True
                        elif package == "stopwords":
                            nltk.data.find("corpora/stopwords")
                            self._stopwords_available = True
                        elif package == "vader_lexicon":
                            nltk.data.find("sentiment/vader_lexicon")
                            self._vader_available = True
                    except LookupError:
                        self.logger.warning(
                            f"Downloaded {package} but still not found after download."
                        )
                except Exception as e:
                    self.logger.error(f"Failed to download {package}: {e}")

        # Extract any packages that were downloaded as zip files
        self._extract_nltk_packages_if_needed()

        # Update tokenizer imports if punkt is available
        if self._punkt_available:
            try:
                # Re-import tokenizers now that data should be present
                from nltk.tokenize import sent_tokenize as _sent
                from nltk.tokenize import word_tokenize as _word

                global sent_tokenize, word_tokenize
                sent_tokenize, word_tokenize = _sent, _word
            except Exception:
                # Keep earlier values (may be None)
                pass

    @classmethod
    def get_instance(cls):
        """Get the singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _extract_nltk_packages_if_needed(self):
        """Extract NLTK packages from zip files if needed."""

        # Define package configurations for extraction
        # Only packages that commonly download as zip files need to be listed here
        package_configs = {
            "vader_lexicon": {
                "zip_path": "sentiment/vader_lexicon.zip",
                "extract_to": "sentiment",
                "target_dir": "sentiment/vader_lexicon",
                "flag_attr": "_vader_available",
                "display_name": "VADER lexicon",
            },
            # Add more packages here as needed when they download as zip files
            # "stopwords": {
            #     "zip_path": "corpora/stopwords.zip",
            #     "extract_to": "corpora",
            #     "target_dir": "corpora/stopwords",
            #     "flag_attr": "_stopwords_available",
            #     "display_name": "stopwords corpus"
            # },
            # "wordnet": {
            #     "zip_path": "corpora/wordnet.zip",
            #     "extract_to": "corpora",
            #     "target_dir": "corpora/wordnet",
            #     "flag_attr": "_wordnet_available",
            #     "display_name": "WordNet corpus"
            # },
        }

        for package_name, config in package_configs.items():
            self._extract_package_if_needed(
                package_name=package_name,
                zip_path=config["zip_path"],
                extract_to=config["extract_to"],
                target_dir=config["target_dir"],
                flag_attr=config["flag_attr"],
                display_name=config["display_name"],
            )

    def _extract_package_if_needed(
        self,
        package_name: str,
        zip_path: str,
        extract_to: str,
        target_dir: str,
        flag_attr: str,
        display_name: str,
    ):
        """Extract a specific NLTK package from zip file if needed."""
        import zipfile

        import nltk

        # Check each NLTK data path for the package
        for nltk_path in nltk.data.path:
            package_zip = os.path.join(nltk_path, zip_path)
            package_dir = os.path.join(nltk_path, target_dir)

            if os.path.exists(package_zip) and not os.path.exists(package_dir):
                try:
                    print(f"Extracting {display_name} from {package_zip}", flush=True)
                    extract_path = os.path.join(nltk_path, extract_to)

                    with zipfile.ZipFile(package_zip, "r") as zip_ref:
                        zip_ref.extractall(extract_path)

                    # Verify extraction worked
                    if os.path.exists(package_dir):
                        # Set the availability flag
                        setattr(self, flag_attr, True)
                        print(f"✓ {display_name} extracted successfully", flush=True)
                    else:
                        print(f"! {display_name} extraction failed", flush=True)

                except Exception as e:
                    print(f"Failed to extract {display_name}: {e}", flush=True)
                break  # Only need to extract from the first path where we find the zip

    def tokenize_sentences(self, text: str) -> list[str]:
        """Tokenize text into sentences."""
        if not text or not text.strip():
            return []

        number_pattern = r"(\s|^)(\d+)([\.)])\s+"
        placeholders = {}
        placeholder_counter = [0]

        def replace_with_placeholder(match):
            placeholder = f"__NUM{placeholder_counter[0]}__"
            placeholders[placeholder] = match.group(2) + match.group(3) + " "
            placeholder_counter[0] += 1
            return match.group(1) + placeholder

        text_with_placeholders = re.sub(number_pattern, replace_with_placeholder, text)

        # Prefer NLTK punkt tokenizer when available; otherwise fall back to a simple regex
        if sent_tokenize is not None:
            try:
                sentences = sent_tokenize(text_with_placeholders)

                restored_sentences = []
                for sent in sentences:
                    for placeholder, original in placeholders.items():
                        sent = sent.replace(placeholder, original)
                    restored_sentences.append(sent)

                return restored_sentences

            except Exception as e:
                self.logger.warning(f"NLTK sent_tokenize failed: {e}; falling back to regex split")

        return self._simple_sentence_tokenize(text)

    def tokenize_words(self, text: str) -> list[str]:
        """Tokenize text into words."""
        if not text or not text.strip():
            return []
        if word_tokenize is not None:
            try:
                return word_tokenize(text)
            except Exception as e:
                self.logger.warning(f"NLTK word_tokenize failed: {e}; falling back to simple split")

        # Simple fallback: extract word-like tokens (handles punctuation lightly)
        return re.findall(r"\b[\w'-]+\b", text)

    def _simple_sentence_tokenize(self, text: str) -> list[str]:
        """Lightweight fallback sentence tokenizer using regex.

        This is less accurate than NLTK's punkt but works offline and is robust.
        """
        if not text or not text.strip():
            return []
        # Split on sentence-ending punctuation followed by whitespace
        parts = re.split(r"(?<=[.!?])\s+", text.strip())
        # Filter empty strings
        return [p.strip() for p in parts if p.strip()]

    def clean_text(self, text: str) -> str:
        """Clean and preprocess text."""
        if not text:
            return ""

        # Remove extra whitespace and normalize
        text = re.sub(r"\s+", " ", text)
        text = text.strip()

        # Remove non-printable characters but keep basic punctuation
        text = re.sub(r"[^\x20-\x7E]", " ", text)

        # Clean up multiple spaces again after character removal
        text = re.sub(r"\s+", " ", text)

        return text

    def extract_sentences_with_metadata(self, text: str) -> list[dict]:
        """Extract sentences with metadata like position and length."""
        if not text or not text.strip():
            return []

        sentences = self.tokenize_sentences(text)
        sentence_data = []

        for i, sentence in enumerate(sentences):
            sentence_text = sentence.strip()
            if sentence_text:  # Only include non-empty sentences
                words = self.tokenize_words(sentence_text)
                sentence_data.append(
                    {
                        "text": sentence_text,
                        "position": i,
                        "word_count": len(words),
                        "char_count": len(sentence_text),
                    }
                )

        return sentence_data

    def filter_sentences_by_length(
        self, sentences: list[dict], min_words: int = 3, max_words: int = 100
    ) -> list[dict]:
        """Filter sentences by word count."""
        return [
            sentence for sentence in sentences if min_words <= sentence["word_count"] <= max_words
        ]

    def get_text_statistics(self, text: str) -> dict:
        """Get comprehensive text statistics."""
        if not text or not text.strip():
            return {
                "char_count": 0,
                "word_count": 0,
                "sentence_count": 0,
                "avg_words_per_sentence": 0,
                "avg_chars_per_sentence": 0,
            }

        sentences = self.tokenize_sentences(text)
        words = self.tokenize_words(text)

        sentence_count = len(sentences)
        word_count = len(words)
        char_count = len(text)

        return {
            "char_count": char_count,
            "word_count": word_count,
            "sentence_count": sentence_count,
            "avg_words_per_sentence": word_count / sentence_count if sentence_count > 0 else 0,
            "avg_chars_per_sentence": char_count / sentence_count if sentence_count > 0 else 0,
        }
