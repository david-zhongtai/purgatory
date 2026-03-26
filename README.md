# puragtory

A Python gRPC service scaffolded with **mise**, **Poetry**, and **buf**.

| Tool   | Purpose                                      |
|--------|----------------------------------------------|
| mise   | Pins and installs Python, Poetry, and buf    |
| Poetry | Manages Python dependencies and virtualenv   |
| buf    | Lints and checks breaking changes in protos  |

## Prerequisites

Install [mise](https://mise.jdx.dev/getting-started.html) (everything else is managed by mise):

```bash
curl https://mise.run | sh
```

## Quick start

```bash
# 1. Install tools (Python 3.12, Poetry, buf) and Python deps
make setup

# 2. Generate protobuf/gRPC Python stubs from .proto files
make generate

# 3. Run tests
make test

# 4. Start the server (port 50051)
make serve

# 5. In another terminal, send a request
make client NAME=Alice
# => Hello, Alice!
```

## Project layout

```
.mise.toml              # Pinned tool versions (python, poetry, buf)
buf.yaml                # buf module config — lint & breaking-change rules
pyproject.toml          # Poetry project — deps, dev tools, pytest config
Makefile                # All commands: setup, generate, lint, test, serve, client
proto/
  puragtory/v1/
    greeter.proto       # Service and message definitions
scripts/
  generate.py           # Codegen script (uses grpc_tools.protoc)
src/
  puragtory/
    __init__.py
    server.py           # gRPC server
    client.py           # gRPC client
    v1/                 # Generated (gitignored) — do not edit
      greeter_pb2.py
      greeter_pb2_grpc.py
tests/
  test_greeter.py       # Integration tests
```

## Common tasks

| Command          | What it does                              |
|------------------|-------------------------------------------|
| `make setup`     | Install all tools and Python dependencies |
| `make generate`  | Regenerate Python stubs from protos       |
| `make lint`      | Lint protos (buf) and Python (ruff)       |
| `make fmt`       | Auto-format Python code (ruff)            |
| `make test`      | Generate stubs then run pytest            |
| `make serve`     | Start gRPC server on :50051               |
| `make client`    | Send a greeting (`NAME=Alice`)            |
| `make clean`     | Remove generated code and caches          |

## Adding a new proto

1. Create your `.proto` file under `proto/` following the `package/version/` convention.
2. Run `make generate` to produce Python stubs.
3. Import from `puragtory.<package>.<version>` in your Python code.
4. Run `make lint` to check proto style.

## How codegen works

`grpcio-tools` bundles protoc and the gRPC Python plugin inside a shared library
(no standalone binary on PATH). The `scripts/generate.py` script calls
`grpc_tools.protoc` directly, outputting stubs into `src/` so the proto package
paths (`puragtory.v1`) map 1:1 to Python import paths.

buf handles proto **linting** and **breaking-change detection** — it does not
drive codegen here because grpcio-tools doesn't expose a standalone plugin binary.

## Updating dependencies

```bash
# Add a Python package
mise exec -- poetry add <package>

# Update lock file
mise exec -- poetry update

# Bump a tool version — edit .mise.toml then:
mise install
```
