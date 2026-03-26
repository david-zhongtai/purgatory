# puragtory

A Python gRPC project scaffolded with **mise**, **Poetry**, and **buf**.

Includes two services:
- **GreeterService** — hello-world gRPC service (our own proto)
- **OSV** — [Open Source Vulnerability](https://osv.dev) database service (third-party protos with `google/api` dependencies managed by buf)

| Tool   | Purpose                                                  |
|--------|----------------------------------------------------------|
| mise   | Pins and installs Python, Poetry, and buf                |
| Poetry | Manages Python dependencies and virtualenv               |
| buf    | Manages proto dependencies (googleapis), lints, and checks breaking changes |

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
buf.lock                            # buf dependency lock file
pyproject.toml                      # Poetry config, deps, ruff, pytest
Makefile                            # All commands in one place

proto/
  puragtory/v1/greeter.proto        # Our service + messages
  vulnerability.proto               # OSV vulnerability schema (third-party)
  importfinding.proto               # OSV import findings (third-party)
  osv/v1/osv_service_v1.proto       # OSV gRPC service (third-party)

scripts/
  generate.py                       # buf export + grpc_tools.protoc codegen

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

1. **`buf export`** flattens all protos (ours + BSR dependencies like googleapis)
   into a temporary directory.
2. **`grpc_tools.protoc`** compiles our proto files using the exported directory
   as the include path, producing `_pb2.py` and `_pb2_grpc.py` stubs in `src/`.
3. Well-known types (`google/protobuf/*`) are resolved from `grpc_tools/_proto/`,
   while `google/api/*` comes from the buf-managed googleapis dependency.

This hybrid approach is necessary because `grpcio-tools` bundles the gRPC Python
plugin inside a shared library rather than exposing a standalone binary that buf
could invoke directly.

## How buf manages dependencies

`buf.yaml` declares a dependency on `buf.build/googleapis/googleapis`:

```yaml
deps:
  - buf.build/googleapis/googleapis
```

Running `buf dep update` downloads and locks the dependency. The corresponding
Python runtime stubs come from the `googleapis-common-protos` pip package
(added via Poetry).

## Adding new protos

1. Create your `.proto` file under `proto/`.
2. If it imports from a BSR module (e.g. `buf.build/envoyproxy/protoc-gen-validate`),
   add the dep to `buf.yaml` and run `buf dep update`.
3. Add the proto's relative path to `OUR_PROTOS` in `scripts/generate.py`.
4. If codegen creates a new package directory under `src/`, add it to `GEN_DIRS`
   in `generate.py`, the `clean` target in `Makefile`, and `exclude` in
   `pyproject.toml` (ruff).
5. Run `make generate && make lint && make test`.

## Updating dependencies

```bash
# Add a Python package
mise exec -- poetry add <package>

# Update buf dependencies
mise exec -- buf dep update

# Bump a tool version — edit .mise.toml then:
mise install
```
