*** Settings ***
Documentation    Base resource providing library AppLibrary and common reference
...              creation keywords.

Library          app_library.AppLibrary


*** Keywords ***
Input Common Reference Details
    [Documentation]    Input common details used by all reference types.
    ...                The arguments are optional and can be left empty.
    [Arguments]    ${title}=A Robot Framework Test Reference
    ...    ${author}=Robot F. Tester
    ...    ${year}=2026
    Input    ${title}
    Input    ${author}
    Input    1    # author_type: person
    Input    ${year}

Input Common Reference Details With Organization As Author
    [Documentation]    Input common details used by all reference types.
    ...                The arguments are optional and can be left empty.
    [Arguments]    ${title}=A Robot Framework Test Reference
    ...    ${author}=Robot Framework Ltd.
    ...    ${year}=2026
    Input    ${title}
    Input    ${author}
    Input    2    # author_type: organization
    Input    ${year}

Create Article Reference
    [Documentation]    Add an article reference with a fixed journal field.
    ...                The arguments are optional and can be left empty.
    [Arguments]    ${title}    ${author}    ${year}    ${doi}=${EMPTY}    ${tags}=${EMPTY}
    Input    1
    Input Common Reference Details    ${title}    ${author}    ${year}
    VAR    @{inputs}
    ...    Robot Test Journal    # journal
    ...    ${EMPTY}    # vol.
    ...    ${EMPTY}    # issue
    ...    ${EMPTY}    # pages
    ...    ${doi}
    ...    ${tags}
    FOR    ${value}    IN    @{inputs}
        Input    ${value}
    END
    Run Command    new

Create Book Reference
    [Documentation]    Add a book reference with a fixed publisher field.
    ...                The arguments are optional and can be left empty.
    [Arguments]    ${title}    ${author}    ${year}    ${doi}=${EMPTY}    ${tags}=${EMPTY}
    Input    2
    Input Common Reference Details    ${title}    ${author}    ${year}
    VAR    @{inputs}
    ...    Robot Test Publisher    # publisher
    ...    ${doi}
    ...    ${tags}
    FOR    ${value}    IN    @{inputs}
        Input    ${value}
    END
    Run Command    new

Create Conference Reference
    [Documentation]    Add a conference reference with a fixed proceedings field.
    [Arguments]    ${title}    ${author}    ${year}    ${doi}=${EMPTY}    ${tags}=${EMPTY}
    Input    3
    Input Common Reference Details    ${title}    ${author}    ${year}
    VAR    @{inputs}
    ...    Robot Test Proceedings    # proceedings
    ...    ${doi}
    ...    ${tags}
    FOR    ${value}    IN    @{inputs}
        Input    ${value}
    END
    Run Command    new

# Create Misc Reference

# Create Thesis References
#    bachelor's, masters, phd

# Create Website Reference
