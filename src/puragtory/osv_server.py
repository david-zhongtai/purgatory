"""gRPC server implementing the OSV vulnerability database service.

Serves a small in-memory dataset so that the full request/response cycle can
be exercised locally without hitting the real api.osv.dev.
"""

import logging
from concurrent import futures

import grpc
from google.protobuf.timestamp import Timestamp

import vulnerability_pb2
from osv.v1 import osv_service_v1_pb2, osv_service_v1_pb2_grpc

logger = logging.getLogger(__name__)

DEFAULT_PORT = 50052

# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

def _make_timestamp(seconds: int) -> Timestamp:
    ts = Timestamp()
    ts.seconds = seconds
    return ts


def _sample_vulns() -> dict[str, vulnerability_pb2.Vulnerability]:
    """Build a small lookup of vulnerability ID -> Vulnerability."""
    v1 = vulnerability_pb2.Vulnerability(
        schema_version="1.6.0",
        id="GHSA-vp9c-fpxx-744v",
        summary="Example vulnerability in requests",
        details="A hypothetical SSRF in requests <2.31.0.",
        aliases=["CVE-2023-99999"],
    )
    v1.published.CopyFrom(_make_timestamp(1_700_000_000))
    v1.modified.CopyFrom(_make_timestamp(1_700_100_000))
    v1.affected.append(vulnerability_pb2.Affected(
        package=vulnerability_pb2.Package(name="requests", ecosystem="PyPI"),
        versions=["2.30.0", "2.29.0"],
    ))
    v1.affected[0].ranges.append(vulnerability_pb2.Range(
        type=vulnerability_pb2.Range.ECOSYSTEM,
        events=[
            vulnerability_pb2.Event(introduced="0"),
            vulnerability_pb2.Event(fixed="2.31.0"),
        ],
    ))

    v2 = vulnerability_pb2.Vulnerability(
        schema_version="1.6.0",
        id="OSV-2020-111",
        summary="Buffer overflow in test_proj",
        details="Heap-based buffer overflow found by OSS-Fuzz.",
    )
    v2.published.CopyFrom(_make_timestamp(1_600_000_000))
    v2.modified.CopyFrom(_make_timestamp(1_600_100_000))

    return {v.id: v for v in [v1, v2]}


VULNS = _sample_vulns()


# ---------------------------------------------------------------------------
# Service implementation
# ---------------------------------------------------------------------------

class OSVServicer(osv_service_v1_pb2_grpc.OSVServicer):
    """In-memory OSV service backed by sample data."""

    def GetVulnById(self, request, context):
        vuln = VULNS.get(request.id)
        if vuln is None:
            context.abort(grpc.StatusCode.NOT_FOUND, f"vulnerability {request.id!r} not found")
        return vuln

    def QueryAffected(self, request, context):
        query = request.query
        matches = []
        for vuln in VULNS.values():
            for affected in vuln.affected:
                pkg = affected.package
                if query.HasField("version") and query.version in affected.versions:
                    matches.append(vuln)
                    break
                if query.HasField("package") and pkg.name == query.package.name:
                    if not query.HasField("version") or query.version in affected.versions:
                        matches.append(vuln)
                        break
        return osv_service_v1_pb2.VulnerabilityList(vulns=matches)

    def QueryAffectedBatch(self, request, context):
        results = []
        for q in request.query.queries:
            single = osv_service_v1_pb2.QueryAffectedParameters(query=q)
            result = self.QueryAffected(single, context)
            results.append(result)
        return osv_service_v1_pb2.BatchVulnerabilityList(results=results)

    def DetermineVersion(self, request, context):
        context.abort(grpc.StatusCode.UNIMPLEMENTED, "DetermineVersion not implemented")

    def ImportFindings(self, request, context):
        context.abort(grpc.StatusCode.UNIMPLEMENTED, "ImportFindings not implemented")


def serve(port: int = DEFAULT_PORT) -> tuple[grpc.Server, int]:
    """Create, start, and return an OSV gRPC server with its bound port."""
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
    osv_service_v1_pb2_grpc.add_OSVServicer_to_server(OSVServicer(), server)
    bound_port = server.add_insecure_port(f"[::]:{port}")
    server.start()
    logger.info("OSV server listening on port %d", bound_port)
    return server, bound_port


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    server, _ = serve()
    server.wait_for_termination()


if __name__ == "__main__":
    main()
