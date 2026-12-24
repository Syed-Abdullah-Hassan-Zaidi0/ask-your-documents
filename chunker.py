# Splits the pages of a document into chunks: pieces of text that are small enough to search.
# Used by: split_documents.py (and later by the app, for uploaded files).
#
# A "part" is one paragraph, heading or table, before it goes into a chunk.
# Every chunk stays on one page, so that its page number is always exact.

import re

from config import MAX_CHUNK_WORDS, MIN_CHUNK_WORDS, MIN_LAST_CHUNK_WORDS, OVERLAP_WORDS


def split_pages(pages):
    """Split all pages of ONE document into chunks."""
    chunks = []
    section = ""  # A section often continues on the next page, so we remember its name
    for page in pages:
        parts = get_parts(page["blocks"], section)
        if not parts:  # An empty page
            continue
        section = parts[-1]["section"]
        for number, chunk_parts in enumerate(group_parts(parts), start=1):
            chunks.append({
                "id": f"{page['document']}-p{page['page']}-c{number}",
                "document": page["document"],
                "page": page["page"],
                "section": find_main_section(chunk_parts),
                "text": "\n".join(part["text"] for part in chunk_parts),
            })
    return chunks


def find_main_section(parts):
    """Return the section with the most words in a chunk. Short sections often share one chunk."""
    words_per_section = {}
    for part in parts:
        section = part["section"]
        words_per_section[section] = words_per_section.get(section, 0) + count_words([part])
    return max(words_per_section, key=words_per_section.get)


def get_parts(blocks, section):
    """Turn the blocks of a page into parts, and give each part the name of its section."""
    parts = []
    if len(blocks) == 1 and blocks[0]["type"] == "table":
        # A statistics page. Its own title is better than the last heading of the chapter.
        section = get_page_title(blocks[0]["text"])
    for block in blocks:
        if block["type"] == "margin":  # The running title and page number are on every page
            continue
        text = block["text"]
        if block["type"] != "table":
            text = join_lines(text)
        if block["type"] == "heading":
            section = text
        parts.append({"type": block["type"], "section": section, "text": text})
    return parts


def get_page_title(table_text):
    """Return the first two lines of a statistics page, such as: TABLE 7.4 AVERAGE PRICES"""
    first_lines = " ".join(table_text.split("\n")[:2])
    return " ".join(first_lines.split())


def join_lines(text):
    """Join the printed lines of a paragraph into one line."""
    # "high-" + "speed" must become "high-speed", but a dash between two words keeps its spaces
    text = re.sub(r"(\w)-\n", r"\1-", text)
    return text.replace("\n", " ")


def group_parts(parts):
    """Put the parts of one page into groups. Every group becomes one chunk."""
    groups = []
    group = []
    for part in parts:
        too_big = count_words(group) + count_words([part]) > MAX_CHUNK_WORDS
        new_section = part["type"] == "heading" and count_words(group) >= MIN_CHUNK_WORDS
        if has_content(group) and (too_big or new_section):
            next_group = start_next_group(group, too_big)
            groups.append(group)
            group = next_group
        group.append(part)
    groups.append(group)
    return join_small_rest(groups)


def has_content(group):
    """Check if a group has more than headings. A heading alone must not become a chunk."""
    return any(part["type"] != "heading" for part in group)


def count_words(parts):
    """Count the words of a list of parts."""
    return sum(len(part["text"].split()) for part in parts)


def start_next_group(group, too_big):
    """Return the parts that the next chunk starts with: moved headings, or a small overlap."""
    moved_headings = []
    while len(group) > 1 and group[-1]["type"] == "heading":
        moved_headings.insert(0, group.pop())  # A heading must stay with the text below it
    if moved_headings:
        return moved_headings
    if too_big and group[-1]["type"] == "text":
        last_words = group[-1]["text"].split()[-OVERLAP_WORDS:]
        return [{**group[-1], "type": "overlap", "text": " ".join(last_words)}]
    return []  # A new section needs no overlap, and a table must not be cut


def join_small_rest(groups):
    """Add a very small last group to the group before it, because alone it says too little."""
    if len(groups) < 2 or count_words(groups[-1]) >= MIN_LAST_CHUNK_WORDS:
        return groups
    rest = [part for part in groups[-1] if part["type"] != "overlap"]  # Do not repeat text
    groups[-2] += rest
    return groups[:-1]
