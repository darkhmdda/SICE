# SICE: crea el certificado GRATUITO (autofirmado) para firmar el programa.
# Se ejecuta UNA sola vez, en tu PC con Windows, NO en GitHub ni en el servidor del plantel.
#
#   powershell -ExecutionPolicy Bypass -File empaquetado\crear-certificado.ps1
#
# Deja en Documentos\SICE-firma:
#   sice.pfx                   certificado CON la clave privada: guárdalo en una USB y no lo compartas
#   SICE-certificado.cer       parte pública: es la que se instala en las PCs del plantel
#   SICE_CERT_PFX_BASE64.txt   texto para el secreto SICE_CERT_PFX_BASE64 de GitHub
#   SICE_CERT_CLAVE.txt        texto para el secreto SICE_CERT_CLAVE de GitHub
# Ver docs/empaquetado.md § Firma y la decisión 0016.
param([string]$Nombre = 'SICE')

$ErrorActionPreference = 'Stop'
$destino = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'SICE-firma'
if (Test-Path (Join-Path $destino 'sice.pfx')) {
    throw "Ya existe $destino\sice.pfx. Si de verdad quieres otro certificado, mueve esa carpeta primero."
}
New-Item -ItemType Directory -Force $destino | Out-Null

# Solo sirve para firmar programas (no para sitios web ni correos). Vale 10 años.
$cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject "CN=$Nombre" `
    -KeyAlgorithm RSA -KeyLength 3072 -HashAlgorithm SHA256 -KeyExportPolicy Exportable `
    -CertStoreLocation Cert:\CurrentUser\My -NotAfter (Get-Date).AddYears(10)

$bytes = New-Object byte[] 24
[Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$clave = ([Convert]::ToBase64String($bytes)) -replace '[+/=]', 'x'
$segura = ConvertTo-SecureString $clave -AsPlainText -Force

$pfx = Join-Path $destino 'sice.pfx'
Export-PfxCertificate -Cert $cert -FilePath $pfx -Password $segura | Out-Null
Export-Certificate -Cert $cert -FilePath (Join-Path $destino 'SICE-certificado.cer') -Type CERT | Out-Null
[Convert]::ToBase64String([IO.File]::ReadAllBytes($pfx)) | Set-Content -Encoding ascii -NoNewline (Join-Path $destino 'SICE_CERT_PFX_BASE64.txt')
$clave | Set-Content -Encoding ascii -NoNewline (Join-Path $destino 'SICE_CERT_CLAVE.txt')
Remove-Item "Cert:\CurrentUser\My\$($cert.Thumbprint)"   # queda solo en sice.pfx

Write-Host ''
Write-Host "Listo. Archivos en $destino"
Write-Host 'Siguiente paso: en GitHub, Settings > Secrets and variables > Actions > New repository secret:'
Write-Host '  SICE_CERT_PFX_BASE64 = contenido de SICE_CERT_PFX_BASE64.txt'
Write-Host '  SICE_CERT_CLAVE      = contenido de SICE_CERT_CLAVE.txt'
Write-Host 'Después borra esos dos .txt y guarda sice.pfx y la clave en un lugar seguro (por ejemplo, una USB).'
Invoke-Item $destino
