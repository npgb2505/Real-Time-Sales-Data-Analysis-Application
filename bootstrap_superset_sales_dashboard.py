from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from superset.app import create_app


logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def build_postgres_uri() -> str:
    return os.getenv(
        "SUPERSET_POSTGRES_URI",
        "postgresql+psycopg2://postgres:123456@localhost:5432/sales",
    )


def bootstrap_sales_dashboard() -> None:
    app = create_app()

    with app.app_context():
        from sqlalchemy.sql import column

        from superset import db
        from superset.connectors.sqla.models import SqlaTable, SqlMetric
        from superset.examples.helpers import get_slice_json, merge_slice, update_slice_ids
        from superset.models.core import Database
        from superset.models.dashboard import Dashboard
        from superset.models.slice import Slice
        from superset.utils.core import DatasourceType

        database_name = "Sales PostgreSQL"
        dashboard_slug = "real-time-sales-overview"
        dashboard_title = "Real-Time Sales Overview"
        postgres_uri = build_postgres_uri()

        logger.info("Using PostgreSQL URI: %s", postgres_uri.replace(":123456@", ":***@"))

        database = db.session.query(Database).filter_by(database_name=database_name).one_or_none()
        if database is None:
            database = Database(database_name=database_name)
            db.session.add(database)

        database.set_sqlalchemy_uri(postgres_uri)
        database.expose_in_sqllab = True
        database.allow_run_async = False

        def ensure_metric(table: SqlaTable, column_name: str) -> str:
            metric_name = f"sum__{column_name}"
            if not any(metric.metric_name == metric_name for metric in table.metrics):
                compiled_column = str(column(column_name).compile(db.engine))
                table.metrics.append(
                    SqlMetric(metric_name=metric_name, expression=f"SUM({compiled_column})")
                )
            return metric_name

        def ensure_dataset(table_name: str, main_dttm_col: str | None = None) -> SqlaTable:
            dataset = SqlaTable.get_datasource_by_name(
                datasource_name=table_name,
                catalog=None,
                schema=None,
                database_name=database_name,
            )
            if dataset is None:
                dataset = SqlaTable(table_name=table_name)
                db.session.add(dataset)

            dataset.database = database
            dataset.filter_select_enabled = True
            dataset.main_dttm_col = main_dttm_col
            return dataset

        sales_table = ensure_dataset("sales", "Date")
        ensure_metric(sales_table, "Sales")
        ensure_metric(sales_table, "Quantity_Sold")
        sales_table.fetch_metadata()

        stocks_table = ensure_dataset("stocks")
        ensure_metric(stocks_table, "Stock_Quantity")
        ensure_metric(stocks_table, "Total_Quantity_Sold")
        stocks_table.fetch_metadata()

        sales_defaults = {
            "granularity_sqla": "Date",
            "groupby": [],
            "row_limit": 100,
            "time_range": "No filter",
            "viz_type": "table",
        }
        sales_query_context = {
            "result_format": "json",
            "result_type": "full",
            "datasource": {"id": sales_table.id, "type": "table"},
            "queries": [{"columns": [], "metrics": ["sum__Sales"]}],
        }

        sales_by_product_context = {
            "result_format": "json",
            "result_type": "full",
            "datasource": {"id": sales_table.id, "type": "table"},
            "queries": [{"columns": ["Product"], "metrics": ["sum__Sales"]}],
        }

        stocks_context = {
            "result_format": "json",
            "result_type": "full",
            "datasource": {"id": stocks_table.id, "type": "table"},
            "queries": [
                {
                    "columns": ["Product"],
                    "metrics": ["sum__Stock_Quantity", "sum__Total_Quantity_Sold"],
                }
            ],
        }

        slices = [
            Slice(
                datasource_id=sales_table.id,
                datasource_type=DatasourceType.TABLE,
                slice_name="Total Revenue",
                viz_type="big_number_total",
                params=get_slice_json(
                    sales_defaults,
                    viz_type="big_number_total",
                    granularity_sqla="Date",
                    metric="sum__Sales",
                    time_range="No filter",
                ),
                query_context=get_slice_json(
                    sales_query_context,
                    queries=[{"columns": [], "metrics": ["sum__Sales"]}],
                ),
                owners=[],
            ),
            Slice(
                datasource_id=sales_table.id,
                datasource_type=DatasourceType.TABLE,
                slice_name="Revenue by Product",
                viz_type="table",
                params=get_slice_json(
                    sales_defaults,
                    viz_type="table",
                    groupby=["Product"],
                    metrics=["sum__Sales"],
                    row_limit=10,
                    time_range="No filter",
                ),
                query_context=get_slice_json(
                    sales_by_product_context,
                    queries=[{"columns": ["Product"], "metrics": ["sum__Sales"]}],
                ),
                owners=[],
            ),
            Slice(
                datasource_id=sales_table.id,
                datasource_type=DatasourceType.TABLE,
                slice_name="Sales Trend",
                viz_type="echarts_timeseries_line",
                params=get_slice_json(
                    sales_defaults,
                    viz_type="echarts_timeseries_line",
                    granularity_sqla="Date",
                    metrics=["sum__Sales"],
                    time_range="No filter",
                    show_legend=False,
                    rich_tooltip=True,
                ),
                query_context=get_slice_json(
                    sales_query_context,
                    queries=[{"columns": ["Date"], "metrics": ["sum__Sales"]}],
                ),
                owners=[],
            ),
            Slice(
                datasource_id=stocks_table.id,
                datasource_type=DatasourceType.TABLE,
                slice_name="Inventory Snapshot",
                viz_type="table",
                params=get_slice_json(
                    {
                        "groupby": [],
                        "row_limit": 20,
                        "time_range": "No filter",
                        "viz_type": "table",
                    },
                    viz_type="table",
                    groupby=["Product"],
                    metrics=["sum__Stock_Quantity", "sum__Total_Quantity_Sold"],
                    row_limit=20,
                    time_range="No filter",
                ),
                query_context=get_slice_json(
                    stocks_context,
                    queries=[
                        {
                            "columns": ["Product"],
                            "metrics": ["sum__Stock_Quantity", "sum__Total_Quantity_Sold"],
                        }
                    ],
                ),
                owners=[],
            ),
        ]

        for slc in slices:
            merge_slice(slc)

        db.session.flush()

        dashboard = db.session.query(Dashboard).filter_by(slug=dashboard_slug).one_or_none()
        if dashboard is None:
            dashboard = Dashboard()
            db.session.add(dashboard)

        pos = {
            "CHART-REVENUE-TOTAL": {
                "children": [],
                "id": "CHART-REVENUE-TOTAL",
                "meta": {"chartId": 0, "height": 50, "sliceName": "Total Revenue", "width": 4},
                "parents": ["ROOT_ID", "GRID_ID", "ROW-1"],
                "type": "CHART",
            },
            "CHART-REVENUE-BY-PRODUCT": {
                "children": [],
                "id": "CHART-REVENUE-BY-PRODUCT",
                "meta": {
                    "chartId": 0,
                    "height": 50,
                    "sliceName": "Revenue by Product",
                    "width": 8,
                },
                "parents": ["ROOT_ID", "GRID_ID", "ROW-1"],
                "type": "CHART",
            },
            "CHART-SALES-TREND": {
                "children": [],
                "id": "CHART-SALES-TREND",
                "meta": {"chartId": 0, "height": 50, "sliceName": "Sales Trend", "width": 8},
                "parents": ["ROOT_ID", "GRID_ID", "ROW-2"],
                "type": "CHART",
            },
            "CHART-INVENTORY": {
                "children": [],
                "id": "CHART-INVENTORY",
                "meta": {"chartId": 0, "height": 50, "sliceName": "Inventory Snapshot", "width": 4},
                "parents": ["ROOT_ID", "GRID_ID", "ROW-2"],
                "type": "CHART",
            },
            "DASHBOARD_VERSION_KEY": "v2",
            "GRID_ID": {
                "children": ["ROW-1", "ROW-2"],
                "id": "GRID_ID",
                "parents": ["ROOT_ID"],
                "type": "GRID",
            },
            "HEADER_ID": {
                "id": "HEADER_ID",
                "meta": {"text": dashboard_title},
                "type": "HEADER",
            },
            "ROOT_ID": {"children": ["GRID_ID"], "id": "ROOT_ID", "type": "ROOT"},
            "ROW-1": {
                "children": ["CHART-REVENUE-TOTAL", "CHART-REVENUE-BY-PRODUCT"],
                "id": "ROW-1",
                "meta": {"background": "BACKGROUND_TRANSPARENT"},
                "parents": ["ROOT_ID", "GRID_ID"],
                "type": "ROW",
            },
            "ROW-2": {
                "children": ["CHART-SALES-TREND", "CHART-INVENTORY"],
                "id": "ROW-2",
                "meta": {"background": "BACKGROUND_TRANSPARENT"},
                "parents": ["ROOT_ID", "GRID_ID"],
                "type": "ROW",
            },
        }

        update_slice_ids(pos)

        dashboard.dashboard_title = dashboard_title
        dashboard.slug = dashboard_slug
        dashboard.published = True
        dashboard.position_json = json.dumps(pos, indent=4)
        dashboard.json_metadata = "{}"
        dashboard.slices = [
            db.session.query(Slice).filter_by(slice_name=slc.slice_name).one()
            for slc in slices
        ]

        db.session.commit()

        logger.info("Created or updated Superset dashboard '%s'", dashboard_title)
        logger.info("Dashboard slug: %s", dashboard_slug)
        logger.info("Superset home path: %s", Path(app.config.get("SUPERSET_HOME", "")).resolve())


if __name__ == "__main__":
    bootstrap_sales_dashboard()