.PHONY: install test lint format run docker-build docker-run send-fake-incident

install:
	pip install -r requirements-dev.txt

test:
	pytest -v --cov=src/incident_bot --cov-report=term-missing

lint:
	ruff check src/ tests/
	mypy src/

format:
	ruff format src/ tests/

run:
	uvicorn src.incident_bot.app:app --reload --port 8080

docker-build:
	docker build -t incident-response-bot:dev .

docker-run:
	docker compose up --build

send-fake-incident:
	./scripts/send-fake-incident.sh
