
from assistant.pdf_processor import extract_pdf_text
from assistant.text_chunker import chunk_pages
from assistant.embedding_service import (
    generate_chunk_embeddings,
    generate_embeddings
)

from assistant.faiss_store import (
    create_vector_index,
    save_vector_store,
    load_vector_store,
    search_vector_store
)


PDF_PATH = r"C:\Users\VIGNESH BALA R\Downloads\VigneshBalaR_Resume_.pdf"


if __name__ == "__main__":

    print("\n================================")
    print(" AI DOCUMENT ASSISTANT")
    print(" FAISS VECTOR DATABASE TEST")
    print("================================\n")

    try:

        # STEP 1: Extract PDF text
        pdf_result = extract_pdf_text(PDF_PATH)

        # STEP 2: Create chunks
        chunks = chunk_pages(
            pdf_result["pages"],
            chunk_size=1000,
            overlap=150
        )

        print("Total chunks:", len(chunks))

        # STEP 3: Generate embeddings
        embedding_result = generate_chunk_embeddings(chunks)

        embeddings = embedding_result["embeddings"]

        print("Embeddings generated:", embeddings.shape)

        # STEP 4: Create FAISS index
        index = create_vector_index(embeddings)

        print("\nFAISS index created!")
        print("Stored vectors:", index.ntotal)
        print("Vector dimensions:", index.d)

        # STEP 5: Save index and metadata
        save_vector_store(index, chunks)

        # STEP 6: Load saved index
        loaded_index, loaded_chunks = load_vector_store()

        print("\nFAISS index loaded successfully!")

        # STEP 7: Search using a question
        query = "What programming languages and technical skills does Vignesh know?"

        query_embedding = generate_embeddings([query])

        results = search_vector_store(
            query_embedding,
            loaded_index,
            loaded_chunks,
            top_k=3
        )

        print("\nSearch query:")
        print(query)

        print("\nMost relevant results:")
        print("--------------------------------")

        for number, result in enumerate(results, start=1):

            print("\nResult:", number)

            print(
                "Chunk ID:",
                result["chunk"]["chunk_id"]
            )

            print(
                "Page:",
                result["chunk"]["page_number"]
            )

            print(
                "Similarity score:",
                round(result["similarity_score"], 4)
            )

            print("\nRetrieved content:")
            print(result["chunk"]["text"])

            print("--------------------------------")

        print("\nFAISS testing completed successfully!")

    except Exception as error:

        print("\nFAISS testing failed.")
        print("Error:", error)
