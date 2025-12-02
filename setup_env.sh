#!/bin/bash
# RAG 프로젝트 가상환경 설정 스크립트

echo "🚀 RAG 프로젝트 가상환경 설정을 시작합니다..."

# 프로젝트 디렉토리로 이동
cd "$(dirname "$0")"

# Python 버전 확인
echo "📌 Python 버전 확인 중..."
python3 --version

# 가상환경 생성
echo "📦 가상환경 생성 중..."
python3 -m venv venv

# 가상환경 활성화
echo "✅ 가상환경 활성화 중..."
source venv/bin/activate

# pip 업그레이드
echo "⬆️ pip 업그레이드 중..."
pip install --upgrade pip

# 패키지 설치
echo "📥 필수 패키지 설치 중..."
pip install -r requirements.txt

echo ""
echo "✅ 가상환경 설정이 완료되었습니다!"
echo ""
echo "📝 다음 단계:"
echo "   1. 가상환경 활성화: source venv/bin/activate"
echo "   2. Jupyter Notebook 실행: jupyter notebook"
echo "   3. 또는 JupyterLab 실행: jupyter lab"
echo ""
echo "⚠️  주의사항:"
echo "   - OpenAI API 키를 환경변수로 설정하세요:"
echo "     export OPENAI_API_KEY='your-api-key-here'"
echo "   - pytesseract 사용 시 Tesseract OCR도 설치해야 합니다:"
echo "     macOS: brew install tesseract tesseract-lang"
echo "     Ubuntu: sudo apt-get install tesseract-ocr tesseract-ocr-kor"

