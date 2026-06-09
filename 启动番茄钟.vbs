Set objShell = CreateObject("WScript.Shell")
Set objFSO = CreateObject("Scripting.FileSystemObject")
scriptDir = objFSO.GetParentFolderName(WScript.ScriptFullName)
pythonScript = scriptDir & "\pomodoro_timer.py"

If Not objFSO.FileExists(pythonScript) Then
    MsgBox "Cannot find pomodoro_timer.py - please keep this file in the same folder as pomodoro_timer.py", 48, "Pomodoro Timer"
    WScript.Quit 1
End If

On Error Resume Next
objShell.Run "pythonw """ & pythonScript & """", 1, False
If Err.Number <> 0 Then
    Err.Clear
    objShell.Run "py """ & pythonScript & """", 1, False
    If Err.Number <> 0 Then
        Err.Clear
        objShell.Run "python """ & pythonScript & """", 1, False
        If Err.Number <> 0 Then
            MsgBox "Cannot launch Python. Please install Python and add it to system PATH.", 48, "Pomodoro Timer"
            WScript.Quit 1
        End If
    End If
End If
On Error Goto 0