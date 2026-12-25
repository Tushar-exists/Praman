import argparse
from pathlib import Path

INDEX = Path("data/index")


def main() -> None:
    parser = argparse.ArgumentParser(prog="praman")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("index", help="download the passages and build the index")
    serve = commands.add_parser("serve", help="run the website and API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.command == "index":
        from .data import download, load_passages
        from .index import Index
        from .models import Embedder

        Index.build(load_passages(download(Path("data/raw"))), Embedder()).save(INDEX)
        print(f"saved to {INDEX}")
    else:
        import uvicorn

        uvicorn.run("praman.server:app_from_env", factory=True, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
