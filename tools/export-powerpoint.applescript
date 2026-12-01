on run argv
    set sourceFile to POSIX file (item 1 of argv)
    set targetFile to POSIX file (item 2 of argv)
    set copyName to item 3 of argv
    set hideMasterFrom to 0
    if (count of argv) is 4 then set hideMasterFrom to (item 4 of argv as integer)
    with timeout of 55 seconds
        tell application id "com.microsoft.PowerPoint"
            open sourceFile
            set deck to presentation copyName
            try
                repeat with slideIndex from 1 to count slides of deck
                    set originalSlide to slide slideIndex of deck
                    set slideTransition to slide show transition of originalSlide
                    if hidden of slideTransition then set hidden of slideTransition to false
                    if hideMasterFrom > 0 and slideIndex ≥ hideMasterFrom then set display master shapes of originalSlide to false
                end repeat
                save deck in targetFile as save as PDF
            on error messageText number errorNumber
                close deck saving no
                error messageText number errorNumber
            end try
            close deck saving no
        end tell
    end timeout
end run
