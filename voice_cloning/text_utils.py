import re

def chunk_text(text, max_sentences=1):
    # First split by major sentence boundaries
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    sub_chunks = []
    for s in sentences:
        # If a sentence is very long and contains a comma, split it at commas
        # so the CPU TTS doesn't hang for 40+ seconds on a single piece.
        if len(s.split()) > 12 and ',' in s:
            parts = re.split(r'(?<=,)\s+', s)
            sub_chunks.extend(parts)
        else:
            sub_chunks.append(s)
            
    # Then group up to max_sentences chunks
    chunks = []
    for i in range(0, len(sub_chunks), max_sentences):
        chunks.append(" ".join(sub_chunks[i:i+max_sentences]))
    return chunks
