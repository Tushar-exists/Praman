import io
import tarfile
import urllib.request

import uvicorn

from praman.server import app_from_env

INDEX = "https://tushar-exists.github.io/Praman/index.tar.gz"

with urllib.request.urlopen(INDEX) as response:
    tarfile.open(fileobj=io.BytesIO(response.read())).extractall("data", filter="data")

uvicorn.run(app_from_env(), host="0.0.0.0", port=7860)
