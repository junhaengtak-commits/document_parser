#!/bin/bash

# Document Parse API Service 설치 스크립트

echo "🚀 Document Parse API Service 설치를 시작합니다..."

# 서비스 파일 복사
echo "📋 systemd 서비스 파일을 복사합니다..."
sudo cp document-parse.service /etc/systemd/system/

# 서비스 파일 권한 설정
sudo chmod 644 /etc/systemd/system/document-parse.service

# systemd 데몬 리로드
echo "🔄 systemd 데몬을 리로드합니다..."
sudo systemctl daemon-reload

# 서비스 활성화
echo "✅ 서비스를 활성화합니다..."
sudo systemctl enable document-parse.service

echo "🎉 설치가 완료되었습니다!"
echo ""
echo "📝 사용 가능한 명령어:"
echo "  sudo systemctl start document-parse    # 서비스 시작"
echo "  sudo systemctl stop document-parse     # 서비스 중지"
echo "  sudo systemctl restart document-parse  # 서비스 재시작"
echo "  sudo systemctl status document-parse   # 서비스 상태 확인"
echo "  sudo journalctl -u document-parse -f   # 실시간 로그 확인"
echo ""
echo "⚠️  주의사항:"
echo "  1. /home/ubuntu/aicar-llm/document-parse/document_parse_sk/backend 경로가 존재하는지 확인하세요"
echo "  2. 가상환경이 활성화되어 있는지 확인하세요"
echo "  3. .env 파일에 필요한 환경 변수를 설정하세요"
echo "  4. Ollama 서비스가 실행 중인지 확인하세요"




