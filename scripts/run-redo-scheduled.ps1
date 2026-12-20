<#
Run the photo-redo worker invisibly for Task Scheduler.

The worker's stdout and stderr are kept in separate timestamped files so a
long-running image generation never blocks the next scheduled action from
recording its result.  Concurrency is additionally guarded by the task's
IgnoreNew policy and redo.py's own _redo.lock.
#>

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$logDirectory = Join-Path $projectRoot "logs\redo-scheduled"
$pythonLauncher = Join-Path $env:WINDIR "py.exe"

New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
if (-not (Test-Path -LiteralPath $pythonLauncher -PathType Leaf)) {
    throw "Python launcher does not exist: $pythonLauncher"
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$stdoutPath = Join-Path $logDirectory "$stamp.stdout.log"
$stderrPath = Join-Path $logDirectory "$stamp.stderr.log"
$runnerPath = Join-Path $logDirectory "runner.log"

try {
    # 先掃編輯頁關卡留言（很快；有待處理留言就通知網站 Claude → Codex → agy），失敗不影響重生
    try {
        $scan = Start-Process -FilePath $pythonLauncher -ArgumentList @("-3", "_tools\scan_comments.py") -WorkingDirectory $projectRoot `
            -RedirectStandardOutput (Join-Path $logDirectory "$stamp.comments.log") -RedirectStandardError (Join-Path $logDirectory "$stamp.comments.err.log") `
            -WindowStyle Hidden -Wait -PassThru
        Add-Content -LiteralPath $runnerPath -Encoding UTF8 -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') comments-scan exit=$($scan.ExitCode)"
    } catch { Add-Content -LiteralPath $runnerPath -Encoding UTF8 -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') comments-scan-error=$($_.Exception.Message)" }
    $process = Start-Process `
        -FilePath $pythonLauncher `
        -ArgumentList @("-3", "_tools\redo.py") `
        -WorkingDirectory $projectRoot `
        -RedirectStandardOutput $stdoutPath `
        -RedirectStandardError $stderrPath `
        -WindowStyle Hidden `
        -Wait `
        -PassThru
    Add-Content -LiteralPath $runnerPath -Encoding UTF8 -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') exit=$($process.ExitCode) pid=$($process.Id)"
    exit $process.ExitCode
}
catch {
    Add-Content -LiteralPath $runnerPath -Encoding UTF8 -Value "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') launcher-error=$($_.Exception.Message)"
    throw
}
