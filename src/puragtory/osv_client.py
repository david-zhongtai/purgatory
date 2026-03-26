"""gRPC client for the OSV vulnerability database service."""

import logging
import sys

import grpc

import vulnerability_pb2
from osv.v1 import osv_service_v1_pb2, osv_service_v1_pb2_grpc

logger = logging.getLogger(__name__)

DEFAULT_TARGET = "localhost:50052"


def get_vuln_by_id(vuln_id: str, target: str = DEFAULT_TARGET) -> vulnerability_pb2.Vulnerability:
    """Fetch a single vulnerability by its ID."""
    with grpc.insecure_channel(target) as channel:
        stub = osv_service_v1_pb2_grpc.OSVStub(channel)
        params = osv_service_v1_pb2.GetVulnByIdParameters(id=vuln_id)
        return stub.GetVulnById(params)


def query_affected(
    package_name: str,
    ecosystem: str,
    version: str | None = None,
    target: str = DEFAULT_TARGET,
) -> osv_service_v1_pb2.VulnerabilityList:
    """Query vulnerabilities affecting a given package/version."""
    with grpc.insecure_channel(target) as channel:
        stub = osv_service_v1_pb2_grpc.OSVStub(channel)
        query = osv_service_v1_pb2.Query(
            package=vulnerability_pb2.Package(name=package_name, ecosystem=ecosystem),
        )
        if version:
            query.version = version
        params = osv_service_v1_pb2.QueryAffectedParameters(query=query)
        return stub.QueryAffected(params)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python -m puragtory.osv_client get <VULN_ID>")
        print("  python -m puragtory.osv_client query <package> <ecosystem> [version]")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "get":
        vuln_id = sys.argv[2] if len(sys.argv) > 2 else "GHSA-vp9c-fpxx-744v"
        vuln = get_vuln_by_id(vuln_id)
        print(f"ID:      {vuln.id}")
        print(f"Summary: {vuln.summary}")
        print(f"Aliases: {', '.join(vuln.aliases)}")
        for a in vuln.affected:
            print(f"  Package: {a.package.name} ({a.package.ecosystem})")
            print(f"  Versions: {', '.join(a.versions)}")

    elif cmd == "query":
        pkg = sys.argv[2] if len(sys.argv) > 2 else "requests"
        eco = sys.argv[3] if len(sys.argv) > 3 else "PyPI"
        ver = sys.argv[4] if len(sys.argv) > 4 else None
        result = query_affected(pkg, eco, ver)
        print(f"Found {len(result.vulns)} vulnerabilities for {pkg}@{ver or 'any'}:")
        for v in result.vulns:
            print(f"  {v.id}: {v.summary}")

    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
