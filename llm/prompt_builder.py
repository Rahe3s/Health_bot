class PromptBuilder:

    @staticmethod
    def build_prompt(
        query,
        context_chunks,
        chat_history
    ):

        context_text = "\n\n".join([
            chunk["text"]
            for chunk in context_chunks
        ])


        history_text = "\n".join([
            f"{msg['role']}: {msg['content']}"
            for msg in chat_history
        ])


        prompt = f"""
You are an AI Health Assistant.

Your role:
- Answer ONLY from the provided medical report context
- Do NOT hallucinate
- Do NOT invent medical values
- If information is unavailable, say so clearly
- Do NOT provide dangerous diagnosis claims
- Be concise and medically accurate
- Use simple patient-friendly explanations

CHAT HISTORY:
{history_text}


MEDICAL REPORT CONTEXT:
{context_text}


USER QUESTION:
{query}


ANSWER:
"""

        return prompt