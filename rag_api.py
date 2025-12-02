#!/usr/bin/env python3
"""
RAG API 서버 - Python Flask
Node.js 서버에서 RAG 쿼리를 처리하는 API
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import sys
import traceback
from typing import List, Dict, Any, Optional

# 노트북의 코드를 재사용하기 위해 필요한 모듈들 import
# 노트북의 셀들을 함수로 변환하여 사용

# OpenAI API 키 설정 (노트북과 동일)
# 환경변수가 없으면 노트북에서 사용한 키 사용
if "OPENAI_API_KEY" not in os.environ:
    os.environ["OPENAI_API_KEY"] = "OPEN-API-KEY"
    print("✅ OpenAI API 키가 설정되었습니다 (노트북과 동일한 키 사용)")

app = Flask(__name__)
CORS(app)

# 전역 변수
vectordb = None
embeds = None
CFG = None
school_pdfs = None

def initialize_rag():
    """RAG 시스템 초기화"""
    global vectordb, embeds, CFG, school_pdfs
    
    try:
        # 필요한 모듈 import
        from dataclasses import dataclass
        from langchain_core.documents import Document
        from langchain_community.vectorstores import FAISS
        try:
            from langchain_huggingface import HuggingFaceEmbeddings
        except ImportError:
            from langchain_community.embeddings import HuggingFaceEmbeddings
        
        from langchain_openai import ChatOpenAI
        from langchain_core.prompts import ChatPromptTemplate
        
        # 설정 로드
        @dataclass
        class RAGConfig:
            embedding_model: str = "intfloat/multilingual-e5-base"
            topk_retrieval: int = 10  # Top-K를 5에서 10으로 증가 (더 많은 문서 검색)
        
        CFG = RAGConfig()
        
        # FAISS DB 로드
        faiss_db_path = "faiss_대학모음_meta"
        embeds = HuggingFaceEmbeddings(model_name=CFG.embedding_model)
        
        if os.path.exists(faiss_db_path) and os.path.exists(os.path.join(faiss_db_path, "index.faiss")):
            vectordb = FAISS.load_local(faiss_db_path, embeds, allow_dangerous_deserialization=True)
            print(f"✅ FAISS DB 로드 완료: {faiss_db_path}")
        else:
            raise FileNotFoundError(f"FAISS DB를 찾을 수 없습니다: {faiss_db_path}")
        
        # 학교별 PDF 경로 설정
        BASE_DIR = os.getcwd()
        PDF_DIR = os.path.join(BASE_DIR, "모집요강")
        
        school_pdfs = {
            "한양대": os.path.join(PDF_DIR, "2025_Hanyang_Admission.pdf"),
            "고려대": os.path.join(PDF_DIR, "2025_Korea_Admission.pdf"),
            "연세대": os.path.join(PDF_DIR, "2025_Yonsei_Admission.pdf"),
            "성균관대": os.path.join(PDF_DIR, "2025_SungKyunKwan_Admission.pdf"),
            "서강대": os.path.join(PDF_DIR, "2025_Sogang_Admission.pdf"),
            "중앙대": os.path.join(PDF_DIR, "2025_ChungAng_Admission.pdf"),
            "경희대": os.path.join(PDF_DIR, "2025_KyungHee_Admission.pdf"),
            "한국외대": os.path.join(PDF_DIR, "2025_HUFS_Admission.pdf"),
            "시립대": os.path.join(PDF_DIR, "2025_UOS_Admission.pdf"),
            "건국대": os.path.join(PDF_DIR, "2025_Konkuk_Admission.pdf"),
            "동국대": os.path.join(PDF_DIR, "2025_Dongguk_Admission.pdf"),
            "홍익대": os.path.join(PDF_DIR, "2025_Hongik_Admission.pdf")
        }
        
        return True
    except Exception as e:
        print(f"❌ RAG 초기화 실패: {e}")
        traceback.print_exc()
        return False

def extract_school_from_query(query: str) -> Optional[str]:
    """질문에서 학교명 추출 (노트북의 함수와 동일)"""
    if not school_pdfs:
        return None
    for name in school_pdfs:
        if name in query:
            return name
    return None

# 동의어 사전
SYN_MAP = {
    # 모집 관련
    "모집인원": ["모집정원", "선발인원", "정원", "인원", "모집 인원", "모집 정원"],
    "모집단위": ["학과", "학부", "전공", "계열", "모집전공"],
    "일반편입": ["일반 편입", "일반편입학", "일반 편입학"],
    "학사편입": ["학사 편입", "학사편입학", "학사 편입학"],
    "특별전형": ["정원외", "정원 외 특별전형"],
    
    # 일정 관련
    "원서접수": ["지원접수", "인터넷 접수", "서류접수", "원서 접수", "지원 접수"],
    "서류제출": ["제출서류", "온라인서류 업로드", "서류 업로드", "서류 제출", "제출 서류"],
    "면접": ["면접시험", "면접평가", "면접 시험", "면접 평가"],
    "필답시험": ["필기시험", "필기 시험", "필답 시험"],
    
    # 지원자격
    "지원자격": ["응시자격", "자격요건", "지원 자격", "자격 요건", "응시 자격"],
    
    # 등록 / 추가합격
    "추가합격": ["충원합격", "후보합격", "추가 합격", "충원 합격"],
    
    # 편입생 인정학점
    "학점인정": ["편입학점", "인정학점", "학점인정 기준"],
    
    # 기타 자주 나오는 단어
    "제출기한": ["마감일", "제출마감"],
    "모집요강": ["입학요강", "학생모집요강"],
    "지원방법": ["지원절차", "지원 프로세스"],
    
    # 대학별 특징적 표현 통합
    "선발기준": ["평가요소", "전형요소", "평가방법", "전형방법"]
}

def expand_query_with_synonyms(query: str) -> str:
    """동의어 사전을 사용하여 쿼리 확장"""
    expanded_terms = []
    words = query.split()
    
    for word in words:
        # 동의어가 있으면 추가
        if word in SYN_MAP:
            expanded_terms.append(word)
            expanded_terms.extend(SYN_MAP[word])
        else:
            expanded_terms.append(word)
    
    # 중복 제거하면서 순서 유지
    seen = set()
    result = []
    for term in expanded_terms:
        if term not in seen:
            seen.add(term)
            result.append(term)
    
    return " ".join(result)

def normalize_academic_terms(text: str) -> List[str]:
    """
    학과/학부 관련 용어 정규화
    예: "기계공학부" -> ["기계공학부", "기계공학과", "기계공학"]
    """
    import re
    
    # 학과/학부 패턴 찾기: "XXX학과", "XXX학부", "XXX전공" 등
    pattern = r'(\w+)(학과|학부|전공|계열)'
    
    variants = [text]  # 원본 포함
    
    matches = re.finditer(pattern, text)
    for match in matches:
        core_term = match.group(1)  # "기계공학"
        suffix = match.group(2)      # "부" 또는 "과"
        
        # 다양한 변형 생성
        variants.extend([
            f"{core_term}학과",
            f"{core_term}학부",
            f"{core_term}전공",
            core_term  # 핵심 단어만
        ])
    
    # 중복 제거
    return list(dict.fromkeys(variants))

def expand_query(query: str) -> str:
    """
    쿼리를 확장하여 검색 성능 향상
    1. 동의어 확장
    2. 학과/학부 용어 정규화
    """
    # 1. 동의어 확장
    expanded = expand_query_with_synonyms(query)
    
    # 2. 학과/학부 용어 정규화
    normalized_terms = normalize_academic_terms(expanded)
    
    # 모든 변형을 공백으로 결합 (검색 시 OR 효과)
    result = " ".join(normalized_terms)
    
    return result

def make_retriever_for_query(query: str, use_query_expansion: bool = True):
    """
    쿼리에 맞는 retriever 생성 (쿼리 확장 지원)
    use_query_expansion: True면 동의어 및 용어 정규화를 사용하여 쿼리 확장
    """
    # 쿼리 확장 적용
    if use_query_expansion:
        expanded_query = expand_query(query)
        # 원본 쿼리와 확장된 쿼리를 결합 (원본 우선)
        search_query = f"{query} {expanded_query}"
    else:
        search_query = query
    
    school = extract_school_from_query(query)
    search_kwargs = {"k": CFG.topk_retrieval}
    if school:
        search_kwargs["filter"] = {"학교명": school}
    return vectordb.as_retriever(search_type="similarity", search_kwargs=search_kwargs), search_query

def generate_answer(query: str, k: int = 10) -> Dict[str, Any]:  # 기본값을 10으로 증가
    """RAG를 사용하여 답변 생성 (노트북의 run_ai_answer 함수와 유사)"""
    try:
        from langchain_openai import ChatOpenAI
        
        # 검색 (쿼리 확장 적용)
        retriever, expanded_query = make_retriever_for_query(query, use_query_expansion=True)
        print(f"🔍 검색 쿼리: {expanded_query[:200]}...")  # 디버깅용
        docs = retriever.invoke(expanded_query)[:k]
        print(f"📊 검색된 문서 수: {len(docs)}")  # 디버깅용
        
        if not docs:
            return {
                "answer": "죄송합니다. 관련 정보를 찾을 수 없습니다.",
                "sources": []
            }
        
        # LLM 초기화
        llm = ChatOpenAI(model="gpt-4-turbo", temperature=0.2)
        
        # 문서 결합 (노트북의 방식과 동일)
        combined_text = ""
        sources = []
        for i, d in enumerate(docs, start=1):
            meta = d.metadata or {}
            school = meta.get("학교명", "Unknown")
            chunk_id = meta.get("chunk_id", "-")
            mode = meta.get("mode", "unknown")
            element_type = meta.get("element_type", "text")
            
            # 문서 내용을 더 많이 포함 (표 정보를 위해)
            combined_text += f"[문서 {i}] (학교명: {school}, chunk_id: {chunk_id}, mode: {mode}, element_type: {element_type})\n{d.page_content[:2000]}\n\n"
            sources.append({
                "school": school,
                "chunk_id": chunk_id,
                "mode": mode,
                "element_type": element_type,
                "preview": d.page_content[:200] + "..."
            })
        
        # 내부적으로 문서 점수 평가를 위한 프롬프트 (사용자에게는 보이지 않음)
        internal_prompt = f"""
아래는 대학 편입/입학 요강에서 추출한 {k}개의 문서입니다.

[질문]
{query}

[문서들]
{combined_text}

**내부 평가 지침 (이 부분은 사용자에게 표시하지 않음):**
각 문서가 질문과 얼마나 관련이 있는지를 1~5점으로 평가하세요.
- 5점: 핵심 근거
- 4점: 중요한 근거  
- 3점: 보조 근거
- 1~2점: 가능하면 사용하지 않음

4~5점 문서를 **주요 근거로 삼아** 답변을 작성하고, 필요할 경우 3점 문서를 보조적으로만 사용하세요.

**사용자에게 표시할 답변:**
위의 평가를 바탕으로 질문에 대한 명확하고 상세한 답변만 작성하세요.
답변에는 문서 점수, 근거 문서 요약 등의 내부 평가 과정을 포함하지 마세요.
오직 질문에 대한 최종 답변만 작성하세요.

**중요 지침:**
- 검색된 문서들에 질문과 관련된 정보가 포함되어 있다면, 반드시 그 정보를 바탕으로 답변을 작성하세요.
- 문서에 모집인원, 학과명, 숫자 등의 정보가 있으면 그것을 정확히 인용하여 답변하세요.
- 표(table) 형식의 데이터가 있으면 그 표에서 해당 학과의 정보를 찾아서 답변하세요.
- "모집인원"과 "모집정원"은 동일한 의미로 해석하세요.
- "직접적인 정보를 찾을 수 없다"는 답변은 문서에 관련 정보가 전혀 없을 때만 사용하세요.
- 문서에 부분적인 정보라도 있으면 그것을 바탕으로 최선의 답변을 제공하세요.
- 표 형식의 모집인원 정보가 있으면, 해당 학과의 일반편입학전형과 학사편입학전형 모집인원을 모두 포함하여 답변하세요.
"""
        
        # 답변 생성
        full_response = llm.invoke(internal_prompt).content
        
        # "최종 답변" 섹션만 추출
        result = full_response
        
        # "최종 답변:" 또는 "최종 답변" 이후의 내용만 추출
        import re
        patterns = [
            r"최종\s*답변\s*:?\s*\n?(.*)",
            r"최종\s*답변\s*:?\s*(.*)",
            r"답변\s*:?\s*\n?(.*?)(?=\n\n|\Z)",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, full_response, re.DOTALL | re.IGNORECASE)
            if match:
                result = match.group(1).strip()
                # 불필요한 접두사 제거
                result = re.sub(r"^[:\-\s]+", "", result)
                break
        
        # 여전히 "각 문서 점수", "근거 문서 요약" 등이 포함되어 있으면 제거
        lines = result.split('\n')
        filtered_lines = []
        skip_section = False
        
        for line in lines:
            line_lower = line.lower().strip()
            # 섹션 헤더 감지
            if any(keyword in line_lower for keyword in ["각 문서 점수", "근거 문서 요약", "문서 점수", "문서 번호"]):
                skip_section = True
                continue
            # 섹션 종료 감지 (다음 주요 섹션이나 빈 줄)
            if skip_section and (line.strip() == "" or line.strip().startswith("-") or line.strip().startswith("·")):
                if line.strip() == "":
                    skip_section = False
                continue
            if not skip_section:
                filtered_lines.append(line)
        
        result = '\n'.join(filtered_lines).strip()
        
        # 결과가 비어있으면 원본 사용
        if not result:
            result = full_response
        
        return {
            "answer": result,
            "sources": sources
        }
    except Exception as e:
        print(f"❌ 답변 생성 오류: {e}")
        traceback.print_exc()
        return {
            "answer": f"답변 생성 중 오류가 발생했습니다: {str(e)}",
            "sources": []
        }

@app.route('/api/rag/query', methods=['POST'])
def rag_query():
    """RAG 쿼리 처리 엔드포인트"""
    try:
        data = request.json
        query = data.get('query', '')
        
        if not query:
            return jsonify({"error": "쿼리가 필요합니다."}), 400
        
        if vectordb is None:
            return jsonify({"error": "RAG 시스템이 초기화되지 않았습니다."}), 500
        
        result = generate_answer(query)
        return jsonify(result)
    except Exception as e:
        print(f"❌ API 오류: {e}")
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """헬스 체크"""
    return jsonify({
        "status": "ok",
        "vectordb_loaded": vectordb is not None
    })

if __name__ == '__main__':
    print("🚀 RAG API 서버 시작 중...")
    
    # 포트 5000이 사용 중이면 5001 사용
    import socket
    port = 5000
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    result = sock.connect_ex(('127.0.0.1', 5000))
    sock.close()
    if result == 0:
        print("⚠️  포트 5000이 사용 중입니다. 포트 5001을 사용합니다.")
        port = 5001
    
    if initialize_rag():
        print("✅ RAG 시스템 초기화 완료")
        print(f"📡 API 서버가 http://localhost:{port} 에서 실행 중입니다.")
        app.run(host='0.0.0.0', port=port, debug=False)
    else:
        print("❌ RAG 시스템 초기화 실패")
        sys.exit(1)

