from retrieval.retriever import (
    Retriever
)

from llm.prompt_builder import (
    PromptBuilder
)

from llm.llm_service import (
    LLMService
)

from memory.memory_manager import (
    MemoryManager
)

from app.core.logger import (
    logger
)


class RAGPipeline:


    def __init__(self):

        self.retriever = Retriever()

        self.llm_service = LLMService()


    def ask(
        self,
        question,
        session_id
    ):

        try:

            logger.info(
                f"RAG pipeline started "
                f"for session: {session_id}"
            )


            # =======================================
            # MEMORY
            # =======================================

            memory = (
                MemoryManager.get_memory(
                    session_id
                )
            )


            # =======================================
            # RETRIEVAL
            # =======================================

            retrieved_chunks = (
                self.retriever.retrieve(
                    query=question,
                    session_id=session_id
                )
            )


            logger.info(
                f"Retrieved "
                f"{len(retrieved_chunks)} "
                f"relevant chunks"
            )


            history = memory.get_history()

            # =======================================
            # NO CONTEXT SAFETY
            # =======================================

            if not retrieved_chunks and not history:

                logger.warning(
                    "No relevant medical "
                    "context found"
                )

                return {
                    "answer": (
                        "I could not find relevant "
                        "information in the uploaded "
                        "medical report."
                    ),
                    "sources": []
                }


            # =======================================
            # CHAT HISTORY
            # =======================================

            history = memory.get_history()


            logger.info(
                f"Loaded "
                f"{len(history)} "
                f"chat history messages"
            )


            # =======================================
            # PROMPT BUILDING
            # =======================================

            prompt = (
                PromptBuilder.build_prompt(
                    query=question,
                    context_chunks=retrieved_chunks,
                    chat_history=history
                )
            )


            logger.info(
                "Prompt built successfully"
            )


            # =======================================
            # LLM RESPONSE
            # =======================================

            response = (
                self.llm_service.generate_response(
                    prompt
                )
            )


            logger.info(
                "LLM response generated"
            )


            # =======================================
            # MEMORY UPDATE
            # =======================================

            memory.add_message(
                "user",
                question
            )

            memory.add_message(
                "assistant",
                response
            )


            logger.info(
                "Chat memory updated"
            )


            # =======================================
            # SOURCE CITATIONS
            # =======================================

            sources = []


            for chunk in retrieved_chunks:

                source = (
                    f"{chunk['file_name']} "
                    f"(Page {chunk['page']})"
                )

                if source not in sources:

                    sources.append(source)


            logger.info(
                f"Prepared "
                f"{len(sources)} "
                f"source citations"
            )


            # =======================================
            # FINAL RESPONSE
            # =======================================

            return {
                "answer": response,
                "sources": sources
            }


        except Exception as e:

            logger.exception(
                f"RAG pipeline failed: "
                f"{str(e)}"
            )

            return {
                "answer": (
                    "An error occurred while "
                    "processing your request."
                ),
                "sources": []
            }