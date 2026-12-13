
import json
from pathlib import Path

import faiss
import numpy as np


# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
VECTOR_STORE_DIR = BASE_DIR / "vector_store"

INDEX_PATH = VECTOR_STORE_DIR / "document.index"
METADATA_PATH = VECTOR_STORE_DIR / "metadata.json"


def create_vector_index(embeddings):
    """
    Create a FAISS index using normalized embeddings.
    Inner product search gives cosine similarity
    when vectors are normalized.
    """

    embeddings = np.asarray(embeddings, dtype=np.float32)

    if embeddings.ndim != 2 or embeddings.shape[0] == 0:
        raise ValueError("Embeddings must be a non-empty 2D array.")

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    return index


def save_vector_store(index, chunks):
    """
    Save the FAISS index and corresponding chunk metadata.
    """

    VECTOR_STORE_DIR.mkdir(parents=True, exist_ok=True)

    if index.ntotal != len(chunks):
        raise ValueError("Index and chunk counts do not match.")

    faiss.write_index(index, str(INDEX_PATH))

    with open(METADATA_PATH, "w", encoding="utf-8") as file:
        json.dump(chunks, file, ensure_ascii=False, indent=4)

    print("FAISS index saved successfully!")
    print("Metadata saved successfully!")


def load_vector_store():
    """
    Load the saved FAISS index and chunk metadata.
    """

    if not INDEX_PATH.exists():
        raise FileNotFoundError("FAISS index does not exist.")

    if not METADATA_PATH.exists():
        raise FileNotFoundError("Metadata file does not exist.")

    index = faiss.read_index(str(INDEX_PATH))

    with open(METADATA_PATH, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    if index.ntotal != len(chunks):
        raise ValueError("Stored index and metadata are inconsistent.")

    return index, chunks


def delete_vector_store():
    """
    Delete the FAISS index and metadata.
    """

    if INDEX_PATH.exists():
        INDEX_PATH.unlink()
        print("FAISS index deleted successfully!")

    if METADATA_PATH.exists():
        METADATA_PATH.unlink()
        print("Metadata deleted successfully!")


def search_vector_store(query_embedding, index, chunks, top_k=3):
    """
    Search for the most relevant document chunks.
    """

    query_embedding = np.asarray(
        query_embedding,
        dtype=np.float32
    )

    if query_embedding.ndim == 1:
        query_embedding = query_embedding.reshape(1, -1)

    if query_embedding.ndim != 2 or query_embedding.shape[0] != 1:
        raise ValueError("Provide exactly one query embedding.")

    if query_embedding.shape[1] != index.d:
        raise ValueError("Query embedding dimension does not match index.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if index.ntotal == 0:
        return []

    top_k = min(top_k, index.ntotal)

    scores, indices = index.search(query_embedding, top_k)

    results = []

    for score, idx in zip(scores[0], indices[0]):

        if idx == -1:
            continue

        results.append({
            "chunk": chunks[int(idx)],
            "similarity_score": float(score)
        })

    return results
