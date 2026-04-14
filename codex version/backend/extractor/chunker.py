def chunk_markdown(markdown_text: str, max_words: int = 800) -> list[str]:
    lines = markdown_text.splitlines()
    chunks: list[str] = []
    current_lines: list[str] = []
    current_words = 0

    for line in lines:
        words = len(line.split())
        if current_lines and current_words + words > max_words:
            chunks.append("\n".join(current_lines).strip())
            current_lines = []
            current_words = 0

        current_lines.append(line)
        current_words += words

    if current_lines:
        chunks.append("\n".join(current_lines).strip())

    return [chunk for chunk in chunks if chunk]

