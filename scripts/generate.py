"""Generate Python protobuf and gRPC stubs from .proto files.

Uses grpc_tools.protoc (bundled with grpcio-tools) so there's no need for a
separate protoc or protoc-gen-grpc_python binary on PATH.

Generated files land in src/ so that the proto package path (e.g. puragtory.v1)
maps directly to the Python package path.

Usage:
    poetry run python scripts/generate.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTO_DIR = ROOT / "proto"
OUT_DIR = ROOT / "src"
# Directories inside src/ that are created by codegen (cleaned on each run)
GEN_MARKER = ROOT / "src" / "puragtory" / "v1"


def main() -> int:
    # Clean previously generated output
    if GEN_MARKER.exists():
        import shutil

        shutil.rmtree(GEN_MARKER)

    # Collect all .proto files
    proto_files = sorted(str(p) for p in PROTO_DIR.rglob("*.proto"))
    if not proto_files:
        print("No .proto files found under", PROTO_DIR)
        return 1

    from grpc_tools import protoc

    args = [
        "grpc_tools.protoc",
        f"-I{PROTO_DIR}",
        f"--python_out={OUT_DIR}",
        f"--grpc_python_out={OUT_DIR}",
        *proto_files,
    ]

    ret = protoc.main(args)
    if ret != 0:
        print("protoc failed with exit code", ret)
        return ret

    # Ensure __init__.py exists in generated directories
    for dirpath in sorted(OUT_DIR.rglob("*")):
        if dirpath.is_dir() and any(dirpath.glob("*_pb2*.py")):
            (dirpath / "__init__.py").touch(exist_ok=True)

    print(f"Generated stubs in {GEN_MARKER.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
