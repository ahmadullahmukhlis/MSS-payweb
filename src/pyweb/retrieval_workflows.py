"""Bounded retrieval workflows for existing vector indexes."""
import math

class Retrieval:
    def __init__(self, index, embed):
        self.index, self.embed = index, embed

    def search(self, query, *, limit=5, minimum=-1.0):
        if not isinstance(query, str) or not query.strip() or len(query)>8000:
            raise ValueError("Invalid query")
        if type(limit) is not int or not 1 <= limit <= 100 or not math.isfinite(minimum) or not -1 <= minimum <= 1:
            raise ValueError("Invalid retrieval bounds")
        return [hit for hit in self.index.search(self.embed(query), limit=limit) if hit["score"] >= minimum]

    def hybrid(self, queries, *, limit=5, per_query=20, rank_constant=60):
        if isinstance(queries, str) or not 1 <= len(queries) <= 10:
            raise ValueError("Expected 1–10 queries")
        if type(limit) is not int or not 1 <= limit <= 100 or type(rank_constant) is not int or rank_constant < 1:
            raise ValueError("Invalid fusion bounds")
        hits, scores = {}, {}
        for query in dict.fromkeys(queries):
            for rank, hit in enumerate(self.search(query, limit=per_query), 1):
                key = hit["id"]
                hits.setdefault(key, hit)
                scores[key] = scores.get(key, 0) + 1 / (rank_constant + rank)
        return [{**hits[key], "fusion_score": scores[key]} for key in sorted(scores, key=lambda k: (-scores[k], k))[:limit]]

    def context(self, hits, *, max_chars=6000):
        if type(max_chars) is not int or not 1 <= max_chars <= 50000:
            raise ValueError("Invalid context budget")
        parts, citations, used = [], [], 0
        for hit in hits:
            if len(citations) >= 100:
                break
            prefix = f"[{len(citations)+1}] "
            available = max_chars - used - len(prefix) - (2 if parts else 0)
            if available <= 0:
                break
            excerpt = hit["text"][:available]
            if not excerpt:
                continue
            part = prefix + excerpt
            used += len(part) + (2 if parts else 0)
            parts.append(part)
            citations.append(hit["id"])
        return {"context": "\n\n".join(parts), "citations": citations}
