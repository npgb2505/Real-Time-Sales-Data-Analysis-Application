# Running the Real-Time Sales Pipeline on Windows

This project has been adapted for the Windows workspace layout in this repo. Use the following order.

## Prerequisites

- Python virtual environment in `D:\UNIVERSITY\BDTOOLS\.venv`
- Superset virtual environment in `D:\UNIVERSITY\BDTOOLS\.venv-superset`
- PostgreSQL server running locally and reachable on `localhost:5432`
- Java 17 from `D:\UNIVERSITY\BDTOOLS\bigdatatool\jdk-17.0.2`

## One-time setup

1. Install Python dependencies for the main app if needed:

```powershell
pip install -r D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\requirements.txt
```

2. Prepare the CSVs used by the pipeline:

```powershell
powershell -ExecutionPolicy Bypass -File D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\data_preparartion.py
```

3. Create the PostgreSQL database and tables after PostgreSQL is running:

```powershell
powershell -ExecutionPolicy Bypass -File D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\initialize_postgres_schema.ps1
```

## Runtime order

1. Start Kafka:

```powershell
powershell -ExecutionPolicy Bypass -File D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\run_local_kafka.ps1
```

2. Start the Spark streaming consumer:

```powershell
powershell -ExecutionPolicy Bypass -File D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\run_spark_stream.ps1
```

3. Send a small producer burst to Kafka:

```powershell
powershell -ExecutionPolicy Bypass -File D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\run_sales_producer.ps1
```

4. Start Superset for dashboards:

```powershell
powershell -ExecutionPolicy Bypass -File D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\run_superset.ps1
```

## Use Metabase instead of Superset (recommended if Superset loader hangs)

1. Start Metabase with Docker:

```powershell
powershell -ExecutionPolicy Bypass -File D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\run_metabase.ps1
```

2. Open `http://127.0.0.1:8091`
3. Complete first-time Metabase setup (admin account).
4. Add PostgreSQL as a data source in Metabase with:

- Host: `host.docker.internal`
- Port: `5432`
- Database: `sales`
- Username: `postgres`
- Password: `123456`

5. Build dashboards using the `sales` and `stocks` tables.

### Automated Metabase Dashboard Setup (New)

Instead of manually setting up Metabase, you can run the automated Python script which configures the database, syncs schemas, and generates 6 ready-to-use charts:

```powershell
D:\UNIVERSITY\BDTOOLS\.venv\Scripts\python.exe D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\bootstrap_metabase_dashboard.py
```
*(Wait ~30 seconds after Metabase starts for the script to finish. Login with `admin@metabase.local` / `admin123_Password!`)*

To stop Metabase:

```powershell
docker compose -f D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\docker-compose.metabase.yml down
```

## Running Apache Airflow with Docker (New)

To automate the execution of the data pipeline (`data_preparartion.py` and `generate_sales_data.py`), you can use the newly added Airflow Docker setup:

1. Stop any manually running background producer scripts.
2. Run Airflow in standalone mode:

```powershell
docker compose -f D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\docker-compose.airflow.yml up -d
```

3. Open Airflow at `http://127.0.0.1:8080`.
4. Login with Username: `airflow`, Password: `airflow` (or check `standalone_admin_password.txt`).
5. Find the `begin_the_app` DAG and turn it ON to schedule tasks automatically.

To stop Airflow:

```powershell
docker compose -f D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\docker-compose.airflow.yml down
```

## Alternative: Run Superset with Docker Compose

If local Superset keeps freezing at the loading spinner, run the Docker path instead (recommended fallback).

1. Start Docker Desktop.
2. From `D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application`, run:

```powershell
docker compose -f docker-compose.superset.yml up -d
```

Or use the helper script:

```powershell
powershell -ExecutionPolicy Bypass -File D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\run_superset_docker.ps1
```

3. Open Superset at `http://127.0.0.1:8090/login/?next=%2Fsuperset%2Fwelcome%2F`
4. Login with:
	- Username: `admin`
	- Password: `admin123`

To stop Docker Superset:

```powershell
docker compose -f docker-compose.superset.yml down
```

## Superset notes

- Superset uses the repo-local metadata database at `D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\.superset\superset.db`.
- The startup script now bootstraps a `Real-Time Sales Overview` dashboard automatically from the local PostgreSQL `sales` database.
- The dashboard server is available at `http://127.0.0.1:8089`.
- Login credentials are reset on each `run_superset.ps1` startup to:
	- Username: `admin`
	- Password: `admin123`
- If you want to refresh the Superset metadata, rerun `run_superset.ps1`; it will rebuild the dashboard idempotently.

## Useful environment variables

- `POSTGRES_HOST=localhost`
- `POSTGRES_USER=postgres`
- `POSTGRES_PASSWORD=123456`
- `POSTGRES_URL=jdbc:postgresql://localhost:5432/sales`
- `KAFKA_BOOTSTRAP_SERVERS=localhost:9092`
- `KAFKA_TOPIC_NAME=sales`

## PostgreSQL credentials used in this workspace

- Username: `postgres`
- Password: `123456`
- Database: `sales`

## Troubleshooting

- If Spark fails on Windows file permissions, verify `D:\UNIVERSITY\BDTOOLS\Real-Time-Sales-Data-Analysis-Application\tools\hadoop\bin\winutils.exe` and `hadoop.dll` exist.
- If Kafka refuses to start, make sure port `9093` is free and the broker is using `tools\kafka\kraft-logs-clean`.
- If Superset refuses to start, confirm `SUPERSET_CONFIG_PATH` points to `superset_config.py`.
- If Superset opens at `/login` and you cannot get in, rerun `run_superset.ps1` to reset the local admin credentials, then log in with `admin` / `admin123`.
- If Superset shows a black screen with only a loading spinner, use the repo script (it now starts Superset without Flask `--reload`, which is more stable on Windows), then do a hard refresh (`Ctrl+F5`) or open an Incognito window to bypass stale frontend cache/extensions.
- If the spinner persists, use the default script URL on port `8089` to bypass stale browser state from old `8088` sessions.
- If local mode still fails, use Docker Compose (`docker-compose.superset.yml`) and open `http://127.0.0.1:8090`.