"""
Chunker utility: split Markdown text into ~800-word chunks.
Splits on heading boundaries when possible.
"""

import re


_WORD_LIMIT = 800


def chunk_markdown(markdown: str) -> list[str]:
    """
    Split a Markdown string into chunks of approximately 800 words.

    Chunks are split preferentially at heading boundaries (# / ## / ###).
    If a single section exceeds the word limit it is further split by
    paragraph.

    Args:
        markdown: Full Markdown text.

    Returns:
        List of Markdown chunk strings.
    """
    if not markdown.strip():
        return []

    # Split on headings — keep the heading line as the first line of each block
    sections = re.split(r"(?m)^(?=#{1,3} )", markdown)
    sections = [s.strip() for s in sections if s.strip()]

    chunks: list[str] = []
    current_chunk: list[str] = []
    current_words = 0

    for section in sections:
        section_words = len(section.split())

        if current_words + section_words <= _WORD_LIMIT:
            current_chunk.append(section)
            current_words += section_words
        else:
            # Flush current chunk
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_words = 0

            # If the section itself is too big, split by paragraph
            if section_words > _WORD_LIMIT:
                paragraphs = re.split(r"\n{2,}", section)
                para_buffer: list[str] = []
                para_words = 0
                for para in paragraphs:
                    pw = len(para.split())
                    if para_words + pw > _WORD_LIMIT and para_buffer:
                        chunks.append("\n\n".join(para_buffer))
                        para_buffer = [para]
                        para_words = pw
                    else:
                        para_buffer.append(para)
                        para_words += pw
                if para_buffer:
                    # carry remainder into current chunk
                    current_chunk = para_buffer
                    current_words = para_words
            else:
                current_chunk = [section]
                current_words = section_words

    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    return chunks
