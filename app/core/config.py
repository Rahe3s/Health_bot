import os

from dotenv import load_dotenv


load_dotenv()


OPENAI_API_KEY = os.getenv(
    "OPENAI_API_KEY"
)

GROQ_API_KEY = os.getenv(
    "GROQ_API_KEY"
)

QDRANT_HOST = os.getenv(
    "QDRANT_HOST"
)

QDRANT_PORT = int(
    os.getenv("QDRANT_PORT")
)

COLLECTION_NAME = os.getenv(
    "COLLECTION_NAME"
)


CHUNK_SIZE = 500

CHUNK_OVERLAP = 100

TOP_K_RESULTS = 5

# Minimum cosine similarity for a retrieved chunk to be kept.
SCORE_THRESHOLD = float(
    os.getenv("SCORE_THRESHOLD", "0.4")
)

EMBEDDING_MODEL = (
    "sentence-transformers/all-MiniLM-L6-v2"
)