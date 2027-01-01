"""One MiniLM instance for documents and questions. Unit vectors make dot = cosine."""

import numpy as np
from sentence_transformers import SentenceTransformer


class Retriever:
    def __init__(self, path):
        self.encoder = SentenceTransformer(
            str(path), device="cpu", local_files_only=True
        )
        if self.encoder.get_sentence_embedding_dimension() != 384:
            raise RuntimeError("Expected 384-dimensional MiniLM embeddings")

    def embed(self, inputs):
        return self.encoder.encode(
            inputs,
            batch_size=16,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )

    def search(self, question, matrix):
        query = self.embed([question])[0]
        scores = np.clip(matrix @ query, -1, 1)
        return [
            (int(i), float(scores[i])) for i in np.argsort(-scores, kind="stable")[:3]
        ]
