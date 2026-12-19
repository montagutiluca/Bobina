# Toglie il programma Bobina. La collezione in Documenti resta dov'è.
param([switch]$Silenzioso)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$qui = $PSScriptRoot
$dati = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Bobina'
if ((Split-Path $qui -Leaf) -ne 'Bobina' -or -not (Test-Path -LiteralPath "$qui\Bobina.exe")) { exit 1 }
function Show-Messaggio($testo, $pulsanti, $icona) { if ($Silenzioso) { 'Yes' } else { [Windows.Forms.MessageBox]::Show($testo, 'Bobina', $pulsanti, $icona) } }
if ((Show-Messaggio "Togliere il programma Bobina?`n`nLa collezione non viene cancellata: resta in`n$dati" 'YesNo' 'Question') -ne 'Yes') { exit 0 }
if (Get-Process -Name Bobina -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith("$qui\", 'OrdinalIgnoreCase') }) { Show-Messaggio 'Bobina è aperta: chiudila e riprova.' 'OK' 'Warning' | Out-Null; exit 1 }
Set-Location $env:TEMP
foreach ($d in [Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs')) {
  if (Test-Path -LiteralPath "$d\Bobina.lnk") { Remove-Item -LiteralPath "$d\Bobina.lnk" }
}
Remove-Item -LiteralPath $qui -Recurse -Force
Remove-Item -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Bobina' -Recurse -ErrorAction SilentlyContinue
Show-Messaggio 'Bobina è stata tolta da questo computer.' 'OK' 'Information' | Out-Null
