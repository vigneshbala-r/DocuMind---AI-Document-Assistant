
def split_text(text, chunk_size=1000, overlap=150):
    """
    Split text into smaller chunks with overlapping content.
    """

    if not text or not text.strip():
        return []

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be between 0 and chunk_size.")

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:

        end = min(start + chunk_size, text_length)

        # Try to end at a word boundary
        if end < text_length:
            boundary = text.rfind(" ", start, end)

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append({
                "text": chunk,
                "start_char": start,
                "end_char": end
            })

        if end >= text_length:
            break

        # Move forward while retaining overlapping characters
        start = end - overlap

    return chunks


def chunk_pages(pages, chunk_size=1000, overlap=150):
    """
    Split PDF pages into chunks while preserving page numbers.
    """

    all_chunks = []

    for page in pages:

        page_number = page["page_number"]
        page_text = page["text"]

        page_chunks = split_text(
            page_text,
            chunk_size=chunk_size,
            overlap=overlap
        )

        for chunk in page_chunks:

            all_chunks.append({
                "chunk_id": f"page_{page_number}_chunk_{len(all_chunks) + 1}",
                "page_number": page_number,
                "text": chunk["text"],
                "start_char": chunk["start_char"],
                "end_char": chunk["end_char"]
            })

    return all_chunks
