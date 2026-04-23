$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$kafkaHome = Join-Path $projectRoot 'tools\kafka'
$defaultJavaHome = 'D:\UNIVERSITY\BDTOOLS\bigdatatool\jdk-17.0.2'
$javaHome = if ($env:JAVA_HOME) { $env:JAVA_HOME } else { $defaultJavaHome }
$javaExe = Join-Path $javaHome 'bin\java.exe'
$clusterId = 'bpn3iA_4TbuXcO2VQQU83w'

if (-not (Test-Path $javaExe)) {
	Write-Error "java.exe not found at $javaExe. Set JAVA_HOME to a valid JDK 17 path and rerun."
	exit 1
}

$jvmCfg = Join-Path $javaHome 'lib\jvm.cfg'
if (-not (Test-Path $jvmCfg)) {
	Write-Error "Invalid JDK at $javaHome (missing lib\\jvm.cfg). Install a full JDK 17 and set JAVA_HOME."
	exit 1
}

Set-Location $kafkaHome

& $javaExe -cp '.\libs\*;.\config' kafka.tools.StorageTool format --standalone -t $clusterId -c config\server-local.properties --ignore-formatted
& $javaExe -cp '.\libs\*;.\config' kafka.Kafka config\server-local.properties