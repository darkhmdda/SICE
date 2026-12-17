; Instalador del SICE para Windows (Inno Setup 6).
; Se compila con:  python empaquetado/construir.py --instalador
; (o: ISCC /DVersion=0.4.0 empaquetado\sice.iss, después de construir dist\SICE).
; Ver docs/empaquetado.md y la decisión 0011.

#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{8F1C2B4E-5A6D-4E7F-9A1B-2C3D4E5F6A7B}
AppName=SICE
AppVersion={#Version}
AppVerName=SICE {#Version}
AppPublisher=CECyTEM Plantel Senguio
AppCopyright=Copyright (c) 2026 darkhmdda. Todos los derechos reservados.
AppComments=Sistema de Inventario y Control de Equipos
DefaultDirName={autopf}\SICE
DefaultGroupName=SICE
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=SICE-instalador-{#Version}
; Licencia propietaria (LICENSE): construir.py la copia a dist\SICE\LICENCIA.txt. Hay que aceptarla para instalar.
LicenseFile=..\dist\SICE\LICENCIA.txt
SetupIconFile=..\sice\static\img\sice.ico
UninstallDisplayIcon={app}\SICE.exe
UninstallDisplayName=SICE (inventario CECyTEM Senguio)
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Python 3.12 (con el que se construye SICE.exe) necesita Windows 8.1 o superior.
MinVersion=6.3
; Si el SICE está abierto, el instalador pide cerrarlo (sice/escritorio.py crea este mutex).
AppMutex=SICE_CECyTEM_Senguio
; Firma (decisión 0016): construir.py define Firmar y la herramienta «sice» si hay certificado.
#ifdef Firmar
SignTool=sice
SignedUninstaller=yes
#endif

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "escritorio"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos:"
Name: "inicio"; Description: "Iniciar el SICE junto con Windows (en segundo plano, ícono junto al reloj)"; GroupDescription: "Servidor:"
Name: "red"; Description: "Permitir el acceso desde otras PCs de la red local"; GroupDescription: "Servidor:"; Flags: unchecked

[Dirs]
; Carpeta de datos compartida por todos los usuarios de la PC. NO se borra al desinstalar.
Name: "{commonappdata}\SICE"; Permissions: users-modify

[Files]
Source: "..\dist\SICE\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[INI]
; sice.ini: si ya existe (actualización), se respetan los valores que tenga.
Filename: "{commonappdata}\SICE\sice.ini"; Section: "servidor"; Key: "red"; String: "1"; Tasks: red
Filename: "{commonappdata}\SICE\sice.ini"; Section: "servidor"; Key: "red"; String: "0"; Tasks: not red; Flags: createkeyifdoesntexist
Filename: "{commonappdata}\SICE\sice.ini"; Section: "servidor"; Key: "puerto"; String: "8090"; Flags: createkeyifdoesntexist

[Icons]
Name: "{autoprograms}\SICE"; Filename: "{app}\SICE.exe"; Comment: "Inventario del CECyTEM Senguio"
Name: "{autodesktop}\SICE"; Filename: "{app}\SICE.exe"; Tasks: escritorio
Name: "{commonstartup}\SICE (segundo plano)"; Filename: "{app}\SICE.exe"; Parameters: "--segundo-plano"; Tasks: inicio

[Run]
; Regla del Firewall de Windows (solo redes privadas y de dominio). Solo importa si se activa la red local.
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""SICE"""; Flags: runhidden
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""SICE"" dir=in action=allow program=""{app}\SICE.exe"" enable=yes profile=private,domain"; Flags: runhidden; StatusMsg: "Configurando el Firewall de Windows..."
Filename: "{app}\SICE.exe"; Description: "Abrir el SICE ahora"; Flags: postinstall nowait skipifsilent runasoriginaluser

[UninstallRun]
Filename: "{app}\SICE.exe"; Parameters: "--detener"; Flags: runhidden waituntilterminated; RunOnceId: "ApagarSICE"
Filename: "{sys}\taskkill.exe"; Parameters: "/im SICE.exe /f"; Flags: runhidden; RunOnceId: "DetenerSICE"
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""SICE"""; Flags: runhidden; RunOnceId: "QuitarFirewall"

[Messages]
spanish.FinishedLabel=El SICE quedó instalado. Sus datos y respaldos se guardan en C:\ProgramData\SICE (no se borran al desinstalar).
