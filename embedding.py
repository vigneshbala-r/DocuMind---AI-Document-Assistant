
from assistant.pdf_processor import extract_pdf_text
from assistant.text_chunker import chunk_pages
from assistant.embedding_service import generate_chunk_embeddings


PDF_PATH = r"C:\Users\VIGNESH BALA R\Downloads\VigneshBalaR_Resume_.pdf"


if __name__ == "__main__":

    print("\n================================")
    print(" AI DOCUMENT ASSISTANT")
    print(" EMBEDDING GENERATION TEST")
    print("================================\n")

    try:

        # Step 1: Extract PDF text
        pdf_result = extract_pdf_text(PDF_PATH)

        # Step 2: Create text chunks
        chunks = chunk_pages(
            pdf_result["pages"],
            chunk_size=1000,
            overlap=150
        )

        print("Total chunks:", len(chunks))

        # Step 3: Generate embeddings
        result = generate_chunk_embeddings(chunks)

        embeddings = result["embeddings"]

        print("\nEmbedding generation successful!")

        print("\nEmbedding details:")
        print("--------------------------------")

        print("Total chunks:", len(result["chunks"]))
        print("Embedding shape:", embeddings.shape)
        print("Embedding dimensions:",
              result["embedding_dimension"])
        print("Data type:", embeddings.dtype)

        print("\nFirst chunk embedding:")
        print(embeddings[0])

        print("\nFirst chunk vector length:",
              len(embeddings[0]))

        print("\n--------------------------------")
        print("All embeddings generated successfully!")

    except Exception as error:

        print("\nEmbedding generation failed.")
        print("Error:", error)
