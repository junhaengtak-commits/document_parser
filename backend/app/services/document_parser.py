"""Document parsing service using Upstage Document Parse API."""

import httpx
import re
from pathlib import Path
from typing import Optional

from ..models.question import Question
from ..config.settings import settings


class DocumentParserService:
    """Service for parsing documents using Upstage Document Parse API."""

    def __init__(self):
        self.korean_numbers = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨", "⑩"]
        self.response_file_path = Path("upstage_api_response.txt")
        self.use_cache_only = settings.USE_UPSTAGE_CACHE_ONLY
        self.default_separator = "\n\n--- NEW RESPONSE ---\n\n"
        self.doc_type_separators = {
            "evaluation": "\n\n=== EVALUATION DOCUMENT RESPONSE ===\n\n",
            "company": "\n\n=== COMPANY PROFILE DOCUMENT RESPONSE ===\n\n",
        }

    def _normalize_doc_type(self, doc_type: str | None) -> Optional[str]:
        if not doc_type:
            return None
        normalized = doc_type.strip().lower()
        if normalized in self.doc_type_separators:
            return normalized
        return None

    def _get_separator(self, doc_type: str | None) -> str:
        normalized = self._normalize_doc_type(doc_type)
        if normalized:
            return self.doc_type_separators[normalized]
        return self.default_separator

    def _load_cached_response(self, doc_type: str) -> Optional[str]:
        normalized = self._normalize_doc_type(doc_type)
        if not normalized:
            return None

        if not self.response_file_path.exists():
            print("[cache] upstage_api_response.txt 파일을 찾지 못했습니다.")
            return None

        try:
            raw_content = self.response_file_path.read_text(encoding="utf-8")
        except Exception as e:
            print(f"[cache] 파일 읽기 오류 발생: {e}")
            return None

        if not raw_content.strip():
            return None

        # --- 새 임시 포맷: 첫 줄=평가기준, 나머지=회사실적 ---
        lines = raw_content.splitlines()
        if lines:
            evaluation_doc = lines[0].strip()
            company_doc = "\n".join(lines[1:]).strip() if len(lines) > 1 else ""

            if normalized == "evaluation" and evaluation_doc:
                print(
                    f"[cache] evaluation 문서를 임시 포맷에서 로드했습니다. (길이: {len(evaluation_doc)})"
                )
                return evaluation_doc
            if normalized == "company" and company_doc:
                print(
                    f"[cache] company 문서를 임시 포맷에서 로드했습니다. (길이: {len(company_doc)})"
                )
                return company_doc
        # --- 기존 구분자 방식 fallback ---

        cleaned_content = raw_content.replace(self.default_separator, "")
        pattern = re.compile(
            r"=== (EVALUATION DOCUMENT RESPONSE|COMPANY PROFILE DOCUMENT RESPONSE) ==="
        )
        parts = pattern.split(cleaned_content)

        if len(parts) <= 1:
            content = cleaned_content.strip()
            return content if content else None

        sections: dict[str, list[str]] = {"evaluation": [], "company": []}
        labels_and_sections = parts[1:]

        for label, section in zip(labels_and_sections[::2], labels_and_sections[1::2]):
            key = "evaluation" if "EVALUATION" in label else "company"
            normalized_section = section.lstrip("").rstrip()
            if normalized_section:
                sections[key].append(normalized_section)

        selected_sections = sections.get(normalized, [])
        if not selected_sections:
            return None

        cached_response = selected_sections[-1]
        print(
            f"[cache] {normalized} 문서를 캐시에서 로드했습니다. (길이: {len(cached_response)})"
        )
        return cached_response

    async def parse_document(
        self,
        file_content: bytes,
        file_name: str,
        extract_html: bool = False,
        doc_type: str | None = None,
    ) -> tuple[str, bool]:
        """
        Parse document using Upstage Document Parse API.

        Args:
            file_content: Binary content of the file
            file_name: Name of the file
            extract_html: If True, extract HTML content from JSON response

        Returns:
            Tuple of (parsed_text, success_flag)
        """
        normalized_doc_type = self._normalize_doc_type(doc_type)

        if self.use_cache_only:
            if normalized_doc_type:
                cached_response = self._load_cached_response(normalized_doc_type)
                if cached_response:
                    return cached_response, True
                print(
                    f"[cache] {normalized_doc_type} 문서 캐시를 찾지 못했습니다. Upstage API를 호출합니다."
                )
            else:
                print(
                    "[cache] 캐시 모드지만 문서 유형이 지정되지 않아 Upstage API를 호출합니다."
                )

        # 텍스트 파일인 경우 직접 처리 (Upstage는 PDF/DOCX만 지원)
        if file_name.endswith(".txt"):
            try:
                text = file_content.decode("utf-8")
                print(f"✅ 텍스트 파일 직접 읽기 성공: {len(text)}자")
                return text, True
            except UnicodeDecodeError as e:
                print(f"❌ 텍스트 파일 디코딩 실패: {e}")
                return "", False

        # PDF/DOCX 파일인 경우 Upstage API 사용
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                # 파일 확장자에 따라 MIME 타입 결정
                if file_name.endswith(".pdf"):
                    content_type = "application/pdf"
                elif file_name.endswith(".docx"):
                    content_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                else:
                    content_type = "application/octet-stream"

                files = {"document": (file_name, file_content, content_type)}
                headers = {"Authorization": f"Bearer {settings.UPSTAGE_API_KEY}"}

                print(f"🌐 Upstage API 호출 중: {file_name} ({content_type})")
                response = await client.post(
                    "https://api.upstage.ai/v1/document-ai/document-parse",
                    files=files,
                    headers=headers,
                )

                if response.status_code == 200:
                    print(f"✅ Upstage API 성공: {len(response.text)}자")

                    # 🔍 Upstage API 응답 구조 확인 (처음 1000자)
                    print("🔍 Upstage API 응답 샘플:")
                    print("-" * 50)
                    print(response.text[:1000])
                    print("-" * 50)

                    # API 응답을 txt 파일로 저장
                    try:
                        seperator = "\n\n--- NEW RESPONSE ---\n\n"
                        if doc_type == "evaluation":
                            seperator = "\n\n=== EVALUATION DOCUMENT RESPONSE ===\n\n"
                        elif doc_type == "company":
                            seperator = (
                                "\n\n=== COMPANY PROFILE DOCUMENT RESPONSE ===\n\n"
                            )
                        with open(
                            "upstage_api_response.txt", "a", encoding="utf-8"
                        ) as f:
                            f.write(seperator)
                            f.write(response.text)
                        print(
                            f"📄 Upstage API 응답이 upstage_api_response.txt 파일에 추가되었습니다. (구분: {doc_type})"
                        )
                    except Exception as e:
                        print(f"🔥 파일 저장 중 오류 발생: {e}")

                    # 📄 HTML 추출 옵션
                    if extract_html:
                        try:
                            import json

                            response_data = json.loads(response.text)
                            html_content = response_data.get("content", {}).get(
                                "html", ""
                            )
                            if html_content:
                                print(
                                    f"🎯 HTML 콘텐츠 추출 성공: {len(html_content)}자"
                                )
                                return html_content, True
                            else:
                                print("⚠️ HTML 콘텐츠를 찾을 수 없어 전체 응답 반환")
                                return response.text, True
                        except json.JSONDecodeError as e:
                            print(f"⚠️ JSON 파싱 실패, 전체 응답 반환: {e}")
                            return response.text, True

                    return response.text, True
                else:
                    print(
                        f"❌ Upstage API 실패: {response.status_code} - {response.text}"
                    )
                    return "", False

        except Exception as e:
            print(f"❌ API 호출 오류: {e}")
            return "", False

    async def extract_questions_from_text(self, text: str) -> list[Question]:
        """
        Extract questions and scoring criteria from parsed text using modern extraction.

        Args:
            text: Parsed text from document (Upstage JSON response)

        Returns:
            List of extracted questions
        """
        # question_extractor와 동일한 로직 사용
        from .question_extractor import question_extractor_service

        print("🔄 document_parser에서 question_extractor 사용")
        extracted_questions = await question_extractor_service.extract_questions(text)

        # Dict 형태를 Question 모델로 변환
        questions = []
        for q_dict in extracted_questions:
            try:
                question = Question(
                    question_id=q_dict.get("question_id", ""),
                    question_number=q_dict.get("question_number", ""),
                    question_text=q_dict.get("question_text", ""),
                    question_type=q_dict.get("question_type", "evaluation"),
                    scoring_criteria=[],  # 별도 처리 필요시
                    max_score=q_dict.get("max_score", 0.0),
                    confidence=q_dict.get("confidence", 0.8),
                    context=q_dict.get("context", ""),
                    raw_text=q_dict.get("raw_text", ""),
                    pattern_used=q_dict.get("pattern_used", "modern_extraction"),
                )
                questions.append(question)
                print(
                    f"✅ 질문 변환: {question.question_number} - {question.question_text[:50]}..."
                )
            except Exception as e:
                print(f"⚠️ 질문 변환 실패: {e}")
                continue

        print(f"📊 최종 변환된 질문 수: {len(questions)}개")
        return questions
