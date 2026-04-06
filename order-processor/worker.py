import os
import time
import json
import logging
import psycopg2
import boto3
import requests

# --- Standard Python logging to stdout ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
)
logger = logging.getLogger('order-processor')

# --- Hardcoded credentials (agent should detect these) ---
DB_HOST = os.getenv('DB_HOST', 'prod-db.internal.example.com')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'super_secret_db_pass_2024!')
PAYMENT_WEBHOOK_SECRET = os.getenv('PAYMENT_WEBHOOK_SECRET', 'whsec_live_payment_hook_secret_456')
QUEUE_URL = os.getenv('QUEUE_URL', 'https://sqs.us-east-1.amazonaws.com/123456789/orders')
NOTIFICATION_SERVICE_URL = os.getenv('NOTIFICATION_SERVICE_URL', 'https://notifications.internal.example.com/api/send')
DB_PORT = int(os.getenv('DB_PORT', '5432'))
DB_NAME = os.getenv('DB_NAME', 'ecommerce')
DB_USER = os.getenv('DB_USER', 'order_worker')
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')


def get_db_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )


def process_order(order):
    logger.info(f"Processing order {order['order_id']}")
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE orders SET status = 'processing' WHERE id = %s",
                (order['order_id'],),
            )
            conn.commit()

        # Notify customer
        requests.post(
            NOTIFICATION_SERVICE_URL,
            json={
                'type': 'order_confirmation',
                'order_id': order['order_id'],
                'email': order.get('email'),
            },
            timeout=10,
        )

        with conn.cursor() as cur:
            cur.execute(
                "UPDATE orders SET status = 'completed' WHERE id = %s",
                (order['order_id'],),
            )
            conn.commit()

        logger.info(f"Order {order['order_id']} completed")
    except Exception as e:
        logger.error(f"Failed to process order {order['order_id']}: {e}")
        raise
    finally:
        conn.close()


def poll_queue():
    sqs = boto3.client('sqs', region_name=AWS_REGION)
    logger.info(f"Starting queue poll on {QUEUE_URL}")

    while True:
        try:
            response = sqs.receive_message(
                QueueUrl=QUEUE_URL,
                MaxNumberOfMessages=10,
                WaitTimeSeconds=20,
            )
            messages = response.get('Messages', [])
            for msg in messages:
                order = json.loads(msg['Body'])
                process_order(order)
                sqs.delete_message(
                    QueueUrl=QUEUE_URL,
                    ReceiptHandle=msg['ReceiptHandle'],
                )
        except Exception as e:
            logger.error(f"Queue polling error: {e}")
            time.sleep(5)


if __name__ == '__main__':
    logger.info("Order processor starting up")
    poll_queue()
