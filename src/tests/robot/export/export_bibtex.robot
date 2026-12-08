*** Settings ***
Documentation    Acceptance tests for BibTeX export.
...              Verifies exported references receive unique citation keys.

# Note: relative path not needed with python-path configuration
Resource         export_bibtex.resource

Test Teardown    Close


*** Test Cases ***
Export Retrieves References Saved In The Repository For Exportation
    [Documentation]    Saves references through the app, exports, and verifies
    ...                they were retrieved from the repository into the BibTeX file.
    Create References For Repository Export
    Run Command    export
    ${export_path}=    Get Export Path
    ${bibtex}=    Get File    ${export_path}
    Should Contain    ${bibtex}    Export Test Article
    Should Contain    ${bibtex}    Export Test Book
    Should Contain    ${bibtex}    Export Test Conference
    Should Contain    ${bibtex}    Export Test Organization Book
    Should Contain    ${bibtex}    Export Test General Reference

Export Transforms Reference To The Structure Defined By BibTex    # robocop: off=LEN06
    [Documentation]    Saves references through the app, exports and verifies
    ...     the entries' fields are as defined in the BibTeX documentation.
    Create References For BibTex Format Verification
    Run Command    export
    ${export_path}=    Get Export Path
    ${bibtex}=    Get File    ${export_path}
    Should Contain    ${bibtex}    @article{RT1974,
    Should Contain    ${bibtex}    author = {Ritchie, Dennis M. and Thompson, Ken}
    Should Contain    ${bibtex}    title = {The {UNIX} Time-Sharing System}
    Should Contain    ${bibtex}    doi = {10.1145/361011.361061}
    Should Contain    ${bibtex}    number = {7}
    Should Contain    ${bibtex}    pages = {365--375}
    Should Contain    ${bibtex}    title = {The {\TeX}book}
    Should Contain    ${bibtex}    author = {{Robot Framework Ltd.}}
    Should Not Contain    ${bibtex}    excluded_tag

Export Creates Unique Entry Keys For The References
    [Documentation]    Exports two references with the same author and year,
    ...     a book and a conference references with different details.
    ...     Verifies each get a distinct key, articles with title-derived suffixes.
    Create References With Unique Keys
    Run Command    export
    ${export_path}=    Get Export Path
    ${bibtex}=    Get File    ${export_path}
    Should Contain    ${bibtex}    Klärck2006-ARobot
    Should Contain    ${bibtex}    Klärck2006-TheSec
    Should Contain    ${bibtex}    Härkönen2008
    Should Contain    ${bibtex}    Rantanen2008

Export Asks User Confirmation Before Overwriting The BibTex File    # robocop: off=LEN06
    [Documentation]    Exports references to a file and creates a new reference
    ...                afterwards. Verifies if the user wants to overwrite the
    ...                initial export file before overwriting it.
    Create Book Reference
    Run Command    export
    ${export_path}=    Get Export Path
    ${bibtex}=    Get File    ${export_path}
    Should Contain    ${bibtex}    Tester2026
    Create Prefilled Book Reference By An Organization
    Input    e
    Run Command    export
    Output Should Contain    Vienti peruutettu.
    ${bibtex}=    Get File    ${export_path}
    Should Not Contain    ${bibtex}    author = {{Robot Framework Ltd.}}
    Input    k
    Run Command    export
    Output Should Contain    Viitteet viety tiedostoon ${export_path} (2 kpl).
    ${bibtex}=    Get File    ${export_path}
    Should Contain    ${bibtex}    author = {{Robot Framework Ltd.}}
