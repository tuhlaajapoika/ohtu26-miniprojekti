*** Settings ***
Documentation    Base resource providing library AppLibrary and common reference
...              creation keywords.

Library          app_library.AppLibrary


*** Keywords ***
Input Common Reference Details
    [Documentation]    Input common details used by all reference types: title,
    ...                author, author_type and year.
    ...                The arguments are optional and can be left empty.
    [Arguments]    ${title}=A Robot Framework Test Reference
    ...    ${author}=Robot F. Tester
    ...    ${year}=2026
    Input    ${title}
    Input    ${author}
    Input    1    # author_type: person
    Input    ${year}

Input Common Reference Details With Organization As Author
    [Documentation]    Input common details used by all reference types while
    ...                setting author type to organization.
    ...                The arguments are optional and can be left empty.
    [Arguments]    ${title}=A Robot Framework Test Reference by Organization
    ...    ${author}=Robot Framework Ltd.
    ...    ${year}=2026
    Input    ${title}
    Input    ${author}
    Input    2    # author_type: organization
    Input    ${year}

Create Article Reference
    [Documentation]    Add an article reference with a fixed extra fields.
    ...                The arguments are optional and can be left empty.
    [Arguments]    ${title}=A Robot Framework Test Article
    ...    ${author}=Robot F. Tester
    ...    ${year}=2026
    ...    ${doi}=${EMPTY}
    ...    ${tags}=${EMPTY}
    Input    1
    Input Common Reference Details    ${title}    ${author}    ${year}
    VAR    @{inputs}
    ...    Robot Test Journal    # journal
    ...    17    # vol.
    ...    7    # issue
    ...    365-375    # pages
    ...    ${doi}
    ...    ${tags}
    FOR    ${value}    IN    @{inputs}
        Input    ${value}
    END
    Run Command    new

Create Book Reference
    [Documentation]    Add a book reference with a fixed publisher field.
    ...                The arguments are optional and can be left empty.
    [Arguments]    ${title}=A Robot Framework Test Book
    ...    ${author}=Robot F. Tester
    ...    ${year}=2026
    ...    ${doi}=${EMPTY}
    ...    ${tags}=${EMPTY}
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

Create Prefilled Book Reference By An Organization
    [Documentation]    Create prefilled book reference with an organization as
    ...                the author.
    [Arguments]    ${title}=A Robot Framework Test Book by Organization
    ...    ${author}=Robot Framework Ltd.
    ...    ${year}=2026
    Input    2
    Input Common Reference Details With Organization As Author
    ...    ${title}    ${author}    ${year}
    VAR    @{inputs}
    ...    Robot Test Publisher    # publisher
    ...    10.1234/robot/frame56789    # doi
    ...    robot,framework    # tags
    FOR    ${value}    IN    @{inputs}
        Input    ${value}
    END
    Run Command    new

Create Conference Reference
    [Documentation]    Add a conference reference with a fixed proceedings field.
    [Arguments]    ${title}=A Robot Framework Test Conference
    ...    ${author}=Robot F. Tester
    ...    ${year}=2026
    ...    ${doi}=${EMPTY}
    ...    ${tags}=${EMPTY}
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

Create General Reference
    [Documentation]    Add a general (misc) reference.
    [Arguments]    ${title}=A Robot Framework Test General
    ...    ${author}=Robot F. Tester
    ...    ${year}=2026
    ...    ${doi}=${EMPTY}
    ...    ${tags}=${EMPTY}
    Input    4
    Input Common Reference Details    ${title}    ${author}    ${year}
    VAR    @{inputs}
    ...    ${doi}
    ...    ${tags}
    FOR    ${value}    IN    @{inputs}
        Input    ${value}
    END
    Run Command    new

# Create Thesis References
#    bachelor's, masters, phd

# Create Website Reference
