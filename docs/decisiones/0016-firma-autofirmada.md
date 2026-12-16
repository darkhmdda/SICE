# 0016 · Firma del programa con un certificado propio (gratuito)

- **Estado:** aceptada
- **Fecha:** 2026-12-16
- **Versión:** 0.9.0

## Contexto

Sin firma, Windows muestra «Editor desconocido» al instalar y SmartScreen avisa «Windows protegió su PC». Se pidió firmar el programa **sin pagar**.

Opciones revisadas:

| Opción | Costo | Por qué no (o sí) |
|---|---|---|
| Certificado comercial de firma de código (OV/EV) | Pago anual | Es lo único en lo que **cualquier** Windows confía, pero tiene costo cada año y pide verificar identidad. |
| Programas gratuitos de firma para proyectos de código abierto | Gratis | Exigen una licencia de código abierto; el SICE es propietario ([LICENSE](../../LICENSE)). |
| **Certificado autofirmado** | **Gratis** | Windows no lo conoce por sí solo, pero cada PC del plantel puede confiar en él una vez. **Elegida.** |

## Decisión

1. El titular crea **una vez**, en su propia PC, un certificado autofirmado **solo para firmar código**, de 10 años (`empaquetado/crear-certificado.ps1`). La clave privada (`sice.pfx`) nunca se sube al repositorio.
2. El `.pfx` (en base64) y su clave se guardan como **secretos de GitHub**: `SICE_CERT_PFX_BASE64` y `SICE_CERT_CLAVE`.
3. `empaquetado/construir.py` firma `SICE.exe`, el instalador y el desinstalador con `signtool` cuando existen `SICE_CERT_PFX` y `SICE_CERT_CLAVE`. Lleva **sello de tiempo** gratuito: la firma sigue siendo válida aunque el certificado venza después.
4. Cada versión publicada trae además `SICE-certificado.cer` (solo la parte pública) y `confiar-en-sice.bat`. Ejecutado una vez como administrador en una PC del plantel, la hace confiar en el certificado.
5. Sin los secretos, todo sale sin firmar, como antes. La revisión automática prueba de todos modos la firma con un certificado temporal que no se publica.

## Consecuencias

- En las PCs del plantel que ejecutaron `confiar-en-sice.bat`, el instalador muestra el editor **verificado** y Windows detecta si alguien modificó el `.exe`.
- En **cualquier otra PC**, el aviso sigue igual que sin firma: un certificado autofirmado no da reputación ante SmartScreen. Solo un certificado comercial lo quita.
- **Cuidar `sice.pfx` y su clave:** quien los tenga puede firmar programas en nombre del SICE, y las PCs del plantel confiarían en ellos. El certificado solo sirve para firmar código. Si se pierde o se filtra, se crea otro, se cambian los secretos y se quita el anterior de las PCs (`certmgr.msc`).
- Para cambiar a un certificado comercial en el futuro, basta con poner ese `.pfx` en los mismos secretos; no cambia el código.
