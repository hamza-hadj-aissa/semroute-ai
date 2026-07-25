from sentence_transformers import SentenceTransformer

# Load the model once at the module level to avoid reloading it for every request
model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')


def get_embedding(text: str) -> list[float]:
    # Normalize the embedding to have unit length, which is often useful for similarity comparisons
    embedding = model.encode(text, normalize_embeddings=True)
    return embedding.tolist()
