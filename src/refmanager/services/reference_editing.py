import os

from refmanager.exceptions import UserQuitException
from refmanager.models.reference_dto import ReferenceDTO
from refmanager.services.reference_dto_formatter import format_reference_dto


def edit_reference(repository, io, extra_fields):
    reference = _select_reference_to_edit(repository, io)
    if reference is None:
        return
    _when_editing_reference(repository, io, extra_fields, reference)


def _ask(io, prompt):
    value = io.read(prompt)
    if value.strip().lower() == "quit":
        raise UserQuitException("Quitting the program.")
    return value


def _select_reference_to_edit(repository, io):
    references = repository.find_all()

    if not references:
        io.write("Ei viitteitä lisätty.")
        return None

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

        io.write(f"Virheellinen valinta.{os.linesep}")


def _when_editing_reference(repository, io, extra_fields, reference: ReferenceDTO):
    io.write(
        f"Muokkaat viitettä: {format_reference_dto(reference)} (paina 0 peruuttaaksesi)"
    )
    io.write("Paina Enter säilyttääksesi alkuperäisen arvon.")

    first = _ask(io, f"Nimi [{reference.title}]: ").strip()
    if first == "0":
        io.write("Muokkaus peruutettu.")
        return
    title = first if first else reference.title

    author_input = _ask(io, f"Tekijä(t) [{reference.author}]: ").strip()
    author = author_input if author_input else reference.author

    while True:
        year_input = _ask(io, f"Vuosi [{reference.year}]: ").strip()
        if not year_input:
            year = reference.year
            break
        try:
            year = int(year_input)
            break
        except ValueError:
            io.write("Syötä vuosi numerona tai paina Enter.")

    updates = {
        "title": title,
        "author": author,
        "year": year,
    }

    for field, prompt in extra_fields.get(reference.ref_type, []):
        current_value = getattr(reference, field, "")
        label = prompt.rstrip().removesuffix(":")
        shown_current = current_value if current_value else "-"
        new_value = _ask(io, f"{label} [{shown_current}]: ").strip()
        updates[field] = new_value if new_value else current_value

    updated = ReferenceDTO(
        ref_id=reference.ref_id,
        ref_type=reference.ref_type,
        title=updates["title"],
        author=updates["author"],
        year=updates["year"],
        publisher=updates.get("publisher", reference.publisher),
        journal=updates.get("journal", reference.journal),
        volume=updates.get("volume", reference.volume),
        issue=updates.get("issue", reference.issue),
        pages=updates.get("pages", reference.pages),
        url=updates.get("url", reference.url),
        accessed_on=updates.get("accessed_on", reference.accessed_on),
        proceedings=updates.get("proceedings", reference.proceedings),
        institution=updates.get("institution", reference.institution),
        thesis_type=updates.get("thesis_type", reference.thesis_type),
    )

    repository.save(updated)
    io.write("Viite päivitetty.")