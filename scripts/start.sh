#!/bin/bash

# Document Parse System 로컬 실행 스크립트
echo "🚀 Document Parse System을 로컬에서 시작합니다..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 .env 파일을 생성합니다..."
    cp env.example .env
    echo "⚠️  .env 파일에서 UPSTAGE_API_KEY를 설정해주세요."
    echo "   예시: UPSTAGE_API_KEY=your_api_key_here"
    exit 1
fi

# Check if UPSTAGE_API_KEY is set
if ! grep -q "UPSTAGE_API_KEY=" .env || grep -q "UPSTAGE_API_KEY=your_upstage_api_key_here" .env; then
    echo "❌ .env 파일에서 UPSTAGE_API_KEY를 설정해주세요."
    echo "   예시: UPSTAGE_API_KEY=your_api_key_here"
    exit 1
fi

# Check if Ollama is running
echo "🔍 Ollama 서버 연결을 확인합니다..."
OLLAMA_URL=$(grep OLLAMA_BASE_URL .env | cut -d '=' -f2)
if [ -z "$OLLAMA_URL" ]; then
    OLLAMA_URL="http://125.132.45.38:11434" # Default if not in .env
fi

if ! curl -s -f "$OLLAMA_URL" > /dev/null; then
    echo "❌ Ollama 서버에 연결할 수 없습니다. ($OLLAMA_URL)"
    echo "   Ollama가 실행 중인지 확인하고, 필요한 경우 .env 파일의 OLLAMA_BASE_URL을 수정해주세요."
    echo "   설치: https://ollama.com"
    exit 1
fi
echo "✅ Ollama 서버 연결 성공!"

# Start backend
echo "🔧 백엔드를 시작합니다..."
cd backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Python 가상환경을 생성합니다..."
    python3 -m venv venv
fi

# Activate virtual environment and install dependencies
echo "📦 Python 의존성을 설치합니다..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Start backend server
echo "🚀 백엔드 서버를 시작합니다..."
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Wait for backend to start
echo "⏳ 백엔드가 시작될 때까지 기다립니다..."
sleep 5

# Check if backend is running
if ! curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "❌ 백엔드 서버 시작에 실패했습니다."
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

echo "✅ 백엔드 서버가 시작되었습니다!"

# Start frontend
echo "🔧 프론트엔드를 시작합니다..."
cd ../frontend

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "📦 Node.js 의존성을 설치합니다..."
    npm install
fi

# Start frontend server
echo "🚀 프론트엔드 서버를 시작합니다..."
npm run dev &
FRONTEND_PID=$!

# Wait for frontend to start
echo "⏳ 프론트엔드가 시작될 때까지 기다립니다..."
sleep 5

echo "✅ Document Parse System이 시작되었습니다!"
echo ""
echo "🌐 서비스 URL:"
echo "  - 프론트엔드: http://localhost:3000"
echo "  - 백엔드 API: http://localhost:8000"
echo "  - API 문서: http://localhost:8000/docs"
echo ""
echo "🛑 서비스 중지: Ctrl+C 또는 ./scripts/stop.sh"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 서비스를 중지합니다..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    echo "✅ 서비스가 중지되었습니다."
    exit 0
}

# Set trap to cleanup on exit
trap cleanup SIGINT SIGTERM

# Wait for user to stop
wait
