﻿# cua-input-guard.ps1 — диагностика и восстановление синтетического ввода Computer Use (Windows)
#
# Назначение: если Computer Use перестал вставлять клики/клавиши (sendInput возвращает 0 событий),
# скрипт определяет, заблокирован ли ввод на рабочем столе, и по ключу -Fix снимает залипшую блокировку.
# Права: обычные пользовательские. Защитные механизмы Windows (UAC, UIPI, антивирус) не затрагиваются.
#
# Примеры:
#   powershell -NoProfile -ExecutionPolicy Bypass -File cua-input-guard.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File cua-input-guard.ps1 -Fix
#   powershell -NoProfile -ExecutionPolicy Bypass -File cua-input-guard.ps1 -Fix -Log verbose.log
#
# Коды выхода: 0 — ввод работает; 1 — ввод заблокирован (без -Fix не исправлялось); 2 — ошибка.

param(
    [switch]$Fix,
    [string]$Log = (Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) 'cua-input-guard.log')
)

$ErrorActionPreference = 'Stop'
$utf8 = New-Object System.Text.UTF8Encoding($false)

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class InputProbe {
  [StructLayout(LayoutKind.Sequential)] public struct KEYBDINPUT { public ushort wVk; public ushort wScan; public uint dwFlags; public uint time; public IntPtr dwExtraInfo; }
  [StructLayout(LayoutKind.Sequential)] public struct MOUSEINPUT { public int dx; public int dy; public uint mouseData; public uint dwFlags; public uint time; public IntPtr dwExtraInfo; }
  [StructLayout(LayoutKind.Explicit)] public struct INPUTUNION { [FieldOffset(0)] public KEYBDINPUT ki; [FieldOffset(0)] public MOUSEINPUT mi; }
  [StructLayout(LayoutKind.Sequential)] public struct INPUT { public uint type; public INPUTUNION u; }
  [DllImport("user32.dll", SetLastError=true)] public static extern uint SendInput(uint n, INPUT[] p, int size);
  [DllImport("user32.dll", SetLastError=true)] public static extern bool BlockInput(bool fBlockIt);
  public static uint Probe() {
    INPUT[] a = new INPUT[2];
    a[0].type = 1; a[0].u.ki.wVk = 0x87;   // F24 — безвредная клавиша
    a[1].type = 1; a[1].u.ki.wVk = 0x87; a[1].u.ki.dwFlags = 2;  // KEYEVENTF_KEYUP
    return SendInput(2, a, Marshal.SizeOf(typeof(INPUT)));
  }
}
"@

function Write-Log([string]$msg) {
    $line = "{0} {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $msg
    Write-Output $line
    try { [System.IO.File]::AppendAllText($Log, $line + [Environment]::NewLine, $utf8) } catch { }
}

$probe = [int][InputProbe]::Probe()
Write-Log ("probe_sendinput={0} (2 = ввод доставляется, 0 = заблокирован)" -f $probe)

if ($probe -eq 0 -and $Fix) {
    $r = [InputProbe]::BlockInput($false)
    Start-Sleep -Milliseconds 150
    $probe2 = [int][InputProbe]::Probe()
    Write-Log ("blockinput_clear={0} probe_after={1}" -f $r, $probe2)
    if ($probe2 -gt 0) { Write-Log 'RESULT=recovered'; exit 0 }
    Write-Log 'RESULT=still_blocked (проверьте: активная сессия удалённого доступа, экран блокировки, UAC-запрос на защищённом рабочем столе)'
    exit 1
}

if ($probe -eq 0) { Write-Log 'RESULT=blocked (запустите с -Fix для снятия блокировки)'; exit 1 }
Write-Log 'RESULT=ok'; exit 0