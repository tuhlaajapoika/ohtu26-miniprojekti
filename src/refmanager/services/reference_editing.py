import os

from refmanager.exceptions import UserQuitException
from refmanager.models.reference import (
    AUTHOR_TYPE_ORGANIZATION,
    AUTHOR_TYPE_PERSON,
)
from refmanager.models.reference_dto import ReferenceDTO
from refmanager.services.reference_dto_formatter import format_reference_dto


def edit_reference(repository, io, extra_fields):
    reference = _select_reference_to_edit(repository, io)
    if reference is None:
        return
    _when_editing_reference(repository, io, extra_fields, reference)


def _select_reference_to_edit(repository, io):
    references = repository.find_all()
    if not references:
        io.write("Ei viitteitä lisätty.")
        return None

    ref_options = {
        str(number): reference for number, reference in enumerate(references, start=1)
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


def _when_editing_reference(repository, io, extra_fields, reference: ReferenceDTO):
    io.write(f"Muokkaat viitettä: {format_reference_dto(reference)}")
    io.write("Muokkaa tai paina Enter säilyttääksesi alkuperäisen arvon. [0] peruuta")

    title_query = _check_cancel(_ask(io, f"Nimi [{reference.title}]: ")).strip()
    title = title_query if title_query else reference.title

    author_query = _check_cancel(_ask(io, f"Tekijä(t) [{reference.author}]: ")).strip()
    author = author_query if author_query else reference.author

    author_type = _prompt_author_type(io, reference.author_type)
    year = _prompt_year(io, reference.year)
    extra = _prompt_extra_fields(io, extra_fields, reference)

    updated = _build_updated_reference(
        reference, title, author, author_type, year, extra
    )
    repository.save(updated)
    io.write("Viite päivitetty.")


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
            f"Tekijän tyyppi [1 henkilö / 2 organisaatio, nykyinen: "
            f"{labels[current_author_type]}]: "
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

    current_doi = reference.doi or "ei asetettu"
    doi_query = _check_cancel(_ask(io, f"DOI [{current_doi}]: ")).strip()
    updates["doi"] = doi_query if doi_query else reference.doi

    return updates


def _build_updated_reference(
    reference: ReferenceDTO,
    title: str,
    author: str,
    author_type: str,
    year: int,
    extra: dict,
) -> ReferenceDTO:
    return ReferenceDTO(
        ref_id=reference.ref_id,
        ref_type=reference.ref_type,
        title=title,
        author=author,
        author_type=author_type,
        year=year,
        publisher=extra.get("publisher", reference.publisher),
        journal=extra.get("journal", reference.journal),
        volume=extra.get("volume", reference.volume),
        issue=extra.get("issue", reference.issue),
        pages=extra.get("pages", reference.pages),
        url=extra.get("url", reference.url),
        accessed_on=extra.get("accessed_on", reference.accessed_on),
        proceedings=extra.get("proceedings", reference.proceedings),
        institution=extra.get("institution", reference.institution),
        thesis_type=extra.get("thesis_type", reference.thesis_type),
        tags=reference.tags,
        doi=extra.get("doi", reference.doi),
    )


def _ask(io, prompt):
    value = io.read(prompt)
    if value.strip().lower() == "quit":
        raise UserQuitException("Quitting the program.")
    return value


def _check_cancel(value):
    if value.strip() == "0":
        raise UserQuitException("Muokkaus peruutettu.")
    return value
