# Lab Queue

## Requirements
- Docker Desktop with Docker Compose
- Python 3.12
- pytest for development tests

## Configuration

From this directory:

    cp .env.example .env

Set APP_PORT in .env if needed.

## Run the application

    docker compose config
    docker compose up --build -d
    docker compose ps

Health check:

    curl -i http://localhost:8000/health

## API endpoints

- GET /health
- POST /join with JSON body: {"name": "Ali"}
- POST /next

## Run tests

From the part2 directory:

    python -m pip install -r requirements-dev.txt
    pytest

## Persistent storage

Queue data is stored in the named Docker volume queue-data,
mounted at /data inside the application container.

Removing and recreating the application container without
removing the named volume preserves the queue data.
