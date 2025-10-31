#!/bin/bash

# Document Parse System 중지 스크립트
echo "🛑 Document Parse System을 중지합니다..."

# Kill backend processes
echo "🔧 백엔드 프로세스를 중지합니다..."
pkill -f "uvicorn app.main:app" 2>/dev/null || true

# Kill frontend processes
echo "🔧 프론트엔드 프로세스를 중지합니다..."
pkill -f "next dev" 2>/dev/null || true

# Kill any remaining processes on ports
echo "🔧 포트 8000, 3000을 사용하는 프로세스를 중지합니다..."
lsof -ti:8000 | xargs kill -9 2>/dev/null || true
lsof -ti:3000 | xargs kill -9 2>/dev/null || true

echo "✅ Document Parse System이 중지되었습니다."
