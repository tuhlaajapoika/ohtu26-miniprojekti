from refmanager.models.reference import (
    Article,
    Book,
    Conference,
    Reference,
    Thesis,
    Website,
)

REFERENCE_TYPES = {
    Article: Article.ref_type_label,
    Book: Book.ref_type_label,
    Conference: Conference.ref_type_label,
    Reference: Reference.ref_type_label,
    Thesis: Thesis.ref_type_label,
    Website: Website.ref_type_label,
}
