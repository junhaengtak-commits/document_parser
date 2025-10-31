#!/bin/bash

# Document Parse System Development Script
echo "🚀 Document Parse System 개발 환경을 시작합니다..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 .env 파일을 생성합니다..."
    cp env.example .env
    echo "⚠️  .env 파일에서 UPSTAGE_API_KEY를 설정해주세요."
fi

# Start backend in background
echo "🔧 백엔드를 시작합니다..."
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
cd ..

# Wait for backend to start
echo "⏳ 백엔드가 시작될 때까지 기다립니다..."
sleep 5

# Start frontend
echo "🔧 프론트엔드를 시작합니다..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo "✅ 개발 환경이 시작되었습니다!"
echo ""
echo "🌐 서비스 URL:"
echo "  - 프론트엔드: http://localhost:3000"
echo "  - 백엔드 API: http://localhost:8000"
echo "  - API 문서: http://localhost:8000/docs"
echo ""
echo "🛑 서비스 중지: Ctrl+C 또는 kill $BACKEND_PID $FRONTEND_PID"

# Wait for user to stop
wait
