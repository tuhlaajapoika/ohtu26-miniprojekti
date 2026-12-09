*** Settings ***
Resource         ../resources/base_library.resource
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

User Can Keep Existing Values When Leaving Edit Fields Empty
    Input    1
    Input    Original Title
    Input    Matti Meikäläinen
    Input    ${EMPTY}
    Input    2024
    Input    Original Journal
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Run Command    new

    Input    1
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    keep
    Run Command    edit

    Output Should Contain    Viite päivitetty.
    Output Should Contain    [1] [Artikkeli]: Matti Meikäläinen. Original Title. Original Journal, 2024

Editing Nonexistent Reference Shows Error
    Input    999
    Run Command    edit

    Output Should Contain    Ei viitteitä lisätty.

Editing Reference With Invalid Year Fails Or Prompts Again
    Input    1
    Input    Year Validation Title
    Input    Teppo Testaaja
    Input    ${EMPTY}
    Input    2023
    Input    Test Journal
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Run Command    new

    Input    1
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    not_a_year
    Input    2025
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    valid_year
    Run Command    edit

    Output Should Contain    Anna vuosi
    Output Should Contain    Viite päivitetty.
