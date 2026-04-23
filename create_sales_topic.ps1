$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$kafkaHome = Join-Path $projectRoot 'tools\kafka'

Set-Location $kafkaHome

& 'D:\UNIVERSITY\BDTOOLS\bigdatatool\jdk-17.0.2\bin\java.exe' -cp '.\libs\*;.\config' org.apache.kafka.tools.TopicCommand --create --topic sales --bootstrap-server localhost:9092 --if-not-exists --partitions 1 --replication-factor 1