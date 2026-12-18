from openai import OpenAI

from app.core.config import (
    OPENAI_API_KEY
)

from app.core.logger import (
    logger
)

from app.core.exceptions import (
    LLMException
)


class LLMService:


    def __init__(self):

        self.client = OpenAI(
            api_key=OPENAI_API_KEY
        )


    def generate_response(
        self,
        prompt
    ):

        try:

            logger.info(
                "Generating LLM response"
            )


            # =======================================
            # LLM API CALL
            # =======================================

            response = (
                self.client.chat.completions.create(
                    model="gpt-4.1-mini",

                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],

                    temperature=0.2,

                    timeout=60
                )
            )


            logger.info(
                "LLM response generated successfully"
            )


            # =======================================
            # EXTRACT RESPONSE
            # =======================================

            answer = (
                response
                .choices[0]
                .message
                .content
            )


            # =======================================
            # VALIDATION
            # =======================================

            if not answer:

                raise LLMException(
                    "Empty response received "
                    "from LLM"
                )


            return answer


        except Exception as e:

            logger.exception(
                f"LLM generation failed: "
                f"{str(e)}"
            )

            raise LLMException(
                "Failed to generate "
                "AI response"
            )