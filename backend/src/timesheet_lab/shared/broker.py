"""Explicit AMQP topology and connection policy, shared by publisher and consumers."""

import pika

from .config import settings


def connect():
    parameters = pika.URLParameters(settings.amqp_url)
    parameters.heartbeat = 30
    parameters.blocked_connection_timeout = 5
    parameters.socket_timeout = 5
    parameters.connection_attempts = 1
    return pika.BlockingConnection(parameters)


def topology(channel):
    """Declare a durable classic queue and dead-letter queue on the single-node baseline.

Classic queues deliberately do not claim replication. Quorum queues require a
separate topology/experiment. Rejecting poison messages moves them to the DLQ;
classic-queue dead-letter transfer itself is not a cross-node durability guarantee.
    """
    channel.exchange_declare(exchange="exports.dead", exchange_type="direct", durable=True)
    channel.queue_declare(queue=f"{settings.queue}.dead", durable=True)
    channel.queue_bind(queue=f"{settings.queue}.dead", exchange="exports.dead", routing_key="dead")
    channel.queue_declare(queue=settings.queue, durable=True,
                          arguments={"x-dead-letter-exchange": "exports.dead",
                                     "x-dead-letter-routing-key": "dead"})
