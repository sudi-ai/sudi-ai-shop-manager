Option Explicit

Dim shell, fso, folder, appFile, edgePath, appUrl, command
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
appFile = folder & "\app.html"

If Not fso.FileExists(appFile) Then
    MsgBox "The application file is missing. Please reinstall.", 16, "Number Fun V1"
    WScript.Quit 1
End If

edgePath = shell.ExpandEnvironmentStrings("%ProgramFiles(x86)%") & "\Microsoft\Edge\Application\msedge.exe"
If Not fso.FileExists(edgePath) Then edgePath = shell.ExpandEnvironmentStrings("%ProgramFiles%") & "\Microsoft\Edge\Application\msedge.exe"

appUrl = "file:///" & Replace(appFile, "\", "/")
If fso.FileExists(edgePath) Then
    command = Chr(34) & edgePath & Chr(34) & " --app=" & Chr(34) & appUrl & Chr(34) & " --start-maximized"
    shell.Run command, 1, False
Else
    shell.Run Chr(34) & appFile & Chr(34), 1, False
End If

