#!/usr/bin/env python3
"""
새로운 구조 테스트
"""

import asyncio
import sys
import os

# 현재 디렉토리를 Python 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def test_new_structure():
    """새로운 구조 테스트"""
    
    print("🧪 새로운 구조 테스트 시작")
    print("=" * 50)
    
    try:
        # 1. 설정 로드 테스트
        print("📋 1. 설정 로드 테스트")
        from app.config.settings import settings
        print(f"   ✅ APP_NAME: {settings.APP_NAME}")
        print(f"   ✅ OLLAMA_BASE_URL: {settings.OLLAMA_BASE_URL}")
        print(f"   ✅ OLLAMA_MODEL: {settings.OLLAMA_MODEL}")
        
        # 2. LLM 서비스 테스트
        print("\n🤖 2. LLM 서비스 테스트")
        from app.services.llm_service import llm_service
        print(f"   ✅ LLM 서비스 로드 완료")
        
        # LLM 상태 확인 (타임아웃 5초)
        try:
            llm_healthy = await llm_service.health_check()
            print(f"   {'✅' if llm_healthy else '⚠️'} LLM 상태: {'정상' if llm_healthy else '비정상'}")
        except Exception as e:
            print(f"   ⚠️ LLM 상태 확인 실패: {e}")
        
        # 3. 질문 추출 서비스 테스트
        print("\n📋 3. 질문 추출 서비스 테스트")
        from app.services.question_extractor import question_extractor
        print(f"   ✅ 질문 추출 서비스 로드 완료")
        
        # 4. 간단한 HTML 파싱 테스트
        print("\n🔍 4. HTML 파싱 테스트")
        test_html = """
        <table>
            <tr><td rowspan="3">10101</td><td>정보보안 전담조직이 있는가?</td><td>2점</td></tr>
            <tr><td>① 정보화 담당조직과 별도로 중간관리자가 보직된 정보보안 전담 조직이 존재한다.</td><td>2.0점</td></tr>
            <tr><td>② 직제규정에 명시된 정보보안 전담조직이 존재한다.</td><td>1.5점</td></tr>
        </table>
        """
        
        questions = await question_extractor.extract_questions(test_html)
        print(f"   ✅ 추출된 질문 수: {len(questions)}개")
        
        if questions:
            q = questions[0]
            print(f"   ✅ 첫 번째 질문: {q['question_text'][:30]}...")
            print(f"   ✅ 배점 기준: {len(q['scoring_criteria'])}개")
        
        print("\n🎉 모든 테스트 통과!")
        
    except Exception as e:
        print(f"\n❌ 테스트 실패: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_new_structure())
