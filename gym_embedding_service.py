import json
import math

from google import genai
from google.genai import types

from gym_config import EMBEDDING_DIMENSION, EMBEDDING_MODEL_NAME, EMD_PATH


def prepare_question_for_embedding(question: str) -> str:
    return f"task: question answering | query: {question}"


def prepare_document_for_embedding(document: dict) -> str:
    doc_id = document.get("id", "")
    title = (
        document.get("title")
        or document.get("기구명")
        or document.get("주제")
        or ""
    )
    target = document.get("타겟 부위", "")
    setup = document.get("조절 방법", "")
    order = document.get("운동 순서", "")
    precautions = document.get("주의사항", "")
    source = document.get("source", "")
    url = document.get("url", "")

    if isinstance(order, list):
        order = " / ".join(str(step) for step in order)

    return (
        f"문서 ID: {doc_id} | "
        f"제목: {title} | "
        f"타겟 부위: {target} | "
        f"조절 방법: {setup} | "
        f"운동 순서: {order} | "
        f"주의사항: {precautions} | "
        f"출처: {source} | "
        f"URL: {url}"
    )


def create_embedding(client, text: str) -> list[float]:
    result = client.models.embed_content(
        model=EMBEDDING_MODEL_NAME,
        contents=text,
        config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION),
    )
    embedding = result.embeddings[0].values
    return embedding


def create_document_index(client, docs: list[dict]) -> list[dict]:
    doc_index = []
    print("\n=== 문서 임베딩 생성 ===")
    for index, doc in enumerate(docs, start=1):
        doc_id = doc.get("id", f"doc-{index}")
        title = doc.get("title") or doc.get("기구명") or doc.get("주제") or "(제목 없음)"
        doc_text = prepare_document_for_embedding(doc)
        print(f"{index}/{len(docs)} {doc_id} / {title}")
        doc_embedding = create_embedding(client, doc_text)
        doc_index.append({"document": doc, "embedding": doc_embedding})
    print("\n=== 문서 임베딩 생성 완료 ===")
    return doc_index


def save_document_index(doc_index: list[dict]) -> None:
    index_data = {
        "embedding_model": EMBEDDING_MODEL_NAME,
        "embedding_dimension": EMBEDDING_DIMENSION,
        "item": doc_index,
    }

    with open(EMD_PATH, "w", encoding="utf-8") as f:
        json.dump(index_data, f, ensure_ascii=False)

    print("임베딩 인덱스를 저장했습니다. ", EMD_PATH)


def load_saved_index() -> dict:
    with open(EMD_PATH, "r", encoding="utf-8") as f:
        index_data = json.load(f)
    return index_data


def load_or_create_doc_index(client, docs: list[dict]) -> list[dict]:
    if EMD_PATH.exists():
        print("저장된 임베딩 인덱스를 발견했습니다.")
        index_data = load_saved_index()
        saved_model = index_data.get("embedding_model")
        saved_dim = index_data.get("embedding_dimension")
        if saved_model != EMBEDDING_MODEL_NAME or saved_dim != EMBEDDING_DIMENSION:
            print(
                f"임베딩 설정 변경 감지 (기존: {saved_model}/{saved_dim} -> 현재: {EMBEDDING_MODEL_NAME}/{EMBEDDING_DIMENSION}). 인덱스를 다시 생성합니다."
            )
        else:
            return index_data.get("item", [])

    doc_index = create_document_index(client, docs)
    save_document_index(doc_index)
    return doc_index