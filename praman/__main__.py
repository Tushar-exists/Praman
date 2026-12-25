import argparse
from pathlib import Path

INDEX = Path("data/index")
SITE = Path("site")


def main() -> None:
    parser = argparse.ArgumentParser(prog="praman")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("index", help="download the passages and build the index")
    commands.add_parser("site", help="draw the map and answer the example questions")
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
    elif args.command == "site":
        import json

        from .examples import answer_all
        from .index import Index
        from .map import draw
        from .models import Embedder, Reader, Reranker
        from .pipeline import Praman
        from .server import describe

        index = Index.load(INDEX)
        draw(index, SITE)
        replies = answer_all(Praman(index, Embedder(), Reranker(), Reader()), describe)
        (SITE / "examples.json").write_text(json.dumps(replies, ensure_ascii=False), "utf-8")
        for reply in replies:
            print(reply["question"], "->", reply["answer"], reply["confidence"])
    else:
        import uvicorn

        uvicorn.run("praman.server:app_from_env", factory=True, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
