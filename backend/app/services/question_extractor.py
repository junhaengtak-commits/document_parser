"""
질문 추출 서비스
LLM 기반 질문 추출 및 HTML 파싱 fallback
"""

import re
import json
import asyncio
from typing import List, Dict, Any
from app.services.llm_service import llm_service
from app.services.html_question_parser import html_question_parser


class QuestionExtractorService:
    """질문 추출 서비스"""

    def __init__(self):
        self.llm = llm_service

    async def extract_questions(self, text: str) -> List[Dict[str, Any]]:
        """질문 추출 - HTML 파싱 우선, LLM fallback"""

        print("🎯 질문 추출 시작 (HTML 파싱 우선)")
        print("=" * 60)

        # 1. BeautifulSoup으로 질문 추출 시도 (가장 정확하고 빠름)
        print("🔧 BeautifulSoup 기반 추출 시도")
        try:
            bs_questions = await self._extract_with_beautifulsoup(text)
            if bs_questions and len(bs_questions) > 0:
                print(f"✅ BeautifulSoup으로 {len(bs_questions)}개 질문 추출 성공!")
                return bs_questions
            else:
                print("⚠️ BeautifulSoup 추출 실패: 질문을 찾을 수 없음")
        except Exception as e:
            print(f"⚠️ BeautifulSoup 추출 실패: {e}")

        # 2. 간단한 정규식 파싱으로 fallback (빠름)
        try:
            print("📄 정규식 파싱 시도...")
            regex_questions = self._extract_with_simple_parsing(text)
            if regex_questions and len(regex_questions) > 0:
                print(f"✅ 정규식 파싱으로 {len(regex_questions)}개 질문 추출 성공!")
                return regex_questions
            else:
                print("⚠️ 정규식 파싱 실패: 질문을 찾을 수 없음")
        except Exception as e:
            print(f"⚠️ 정규식 파싱 실패: {e}")

        # 3. HTML 파싱으로 질문 추출 시도 (마지막 fallback)
        try:
            print("📄 HTML 파싱 시도...")
            html_questions = html_question_parser.extract_questions(text)
            if html_questions and len(html_questions) > 0:
                print(f"✅ HTML 파싱으로 {len(html_questions)}개 질문 추출 성공!")
                return html_questions
            else:
                print("⚠️ HTML 파싱 실패: 질문을 찾을 수 없음")
        except Exception as e:
            print(f"⚠️ HTML 파싱 실패: {e}")

        # 4. 모든 방법이 실패한 경우
        print("❌ 모든 질문 추출 방법이 실패했습니다")
        return []

    async def _extract_with_beautifulsoup(self, text: str) -> List[Dict[str, Any]]:
        """BeautifulSoup 기반 정확한 HTML 질문 추출"""

        print("🔍 BeautifulSoup HTML 파싱 시작")

        # JSON 형태인지 확인하고 HTML 추출
        html_content = text
        if text.strip().startswith("{"):
            try:
                import json

                upstage_data = json.loads(text)
                html_content = upstage_data.get("content", {}).get("html", "")
                print(f"📄 JSON에서 HTML 추출 완료: {len(html_content)}자")
            except json.JSONDecodeError:
                print("⚠️ JSON 파싱 실패, 원본 텍스트 사용")

        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html_content, "html.parser")

        questions = []

        # 모든 테이블에서 질문 추출
        tables = soup.find_all("table")
        print(f"📊 발견된 테이블 수: {len(tables)}")

        for table_idx, table in enumerate(tables):
            print(f"🔍 테이블 {table_idx + 1} 분석 중...")

            rows = table.find_all("tr")
            current_question_number = None
            current_max_score = 0.0

            for row_idx, row in enumerate(rows):
                cells = row.find_all("td")

                if len(cells) >= 2:
                    # 첫 번째 셀에서 질문 번호 확인
                    first_cell_text = cells[0].get_text().strip()

                    # 질문 번호 패턴 (숫자만)
                    import re

                    if re.match(r"^\d{3,6}$", first_cell_text):
                        current_question_number = first_cell_text
                        print(f"   🔢 질문번호 발견: {current_question_number}")

                    # 각 셀에서 질문과 점수 찾기
                    for cell_idx, cell in enumerate(cells):
                        cell_text = cell.get_text().strip()

                        # 질문 텍스트 확인 (가?로 끝나는 한국어 질문)
                        if (
                            "가?" in cell_text
                            or "는가?" in cell_text
                            or "인가?" in cell_text
                        ) and len(cell_text) > 10:
                            # 이미 같은 질문번호가 있는지 확인
                            existing = any(
                                q["question_number"] == current_question_number
                                for q in questions
                            )
                            if not existing and current_question_number:
                                # 점수 찾기 (질문이 있는 행에서 직접 파싱)
                                score_text = ""
                                for score_cell in cells:
                                    score_cell_text = score_cell.get_text().strip()
                                    if "점" in score_cell_text:
                                        score_match = re.search(
                                            r"(\d+(?:\.\d+)?)", score_cell_text
                                        )
                                        if score_match:
                                            current_max_score = float(
                                                score_match.group(1)
                                            )
                                            score_text = score_cell_text
                                            break

                                # 배점 기준 추출 (rowspan 영역에서)
                                scoring_criteria = self._extract_scoring_criteria_bs(
                                    table, current_question_number
                                )

                                # # 질문 바로 다음 행의 점수를 max_score로 설정
                                # # scoring_criteria는 점수 높은 순으로 정렬되어 있음
                                # if scoring_criteria:
                                #     current_max_score = scoring_criteria[0].get(
                                #         "score", 0.0
                                #     )
                                # else:
                                #     current_max_score = 0.0

                                # if scoring_criteria:
                                #     current_max_score = max(
                                #         [c.get("score", 0.0) for c in scoring_criteria],
                                #         default=current_max_score,
                                #     )

                                # 질문 유형 결정
                                question_type = self._determine_question_type(
                                    cell_text, scoring_criteria
                                )

                                question_data = {
                                    "question_id": f"q_{current_question_number}_{len(questions) + 1}",
                                    "question_number": current_question_number,
                                    "question_text": cell_text,
                                    "question_type": question_type,
                                    "scoring_criteria": scoring_criteria,
                                    "max_score": current_max_score,
                                    "options": [],
                                    "confidence": 0.95,
                                    "context": f"테이블_{table_idx + 1}_행_{row_idx + 1}",
                                    "raw_text": cell_text,
                                    "pattern_used": "beautifulsoup_html_parsing",
                                }

                                questions.append(question_data)
                                print(
                                    f"   ✅ 질문 추출: [{current_question_number}] {cell_text} (유형: {question_type}, 최대: {current_max_score}점)"
                                )

        print(f"📊 BeautifulSoup 추출 완료: {len(questions)}개 질문")
        return questions

    def _extract_scoring_criteria_bs(
        self, table, question_number: str
    ) -> List[Dict[str, Any]]:
        """BeautifulSoup으로 배점 기준 추출 (중복 제거 및 정확도 개선)"""

        criteria = []
        seen_criteria = set()  # 중복 설명을 걸러내기 위한 set
        rows = table.find_all("tr")
        import re

        print(f"      🔍 {question_number}번 질문의 배점 기준 찾기...")

        # 테이블의 모든 텍스트를 합쳐서 한 번에 처리
        # 각 셀의 텍스트를 개행 문자로 구분하여 문맥이 끊어지는 것을 방지
        table_text = table.get_text(separator="\n", strip=True)

        # ①, ②, ... 기호와 설명, 점수를 한 번에 찾는 더 정확한 정규식
        # (기호)(설명)(점수)점 형태를 찾음. 설명에는 기호나 개행 문자가 포함되지 않도록 함.
        pattern = re.compile(
            r"([①②③④⑤⑥⑦⑧⑨⑩])\s*(.*?)\s*(\(?(\d+(?:\.\d+)?)\)?\s*점)",
            re.DOTALL,
        )

        matches = pattern.finditer(table_text)

        for match in matches:
            try:
                symbol = match.group(1)
                base_description = match.group(2).strip()
                full_score_part = match.group(3).strip()  # 예: "(0.2점)" 또는 "1점"
                score = float(match.group(4))

                full_description = ""

                # 2. 케이스 분기
                # 점수 부분이 괄호로 시작하는지 (Case 2) 확인
                if full_score_part.startswith("("):
                    # Case 2: "설명(0.2점)" 형태
                    # -> full_description에 점수 괄호를 포함합니다.
                    if not full_score_part.endswith(")"):
                        full_score_part += (
                            ")"  # 닫는 괄호를 강제로 추가합니다. -> "(0.1점)"
                        )
                    full_description = f"{symbol} {base_description}{full_score_part}"
                else:
                    # Case 1: "설명" 과 "1점"이 분리된 형태
                    # -> full_description에 점수를 포함하지 않습니다.
                    full_description = f"{symbol} {base_description}"

                # 3. 중복 검사 및 추가
                # 중복 검사는 '기본 설명(base_description)'을 기준으로 수행합니다.
                if (
                    base_description
                    and len(base_description) > 3
                    and base_description not in seen_criteria
                ):
                    print(
                        f"         ✅ 기준 발견: {full_description[:100]}... → {score}점"
                    )
                    criteria.append(
                        {
                            "description": full_description,
                            "score": score,
                            "pattern_used": "beautifulsoup_criteria_unified_v2",
                        }
                    )
                    seen_criteria.add(
                        base_description
                    )  # 중복 방지를 위해 '기본 설명'을 set에 추가
            except (ValueError, IndexError) as e:
                print(f"        ⚠️ 배점 기준 파싱 오류: {e} - {match.groups()}")
                continue

        print(f"      📊 {question_number}번 질문: 총 {len(criteria)}개 배점 기준 추출")
        return sorted(criteria, key=lambda x: x["score"], reverse=True)

    async def _extract_with_llm(self, text: str) -> List[Dict[str, Any]]:
        """LLM 기반 질문 추출"""

        print(f"🤖 LLM 서버: {self.llm.base_url}")
        print(f"🤖 모델: {self.llm.model}")

        # 텍스트 길이 제한 (더 큰 크기로 조정)
        max_length = 16000  # 8000 → 16000으로 증가
        if len(text) > max_length:
            # 스마트한 텍스트 분할: 테이블 구조를 보존하면서 자르기
            text_sample = self._smart_text_truncate(text, max_length)
            print(f"📄 텍스트 길이 제한: {len(text)} → {len(text_sample)} 문자")
        else:
            text_sample = text

        prompt = f"""다음 HTML 문서에서 모든 질문을 추출하여 JSON 형태로 반환하세요.

문서 내용:
{text_sample}

중요한 규칙:
1. 질문번호는 4-6자리 숫자여야 합니다 (예: 10101, 20801)
2. 질문내용은 "가?", "는가?", "인가?" 등으로 끝나는 한국어 질문만 추출하세요
3. ①②③④ 등으로 시작하는 배점 기준은 질문이 아닙니다
4. 질문번호, 질문내용, 배점기준을 모두 추출하세요

다음 JSON 형태로만 응답하세요 (추가 설명 없이):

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
}}"""

        try:
            print("🤖 LLM으로 질문 추출 중...")
            llm_response = await self.llm.generate_response(prompt, timeout=60.0)
            print(f"✅ LLM 응답 받음 (길이: {len(llm_response)} 문자)")

            # ==================== LLM 응답 상세 분석 ====================
            print("=" * 80)
            print("🤖 LLM 응답 상세 분석:")
            print("=" * 80)
            print(f"LLM 원본 응답 (처음 1000자):")
            print("-" * 50)
            print(llm_response[:1000])
            print("-" * 50)

            # JSON 추출 (여러 방법 시도)
            json_str = self._extract_json_from_response(llm_response)
            print(f"📄 추출된 JSON 길이: {len(json_str) if json_str else 0}자")

            if json_str:
                print(f"추출된 JSON (처음 800자):")
                print("-" * 40)
                print(json_str[:800])
                print("-" * 40)

                try:
                    parsed_data = json.loads(json_str)
                    questions = parsed_data.get("questions", [])
                    print(f"📊 파싱된 질문 수: {len(questions)}개")

                    # 각 질문 상세 정보 출력
                    for i, q in enumerate(questions):
                        qnum = q.get("question_number", "N/A")
                        qtext = q.get("question_text", "N/A")
                        max_score = q.get("max_score", 0)
                        criteria_count = len(q.get("scoring_criteria", []))
                        print(
                            f"   질문 {i + 1}: [{qnum}] {qtext[:60]}... (최대:{max_score}점, 기준:{criteria_count}개)"
                        )

                    # 질문 객체 형태로 변환
                    formatted_questions = []
                    for i, q in enumerate(questions):
                        formatted_questions.append(
                            {
                                "question_id": f"q_{q.get('question_number', i + 1)}_{i + 1}",
                                "question_number": q.get("question_number", ""),
                                "question_text": q.get("question_text", ""),
                                "question_type": self._determine_question_type(
                                    q.get("question_text", ""),
                                    q.get("options", []),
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

                    print("=" * 80)

                    # 중복 제거 및 검증
                    validated_questions = self._validate_and_deduplicate_questions(
                        formatted_questions
                    )
                    print(
                        f"📊 LLM으로 {len(formatted_questions)}개 추출 → {len(validated_questions)}개 검증 완료"
                    )
                    return validated_questions

                except json.JSONDecodeError as e:
                    print(f"❌ JSON 파싱 오류: {e}")
                    print(f"📄 문제가 된 JSON 샘플: {json_str[:200]}...")
                    return []
            else:
                print("❌ LLM 응답에서 JSON을 찾을 수 없음")
                print(f"📄 LLM 응답 샘플: {llm_response[:500]}...")
                return []

        except Exception as e:
            print(f"❌ LLM 호출 오류: {e}")
            return []

    def _extract_with_html_parsing(self, text: str) -> List[Dict[str, Any]]:
        """HTML 파싱 기반 질문 추출"""

        questions = []

        # 디버깅: HTML 내용 일부 출력
        print(f"📝 HTML 내용 샘플 (처음 1000자):")
        print("=" * 50)
        print(text[:1000])
        print("=" * 50)

        # HTML 테이블에서 질문 패턴 추출 (실제 구조에 맞게 수정)
        table_patterns = [
            r'<td rowspan="(\d+)">(\d{4,6})</td><td>([^<]+\?)</td><td>(\d+(?:\.\d+)?점)</td>',
            r"<td>(\d{4,6})</td><td>([^<]+\?)</td><td>(\d+(?:\.\d+)?점)</td>",
            # 보기 항목들도 추출
            r"<td>([①②③④⑤⑥⑦⑧⑨⑩]\s*[^<]+)</td><td>(\d+(?:\.\d+)?점)</td>",
        ]

        extracted_questions = []
        question_numbers_seen = set()

        # 간단한 질문 추출 패턴
        question_pattern = r'<td rowspan="(\d+)">(\d{4,6})</td><td>([^<]+\?)</td><td>(\d+(?:\.\d+)?점)</td>'
        matches = re.finditer(question_pattern, text, re.MULTILINE | re.DOTALL)

        for match in matches:
            rowspan, question_number, question_text, score_text = match.groups()
            print(f"🔍 질문 발견: {question_number} - {question_text[:50]}...")

            # 텍스트 정리
            question_number = question_number.strip()
            question_text = re.sub(r"\s+", " ", question_text.strip())
            score_text = score_text.strip()

            if (
                len(question_text) > 5
                and "?" in question_text
                and question_number not in question_numbers_seen
                and question_number.isdigit()
            ):
                question_numbers_seen.add(question_number)
                extracted_questions.append(
                    {
                        "question_number": question_number,
                        "question_text": question_text,
                        "score_text": score_text,
                        "rowspan": int(rowspan) if rowspan.isdigit() else 1,
                        "position": match.start(),
                        "pattern_index": 0,
                    }
                )

        print(f"📋 HTML 테이블에서 추출된 질문: {len(extracted_questions)}개")

        # 각 질문에 대해 상세 정보 추출
        for i, question in enumerate(extracted_questions):
            options = self._extract_options_from_html(
                text, question["question_number"], question["position"]
            )
            question_type = self._determine_question_type(
                question["question_text"], options
            )
            max_score = self._extract_score_from_text(question["score_text"])
            scoring_criteria = self._extract_scoring_criteria_from_html(
                text, question["question_number"], question["position"]
            )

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
            print(
                f"   ✅ 질문 {i + 1}: {question_type}, {max_score}점, {len(scoring_criteria)}개 기준"
            )

        return questions

    def _determine_question_type(
        self, question_text: str, options: List[Dict[str, Any]] = None
    ) -> str:
        """질문 유형 판단"""
        import re

        if options is None:
            options = []

        question_text = question_text.lower()

        # 1순위: Multiple Choice
        # 조건 A: 옵션 내에 괄호로 묶인 배점이 있는지 확인
        has_score_in_options = False
        if options:
            for option in options:
                option_text = option.get("description", "")
                if re.search(r"\(\d+(\.\d+)?점\)", option_text):
                    has_score_in_options = True
                    break

        # 조건 B: 질문 텍스트에 객관식 키워드가 있는지 확인
        has_mc_keyword = any(
            word in question_text
            for word in ["선택", "고르시오", "알맞은", "옳은", "틀린"]
        )

        if has_score_in_options or has_mc_keyword:
            return "multiple_choice"

        # 2순위: Essay
        if any(
            word in question_text for word in ["설명", "기술", "서술", "이유", "방법"]
        ):
            return "essay"

        # 3순위 및 Fallback: Checklist
        # '있는가', '하는가' 등의 키워드가 있거나, 위 조건에 모두 해당하지 않으면 checklist로 분류
        return "checklist"

    def _extract_score_from_text(self, score_text: str) -> float:
        """점수 텍스트에서 숫자 추출"""
        score_match = re.search(r"(\d+\.?\d*)", score_text)
        if score_match:
            try:
                return float(score_match.group(1))
            except ValueError:
                pass
        return 1.0

    def _extract_scoring_criteria_from_html(
        self, text: str, question_number: str, question_pos: int
    ) -> List[Dict[str, Any]]:
        """HTML에서 배점 기준 추출"""
        criteria = []
        search_text = text[question_pos : question_pos + 5000]

        scoring_patterns = [
            r"<td>\s*([①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳]\s*[^<]+?)\s*</td>\s*<td>\s*([^<]*?\d+\.?\d*점)\s*</td>",
            r"<td>\s*(\d+\.\s*[^<]+?)\s*</td>\s*<td>\s*([^<]*?\d+\.?\d*점)\s*</td>",
        ]

        excluded_keywords = ["증빙자료", "참고", "비고", "주의", "※", "근거", "출처"]

        for pattern in scoring_patterns:
            matches = re.findall(pattern, search_text, re.MULTILINE | re.DOTALL)
            for match in matches:
                criteria_text, score_text = match
                criteria_text = re.sub(r"\s+", " ", criteria_text.strip())
                score_text = score_text.strip()

                if any(keyword in criteria_text for keyword in excluded_keywords):
                    continue

                score_match = re.search(r"(\d+\.?\d*)", score_text)
                if score_match:
                    try:
                        score = float(score_match.group(1))
                        if len(criteria_text) > 3 and score >= 0:
                            criteria.append(
                                {
                                    "description": criteria_text,
                                    "score": score,
                                    "pattern_used": "html_table_criteria",
                                }
                            )
                    except ValueError:
                        continue

        # 점수 순으로 정렬
        criteria.sort(key=lambda x: x["score"], reverse=True)
        return criteria

    def _extract_options_from_html(
        self, text: str, question_number: str, question_pos: int
    ) -> List[Dict[str, Any]]:
        """HTML에서 보기 추출"""
        options = []
        search_text = text[question_pos : question_pos + 2000]

        option_patterns = [
            r"<td>([①②③④⑤⑥⑦⑧⑨⑩]\s*[^<]+?)</td>(?!<td>[^<]*?점</td>)",
        ]

        for pattern in option_patterns:
            matches = re.findall(pattern, search_text)
            for i, match in enumerate(matches):
                option_text = match.strip()
                if len(option_text) > 3:
                    options.append(
                        {
                            "option_id": f"option_{i + 1}",
                            "text": option_text,
                            "order": i + 1,
                        }
                    )

        return options

    def _extract_with_simple_parsing(self, text: str) -> List[Dict[str, Any]]:
        """간단한 텍스트 파싱 - LLM 실패시 fallback"""

        print("📝 텍스트에서 질문 번호 패턴 찾기...")

        # JSON 형태로 파싱된 경우 처리
        if '"content":{"html":' in text:
            try:
                # JSON에서 HTML 부분만 추출
                import json

                data = json.loads(text)
                html_content = data.get("content", {}).get("html", "")
                text = html_content
                print("✅ JSON에서 HTML 추출 완료")
            except:
                print("⚠️ JSON 파싱 실패, 원본 텍스트 사용")

        questions = []
        seen_question_numbers = set()  # 중복 방지용

        # 질문 번호와 질문 텍스트 추출 (더 유연한 패턴)
        question_patterns = [
            # HTML 테이블 패턴 (rowspan 포함)
            r'rowspan="(\d+)">(\d{2,8})</td><td>([^<]*?\?)[^<]*?</td><td>([^<]*?점)',
            # HTML 테이블 패턴 (일반)
            r">(\d{2,8})</td><td>([^<]*?\?)[^<]*?</td><td>([^<]*?점)",
            # 일반 텍스트 패턴
            r"(\d{2,8})[.\s]*([^?]*?\?)[^점]*?(\d+(?:\.\d+)?점)",
            # 더 유연한 패턴 (번호와 질문만)
            r"(\d{2,8})[.\s:]*([^?\n]*[가는인까나]?\?)",
        ]

        for i, pattern in enumerate(question_patterns):
            matches = re.findall(pattern, text, re.DOTALL)
            print(f"🔍 패턴 {i + 1}: {len(matches)}개 매칭")

            for match in matches:
                if len(match) == 4:  # rowspan 패턴
                    rowspan, qnum, qtext, score = match
                elif len(match) == 3:  # 일반 패턴
                    qnum, qtext, score = match
                    rowspan = "1"
                else:
                    continue

                # 텍스트 정리
                qnum = qnum.strip()
                qtext = re.sub(r"\s+", " ", qtext.strip())
                score = re.sub(r"[^\d.]", "", score)

                # 중복 체크
                if qnum in seen_question_numbers:
                    print(f"⚠️ 중복 질문 번호 건너뛰기: {qnum}")
                    continue

                # 최소 검증 조건
                if (
                    len(qtext) > 5
                    and "?" in qtext
                    and qnum.isdigit()
                    and qnum not in seen_question_numbers
                ):
                    # 해당 질문 주변에서 배점 기준들 찾기
                    scoring_criteria = self._extract_detailed_scoring(text, qnum, qtext)

                    # 배점 기준에서 최대 점수 계산 (기본값 포함)
                    if scoring_criteria:
                        max_score = max(
                            [c.get("score", 0.0) for c in scoring_criteria], default=2.0
                        )
                    else:
                        # 점수가 매치된 경우 사용, 없으면 기본값
                        try:
                            max_score = float(score) if score else 2.0
                        except:
                            max_score = 2.0

                    print(
                        f"📊 질문 {qnum}: 배점기준 {len(scoring_criteria)}개, 최대점수 {max_score}점"
                    )

                    questions.append(
                        {
                            "question_id": f"q_{qnum}",
                            "question_number": qnum,
                            "question_text": qtext,
                            "question_type": "evaluation",
                            "max_score": max_score,
                            "scoring_criteria": scoring_criteria,
                            "options": [],
                            "confidence": 0.7,
                            "context": f"질문 {len(questions) + 1}",
                            "raw_text": qtext,
                            "pattern_used": f"simple_parsing_pattern_{i + 1}",
                        }
                    )

                    seen_question_numbers.add(qnum)  # 중복 방지용 추가
                    print(f"📋 질문 추가: {qnum} - {qtext[:50]}...")

        print(f"📋 간단 파싱 결과: {len(questions)}개 질문")
        return questions

    def _extract_detailed_scoring(
        self, text: str, question_number: str, question_text: str
    ) -> List[Dict[str, Any]]:
        """질문 주변에서 상세 배점 기준 및 해설 추출"""

        # 질문 번호 주변 텍스트 추출 (더 넓은 범위)
        question_start = text.find(question_number)
        if question_start == -1:
            return [{"description": "기본 기준", "score": 2.0, "explanation": ""}]

        # 질문 주변 3000자 정도에서 배점 기준과 해설 찾기 (범위 확대)
        search_text = text[question_start : question_start + 3000]

        scoring_criteria = []

        # 1. ①②③④ 형태의 배점 기준들과 해설 함께 찾기
        criteria_patterns = [
            # HTML 테이블 형태에서 추출 (해설 포함)
            r"<td>([①②③④⑤⑥⑦⑧⑨⑩]\s*[^<]+?)</td><td>([^<]*?(\d+(?:\.\d+)?)점)[^<]*</td>(?:<td>([^<]*)</td>)?",
            # 일반 텍스트에서 추출 - 개선된 패턴
            r"([①②③④⑤⑥⑦⑧⑨⑩]\s*[^(]+?)\s*\((\d+(?:\.\d+)?)점\)",
            # 대안 패턴
            r"([①②③④⑤⑥⑦⑧⑨⑩])\s*([^(]+?)\s*\((\d+(?:\.\d+)?)점\)",
        ]

        for pattern_idx, pattern in enumerate(criteria_patterns):
            matches = re.findall(pattern, search_text, re.DOTALL)
            for match in matches:
                if len(match) >= 2:
                    if pattern_idx == 0:  # HTML 테이블 패턴
                        description = match[0].strip()
                        score_text = match[1]
                        score_num = match[2]
                        explanation = (
                            match[3].strip() if len(match) > 3 and match[3] else ""
                        )
                    elif pattern_idx == 1:  # 일반 텍스트 패턴 (① 포함)
                        description = match[0].strip()
                        score_num = match[1]
                        score_text = f"({score_num}점)"
                        explanation = ""
                    elif pattern_idx == 2:  # 대안 패턴 (① 분리)
                        description = f"{match[0]} {match[1]}".strip()
                        score_num = match[2]
                        score_text = f"({score_num}점)"
                        explanation = ""

                    # HTML 태그 제거
                    description = re.sub(r"<[^>]+>", "", description).strip()
                    if explanation:
                        explanation = re.sub(r"<[^>]+>", "", explanation).strip()

                    try:
                        score = float(score_num)
                        if len(description) > 5:
                            scoring_criteria.append(
                                {
                                    "description": description,
                                    "score": score,
                                    "explanation": explanation,
                                }
                            )
                            print(f"    ✅ 배점기준 발견: {description} ({score}점)")
                    except (ValueError, IndexError):
                        continue

        # 2. 평가기준 및 해설 섹션에서 추가 정보 찾기 (안전하게)
        try:
            explanation_section = self._extract_evaluation_explanation(
                search_text, question_number
            )

            # 3. 찾은 배점 기준에 해설 정보 보강
            if explanation_section:
                for criteria in scoring_criteria:
                    if not criteria.get("explanation"):
                        # 배점 기준과 관련된 해설 찾기
                        try:
                            related_explanation = self._find_related_explanation(
                                criteria["description"], explanation_section
                            )
                            if related_explanation:
                                criteria["explanation"] = related_explanation
                        except Exception as e:
                            print(f"    ⚠️ 해설 매칭 중 오류: {e}")
                            continue
        except Exception as e:
            print(f"    ⚠️ 해설 섹션 추출 중 오류: {e}")
            # 해설 추출 실패해도 기본 배점 기준은 사용

        # 중복 제거 (같은 점수와 설명을 가진 항목들)
        unique_criteria = []
        seen_items = set()

        for criteria in scoring_criteria:
            key = (criteria["score"], criteria["description"])
            if key not in seen_items:
                unique_criteria.append(criteria)
                seen_items.add(key)

        # 배점 기준을 점수 순으로 정렬 (높은 점수부터)
        unique_criteria.sort(key=lambda x: x["score"], reverse=True)
        scoring_criteria = unique_criteria

        # 기준이 없으면 기본값 제공
        if not scoring_criteria:
            scoring_criteria = [
                {
                    "description": "체계적이고 완전한 내용",
                    "score": 2.0,
                    "explanation": "요구사항을 모두 충족하는 완전한 내용",
                },
                {
                    "description": "부분적이고 기본적인 내용",
                    "score": 1.0,
                    "explanation": "요구사항을 부분적으로 충족하는 내용",
                },
                {
                    "description": "미흡하거나 관련 없는 내용",
                    "score": 0.0,
                    "explanation": "요구사항과 관련이 없거나 매우 미흡한 내용",
                },
            ]

        print(
            f"🎯 질문 {question_number}: {len(scoring_criteria)}개 배점 기준 추출 (해설 포함)"
        )
        for criteria in scoring_criteria:
            explanation_preview = (
                criteria.get("explanation", "")[:50] + "..."
                if len(criteria.get("explanation", "")) > 50
                else criteria.get("explanation", "")
            )
            print(
                f"  • {criteria['score']}점: {criteria['description'][:30]}... | 해설: {explanation_preview}"
            )

        return scoring_criteria

    def _extract_evaluation_explanation(self, text: str, question_number: str) -> str:
        """평가기준 및 해설 섹션 추출 (안전한 버전)"""

        try:
            if not text or not isinstance(text, str):
                return ""

            # 평가기준 및 해설 관련 키워드들
            explanation_keywords = [
                "평가기준 및 해설",
                "평가 기준 및 해설",
                "평가기준과 해설",
                "평가해설",
                "해설",
                "평가 방법",
                "평가 요령",
                "채점 기준",
                "평가 참고사항",
            ]

            explanation_text = ""

            for keyword in explanation_keywords:
                try:
                    # 키워드 이후의 텍스트 추출
                    keyword_pos = text.find(keyword)
                    if keyword_pos != -1:
                        # 키워드 이후 1000자 정도 추출
                        start_pos = keyword_pos
                        end_pos = min(keyword_pos + 1000, len(text))
                        section_text = text[start_pos:end_pos]

                        # 다음 질문 번호나 섹션까지만 추출
                        next_section_patterns = [
                            r"\n\s*\d+\.",  # 다음 질문 번호
                            r"증빙자료",
                            r"참고",
                            r"【.*?】",
                            r"<table",
                            r"</tbody>",
                        ]

                        for pattern in next_section_patterns:
                            try:
                                match = re.search(pattern, section_text)
                                if match:
                                    section_text = section_text[: match.start()]
                                    break
                            except Exception:
                                continue

                        if len(section_text.strip()) > 20:
                            explanation_text = section_text.strip()
                            break
                except Exception:
                    continue

            return explanation_text

        except Exception as e:
            print(f"    ⚠️ 해설 추출 중 예외 발생: {e}")
            return ""

    def _find_related_explanation(
        self, criteria_description: str, explanation_section: str
    ) -> str:
        """배점 기준과 관련된 해설 찾기 (안전한 버전)"""

        try:
            if not explanation_section or not criteria_description:
                return ""

            if not isinstance(explanation_section, str) or not isinstance(
                criteria_description, str
            ):
                return ""

            # 배점 기준의 핵심 키워드 추출
            try:
                criteria_keywords = re.findall(r"[가-힣]{2,}", criteria_description)
                criteria_keywords = [
                    kw
                    for kw in criteria_keywords
                    if kw not in ["있는", "없는", "되는", "하는", "인가", "는가"]
                ]
            except Exception:
                return ""

            if not criteria_keywords:
                return ""

            # 해설에서 관련 문장 찾기
            try:
                sentences = re.split(r"[.。\n]", explanation_section)
                best_sentence = ""
                max_match_count = 0

                for sentence in sentences:
                    try:
                        if len(sentence.strip()) < 10:
                            continue

                        match_count = 0
                        for keyword in criteria_keywords:
                            if keyword in sentence:
                                match_count += 1

                        if match_count > max_match_count:
                            max_match_count = match_count
                            best_sentence = sentence.strip()
                    except Exception:
                        continue

                return best_sentence if max_match_count > 0 else ""
            except Exception:
                return ""

        except Exception as e:
            print(f"    ⚠️ 관련 해설 찾기 중 예외 발생: {e}")
            return ""

    def _smart_text_truncate(self, text: str, max_length: int) -> str:
        """스마트한 텍스트 분할 - 테이블과 질문 구조를 보존"""

        if len(text) <= max_length:
            return text

        # 1. JSON 구조에서 HTML 부분만 추출
        if '"content":{"html":' in text:
            try:
                import json

                data = json.loads(text)
                html_content = data.get("content", {}).get("html", "")
                if html_content and len(html_content) <= max_length:
                    return text  # 원본 JSON 구조 유지
                text = html_content  # HTML만 사용
            except:
                pass

        # 2. 테이블 경계에서 자르기 시도
        table_endings = [
            "</tbody></table>",
            "</table>",
            "</tr>",
            "증빙자료",
            "참고",
            "【 평가기준 및 해설 】",
        ]

        # max_length 근처에서 테이블 경계 찾기
        search_start = max(0, max_length - 1000)
        search_end = min(len(text), max_length + 500)
        search_text = text[search_start:search_end]

        best_cut = max_length
        for ending in table_endings:
            pos = search_text.find(ending)
            if pos != -1:
                actual_pos = search_start + pos + len(ending)
                if actual_pos > max_length * 0.8:  # 최소 80% 이상은 포함
                    best_cut = actual_pos
                    break

        # 3. 잘린 부분에서 완전한 테이블 확인
        truncated = text[:best_cut]

        # 4. 불완전한 테이블 태그 정리
        if "<table" in truncated and truncated.count("<table") > truncated.count(
            "</table>"
        ):
            # 열린 테이블이 있으면 마지막 완전한 테이블까지만 포함
            last_complete_table = truncated.rfind("</table>")
            if last_complete_table > max_length * 0.7:
                truncated = truncated[: last_complete_table + 8]  # '</table>' 포함

        print(f"📊 스마트 분할: {len(text)} → {len(truncated)} 문자 (질문 구조 보존)")
        return truncated

    def _extract_json_from_response(self, response: str) -> str:
        """LLM 응답에서 JSON을 정확하게 추출"""

        # 방법 1: ```json ``` 블록에서 추출
        json_block_match = re.search(r"```json\s*(\{.*?\})\s*```", response, re.DOTALL)
        if json_block_match:
            print("📄 JSON 블록에서 추출")
            return json_block_match.group(1).strip()

        # 방법 2: "questions"를 포함하는 가장 큰 JSON 객체 찾기
        json_objects = []
        brace_count = 0
        start_pos = -1

        for i, char in enumerate(response):
            if char == "{":
                if brace_count == 0:
                    start_pos = i
                brace_count += 1
            elif char == "}":
                brace_count -= 1
                if brace_count == 0 and start_pos != -1:
                    json_candidate = response[start_pos : i + 1]
                    if '"questions"' in json_candidate:
                        json_objects.append(json_candidate)

        # 가장 긴 JSON 객체 선택
        if json_objects:
            best_json = max(json_objects, key=len)
            print(f"📄 균형잡힌 중괄호에서 추출 (길이: {len(best_json)})")
            return best_json.strip()

        # 방법 3: 단순 정규식 (기존 방법)
        simple_match = re.search(
            r'\{[^{}]*"questions"[^{}]*\[[^\]]*\][^{}]*\}', response, re.DOTALL
        )
        if simple_match:
            print("📄 단순 패턴에서 추출")
            return simple_match.group().strip()

        # 방법 4: 더 관대한 정규식
        relaxed_match = re.search(r'\{.*?"questions".*?\}', response, re.DOTALL)
        if relaxed_match:
            print("📄 관대한 패턴에서 추출")
            return relaxed_match.group().strip()

        print("❌ JSON 추출 실패")
        return ""

    def _validate_and_deduplicate_questions(
        self, questions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """질문 검증 및 중복 제거"""

        validated = []
        seen_questions = set()
        seen_numbers = set()

        for q in questions:
            question_text = q.get("question_text", "").strip()
            question_number = q.get("question_number", "").strip()

            # 기본 검증
            if not question_text or not question_number:
                print(f"⚠️ 빈 질문 또는 번호 제외: {question_text[:30]}...")
                continue

            # 질문 번호 형식 검증 (2자리 이상 숫자면 허용)
            if not question_number.isdigit() or len(question_number) < 2:
                print(f"⚠️ 잘못된 질문 번호 형식 제외: {question_number}")
                continue

            # 물음표 포함 검증 (특히 "가?"로 끝나는 패턴)
            if "?" not in question_text:
                print(f"⚠️ 물음표 없는 텍스트 제외: {question_text[:30]}...")
                continue

            # 한국어 질문 패턴 검증 ("가?", "는가?", "인가?", "까?" 등)
            korean_question_patterns = [
                r"가\?$",  # "~가?"
                r"는가\?$",  # "~는가?"
                r"인가\?$",  # "~인가?"
                r"까\?$",  # "~까?"
                r"나\?$",  # "~나?"
                r"었는가\?$",  # "~었는가?"
                r"았는가\?$",  # "~았는가?"
            ]

            is_korean_question = any(
                re.search(pattern, question_text)
                for pattern in korean_question_patterns
            )
            if not is_korean_question:
                print(f"⚠️ 한국어 질문 패턴이 아닌 텍스트 제외: {question_text[:30]}...")
                continue

            # 설명문/서술문 제외 (질문이 아닌 것들)
            description_patterns = [
                r"개정·시행",
                r"준용하여",
                r"작성된",
                r"규정",
                r"조항",
                r"내용",
                r"기준",
                r"방법",
                r"표준매뉴얼",
                r"시행된",
                r"명시된",
                r"포함된",
                r"구축된",
                r"운영된",
                r"설치된",
            ]

            is_description = any(
                re.search(pattern, question_text) for pattern in description_patterns
            )
            if is_description:
                print(f"⚠️ 설명문/서술문 제외: {question_text[:30]}...")
                continue

            # 최소 길이 검증
            if len(question_text) < 10:
                print(f"⚠️ 너무 짧은 질문 제외: {question_text}")
                continue

            # 중복 제거 (질문 번호 기준)
            if question_number in seen_numbers:
                print(f"⚠️ 중복 질문 번호 제외: {question_number}")
                continue

            # 중복 제거 (질문 텍스트 기준 - 유사도)
            normalized_text = re.sub(r"\s+", " ", question_text.lower())
            if normalized_text in seen_questions:
                print(f"⚠️ 중복 질문 텍스트 제외: {question_text[:30]}...")
                continue

            # 배점 기준 텍스트 제외 (①②③④ 시작하는 것들)
            if re.match(r"^[①②③④⑤⑥⑦⑧⑨⑩]", question_text):
                print(f"⚠️ 배점 기준 텍스트 제외: {question_text[:30]}...")
                continue

            # 검증 통과
            seen_numbers.add(question_number)
            seen_questions.add(normalized_text)
            validated.append(q)
            print(f"✅ 검증 통과: {question_number} - {question_text[:50]}...")

        print(f"🔍 검증 결과: {len(questions)}개 입력 → {len(validated)}개 유효")
        return validated


# 전역 질문 추출 서비스 인스턴스
question_extractor = QuestionExtractorService()
