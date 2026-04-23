from kafka import KafkaProducer
from json import dumps
import pandas as pd
import time
from pathlib import Path
import os

# Define Kafka topic and server configuration
KAFKA_TOPIC_NAME = os.getenv('KAFKA_TOPIC_NAME', 'sales')
KAFKA_BOOTSTRAP_SERVERS = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')

def generate_data(delay_seconds=1.0, max_messages=None):
    # Create a Kafka producer
    kafka_producer = KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda x: dumps(x).encode('utf-8')
    )
    
    # Path to the CSV file containing processed sales data
    base_dir = Path(__file__).resolve().parent
    file_path = base_dir / 'Prepared_Data' / 'Processed_Data.csv'

    # Read the sales data from the CSV file into a DataFrame
    sales_df = pd.read_csv(file_path)

    # Convert the DataFrame to a list of dictionaries (one dictionary per sale)
    sales_list = sales_df.to_dict(orient='records')

    for index, sale in enumerate(sales_list):
        if max_messages is not None and index >= max_messages:
            break

        # Prepare the message to be sent
        message = sale
        print(f"Message to be sent: {message}")

        # Send the message to the Kafka topic
        kafka_producer.send(KAFKA_TOPIC_NAME, message)

        time.sleep(delay_seconds)

    kafka_producer.flush()
    kafka_producer.close()

if __name__ == '__main__':
    generate_data()
