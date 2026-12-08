def collect_tag_counts(references) -> dict[str, int]:
    """Count how many references use each tag (case-insensitive).

    Returns the tags in alphabetical order, in the form they were first saved.
    """
    counts: dict[str, int] = {}
    names: dict[str, str] = {}
    for reference in references:
        seen: set[str] = set()
        for part in (reference.tags or "").split(","):
            tag = part.strip()
            key = tag.casefold()
            if not tag or key in seen:
                continue
            seen.add(key)
            names.setdefault(key, tag)
            counts[key] = counts.get(key, 0) + 1
    return {names[key]: counts[key] for key in sorted(counts)}


def list_tags(repository, io) -> None:
    """Print every tag in use and how many references have it."""
    tag_counts = collect_tag_counts(repository.find_all())
    if not tag_counts:
        io.write("Ei tageja.")
        return
    io.write("Tallennetut tagit:")
    for tag, count in tag_counts.items():
        io.write(f"{tag} ({count})")
