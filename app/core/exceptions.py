# ===================================================
# BASE EXCEPTION
# ===================================================

class HealthBotException(Exception):

    def __init__(
        self,
        message
    ):

        self.message = message

        super().__init__(message)


# ===================================================
# INGESTION EXCEPTION
# ===================================================

class IngestionException(
    HealthBotException
):
    pass


# ===================================================
# RETRIEVAL EXCEPTION
# ===================================================

class RetrievalException(
    HealthBotException
):
    pass


# ===================================================
# LLM EXCEPTION
# ===================================================

class LLMException(
    HealthBotException
):
    pass


# ===================================================
# VECTOR DB EXCEPTION
# ===================================================

class VectorDBException(
    HealthBotException
):
    pass


# ===================================================
# VALIDATION EXCEPTION
# ===================================================

class ValidationException(
    HealthBotException
):
    pass