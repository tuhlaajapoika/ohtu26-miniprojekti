
from refmanager.exceptions import DoiNotFoundError, DoiServiceError, UserQuitException
from refmanager.feature.doi.crossref_client import CrossrefClient
from refmanager.feature.doi.crossref_mapper import crossref_to_dto
from refmanager.feature.doi.doi_utils import is_valid_doi, normalize_doi
from refmanager.services.reference_dto_formatter import format_reference_dto
from refmanager.services.reference_editing import edit_fetched_reference


class DoiReferenceAdder:
    def __init__(self, repository, io, extra_fields, client=None):
        self.repository = repository
        self.io = io
        self.extra_fields = extra_fields
        self.client = client

    def add(self):
        doi = normalize_doi(self._ask("Anna DOI: "))

        if not is_valid_doi(doi):
            self.io.write("Virheellinen DOI. DOI on muotoa 10.1234/esimerkki.")
            return

        if self.doi_already_saved(doi):
            return

        try:
            client = self.client or CrossrefClient()
            metadata = client.fetch(doi)
            reference = crossref_to_dto(metadata)
        except (DoiNotFoundError, DoiServiceError, ValueError) as error:
            self.io.write(str(error))
            return

        # Crossref may return the DOI in a different form than the user typed.
        if self.doi_already_saved(reference.doi):
            return

        while True:
            self.io.write(format_reference_dto(reference))
            choice = (
                self._ask(
                    "Tallennetaanko viite ylläolevilla tiedoilla [k/e], "
                    "vai muokataanko [m]? "
                )
                .strip()
                .lower()
            )

            match choice:
                case "k":
                    ref_id = self.repository.save(reference)
                    self.io.write(f"Viite lisätty (ID: {ref_id})")
                    return

                case "e":
                    self.io.write("Tallennus peruutettu.")
                    return

                case "m":
                    reference = edit_fetched_reference(
                        self.io,
                        self.extra_fields,
                        reference,
                    )

                case _:
                    self.io.write("Virheellinen valinta. Valitse 'k', 'e' tai 'm'.")

    def doi_already_saved(self, doi) -> bool:
        wanted = normalize_doi(doi)
        if not wanted:
            return False

        for existing in self.repository.find_all():
            if normalize_doi(existing.doi or "") == wanted:
                self.io.write("Viite tällä DOI:lla on jo tallennettu:")
                self.io.write(format_reference_dto(existing))
                return True

        return False

    def _ask(self, prompt: str) -> str:
        value = self.io.read(prompt)
        if value.strip().lower() == "quit":
            raise UserQuitException("Quitting the program.")
        return value
