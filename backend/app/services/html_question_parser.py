"""
HTML 기반 질문 추출 서비스
Upstage API HTML 응답에서 직접 질문, 배점, 문항 추출
"""

import re
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup


class HTMLQuestionParser:
    """HTML에서 질문을 직접 추출하는 파서"""

    def __init__(self):
        self.korean_question_patterns = [
            r"가\?$",  # "~가?"
            r"는가\?$",  # "~는가?"
            r"인가\?$",  # "~인가?"
            r"까\?$",  # "~까?"
            r"나\?$",  # "~나?"
            r"었는가\?$",  # "~었는가?"
            r"았는가\?$",  # "~았는가?"
            r"는지\?$",  # "~는지?"
            r"할까\?$",  # "~할까?"
        ]

    def extract_questions(self, html_content: str) -> List[Dict[str, Any]]:
        """HTML에서 질문 추출"""

        print("🎯 HTML 파싱 기반 질문 추출 시작")
        print("=" * 60)

        try:
            soup = BeautifulSoup(html_content, "html.parser")

            # 다양한 방법으로 질문 추출 시도
            questions = []

            # 방법 1: 테이블 기반 추출
            table_questions = self._extract_from_tables(soup)
            questions.extend(table_questions)

            # 방법 2: 리스트 기반 추출
            if not questions:
                list_questions = self._extract_from_lists(soup)
                questions.extend(list_questions)

            # 방법 3: 패턴 기반 텍스트 추출
            if not questions:
                text_questions = self._extract_from_text_patterns(html_content)
                questions.extend(text_questions)

            # 질문 검증 및 중복 제거
            validated_questions = self._validate_questions(questions)

            print(f"✅ HTML 파싱으로 {len(validated_questions)}개 질문 추출 완료!")
            return validated_questions

        except Exception as e:
            print(f"❌ HTML 파싱 오류: {e}")
            return []

    def _extract_from_tables(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """테이블에서 질문 추출"""
        questions = []
        tables = soup.find_all("table")

        print(f"📊 테이블 {len(tables)}개 발견")

        for table_idx, table in enumerate(tables):
            print(f"📊 테이블 {table_idx + 1} 분석 중...")

            rows = table.find_all("tr")
            for row_idx, row in enumerate(rows):
                cells = row.find_all(["td", "th"])

                if len(cells) >= 1:  # 최소 1개 컬럼도 허용
                    row_text = " ".join([cell.get_text(strip=True) for cell in cells])

                    # 🔍 디버깅: 모든 행 텍스트 출력
                    print(f"  행 {row_idx}: {row_text[:100]}...")

                    # 질문 번호 찾기
                    question_number = self._extract_question_number(row_text)
                    if not question_number:
                        print(f"    ❌ 질문번호 없음")
                        continue

                    print(f"    ✅ 질문번호 발견: {question_number}")

                    # 질문 텍스트 찾기
                    question_text = self._extract_question_text(row_text)
                    if not question_text:
                        print(f"    ❌ 질문텍스트 없음")
                        continue

                    print(f"    ✅ 질문텍스트 발견: {question_text[:50]}...")

                    # 배점 찾기
                    max_score = self._extract_max_score(row_text)

                    # 배점 기준 찾기
                    scoring_criteria = self._extract_scoring_criteria(row_text, row)

                    question = {
                        "question_number": question_number,
                        "question_text": question_text,
                        "max_score": max_score,
                        "scoring_criteria": scoring_criteria,
                        "options": [],
                        "source": f"table_{table_idx}_row_{row_idx}",
                    }

                    questions.append(question)
                    print(
                        f"✅ 테이블에서 질문 발견: {question_number} - {question_text[:30]}..."
                    )

        return questions

    def _extract_from_lists(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """리스트에서 질문 추출"""
        questions = []

        # ul, ol, div 등에서 질문 찾기
        list_elements = soup.find_all(["ul", "ol", "div"])

        print(f"📝 리스트 요소 {len(list_elements)}개 분석 중...")

        for list_elem in list_elements:
            items = list_elem.find_all(["li", "p", "div"])

            for item in items:
                text = item.get_text(strip=True)

                # 질문 패턴 확인
                if self._is_korean_question(text):
                    question_number = self._extract_question_number(text)
                    if question_number:
                        question = {
                            "question_number": question_number,
                            "question_text": self._extract_question_text(text),
                            "max_score": self._extract_max_score(text),
                            "scoring_criteria": [],
                            "options": [],
                            "source": "list_extraction",
                        }
                        questions.append(question)
                        print(f"✅ 리스트에서 질문 발견: {question_number}")

        return questions

    def _extract_from_text_patterns(self, html_content: str) -> List[Dict[str, Any]]:
        """정규식 패턴으로 텍스트에서 질문 추출"""
        questions = []

        print("🔍 텍스트 패턴 분석 중...")

        # HTML 태그 제거
        text = re.sub(r"<[^>]+>", " ", html_content)
        text = re.sub(r"\s+", " ", text)

        # 질문 패턴: 숫자 + 질문내용 + 물음표
        pattern = (
            r"(\d{4,6})\s*([^?]*?(?:가|는가|인가|까|나|었는가|았는가|는지|할까)\?)"
        )

        matches = re.finditer(pattern, text, re.MULTILINE)

        for match in matches:
            question_number = match.group(1)
            question_text = match.group(2).strip()

            if self._is_valid_question_text(question_text):
                question = {
                    "question_number": question_number,
                    "question_text": question_text,
                    "max_score": 2.0,  # 기본값
                    "scoring_criteria": [],
                    "options": [],
                    "source": "pattern_extraction",
                }
                questions.append(question)
                print(
                    f"✅ 패턴에서 질문 발견: {question_number} - {question_text[:30]}..."
                )

        return questions

    def _extract_question_number(self, text: str) -> Optional[str]:
        """질문 번호 추출"""
        match = re.search(r"\b(\d{4,6})\b", text)
        return match.group(1) if match else None

    def _extract_question_text(self, text: str) -> Optional[str]:
        """질문 텍스트 추출"""
        print(f"      🔍 질문텍스트 추출 시도: {text[:80]}...")

        # 질문 번호 제거 후 질문 텍스트 추출
        cleaned_text = re.sub(r"^\d{4,6}\s*", "", text)
        print(f"      🔍 번호 제거 후: {cleaned_text[:80]}...")

        # 한국어 질문 패턴 찾기
        for pattern_idx, pattern in enumerate(self.korean_question_patterns):
            # 더 유연한 패턴 매칭
            flexible_pattern = r"([^?]*?" + pattern.replace("$", "") + r")"
            match = re.search(flexible_pattern, cleaned_text)
            if match:
                question_text = match.group(1).strip()
                print(f"      ✅ 패턴 {pattern_idx + 1} 매칭: {question_text[:50]}...")

                if self._is_valid_question_text(question_text):
                    print(f"      ✅ 유효성 검증 통과")
                    return question_text
                else:
                    print(f"      ❌ 유효성 검증 실패")

        # 간단한 물음표 패턴도 시도
        simple_match = re.search(r"([^?]+\?)", cleaned_text)
        if simple_match:
            question_text = simple_match.group(1).strip()
            print(f"      🔄 간단 패턴 시도: {question_text[:50]}...")
            if self._is_valid_question_text(question_text):
                print(f"      ✅ 간단 패턴 성공")
                return question_text

        print(f"      ❌ 모든 패턴 실패")
        return None

    def _extract_max_score(self, text: str) -> float:
        """최대 배점 추출"""
        # 점수 패턴 찾기: "2점", "2.0점", "2.5점" 등
        score_patterns = [
            r"(\d+\.?\d*)\s*점",
            r"(\d+\.?\d*)\s*배점",
            r"최대\s*(\d+\.?\d*)",
            r"만점\s*(\d+\.?\d*)",
        ]

        for pattern in score_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    continue

        return 2.0  # 기본값

    def _extract_scoring_criteria(
        self, text: str, row_element=None
    ) -> List[Dict[str, Any]]:
        """배점 기준 추출"""
        criteria = []

        # ①②③④ 패턴으로 배점 기준 찾기
        criteria_pattern = r"([①②③④⑤⑥⑦⑧⑨⑩])\s*([^①②③④⑤⑥⑦⑧⑨⑩]*?)(?=\s*[①②③④⑤⑥⑦⑧⑨⑩]|$)"

        matches = re.finditer(criteria_pattern, text)

        for match in matches:
            criterion_text = match.group(2).strip()
            if criterion_text and len(criterion_text) > 5:
                # 배점 추출
                score = self._extract_score_from_criterion(criterion_text)

                criteria.append(
                    {
                        "description": f"{match.group(1)} {criterion_text}",
                        "score": score,
                    }
                )

        # 점수 순으로 정렬 (높은 점수부터)
        criteria.sort(key=lambda x: x["score"], reverse=True)

        return criteria

    def _extract_score_from_criterion(self, criterion_text: str) -> float:
        """배점 기준에서 점수 추출"""
        # 점수 패턴
        score_match = re.search(r"(\d+\.?\d*)\s*점", criterion_text)
        if score_match:
            return float(score_match.group(1))

        # 기본 점수 배정 (완전일치=2, 부분일치=1, 미흡=0.5, 없음=0)
        if re.search(r"(완전|충족|존재|있다|운영)", criterion_text):
            return 2.0
        elif re.search(r"(부분|일부|제한)", criterion_text):
            return 1.0
        elif re.search(r"(미흡|부족|불충분)", criterion_text):
            return 0.5
        elif re.search(r"(없다|미운영|미설치)", criterion_text):
            return 0.0

        return 1.0  # 기본값

    def _is_korean_question(self, text: str) -> bool:
        """한국어 질문인지 확인"""
        return any(
            re.search(pattern, text) for pattern in self.korean_question_patterns
        )

    def _is_valid_question_text(self, text: str) -> bool:
        """유효한 질문 텍스트인지 확인"""
        print(f"        🔍 유효성 검증: {text[:50]}...")

        if not text or len(text) < 3:  # 최소 길이 완화 (5 → 3)
            print(f"        ❌ 너무 짧음: {len(text)}자")
            return False

        # 물음표 확인
        if "?" not in text:
            print(f"        ❌ 물음표 없음")
            return False

        # 한국어 질문 패턴 확인 (더 관대하게)
        if not self._is_korean_question(text):
            print(f"        ❌ 한국어 질문 패턴 없음")
            return False

        # 설명문/서술문 제외 (패턴 축소)
        invalid_patterns = [r"개정·시행", r"표준매뉴얼", r"시행된"]

        for pattern in invalid_patterns:
            if re.search(pattern, text):
                print(f"        ❌ 설명문 패턴 발견: {pattern}")
                return False

        print(f"        ✅ 유효성 검증 통과")
        return True

    def _validate_questions(
        self, questions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """질문 검증 및 중복 제거"""
        validated = []
        seen_numbers = set()
        seen_texts = set()

        print(f"🔍 질문 검증 시작: {len(questions)}개 → ", end="")

        for q in questions:
            question_number = q.get("question_number", "")
            question_text = q.get("question_text", "")

            # 기본 검증
            if not question_number or not question_text:
                continue

            # 중복 제거
            if question_number in seen_numbers:
                continue

            normalized_text = re.sub(r"\s+", " ", question_text.lower())
            if normalized_text in seen_texts:
                continue

            # 유효성 검증
            if not self._is_valid_question_text(question_text):
                continue

            seen_numbers.add(question_number)
            seen_texts.add(normalized_text)
            validated.append(q)

            print(f"✅ {question_number} - {question_text[:30]}...")

        print(f"{len(validated)}개 완료")
        return validated


# 전역 HTML 질문 파서 인스턴스
html_question_parser = HTMLQuestionParser()
