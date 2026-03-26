"""Generate Python protobuf and gRPC stubs from .proto files.

Uses ``buf export`` to resolve all proto dependencies (e.g. googleapis) into a
temporary directory, then runs ``grpc_tools.protoc`` to produce Python stubs.

Generated files land in ``src/`` so that proto package paths map directly to
Python import paths (e.g. ``from osv.v1 import osv_service_v1_pb2``).

Usage:
    poetry run python scripts/generate.py
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTO_DIR = ROOT / "proto"
OUT_DIR = ROOT / "src"

# Directories under src/ created by codegen — cleaned on each run.
GEN_DIRS = [
    OUT_DIR / "puragtory" / "v1",
    OUT_DIR / "osv",
]

# Flat generated files at src/ root (from protos without a directory-matching package).
GEN_ROOT_GLOBS = [
    "vulnerability_pb2*.py",
    "importfinding_pb2*.py",
]

# Proto files we own (relative paths from proto root). Only these get compiled;
# dependency protos (googleapis, etc.) are included for resolution only.
OUR_PROTOS = [
    "puragtory/v1/greeter.proto",
    "vulnerability.proto",
    "importfinding.proto",
    "osv/v1/osv_service_v1.proto",
]


def main() -> int:
    # Clean previously generated output
    for d in GEN_DIRS:
        if d.exists():
            shutil.rmtree(d)
    for pattern in GEN_ROOT_GLOBS:
        for f in OUT_DIR.glob(pattern):
            f.unlink()

    # buf export flattens all protos (ours + deps) into one directory.
    # This gives grpc_tools.protoc a single -I path that resolves everything.
    with tempfile.TemporaryDirectory(prefix="buf-export-") as export_dir:
        ret = subprocess.run(["buf", "export", "-o", export_dir], cwd=ROOT)
        if ret.returncode != 0:
            print("buf export failed")
            return ret.returncode

        export = Path(export_dir)

        # Verify our proto files exist in the export
        missing = [p for p in OUR_PROTOS if not (export / p).exists()]
        if missing:
            print("Missing protos in export:", missing)
            return 1

        import grpc_tools

        from grpc_tools import protoc

        # grpc_tools bundles well-known protos (google/protobuf/*) under _proto/.
        # buf export resolves BSR deps (google/api/*) but not well-known types,
        # so we include both paths.
        wkt_dir = Path(grpc_tools.__file__).parent / "_proto"

        args = [
            "grpc_tools.protoc",
            f"-I{export_dir}",
            f"-I{wkt_dir}",
            f"--python_out={OUT_DIR}",
            f"--grpc_python_out={OUT_DIR}",
            *[str(export / p) for p in OUR_PROTOS],
        ]

        ret_code = protoc.main(args)
        if ret_code != 0:
            print("protoc failed with exit code", ret_code)
            return ret_code

    # Create __init__.py files so generated packages are importable
    for gen_dir in GEN_DIRS:
        if gen_dir.exists():
            for dirpath in sorted(gen_dir.rglob("*")):
                if dirpath.is_dir():
                    (dirpath / "__init__.py").touch(exist_ok=True)
            (gen_dir / "__init__.py").touch(exist_ok=True)

    generated = [d.relative_to(ROOT) for d in GEN_DIRS if d.exists()]
    print(f"Generated stubs in: {', '.join(str(g) for g in generated)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
