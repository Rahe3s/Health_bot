from services.rag_pipeline import RAGPipeline


pipeline = RAGPipeline()


response = pipeline.ask(
    question="What is the uric acid value?",
    session_id="test_session"
)

print("\n")
print(response)