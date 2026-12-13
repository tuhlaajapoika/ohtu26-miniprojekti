*** Settings ***
Documentation    User story acceptance tests for tags: a user can add tags to
...              references to classify them.

Resource         ../resources/base_library.resource
Library          OperatingSystem

Test Teardown    Close


*** Test Cases ***
User Can Add Tags To A Reference In The Creation Form
    [Documentation]    Tags typed into the creation form are saved and shown in
    ...                the listing.
    Create Book Reference    tags=koodi,ohjelmointi
    Run Command    list
    ${outputs}=    Outputs
    Should Contain    ${outputs.__str__()}    [tagit: koodi, ohjelmointi]

User Can Add Tags With The Tag Argument Without Being Asked For Them
    [Documentation]    Tags given as the command argument are saved and the
    ...                form does not ask for them.
    VAR    @{tags}=    koodi    ohjelmointi
    Input    2    # reference type: book
    Input Common Reference Details
    Input    Robot Test Publisher
    Input    ${EMPTY}    # doi
    Run Command    new    tags=${tags}
    Run Command    list
    ${outputs}=    Outputs
    Should Contain    ${outputs.__str__()}    [tagit: koodi, ohjelmointi]

Tags Are Trimmed And Empty Tags Are Dropped
    [Documentation]    Extra spaces and empty tags in the input are removed.
    Create Book Reference    tags= koodi, ohjelmointi ,,
    Run Command    list
    ${outputs}=    Outputs
    Should Contain    ${outputs.__str__()}    [tagit: koodi, ohjelmointi]

Reference Without Tags Shows No Tags In The Listing
    [Documentation]    A reference without tags has no tag text in the listing.
    Create Book Reference
    Run Command    list
    ${outputs}=    Outputs
    Should Not Contain    ${outputs.__str__()}    tagit:

User Can Update A Tag And The Change Is Saved
    [Documentation]    Renaming a tag is saved to the repository and shown in
    ...                the listing.
    Create Book Reference    tags=vanha
    VAR    @{tags}=    vanha
    Input    uusi    # new name for the tag
    Run Command    edit    tags=${tags}
    Output Should Contain    Tagi päivitetty.
    Run Command    list
    ${outputs}=    Outputs
    Should Contain    ${outputs.__str__()}    [tagit: uusi]
    Should Not Contain    ${outputs.__str__()}    [tagit: vanha]

User Can List Only References With A Given Tag
    [Documentation]    Filtering the listing by a tag shows only the references
    ...                that have it.
    Create Book Reference    title=Tagged Book    tags=koodi
    Create Book Reference    title=Other Book    tags=muu
    VAR    @{tags}=    koodi
    Run Command    list    tags=${tags}
    ${outputs}=    Outputs
    Should Contain    ${outputs.__str__()}    Tagged Book
    Should Not Contain    ${outputs.__str__()}    Other Book

Tags Command Lists Every Saved Tag With Its Reference Count
    [Documentation]    The tags command lists all saved tags and the number of
    ...                references using each.
    Create Book Reference    title=First Book    tags=koodi,ohjelmointi
    Create Book Reference    title=Second Book    tags=koodi
    Run Command    tags
    Output Should Contain    Tallennetut tagit:
    Output Should Contain    koodi (2)
    Output Should Contain    ohjelmointi (1)

Tags Command Tells When There Are No Tags
    [Documentation]    The tags command tells the user when no tags are saved.
    Create Book Reference
    Run Command    tags
    Output Should Contain    Ei tageja.

Tags Are Not Exported To BibTeX
    [Documentation]    Tags are used only for classifying and selecting, and
    ...                are not written to the BibTeX file.
    Create Article Reference    Tag Export Article    Margaret Hamilton    1979
    ...    tags=salainen_tagi
    Run Command    export
    ${export_path}=    Get Export Path
    ${bibtex}=    Get File    ${export_path}
    Should Contain    ${bibtex}    Tag Export Article
    Should Not Contain    ${bibtex}    salainen_tagi
