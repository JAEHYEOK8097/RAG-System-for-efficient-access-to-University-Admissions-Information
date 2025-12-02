#!/bin/bash
# 웹 챗봇 서버 실행 스크립트

echo "🚀 웹 챗봇 서버 시작 중..."

# 현재 디렉토리 확인
cd "$(dirname "$0")"

# Python 가상환경 확인
if [ ! -d "venv" ]; then
    echo "❌ 가상환경을 찾을 수 없습니다."
    echo "   먼저 가상환경을 생성하세요: python3 -m venv venv"
    exit 1
fi

# 가상환경 활성화
source venv/bin/activate

# Python 서버를 백그라운드로 실행
echo "📡 Python RAG API 서버 시작 중..."
python rag_api.py &
PYTHON_PID=$!

# 잠시 대기 (Python 서버가 시작될 시간)
sleep 3

# Node.js 서버 실행
echo "🌐 Node.js 웹 서버 시작 중..."
node server.js &
NODE_PID=$!

echo ""
echo "✅ 서버가 시작되었습니다!"
echo "   - Python RAG API: http://localhost:5000"
echo "   - Node.js 웹 서버: http://localhost:3000"
echo ""
echo "브라우저에서 http://localhost:3000 을 열어주세요."
echo ""
echo "서버를 중지하려면 Ctrl+C를 누르세요."

# 종료 시그널 처리
trap "kill $PYTHON_PID $NODE_PID 2>/dev/null; exit" INT TERM

# 대기
wait

