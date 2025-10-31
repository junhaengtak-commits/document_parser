"""
LLM 서비스 모듈
Ollama LLM 호출 및 관련 기능을 담당
"""

import httpx
import asyncio
from typing import Optional, Tuple
from app.config.settings import settings


class LLMService:
    """LLM 서비스 클래스"""

    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.timeout = settings.OLLAMA_TIMEOUT

    async def check_connection(self) -> bool:
        """LLM 서버 연결 확인"""
        try:
            print(f"    🔍 LLM 서버 연결 확인: {self.base_url}")
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                print(f"    📡 연결 응답: {response.status_code}")
                if response.status_code == 200:
                    print(f"    ✅ LLM 서버 연결 성공")
                    return True
                else:
                    print(
                        f"    ❌ LLM 서버 연결 실패: {response.status_code} - {response.text}"
                    )
                    return False
        except Exception as e:
            print(f"    ❌ LLM 서버 연결 오류: {e}")
            return False

    async def generate_response(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        timeout: Optional[float] = None,
        max_retries: int = 3,
    ) -> str:
        """LLM 응답 생성 (재시도 로직 포함)"""
        timeout = timeout or self.timeout

        for attempt in range(max_retries):
            try:
                print(f"    🔄 LLM 호출 시도 {attempt + 1}/{max_retries}")

                # 연결 확인
                if not await self.check_connection():
                    raise Exception(f"LLM 서버 연결 실패: {self.base_url}")

                # 시스템 메시지 추가
                full_prompt = prompt
                if system_message:
                    full_prompt = f"{system_message}\n\n{prompt}"

                async with httpx.AsyncClient(timeout=timeout) as client:
                    response = await client.post(
                        f"{self.base_url}/api/generate",
                        json={
                            "model": self.model,
                            "prompt": full_prompt,
                            "stream": False,
                            "options": {
                                "temperature": 0.1,  # 일관성을 위해 낮은 temperature
                                "top_p": 0.9,
                            },
                        },
                    )

                    if response.status_code == 200:
                        result = response.json()
                        print(f"    ✅ LLM 호출 성공 (시도 {attempt + 1})")
                        return result.get("response", "")
                    else:
                        print(
                            f"    ❌ LLM API 오류 (시도 {attempt + 1}): {response.status_code} - {response.text}"
                        )
                        if attempt == max_retries - 1:  # 마지막 시도
                            raise Exception(
                                f"Ollama API 오류: {response.status_code} - {response.text}"
                            )
                        else:
                            await asyncio.sleep(1)  # 1초 대기 후 재시도
                            continue

            except asyncio.TimeoutError:
                print(f"    ⏰ LLM 응답 시간 초과 (시도 {attempt + 1})")
                if attempt == max_retries - 1:  # 마지막 시도
                    raise Exception(f"LLM 응답 시간 초과 ({timeout}초)")
                else:
                    await asyncio.sleep(1)  # 1초 대기 후 재시도
                    continue
            except Exception as e:
                print(f"    ❌ LLM 호출 실패 (시도 {attempt + 1}): {e}")
                if attempt == max_retries - 1:  # 마지막 시도
                    print(f"    🔍 상세 오류 정보:")
                    print(f"      - 오류 타입: {type(e).__name__}")
                    print(f"      - 오류 메시지: {str(e)}")
                    print(f"      - LLM 서버: {self.base_url}")
                    print(f"      - 모델: {self.model}")
                    print(f"      - 타임아웃: {timeout}초")
                    raise Exception(f"LLM 호출 실패: {e}")
                else:
                    await asyncio.sleep(1)  # 1초 대기 후 재시도
                    continue

    async def calculate_score(
        self, text: str, question: str, scoring_criteria: list
    ) -> float:
        """LLM 기반 배점 계산"""
        if not scoring_criteria:
            return 0.0

        # 배점 기준을 텍스트로 변환
        criteria_text = ""
        for i, criteria in enumerate(scoring_criteria):
            criteria_text += (
                f"{i + 1}. {criteria['description']} ({criteria['score']}점)\n"
            )

        prompt = f"""
질문: {question}

텍스트: {text}

배점 기준:
{criteria_text}

위 텍스트를 분석하여 가장 적합한 점수를 선택하세요.
- 텍스트에 관련 내용이 없으면 0점
- 배점 기준과 정확히 비교하여 점수 선택

다음 형식으로 답변:
점수: [점수]
"""

        try:
            print(f"    🤖 LLM으로 배점 분석 중...")
            llm_response = await self.generate_response(prompt)
            print(f"    LLM 응답: {llm_response}...")  # 디버깅용 출력 [:100]

            # LLM 응답에서 점수 추출
            import re

            score_match = re.search(r"점수:\s*(\d+\.?\d*)", llm_response)
            if score_match:
                score = float(score_match.group(1))

                # 점수 검증: 최대 점수 제한
                max_possible_score = (
                    max([criteria["score"] for criteria in scoring_criteria])
                    if scoring_criteria
                    else 0
                )
                if score > max_possible_score:
                    print(
                        f"    ⚠️ LLM 점수({score})가 최대 점수({max_possible_score})를 초과하여 제한"
                    )
                    score = max_possible_score

                # 배점 기준에 있는 점수인지 확인
                valid_scores = [criteria["score"] for criteria in scoring_criteria]
                if score not in valid_scores:
                    # 가장 가까운 유효한 점수로 조정
                    closest_score = min(valid_scores, key=lambda x: abs(x - score))
                    print(
                        f"    ⚠️ 점수({score})가 유효하지 않아 가장 가까운 점수({closest_score})로 조정"
                    )
                    score = closest_score

                print(f"    🎯 LLM 분석 결과: {score}점 (최대: {max_possible_score}점)")
                return score
            else:
                print(f"    ⚠️ LLM 응답에서 점수를 찾을 수 없음")
                return 0.0

        except Exception as e:
            print(f"    ❌ LLM 분석 오류: {e}")
            return 0.0

    def _load_temp_documents(self) -> Tuple[Optional[str], Optional[str]]:
        """임시 파일에서 평가기준과 회사실적 문서를 분리해 로드"""
        try:
            with open("upstage_api_response.txt", "r", encoding="utf-8") as f:
                lines = f.read().splitlines()
        except FileNotFoundError:
            print("🔥 [임시] upstage_api_response.txt 파일을 찾을 수 없습니다.")
            return None, None
        except Exception as e:
            print(f"🔥 [임시] upstage_api_response.txt 파일 로드 실패: {e}")
            return None, None

        if not lines:
            print("🔥 [임시] upstage_api_response.txt 파일이 비어 있습니다.")
            return None, None

        evaluation_doc = lines[0].strip() if lines else ""
        company_doc = "\n".join(lines[1:]).strip() if len(lines) > 1 else ""

        if evaluation_doc:
            print("✅ [임시] 평가기준문서 로드 성공")
        else:
            print("⚠️ [임시] 평가기준문서가 비어 있습니다.")
        if company_doc:
            print("✅ [임시] 회사실적문서 로드 성공")

        return evaluation_doc or None, company_doc or None

    async def evaluate_with_options_with_embedding(
        self, text: str, question: str, scoring_criteria: list
    ) -> dict:
        """임베딩 기반 유사도 검색 후 LLM 평가"""
        # --- LLM 테스트를 위한 임시 코드 시작 ---
        evaluation_doc, company_doc = self._load_temp_documents()
        if company_doc:
            text = company_doc
        else:
            print("⚠️ [임시] 회사실적문서를 찾지 못해 기존 텍스트를 사용합니다.")
        # --- LLM 테스트를 위한 임시 코드 끝 ---
        if not scoring_criteria:
            return {
                "selected_option": None,
                "option_description": "배점 기준이 없습니다",
                "score": 0.0,
                "reasoning": "배점 기준이 제공되지 않았습니다",
                "found_evidence": "배점 기준 없음",
            }

        try:
            # 1. 문서 청킹 (500자씩 나누기)
            chunks = self._chunk_text(text, chunk_size=500, overlap=50)
            print(f"    📄 문서를 {len(chunks)}개 청크로 분할")

            # 2. 질문과 유사한 청크 찾기
            relevant_chunks = await self._find_relevant_chunks(
                question, chunks, top_k=3
            )
            print(f"    🔍 관련 청크 {len(relevant_chunks)}개 선별")

            # 3. 선별된 텍스트만으로 LLM 평가
            relevant_text = "\n\n".join([chunk["text"] for chunk in relevant_chunks])
            print(f"    📝 선별된 텍스트 길이: {len(relevant_text)}자")

            # 4. 기존 평가 로직 사용 (관련 텍스트만으로)
            return await self._evaluate_with_selected_text(
                relevant_text, question, scoring_criteria, relevant_chunks
            )

        except Exception as e:
            print(f"    ❌ 임베딩 기반 평가 오류: {e}")
            # Fallback: 기존 방식
            return await self.evaluate_with_options(text, question, scoring_criteria)

    def _chunk_text(self, text: str, chunk_size: int = 500, overlap: int = 50) -> list:
        """텍스트를 청크로 분할"""
        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end]

            # 문장 경계에서 자르기 (더 자연스러운 분할)
            if end < len(text):
                last_period = chunk_text.rfind(".")
                last_newline = chunk_text.rfind("\n")
                cut_point = max(last_period, last_newline)

                if (
                    cut_point > start + chunk_size // 2
                ):  # 너무 짧지 않으면 문장 경계에서 자르기
                    chunk_text = text[start : start + cut_point + 1]
                    end = start + cut_point + 1

            chunks.append(
                {
                    "text": chunk_text.strip(),
                    "start": start,
                    "end": end,
                    "id": len(chunks),
                }
            )

            start = end - overlap  # 오버랩 적용

        return [
            chunk for chunk in chunks if len(chunk["text"]) > 10
        ]  # 너무 짧은 청크 제거

    async def _find_relevant_chunks(
        self, question: str, chunks: list, top_k: int = 3
    ) -> list:
        """질문과 가장 유사한 청크들을 찾기"""
        try:
            from sentence_transformers import SentenceTransformer
            import numpy as np
            from sklearn.metrics.pairwise import cosine_similarity

            # 임베딩 모델 로드 (캐시됨)
            if not hasattr(self, "_embedding_model"):
                from app.config.settings import settings

                model_name = settings.EMBEDDING_MODEL_NAME
                print(f"    🔄 임베딩 모델 로딩: {model_name}")
                self._embedding_model = SentenceTransformer(model_name)

            # 질문 임베딩
            question_embedding = self._embedding_model.encode([question])

            # 청크들 임베딩
            chunk_texts = [chunk["text"] for chunk in chunks]
            chunk_embeddings = self._embedding_model.encode(chunk_texts)

            # 유사도 계산
            similarities = cosine_similarity(question_embedding, chunk_embeddings)[0]

            # 상위 K개 청크 선별
            top_indices = np.argsort(similarities)[-top_k:][::-1]  # 내림차순

            relevant_chunks = []
            for idx in top_indices:
                relevant_chunks.append(
                    {**chunks[idx], "similarity": float(similarities[idx])}
                )
                print(f"      📋 청크 {idx}: 유사도 {similarities[idx]:.3f}")

            return relevant_chunks

        except ImportError:
            print(f"    ⚠️ sentence-transformers 없음, 키워드 기반 매칭 사용")
            return self._find_relevant_chunks_keyword(question, chunks, top_k)
        except Exception as e:
            print(f"    ❌ 임베딩 유사도 계산 오류: {e}")
            return chunks[:top_k]  # 앞의 청크들 반환

    def _find_relevant_chunks_keyword(
        self, question: str, chunks: list, top_k: int = 3
    ) -> list:
        """키워드 기반 청크 매칭 (임베딩 모델이 없을 때)"""
        import re

        # 질문에서 키워드 추출
        keywords = re.findall(r"[가-힣]{2,}", question)
        keywords = [
            kw for kw in keywords if kw not in ["있는가", "하는가", "인가", "는가"]
        ]

        print(f"    🔍 추출된 키워드: {keywords}")

        # 각 청크의 키워드 매칭 점수 계산
        chunk_scores = []
        for chunk in chunks:
            score = 0
            for keyword in keywords:
                score += chunk["text"].count(keyword)

            chunk_scores.append(
                {
                    **chunk,
                    "similarity": score / max(len(keywords), 1),  # 정규화
                }
            )

        # 점수 기준 정렬
        chunk_scores.sort(key=lambda x: x["similarity"], reverse=True)

        return chunk_scores[:top_k]

    def _generate_scoring_requirements(
        self, description: str, explanation: str, score: float
    ) -> str:
        """평가기준문서의 원본 조건을 기반으로 요구사항 생성"""

        # 원본 배점 기준 설명을 그대로 활용
        main_requirement = (
            description.replace("①", "")
            .replace("②", "")
            .replace("③", "")
            .replace("④", "")
            .replace("⑤", "")
            .strip()
        )

        # 해설이 있으면 그것을 우선적으로 활용
        if explanation and len(explanation.strip()) > 10:
            detailed_requirement = f"{main_requirement}. {explanation}"
        else:
            detailed_requirement = main_requirement

        # 점수별 강조 사항 추가 (원본 기준 유지하면서)
        if score >= 2.0:
            emphasis = " → 회사 문서에서 이 모든 조건이 명확히 충족되어야 함"
        elif score >= 1.0:
            emphasis = " → 회사 문서에서 이 조건들이 부분적으로라도 충족되어야 함"
        else:
            emphasis = (
                " → 회사 문서에서 관련 내용을 찾을 수 없거나 조건을 충족하지 않음"
            )

        return detailed_requirement + emphasis

    async def _evaluate_with_selected_text(
        self,
        relevant_text: str,
        question: str,
        scoring_criteria: list,
        relevant_chunks: list,
    ) -> dict:
        """선별된 텍스트로 정밀한 LLM 평가 수행"""

        # 배점 기준을 상세한 해설과 함께 구성
        options_text = ""
        detailed_criteria_text = ""

        for i, criteria in enumerate(scoring_criteria):
            try:
                option_symbol = (
                    criteria.get("description", "").split()[0]
                    if criteria.get("description", "").startswith(
                        ("①", "②", "③", "④", "⑤")
                    )
                    else f"{i + 1}."
                )
                description = criteria.get("description", f"옵션 {i + 1}")
                score = criteria.get("score", 0.0)
                explanation = (
                    criteria.get("explanation", "")
                    if criteria.get("explanation")
                    else ""
                )

                options_text += f"{option_symbol} {description} → {score}점\n"

                # 상세 평가기준과 해설 추가
                detailed_criteria_text += f"\n【{option_symbol} {score}점 기준】\n"
                detailed_criteria_text += f"기준: {description}\n"
                if explanation:
                    detailed_criteria_text += f"해설: {explanation}\n"
                detailed_criteria_text += f"→ 이 점수를 받으려면: {self._generate_scoring_requirements(description, explanation, score)}\n"
            except Exception as e:
                print(f"    ⚠️ 배점 기준 처리 중 오류: {e}")
                # 기본 처리
                description = f"옵션 {i + 1}"
                score = 0.0
                options_text += f"{i + 1}. {description} → {score}점\n"

        # 청크 정보 포함
        chunks_info = ""
        for chunk in relevant_chunks:
            chunks_info += (
                f"- 유사도 {chunk['similarity']:.3f}: {chunk['text'][:150]}...\n"
            )

        system_prompt = """당신은 오직 JSON 객체만 반환하는 시스템입니다. 절대로, 어떤 상황에서도 JSON 외부에는 텍스트를 추가하지 마세요."""

        user_prompt = f"""

다음 정보를 바탕으로 회사 문서 내용이 평가기준문서의 각 배점 기준과 어떻게 정확히 매칭되는지 분석하고, 가장 적합한 배점 기준을 선택하세요.

【평가 질문】
{question}

【회사 문서 내용 (AI 검색으로 선별됨)】
{relevant_text}

【평가기준문서의 원본 배점 기준】
{detailed_criteria_text}

【정확한 매칭 지침】
🎯 핵심: 평가기준문서에 명시된 조건과 회사 문서 내용을 정확히 비교하여 매칭하세요!

단계별 매칭 프로세스:

1. 각 배점 기준별 조건 확인:
   - ① 기준에서 요구하는 구체적인 조건들을 파악
   - ② 기준에서 요구하는 구체적인 조건들을 파악  
   - ③ 기준에서 요구하는 구체적인 조건들을 파악
   
2. 회사 문서 내용과 정확히 대조:
   - 각 기준의 조건이 회사 문서에서 충족되는지 하나씩 확인
   - 단어나 표현의 유사성이 아닌 내용의 실질적 충족 여부 판단
   - 평가기준의 해설에 명시된 세부 요구사항까지 확인

3. 가장 정확히 매칭되는 기준 선택:
   - 모든 조건을 충족하면 해당 기준 선택
   - 부분적으로만 충족하면 그에 맞는 하위 기준 선택
   - 조건을 충족하지 않으면 0점 기준 선택

⚠️ 중요 원칙:
- 평가기준문서에 없는 임의의 판단 기준을 만들지 마세요
- 회사 문서의 표현 방식에 현혹되지 말고 실제 내용만 평가하세요
- 애매한 경우 보수적으로 낮은 기준을 선택하세요
- 평가기준의 해설을 정확히 따르세요

【출력 형식】
오직 다음 JSON 형식으로만 답변하세요. JSON 코드 블록(json)이나 설명 텍스트를 절대 포함하지 마세요.
{{
  "selected_option": "선택한 보기 기호 (①, ②, ③, ④ 등)",
  "option_description": "선택한 보기의 설명",
  "score": 점수(숫자),
  "reasoning": "평가기준문서의 조건과 회사 문서 내용을 비교한 구체적인 매칭 근거",
  "found_evidence": "회사 문서에서 발견한 구체적인 증거 내용",
  "evidence_location": "증거가 발견된 구체적인 위치 (예: '제3장 보안관리체계, 3.1 조직체계' 또는 '페이지 15, 단락 2')",
  "evidence_quote": "증거로 사용된 정확한 인용문",
  "criteria_analysis": "각 배점 기준별로 회사 문서 내용이 충족하는지 여부를 분석한 결과"
}}
"""

        try:
            print(f"    🎯 선별된 텍스트로 LLM 평가 중...")
            llm_response = await self.generate_response(
                prompt=user_prompt, system_message=system_prompt
            )

            # ⬇️ 디버깅을 위해 이 라인을 추가하세요 ⬇️
            print(f"     🤖 LLM 원본 응답:\n---\n{llm_response}\n---")

            # JSON 응답 파싱 (기존 로직 재사용)
            import json
            import re

            json_match = re.search(
                r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", llm_response, re.DOTALL
            )
            if json_match:
                try:
                    result = json.loads(json_match.group())

                    # 점수 검증 및 보정 (선택된 보기와 점수 일치성 확인)
                    score = float(result.get("score", 0.0))
                    selected_option = result.get("selected_option", "")
                    valid_scores = [criteria["score"] for criteria in scoring_criteria]

                    # 선택된 보기에 해당하는 정확한 점수 찾기
                    correct_score = None
                    correct_criteria = None

                    for criteria in scoring_criteria:
                        criteria_desc = criteria.get("description", "")
                        # 선택된 보기 기호가 배점 기준 설명에 포함되어 있는지 확인
                        if selected_option in criteria_desc or criteria_desc.startswith(
                            selected_option
                        ):
                            correct_score = criteria["score"]
                            correct_criteria = criteria
                            break

                    # 선택된 보기에 맞는 정확한 점수로 수정
                    if correct_score is not None:
                        if score != correct_score:
                            print(
                                f"    ⚠️ 점수 불일치 수정: {selected_option} 보기는 {correct_score}점이어야 함 (LLM이 {score}점으로 잘못 응답)"
                            )
                            result["score"] = correct_score
                            result["option_description"] = correct_criteria.get(
                                "description", f"{correct_score}점 항목"
                            )
                    else:
                        # 선택된 보기를 찾을 수 없는 경우, 기존 로직 사용
                        if score not in valid_scores:
                            closest_score = min(
                                valid_scores, key=lambda x: abs(x - score)
                            )
                            result["score"] = closest_score

                            for criteria in scoring_criteria:
                                if criteria["score"] == closest_score:
                                    result["option_description"] = criteria.get(
                                        "description", f"{closest_score}점 항목"
                                    )
                                    # 보기도 맞는 것으로 수정
                                    option_match = re.search(
                                        r"[①②③④⑤⑥⑦⑧⑨⑩]", criteria.get("description", "")
                                    )
                                    if option_match:
                                        result["selected_option"] = option_match.group()
                                    break

                    # 임베딩 기반 검색 정보 추가
                    result["search_method"] = "embedding_similarity_detailed"
                    result["relevant_chunks_count"] = len(relevant_chunks)
                    result["chunk_similarities"] = [
                        chunk["similarity"] for chunk in relevant_chunks
                    ]

                    # 상세 평가 정보 추가
                    if "criteria_analysis" not in result:
                        result["criteria_analysis"] = "상세 분석 정보가 제공되지 않음"

                    # 새로운 참조 출처 필드들 추가
                    if "evidence_location" not in result:
                        result["evidence_location"] = "위치 정보 없음"
                    if "evidence_quote" not in result:
                        result["evidence_quote"] = result.get(
                            "found_evidence", "인용문 없음"
                        )

                    print(
                        f"    ✅ 상세 평가 완료: {result.get('selected_option')} ({result.get('score')}점)"
                    )
                    print(f"    📝 평가 근거: {result.get('reasoning', '')[:100]}...")
                    return result

                except json.JSONDecodeError as e:
                    print(f"    ❌ JSON 파싱 실패: {e}")

            # Fallback
            return {
                "selected_option": "분석 실패",
                "option_description": "JSON 파싱 실패",
                "score": 0.0,
                "reasoning": "응답 파싱 중 오류 발생",
                "found_evidence": relevant_text[:200] + "...",
            }

        except Exception as e:
            print(f"    ❌ 선별된 텍스트 평가 오류: {e}")
            return {
                "selected_option": "오류",
                "option_description": "평가 중 오류 발생",
                "score": 0.0,
                "reasoning": f"오류: {str(e)}",
                "found_evidence": "오류로 인해 분석 불가",
            }

    async def evaluate_with_options(
        self, text: str, question: str, scoring_criteria: list
    ) -> dict:
        """LLM 기반 보기 선택 및 배점 계산 - 구조화된 평가"""
        # --- LLM 테스트를 위한 임시 코드 시작 ---
        evaluation_doc, company_doc = self._load_temp_documents()
        if company_doc:
            text = company_doc
        else:
            print("⚠️ [임시] 회사실적문서를 찾지 못해 기존 텍스트를 사용합니다.")
        # --- LLM 테스트를 위한 임시 코드 끝 ---
        if not scoring_criteria:
            return {
                "selected_option": None,
                "option_description": "배점 기준이 없습니다",
                "score": 0.0,
                "reasoning": "배점 기준이 제공되지 않았습니다",
                "found_evidence": "배점 기준 없음",
            }

        # 배점 기준을 보기 형태로 구성
        options_text = ""
        for i, criteria in enumerate(scoring_criteria):
            option_symbol = (
                criteria.get("description", "").split()[0]
                if criteria.get("description", "").startswith(("①", "②", "③", "④", "⑤"))
                else f"{i + 1}."
            )
            description = criteria.get("description", f"옵션 {i + 1}")
            score = criteria.get("score", 0.0)
            options_text += f"{option_symbol} {description} → {score}점\n"
        system_prompt = """당신은 오직 JSON 객체만 반환하는 시스템입니다. 절대로, 어떤 상황에서도 JSON 외부에는 텍스트를 추가하지 마세요."""

        user_prompt = f"""
당신은 매우 꼼꼼하고 정확한 ISMS-P 인증 심사원입니다. 주어진 '평가 질문'과 '회사 문서 내용'을 심사 기준에 따라 엄격하게 비교하여 가장 적합한 보기를 선택하고, 그 근거를 명확하게 제시해야 합니다.

【평가 질문】
{question}

【회사 문서 내용】
```text
{text[:8000]}...
```

【평가 기준】
{options_text}

【명령】
1. '평가 기준'의 각 보기를 주의 깊게 읽고, 점수를 받기 위한 **핵심 조건**을 파악하세요.
2. '회사 문서 내용'에서 각 보기의 조건을 충족하는 **직접적인 증거**를 찾으세요.
3. 추론이나 유추는 금물입니다. 문서에 명시된 내용만을 근거로 판단하세요.
4. 모든 조건을 가장 잘 만족하는 단 하나의 보기를 선택하세요.
5. 아래 JSON 형식에 맞춰, **모든 필드를 반드시 채워서** 답변하세요.

【출력 형식】
```json
{{
  "selected_option": "선택한 보기 기호 (①, ②, ③, ④ 등)",
  "option_description": "선택한 보기의 설명",
  "score": 점수(숫자),
  "reasoning": "왜 해당 보기를 선택했는지, 평가 기준의 어떤 조건이 회사 문서의 어떤 내용과 부합하는지 상세히 설명합니다.",
  "found_evidence": "판단의 근거가 된 회사 문서의 핵심 내용을 요약합니다. 관련 내용이 없다면 '관련 증거 없음'으로 명시합니다."
}}
```
"""

        try:
            print(f"    🎯 LLM으로 보기 선택 분석 중...")
            llm_response = await self.generate_response(
                system_message=system_prompt, prompt=user_prompt
            )
            print(f"    LLM 응답: {llm_response}...")  # 디버깅용 출력 [:300]

            # JSON 응답 파싱
            import json
            import re

            # JSON 추출 시도
            json_match = re.search(
                r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", llm_response, re.DOTALL
            )
            if json_match:
                try:
                    result = json.loads(json_match.group())
                    print(
                        f"     🧾 JSON 파싱 결과:    {json.dumps(result, ensure_ascii=False)}"
                    )

                    # 점수 검증 및 보정 (선택된 보기와 점수 일치성 확인)
                    score = float(result.get("score", 0.0))
                    selected_option = result.get("selected_option", "")
                    valid_scores = [criteria["score"] for criteria in scoring_criteria]

                    # 선택된 보기에 해당하는 정확한 점수 찾기
                    correct_score = None
                    correct_criteria = None

                    for criteria in scoring_criteria:
                        criteria_desc = criteria.get("description", "")
                        # 선택된 보기 기호가 배점 기준 설명에 포함되어 있는지 확인
                        if selected_option in criteria_desc or criteria_desc.startswith(
                            selected_option
                        ):
                            correct_score = criteria["score"]
                            correct_criteria = criteria
                            break

                    # 선택된 보기에 맞는 정확한 점수로 수정
                    if correct_score is not None:
                        if score != correct_score:
                            print(
                                f"    ⚠️ 점수 불일치 수정: {selected_option} 보기는 {correct_score}점이어야 함 (LLM이 {score}점으로 잘못 응답)"
                            )
                            result["score"] = correct_score
                            result["option_description"] = correct_criteria.get(
                                "description", f"{correct_score}점 항목"
                            )
                    else:
                        # 선택된 보기를 찾을 수 없는 경우, 기존 로직 사용
                        if score not in valid_scores:
                            # 가장 가까운 유효한 점수로 조정
                            closest_score = min(
                                valid_scores, key=lambda x: abs(x - score)
                            )
                            print(
                                f"    ⚠️ 점수({score})를 유효한 점수({closest_score})로 조정"
                            )
                            result["score"] = closest_score

                            # 해당 점수의 보기 정보로 업데이트
                            for criteria in scoring_criteria:
                                if criteria["score"] == closest_score:
                                    result["option_description"] = criteria.get(
                                        "description", f"{closest_score}점 항목"
                                    )
                                    # 보기도 맞는 것으로 수정
                                    option_match = re.search(
                                        r"[①②③④⑤⑥⑦⑧⑨⑩]", criteria.get("description", "")
                                    )
                                    if option_match:
                                        result["selected_option"] = option_match.group()
                                    break

                    print(
                        f"    ✅ 선택된 보기: {result.get('selected_option')} ({result.get('score')}점)"
                    )
                    print(f"    📝 선택 이유: {result.get('reasoning', '')[:100]}...")
                    return result

                except json.JSONDecodeError as e:
                    print(f"    ❌ JSON 파싱 실패: {e}")

            # JSON 파싱 실패 시 기존 방식으로 fallback
            print(
                f"     🧾 JSON 파싱 결과:    {json.dumps(result, ensure_ascii=False)}"
            )
            print(f"    🔄 간단한 점수 추출로 fallback")
            score_match = re.search(r"(\d+\.?\d*)\s*점", llm_response)
            if score_match:
                score = float(score_match.group(1))

                # 해당 점수의 보기 찾기
                for criteria in scoring_criteria:
                    if criteria["score"] == score:
                        return {
                            "selected_option": "자동 선택",
                            "option_description": criteria.get(
                                "description", f"{score}점 항목"
                            ),
                            "score": score,
                            "reasoning": "LLM 응답에서 점수 추출",
                            "found_evidence": "JSON 파싱 실패로 간단 추출",
                        }

            # 모든 추출 실패 시 최하점 부여
            lowest_score = min([criteria["score"] for criteria in scoring_criteria])
            for criteria in scoring_criteria:
                if criteria["score"] == lowest_score:
                    return {
                        "selected_option": "④",
                        "option_description": criteria.get(
                            "description", "해당 내용 없음"
                        ),
                        "score": lowest_score,
                        "reasoning": "문서에서 관련 내용을 찾을 수 없음",
                        "found_evidence": "관련 내용 없음",
                    }

        except Exception as e:
            print(f"    ❌ LLM 보기 선택 오류: {e}")
            return {
                "selected_option": "오류",
                "option_description": "평가 중 오류 발생",
                "score": 0.0,
                "reasoning": f"오류: {str(e)}",
                "found_evidence": "오류로 인해 분석 불가",
            }

    async def health_check(self) -> bool:
        """LLM 서비스 상태 확인"""
        try:
            response = await self.generate_response("안녕하세요", timeout=5.0)
            return len(response) > 0
        except:
            return False


# 전역 LLM 서비스 인스턴스
llm_service = LLMService()
