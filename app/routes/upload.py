import os
import uuid

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException
)

from services.ingestion_service import (
    IngestionService
)

from app.core.logger import (
    logger
)

from app.core.exceptions import (
    IngestionException
)


router = APIRouter()


# ===================================================
# SUPPORTED FILE TYPES
# ===================================================

SUPPORTED_EXTENSIONS = [
    "pdf",
    "docx",
    "xlsx",
    "xls"
]


# ===================================================
# UPLOAD ROUTE
# ===================================================

@router.post("/upload")
async def upload_report(
    file: UploadFile = File(...)
):

    try:

        logger.info(
            f"Upload request received: "
            f"{file.filename}"
        )


        # ===========================================
        # VALIDATE FILE
        # ===========================================

        if not file.filename:

            raise HTTPException(
                status_code=400,
                detail="File name missing"
            )


        extension = (
            file.filename
            .split(".")[-1]
            .lower()
        )


        if extension not in SUPPORTED_EXTENSIONS:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Unsupported file format"
                )
            )


        logger.info(
            f"Validated file type: "
            f"{extension}"
        )


        # ===========================================
        # CREATE SESSION
        # ===========================================

        session_id = str(
            uuid.uuid4()
        )


        logger.info(
            f"Generated session ID: "
            f"{session_id}"
        )


        # ===========================================
        # CREATE UPLOAD DIRECTORY
        # ===========================================

        upload_dir = "storage/uploads"

        os.makedirs(
            upload_dir,
            exist_ok=True
        )


        # ===========================================
        # SAVE FILE
        # ===========================================

        file_path = os.path.join(
            upload_dir,
            file.filename
        )


        with open(file_path, "wb") as f:

            content = await file.read()

            f.write(content)


        logger.info(
            f"File saved successfully: "
            f"{file_path}"
        )


        # ===========================================
        # INGESTION
        # ===========================================

        ingestion_service = (
            IngestionService()
        )


        ingestion_service.ingest(
            file_path=file_path,
            file_name=file.filename,
            session_id=session_id
        )


        logger.info(
            f"File ingestion completed "
            f"for session: {session_id}"
        )


        # ===========================================
        # RESPONSE
        # ===========================================

        return {
            "success": True,
            "message": (
                "Report processed successfully"
            ),
            "session_id": session_id
        }


    except HTTPException as e:

        logger.warning(
            f"Upload validation failed: "
            f"{str(e.detail)}"
        )

        raise e


    except IngestionException as e:

        logger.exception(
            f"Ingestion failed: {str(e)}"
        )

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


    except Exception as e:

        logger.exception(
            f"Upload route failed: "
            f"{str(e)}"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Failed to process "
                "uploaded report"
            )
        )