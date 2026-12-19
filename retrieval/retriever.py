from embeddings.embedding_service import (
    EmbeddingService
)

from vectordb.qdrant_service import (
    QdrantService
)

from qdrant_client.models import (
    FieldCondition,
    Filter,
    MatchValue
)

from app.core.config import (
    COLLECTION_NAME,
    SCORE_THRESHOLD
)

from app.core.logger import (
    logger
)

from app.core.exceptions import (
    RetrievalException
)


class Retriever:


    def __init__(self):

        self.embedding_service = (
            EmbeddingService()
        )

        self.qdrant_service = (
            QdrantService()
        )


    def retrieve(
        self,
        query,
        session_id,
        limit=5,
        score_threshold=None
    ):

        if score_threshold is None:

            score_threshold = SCORE_THRESHOLD

        try:

            logger.info(
                f"Retrieval started for query: "
                f"{query}"
            )


            # =======================================
            # QUERY EMBEDDING
            # =======================================

            query_embedding = (
                self.embedding_service
                .generate_embeddings(
                    [query]
                )[0]
            )


            logger.info(
                "Query embedding generated"
            )


            # =======================================
            # VECTOR SEARCH (scoped to this session)
            # =======================================
            # The session filter runs inside Qdrant, so the top-k
            # is taken from this report's chunks only. Filtering
            # after a global top-k let other uploads crowd them out.

            session_filter = Filter(
                must=[
                    FieldCondition(
                        key="session_id",
                        match=MatchValue(value=session_id)
                    )
                ]
            )

            results = (
                self.qdrant_service.client
                .query_points(
                    collection_name=COLLECTION_NAME,
                    query=query_embedding,
                    query_filter=session_filter,
                    limit=limit
                )
                .points
            )


            logger.info(
                f"Retrieved {len(results)} "
                f"raw vector matches"
            )


            # =======================================
            # FILTER RESULTS
            # =======================================

            final_results = []


            for result in results:


                # -----------------------------------
                # SCORE THRESHOLD
                # -----------------------------------

                if result.score < score_threshold:

                    continue


                payload = result.payload


                final_results.append({
                    "score": result.score,
                    "text": payload["text"],
                    "page": payload["page"],
                    "file_name": payload["file_name"]
                })


            logger.info(
                f"Final relevant chunks: "
                f"{len(final_results)}"
            )


            return final_results


        except Exception as e:

            logger.exception(
                f"Retrieval failed: {str(e)}"
            )

            raise RetrievalException(
                "Failed to retrieve "
                "relevant medical context"
            )