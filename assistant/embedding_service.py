
from sentence_transformers import SentenceTransformer
import numpy as np


# Model configuration
MODEL_NAME = "all-MiniLM-L6-v2"

# Load the embedding model
print("Loading Sentence Transformer model...")

model = SentenceTransformer(MODEL_NAME)

print("Embedding model loaded successfully!")


def generate_embeddings(texts):
    """
    Convert a list of text strings into numerical embeddings.

    Args:
        texts: List of text strings.

    Returns:
        NumPy array containing embeddings.
    """

    if not texts:
        raise ValueError("Text list cannot be empty.")

    if any(not isinstance(text, str) or not text.strip()
           for text in texts):
        raise ValueError("All inputs must be non-empty strings.")

    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    return np.asarray(embeddings, dtype=np.float32)


def generate_chunk_embeddings(chunks):
    """
    Generate embeddings while preserving chunk metadata.

    Args:
        chunks: List of chunk dictionaries.

    Returns:
        Dictionary containing chunks and embeddings.
    """

    if not chunks:
        raise ValueError("No chunks provided.")

    texts = [chunk["text"] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    return {
        "chunks": chunks,
        "embeddings": embeddings,
        "embedding_dimension": embeddings.shape[1]
    }
