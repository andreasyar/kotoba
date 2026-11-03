.PHONY: up down build logs dist env

env:
	@test -f .env || (cp .env.example .env && echo "Created .env — check HOST_UID/HOST_GID")
	@grep -q '^HOST_UID=' .env && sed -i "s/^HOST_UID=.*/HOST_UID=$$(id -u)/" .env || true
	@grep -q '^HOST_GID=' .env && sed -i "s/^HOST_GID=.*/HOST_GID=$$(id -g)/" .env || true

up: env
	docker compose up --build -d
	@echo "Kotoba: http://localhost:$${WEB_PORT:-8080}/"

down:
	docker compose down

reset-db:
	docker compose down -v
	docker compose up --build -d

logs:
	docker compose logs -f

dist:
	./scripts/build-dist.sh
