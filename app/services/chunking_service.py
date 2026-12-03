
"""Text chunking strategies for document ingestion."""

from typing import Literal


ChunkingStrategy = Literal["fixed", "recursive"]


def fixed_size_chunking(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> list[str]:
    """Split text into fixed-size overlapping chunks."""

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks


def recursive_chunking(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> list[str]:
    """Split text using natural separators before falling back to characters."""

    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    separators = ["\n\n", "\n", ". ", " ", ""]

    def split_text(content: str, separator_index: int = 0) -> list[str]:

        content = content.strip()

        if not content:
            return []

        if len(content) <= chunk_size:
            return [content]

        separator = separators[separator_index]

        if separator_index == len(separators) - 1:
            return [
                content[i:i + chunk_size]
                for i in range(0, len(content), chunk_size)
            ]

        parts = content.split(separator)

        chunks = []
        current = ""

        for part in parts:
            candidate = (
                current + separator + part
                if current else part
            )

            if len(candidate) <= chunk_size:
                current = candidate
            else:
                if current:
                    chunks.append(current)

                if len(part) > chunk_size:
                    chunks.extend(
                        split_text(part, separator_index + 1)
                    )
                    current = ""
                else:
                    current = part

        if current:
            chunks.append(current)

        return chunks

    raw_chunks = split_text(text)

    # Add overlap between consecutive chunks.
    chunks = []

    for index, chunk in enumerate(raw_chunks):
        if index > 0 and overlap > 0:
            previous = raw_chunks[index - 1]
            prefix = previous[-overlap:]

            if len(prefix) < chunk_size:
                chunk = prefix + chunk

        chunks.append(chunk.strip())

    return chunks


def chunk_document(
    text: str,
    strategy: ChunkingStrategy,
    chunk_size: int = 1000,
    overlap: int = 200,
) -> list[str]:
    """Select and execute a document chunking strategy."""

    if not text.strip():
        raise ValueError("Cannot chunk empty text")

    if strategy == "fixed":
        return fixed_size_chunking(text, chunk_size, overlap)

    if strategy == "recursive":
        return recursive_chunking(text, chunk_size, overlap)

    raise ValueError("Unsupported chunking strategy")
