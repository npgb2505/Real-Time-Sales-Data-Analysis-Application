import logging
import os
import traceback
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql.types import *
from pyspark.sql.functions import *

def setup_logger():
    """
    Set up the logger for the application.

    This function configures the logging format and level.

    Returns:
        None
    """

    logging.basicConfig(
        format='%(asctime)s - %(levelname)s - %(message)s',
        level=logging.INFO
    )

def init_spark_session():
    """
    Initialize a Spark session.

    This function sets up a Spark session with specific configurations.

    Returns:
        SparkSession: The configured Spark session.
    """

    logger = logging.getLogger(__name__)
    logger.info("Setting up Spark session...")

    base_dir = Path(__file__).resolve().parent
    postgresql_jar_path = str((base_dir / "lib" / "postgresql-42.6.0.jar").resolve())

    spark = SparkSession.builder \
        .appName("KafkaStructuredStreaming") \
        .config("spark.jars.packages", os.getenv("SPARK_KAFKA_PACKAGE", "org.apache.spark:spark-sql-kafka-0-10_2.13:4.1.1")) \
        .config("spark.jars", postgresql_jar_path) \
        .config("spark.driver.extraClassPath", postgresql_jar_path) \
        .config("spark.executor.extraClassPath", postgresql_jar_path) \
        .config("spark.python.worker.faulthandler.enabled", "true") \
        .config("spark.sql.execution.pyspark.udf.faulthandler.enabled", "true") \
        .config("spark.sql.streaming.checkpointFileManagerClass", "org.apache.spark.sql.execution.streaming.checkpointing.FileSystemBasedCheckpointFileManager") \
        .getOrCreate()

    spark.sparkContext.setLogLevel('ERROR')
    return spark

def read_kafka_data(spark, kafka_topic, kafka_bootstrap_servers):
    """
    Read data from Kafka.

    Args:
        spark (SparkSession): The Spark session.
        kafka_topic (str): The Kafka topic to subscribe to.
        kafka_bootstrap_servers (str): The Kafka bootstrap servers.

    Returns:
        DataFrame: The DataFrame containing Kafka data.
    """

    logger = logging.getLogger(__name__)
    logger.info("Setting up Kafka source for Structured Streaming...")
    
    sales_df = spark.readStream \
        .format("kafka") \
        .option("kafka.bootstrap.servers", kafka_bootstrap_servers) \
        .option("subscribe", kafka_topic) \
        .option("startingOffsets", "latest") \
        .load()

    sales_df1 = sales_df.selectExpr('CAST(value AS STRING)')
    return sales_df1

def process_data(spark, kafka_topic, kafka_bootstrap_servers, stock_filepath, postgres_jdbc_url, postgres_config):
    """
    Process and analyze data from Kafka and external files, and write results to various sinks.

    Args:
        spark (SparkSession): The Spark session.
        kafka_topic (str): The Kafka topic to subscribe to.
        kafka_bootstrap_servers (str): The Kafka bootstrap servers.
        stock_filepath (str): The file path for the external stock data.
        hdfs_output_path (str): The HDFS path for storing sales data.
        postgres_jdbc_url (str): The JDBC URL for PostgreSQL.
        postgres_config (dict): Configuration parameters for PostgreSQL.

    Returns:
        None
    """

    logger = logging.getLogger(__name__)
    base_dir = Path(__file__).resolve().parent
    checkpoint_base = base_dir / "checkpoints"
    checkpoint_base.mkdir(exist_ok=True)

    # Read Kafka data
    sales_df = read_kafka_data(spark, kafka_topic, kafka_bootstrap_servers)

    # Parse JSON data
    sales_schema = StructType() \
        .add('Sale_ID', IntegerType()) \
        .add('Product', StringType()) \
        .add('Quantity_Sold', IntegerType()) \
        .add('Each_Price', FloatType()) \
        .add('Sale_Date', TimestampType()) \
        .add('Sales', FloatType())
    
    sales_df = sales_df.select(from_json(col('value'), sales_schema).alias('sales_data'))
    sales_df = sales_df.select('sales_data.*')

    # Process sales data
    sales_df = sales_df \
        .withColumn("Date", to_date(col("Sale_Date"), "yyyy-MM-dd")) \
        .withColumn("Day", dayofmonth(col("Date"))) \
        .withColumn("Month", month(col("Date"))) \
        .withColumn("Year", year(col("Date"))) \
        .drop("Sale_Date")

    def write_batch(batch_df, epoch_id):
        try:
            if batch_df.limit(1).count() == 0:
                return

            # Keep console visibility for each processed micro-batch.
            batch_df.show(truncate=False)

            if postgres_jdbc_url and postgres_config.get('user') and postgres_config.get('password'):
                batch_df.write.jdbc(url=postgres_jdbc_url, table='sales', mode='append', properties=postgres_config)

                # Read stock lookup inside callback to avoid cross-process DataFrame capture issues.
                stocks_static_df = batch_df.sparkSession.read.csv(stock_filepath, header=True, inferSchema=True)

                stocks_batch_df = stocks_static_df \
                    .withColumnRenamed("Quantity_Sold", "Quantity_Sold_Stocks") \
                    .join(batch_df
                          .drop("Sale_ID")
                          .drop("Each_Price")
                          .drop("Sales"), on="Product", how="inner") \
                    .withColumnRenamed("Quantity_Sold", "Quantity_Sold_Sales")

                stocks_batch_df = stocks_batch_df \
                    .groupBy("Product", "Stock_Quantity") \
                    .agg({'Quantity_Sold_Sales': 'sum'}) \
                    .select('Product', 'Stock_Quantity', col('sum(Quantity_Sold_Sales)').alias('Total_Quantity_Sold'))

                stocks_batch_df.write.jdbc(url=postgres_jdbc_url, table='stocks', mode='overwrite', properties=postgres_config)
        except Exception as ex:
            logging.getLogger(__name__).error("Error in foreachBatch epoch %s: %s", epoch_id, ex)
            traceback.print_exc()
            raise

    if not (postgres_jdbc_url and postgres_config.get('user') and postgres_config.get('password')):
        logger.warning("PostgreSQL sink is disabled. Set POSTGRES_URL, POSTGRES_USER, and POSTGRES_PASSWORD to enable it.")

    query = sales_df.writeStream \
        .trigger(processingTime='5 seconds') \
        .outputMode('append') \
        .option('failOnDataLoss', 'false') \
        .option('checkpointLocation', str(checkpoint_base / 'main')) \
        .foreachBatch(write_batch) \
        .start()

    query.awaitTermination()

def main():
    """
    Main function to orchestrate the execution of the Spark Structured Streaming application.

    This function sets up the logger, initializes the Spark session, defines configuration parameters,
    and calls the `process_data` function to execute the ETL process.

    Returns:
        None
    """
    
    setup_logger()
    spark = init_spark_session()

    base_dir = Path(__file__).resolve().parent
    KAFKA_TOPIC_NAME = os.getenv('KAFKA_TOPIC_NAME', 'sales')
    KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
    postgres_config = {
        'user': os.getenv('POSTGRES_USER', ''),
        'password': os.getenv('POSTGRES_PASSWORD', ''),
        'driver': 'org.postgresql.Driver',
    }
    postgres_jdbc_url = os.getenv('POSTGRES_URL', '')
    stock_filepath = (base_dir / 'Prepared_Data' / 'Stock_Quantity.csv').as_uri()

    process_data(spark, KAFKA_TOPIC_NAME, KAFKA_BOOTSTRAP_SERVERS, stock_filepath, postgres_jdbc_url, postgres_config)

if __name__ == '__main__':
    main()