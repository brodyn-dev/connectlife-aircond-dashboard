' Starts the dashboard in the background with no console window.
' Put a SHORTCUT to this file in the Windows Startup folder (Win+R, "shell:startup"),
' not a copy: the path to run_dashboard.bat is resolved from this file's own folder.
Set fso = CreateObject("Scripting.FileSystemObject")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
Set shell = CreateObject("WScript.Shell")
shell.Run """" & folder & "\run_dashboard.bat""", 0, False
