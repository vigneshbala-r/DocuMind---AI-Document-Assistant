
from pathlib import Path
import pymupdf


def extract_pdf_text(pdf_path):
    """
    Extract text from a PDF file, page by page.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Dictionary containing filename, page count,
        extracted pages, and complete text.
    """

    pdf_path = Path(pdf_path)

    # Check whether the file exists
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    # Check file extension
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    pages = []
    full_text = []

    try:
        # Open PDF
        with pymupdf.open(pdf_path) as document:

            if document.is_encrypted:
                raise ValueError(
                    "This PDF is password-protected. "
                    "Please provide an unlocked PDF."
                )

            page_count = len(document)

            if page_count == 0:
                raise ValueError("The PDF contains no pages.")

            # Extract text from every page
            for page_number, page in enumerate(document, start=1):

                page_text = page.get_text("text").strip()

                if page_text:
                    pages.append({
                        "page_number": page_number,
                        "text": page_text
                    })

                    full_text.append(page_text)

        combined_text = "\n\n".join(full_text)

        # Detect scanned PDFs or PDFs without extractable text
        if not combined_text.strip():
            raise ValueError(
                "No extractable text was found. "
                "This may be a scanned PDF and require OCR."
            )

        return {
            "filename": pdf_path.name,
            "page_count": page_count,
            "pages": pages,
            "full_text": combined_text
        }

    except (FileNotFoundError, ValueError):
        raise

    except Exception as error:
        raise RuntimeError(
            f"Could not process PDF: {error}"
        ) from error
