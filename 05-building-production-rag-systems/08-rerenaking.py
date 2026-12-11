import warnings
warnings.filterwarnings('ignore')

import os
from dotenv import load_dotenv
from langchain_classic.retrievers.contextual_compression import (
    ContextualCompressionRetriever,
)
from langchain_classic.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from langchain_pinecone import PineconeEmbeddings, PineconeVectorStore
from pinecone import Pinecone

load_dotenv()

embedding = PineconeEmbeddings(
    model=os.getenv("PINECONE_EMBED_MODEL", "multilingual-e5-large")
)

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

store = PineconeVectorStore(
    index=pc.Index(os.getenv("PINECONE_INDEX_NAME", "production-rag")),
    embedding=embedding,
    namespace="topic-02",
)

base_retriever = store.as_retriever(search_kwargs={"k": 20})

cross_encoder = HuggingFaceCrossEncoder(model_name="BAAI/bge-reranker-v2-m3")

reranker = CrossEncoderReranker(model=cross_encoder, top_n=5)

retriever = ContextualCompressionRetriever(
    base_compressor=reranker, base_retriever=base_retriever
)

query = "what is the rainfall measurement?"
docs = retriever.invoke(query)

for rank, doc in enumerate(docs, start=1):
    print(f"\nrank: {rank}")
    print(doc.metadata)
    print(doc.page_content[:500])
