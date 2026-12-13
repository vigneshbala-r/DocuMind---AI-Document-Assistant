
import sys

from assistant.pdf_processor import extract_pdf_text


if __name__ == "__main__":

    print("\n================================")
    print(" AI DOCUMENT ASSISTANT")
    print(" PDF EXTRACTION TEST")
    print("================================\n")

    if len(sys.argv) < 2:
        print("Please provide a PDF file path.")
        print("\nExample:")
        print('python test_pdf.py "C:\\Documents\\sample.pdf"')
        sys.exit(1)

    pdf_path = sys.argv[1]

    try:
        result = extract_pdf_text(pdf_path)

        print("PDF extraction successful!\n")

        print("Filename:", result["filename"])
        print("Total pages:", result["page_count"])
        print("Pages with text:", len(result["pages"]))

        print("\nExtracted text:")
        print("--------------------------------")

        # Display up to the first 2000 characters
        print(result["full_text"][:2000])

        print("\n--------------------------------")
        print("Total extracted characters:",
              len(result["full_text"]))

    except Exception as error:
        print("\nPDF extraction failed.")
        print("Error:", error)
