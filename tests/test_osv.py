"""Tests for the OSV gRPC service.

Exercises the full request/response cycle: server startup, stub calls,
proto serialization, and response validation — using the in-memory sample data
shipped with the server.
"""

import grpc
import pytest

import vulnerability_pb2
from osv.v1 import osv_service_v1_pb2, osv_service_v1_pb2_grpc
from puragtory.osv_server import serve


@pytest.fixture()
def osv_channel():
    """Start the OSV server on a random port and yield a connected channel."""
    server, port = serve(port=0)
    channel = grpc.insecure_channel(f"localhost:{port}")
    yield channel
    channel.close()
    server.stop(grace=0)


# ---- GetVulnById -----------------------------------------------------------

def test_get_vuln_by_id(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    vuln = stub.GetVulnById(osv_service_v1_pb2.GetVulnByIdParameters(id="GHSA-vp9c-fpxx-744v"))
    assert vuln.id == "GHSA-vp9c-fpxx-744v"
    assert vuln.schema_version == "1.6.0"
    assert "CVE-2023-99999" in vuln.aliases
    assert vuln.summary == "Example vulnerability in requests"


def test_get_vuln_by_id_not_found(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    with pytest.raises(grpc.RpcError) as exc_info:
        stub.GetVulnById(osv_service_v1_pb2.GetVulnByIdParameters(id="DOES-NOT-EXIST"))
    assert exc_info.value.code() == grpc.StatusCode.NOT_FOUND


def test_get_vuln_has_affected_package(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    vuln = stub.GetVulnById(osv_service_v1_pb2.GetVulnByIdParameters(id="GHSA-vp9c-fpxx-744v"))
    assert len(vuln.affected) == 1
    pkg = vuln.affected[0].package
    assert pkg.name == "requests"
    assert pkg.ecosystem == "PyPI"


def test_get_vuln_has_range(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    vuln = stub.GetVulnById(osv_service_v1_pb2.GetVulnByIdParameters(id="GHSA-vp9c-fpxx-744v"))
    ranges = vuln.affected[0].ranges
    assert len(ranges) == 1
    assert ranges[0].type == vulnerability_pb2.Range.ECOSYSTEM
    events = ranges[0].events
    assert any(e.introduced == "0" for e in events)
    assert any(e.fixed == "2.31.0" for e in events)


def test_get_vuln_has_timestamps(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    vuln = stub.GetVulnById(osv_service_v1_pb2.GetVulnByIdParameters(id="GHSA-vp9c-fpxx-744v"))
    assert vuln.published.seconds > 0
    assert vuln.modified.seconds > vuln.published.seconds


# ---- QueryAffected ---------------------------------------------------------

def test_query_affected_by_package(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    query = osv_service_v1_pb2.Query(
        package=vulnerability_pb2.Package(name="requests", ecosystem="PyPI"),
    )
    result = stub.QueryAffected(osv_service_v1_pb2.QueryAffectedParameters(query=query))
    assert len(result.vulns) >= 1
    assert any(v.id == "GHSA-vp9c-fpxx-744v" for v in result.vulns)


def test_query_affected_by_version(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    query = osv_service_v1_pb2.Query(
        package=vulnerability_pb2.Package(name="requests", ecosystem="PyPI"),
        version="2.30.0",
    )
    result = stub.QueryAffected(osv_service_v1_pb2.QueryAffectedParameters(query=query))
    assert len(result.vulns) == 1
    assert result.vulns[0].id == "GHSA-vp9c-fpxx-744v"


def test_query_affected_no_match(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    query = osv_service_v1_pb2.Query(
        package=vulnerability_pb2.Package(name="nonexistent-pkg", ecosystem="PyPI"),
    )
    result = stub.QueryAffected(osv_service_v1_pb2.QueryAffectedParameters(query=query))
    assert len(result.vulns) == 0


# ---- QueryAffectedBatch ----------------------------------------------------

def test_query_affected_batch(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    batch = osv_service_v1_pb2.BatchQuery(queries=[
        osv_service_v1_pb2.Query(
            package=vulnerability_pb2.Package(name="requests", ecosystem="PyPI"),
        ),
        osv_service_v1_pb2.Query(
            package=vulnerability_pb2.Package(name="nonexistent", ecosystem="npm"),
        ),
    ])
    result = stub.QueryAffectedBatch(
        osv_service_v1_pb2.QueryAffectedBatchParameters(query=batch),
    )
    assert len(result.results) == 2
    assert len(result.results[0].vulns) >= 1  # requests match
    assert len(result.results[1].vulns) == 0  # no match


# ---- Unimplemented RPCs ----------------------------------------------------

def test_determine_version_unimplemented(osv_channel):
    stub = osv_service_v1_pb2_grpc.OSVStub(osv_channel)
    with pytest.raises(grpc.RpcError) as exc_info:
        stub.DetermineVersion(osv_service_v1_pb2.DetermineVersionParameters())
    assert exc_info.value.code() == grpc.StatusCode.UNIMPLEMENTED
