$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$defaultJavaHome = 'D:\UNIVERSITY\BDTOOLS\bigdatatool\jdk-17.0.2'
$env:JAVA_HOME = if ($env:JAVA_HOME) { $env:JAVA_HOME } else { $defaultJavaHome }
$env:HADOOP_HOME = Join-Path $projectRoot 'tools\hadoop'
$env:PYSPARK_DRIVER_PYTHON = 'D:\UNIVERSITY\BDTOOLS\.venv\Scripts\python.exe'
$env:PYSPARK_PYTHON = 'D:\UNIVERSITY\BDTOOLS\.venv\Scripts\python.exe'
$env:POSTGRES_HOST = 'localhost'
$env:POSTGRES_USER = 'postgres'
$env:POSTGRES_PASSWORD = '123456'
$env:POSTGRES_URL = 'jdbc:postgresql://localhost:5432/sales'
$javaExe = Join-Path $env:JAVA_HOME 'bin\java.exe'

if (-not (Test-Path $javaExe)) {
	Write-Error "java.exe not found at $javaExe. Set JAVA_HOME to a valid JDK 17 path and rerun."
	exit 1
}

$jvmCfg = Join-Path $env:JAVA_HOME 'lib\jvm.cfg'
if (-not (Test-Path $jvmCfg)) {
	Write-Error "Invalid JDK at $env:JAVA_HOME (missing lib\\jvm.cfg). Install a full JDK 17 and set JAVA_HOME."
	exit 1
}

$env:PATH = "$env:JAVA_HOME\bin;$env:HADOOP_HOME\bin;$env:PATH"

$checkpointPath = Join-Path $projectRoot 'checkpoints\main'
if (Test-Path $checkpointPath) {
	Remove-Item -Recurse -Force $checkpointPath
}

& 'D:\UNIVERSITY\BDTOOLS\.venv\Scripts\python.exe' (Join-Path $projectRoot 'spark_streaming.py')