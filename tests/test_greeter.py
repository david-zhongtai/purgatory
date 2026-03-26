"""Tests for the Greeter gRPC service."""

import grpc
import pytest

from puragtory.v1 import greeter_pb2, greeter_pb2_grpc
from puragtory.server import serve


@pytest.fixture()
def greeter_channel():
    """Start a server on a random port and yield a connected channel."""
    server, port = serve(port=0)
    channel = grpc.insecure_channel(f"localhost:{port}")
    yield channel
    channel.close()
    server.stop(grace=0)


def test_greet_returns_hello(greeter_channel):
    stub = greeter_pb2_grpc.GreeterServiceStub(greeter_channel)
    response = stub.Greet(greeter_pb2.GreetRequest(name="Test"))
    assert response.message == "Hello, Test!"


def test_greet_default_name(greeter_channel):
    stub = greeter_pb2_grpc.GreeterServiceStub(greeter_channel)
    response = stub.Greet(greeter_pb2.GreetRequest(name=""))
    assert response.message == "Hello, world!"
