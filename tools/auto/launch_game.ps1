param([string]$Exe,[string]$Shot,[string]$Keys="k:enter w:3 k:enter w:5")
Add-Type -TypeDefinition 'using System;using System.Runtime.InteropServices;public class WL{[DllImport("user32.dll")]public static extern bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l);[DllImport("user32.dll",CharSet=CharSet.Unicode)]public static extern IntPtr FindWindow(string c,string t);[DllImport("user32.dll",CharSet=CharSet.Unicode)]public static extern IntPtr FindWindowEx(IntPtr p,IntPtr a,string c,string t);}'
$p=Start-Process $Exe -WorkingDirectory (Split-Path $Exe) -PassThru; "started pid $($p.Id)"
$z=[IntPtr]::Zero; $d=$z; for($i=0;$i -lt 10 -and $d -eq $z;$i++){ Start-Sleep 1; $d=[WL]::FindWindow('#32770','Device Selection') }
if($d -ne $z){ [void][WL]::PostMessage([WL]::FindWindowEx($d,$z,'Button','OK'),0xF5,$z,$z); 'dialog accepted' }
$Shot=[IO.Path]::GetFullPath([IO.Path]::Combine($PWD.Path,$Shot))
Start-Sleep 4; Push-Location "$PSScriptRoot\..\.."; try { python -m tools.shared.game_window f w:7 $Keys.Split(" ") "s:$Shot" } finally { Pop-Location }
Get-Process -Id $p.Id -ErrorAction SilentlyContinue | Select-Object Id,Responding,WorkingSet64

