"""Local OpenAI-compatible embedding endpoint for the private retrieval worker."""
import os
import secrets
import threading

from fastapi import FastAPI, Header, HTTPException
from fastembed import TextEmbedding
from pydantic import BaseModel, Field

MODEL = 'BAAI/bge-small-en-v1.5'
key = os.environ['WEBOS_EMBED_KEY']
if len(key) < 32:
    raise RuntimeError('Set a strong embedding key')
encoder = TextEmbedding(MODEL, threads=2)
lock = threading.BoundedSemaphore(2)
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class Batch(BaseModel):
    model: str
    input: str | list[str] = Field(max_length=4096)


@app.post('/v1/embeddings')
def embeddings(batch: Batch, authorization: str = Header()):
    if not secrets.compare_digest(authorization, 'Bearer ' + key):
        raise HTTPException(403)
    texts = [batch.input] if isinstance(batch.input, str) else batch.input
    if batch.model != MODEL or not 1 <= len(texts) <= 64 or any(len(s) > 4096 for s in texts):
        raise HTTPException(422)
    if not lock.acquire(blocking=False):
        raise HTTPException(429)
    try:
        tokens = [len(t.ids) for t in encoder.model.tokenizer.encode_batch(texts)]
        if max(tokens) >= 512:
            raise HTTPException(413)
        data = [dict(index=i, object='embedding', embedding=v.tolist())
                for i, v in enumerate(encoder.embed(texts, batch_size=16))]
        return dict(object='list', model=MODEL, data=data,
                    usage=dict(prompt_tokens=sum(tokens), total_tokens=sum(tokens)))
    finally:
        lock.release()
