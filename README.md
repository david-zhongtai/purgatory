# puragtory

A Python gRPC project scaffolded with **mise**, **Poetry**, and **buf**.

Includes two services:
- **GreeterService** — hello-world gRPC service (our own proto)
- **OSV** — [Open Source Vulnerability](https://osv.dev) database service (third-party protos with `google/api` dependencies managed by buf)

| Tool   | Purpose                                                  |
|--------|----------------------------------------------------------|
| mise   | Pins and installs Python, Poetry, and buf                |
| Poetry | Manages Python dependencies and virtualenv               |
| buf    | Proto deps, codegen, linting, and breaking-change checks |

## Prerequisites

Install [mise](https://mise.jdx.dev/getting-started.html) — everything else is managed by mise:

```bash
curl https://mise.run | sh
```

## Quick start

```bash
# 1. Install tools (Python 3.12, Poetry, buf) and Python deps
make setup

# 2. Generate protobuf/gRPC Python stubs
make generate

# 3. Run all tests (12 tests)
make test

# 4. Start a server and talk to it
make serve          # Greeter on :50051 (in one terminal)
make client NAME=Alice  # => Hello, Alice!

make serve-osv      # OSV on :50052 (in one terminal)
mise exec -- poetry run python -m puragtory.osv_client get GHSA-vp9c-fpxx-744v
mise exec -- poetry run python -m puragtory.osv_client query requests PyPI 2.30.0
```

## Project layout

```
.mise.toml                          # Pinned tool versions
buf.yaml                            # buf module config + googleapis dep
buf.gen.yaml                        # buf codegen config (remote plugins)
buf.lock                            # buf dependency lock file
pyproject.toml                      # Poetry config, deps, ruff, pytest
Makefile                            # All commands in one place

proto/
  puragtory/v1/greeter.proto        # Our service + messages
  vulnerability.proto               # OSV vulnerability schema (third-party)
  importfinding.proto               # OSV import findings (third-party)
  osv/v1/osv_service_v1.proto       # OSV gRPC service (third-party)

src/
  puragtory/
    __init__.py
    server.py                       # Greeter gRPC server
    client.py                       # Greeter gRPC client
    osv_server.py                   # OSV gRPC server (in-memory sample data)
    osv_client.py                   # OSV gRPC client
    v1/                             # Generated (gitignored)
  osv/v1/                           # Generated (gitignored)
  vulnerability_pb2.py              # Generated (gitignored)
  importfinding_pb2.py              # Generated (gitignored)

tests/
  test_greeter.py                   # Greeter integration tests
  test_osv.py                       # OSV integration tests
```

## Common tasks

| Command              | What it does                                    |
|----------------------|-------------------------------------------------|
| `make setup`         | Install all tools and Python dependencies       |
| `make generate`      | Regenerate Python stubs from protos              |
| `make lint`          | Lint protos (buf) and Python (ruff)              |
| `make fmt`           | Auto-format Python code (ruff)                   |
| `make test`          | Generate stubs then run pytest                   |
| `make serve`         | Start Greeter gRPC server on :50051              |
| `make serve-osv`     | Start OSV gRPC server on :50052                  |
| `make client`        | Send a greeting (`NAME=Alice`)                   |
| `make clean`         | Remove generated code and caches                 |

## How codegen works

`buf generate` does everything. The config in `buf.gen.yaml` uses
[BSR remote plugins](https://buf.build/docs/generate/overview) — no local
protoc or grpcio-tools needed:

```yaml
plugins:
  - remote: buf.build/protocolbuffers/python:v29.3   # _pb2.py stubs
    out: src
  - remote: buf.build/grpc/python:v1.70.0            # _pb2_grpc.py stubs
    out: src
```

Plugin versions are pinned to match the `protobuf` and `grpcio` pip packages.
When bumping either, update the corresponding plugin version in `buf.gen.yaml`.

## How buf manages proto dependencies

`buf.yaml` declares a dependency on `buf.build/googleapis/googleapis` for
`google/api/annotations.proto`. The corresponding Python runtime stubs come
from the `googleapis-common-protos` pip package.

```yaml
deps:
  - buf.build/googleapis/googleapis
```

Run `buf dep update` after adding or changing deps.

## Adding new protos

1. Create your `.proto` file under `proto/`.
2. If it imports from a BSR module, add the dep to `buf.yaml` and run
   `buf dep update`.
3. If codegen creates a new package directory under `src/`, add it to:
   - `clean` target in `Makefile`
   - `__init__.py` touch in the `generate` target
   - `exclude` list in `pyproject.toml` (ruff)
4. Run `make generate && make lint && make test`.

## Updating dependencies

```bash
# Add a Python package
mise exec -- poetry add <package>

# Update buf dependencies
mise exec -- buf dep update

# Bump a tool version — edit .mise.toml then:
mise install
```
