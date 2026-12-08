*** Settings ***
Documentation    Resources used by acceptance tests for BibTeX export.

Resource         base_library.resource
Library          OperatingSystem


*** Keywords ***
Create Articles With Unique Key
    [Documentation]    Create two references with the same author and year.
    Create Reference    1    A Robot Framework test article
    Create Reference    2    The Second Robot Framework test article

Create Reference
    [Documentation]    Add a reference with a fixed author and year for export tests.
    [Arguments]    ${type}    ${title}
    VAR    @{inputs}
    ...    ${type}
    ...    ${title}
    ...    Jaakko Levänen
    ...    ${EMPTY}
    ...    2025
    ...    Test Journal
    ...    ${EMPTY}
    ...    ${EMPTY}
    ...    ${EMPTY}
    ...    ${EMPTY}
    ...    ${EMPTY}
    FOR    ${value}    IN    @{inputs}
        Input    ${value}
    END
    Run Command    new
