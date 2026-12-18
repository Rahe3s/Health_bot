from memory.chat_memory import ChatMemory


class MemoryManager:

    _memories = {}

    @classmethod
    def get_memory(
        cls,
        session_id
    ):

        if session_id not in cls._memories:

            cls._memories[session_id] = (
                ChatMemory()
            )

        return cls._memories[session_id]