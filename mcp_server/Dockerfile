FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py oauth_resource.py ./
ENV MCP_BIND_HOST=0.0.0.0
USER 10001:10001
CMD ["python", "-u", "server.py"]
