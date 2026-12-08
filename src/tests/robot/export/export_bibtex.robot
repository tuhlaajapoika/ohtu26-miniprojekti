*** Settings ***
Documentation    Acceptance tests for BibTeX export.
...              Verifies exported references receive unique citation keys.

# Note: relative path not needed with python-path configuration
Resource         export_bibtex.resource

Test Teardown    Close


*** Test Cases ***
Export Creates Unique Entry Keys For The References
    [Documentation]    Exports two references with the same author and year,
    ...                a book and a conference references with different details.
    ...                Verifies each get a distinct key, articles with title-derived suffixes.
    Create References With Unique Keys
    Run Command    export
    ${export_path}=    Get Export Path
    ${bibtex}=    Get File    ${export_path}
    Should Contain    ${bibtex}    Klärck2006-ARobot
    Should Contain    ${bibtex}    Klärck2006-TheSec
    Should Contain    ${bibtex}    Härkönen2008
    Should Contain    ${bibtex}    Rantanen2008

# Export References Retrieves References From The Repository
#    [Documentation]    Export command retrieves references selected by the user
#    ...    from the repository.

# Export Transforms Reference To BibTex Defined Format
#    [Documentation]    Export command retrieves references selected by the user
#    ...    from the repository.
