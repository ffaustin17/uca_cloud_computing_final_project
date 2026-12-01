# Outbox publisher

Entry point: `timesheet-publisher`. Reads committed PostgreSQL outbox rows, publishes persistent task messages to RabbitMQ with routing checks and confirms, and marks publication afterward.

- [Architecture/navigation](ARCHITECTURE.md)
- [Message, configuration and metrics API](API.md)

Run after migrations with DATABASE_URL and AMQP_URL. No user HTTP API or JWT handling. Prometheus endpoint runs on TCP 9001. SIGTERM completes the current bounded operation and stops polling; uncommitted rows remain pending.
