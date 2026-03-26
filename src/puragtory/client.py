"""gRPC Greeter client."""

import logging
import sys

import grpc

from puragtory.v1 import greeter_pb2, greeter_pb2_grpc

logger = logging.getLogger(__name__)

DEFAULT_TARGET = "localhost:50051"


def greet(name: str, target: str = DEFAULT_TARGET) -> str:
    """Send a greet request and return the response message."""
    with grpc.insecure_channel(target) as channel:
        stub = greeter_pb2_grpc.GreeterServiceStub(channel)
        response = stub.Greet(greeter_pb2.GreetRequest(name=name))
        return response.message


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    name = sys.argv[1] if len(sys.argv) > 1 else "world"
    message = greet(name)
    print(message)


if __name__ == "__main__":
    main()
