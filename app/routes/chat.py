from fastapi import (
    APIRouter,
    HTTPException
)

from app.schemas.chat_schema import (
    ChatRequest
)

from services.rag_pipeline import (
    RAGPipeline
)

from app.core.logger import (
    logger
)


router = APIRouter()

pipeline = RAGPipeline()


# ===================================================
# CHAT ROUTE
# ===================================================

@router.post("/chat")
def chat(
    request: ChatRequest
):

    try:

        logger.info(
            f"Chat request received "
            f"for session: "
            f"{request.session_id}"
        )


        # ===========================================
        # VALIDATE REQUEST
        # ===========================================

        if not request.question.strip():

            raise HTTPException(
                status_code=400,
                detail="Question cannot be empty"
            )


        logger.info(
            f"Processing question: "
            f"{request.question}"
        )


        # ===========================================
        # RAG PIPELINE
        # ===========================================

        result = pipeline.ask(
            question=request.question,
            session_id=request.session_id
        )


        logger.info(
            f"Chat response generated "
            f"for session: "
            f"{request.session_id}"
        )


        # ===========================================
        # RESPONSE
        # ===========================================

        return {
            "success": True,
            "response": result["answer"],
            "sources": result["sources"]
        }


    except HTTPException as e:

        logger.warning(
            f"Chat validation failed: "
            f"{str(e.detail)}"
        )

        raise e


    except Exception as e:

        logger.exception(
            f"Chat route failed: "
            f"{str(e)}"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Failed to process "
                "chat request"
            )
        )