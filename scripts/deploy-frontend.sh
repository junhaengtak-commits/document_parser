#!/bin/bash

# 프론트엔드 배포 스크립트
cd /home/aicar/Document parse/frontend

# 운영환경 환경변수 설정
export NODE_ENV=production

# 의존성 설치
npm install

# 프로덕션 빌드 (운영환경 설정 사용)
npm run build

# PM2로 실행 (포트 48004, 도메인: developer.aicar-s.com)
pm2 start npm --name "frontend" -- start -- -p 48004

echo "🚀 프론트엔드 배포 완료!"
echo "📡 접속 주소: http://developer.aicar-s.com:48004/"
echo "🔗 백엔드 API: http://developer.aicar-s.com:48003/"
