
from assistant.rag_service import ask_question

print("\n================================")
print(" AI DOCUMENT ASSISTANT")
print(" RAG QUESTION ANSWERING TEST")
print("================================\n")

question = (
    "What programming languages and technical "
    "skills does Vignesh know?"
)

print("User Question:")
print(question)

print("\nGenerating answer using RAG...\n")

try:
    result = ask_question(question, top_k=3)

    print("================================")
    print(" GENERATED ANSWER")
    print("================================\n")

    print(result["answer"])

    print("\n================================")
    print(" SOURCE REFERENCES")
    print("================================\n")

    for source in result["sources"]:
        print("Chunk ID:", source["chunk_id"])
        print("Page:", source["page_number"])
        print("Similarity:", source["similarity_score"])
        print("--------------------------------")

    print("\nRAG TEST COMPLETED SUCCESSFULLY!")

except Exception as error:
    print("\nRAG TEST FAILED!")
    print("Error:", error)
