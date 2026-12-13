*** Settings ***
Documentation    Acceptance tests for DOI checks: a malformed DOI is rejected and
...              the same DOI cannot be added twice. Neither needs a network
...              connection, as both checks run before fetching.

Resource         ../resources/base_library.resource
Library          Collections

Test Teardown    Close


*** Test Cases ***
Malformed DOI Is Rejected Before Fetching
    [Documentation]    A DOI that is not of the form 10.xxxx/yyyy is rejected.
    Input    ei-doi
    Run Command    doi
    Output Should Contain    Virheellinen DOI. DOI on muotoa 10.1234/esimerkki.

Empty DOI Is Rejected
    [Documentation]    An empty DOI is rejected.
    Input    ${EMPTY}
    Run Command    doi
    Output Should Contain    Virheellinen DOI. DOI on muotoa 10.1234/esimerkki.

Already Saved DOI Is Not Added Again
    [Documentation]    A DOI that already belongs to a saved reference is not
    ...                added a second time.
    Create Book Reference    doi=10.1038/nature14539
    Input    10.1038/nature14539
    Run Command    doi
    Output Should Contain    Viite tällä DOI:lla on jo tallennettu:
    ${outputs}=    Outputs
    ${count}=    Get Match Count    ${outputs}    Viite lisätty*
    Should Be Equal As Integers    ${count}    1

Already Saved DOI Is Detected Whatever The Form Of The DOI
    [Documentation]    The check ignores letter case and the https://doi.org/
    ...                prefix.
    Create Book Reference    doi=10.1038/nature14539
    Input    https://doi.org/10.1038/NATURE14539
    Run Command    doi
    Output Should Contain    Viite tällä DOI:lla on jo tallennettu:
