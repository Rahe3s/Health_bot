from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.routes.upload import (
    router as upload_router
)

from app.routes.chat import (
    router as chat_router
)

from app.routes.health import (
    router as health_router
)

from app.core.logger import (
    logger
)


# ===================================================
# FASTAPI APP
# ===================================================

app = FastAPI(
    title="AI Health Assistant API",
    version="1.0.0"
)


# ===================================================
# STARTUP EVENT
# ===================================================

@app.on_event("startup")
async def startup_event():

    logger.info(
        "AI Health Assistant API started"
    )


# ===================================================
# GLOBAL EXCEPTION HANDLER
# ===================================================

@app.exception_handler(Exception)
async def global_exception_handler(
    request,
    exc
):

    logger.exception(
        f"Unhandled Exception: {str(exc)}"
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": (
                "Internal server error"
            )
        }
    )


# ===================================================
# ROUTERS
# ===================================================

app.include_router(
    upload_router
)

app.include_router(
    chat_router
)

app.include_router(
    health_router
)