*** Settings ***
Documentation    Resources used by user story acceptance tests for BibTeX export.

Resource         base_library.resource
Library          OperatingSystem


*** Keywords ***
Create References For BibTex Format Verification
    [Documentation]    Save references that differ in format between the
    ...    repository and exported file. Some fields are handled as special cases.
    Create Article Reference
    ...    The {UNIX} Time-Sharing System
    ...    Dennis M. Ritchie and Ken Thompson
    ...    1974
    ...    10.1145/361011.361061
    ...    excluded_tag
    Create Book Reference    The {\TeX}book    Donald E. Knuth    1984
    Create Prefilled Book Reference By An Organization
    ...    Export Test Organization Book    Robot Framework Ltd.    2026

Create References For Repository Export
    [Documentation]    Save distinguishable references of the supported test types.
    Create Article Reference    Export Test Article    Margaret Hamilton    1979
    Create Book Reference    Export Test Book    Donald E. Knuth    1984
    Create Conference Reference    Export Test Conference    Alan Turing    1950
    Create Prefilled Book Reference By An Organization
    ...    Export Test Organization Book    Robot Framework Ltd.    2026
    Create General Reference    Export Test General Reference    Matti Meikäläinen    2000

Create References With Unique Keys
    [Documentation]    Create two article references with the same author and
    ...                year, a separate book and a separate conference references.
    Create Article Reference    A Robot Framework test article    Pekka Klärck    2006
    Create Article Reference    The Second Robot Framework test article    Pekka Klärck    2006
    Create Book Reference    Robot Framework The Book    Janne Härkönen    2008
    Create Conference Reference    The Robot Framework Conference    Juha Rantanen    2008
