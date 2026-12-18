from sentence_transformers import (
    SentenceTransformer
)

from app.core.config import (
    EMBEDDING_MODEL
)


# ---------------------------------------------------
# LOAD MODEL ONLY ONCE
# ---------------------------------------------------

embedding_model = SentenceTransformer(
    EMBEDDING_MODEL
)


class EmbeddingService:

    def generate_embeddings(
        self,
        text
    ):

        embedding = embedding_model.encode(
            text
        )

        return embedding.tolist()