from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

DOC_PATH = DATA_DIR / "gym_beginner_knowledge.json"
EMD_PATH = DATA_DIR / "embedding_index.json"
ENV_PATH = BASE_DIR / ".env"

# 챗봇 기본 정보
CHATBOT_NAME = "헬스 초보자 머신 루틴 & 사용법 챗봇"
CHATBOT_DESC = "레그 프레스, 랫 풀 다운, 체스트 프레스, 시티드 로우, 숄더 프레스 등 기초 머신 사용법과 전신·2분할 루틴, 호흡·세트 규칙을 안내합니다."

# 임베딩 설정
EMBEDDING_MODEL_NAME = "gemini-embedding-2"
EMBEDDING_DIMENSION = 768
TOP_K = 3

# 유사도 경계치 (실험을 하면서 변화시켜봅니다)
# 너무 크면 결과가 안나올 수 있으며, 최소 0.5 이상이어야 함
MIN_SIMILARITY = 0.6

# 생성 모델 설정
GEMINI_MODEL_NAME = "gemini-3.1-flash-lite" #서버 일시적 오류일때 "gemini-3.5-flash-lite","gemini-3.8-flash"를 쓰면 된다.
REJECTION_MESSAGE = "제공된 문서에서는 확인할 수 없습니다."