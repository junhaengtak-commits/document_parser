#!/usr/bin/env python3
"""
LLM 배점 테스트 - 간단한 프롬프트로 정확한 점수 매기기 테스트
"""

import requests
import json
import os
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv("../.env")

# Ollama LLM 설정
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("LLM_MODEL_NAME", "llama3.3:latest")


def test_llm_scoring():
    """LLM 배점 테스트"""

    print("🤖 LLM 배점 정확성 테스트")
    print("=" * 50)

    # 테스트 케이스들
    test_cases = [
        {
            "question": "정보보안 전담조직이 있는가?",
            "text": "우리 회사에는 IT팀이 있어서 컴퓨터 관리를 하고 있습니다.",  # 0점 케이스
            "criteria": [
                {
                    "description": "① 정보화 담당조직과 별도로 중간관리자가 보직된 정보보안 전담 조직이 존재한다",
                    "score": 2.0,
                },
                {
                    "description": "② 직제규정에 명시된 정보보안 전담조직이 존재한다",
                    "score": 1.5,
                },
                {
                    "description": "③ 정보보안 전담조직을 운영 중이나 직제규정에 명시되어 있지 않다",
                    "score": 1.0,
                },
                {"description": "④ 정보보안 전담조직이 없다", "score": 0.0},
            ],
            "expected": 0.0,
        },
        {
            "question": "정보보안 전담조직이 있는가?",
            "text": "우리 회사는 정보보안 전담조직을 운영하고 있습니다. 하지만 직제규정에는 명시되어 있지 않습니다.",  # 1.0점 케이스
            "criteria": [
                {
                    "description": "① 정보화 담당조직과 별도로 중간관리자가 보직된 정보보안 전담 조직이 존재한다",
                    "score": 2.0,
                },
                {
                    "description": "② 직제규정에 명시된 정보보안 전담조직이 존재한다",
                    "score": 1.5,
                },
                {
                    "description": "③ 정보보안 전담조직을 운영 중이나 직제규정에 명시되어 있지 않다",
                    "score": 1.0,
                },
                {"description": "④ 정보보안 전담조직이 없다", "score": 0.0},
            ],
            "expected": 1.0,
        },
        {
            "question": "정보보안 전담조직이 있는가?",
            "text": "우리 회사는 정보화 담당조직과 별도로 정보보안 전담조직을 운영하고 있으며, 중간관리자급 팀장이 보직되어 있습니다.",  # 2.0점 케이스
            "criteria": [
                {
                    "description": "① 정보화 담당조직과 별도로 중간관리자가 보직된 정보보안 전담 조직이 존재한다",
                    "score": 2.0,
                },
                {
                    "description": "② 직제규정에 명시된 정보보안 전담조직이 존재한다",
                    "score": 1.5,
                },
                {
                    "description": "③ 정보보안 전담조직을 운영 중이나 직제규정에 명시되어 있지 않다",
                    "score": 1.0,
                },
                {"description": "④ 정보보안 전담조직이 없다", "score": 0.0},
            ],
            "expected": 2.0,
        },
    ]

    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🔍 테스트 케이스 {i}")
        print(f"질문: {test_case['question']}")
        print(f"텍스트: {test_case['text']}")
        print(f"예상 점수: {test_case['expected']}점")

        # 배점 기준 텍스트 생성
        criteria_text = ""
        for j, criteria in enumerate(test_case["criteria"]):
            criteria_text += (
                f"{j + 1}. {criteria['description']} ({criteria['score']}점)\n"
            )

        # 간단한 프롬프트
        prompt = f"""
다음 텍스트를 분석하여 정확한 배점을 매겨주세요.

질문: {test_case["question"]}

분석할 텍스트:
{test_case["text"]}

배점 기준:
{criteria_text}

중요사항:
- 텍스트를 꼼꼼히 읽고 질문과 관련된 내용을 찾으세요
- 각 배점 기준과 비교하여 가장 적합한 기준을 선택하세요
- 텍스트에 관련 내용이 없거나 불충분하면 낮은 점수나 0점을 주세요
- 반드시 배점 기준에 있는 점수만 선택하세요

다음 형식으로 답변하세요:
점수: [선택한 점수]
근거: [텍스트에서 찾은 구체적인 근거]
"""

        try:
            print("🤖 LLM 호출 중...")
            response = requests.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
                timeout=30.0,
            )

            if response.status_code == 200:
                result = response.json()
                llm_response = result.get("response", "")
                print(f"✅ LLM 응답: {llm_response}")

                # 점수 추출
                import re

                score_match = re.search(r"점수:\s*(\d+\.?\d*)", llm_response)
                if score_match:
                    actual_score = float(score_match.group(1))
                    expected_score = test_case["expected"]

                    print(f"📊 결과: 실제 {actual_score}점 vs 예상 {expected_score}점")

                    if actual_score == expected_score:
                        print("✅ 정확!")
                    else:
                        print("❌ 불일치!")
                else:
                    print("❌ 점수를 찾을 수 없음")
            else:
                print(f"❌ LLM API 오류: {response.status_code}")

        except Exception as e:
            print(f"❌ 오류: {e}")


if __name__ == "__main__":
    test_llm_scoring()
