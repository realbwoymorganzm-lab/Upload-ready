"""Upload Ready: an MCP server that prepares and checks YouTube upload text.

It calls no external APIs and saves nothing.
"""

import re
from typing import Annotated

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

TITLE_LIMIT = 100          # characters
DESCRIPTION_LIMIT = 5000   # bytes
TAGS_LIMIT = 500           # characters, counted the way YouTube counts them
HASHTAG_LIMIT = 60         # above this, YouTube ignores every hashtag
MANY_HASHTAGS = 15         # our own advice threshold, not a YouTube rule

GENRES = {
    "afrobeats": {
        "label": "Afrobeats",
        "hashtags": ["Afrobeats", "AfroPop", "AfricanMusic", "AfroVibes", "NewAfrobeats"],
        "tags": ["afrobeats", "afro beats", "afrobeat", "afro pop", "african music", "new afrobeats"],
    },
    "zamrock": {
        "label": "Zamrock",
        "hashtags": ["Zamrock", "ZambianMusic", "ZambianRock", "AfroRock", "PsychedelicRock"],
        "tags": ["zamrock", "zam rock", "zambian rock", "zambian music", "afro rock",
                 "african psychedelic rock"],
    },
    "dancehall": {
        "label": "Dancehall",
        "hashtags": ["Dancehall", "DancehallMusic", "AfroDancehall", "NewDancehall"],
        "tags": ["dancehall", "dance hall", "dancehall music", "afro dancehall", "new dancehall"],
    },
}
ALIASES = {"afrobeat": "afrobeats", "afro beats": "afrobeats",
           "zam rock": "zamrock", "dance hall": "dancehall"}

Name = Annotated[str, Field(description="Song or video name", max_length=200)]
Niche = Annotated[str, Field(description="Genre or niche: afrobeats, zamrock, dancehall, or any other",
                             max_length=60)]
Artist = Annotated[str, Field(description="Artist or channel name (optional)", max_length=80)]
Location = Annotated[str, Field(description="City or country (optional)", max_length=60)]
Keywords = Annotated[list[str] | None, Field(description="Extra words that truly describe the video",
                                             max_length=30)]

READ_ONLY = {"readOnlyHint": True, "openWorldHint": False}

mcp = FastMCP(
    "Upload Ready",
    instructions=(
        "Helps creators prepare YouTube upload text. Use make_upload_pack for a new video, "
        "check_upload before publishing, and the build tools to redo one part. "
        "Only add keywords that truly describe the video. Never promise views or subscribers."
    ),
)


# ---------- helpers ----------

def _clean(text: str) -> str:
    return " ".join(text.split())


def _required(value: str, message: str) -> str:
    value = _clean(value)
    if not any(c.isalnum() for c in value):
        raise ToolError(message)
    return value


def _preset(niche: str) -> dict | None:
    key = _clean(niche).casefold()
    return GENRES.get(ALIASES.get(key, key))


def _unique(items: list[str]) -> list[str]:
    seen, result = set(), []
    for item in items:
        if item and item.casefold() not in seen:
            seen.add(item.casefold())
            result.append(item)
    return result


def _hashtag(text: str) -> str:
    """'love in lusaka' -> '#LoveInLusaka'. Returns '' if nothing usable."""
    words = re.findall(r"[^\W_]+", text.replace("'", "").replace("’", ""))
    joined = "".join(w[0].upper() + w[1:] for w in words)
    if not any(c.isalpha() for c in joined) or len(joined) > 50:
        return ""
    return "#" + joined


def _find_hashtags(text: str) -> list[str]:
    text = re.sub(r"https?://\S+", " ", text)
    return re.findall(r"(?<![\w#])#(\w*[^\W\d_]\w*)", text)


def _clean_tag(text: str) -> str:
    return _clean(re.sub(r'[<>,#"]', " ", text))


def _tags_length(tags: list[str]) -> int:
    """Separators count, and a tag containing a space counts 2 extra (quotes)."""
    if not tags:
        return 0
    return sum(len(t) + (2 if " " in t else 0) for t in tags) + len(tags) - 1


def _hashtags(name, niche, artist, location, keywords, limit) -> list[str]:
    preset = _preset(niche)
    genre_tags = preset["hashtags"] if preset else [niche]
    ordered = [genre_tags[0], artist, name, location, *(keywords or []), *genre_tags[1:]]
    return _unique([_hashtag(item) for item in ordered])[:limit]


def _tags(name, niche, artist, location, keywords) -> list[str]:
    preset = _preset(niche)
    ordered = [name]
    if artist:
        ordered += [artist, f"{artist} {name}", artist.replace(" ", "")]
    ordered += [*(keywords or []), *(preset["tags"] if preset else [niche])]
    ordered.append(name.replace(" ", ""))
    if location:
        ordered += [location, f"{location} {niche}"]

    tags: list[str] = []
    for tag in _unique([_clean_tag(item) for item in ordered]):
        if len(tag) <= 100 and _tags_length(tags + [tag]) <= TAGS_LIMIT:
            tags.append(tag)
    return tags


def _check(title: str, description: str, tags: list[str]) -> dict:
    problems, warnings = [], []

    if not title.strip():
        problems.append("Add a title.")
    elif len(title) > TITLE_LIMIT:
        problems.append(f"Title is {len(title) - TITLE_LIMIT} characters too long.")
    if "<" in title or ">" in title:
        problems.append("Remove < and > from the title.")

    size = len(description.encode("utf-8"))
    if size > DESCRIPTION_LIMIT:
        problems.append(f"Description is {size - DESCRIPTION_LIMIT} bytes too long.")
    if "<" in description or ">" in description:
        problems.append("Remove < and > from the description.")
    if not description.strip():
        warnings.append("Description is empty. It matters more for discovery than tags.")

    for line in description.splitlines():
        parts = [p.strip() for p in line.split(",") if p.strip()]
        if len(parts) >= 15 and sum(map(len, parts)) / len(parts) < 30:
            warnings.append("Description has a long keyword list, which YouTube may treat as spam.")
            break

    tag_length = _tags_length(tags)
    if tag_length > TAGS_LIMIT:
        problems.append(f"Tags are {tag_length - TAGS_LIMIT} characters over the limit.")
    if len(_unique(tags)) < len([t for t in tags if t]):
        warnings.append("Some tags are repeated.")

    found = _find_hashtags(f"{title}\n{description}")
    if len(found) > HASHTAG_LIMIT:
        problems.append(f"{len(found)} hashtags: above {HASHTAG_LIMIT}, YouTube ignores all of them.")
    elif len(found) > MANY_HASHTAGS:
        warnings.append(f"{len(found)} hashtags is a lot. Fewer, relevant ones work better.")
    if len(_unique(found)) < len(found):
        warnings.append("Some hashtags are repeated.")

    return {
        "ready_to_upload": not problems,
        "problems": problems,
        "warnings": warnings,
        "counts": {
            "title_characters": f"{len(title)}/{TITLE_LIMIT}",
            "description_bytes": f"{size}/{DESCRIPTION_LIMIT}",
            "tag_characters": f"{tag_length}/{TAGS_LIMIT}",
            "hashtags": f"{len(found)}/{HASHTAG_LIMIT}",
        },
    }


# ---------- tools ----------

@mcp.tool(annotations=READ_ONLY)
def build_hashtags(
    name: Name,
    niche: Niche,
    artist: Artist = "",
    location: Location = "",
    keywords: Keywords = None,
    max_hashtags: Annotated[int, Field(ge=3, le=15)] = 8,
) -> dict:
    """Build a short, clean set of hashtags for a video."""
    name = _required(name, "Give the song or video name.")
    niche = _required(niche, "Give the genre or niche.")
    hashtags = _hashtags(name, niche, _clean(artist), _clean(location), keywords, max_hashtags)
    return {"hashtags": hashtags, "paste": " ".join(hashtags)}


@mcp.tool(annotations=READ_ONLY)
def build_tags(
    name: Name,
    niche: Niche,
    artist: Artist = "",
    location: Location = "",
    keywords: Keywords = None,
) -> dict:
    """Build video tags, including spelling variants, within YouTube's 500 character limit."""
    name = _required(name, "Give the song or video name.")
    niche = _required(niche, "Give the genre or niche.")
    tags = _tags(name, niche, _clean(artist), _clean(location), keywords)
    return {"tags": tags, "paste": ",".join(tags), "characters": f"{_tags_length(tags)}/{TAGS_LIMIT}"}


@mcp.tool(annotations=READ_ONLY)
def check_upload(
    title: Annotated[str, Field(description="Video title")],
    description: Annotated[str, Field(description="Video description")] = "",
    tags: Annotated[list[str] | None, Field(description="Video tags, one per item")] = None,
) -> dict:
    """Check a title, description, tags and hashtags before publishing."""
    return _check(title, description, [_clean(t) for t in tags or [] if t.strip()])


@mcp.tool(annotations=READ_ONLY)
def make_upload_pack(
    name: Name,
    niche: Niche,
    artist: Artist = "",
    location: Location = "",
    keywords: Keywords = None,
    intro: Annotated[str, Field(description="One or two sentences about the video (optional)",
                                max_length=2000)] = "",
) -> dict:
    """Make a ready-to-paste title, description, tags and hashtags, then check them."""
    name = _required(name, "Give the song or video name.")
    niche = _required(niche, "Give the genre or niche.")
    artist, location = _clean(artist), _clean(location)
    preset = _preset(niche)
    label = preset["label"] if preset else niche[0].upper() + niche[1:]

    title = f"{artist} - {name}" if artist else name
    if len(f"{title} | {label}") <= TITLE_LIMIT:
        title = f"{title} | {label}"

    opening = intro.strip() or (f"{name} by {artist}." if artist else f"{name}.")
    hashtags = _hashtags(name, niche, artist, location, keywords, 8)
    description = f"{opening}\n\n{' '.join(hashtags)}"
    tags = _tags(name, niche, artist, location, keywords)

    return {
        "title": title,
        "description": description,
        "tags_to_paste": ",".join(tags),
        "check": _check(title, description, tags),
    }


if __name__ == "__main__":
    mcp.run()
