[Version]
Class=IEXPRESS
SEDVersion=3

[Options]
PackagePurpose=InstallApp
ShowInstallProgramWindow=0
HideExtractAnimation=1
UseLongFileName=1
InsideCompressed=0
CAB_FixedSize=0
CAB_ResvCodeSigning=0
RebootMode=N
InstallPrompt=
DisplayLicense=
FinishMessage=
TargetName=v1_effects_installer_v3.exe
FriendlyName=Number Fun V1 Effects Installer
AppLaunched=wscript.exe INSTALL.vbs
PostInstallCmd=<None>
AdminQuietInstCmd=
UserQuietInstCmd=
SourceFiles=SourceFiles

[Strings]
FILE0="app.html"
FILE1="INSTALL.vbs"
FILE2="START_APP.vbs"
FILE3="UNINSTALL.vbs"

[SourceFiles]
SourceFiles0=v1_payload\

[SourceFiles0]
%FILE0%=
%FILE1%=
%FILE2%=
%FILE3%=
