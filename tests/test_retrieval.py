from embeddings.embedding_service import EmbeddingService
from vectordb.qdrant_service import QdrantService

from app.core.config import COLLECTION_NAME


embedding_service = EmbeddingService()

qdrant_service = QdrantService()


query = "What is the uric acid value?"


query_embedding = embedding_service.generate_embedding(
    query
)


results = qdrant_service.client.query_points(
    collection_name=COLLECTION_NAME,
    query=query_embedding,
    limit=3
).points


for result in results:

    print("\n====================")
    print("SCORE:", result.score)

    payload = result.payload

    print("FILE:", payload["file_name"])
    print("PAGE:", payload["page"])

    print("\nTEXT:")
    print(payload["text"][:500])