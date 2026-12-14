from functools import lru_cache
from threading import Lock

from sklearn.metrics.pairwise import cosine_similarity

if __package__:
    from .config import DEFAULT_CONFIG
    from .match_classifier import classify_similarity
else:  # Direct script execution
    from config import DEFAULT_CONFIG
    from match_classifier import classify_similarity


class ModelLoadError(RuntimeError):
    pass


@lru_cache(maxsize=2)
def _load_model(name):
    try:
        from sentence_transformers import SentenceTransformer
        return SentenceTransformer(name)
    except Exception as exc:
        raise ModelLoadError(
            "Cannot load embedding model. Check dependencies, model name, "
            "local cache and network access."
        ) from exc


_load_lock = Lock()


class SemanticMatcher:
    def __init__(self, model_name=None, *, config=DEFAULT_CONFIG, model=None):
        self.config = config
        self.model_name = config.model_name if model_name is None else model_name
        self._model = model

    @property
    def model(self):
        if self._model is None:
            with _load_lock:
                self._model = _load_model(self.model_name)
        return self._model

    def calculate_similarity(self, job_requirements, resume_evidence):

        if not job_requirements or not resume_evidence:
            return []

        # Support both structured evidence records and plain strings
        evidence_records = []

        for item in resume_evidence:

            if isinstance(item, dict):

                evidence_records.append(item)

            else:

                evidence_records.append({
                    "evidence": item,
                    "section": None,
                    "source_title": None,
                    "source_type": None
                })


        # Extract evidence text for embedding
        evidence_texts = [
            item["evidence"]
            for item in evidence_records
        ]


        # Generate embeddings
        job_embeddings = self.model.encode(job_requirements)

        resume_embeddings = self.model.encode(evidence_texts)


        # Calculate cosine similarity
        similarity_matrix = cosine_similarity(
            job_embeddings,
            resume_embeddings
        )


        results = []

        for i, requirement in enumerate(job_requirements):

            scores = similarity_matrix[i]


            # Retrieve top K evidence records above threshold
            top_indices = [
                index
                for index in scores.argsort()[::-1]
                if scores[index] >= self.config.min_similarity
            ][:self.config.top_k]


            matches = []

            for index in top_indices:

                score = float(scores[index])

                evidence_record = evidence_records[index]


                matches.append({

                    "evidence": evidence_record["evidence"],

                    "section": evidence_record.get("section"),

                    "source_title": evidence_record.get("source_title"),

                    "source_type": evidence_record.get("source_type"),

                    "similarity_score": round(score, 4),

                    "classification": classify_similarity(score, self.config)

                })


            results.append({

                "requirement": requirement,

                "matches": matches

            })


        return results
