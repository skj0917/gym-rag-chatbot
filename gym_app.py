import os
import json
from contextlib import asynccontextmanager

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from google import genai

from gym_config import (
    DOC_PATH, ENV_PATH, MIN_SIMILARITY, REJECTION_MESSAGE,
    STATIC_DIR, TOP_K
)
from gym_embedding_service import load_or_create_doc_index
from gym_llm_service import generate_answer
from gym_retrieval_service import filter_results_by_similarity, retrieve_docs_by_embedding

class QuestionRequest(BaseModel):
    question: str = Field(min_length=1)

def create_gemini_client():
    load_dotenv(ENV_PATH)
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key is None: raise RuntimeError(".env 파일에서 GEMINI_API_KEY가 없습니다.")
    client = genai.Client(api_key=api_key)
    return client

def build_reference_context(retrieval_results):
    reference_parts = []
    seen_ids = set()

    for result in retrieval_results:
        doc = result.get("document") or result.get("doc") or {}
        doc_id = doc.get("id") or f"doc-{len(reference_parts) + 1}"

        # 중복 문서가 들어오면 건너뛰기
        if doc_id in seen_ids:
            continue
        seen_ids.add(doc_id)

        # 1. 제목 꺼내기 (없을 때 대비)
        title = (
            doc.get("title")
            or doc.get("기구명")
            or doc.get("주제")
            or "(제목 없음)"
        )

        # 2. 출처 / URL 꺼내기
        source = doc.get("source") or "(출처 없음)"
        url = doc.get("url") or "(URL 없음)"

        # 3. 본문(타겟 부위 ~ 주의사항)을 한 줄씩 모으기
        detail_lines = []
        for field in ["타겟 부위", "조절 방법", "운동 순서", "주의사항"]:
            value = doc.get(field)
            if isinstance(value, list):
                value = " / ".join(str(v) for v in value)
            if value:
                detail_lines.append(f"{field}: {value}")
        content = " | ".join(detail_lines)

        # 4. LLM에 넘길 참고 문서 블록 조립
        rank = len(reference_parts) + 1
        reference_part = (
            f"[참고 문서 {rank}]\n"
            f"문서 ID: {doc_id}\n"
            f"제목: {title}\n"
            f"출처: {source}\n"
            f"URL: {url}\n"
            f"내용: {content}"
        )
        reference_parts.append(reference_part)

    return "\n\n".join(reference_parts)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=== RAG 웹 챗봇 초기화 ===")
    gemini_client = create_gemini_client()
    with open(DOC_PATH, "r", encoding="utf-8") as f:
        documents = json.load(f)
    print("불러온 지식 문서 수: ", len(documents))
    doc_index = load_or_create_doc_index(gemini_client, documents)

    app.state.gemini_client = gemini_client
    app.state.doc_index = doc_index
    print("사용할 문서 인덱스 수: ", len(doc_index))

    print("=== RAG 웹 챗봇 초기화 완료 ===")
    yield
    print("=== RAG 웹 챗봇 서버 종료 ===")

app = FastAPI(title="RAG Web Chatbot", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "gym_index.html")

@app.post("/ask")
def ask(request: QuestionRequest):
    print("\n[서버] POST /ask 요청을 받았습니다.")
    question = request.question.strip()
    if question == "":
        raise HTTPException(status_code=400, detail="질문을 입력하세요")
    gemini_client = app.state.gemini_client
    doc_index = app.state.doc_index
    print("\n==========================")
    print("사용자 질문 : ", question)

    retrieval_results = retrieve_docs_by_embedding(
        gemini_client, doc_index, question, top_k=TOP_K
    )
    filtered_results = filter_results_by_similarity(retrieval_results, MIN_SIMILARITY)

    if len(filtered_results) == 0:
        print("관련 근거를 찾지 못해 생성 모델을 호출하지 않습니다.")
        return {"answer": REJECTION_MESSAGE}

    reference_context = build_reference_context(filtered_results)
    print("\n=== 생성 모델에 전달할 참고 문서 === ")
    print(reference_context)

    try:
        answer = generate_answer(gemini_client, question, reference_context)
    except RuntimeError as error:
        print("\n답변 생성 오류: ", error)
        raise HTTPException(status_code=503, detail=str(error)) from error

    print("\n=== 생성된 답변 ===")
    print(answer)

    return {"answer": answer}


def main():
    uvicorn.run(app, host="127.0.0.1", port=8010)


if __name__ == "__main__":
    main()