# Installa Bobina per l'utente di Windows che lo avvia. Non servono i permessi di amministratore.
# Installa solo il programma, senza film: una collezione già presente in Documenti\Bobina non viene toccata.
# Rilanciarlo serve anche ad aggiornare Bobina. Con -Aggiorna (pacchetto di aggiornamento) richiede che ci sia già.
param(
  [string]$Programma = (Join-Path $env:LOCALAPPDATA 'Programs\Bobina'),
  [switch]$SenzaAvvio,
  [switch]$Aggiorna
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$qui = $PSScriptRoot
$chiave = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Bobina'

try {
  Write-Host ''
  Write-Host $(if ($Aggiorna) { '  Aggiornamento di Bobina' } else { '  Installazione di Bobina' }) -ForegroundColor Yellow
  Write-Host ''
  if (-not [Environment]::Is64BitOperatingSystem) { throw 'Bobina richiede Windows a 64 bit.' }
  if (-not (Test-Path -LiteralPath "$qui\Bobina\Bobina.exe")) { throw 'Manca la cartella "Bobina" accanto a questo programma. Copia sul PC tutta la cartella di installazione, non solo questo file.' }
  $versione = [version](Get-Item -LiteralPath "$qui\Bobina\Bobina.exe").VersionInfo.ProductVersion
  if (Test-Path -LiteralPath "$Programma\Bobina.exe") {
    $presente = [version](Get-Item -LiteralPath "$Programma\Bobina.exe").VersionInfo.ProductVersion
    if ($presente -gt $versione) { throw "Su questo PC c'è già una versione più recente ($presente)." }
  } elseif ($Aggiorna) { throw 'Bobina non è installata su questo PC. Usa il pacchetto di installazione.' }

  $wv = '{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
  $trovato = foreach ($r in "HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\$wv", "HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\$wv", "HKCU:\Software\Microsoft\EdgeUpdate\Clients\$wv") {
    $pv = (Get-ItemProperty -LiteralPath $r -ErrorAction SilentlyContinue).pv
    if ($pv -and $pv -ne '0.0.0.0') { $pv }
  }
  if (-not $trovato) { throw 'Manca "Microsoft Edge WebView2 Runtime", che di solito è già in Windows. Scaricalo dal sito di Microsoft (https://developer.microsoft.com/microsoft-edge/webview2), poi riavvia questa installazione.' }

  while (Get-Process -Name Bobina -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith("$Programma\", 'OrdinalIgnoreCase') }) {
    Read-Host '  Bobina è aperta: chiudila, poi premi Invio'
  }

  Write-Host '  1. Copio il programma...'
  $nuova = "$Programma.nuova"; $vecchia = "$Programma.vecchia"
  foreach ($c in $nuova, $vecchia) { if (Test-Path -LiteralPath $c) { Remove-Item -LiteralPath $c -Recurse -Force } }
  New-Item -ItemType Directory -Force (Split-Path $Programma) | Out-Null
  Copy-Item -LiteralPath "$qui\Bobina" -Destination $nuova -Recurse
  Copy-Item -LiteralPath "$qui\disinstalla.ps1" -Destination $nuova
  Get-ChildItem -LiteralPath $nuova -Recurse -File | Unblock-File
  if (Test-Path -LiteralPath $Programma) { Move-Item -LiteralPath $Programma -Destination $vecchia }
  try { Move-Item -LiteralPath $nuova -Destination $Programma }
  catch { if (Test-Path -LiteralPath $vecchia) { Move-Item -LiteralPath $vecchia -Destination $Programma }; throw }   # torna quella di prima
  if (Test-Path -LiteralPath $vecchia) { Remove-Item -LiteralPath $vecchia -Recurse -Force }

  Write-Host '  2. Creo i collegamenti...'
  $ws = New-Object -ComObject WScript.Shell
  foreach ($d in [Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs')) {
    $l = $ws.CreateShortcut("$d\Bobina.lnk")
    $l.TargetPath = "$Programma\Bobina.exe"; $l.WorkingDirectory = $Programma; $l.Description = 'Film e serie di casa'
    $l.Save()
  }
  # Voce in Impostazioni > App e in Pannello di controllo > Programmi e funzionalità
  $disinstalla = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Programma\disinstalla.ps1`""
  New-Item -Path $chiave -Force | Out-Null
  $valori = @{ DisplayName = 'Bobina'; Publisher = 'Bobina'; DisplayIcon = "$Programma\Bobina.exe"; InstallLocation = $Programma
    DisplayVersion = (Get-Item -LiteralPath "$Programma\Bobina.exe").VersionInfo.ProductVersion
    UninstallString = "$disinstalla"; QuietUninstallString = "$disinstalla -Silenzioso" }
  foreach ($v in $valori.GetEnumerator()) { Set-ItemProperty -Path $chiave -Name $v.Key -Value $v.Value }
  foreach ($n in 'NoModify', 'NoRepair') { Set-ItemProperty -Path $chiave -Name $n -Value 1 -Type DWord }
  $kb = [int]((Get-ChildItem -LiteralPath $Programma -Recurse -File | Measure-Object Length -Sum).Sum / 1KB)
  Set-ItemProperty -Path $chiave -Name EstimatedSize -Value $kb -Type DWord
  if (-not $SenzaAvvio) { Start-Process -FilePath "$Programma\Bobina.exe" }
  Write-Host ''
  Write-Host $(if ($Aggiorna) { "  Fatto. Bobina è aggiornata alla versione $versione. La collezione non è stata toccata." } else { '  Fatto. Bobina si apre dall''icona sul desktop.' }) -ForegroundColor Green
  if (-not $Aggiorna) { Write-Host '  Per toglierla: Pannello di controllo > Programmi e funzionalità > Bobina.' }
} catch {
  Write-Host ''
  Write-Host "  $(if ($Aggiorna) { 'Aggiornamento non riuscito' } else { 'Installazione non riuscita' }): $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
