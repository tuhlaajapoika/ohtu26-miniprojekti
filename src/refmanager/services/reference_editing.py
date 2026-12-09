
import os
from dataclasses import replace

from refmanager.exceptions import UserQuitException
from refmanager.models.reference import (
    AUTHOR_TYPE_ORGANIZATION,
    AUTHOR_TYPE_PERSON,
)
from refmanager.models.reference_dto import ReferenceDTO
from refmanager.services.reference_dto_formatter import format_reference_dto


def edit_reference(
    repository,
    io,
    extra_fields,
    tags: list[str] | None = None,
):
    if tags is not None:
        _edit_matching_tag(repository, io, tags)
        return

    reference = _select_reference_to_edit(repository, io)
    if reference is None:
        return

    _when_editing_reference(repository, io, extra_fields, reference)


def _split_tags(raw_tags: str | None) -> list[str]:
    if not raw_tags:
        return []
    return [part.strip() for part in raw_tags.split(",") if part.strip()]


def _collect_saved_tags(repository) -> list[str]:
    unique_tags: dict[str, str] = {}
    for ref in repository.find_all():
        for tag in _split_tags(ref.tags):
            key = tag.lower()
            if key not in unique_tags:
                unique_tags[key] = tag
    return list(unique_tags.values())


def _find_references_with_tag(repository, target: str) -> list[ReferenceDTO]:
    target_lower = target.lower()
    return [
        ref
        for ref in repository.find_all()
        if any(tag.lower() == target_lower for tag in _split_tags(ref.tags))
    ]


def _prompt_existing_tag(repository, io, initial_target: str) -> str:
    target = initial_target
    while True:
        if target:
            matching_refs = _find_references_with_tag(repository, target)
            if matching_refs:
                return target
            io.write(f"Tagia '{target}' ei löytynyt.")
        else:
            io.write("Et antanut muokattavaa tagia.")

        saved_tags = _collect_saved_tags(repository)
        if saved_tags:
            io.write(f"Tallennetut tagit: {', '.join(saved_tags)}")

        target = _check_cancel(
            _ask(io, "Katso yläpuolelta oikea tagin nimi (tai [0] peruuta): ")
        ).strip()


def _edit_matching_tag(repository, io, target_tags: list[str]):
    requested = _split_tags(",".join(target_tags))
    initial_target = requested[0] if requested else ""
    target = _prompt_existing_tag(repository, io, initial_target)

    matching_refs = _find_references_with_tag(repository, target)
    if len(matching_refs) == 1:
        _when_editing_specific_tag(repository, io, matching_refs[0], target)
        return

    reference = _select_from_references(io, matching_refs)
    if reference is not None:
        _when_editing_specific_tag(repository, io, reference, target)


def _replace_tag_in_list(current_tags: list[str], target: str, replacement: str) -> str:
    target_lower = target.lower()
    updated_tags = [
        replacement if tag.lower() == target_lower else tag
        for tag in current_tags
    ]
    deduped_tags = list(dict.fromkeys(updated_tags))
    return ",".join(deduped_tags)


def _when_editing_specific_tag(
    repository,
    io,
    reference: ReferenceDTO,
    target: str,
):
    current_tags = _split_tags(reference.tags)
    if not any(tag.lower() == target.lower() for tag in current_tags):
        io.write(f"Tagia '{target}' ei löytynyt viitteeltä.")
        return

    io.write(f"Muokkaat tagia '{target}'")
    new_value = _check_cancel(
        _ask(io, "Muokkaa tagia. Enter säilyttää, [0] peruuttaa: ")
    ).strip()
    if not new_value:
        io.write("Ei muutoksia.")
        return

    replacement = normalize_tags(new_value)
    if not replacement:
        io.write("Virheellinen tagi.")
        return

    updated_tags_str = _replace_tag_in_list(current_tags, target, replacement)
    updated = _build_updated_reference(reference, {"tags": updated_tags_str})
    repository.save(updated)
    io.write("Tagi päivitetty.")


def _select_from_references(io, references):
    ref_options = {
        str(number): reference
        for number, reference in enumerate(references, start=1)
    }

    while True:
        io.write("Valitse muokattava viite:")
        io.write("[0] Lopeta")
        for option, reference in ref_options.items():
            io.write(f"[{option}] {format_reference_dto(reference)}")

        choice = _ask(io, f"Valinta [0-{len(ref_options)}]: ")
        if choice == "0":
            raise UserQuitException("Quitting the program.")
        if choice in ref_options:
            return ref_options[choice]

        io.write(
            f"Ei ole viitettä: '{choice}'. Katso yläpuolelta vaihtoehdot.{os.linesep}"
        )


def _select_reference_to_edit(repository, io):
    references = repository.find_all()
    if not references:
        io.write("Ei viitteitä lisätty.")
        return None
    return _select_from_references(io, references)


def _when_editing_reference(repository, io, extra_fields, reference: ReferenceDTO):
    updated = _edit_reference_fields(io, extra_fields, reference)
    repository.save(updated)
    io.write("Viite päivitetty.")


def _edit_reference_fields(io, extra_fields, reference: ReferenceDTO):
    """Edit reference fields and return an updated DTO without saving it."""
    io.write(f"Muokkaat viitettä: {format_reference_dto(reference)}")
    io.write("Muokkaa tai paina Enter säilyttääksesi alkuperäisen arvon. [0] peruuta")

    title_query = _check_cancel(_ask(io, f"Nimi [{reference.title}]: ")).strip()
    title = title_query if title_query else reference.title

    author_query = _check_cancel(_ask(io, f"Tekijä(t) [{reference.author}]: ")).strip()
    author = author_query if author_query else reference.author

    author_type = _prompt_author_type(io, reference.author_type)
    year = _prompt_year(io, reference.year)
    extra = _prompt_extra_fields(io, extra_fields, reference)
    tags = _prompt_tags(io, reference.tags)

    updated_fields = {
        **extra,
        "title": title,
        "author": author,
        "author_type": author_type,
        "year": year,
        "tags": tags,
    }

    return _build_updated_reference(reference, updated_fields)


def _prompt_year(io, current_year):
    while True:
        year_query = _check_cancel(_ask(io, f"Vuosi [{current_year}]: ")).strip()

        if not year_query:
            return current_year

        if len(year_query) != 4 or not year_query.isdigit():
            io.write("Anna vuosi")
            continue

        return int(year_query)


def _prompt_author_type(io, current_author_type):
    labels = {
        AUTHOR_TYPE_PERSON: "henkilö",
        AUTHOR_TYPE_ORGANIZATION: "organisaatio",
    }
    while True:
        prompt = (
            f"Tekijän tyyppi (1 = henkilö, 2 = organisaatio) "
            f"[nykyinen: {labels[current_author_type]}]: "
        )
        choice = _check_cancel(_ask(io, prompt)).strip()
        if not choice:
            return current_author_type
        if choice == "1":
            return AUTHOR_TYPE_PERSON
        if choice == "2":
            return AUTHOR_TYPE_ORGANIZATION
        io.write("Virheellinen valinta.")



def _prompt_extra_fields(io, extra_fields, reference: ReferenceDTO):
    updates = {}
    for field, prompt in extra_fields.get(reference.ref_type, []):
        current_value = getattr(reference, field, "")
        label = prompt.rstrip().removesuffix(":")
        has_value = current_value is not None and str(current_value).strip() != ""
        shown_current = current_value if has_value else "ei asetettu"
        prompt_text = f"{label} [{shown_current}]: "

        new_value = _check_cancel(_ask(io, prompt_text)).strip()
        updates[field] = new_value if new_value else current_value

    # DOI säilytetään alkuperäisenä, eikä sitä kysytä muokkauksen yhteydessä.
    updates["doi"] = reference.doi or ""

    return updates


def _build_updated_reference(
    reference: ReferenceDTO,
    updated_fields: dict[str, object],
) -> ReferenceDTO:
    return replace(reference, **updated_fields)


def _ask(io, prompt):
    value = io.read(prompt)
    if value.strip().lower() == "quit":
        raise UserQuitException("Quitting the program.")
    return value


def _check_cancel(value):
    if value.strip() == "0":
        raise UserQuitException("Muokkaus peruutettu.")
    return value


def normalize_tags(raw: str | list[str]) -> str:
    """Turn '--tag a b' or ' a, b ,, ' into 'a,b'."""
    items = [raw] if isinstance(raw, str) else raw
    tags = [part.strip() for item in items for part in item.split(",")]
    return ",".join(tag for tag in tags if tag)


def _prompt_tags(io, current_tags):
    shown_current = current_tags if current_tags else "ei asetettu"
    tag_query = _check_cancel(
        _ask(io, f"Tagit (erota pilkulla) [{shown_current}]: ")
    ).strip()
    if not tag_query:
        return current_tags or ""
    return normalize_tags(tag_query)


def edit_fetched_reference(io, extra_fields, reference: ReferenceDTO) -> ReferenceDTO:
    """Edit a fetched reference using the same prompts as normal editing."""
    return _edit_reference_fields(io, extra_fields, reference)
