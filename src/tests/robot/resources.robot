*** Settings ***
Library    app_library.AppLibrary

*** Keywords ***
Input New Command
    Input  new

Input Doi Command
    Input  doi

Input Delete Command
    Input  delete

Input Edit Command
    Input  edit

Input List Command
    Input  list

Input Export Command
    Input  export

*** Keywords ***
Create Articles With Unique Key
    Input    1
    Input    A Robot Framework test article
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
    Input    2
    Input    The Second Robot Framework test article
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
