*** Settings ***
Documentation    Acceptance tests for BibTeX export.
...              Verifies exported references receive unique citation keys.

# Note: relative path not needed with python-path configuration
Resource         export_bibtex.resource

Test Teardown    Close


*** Test Cases ***
Export References Creates Unique Entry Keys
    [Documentation]    Exports two references with the same author and year.
    ...    Verifies each gets a distinct key with a title-derived suffix.
    Create Articles With Unique Key
    Run Command    export
    ${export_path}=    Get Export Path
    ${bibtex}=    Get File    ${export_path}
    Should Contain    ${bibtex}    Levänen2025-ARobot
    Should Contain    ${bibtex}    Levänen2025-TheSec
