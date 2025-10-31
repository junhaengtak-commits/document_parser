#!/usr/bin/env python3
"""
완전한 질문과 배점 추출 시스템
Upstage Document Parse 결과에서 모든 질문을 정확히 추출
"""

import requests
import json
import re
import os
from typing import List, Dict, Any
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv("../.env")

# API 기본 URL
BASE_URL = "http://localhost:8000"

# Ollama LLM 설정
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("LLM_MODEL_NAME", "llama3.3:latest")


def complete_question_extraction(text: str) -> List[Dict[str, Any]]:
    """완전한 질문 추출 - LLM 기반 + HTML 테이블 구조 Fallback"""

    print("🎯 완전한 질문 추출 시작 (LLM 기반 + HTML Fallback)")
    print("=" * 60)

    # 1. 먼저 LLM으로 질문 추출 시도
    try:
        llm_questions = extract_questions_with_llm(text)
        if llm_questions:
            print(f"✅ LLM으로 {len(llm_questions)}개 질문 추출 성공!")
            return llm_questions
        else:
            print("⚠️ LLM 추출 결과가 없음, HTML 파싱 방식으로 전환")
    except Exception as e:
        print(f"⚠️ LLM 추출 실패: {e}, HTML 파싱 방식으로 전환")

    # 2. LLM 실패 시 기존 HTML 테이블 구조 파싱으로 fallback
    print("🔄 HTML 테이블 구조 기반 파싱으로 전환")
    print("=" * 60)

    questions = []

    # 1. HTML에서 테이블 데이터 추출 - 다양한 패턴 지원
    table_patterns = [
        # rowspan이 있는 질문번호 패턴 (가장 일반적)
        r'<td rowspan="(\d+)">(\d{4,6})</td><td>([^<]+\?)</td><td>([^<]+점)</td>',
        # 일반적인 질문 패턴
        r"<td>(\d{4,6})</td><td>([^<]+\?)</td><td>([^<]+점)</td>",
        # 다른 테이블 구조 (colspan이나 다른 구조)
        r"<td[^>]*>(\d{4,6})[^<]*</td>[^<]*<td[^>]*>([^<]+\?)</td>[^<]*<td[^>]*>([^<]+점)</td>",
        # 더 유연한 패턴 (공백이나 줄바꿈 포함)
        r"<td[^>]*>\s*(\d{4,6})\s*</td>\s*<td[^>]*>\s*([^<]+\?)\s*</td>\s*<td[^>]*>\s*([^<]+점)\s*</td>",
    ]

    extracted_questions = []

    # 2. 패턴으로 질문 추출 - 중복 제거 및 견고성 강화
    question_numbers_seen = set()  # 중복 방지

    for pattern_index, pattern in enumerate(table_patterns):
        matches = re.finditer(pattern, text, re.MULTILINE | re.DOTALL)
        for match in matches:
            groups = match.groups()

            # 패턴에 따라 다른 처리
            if len(groups) == 4:  # rowspan 패턴
                rowspan, question_number, question_text, score_text = groups
            elif len(groups) == 3:  # 일반 패턴
                question_number, question_text, score_text = groups
                rowspan = "1"
            else:
                continue  # 예상하지 못한 패턴은 건너뛰기

            # 텍스트 정리 및 검증
            question_number = question_number.strip()
            question_text = re.sub(r"\s+", " ", question_text.strip())  # 다중 공백 정리
            score_text = score_text.strip()

            # 유효성 검사
            if (
                len(question_text) > 5
                and "?" in question_text
                and question_number not in question_numbers_seen
                and question_number.isdigit()
                and len(question_number) >= 4
            ):
                question_numbers_seen.add(question_number)
                extracted_questions.append(
                    {
                        "question_number": question_number,
                        "question_text": question_text,
                        "score_text": score_text,
                        "rowspan": int(rowspan) if rowspan.isdigit() else 1,
                        "position": match.start(),
                        "pattern_index": pattern_index,
                    }
                )

    print(f"📋 HTML 테이블에서 추출된 질문: {len(extracted_questions)}개")

    # 3. 각 질문에 대해 상세 정보 추출
    for i, question in enumerate(extracted_questions):
        print(f"\n🔍 질문 {i + 1} 분석: {question['question_text'][:50]}...")

        # 질문 유형 판단
        question_type = determine_question_type(question["question_text"])

        # 배점 정보 추출
        max_score = extract_score_from_text(question["score_text"])

        # 배점 기준 추출 (해당 질문의 rowspan 영역에서)
        scoring_criteria = extract_scoring_criteria_from_html(
            text, question["question_number"], question["position"]
        )

        # 보기 추출 (객관식인 경우) - HTML 테이블에서 ①②③④ 형태의 보기들
        options = extract_options_from_html(
            text, question["question_number"], question["position"]
        )

        # 질문 객체 생성
        question_obj = {
            "question_id": f"q_{question['question_number']}_{i + 1}",
            "question_number": question["question_number"],
            "question_text": question["question_text"],
            "question_type": question_type,
            "scoring_criteria": scoring_criteria,
            "max_score": max_score,
            "options": options,
            "confidence": 0.95,
            "context": f"질문 {i + 1}",
            "raw_text": question["question_text"],
            "pattern_used": "html_table_extraction",
            "rowspan": question["rowspan"],
        }

        questions.append(question_obj)

        print(f"   ✅ 유형: {question_type}, 최고점: {max_score}점")
        print(f"   📊 배점 기준: {len(scoring_criteria)}개")
        if options:
            print(f"   📝 보기: {len(options)}개")

    print(f"\n📊 추출 결과:")
    print(f"   총 질문 수: {len(questions)}개")

    return questions


def extract_questions_with_llm(text: str) -> List[Dict[str, Any]]:
    """LLM을 사용한 질문 추출"""

    print(f"🤖 LLM 서버: {OLLAMA_BASE_URL}")
    print(f"🤖 모델: {OLLAMA_MODEL}")

    # 텍스트가 너무 길면 처음 부분만 사용 (토큰 제한)
    max_length = 8000
    if len(text) > max_length:
        text_sample = text[:max_length]
        print(f"📄 텍스트 길이 제한: {len(text)} → {max_length} 문자")
    else:
        text_sample = text

    prompt = f"""
다음은 평가 문서의 HTML 텍스트입니다. 이 문서에서 모든 질문을 추출하고 각 질문의 세부 정보를 분석해주세요.

문서 텍스트:
{text_sample}

위 문서에서 다음 정보를 JSON 형태로 추출해주세요:

1. 질문번호 (예: 10101, 20801 등)
2. 질문 텍스트 (물음표로 끝나는 질의 내용)
3. 최대 배점 (해당 질문의 최고 점수)
4. **모든 배점 기준들** (①②③④ 형태의 세부 배점 기준과 정확한 점수 - 누락 없이 모두 추출)
5. 보기들 (있는 경우)

**중요**: 배점 기준은 0점부터 최고점까지 모든 단계를 빠짐없이 추출해주세요. 
예: ① 2.0점, ② 1.5점, ③ 1.0점, ④ 0점

응답 형태:
{{
  "questions": [
    {{
      "question_number": "10101",
      "question_text": "정보보안 전담조직이 있는가?",
      "max_score": 2.0,
      "scoring_criteria": [
        {{"description": "① 정보화 담당조직과 별도로 중간관리자가 보직된 정보보안 전담 조직이 존재한다", "score": 2.0}},
        {{"description": "② 직제규정에 명시된 정보보안 전담조직이 존재한다", "score": 1.5}},
        {{"description": "③ 정보보안 전담조직을 운영 중이나 직제규정에 명시되어 있지 않다", "score": 1.0}},
        {{"description": "④ 정보보안 전담조직이 없다", "score": 0.0}}
      ],
      "options": []
    }}
  ]
}}

JSON만 반환해주세요:
"""

    try:
        print("🤖 LLM으로 질문 추출 중...")
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=60.0,  # 더 긴 타임아웃
        )

        if response.status_code == 200:
            result = response.json()
            llm_response = result.get("response", "")
            print(f"✅ LLM 응답 받음 (길이: {len(llm_response)} 문자)")

            # JSON 부분만 추출
            json_match = re.search(r"\{.*\}", llm_response, re.DOTALL)
            if json_match:
                json_str = json_match.group()
                try:
                    parsed_data = json.loads(json_str)
                    questions = parsed_data.get("questions", [])

                    # 질문 객체 형태로 변환
                    formatted_questions = []
                    for i, q in enumerate(questions):
                        formatted_questions.append(
                            {
                                "question_id": f"q_{q.get('question_number', i + 1)}_{i + 1}",
                                "question_number": q.get("question_number", ""),
                                "question_text": q.get("question_text", ""),
                                "question_type": determine_question_type(
                                    q.get("question_text", "")
                                ),
                                "scoring_criteria": q.get("scoring_criteria", []),
                                "max_score": q.get("max_score", 0.0),
                                "options": q.get("options", []),
                                "confidence": 0.9,
                                "context": f"LLM 추출 질문 {i + 1}",
                                "raw_text": q.get("question_text", ""),
                                "pattern_used": "llm_extraction",
                            }
                        )

                    print(f"📊 LLM으로 {len(formatted_questions)}개 질문 추출 완료")
                    return formatted_questions

                except json.JSONDecodeError as e:
                    print(f"❌ JSON 파싱 오류: {e}")
                    print(f"응답 내용: {json_str[:200]}...")
                    return []
            else:
                print("❌ LLM 응답에서 JSON을 찾을 수 없음")
                print(f"응답 내용: {llm_response[:200]}...")
                return []
        else:
            print(f"❌ LLM API 오류: {response.status_code}")
            print(f"오류 내용: {response.text}")
            return []

    except Exception as e:
        print(f"❌ LLM 호출 오류: {e}")
        return []


def determine_question_type(question_text: str) -> str:
    """질문 유형 판단"""
    question_text = question_text.lower()

    # 객관식 패턴
    if any(
        word in question_text for word in ["선택", "고르시오", "알맞은", "옳은", "틀린"]
    ):
        return "multiple_choice"

    # 체크리스트 패턴 (예/아니오 질문)
    if any(
        word in question_text
        for word in ["있는가", "하는가", "실시하고", "작성", "시행"]
    ):
        return "checklist"

    # 서술형 패턴
    if any(word in question_text for word in ["설명", "기술", "서술", "이유", "방법"]):
        return "essay"

    # 기본값
    return "checklist"


def extract_score_from_text(score_text: str) -> float:
    """점수 텍스트에서 숫자 추출"""
    score_match = re.search(r"(\d+\.?\d*)", score_text)
    if score_match:
        try:
            return float(score_match.group(1))
        except ValueError:
            pass
    return 1.0  # 기본값


def extract_scoring_criteria_from_html(
    text: str, question_number: str, question_pos: int
) -> List[Dict[str, Any]]:
    """HTML 테이블에서 배점 기준 추출 - 확장 가능한 패턴"""
    criteria = []

    # 질문 다음 5000자 내에서 배점 기준 찾기 (문항이 많아질 경우 대비)
    search_text = text[question_pos : question_pos + 5000]

    # 다양한 배점 기준 패턴들
    scoring_patterns = [
        # 원형 번호 (①②③④...)
        r"<td>\s*([①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳]\s*[^<]+?)\s*</td>\s*<td>\s*([^<]*?\d+\.?\d*점)\s*</td>",
        # 괄호 안 원형 번호
        r"<td>\s*\(\s*([①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳])\s*\)\s*([^<]+?)\s*</td>\s*<td>\s*([^<]*?\d+\.?\d*점)\s*</td>",
        # 숫자 번호 (1. 2. 3. ...)
        r"<td>\s*(\d+\.\s*[^<]+?)\s*</td>\s*<td>\s*([^<]*?\d+\.?\d*점)\s*</td>",
        # 대시나 하이픈 (- 또는 •)
        r"<td>\s*([-•]\s*[^<]+?)\s*</td>\s*<td>\s*([^<]*?\d+\.?\d*점)\s*</td>",
        # 알파벳 (a) b) c) ...)
        r"<td>\s*([a-z]\)\s*[^<]+?)\s*</td>\s*<td>\s*([^<]*?\d+\.?\d*점)\s*</td>",
    ]

    excluded_keywords = ["증빙자료", "참고", "비고", "주의", "※", "근거", "출처"]

    for pattern in scoring_patterns:
        matches = re.findall(pattern, search_text, re.MULTILINE | re.DOTALL)
        for match in matches:
            if len(match) == 2:
                criteria_text, score_text = match
            elif len(match) == 3:  # 괄호 패턴의 경우
                _, criteria_text, score_text = match
            else:
                continue

            # 텍스트 정리
            criteria_text = re.sub(r"\s+", " ", criteria_text.strip())
            score_text = score_text.strip()

            # 제외할 키워드 체크
            if any(keyword in criteria_text for keyword in excluded_keywords):
                continue

            # 점수 추출
            score_match = re.search(r"(\d+\.?\d*)", score_text)
            if score_match:
                try:
                    score = float(score_match.group(1))

                    if len(criteria_text) > 3 and score >= 0:  # 0점도 유효한 배점
                        criteria.append(
                            {
                                "description": criteria_text,
                                "score": score,
                                "pattern_used": "html_table_criteria",
                            }
                        )
                except ValueError:
                    continue

    # 점수 순으로 정렬 (높은 점수부터)
    criteria.sort(key=lambda x: x["score"], reverse=True)

    return criteria


def extract_options_from_html(
    text: str, question_number: str, question_pos: int
) -> List[Dict[str, Any]]:
    """HTML 테이블에서 보기 추출"""
    options = []

    # 질문 다음 2000자 내에서 보기 찾기
    search_text = text[question_pos : question_pos + 2000]

    # HTML 테이블에서 ①②③④ 형태의 보기 추출 (점수가 없는 것들)
    option_patterns = [
        r"<td>([①②③④⑤⑥⑦⑧⑨⑩]\s*[^<]+?)</td>(?!<td>[^<]*?점</td>)",
        r"<td>[①②③④⑤⑥⑦⑧⑨⑩]\s*([^<]+?)</td>(?!<td>[^<]*?점</td>)",
    ]

    for pattern in option_patterns:
        matches = re.findall(pattern, search_text)
        for i, match in enumerate(matches):
            option_text = match.strip()

            if len(option_text) > 3:  # 너무 짧은 보기는 제외
                options.append(
                    {
                        "option_id": f"option_{i + 1}",
                        "text": option_text,
                        "order": i + 1,
                    }
                )

    return options


def extract_max_score(text: str, question_pos: int) -> float:
    """질문의 최대 배점 추출"""
    # 질문 다음 500자 내에서 배점 정보 찾기
    search_text = text[question_pos : question_pos + 500]

    # 배점 패턴들
    score_patterns = [
        r"(\d+\.?\d*)\s*점",
        r"배점[:\s]*(\d+\.?\d*)",
        r"점수[:\s]*(\d+\.?\d*)",
        r"\((\d+\.?\d*)\s*점\)",
    ]

    for pattern in score_patterns:
        matches = re.findall(pattern, search_text)
        if matches:
            try:
                # 가장 큰 점수를 최대 배점으로 사용
                scores = [float(match) for match in matches]
                return max(scores)
            except ValueError:
                continue

    return 1.0  # 기본값


def extract_question_options(text: str, question_pos: int) -> List[Dict[str, Any]]:
    """질문의 보기 추출 (객관식인 경우)"""
    options = []

    # 질문 다음 1000자 내에서 보기 찾기
    search_text = text[question_pos : question_pos + 1000]

    # 보기 패턴들
    option_patterns = [
        r"[①-⑩]\s*([^①②③④⑤⑥⑦⑧⑨⑩]+?)(?=[①②③④⑤⑥⑦⑧⑨⑩]|$)",
        r"[1-9]\.\s*([^1-9]+?)(?=[1-9]\.|$)",
        r"[a-d]\.\s*([^a-d]+?)(?=[a-d]\.|$)",
    ]

    for pattern in option_patterns:
        matches = re.findall(pattern, search_text, re.DOTALL)
        for i, match in enumerate(matches):
            option_text = match.strip()
            if len(option_text) > 3:  # 너무 짧은 보기는 제외
                options.append(
                    {
                        "option_id": f"option_{i + 1}",
                        "text": option_text,
                        "order": i + 1,
                    }
                )

    return options


def find_question_position(text: str, question_text: str) -> int:
    """질문 위치 찾기 (부분 매칭 포함)"""

    # 정확한 매칭 시도
    pos = text.find(question_text)
    if pos != -1:
        return pos

    # 부분 매칭 시도
    # 질문의 핵심 키워드들로 검색
    keywords = extract_keywords(question_text)

    for keyword in keywords:
        pos = text.find(keyword)
        if pos != -1:
            # 키워드 주변에서 질문 찾기
            context = text[max(0, pos - 100) : pos + 200]
            if "?" in context:
                return pos

    return -1


def extract_keywords(question_text: str) -> List[str]:
    """질문에서 핵심 키워드 추출"""
    keywords = []

    # 질문별 핵심 키워드
    if "전담조직" in question_text:
        keywords = ["전담조직", "있는가"]
    elif "단말기" in question_text:
        keywords = ["단말기", "업데이트", "점검하는가"]
    elif "매뉴얼" in question_text:
        keywords = ["매뉴얼", "작성", "시행하고 있는가"]

    return keywords


def find_scoring_criteria_for_question(
    text: str, question_text: str, question_pos: int
) -> List[Dict[str, Any]]:
    """특정 질문에 대한 배점 기준 찾기 - 정규식 기반"""
    criteria = []

    # 질문 다음 2000자 내에서 배점 기준 찾기
    search_text = text[question_pos : question_pos + 2000]

    # 배점 패턴들 (더 포괄적으로)
    score_patterns = [
        # 한글 번호 + 기준 + 점수
        r"[①②③④⑤⑥⑦⑧⑨⑩]\s*([^①②③④⑤⑥⑦⑧⑨⑩0-9]+?)\s*([\d.]+)\s*점",
        # 숫자 번호 + 기준 + 점수
        r"(\d+)\s*[\.\)]\s*([^0-9]+?)\s*([\d.]+)\s*점",
        # 대시 + 기준 + 점수
        r"[-•]\s*([^0-9]+?)\s*([\d.]+)\s*점",
        # 괄호 안 점수
        r"([^()]+?)\s*\(([\d.]+)\s*점\)",
        # 콜론 뒤 점수
        r"([^:]+?):\s*([\d.]+)\s*점",
    ]

    for pattern in score_patterns:
        matches = re.findall(pattern, search_text, re.MULTILINE | re.DOTALL)
        for match in matches:
            if len(match) == 2:  # (기준, 점수) 형태
                criteria_text, score_text = match
            else:  # (번호, 기준, 점수) 형태
                criteria_text, score_text = match[1], match[2]

            try:
                score = float(score_text)
                criteria_text = criteria_text.strip()

                # 기준 텍스트 정리
                criteria_text = re.sub(r"\s+", " ", criteria_text)  # 여러 공백을 하나로
                criteria_text = criteria_text.replace("\n", " ").strip()

                if (
                    len(criteria_text) > 5
                    and score > 0
                    and not criteria_text.startswith("증빙자료")
                    and not criteria_text.startswith("참고")
                    and not criteria_text.startswith("※")
                ):
                    criteria.append(
                        {
                            "description": criteria_text,
                            "score": score,
                            "pattern_used": "regex_scoring_criteria",
                        }
                    )
            except ValueError:
                continue

    # 중복 제거 (같은 점수의 기준들)
    unique_criteria = []
    seen_scores = set()
    for criterion in criteria:
        if criterion["score"] not in seen_scores:
            unique_criteria.append(criterion)
            seen_scores.add(criterion["score"])

    return unique_criteria


def direct_upstage_parsing():
    """Upstage API로 직접 파싱하여 텍스트 확인"""
    print("🚀 Upstage 직접 파싱 테스트")
    print("=" * 60)

    # PDF 파일 경로
    pdf_file_path = "/Users/david/Desktop/Document parse/국정원_평가지표_변환.pdf"

    try:
        # Upstage API 키 설정
        UPSTAGE_API_KEY = "up_E2Y0UN8XfQDKdOSM5nAAKyrzsYsIx"  # 실제 키 입력
        UPSTAGE_BASE_URL = "https://api.upstage.ai/v1/document-ai/document-parse"

        headers = {"Authorization": f"Bearer {UPSTAGE_API_KEY}"}

        # PDF 파일 읽기
        with open(pdf_file_path, "rb") as file:
            files = {"document": ("국정원_평가지표.pdf", file, "application/pdf")}

            print("📤 Upstage API 호출 중...")
            response = requests.post(
                UPSTAGE_BASE_URL, headers=headers, files=files, timeout=30.0
            )

        if response.status_code == 200:
            result = response.json()
            print(f"✅ Upstage API 성공!")
            print(f"📄 응답 구조: {list(result.keys())}")

            # 텍스트 추출
            extracted_text = ""
            if "content" in result:
                if isinstance(result["content"], dict) and "html" in result["content"]:
                    # HTML에서 텍스트 추출 (간단한 태그 제거)
                    html_content = result["content"]["html"]
                    # HTML 태그 제거
                    extracted_text = re.sub(r"<[^>]+>", "", html_content)
                    # HTML 엔티티 디코딩
                    extracted_text = (
                        extracted_text.replace("&nbsp;", " ")
                        .replace("&amp;", "&")
                        .replace("&lt;", "<")
                        .replace("&gt;", ">")
                    )
                elif isinstance(result["content"], str):
                    extracted_text = result["content"]

            print(f"📄 추출된 텍스트 길이: {len(extracted_text)} 문자")
            print("=" * 50)
            print("📄 문서 시작 부분 (첫 1000자):")
            print("=" * 50)
            print(extracted_text[:1000])
            print("=" * 50)
            print("📄 문서 중간 부분 (5000-6000자):")
            print("=" * 50)
            print(extracted_text[5000:6000])

            # 파싱된 텍스트에서 질문 구조 확인
            print("\n🔍 질문 패턴 분석:")
            question_patterns = re.findall(r"(\d{5})[^\d]*?([^?]*\?)", extracted_text)
            print(f"발견된 질문 패턴: {len(question_patterns)}개")

            for i, (number, question) in enumerate(question_patterns[:3]):  # 처음 3개만
                print(f"  {i + 1}. {number}: {question[:50]}...")

            return extracted_text

        else:
            print(f"❌ Upstage API 오류: {response.status_code}")
            print(f"오류 내용: {response.text}")
            return None

    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        import traceback

        traceback.print_exc()
        return None


def test_complete_extraction():
    """완전한 질문 추출 테스트 - 백엔드의 process_file 함수 직접 사용"""

    print("🚀 완전한 질문 추출 테스트 (백엔드 process_file 직접 사용)")
    print("=" * 60)

    # PDF 파일 경로
    pdf_file_path = "/Users/david/Desktop/Document parse/국정원_평가지표_변환.pdf"

    try:
        # 1. 백엔드의 process_file 함수를 직접 import해서 사용
        import sys

        sys.path.append(".")
        from main import process_file
        import asyncio
        from fastapi import UploadFile
        from io import BytesIO

        async def run_parsing():
            # PDF 파일 읽기
            with open(pdf_file_path, "rb") as file:
                file_content = file.read()
                print(f"📁 파일 크기: {len(file_content)} bytes")

                # UploadFile 객체 생성
                upload_file = UploadFile(
                    filename="국정원 관리실태 평가지표_선정항목.pdf",
                    file=BytesIO(file_content),
                )

                print("📤 백엔드 process_file 함수 호출 중...")
                parsed_text = await process_file(upload_file)
                return parsed_text

        # 비동기 함수 실행
        parsed_text = asyncio.run(run_parsing())

        if parsed_text:
            print(f"✅ 백엔드 파싱 성공! (텍스트 길이: {len(parsed_text)} 문자)")

            # 파싱된 텍스트 일부 확인
            print("=" * 50)
            print("📄 문서 시작 부분 (첫 1000자):")
            print("=" * 50)
            print(parsed_text[:1000])

            print("\n🎯 질문 추출 시작...")

            # 2. 파싱된 텍스트에서 질문 추출
            questions = complete_question_extraction(parsed_text)

            # 3. 결과 출력
            print(f"\n📋 추출된 질문 상세:")
            for i, question in enumerate(questions, 1):
                print(f"\n   {i}. 문항 {question['question_number']}")
                print(f"      질문: {question['question_text'][:100]}...")
                print(f"      유형: {question['question_type']}")
                print(f"      최고점: {question['max_score']}점")

                if question.get("options"):
                    print(f"      보기: {len(question['options'])}개")
                    for j, option in enumerate(question["options"][:2]):  # 처음 2개만
                        print(f"        {j + 1}. {option['text'][:30]}...")

                if question["scoring_criteria"]:
                    print(f"      배점 기준 ({len(question['scoring_criteria'])}개):")
                    for j, criteria in enumerate(
                        question["scoring_criteria"][:2], 1
                    ):  # 처음 2개만
                        print(
                            f"        {j}. {criteria['description'][:50]}... ({criteria['score']}점)"
                        )

            # 4. 결과 저장
            result = {
                "status": "success",
                "message": f"백엔드 Upstage 파싱 완료: {len(questions)}개 문항",
                "questions": questions,
                "raw_text_length": len(parsed_text),
                "extraction_method": "regex_based_on_upstage_parsing",
            }

            output_file = "국정원_백엔드파싱_결과.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(f"\n💾 결과가 {output_file}에 저장되었습니다.")

        else:
            print(f"❌ 백엔드 파싱 실패: {response.status_code}")
            print(f"오류 내용: {response.text}")

    except Exception as e:
        print(f"❌ 오류 발생: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    import os

    test_complete_extraction()
