
from assistant.pdf_processor import extract_pdf_text
from assistant.text_chunker import chunk_pages


PDF_PATH = r"C:\Users\VIGNESH BALA R\Downloads\VigneshBalaR_Resume_.pdf"


if __name__ == "__main__":

    print("\n================================")
    print(" AI DOCUMENT ASSISTANT")
    print(" TEXT CHUNKING TEST")
    print("================================\n")

    try:
        # Step 1: Extract PDF text
        pdf_result = extract_pdf_text(PDF_PATH)

        # Step 2: Divide extracted text into chunks
        chunks = chunk_pages(
            pdf_result["pages"],
            chunk_size=1000,
            overlap=150
        )

        print("Text chunking successful!\n")

        print("Filename:", pdf_result["filename"])
        print("Total pages:", pdf_result["page_count"])
        print("Total characters:", len(pdf_result["full_text"]))
        print("Total chunks:", len(chunks))

        print("\nChunk details:")
        print("--------------------------------")

        for chunk in chunks:

            print("\nChunk ID:", chunk["chunk_id"])
            print("Page number:", chunk["page_number"])
            print("Start character:", chunk["start_char"])
            print("End character:", chunk["end_char"])
            print("Chunk length:", len(chunk["text"]))

            print("\nChunk content:")
            print(chunk["text"][:300])
            print("--------------------------------")

    except Exception as error:

        print("\nText chunking failed.")
        print("Error:", error)
