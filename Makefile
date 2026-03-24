.PHONY: up seed test lint format

up:
	docker compose up --build

seed:
	docker exec -it test-backend-1-danya-ermilov-app-1 python -m scripts.seed

test:
	docker exec -it test-backend-1-danya-ermilov-app-1 pytest --cov=app --cov-report=term-missing

format:
	docker exec -it test-backend-1-danya-ermilov-app-1 \
		black app tests && \
		isort --profile black app tests