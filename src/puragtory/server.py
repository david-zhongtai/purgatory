"""gRPC Greeter server."""

import logging
from concurrent import futures

import grpc

from puragtory.v1 import greeter_pb2, greeter_pb2_grpc

logger = logging.getLogger(__name__)

DEFAULT_PORT = 50051


class GreeterServicer(greeter_pb2_grpc.GreeterServiceServicer):
    """Implementation of the Greeter service."""

    def Greet(self, request, context):
        name = request.name or "world"
        logger.info("Greet called with name=%s", name)
        return greeter_pb2.GreetResponse(message=f"Hello, {name}!")


def serve(port: int = DEFAULT_PORT) -> tuple[grpc.Server, int]:
    """Create, start, and return a gRPC server with its bound port.

    Pass port=0 to let the OS pick a free port (useful in tests).
    """
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
    greeter_pb2_grpc.add_GreeterServiceServicer_to_server(GreeterServicer(), server)
    bound_port = server.add_insecure_port(f"[::]:{port}")
    server.start()
    logger.info("Server listening on port %d", bound_port)
    return server, bound_port


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    server, _ = serve()
    server.wait_for_termination()


if __name__ == "__main__":
    main()
