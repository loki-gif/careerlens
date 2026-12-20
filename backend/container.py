"""One worker, one trusted local encoder. Uvicorn refuses startup on failed inference."""
from time import perf_counter

from backend.app.main import app
from src import taxonomy
from src.knowledge_base import load
from src.learning import catalog


def warmup():
    start = perf_counter()
    try:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer("/opt/minilm", device="cpu", local_files_only=True,
                                    trust_remote_code=False)
        vector = model.encode(["CareerLens readiness"], show_progress_bar=False)
        if vector.shape != (1, 384) or not (0.9 < float(vector[0] @ vector[0]) < 1.1):
            raise ValueError("Invalid embedding")
        taxonomy.load()
        load()
        catalog()
    except Exception:
        raise RuntimeError("Local readiness failed. Check packaged model and data assets.") from None
    print(f"Local model and assets ready in {perf_counter()-start:.3f} seconds")
    return model


app.state.model = warmup()


@app.get("/ready", include_in_schema=False)
async def ready():
    return {"status": "ready", "dimensions": 384}
