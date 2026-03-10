import os
from langchain_openai import ChatOpenAI

class LLMSingleton:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(LLMSingleton, cls).__new__(cls)
            # Inizializza il client vLLM solo la prima volta
            cls._instance.llm = ChatOpenAI(
                openai_api_base=os.getenv("OPENAI_API_BASE", "http://vllm-backend:8000/v1"),
                openai_api_key="empty",
                model_name=os.getenv("MODEL_NAME", "Qwen/Qwen2.5-7B-Instruct"),
                streaming=True,
                temperature=0.7
            )
        return cls._instance

llm_manager = LLMSingleton()