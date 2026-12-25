FROM python:3.12-slim
WORKDIR /app
RUN useradd --create-home praman && mkdir data && chown praman data
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY pyproject.toml README.md ./
COPY praman ./praman
RUN pip install --no-cache-dir .
USER praman
EXPOSE 8000
CMD ["sh", "-c", "[ -d data/index ] || python -m praman index; python -m praman serve --host 0.0.0.0"]
