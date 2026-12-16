# Revisión automática: comprueba que SICE.exe y el instalador quedaron firmados con el certificado dado.
# Deja junto a ellos SICE-certificado.cer (parte pública) y confiar-en-sice.bat, y hace que este
# Windows confíe en el certificado igual que una PC del plantel. Ver la decisión 0016.
param([Parameter(Mandatory)][string]$Pfx, [Parameter(Mandatory)][string]$Clave)

$ErrorActionPreference = 'Stop'
$cert = New-Object Security.Cryptography.X509Certificates.X509Certificate2($Pfx, $Clave)
[IO.File]::WriteAllBytes((Join-Path $PWD 'dist\SICE-certificado.cer'), $cert.Export('Cert'))
Copy-Item empaquetado\confiar-en-sice.bat dist\

cmd /c "dist\confiar-en-sice.bat /silencioso"
if ($LASTEXITCODE -ne 0) { throw "confiar-en-sice.bat terminó con código $LASTEXITCODE" }

$archivos = @(Get-Item dist\SICE\SICE.exe) + @(Get-ChildItem dist\SICE-instalador-*.exe)
foreach ($archivo in $archivos) {
    $firma = Get-AuthenticodeSignature $archivo.FullName
    if ($firma.Status -ne 'Valid') { throw "$($archivo.Name): firma $($firma.Status) ($($firma.StatusMessage))" }
    if ($firma.SignerCertificate.Thumbprint -ne $cert.Thumbprint) { throw "$($archivo.Name) está firmado con otro certificado" }
    if (-not $firma.TimeStamperCertificate) { throw "$($archivo.Name) no tiene sello de tiempo" }
    Write-Host "$($archivo.Name): firmado por $($firma.SignerCertificate.Subject), con sello de tiempo."
}
