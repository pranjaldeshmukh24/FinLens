
from sentence_transformers import SentenceTransformer
import numpy as np

# Load the embedding model
model = SentenceTransformer(
    "BAAI/bge-small-en-v1.5",
    device="cpu"
)

# Sample documents (fictional data for testing)
documents = [
    "The company's revenue increased by 15%.",
    "The company reported growth in its annual sales.",
    "The company's employee count increased.",
    "The weather in Bengaluru is pleasant."
]

# User question
query = "How did the company's revenue change?"

# Generate document embeddings
document_vectors = model.encode(
    documents,
    normalize_embeddings=True
)

# Generate query embedding
query_vector = model.encode(
    "Represent this sentence for searching relevant passages: "
    + query,
    normalize_embeddings=True
)

# Display model information
print("Embedding model loaded successfully!")
print("Embedding dimensions:", len(query_vector))
print("Maximum sequence length:", model.max_seq_length)

# Display a sample vector
print("\nFirst 10 values of the query vector:")
print(query_vector[:10])

# Calculate cosine similarity
scores = np.dot(document_vectors, query_vector)

# Sort documents by similarity
ranked_indices = np.argsort(scores)[::-1]

print("\nUser question:", query)
print("\nRanked documents:")

for rank, index in enumerate(ranked_indices, start=1):
    print(f"\nRank: {rank}")
    print(f"Document: {documents[index]}")
    print(f"Similarity: {scores[index]:.4f}")
