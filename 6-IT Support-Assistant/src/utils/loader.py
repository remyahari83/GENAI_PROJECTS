
# utils/loader.py

import os

from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    Docx2txtLoader
)

from langchain_text_splitters import RecursiveCharacterTextSplitter


def load_and_chunk_docs(folder_path, chunk_size=500, chunk_overlap=100):

    docs = []

    for file in os.listdir(folder_path):

        path = os.path.join(folder_path, file)

        if not os.path.isfile(path):
            continue

        if file.endswith(".txt"):
            loader = TextLoader(path, encoding="utf-8")

        elif file.endswith(".pdf"):
            loader = PyPDFLoader(path)

        elif file.endswith(".docx"):
            loader = Docx2txtLoader(path)

        else:
            continue

        docs.extend(loader.load())

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    chunks = splitter.split_documents(docs)

    print(f"Loaded {len(docs)} docs -> {len(chunks)} chunks")

    return chunks