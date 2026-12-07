import warnings

warnings.filterwarnings("ignore")

# 1. Recursive Text Splitter

# from langchain_text_splitters import RecursiveCharacterTextSplitter

# text = """
# Employees receive 20 paid leave days every year.
# Unused leave can carry over up to five days.

# Engineers receive a $1500 learning budget annually.

# Employees can work remotely three days per week.
# """

# splitter = RecursiveCharacterTextSplitter(
#     chunk_size=100,
#     chunk_overlap=20,
# )

# chunks = splitter.split_text(text)

# for i,chunk in enumerate(chunks,1):
#     print(f"\nchunk {i}")
#     print(chunk)

# 2. Structure Aware Chunking

# from langchain_text_splitters import MarkdownHeaderTextSplitter

# text = """
# # Employee Handbook

# ## Leave Policy
# Employees receive 20 paid leave days.

# ## Learning Budget
# Engineers receive $1500 annually.

# ## Remote Work
# Employees can work remotely three days per week.
# """

# splitter = MarkdownHeaderTextSplitter(
#     headers_to_split_on=[
#         ("#","document_title"),
#         ("##","section")
#     ],
#     strip_headers=False,
# )

# chunks = splitter.split_text(text)

# ## What each chunk stores
# # Chunk 1

# # Metadata:
# # {
# #     "document_title": "Employee Handbook",
# #     "section": "Leave Policy"
# # }

# # ## Leave Policy
# # Employees receive 20 paid leave days.

# for i,chunk in enumerate(chunks,1):
#     print(f"\nChunk {i}")
#     print(f"Metadata: {chunk.metadata}")
#     print(f"{chunk.page_content}")

# 3. Sematic Chunking

import os
from dotenv import load_dotenv

# from langchain_ollama import OllamaEmbeddings
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_experimental.text_splitter import SemanticChunker

load_dotenv()

text = """
Employees receive 20 paid leave days every year.
Unused leave can carry over up to five days.
Leave requests must be submitted through HR.

Engineers receive a $1500 learning budget annually.
The budget can be used for books and online courses.
"""
os.environ["HF_TOKEN"] = os.getenv("HUGGINGFACE_API_KEY")
embeddings = HuggingFaceEmbeddings(
    model_name="google/embeddinggemma-2",
    show_progress=False,
)

# embeddings = OllamaEmbeddings(
#     model="nomic-embed-text-v2-moe",
# )

splitter = SemanticChunker(embeddings)

chunks = splitter.create_documents([text])

for i, chunk in enumerate(chunks, 1):
    print(f"\nChunk {i}")
    print(chunk.page_content)
