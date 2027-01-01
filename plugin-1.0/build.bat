@echo off
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%i"
call "%VS%\VC\Auxiliary\Build\vcvars32.bat" >nul 2>nul
cd /d "%~dp0"
for %%t in (RestartOfferTest SaveRulesTest RouteSearchTest RoadFilesTest GpsTest WeaponReturnTest ConditionReturnTest CollectibleDistrictsTest LetterCopyTest SaveFolderChangeTest CleanLeavesTest NightColoursTest ShaderOpacityTest SoundWaitTest BorrowedCodeTest) do cl /nologo /O2 /EHsc /W4 /WX /permissive- /I. tests\%%t.cpp /Fe:tests\%%t.exe && tests\%%t.exe || exit /b 1
for %%f in (SeparateSaves QuickSave SmoothTextOutline RestartMission RoadGuide CollectibleFinder SharpLetters CleanLeaves NightColours SoundWaitFix) do cl /nologo /O2 /MT /EHsc /W4 /WX /permissive- /D_CRT_SECURE_NO_WARNINGS /LD %%f.cpp /Fe:%%f.asi /link /OPT:REF /Brepro user32.lib || exit /b 1
if not exist trial mkdir trial
for %%f in (FusionFixStart) do cl /nologo /O2 /MT /EHsc /W4 /WX /permissive- /D_CRT_SECURE_NO_WARNINGS /LD %%f.cpp /Fe:trial\%%f.asi /link /OPT:REF /Brepro user32.lib || exit /b 1
cl /nologo /O2 /EHsc /W4 /WX /permissive- /I. tests\OtherGameTest.cpp /Fe:tests\OtherGameTest.exe /link /FIXED && tests\OtherGameTest.exe SeparateSaves QuickSave SmoothTextOutline RestartMission RoadGuide CollectibleFinder SharpLetters CleanLeaves NightColours SoundWaitFix trial\FusionFixStart || exit /b 1
del *.obj *.lib *.exp trial\*.lib trial\*.exp tests\*.exe 2>nul
python ..\tools\checks\check_plugins.py --record || exit /b 1
