#!/bin/bash

# Document Parse System Setup Script
echo "🚀 Document Parse System 설정을 시작합니다..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3가 설치되어 있지 않습니다. Python3를 설치해주세요."
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js가 설치되어 있지 않습니다. Node.js를 설치해주세요."
    exit 1
fi

# Check if required tools are installed
echo "✅ 필요한 도구들을 확인합니다..."

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 .env 파일을 생성합니다..."
    cp env.example .env
    echo "✅ .env 파일이 생성되었습니다. API 키를 설정해주세요."
fi

# Setup backend
echo "🔧 백엔드 설정 중..."
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Python 가상환경을 생성합니다..."
    python3 -m venv venv
fi

# Activate virtual environment and install dependencies
echo "📦 Python 의존성을 설치합니다..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

cd ..

# Setup frontend
echo "🔧 프론트엔드 설정 중..."
cd frontend

# Install dependencies
echo "📦 Node.js 의존성을 설치합니다..."
npm install

cd ..

echo "✅ 설정이 완료되었습니다!"
echo ""
echo "🚀 실행 방법:"
echo "1. 자동 실행: ./scripts/start.sh"
echo "2. 수동 실행:"
echo "   - 백엔드: cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
echo "   - 프론트엔드: cd frontend && npm run dev"
echo "3. 중지: ./scripts/stop.sh 또는 Ctrl+C"
echo ""
echo "📝 .env 파일에서 UPSTAGE_API_KEY를 설정해주세요."
