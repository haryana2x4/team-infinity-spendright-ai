FROM python:3.12-slim
WORKDIR /app
COPY api-requirements.txt .
RUN pip install --no-cache-dir -r api-requirements.txt
COPY api api
COPY src/llm src/llm
COPY public public
ENV KAELIX_PUBLIC=1
COPY dist/index.html dist/index.html
USER 10001
CMD ["sh","-c","exec python -m uvicorn api.server:app --host 0.0.0.0 --port ${PORT:-8765} --proxy-headers"]
