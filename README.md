# Efficient Access to University Admissions Information - RAG System

대학 편입 요강 문서를 기반으로 한 RAG (Retrieval-Augmented Generation) 시스템입니다.

## 📋 목차

1. [프로젝트 개요](#프로젝트-개요)
2. [주요 기능](#주요-기능)
3. [사용된 RAG 기술](#사용된-rag-기술)
4. [시스템 파이프라인](#시스템-파이프라인)
5. [환경 설정](#환경-설정)
6. [실행 방법](#실행-방법)
7. [파일 구조](#파일-구조)
8. [API 엔드포인트](#api-엔드포인트)
9. [문제 해결](#문제-해결)
10. [기술 스택 요약](#기술-스택-요약)

---

## 프로젝트 개요

이 프로젝트는 대학 편입 요강 PDF 문서를 처리하여, 사용자의 질문에 대해 정확한 답변을 제공하는 RAG 시스템입니다. 

**프로젝트 목표:**
- 대학 편입 요강 문서의 효율적인 검색 및 정보 추출
- 사용자 친화적인 웹 인터페이스를 통한 질의응답
- 다양한 표현과 용어를 자동으로 처리하는 지능형 검색

**지원 대학:**
- 중앙대, 동국대, 한양대, 홍익대, 외국어대, 건국대, 고려대, 경희대, 서강대, 성균관대, 서울시립대, 연세대

---

## 주요 기능

### 1. 지능형 문서 청킹
- **Perplexity 기반 청킹**: 의미적 경계를 자동으로 탐지하여 자연스러운 청킹
- **구조적 요소 기반 표 처리**: 모집인원 표를 별도로 추출하여 구조 유지
- **메타 청킹**: 동적 병합 및 겹침 허용으로 문맥 손실 최소화

### 2. 쿼리 확장 및 정규화
- **동의어 사전**: "모집인원" ↔ "모집정원", "원서접수" ↔ "지원접수" 등 자동 매칭
- **학과/학부 용어 정규화**: "기계공학과" ↔ "기계공학부" 자동 처리
- **검색 성능 향상**: 다양한 표현으로 검색하여 검색률 향상

### 3. 다단계 PDF 처리
- **pdfplumber**: 기본 텍스트 추출
- **PyMuPDF**: 폴백 텍스트 추출
- **Tesseract OCR**: 이미지 기반 PDF 처리 (중앙대 등)

### 4. ChatGPT 스타일 웹 인터페이스
- 실시간 대화형 인터페이스
- 사이드바를 통한 대화 히스토리 관리
- 반응형 디자인

### 5. 고성능 벡터 검색
- **FAISS**: Facebook의 고성능 벡터 검색 라이브러리
- **다국어 임베딩**: multilingual-e5-base 모델 사용
- **Top-K 검색**: 상위 10개 문서 검색 (설정 가능)

### 6. LLM 기반 답변 생성
- **GPT-4-turbo**: 최신 OpenAI 모델 사용
- **문서 점수 평가**: 내부적으로 1-5점 평가 후 최적 문서 선택
- **최종 답변만 표시**: 사용자에게는 최종 답변만 제공

---

## 사용된 RAG 기술

### 1. PDF 텍스트 추출

**기술 스택:**
- `pdfplumber`: 기본 PDF 텍스트 추출
- `PyMuPDF (fitz)`: 폴백 텍스트 추출
- `Tesseract OCR`: 이미지 기반 PDF 처리 (중앙대 등)

**처리 방식:**
```python
1. pdfplumber로 텍스트 추출 시도
2. 실패 시 PyMuPDF로 폴백
3. 텍스트가 없으면 Tesseract OCR 사용
```

**특징:**
- 중앙대 PDF는 OCR 전용 처리 (표 구조 추출 건너뜀)
- 다른 학교는 표 구조 추출 시도

### 2. Perplexity 기반 청킹 (PPL Chunking)

**핵심 기술:**
- **PPLComputer 클래스**: 언어 모델의 Perplexity를 계산하여 의미적 경계 탐지
- **모델**: TinyLlama-1.1B-1T (경량 모델)
- **알고리즘**: 문장별 PPL 값을 계산하고, 지역 최소값을 청크 경계로 사용

**작동 원리:**
```
1. 텍스트를 문장 단위로 분할
2. 각 문장에 대해 이전 문맥을 고려한 PPL 계산
3. PPL 값이 낮은 지점(의미적 경계)을 청크 경계로 설정
4. 임계값(ppl_minima_thresh) 이상의 차이를 보이는 지점만 선택
```

**장점:**
- 의미 단위로 자연스러운 청킹
- 문맥을 고려한 경계 탐지
- 고정 크기 청킹의 한계 극복

### 3. 메타 청킹 (Meta Chunking)

**구성 요소:**
- `build_meta_chunks`: PPL 경계를 기반으로 메타 청크 생성
- `dynamic_merge`: 타겟 토큰 크기에 맞춰 동적 병합
- `allow_overlap`: 청크 간 겹침 허용 (문맥 유지)

**특징:**
- 타겟 토큰 크기: 512 토큰
- 겹침 허용으로 문맥 손실 최소화
- 동적 병합으로 최적 크기 유지

### 4. 구조적 요소 기반 표 처리

**논문 기반**: Financial Report Chunking 논문의 element-type based chunking 방식

**구현:**
- `is_recruitment_table`: 모집인원 표 식별 (키워드 기반)
- `extract_table_structurally`: 표를 구조적으로 추출
- `extract_recruitment_tables_from_pdf`: PDF에서 표 추출

**처리 방식:**
```
일반 텍스트: PPL 기반 메타 청킹
모집인원 표: 별도 element type으로 처리 (헤더/데이터 구조 유지)
중앙대: OCR 텍스트만 사용 (표 추출 건너뜀)
```

**표 구조 예시:**
```
[표 구조]
헤더: 학과명 | 일반편입학전형 | 학사편입학전형
데이터:
기계공학과 | 5 | 3
전자공학과 | 4 | 2
```

### 5. 쿼리 확장 (Query Expansion)

**핵심 기능:**
- **동의어 사전 기반 확장**: 사용자 쿼리의 동의어를 자동으로 추가
- **학과/학부 용어 정규화**: "기계공학과"와 "기계공학부"를 동일하게 처리
- **검색 성능 향상**: 다양한 표현으로 검색하여 검색률 향상

**동의어 사전 예시:**
```python
"모집인원" → ["모집정원", "선발인원", "정원", "인원", "모집 인원", "모집 정원"]
"모집단위" → ["학과", "학부", "전공", "계열", "모집전공"]
"원서접수" → ["지원접수", "인터넷 접수", "서류접수", "원서 접수", "지원 접수"]
"일반편입" → ["일반 편입", "일반편입학", "일반 편입학"]
```

**학과/학부 정규화:**
- "기계공학부" → "기계공학부 기계공학과 기계공학전공 기계공학"
- 핵심 단어 추출로 다양한 표현 자동 매칭

**작동 방식:**
```
원본 쿼리: "경희대 기계공학과 모집 인원"
↓
동의어 확장: "경희대 기계공학과 모집 인원 모집정원 선발인원 정원 인원"
↓
학과/학부 정규화: "경희대 기계공학과 기계공학부 기계공학전공 기계공학 모집 인원 모집정원 ..."
↓
확장된 쿼리로 검색
```

**장점:**
- 사용자가 다양한 표현을 사용해도 정확한 검색 결과 제공
- "모집인원"과 "모집정원"을 동일하게 처리
- "기계공학과"와 "기계공학부"를 자동으로 매칭

### 6. 임베딩 및 벡터 DB

**임베딩 모델:**
- `intfloat/multilingual-e5-base`: 다국어 임베딩 모델
- 한국어와 영어 모두 지원
- 768차원 벡터 생성

**벡터 DB:**
- `FAISS`: Facebook의 고성능 벡터 검색 라이브러리
- 유사도 기반 검색 (similarity search)
- 학교별 필터링 지원
- 쿼리 확장을 통한 검색 성능 향상

**메타데이터:**
- `학교명`: 대학 이름
- `chunk_id`: 청크 고유 ID
- `mode`: 청킹 모드 ("ppl" 또는 "table")
- `element_type`: 요소 타입 ("text" 또는 "table")
- `table_type`: 표 타입 ("recruitment" 등)

### 7. LLM 기반 답변 생성

**모델:**
- `GPT-4-turbo`: OpenAI의 최신 모델
- Temperature: 0.2 (일관성 있는 답변)

**프롬프트 전략:**
1. **내부 평가**: 검색된 문서들을 1-5점으로 평가
   - 5점: 핵심 근거
   - 4점: 중요한 근거
   - 3점: 보조 근거
   - 1-2점: 가능하면 사용하지 않음
2. **문서 선택**: 4-5점 문서를 주요 근거로 사용
3. **답변 생성**: 선택된 문서를 바탕으로 최종 답변 생성
4. **사용자 표시**: 최종 답변만 사용자에게 표시 (내부 평가 과정 숨김)

**프롬프트 개선 사항:**
- 표 형식 데이터 처리 지침 추가
- "모집인원"과 "모집정원" 동일 처리 명시
- 검색된 문서가 있으면 반드시 답변 생성하도록 지시
- 부분적인 정보라도 있으면 최선의 답변 제공

### 8. 평가 메트릭

**bert-score**: 검색된 청크와 정답 간의 유사도 평가
- 모델: `bert-base-multilingual-cased`
- F1 점수로 검색 품질 측정
- 실험 및 평가에 사용

---

## 시스템 파이프라인

### 전체 파이프라인

```
┌─────────────────────────────────────────────────────────────┐
│                   1. 문서 수집 및 전처리                      │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
        ┌───────────────────────────────────┐
        │  PDF 파일 (모집요강 폴더)          │
        │  - 12개 대학 편입 요강 PDF         │
        └───────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│             2. 텍스트 추출 (Multi-stage)                     │
├─────────────────────────────────────────────────────────────┤
│  pdfplumber → PyMuPDF → Tesseract OCR (필요시)            │
│  - 중앙대: OCR 전용 처리                                    │
│  - 다른 학교: 표 구조 추출 시도                             │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│             3. 청킹 (Hybrid Approach)                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────┐  ┌──────────────────────┐          │
│  │ PPL 기반 청킹        │  │ 구조적 요소 청킹      │          │
│  │ (일반 텍스트)        │  │ (모집인원 표)         │          │
│  │ - TinyLlama PPL     │  │ - 헤더/데이터 구조   │          │
│  │ - 의미적 경계 탐지   │  │ - 키워드 기반 식별    │          │
│  └─────────────────────┘  └──────────────────────┘          │
│           │                          │                      │
│           └──────────┬───────────────┘                      │
│                     ▼                                       │
│            메타 청킹 (동적 병합)                            │
│            - 타겟 크기: 512 토큰                             │
│            - 겹침 허용                                      │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│             4. 임베딩 생성                                    │
├─────────────────────────────────────────────────────────────┤
│  HuggingFaceEmbeddings (multilingual-e5-base)              │
│  → 각 청크를 768차원 벡터로 변환                             │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│             5. 벡터 DB 저장                                   │
├─────────────────────────────────────────────────────────────┤
│  FAISS 인덱스 생성 및 저장                                   │
│  메타데이터: 학교명, chunk_id, mode, element_type           │
│  저장 위치: faiss_대학모음_meta/                             │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│             6. 질의 처리 (Query Processing)                 │
├─────────────────────────────────────────────────────────────┤
│  사용자 질문                                                 │
│  ↓                                                           │
│  쿼리 확장 (동의어 + 학과/학부 정규화)                       │
│  ↓                                                           │
│  임베딩 생성                                                 │
│  ↓                                                           │
│  FAISS 유사도 검색 (Top-K=10)                               │
│  ↓                                                           │
│  학교별 필터링 (선택적)                                       │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│             7. 답변 생성 (LLM)                               │
├─────────────────────────────────────────────────────────────┤
│  검색된 문서들 (Top-K)                                       │
│  ↓                                                           │
│  내부 점수 평가 (1-5점)                                      │
│  ↓                                                           │
│  GPT-4-turbo로 최종 답변 생성                               │
│  ↓                                                           │
│  사용자에게 최종 답변만 표시                                  │
└─────────────────────────────────────────────────────────────┘
```

### 웹 인터페이스 파이프라인

```
┌─────────────────────────────────────────────────────────────┐
│                    프론트엔드 (ChatGPT 스타일)                │
├─────────────────────────────────────────────────────────────┤
│  브라우저 (localhost:3000)                                  │
│  - 사용자 질문 입력                                           │
│  - 실시간 답변 표시                                           │
│  - 대화 히스토리 관리                                         │
│  - 사이드바를 통한 새 대화 시작                              │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼ (HTTP POST /api/chat)
┌─────────────────────────────────────────────────────────────┐
│              Node.js Express 서버 (포트 3000)                │
├─────────────────────────────────────────────────────────────┤
│  - 정적 파일 제공 (HTML, CSS, JS)                           │
│  - API 프록시 역할                                            │
│  - CORS 처리                                                  │
│  - 에러 핸들링                                                │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼ (HTTP POST /api/rag/query)
┌─────────────────────────────────────────────────────────────┐
│              Python Flask API 서버 (포트 5001)               │
├─────────────────────────────────────────────────────────────┤
│  - FAISS DB 로드                                             │
│  - 쿼리 확장 처리                                             │
│  - RAG 쿼리 처리                                              │
│  - LLM 답변 생성                                              │
│  - 최종 답변만 반환                                           │
└─────────────────────────────────────────────────────────────┘
```

---

## 환경 설정

### 필수 요구사항

- **Python**: 3.8 이상
- **Node.js**: 14 이상
- **pip**: Python 패키지 관리자
- **가상환경**: venv 지원
- **Tesseract OCR**: 선택사항 (중앙대 PDF 처리용)

### 빠른 설정 (자동 스크립트 사용)

**방법 1: setup_env.sh 사용 (권장)**
```bash
# 프로젝트 디렉토리로 이동
cd /Users/jae_hyeok_shin/Desktop/Graduation_Project/RAG_PROJECT

# 실행 권한 부여
chmod +x setup_env.sh

# 스크립트 실행
./setup_env.sh
```

이 스크립트는 다음을 자동으로 수행합니다:
- Python 가상환경 생성
- pip 업그레이드
- requirements.txt의 모든 패키지 설치

### 수동 설정

**1단계: 가상환경 생성 및 활성화**
```bash
# 프로젝트 디렉토리로 이동
cd /Users/jae_hyeok_shin/Desktop/Graduation_Project/RAG_PROJECT

# 가상환경 생성
python3 -m venv venv

# 가상환경 활성화 (macOS/Linux)
source venv/bin/activate

# 가상환경 활성화 (Windows)
venv\Scripts\activate
```

**2단계: Python 패키지 설치**
```bash
# pip 업그레이드
pip install --upgrade pip

# 필수 패키지 설치
pip install -r requirements.txt
```

**주요 패키지:**
- `langchain`, `langchain-community`, `langchain-openai`: RAG 프레임워크
- `faiss-cpu`: 벡터 DB
- `pdfplumber`, `pymupdf`: PDF 처리
- `pytesseract`: OCR
- `sentence-transformers`: 임베딩
- `transformers`: PPL 계산용 언어 모델
- `flask`, `flask-cors`: API 서버

**3단계: Node.js 패키지 설치**
```bash
npm install
```

**주요 패키지:**
- `express`: 웹 서버
- `cors`: CORS 처리
- `axios`: HTTP 클라이언트

**4단계: Tesseract OCR 설치 (선택사항)**

**macOS:**
```bash
brew install tesseract tesseract-lang
```

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-kor
```

**Windows:**
- [Tesseract 설치 가이드](https://github.com/UB-Mannheim/tesseract/wiki) 참고

**5단계: OpenAI API 키 설정**

**방법 1: 환경변수 설정 (권장)**
```bash
export OPENAI_API_KEY="your-api-key-here"
```

**방법 2: 노트북에서 직접 설정**
```python
import os
os.environ["OPENAI_API_KEY"] = "your-api-key-here"
```

**방법 3: rag_api.py에 하드코딩 (개발용, 비권장)**
- `rag_api.py` 파일의 20번째 줄에 API 키가 하드코딩되어 있습니다.
- 프로덕션 환경에서는 환경변수 사용을 권장합니다.

**6단계: FAISS DB 생성**

Jupyter Notebook에서 `RAG_10.28.ipynb`를 열고 **Cell 7**을 실행하여 FAISS DB를 생성합니다.

```bash
# 가상환경 활성화
source venv/bin/activate

# Jupyter Notebook 실행
jupyter notebook
```

**또는 JupyterLab:**
```bash
jupyter lab
```

**FAISS DB 생성 과정:**
1. 노트북에서 Cell 1-6 실행 (라이브러리 import 및 설정)
2. Cell 7 실행 (PDF 처리 및 FAISS DB 생성)
3. 생성된 DB는 `faiss_대학모음_meta/` 디렉토리에 저장됩니다.

---

## 실행 방법

### 웹 인터페이스 실행

**방법 1: 자동 스크립트 사용 (권장)**

`start_servers.sh` 스크립트를 사용하면 Python과 Node.js 서버를 자동으로 시작합니다:

```bash
# 프로젝트 디렉토리로 이동
cd /Users/jae_hyeok_shin/Desktop/Graduation_Project/RAG_PROJECT

# 실행 권한 부여 (최초 1회)
chmod +x start_servers.sh

# 스크립트 실행
./start_servers.sh
```

이 스크립트는 다음을 수행합니다:
- Python 가상환경 활성화
- Python RAG API 서버 시작 (백그라운드)
- Node.js 웹 서버 시작 (백그라운드)
- 두 서버 모두 시작 후 브라우저에서 `http://localhost:3000` 접속 안내

**서버 중지:**
- `Ctrl+C`를 누르면 두 서버가 모두 종료됩니다.

**방법 2: 수동 실행**

**터미널 1: Python RAG API 서버**
```bash
cd /Users/jae_hyeok_shin/Desktop/Graduation_Project/RAG_PROJECT
source venv/bin/activate
python rag_api.py
```

**정상 실행 시:**
```
🚀 RAG API 서버 시작 중...
✅ OpenAI API 키가 설정되었습니다
✅ FAISS DB 로드 완료: faiss_대학모음_meta
✅ RAG 시스템 초기화 완료
📡 API 서버가 http://localhost:5001 에서 실행 중입니다.
```

**터미널 2: Node.js 웹 서버**
```bash
cd /Users/jae_hyeok_shin/Desktop/Graduation_Project/RAG_PROJECT
node server.js
```

**정상 실행 시:**
```
🚀 서버가 http://localhost:3000 에서 실행 중입니다.
📝 브라우저에서 http://localhost:3000 를 열어주세요.
⚠️  Python RAG API 서버도 함께 실행해야 합니다: python rag_api.py
```

**브라우저 접속:**
```
http://localhost:3000
```

### Jupyter Notebook 실행

**노트북 실행:**
```bash
# 가상환경 활성화
source venv/bin/activate

# Jupyter Notebook 실행
jupyter notebook

# 또는 JupyterLab
jupyter lab
```

**주요 셀 설명:**
- **Cell 1**: 라이브러리 import 및 RAGConfig 설정
- **Cell 2**: PDF 텍스트 추출 함수
- **Cell 3**: 텍스트 정리 함수
- **Cell 4**: PPL 기반 청킹 함수 및 구조적 표 처리 함수
- **Cell 5**: LangChain Document 변환 함수
- **Cell 6**: PDF 디렉토리 경로 설정
- **Cell 7**: FAISS DB 생성/로드
- **Cell 8**: 청크 덤프 저장
- **Cell 9**: 학교명 추출 함수
- **Cell 10**: 쿼리 확장 함수 및 실험 함수
- **Cell 11**: 실험 실행
- **Cell 12**: RAG 답변 생성 함수 (`run_ai_answer`)

**실행 순서:**
1. Cell 1-6: 초기 설정 및 함수 정의
2. Cell 7: FAISS DB 생성/로드 (처음 실행 시 시간 소요)
3. Cell 8: 청크 덤프 확인 (선택사항)
4. Cell 10-12: 쿼리 확장 및 답변 생성 테스트

---

## 파일 구조

```
RAG_PROJECT/
├── RAG_10.28.ipynb              # 메인 노트북 (RAG 파이프라인)
├── rag_api.py                    # Python Flask API 서버
├── server.js                     # Node.js Express 웹 서버
├── package.json                  # Node.js 의존성
├── package-lock.json              # Node.js 의존성 잠금 파일
├── requirements.txt              # Python 의존성
├── README.md                     # 이 파일 (통합 문서)
├── .gitignore                    # Git 무시 파일 목록
│
├── setup_env.sh                  # 가상환경 설정 자동화 스크립트
├── start_servers.sh              # 서버 시작 자동화 스크립트
│
├── public/                       # 웹 프론트엔드
│   ├── index.html                # 메인 HTML (ChatGPT 스타일)
│   ├── style.css                 # 스타일시트 (다크 테마)
│   └── script.js                 # 클라이언트 JavaScript
│
├── 모집요강/                     # PDF 파일 저장소
│   ├── 2025_ChungAng_Admission.pdf
│   ├── 2025_Dongguk_Admission.pdf
│   ├── 2025_Hanyang_Admission.pdf
│   ├── 2025_Hongik_Admission.pdf
│   ├── 2025_HUFS_Admission.pdf
│   ├── 2025_Konkuk_Admission.pdf
│   ├── 2025_Korea_Admission.pdf
│   ├── 2025_KyungHee_Admission.pdf
│   ├── 2025_Sogang_Admission.pdf
│   ├── 2025_SungKyunKwan_Admission.pdf
│   ├── 2025_UOS_Admission.pdf
│   └── 2025_Yonsei_Admission.pdf
│
├── faiss_대학모음_meta/          # FAISS 벡터 DB (생성됨)
│   ├── index.faiss               # FAISS 인덱스 파일
│   └── index.pkl                 # 메타데이터 파일
│
├── chunk_outputs_meta/           # 청크 덤프 (생성됨)
│   └── school_chunks_meta.txt    # 모든 청크의 텍스트 덤프
│
└── venv/                         # Python 가상환경 (생성됨)
    ├── bin/
    ├── lib/
    └── ...
```

### 주요 파일 설명

**RAG_10.28.ipynb**
- 메인 Jupyter Notebook
- RAG 파이프라인의 모든 단계를 포함
- PDF 처리, 청킹, 임베딩, 벡터 DB 생성, 쿼리 처리, 답변 생성

**rag_api.py**
- Python Flask API 서버
- FAISS DB 로드 및 RAG 쿼리 처리
- 쿼리 확장, 문서 검색, LLM 답변 생성
- `/api/rag/query` 엔드포인트 제공

**server.js**
- Node.js Express 웹 서버
- 정적 파일 제공 (HTML, CSS, JS)
- Python API 서버로의 프록시 역할
- `/api/chat` 엔드포인트 제공

**public/index.html**
- 웹 인터페이스 메인 HTML
- ChatGPT 스타일의 대화형 인터페이스
- 사이드바를 통한 대화 히스토리 관리

**public/script.js**
- 클라이언트 JavaScript
- 사용자 입력 처리, API 호출, 답변 표시
- 대화 히스토리 관리

**public/style.css**
- 웹 인터페이스 스타일시트
- 다크 테마 적용
- 반응형 디자인

---

## API 엔드포인트

### Python Flask API (포트 5001)

**POST /api/rag/query**
- **설명**: RAG 쿼리 처리 및 답변 생성
- **요청 본문**:
  ```json
  {
    "query": "경희대학교 기계공학과 모집 인원"
  }
  ```
- **응답**:
  ```json
  {
    "answer": "경희대학교 기계공학과의 모집인원은...",
    "sources": [
      {
        "school": "경희대",
        "chunk_id": 269,
        "mode": "table",
        "element_type": "table",
        "preview": "..."
      }
    ]
  }
  ```

**GET /api/health**
- **설명**: API 서버 상태 확인
- **응답**:
  ```json
  {
    "status": "ok",
    "message": "RAG API is running"
  }
  ```

### Node.js Express API (포트 3000)

**POST /api/chat**
- **설명**: 웹 인터페이스에서 사용하는 채팅 API
- **요청 본문**:
  ```json
  {
    "message": "경희대학교 기계공학과 모집 인원"
  }
  ```
- **응답**: Python API와 동일한 형식
- **에러 처리**:
  - `503`: Python 서버 연결 실패
  - `403`: OpenAI API 키 오류
  - `500`: 기타 서버 오류

**GET /**
- **설명**: 웹 인터페이스 HTML 제공

---

## 문제 해결

### Python 서버가 시작되지 않는 경우

**1. 가상환경 활성화 확인**
```bash
# 터미널 프롬프트에 (venv) 표시 확인
which python  # venv/bin/python 경로 확인
```

**2. FAISS DB 확인**
```bash
# FAISS DB 디렉토리 존재 확인
ls -la faiss_대학모음_meta/

# 없으면 노트북에서 Cell 7 실행
```

**3. OpenAI API 키 확인**
```bash
# 환경변수 확인
echo $OPENAI_API_KEY

# 또는 rag_api.py 파일의 20번째 줄 확인
```

**4. 포트 충돌 확인**
```bash
# 포트 5000, 5001 사용 중인지 확인
lsof -i :5000
lsof -i :5001

# 사용 중이면 다른 포트로 변경하거나 프로세스 종료
```

### Node.js 서버가 시작되지 않는 경우

**1. 의존성 설치 확인**
```bash
# node_modules 디렉토리 확인
ls -la node_modules/

# 없으면 설치
npm install
```

**2. 포트 충돌 확인**
```bash
# 포트 3000 사용 중인지 확인
lsof -i :3000

# 사용 중이면 다른 포트로 변경하거나 프로세스 종료
```

**3. Python 서버 연결 확인**
```bash
# Python 서버가 실행 중인지 확인
curl http://localhost:5001/api/health
```

### 연결 오류가 발생하는 경우

**1. Python 서버 실행 확인**
```bash
# Python 서버가 포트 5001에서 실행 중인지 확인
curl http://localhost:5001/api/health
```

**2. Node.js 서버 실행 확인**
```bash
# Node.js 서버가 포트 3000에서 실행 중인지 확인
curl http://localhost:3000
```

**3. 브라우저 콘솔 확인**
- 개발자 도구(F12) 열기
- Console 탭에서 오류 메시지 확인
- Network 탭에서 API 요청 상태 확인

### API 키 오류

**403 오류 발생 시:**
```bash
# 환경변수 확인
echo $OPENAI_API_KEY

# 없으면 설정
export OPENAI_API_KEY="your-api-key-here"

# Python 서버 재시작
```

### FAISS DB 로드 오류

**오류 메시지: "FAISS DB를 찾을 수 없습니다"**
```bash
# FAISS DB 디렉토리 확인
ls -la faiss_대학모음_meta/

# 없으면 노트북에서 Cell 7 실행하여 생성
```

### OCR 오류 (중앙대 PDF 처리 시)

**Tesseract OCR 오류:**
```bash
# macOS: Tesseract 설치 확인
which tesseract
tesseract --version

# 설치되지 않았으면
brew install tesseract tesseract-lang
```

### 메모리 부족 오류

**OOM (Out of Memory) 오류:**
- 노트북에서 `ppl_window_max_tokens` 값을 줄이기 (기본값: 1024)
- GPU 사용 시 VRAM 부족하면 CPU 모드로 전환
- 배치 크기 줄이기

---

## 기술 스택 요약

### 백엔드
- **Python 3.8+**: 메인 언어
- **LangChain**: RAG 프레임워크
- **FAISS**: 벡터 검색
- **Flask**: API 서버
- **Flask-CORS**: CORS 처리
- **Transformers**: 언어 모델 (PPL 계산)
- **HuggingFace Embeddings**: 다국어 임베딩

### 프론트엔드
- **Node.js**: 웹 서버
- **Express**: HTTP 서버 프레임워크
- **CORS**: CORS 미들웨어
- **Axios**: HTTP 클라이언트
- **HTML/CSS/JavaScript**: 클라이언트 UI

### AI/ML
- **GPT-4-turbo**: 답변 생성 (OpenAI)
- **multilingual-e5-base**: 임베딩 모델 (HuggingFace)
- **TinyLlama-1.1B**: PPL 계산용 경량 모델 (HuggingFace)
- **BERT-score**: 평가 메트릭

### 데이터 처리
- **pdfplumber**: PDF 텍스트 추출
- **PyMuPDF (fitz)**: PDF 처리 (폴백)
- **Tesseract OCR**: 이미지 텍스트 인식
- **pdf2image**: PDF를 이미지로 변환

### 쿼리 처리
- **쿼리 확장**: 동의어 사전 및 용어 정규화를 통한 검색 성능 향상
- **학과/학부 정규화**: "기계공학과" ↔ "기계공학부" 자동 매칭
- **동의어 매핑**: "모집인원" ↔ "모집정원" 등 자동 처리

---

## 참고 자료

- [LangChain 공식 문서](https://python.langchain.com/)
- [FAISS 문서](https://github.com/facebookresearch/faiss)
- [Financial Report Chunking 논문](https://arxiv.org/abs/2403.20230)
- [OpenAI API 문서](https://platform.openai.com/docs)
- [HuggingFace Transformers](https://huggingface.co/docs/transformers)
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract)

---

## 라이선스

MIT License

---

### 🧑‍💻 Contributors

| Student ID | GitHub ID | Name |
|:----------:|:---------:|:----:|
| 2022091230 | JAEHYEOK8097 | 신재혁 |
| 2022013027 | Wlsflfh | 진리로 |

---

**프로젝트 제목**: Efficient Access to University Admissions Information

**작성일**: 2024년 12월

**버전**: 1.0.0
