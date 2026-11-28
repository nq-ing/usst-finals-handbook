on run argv
    set sourceFile to POSIX file (item 1 of argv)
    set targetFile to POSIX file (item 2 of argv)
    set copyName to item 3 of argv
    with timeout of 55 seconds
        tell application id "com.microsoft.PowerPoint"
            open sourceFile
            set deck to presentation copyName
            try
                repeat with slideIndex from 1 to count slides of deck
                    set slideTransition to slide show transition of slide slideIndex of deck
                    if hidden of slideTransition then set hidden of slideTransition to false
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
