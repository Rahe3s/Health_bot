from embeddings.embedding_service import (
    EmbeddingService
)

from vectordb.qdrant_service import (
    QdrantService
)

from app.core.config import (
    COLLECTION_NAME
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
        limit=5
    ):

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
            # VECTOR SEARCH
            # =======================================

            results = (
                self.qdrant_service.client
                .query_points(
                    collection_name=COLLECTION_NAME,
                    query=query_embedding,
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

                if result.score < 0.4:

                    continue


                payload = result.payload


                # -----------------------------------
                # SESSION FILTER
                # -----------------------------------

                if (
                    payload["session_id"]
                    != session_id
                ):

                    continue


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