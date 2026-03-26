.PHONY: setup generate lint test serve serve-osv client clean

# Install all tooling and dependencies
setup:
	mise install
	mise exec -- poetry install --with dev

# Generate Python stubs from .proto files
generate:
	mise exec -- poetry run python scripts/generate.py

# Lint protos (buf) and Python (ruff)
lint:
	mise exec -- buf lint
	mise exec -- poetry run ruff check src/ tests/

# Format Python code
fmt:
	mise exec -- poetry run ruff format src/ tests/
	mise exec -- poetry run ruff check --fix src/ tests/

# Run tests
test: generate
	mise exec -- poetry run pytest -v

# Start the gRPC server (port 50051)
serve: generate
	mise exec -- poetry run python -m puragtory.server

# Send a greeting (usage: make client NAME=Alice)
NAME ?= world
client:
	mise exec -- poetry run python -m puragtory.client $(NAME)

# Start the OSV vulnerability server (port 50052)
serve-osv: generate
	mise exec -- poetry run python -m puragtory.osv_server

# Remove generated code and caches
clean:
	rm -rf src/puragtory/v1/ src/osv/ .pytest_cache/ dist/
	rm -f src/vulnerability_pb2*.py src/importfinding_pb2*.py
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
