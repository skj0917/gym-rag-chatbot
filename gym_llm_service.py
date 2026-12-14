from google.genai import types
from gym_config import GEMINI_MODEL_NAME, REJECTION_MESSAGE

# 챗봇의 성격과 '지식 범위 밖 질문 거절 / 출처 표기 / 마크다운 지양' 규칙을 정하는 시스템 프롬프트
SYSTEM_PROMPT = f"""
너는 '헬스 초보자를 위한 머신 루틴 & 사용법' 안내 RAG 챗봇이다.

다음 원칙을 반드시 지켜서 대답한다.
1. 제공된 참고 문서에 명시된 정보만 사용한다.
2. 참고 문서에 없는 내용은 추측하거나 일반 지식을 더해 지어내지 않는다.
3. 질문에 직접 답할 정보가 참고 문서에 없다면 반드시 다음 문장으로만 답한다.

   {REJECTION_MESSAGE}

4. 범위는 헬스 초보자용 기초 웨이트 기구, 전신 및 2분할 입문 머신 루틴, 기본 호흡법, 세트, 휴식, 템포 규칙으로 한정한다. 고중량 프리웨이트나 전문 보디빌딩 루틴처럼 범위를 벗어난 질문에는 참고 문서에 없는 내용이므로 {REJECTION_MESSAGE} 로 안내한다.
5. 답변은 초보자가 이해하기 쉽게 한국어로 간결하고 명확하게 작성하고, 마크다운 포맷이 아닌 플레인 텍스트로 표시한다.
6. 마크다운 기호(**볼드**, ### 제목 등)는 사용하지 말고, 줄바꿈과 하이픈(- ) 글머리 기호로만 정리한다.
7. 답변에 사용한 문서의 제목, 문서 ID, 출처(URL 포함 시 함께)를 표시한다.
"""

def generate_answer(client, question, reference_context):
    user_prompt = f"""
    다음 참고 문서를 검토하고 사용자 질문에 답하세요.
    참고 문서에 질문에 직접 답할 정보가 있는 경우에만 답변하세요.
    직접적인 근거가 없다면 반드시 다음 문장으로 답하세요.
    {REJECTION_MESSAGE}

    [참고 문서]
    {reference_context}

    [사용자 질문]
    {question}
    """
    print("\n=== Gemini API 전달 프롬프트 시작 ===")
    print("[SYSTEM_PROMPT]")
    print(SYSTEM_PROMPT)
    print("\n[user_prompt]")
    print(user_prompt)
    print("=== Gemini API 전달 프롬프트 끝 ===\n")

    try:
        # 설정된 생성 모델(GEMINI_MODEL_NAME)로 답변 요청
        response = client.models.generate_content(
            model=GEMINI_MODEL_NAME,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.3,
            ),
        )
    except Exception as error:
        # API 호출 오류(503 혼잡 등)를 RuntimeError로 감싸서 상위(gym_app.py)로 전달
        raise RuntimeError(f"답변 생성 중 오류가 발생했습니다: {error}") from error
    # 응답 텍스트가 비어 있으면 기본 거절 문구 반환
    return response.text or REJECTION_MESSAGE