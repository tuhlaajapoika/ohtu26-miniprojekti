*** Settings ***
Resource  resources.robot
Library    OperatingSystem
Test Teardown    Close

*** Test Cases ***
Export Reference With Unique Entry Key
    Create Articles With Unique Key
    Run Command    export
    ${export_path}=    Get Export Path
    ${bibtex}=    Get File    ${export_path}
    Should Contain    ${bibtex}    Levänen2025-ARobot
    Should Contain    ${bibtex}    Levänen2025-TheSec
