*** Settings ***
Resource         ../resources/base_library.resource

Test Teardown    Close

*** Test Cases ***
User Can Add DOI When Creating Reference
    Create Book Reference    doi=10.1038/nature14539
    Run Command    list
    ${outputs}=    Outputs
    Should Contain    ${outputs.__str__()}    10.1038/nature14539

User Can Add DOI To Existing Reference
    Create Book Reference
    Input    1
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    10.1038/nature14539
    Input    ${EMPTY}
    Run Command    edit
    Run Command    list
    ${outputs}=    Outputs
    Should Contain    ${outputs.__str__()}    10.1038/nature14539

User Can Edit Reference DOI
    Create Book Reference    doi=10.1038/nature14539
    Input    1
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    ${EMPTY}
    Input    10.1086/225469
    Input    ${EMPTY}
    Run Command    edit
    Run Command    list
    ${outputs}=    Outputs
    Should Contain    ${outputs.__str__()}    10.1086/225469

User Can Confirm Reference Before Saving
    Input    10.1038/nature14539
    Input    k
    Run Command    doi
    ${outputs}=    Outputs
    Should Contain    ${outputs.__str__()}    Deep learning
    Should Contain    ${outputs.__str__()}    Viite lisätty

Invalid Or Nonexistent DOI Shows Error
    Input    10.9999/olematon
    Run Command    doi
    ${outputs}=    Outputs
    Should Not Contain    ${outputs.__str__()}    Viite lisätty
    Should Not Contain    ${outputs.__str__()}    Tallennetaanko viite