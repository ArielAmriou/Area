#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "pinecone==9.1.0",
# ]
# ///

import os
import time
from pinecone import Pinecone, SchemaBuilder

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

schema = (
    SchemaBuilder()
      .add_string_field("chunk_text", full_text_search={"language": "en"}, embed={})
      .build()
)
if not pc.indexes.exists(name="quickstart"):
    pc.indexes.create(name="quickstart", schema=schema)

while not pc.indexes.describe(name="quickstart").status.ready:
    time.sleep(2)

index = pc.index(name="quickstart")

index.documents.upsert(
    namespace="__default__",
    documents=[
        {"_id": "1", "chunk_text": "my name is juliette and my email is juliette@gmail.com"},
        {"_id": "2", "chunk_text": "let me present myself : jamy and you can contact me at jamy@yahoo.com"},
        {"_id": "3", "chunk_text": "I've had very few bowel movements this week."},
    ],
)

time.sleep(10)

meaning = index.documents.search(
    namespace="__default__",
    top_k=3,
    score_by=[{"type": "embed", "fields": ["chunk_text"], "query": "who has provided contact information ?"}],
    include_fields=["chunk_text"],
)

for m in meaning.matches:
    print(m.id, f"{m.score:.3f}", m.chunk_text)

#
#api_key = os.environ.get("PINECONE_API_KEY")
#if not api_key:
#    raise ValueError("PINECONE_API_KEY environment variable not set")
#
#pc = Pinecone(api_key=api_key, source_tag="claude_code_plugin:index_quickstart")
#
#index = pc.Index("spike-pinecone")
#
#vectors = [
#        {
#            "id": 0,
#            "username": "juliettesisto",
#            "password": "bestpassword",
#            "email": "thisismyemail@gmail.com"
#            },
#        {
#            "id": 1,
#            "username": "juliettesisto",
#            "password": "bestpassword",
#            "email": "thisismyemail@gmail.com"
#
#            }
#        ]
