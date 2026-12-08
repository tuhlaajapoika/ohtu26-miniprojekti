*** Settings ***
Resource         base_library.resource
Library          OperatingSystem

Test Teardown    Close


*** Test Cases ***
User Can Edit An Added Reference
    Input    1
    Input    Editable Reference Title
    Input    Jaakko Levänen
    Input    ${EMPTY}
    Input    2025
    Input    Test Journal
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Run Command    new

    Input    edit
    Input    1
    Input    Edited Reference Title
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    2026
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    edited
    Run Command    edit
