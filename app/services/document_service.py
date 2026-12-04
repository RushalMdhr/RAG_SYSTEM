"""Services for extracting text from uploaded documents."""
import pymupdf

def extract_text(content: bytes, file_type: str) -> str:
    """
    Extract text from PDF or TXT document bytes.

    Args:
        content: Raw document bytes.
        file_type: Document extension (.pdf or .txt).

    Returns:
        Extracted text.

    Raises:
        ValueError: If the document cannot be processed.
    """

    try:
        if file_type == ".pdf":
            with pymupdf.open(stream=content, filetype="pdf") as document:
                text = "\n".join(
                    page.get_text() for page in document
                )

        elif file_type == ".txt":
            text = content.decode("utf-8-sig")

        else:
            raise ValueError("Unsupported document format")

        if not text.strip():
            raise ValueError("No readable text found in document")

        return text.strip()

    except (pymupdf.FileDataError, UnicodeDecodeError) as exc:
        raise ValueError("Unable to read document content") from exc