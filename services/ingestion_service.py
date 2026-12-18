from ingestion.parser_factory import (
    ParserFactory
)

from ingestion.cleaner import (
    TextCleaner
)

from ingestion.chunker import (
    TextChunker
)

from embeddings.embedding_service import (
    EmbeddingService
)

from vectordb.qdrant_service import (
    QdrantService
)

from app.core.logger import (
    logger
)

from app.core.exceptions import (
    IngestionException
)


class IngestionService:


    def __init__(self):


        self.chunker = TextChunker()

        self.embedding_service = (
            EmbeddingService()
        )

        self.qdrant_service = (
            QdrantService()
        )

        self.qdrant_service.create_collection()


    def ingest(
        self,
        file_path,
        file_name,
        session_id
    ):

        try:

            logger.info(
                f"Ingestion started for file: "
                f"{file_name}"
            )


            # =======================================
            # PARSER
            # =======================================

            parser = ParserFactory.get_parser(
                file_name
            )

            logger.info(
                f"Parser selected for file: "
                f"{file_name}"
            )


            # =======================================
            # EXTRACT TEXT
            # =======================================

            pages = parser.extract_text(
                file_path
            )

            logger.info(
                f"Extracted {len(pages)} pages "
                f"from file: {file_name}"
            )


            # =======================================
            # CHUNK PROCESSING
            # =======================================

            final_chunks = []


            for page_data in pages:

                cleaned = TextCleaner.clean(
                    page_data["text"]
                )

                chunks = self.chunker.chunk_text(
                    cleaned
                )

                logger.info(
                    f"Created {len(chunks)} chunks "
                    f"for page: "
                    f"{page_data['page']}"
                )


                embeddings = (
                    self.embedding_service
                    .generate_embeddings(
                        chunks
                    )
                )


                for chunk, embedding in zip(
                    chunks,
                    embeddings
                ):

                    final_chunks.append({
                        "text": chunk,
                        "embedding": embedding,
                        "page": page_data["page"],
                        "file_name": file_name,
                        "session_id": session_id
                    })


            logger.info(
                f"Total chunks prepared: "
                f"{len(final_chunks)}"
            )


            # =======================================
            # INSERT INTO QDRANT
            # =======================================

            self.qdrant_service.insert_chunks(
                final_chunks
            )

            logger.info(
                f"Chunks inserted into Qdrant "
                f"for session: {session_id}"
            )


            logger.info(
                f"Ingestion completed successfully "
                f"for file: {file_name}"
            )


        except Exception as e:

            logger.exception(
                f"Ingestion failed for "
                f"{file_name}: {str(e)}"
            )

            raise IngestionException(
                f"Failed to ingest file: "
                f"{file_name}"
            )