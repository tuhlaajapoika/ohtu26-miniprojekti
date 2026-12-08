*** Settings ***
Documentation    Resources used by acceptance tests for BibTeX export.

Resource         base_library.resource
Library          OperatingSystem


*** Keywords ***
Create References With Unique Keys
    [Documentation]    Create two article references with the same author and
    ...                year, a separate book and a separate conference references.
    Create Article Reference    A Robot Framework test article    Pekka Klärck    2006
    Create Article Reference    The Second Robot Framework test article    Pekka Klärck    2006
    Create Book Reference    Robot Framework The Book    Janne Härkönen    2008
    Create Conference Reference    The Robot Framework Conference    Juha Rantanen    2008
