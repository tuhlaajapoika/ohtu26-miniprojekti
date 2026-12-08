import os
import uuid
from pathlib import Path

from refmanager.config import DEFAULT_EXPORT_FILE
from refmanager.exceptions import DoiNotFoundError, DoiServiceError, UserQuitException
from refmanager.feature.doi.crossref_client import CrossrefClient
from refmanager.feature.doi.crossref_mapper import crossref_to_dto
from refmanager.feature.doi.doi_utils import is_valid_doi, normalize_doi
from refmanager.feature.export.reference_exporter import BibtexReferenceExporter
from refmanager.models.reference import (
    AUTHOR_TYPE_ORGANIZATION,
    AUTHOR_TYPE_PERSON,
    Article,
    Book,
    Conference,
    Thesis,
    Website,
)
from refmanager.models.reference_dto import ReferenceDTO
from refmanager.models.reference_types import REFERENCE_TYPES
from refmanager.services.reference_dto_formatter import format_reference_dto
from refmanager.services.reference_editing import edit_reference, edit_reference_doi
from refmanager.services.reference_export_service import ReferenceExportService
from refmanager.services.reference_listing import list_references
from refmanager.services.tag_listing import list_tags

# Reference type specific fields: (field name, prompt shown to the user)
EXTRA_FIELDS = {
    Article.ref_type_label: [
        ("journal", "Lehti: "),
        ("volume", "Vuosikerta (vol., voit jättää tyhjäksi):"),
        ("issue", "Numero (no., voit jättää tyhjäksi): "),
        ("pages", "Sivut (voit jättää tyhjäksi): "),
    ],
    Book.ref_type_label: [
        ("publisher", "Kustantaja: "),
    ],
    Conference.ref_type_label: [
        ("proceedings", "Julkaisun nimi tai julkaisusarja (voi jättää tyhjäksi): "),
    ],
    Thesis.ref_type_label: [
        ("institution", "Oppilaitos: "),
        (
            "thesis_type",
            "Työn tyyppi (esim. AMK-opinnäytetyö, pro gradu, väitöskirja)",
        ),
    ],
    Website.ref_type_label: [
        ("url", "URL: "),
        ("accessed_on", "Viittauspäivä (esim. 21.11.2026): "),
    ],
}


def normalize_tags(raw: str | list[str]) -> str:
    """Turn '--tag a b' or ' a, b ,, ' into 'a,b'."""
    items = [raw] if isinstance(raw, str) else raw
    tags = [part.strip() for item in items for part in item.split(",")]
    return ",".join(tag for tag in tags if tag)


class ReferenceRunner:
    def __init__(self, repository, io):
        self.repository = repository
        self.io = io

    def run(
        self,
        command,
        export_path: str | Path = DEFAULT_EXPORT_FILE,
        filters: dict | None = None,
        tags: list[str] | None = None,
        doi_edit: bool = False,
    ):
        match command:
            case "new":
                reference = self.create_reference(tags)
                ref_id = self.repository.save(reference)
                self.io.write(f"Viite lisätty (ID: {ref_id})")
            case "doi":
                self.create_reference_from_doi()
            case "delete":
                self.delete_reference()
            case "edit":
                if doi_edit:
                    edit_reference_doi(self.io)
                else:
                    edit_reference(self.repository, self.io, EXTRA_FIELDS, tags=tags)
            case "list":
                list_references(
                    self.repository,
                    self.io,
                    formatter=format_reference_dto,
                    filters={**(filters or {}), "tags": tags},
                )
            case "tags":
                list_tags(self.repository, self.io)
            case "export":
                self._export_references(export_path, tags)
            case "quit":
                raise UserQuitException("Quitting the program.")

    def create_reference(self, tags=None):
        ref_type = self._select_reference_type()
        details = self._collect_reference_details(ref_type, tags)
        return ReferenceDTO(ref_id=uuid.uuid7(), ref_type=ref_type, **details)

    def create_reference_from_doi(self):
        doi = normalize_doi(self._ask("Anna DOI: "))

        if not is_valid_doi(doi):
            self.io.write("Virheellinen DOI. DOI on muotoa 10.1234/esimerkki.")
            return
        if self._doi_already_saved(doi):
            return

        try:
            client = CrossrefClient()
            metadata = client.fetch(doi)
            reference = crossref_to_dto(metadata)
        except (DoiNotFoundError, DoiServiceError, ValueError) as error:
            self.io.write(str(error))
            return
        # Crossref may return the DOI in a different form than the user typed.
        if self._doi_already_saved(reference.doi):
            return
        self.io.write(format_reference_dto(reference))

        choice = self._ask("Tallennetaanko viite [k/e]: ").strip().lower()

        if choice == "k":
            ref_id = self.repository.save(reference)
            self.io.write(f"Viite lisätty (ID: {ref_id})")
        else:
            self.io.write("Tallennus peruutettu.")

    def _doi_already_saved(self, doi) -> bool:
        """Tell the user and return True if a reference with this DOI exists."""
        wanted = normalize_doi(doi)
        if not wanted:
            return False
        for existing in self.repository.find_all():
            if normalize_doi(existing.doi or "") == wanted:
                self.io.write("Viite tällä DOI:lla on jo tallennettu:")
                self.io.write(format_reference_dto(existing))
                return True
        return False

    def delete_reference(self):
        reference = self._select_reference_to_delete()

        if reference is None:
            return

        self._when_deleting_reference(reference)

    def _export_references(self, export_path, tags):
        _path = Path(export_path)
        if _path.is_file():
            choice = self._ask(
                f"Tiedosto {_path} on jo olemassa. Korvataanko se [k/e]? "
            )
            match choice.lower():
                case "k" | "y":
                    pass
                case "e" | "n":
                    self.io.write("Vienti peruutettu.")
                    return
                case _:
                    self.io.write("Virheellinen valinta.")
                    return

        _ref_export_service = ReferenceExportService(
            io=self.io,
            repository=self.repository,
            exporter=BibtexReferenceExporter(),
        )
        with _path.open("w", encoding="utf-8") as _dest:
            _count = _ref_export_service.export(_dest, tags)
        self.io.write(f"Viitteet viety tiedostoon {_path} ({_count} kpl).")

    def _select_reference_to_delete(self):
        references = self.repository.find_all()

        if not references:
            self.io.write("Ei viitteitä lisätty.")
            return None

        _ref_options = {
            str(number): reference
            for number, reference in enumerate(references, start=1)
        }

        while True:
            self.io.write("Valitse poistettava viite:")
            self.io.write("[0] Lopeta")
            for option, reference in _ref_options.items():
                self.io.write(f"[{option}] {format_reference_dto(reference)}")

            choice = self._ask(f"Valinta [0-{len(_ref_options)}]: ")

            if choice == "0":
                raise UserQuitException("Quitting the program.")

            if choice in _ref_options:
                return _ref_options[choice]

            self.io.write(f"Virheellinen valinta.{os.linesep}")

    def _when_deleting_reference(self, reference):
        self.io.write(
            "Oletko varma, että haluat poistaa tämän viitteen? Muutokset ovat pysyviä."
        )
        self.io.write(format_reference_dto(reference))

        while True:
            choice = self._ask("Poistetaanko viite [k/e]: ").strip().lower()

            match choice:
                case "k" | "y":
                    self.repository.delete(reference.ref_id)
                    self.io.write("Viite poistettu.")
                    return
                case "e" | "n":
                    self.io.write("Poistaminen peruutettu.")
                    return
                case _:
                    self.io.write("Virheellinen valinta. Valitse 'k' tai 'e'.")

    def _select_reference_type(self):
        _ref_options = {
            str(number): reference_type
            for number, reference_type in enumerate(REFERENCE_TYPES.values(), start=1)
        }

        while True:
            self.io.write("Valitse lähdetyyppi:")
            self.io.write("[0] Lopeta")
            for option, ref_type in _ref_options.items():
                self.io.write(f"[{option}] {ref_type}")

            choice = self._ask(f"Valinta [0-{len(_ref_options)}]: ")

            if choice == "0":
                raise UserQuitException("Quitting the program.")

            if choice in _ref_options:
                selected_type = _ref_options[choice]
                self.io.write(f"Valittu: [{choice}] '{selected_type}'")
                return selected_type

            self.io.write(f"Virheellinen valinta.{os.linesep}")

    def _ask(self, prompt):
        """Read input from the user and quit if the user types 'quit'."""
        value = self.io.read(prompt)
        if value.strip().lower() == "quit":
            raise UserQuitException("Quitting the program.")
        return value

    def _collect_reference_details(self, ref_type, tags=None):
        title = self._ask("Nimi: ")
        author = self._ask("Tekijä(t): ")
        author_type = self._select_author_type()
        year_input = self._ask("Vuosi: ")

        details = {
            "title": title,
            "author": author,
            "author_type": author_type,
            "year": int(year_input),
            "publisher": "",
            "journal": "",
            "volume": "",
            "issue": "",
            "pages": "",
            "url": "",
            "accessed_on": "",
            "proceedings": "",
            "institution": "",
            "thesis_type": "",
            "doi": "",
        }

        for field, prompt in EXTRA_FIELDS.get(ref_type, []):
            details[field] = self._ask(prompt)

        details["doi"] = self._ask("DOI (Voit jättää tyhjäksi): ")

        if tags is None:
            tags = self._ask("Tagit (erota pilkulla, voit jättää tyhjäksi): ")
        details["tags"] = normalize_tags(tags)

        return details

    def _select_author_type(self):
        while True:
            choice = self._ask(
                "Tekijän tyyppi [1 = henkilö, 2 = organisaatio] (oletus: henkilö): "
            ).strip()
            if choice in {"", "1"}:
                return AUTHOR_TYPE_PERSON
            if choice == "2":
                return AUTHOR_TYPE_ORGANIZATION
            self.io.write("Virheellinen valinta.")
