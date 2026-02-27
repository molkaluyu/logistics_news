"""HTML simplification module for reducing noise before LLM extraction."""

import re

from bs4 import BeautifulSoup, Tag


# Tags to remove completely (including their content)
REMOVE_TAGS = {
    "script", "style", "noscript", "iframe", "svg", "img",
    "video", "audio", "meta", "link", "header", "footer", "nav",
}

MAX_OUTPUT_LENGTH = 30000


def simplify_html(raw_html: str, keep_links: bool = True) -> str:
    """Simplify raw HTML by stripping noise tags, optionally converting links
    to markdown format, and compressing whitespace.

    Args:
        raw_html: The original HTML string.
        keep_links: If True, convert ``<a>`` tags to ``[text](href)`` markdown
            format. If False, replace ``<a>`` tags with their text content only.

    Returns:
        A cleaned plain-text string, truncated to at most 30 000 characters.
    """
    if not raw_html or not raw_html.strip():
        return ""

    soup = BeautifulSoup(raw_html, "lxml")

    # 1. Remove unwanted tags and their content
    for tag_name in REMOVE_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()

    # 2. Process <a> tags
    for a_tag in soup.find_all("a"):
        if not isinstance(a_tag, Tag):
            continue
        text = a_tag.get_text(strip=True)
        href = a_tag.get("href", "")
        if keep_links and href:
            a_tag.replace_with(f"[{text}]({href})")
        else:
            a_tag.replace_with(text)

    # 3. Extract plain text
    text = soup.get_text(separator="\n")

    # 4. Compress consecutive blank lines into a single blank line
    text = re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", text)

    # Strip leading/trailing whitespace
    text = text.strip()

    # 5. Truncate to MAX_OUTPUT_LENGTH characters
    if len(text) > MAX_OUTPUT_LENGTH:
        text = text[:MAX_OUTPUT_LENGTH]

    return text
