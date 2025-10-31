from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import httpx
import os
import re
import io
import asyncio
from typing import List, Dict, Any
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import chromadb
from chromadb.config import Settings
import PyPDF2

# .env 파일 로드
load_dotenv()

app = FastAPI(title="Document Parse API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Upstage API 설정
UPSTAGE_API_KEY = os.getenv("UPSTAGE_API_KEY", "your-api-key-here")
UPSTAGE_BASE_URL = "https://api.upstage.ai/v1/document-ai/document-parse"

# Ollama LLM 설정
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.3:latest")

# 임베딩 모델 초기화 (다국어 지원)
print("임베딩 모델 로딩 중...")
embedding_model = SentenceTransformer('intfloat/multilingual-e5-large')
print("임베딩 모델 로딩 완료!")

# ChromaDB 초기화
print("ChromaDB 초기화 중...")
chroma_client = chromadb.PersistentClient(path="./chroma_db")

# 평가기준문서용 컬렉션
evaluation_collection = chroma_client.get_or_create_collection(
    name="evaluation_documents",
    metadata={"hnsw:space": "cosine"}
)

# 회사실적문서용 컬렉션
company_collection = chroma_client.get_or_create_collection(
    name="company_documents",
    metadata={"hnsw:space": "cosine"}
)

print("ChromaDB 초기화 완료! (평가기준문서 + 회사실적문서 분리)")

async def process_docx(file: UploadFile) -> str:
    """DOCX 파일 처리"""
    try:
        import docx
        
        # 파일 내용 읽기
        file_content = await file.read()
        
        # DOCX 파싱
        doc = docx.Document(io.BytesIO(file_content))
        
        # 텍스트 추출
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        
        # 테이블 추출
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    text += cell.text + "\t"
                text += "\n"
        
        return text
    except Exception as e:
        print(f"DOCX 처리 오류: {e}")
        return ""

def calculate_semantic_similarity(text1, text2):
    """두 텍스트 간의 의미론적 유사도 계산"""
    # 1. 텍스트를 임베딩으로 변환
    embedding1 = embedding_model.encode([text1])
    embedding2 = embedding_model.encode([text2])
    
    # 2. 코사인 유사도 계산
    similarity = float(cosine_similarity(embedding1, embedding2)[0][0])
    
    return similarity

def extract_keywords(question_text):
    """질문에서 핵심 키워드 추출"""
    import re
    
    # 질문에서 핵심 키워드 추출
    keywords = []
    
    # 명사, 동사, 형용사 추출 (간단한 패턴)
    # 한글 단어 추출
    korean_words = re.findall(r'[가-힣]+', question_text)
    for word in korean_words:
        if len(word) >= 2:  # 2글자 이상만
            keywords.append(word)
    
    # 영문 단어 추출
    english_words = re.findall(r'[a-zA-Z]+', question_text)
    for word in english_words:
        if len(word) >= 3:  # 3글자 이상만
            keywords.append(word.lower())
    
    # 숫자 추출
    numbers = re.findall(r'\d+', question_text)
    keywords.extend(numbers)
    
    # 중복 제거 및 정렬
    keywords = list(set(keywords))
    
    return keywords

def fix_word_breaks(text):
    """줄바꿈으로 인한 단어 분리 문제 수정"""
    if not text:
        return ""
    
    # 줄바꿈으로 분리된 한글 단어들을 연결
    # 예: "업데\n이트" → "업데이트", "사이\n버" → "사이버"
    
    # 한글 + 줄바꿈 + 한글 패턴 수정
    text = re.sub(r'([가-힣])\s*\n\s*([가-힣])', r'\1\2', text)
    
    # 영문 + 줄바꿈 + 영문 패턴 수정  
    text = re.sub(r'([a-zA-Z])\s*\n\s*([a-zA-Z])', r'\1\2', text)
    
    # 숫자 + 줄바꿈 + 숫자 패턴 수정
    text = re.sub(r'(\d)\s*\n\s*(\d)', r'\1\2', text)
    
    # 한글 + 줄바꿈 + 영문 패턴 수정 (예: "업데이트\ncheck")
    text = re.sub(r'([가-힣])\s*\n\s*([a-zA-Z])', r'\1 \2', text)
    
    # 영문 + 줄바꿈 + 한글 패턴 수정 (예: "update\n체크")
    text = re.sub(r'([a-zA-Z])\s*\n\s*([가-힣])', r'\1 \2', text)
    
    return text

def clean_html_text(text):
    """HTML 태그를 제거하고 텍스트를 정리"""
    if not text:
        return ""
    
    # 디버깅: 타입 확인
    if not isinstance(text, str):
        print(f"❌ clean_html_text에 문자열이 아닌 타입 전달: {type(text)} - {text}")
        return str(text) if text else ""
    
    # HTML 태그 제거
    text = re.sub(r'<[^>]+>', ' ', text)
    
    # HTML 엔티티 디코딩
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&amp;', '&')
    
    # 줄바꿈으로 인한 단어 분리 문제 수정
    text = fix_word_breaks(text)
    
    # 연속된 공백 정리
    text = re.sub(r'\s+', ' ', text)
    
    # 특수 문자 정리
    text = re.sub(r'[^\w\s가-힣.,!?()\[\]{}:;]', ' ', text)
    
    return text.strip()

def remove_unnecessary_phrases(text):
    """불필요한 구문들을 제거"""
    if not text:
        return ""
    
    # 제거할 구문들
    unnecessary_phrases = [
        r'국정원\s*평가지표[^.]*\.?',
        r'회사에서\s*작성한\s*매뉴얼[^.]*\.?',
        r'평가\s*기준[^.]*\.?',
        r'질문\s*내용[^.]*\.?',
        r'배점\s*기준[^.]*\.?',
        r'평가\s*항목[^.]*\.?',
        r'점수\s*기준[^.]*\.?',
        r'문서\s*번호[^.]*\.?',
        r'개정\s*번호[^.]*\.?',
        r'페이지[^.]*\.?',
        r'직\s*규\s*정\s*칙[^.]*\.?',
        r'제\s*시\s*행\s*세[^.]*\.?',
    ]
    
    for phrase in unnecessary_phrases:
        text = re.sub(phrase, '', text, flags=re.IGNORECASE)
    
    # 연속된 공백 정리
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()

async def calculate_llm_based_score(text: str, question: str, scoring_criteria: list) -> float:
    """LLM 기반 배점 계산"""
    if not scoring_criteria:
        return 0.0
    
    # 배점 기준을 텍스트로 변환
    criteria_text = ""
    for i, criteria in enumerate(scoring_criteria):
        criteria_text += f"{i+1}. {criteria['description']} ({criteria['score']}점)\n"
    
    prompt = f"""
    당신은 문서 평가 전문가입니다. 주어진 텍스트를 정확히 분석하여 일관된 점수를 부여해야 합니다.
    
    **평가 질문:** {question}
    
    **분석할 텍스트:**
    {text}
    
    **배점 기준 (높은 점수부터 순서대로):**
    {criteria_text}
    
    **분석 프로세스 (반드시 이 순서대로 수행):**
    
    STEP 1: 키워드 추출
    - 질문과 관련된 핵심 키워드를 텍스트에서 찾으세요
    - 예: "전담조직", "별도 조직", "담당부서", "정보보안팀" 등
    
    STEP 2: 기준별 충족도 평가
    - 각 배점 기준을 하나씩 검토하세요
    - 텍스트가 해당 기준을 얼마나 충족하는지 0-100%로 평가하세요
    
    STEP 3: 점수 결정 (매우 엄격한 기준 적용)
    - 95% 이상 충족: 해당 점수 선택
    - 80-94% 충족: 한 단계 낮은 점수 선택
    - 60-79% 충족: 두 단계 낮은 점수 선택
    - 40-59% 충족: 세 단계 낮은 점수 선택
    - 40% 미만: 0점 선택
    
    STEP 4: 근거 확인
    - 선택한 점수에 대한 구체적인 근거를 텍스트에서 찾으세요
    - 근거는 반드시 텍스트의 원문을 인용하세요
    
    **예시 (엄격한 평가를 위한 참고):**
    질문: "정보보안 전담조직의 존재 여부"
    텍스트: "정보보안 전담조직이 별도로 운영되고 있습니다"
    기준: 1. 완전한 전담조직 (2.0점), 2. 부분적 조직 (1.0점), 3. 없음 (0점)
    결과: 선택된_기준: 1, 점수: 2.0, 근거: "정보보안 전담조직이 별도로 운영되고 있습니다"
    
    **주의사항:**
    - 텍스트에 "전담조직"이라는 단어가 없으면 0점
    - "정보보안팀"만 있고 "전담조직"이 없으면 0점
    - "담당부서"만 있고 "전담조직"이 없으면 0점
    - 명확한 증거가 없으면 반드시 0점
    
    **답변 형식 (정확히 이 형식으로만 답변):**
    선택된_기준: [1, 2, 3, 4 중 하나의 번호]
    점수: [해당 점수]
    근거: [텍스트에서 찾은 구체적인 문장]
    
    **엄격한 평가 규칙:**
    - 같은 텍스트에 대해서는 항상 같은 결과를 출력하세요
    - 분석 과정을 정확히 따라 일관된 판단을 하세요
    - 불확실한 경우 반드시 0점을 선택하세요
    - 근거가 명확하지 않으면 0점을 선택하세요
    - 텍스트에서 직접적인 증거가 없으면 0점을 선택하세요
    - 근거는 반드시 텍스트에서 직접 인용하세요
    - 95% 이상의 확신이 있을 때만 해당 점수를 선택하세요
    """
    
    try:
        print(f"    🤖 LLM으로 배점 분석 중...")
        llm_response = await call_ollama_llm(prompt)
        print(f"    LLM 응답: {llm_response[:100]}...")
        
        # LLM 응답에서 점수 추출
        score_match = re.search(r'점수:\s*(\d+\.?\d*)', llm_response)
        if score_match:
            score = float(score_match.group(1))
            print(f"    🎯 LLM 분석 결과: {score}점")
            return score
        else:
            print(f"    ⚠️ LLM 응답에서 점수를 찾을 수 없음")
            return 0.0
            
    except Exception as e:
        print(f"    ❌ LLM 분석 오류: {e}")
        return 0.0

def split_pdf_by_pages(file_content: bytes, max_pages: int = 100) -> List[bytes]:
    """PDF를 페이지 단위로 분할"""
    try:
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_content))
        total_pages = len(pdf_reader.pages)
        
        if total_pages <= max_pages:
            return [file_content]  # 분할 불필요
        
        print(f"📄 PDF 분할 필요: {total_pages}페이지 → {max_pages}페이지씩 분할")
        
        split_files = []
        for start_page in range(0, total_pages, max_pages):
            end_page = min(start_page + max_pages, total_pages)
            
            # 새 PDF 작성자 생성
            pdf_writer = PyPDF2.PdfWriter()
            
            # 페이지 추가
            for page_num in range(start_page, end_page):
                pdf_writer.add_page(pdf_reader.pages[page_num])
            
            # 바이트로 변환
            output = io.BytesIO()
            pdf_writer.write(output)
            split_files.append(output.getvalue())
            
            print(f"  📄 분할 {len(split_files)}: 페이지 {start_page+1}-{end_page}")
        
        return split_files
        
    except Exception as e:
        print(f"❌ PDF 분할 오류: {e}")
        return [file_content]  # 분할 실패 시 원본 반환

def create_simple_chunks(text, original_filename=None):
    """단순한 청크 생성 (임베딩 기반 매칭용)"""
    if not text or len(text.strip()) < 50:
        return []
    
    # HTML 태그 정리
    text = clean_html_text(text)
    
    # 불필요한 구문 제거
    text = remove_unnecessary_phrases(text)
    
    print(f"  🔍 전체 텍스트 길이: {len(text)}")
    
    # 단순하게 문단 단위로 분할
    paragraphs = text.split('\n\n')
    
    chunks = []
    for i, paragraph in enumerate(paragraphs):
        paragraph = paragraph.strip()
        if len(paragraph) >= 50:  # 최소 길이 확인
            # 파일명 추출 시도
            filename = original_filename or "문서"
            if '===' in paragraph:
                lines = paragraph.split('\n')
                for line in lines:
                    if '===' in line:
                        filename = line.replace('===', '').strip()
                        break
            
            chunks.append({
                'text': paragraph,
                'filename': filename,
                'original_filename': original_filename or filename,
                'chunk_index': i
            })
    
    print(f"  ✅ {len(chunks)}개 청크 생성 완료")
    return chunks

def store_documents_in_vector_db(chunks, document_id):
    """회사실적문서 청크들을 회사실적문서용 벡터DB에 저장"""
    if not chunks:
        return
    
    print(f"  📚 회사실적문서용 벡터DB에 {len(chunks)}개 청크 저장 중...")
    
    texts = [chunk['text'] for chunk in chunks]
    embeddings = embedding_model.encode(texts).tolist()
    metadatas = [{
        'filename': chunk.get('filename', 'unknown'),
        'original_filename': chunk.get('original_filename', chunk.get('filename', 'unknown')),
        'chunk_index': chunk['chunk_index'],
        'document_id': document_id,
        'source': 'company_documents'
    } for chunk in chunks]
    ids = [f"{document_id}_{i}" for i in range(len(chunks))]
    
    company_collection.add(
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids
    )
    
    print(f"  ✅ 회사실적문서용 벡터DB 저장 완료!")

def store_evaluation_criteria_in_vector_db(evaluation_criteria, question_id):
    """평가기준 및 해설을 평가기준문서용 벡터DB에 저장"""
    try:
        if not evaluation_criteria:
            return
            
        # 평가기준과 해설을 별도 청크로 저장
        chunks = []
        
        if evaluation_criteria.get('criteria'):
            chunks.append({
                'text': evaluation_criteria['criteria'],
                'type': 'evaluation_criteria',
                'question_id': question_id
            })
            
        if evaluation_criteria.get('explanation'):
            chunks.append({
                'text': evaluation_criteria['explanation'],
                'type': 'evaluation_explanation',
                'question_id': question_id
            })
        
        if not chunks:
            return
            
        # 각 청크를 임베딩으로 변환
        texts = [chunk['text'] for chunk in chunks]
        embeddings = embedding_model.encode(texts).tolist()
        
        # 평가기준문서용 컬렉션에 추가
        evaluation_collection.add(
            documents=texts,
            embeddings=embeddings,
            metadatas=[{
                "document_id": f"eval_{question_id}",
                "question_id": question_id,
                "type": chunk['type'],
                "source": "evaluation_criteria"
            } for chunk in chunks],
            ids=[f"eval_{question_id}_{chunk['type']}" for chunk in chunks]
        )
        
        print(f"  ✅ 평가기준 및 해설을 평가기준문서용 벡터DB에 저장했습니다. (질문: {question_id})")
        
    except Exception as e:
        print(f"평가기준 벡터DB 저장 오류: {e}")

def search_similar_chunks(query_text, n_results=5, similarity_threshold=0.3):
    """회사실적문서용 벡터DB에서 유사한 청크 검색"""
    print(f"  🔍 회사실적문서용 벡터DB에서 유사 청크 검색 중...")
    
    query_embedding = embedding_model.encode([query_text]).tolist()
    
    results = company_collection.query(
        query_embeddings=query_embedding,
        n_results=n_results
    )
    
    relevant_chunks = []
    if results['documents'] and results['documents'][0]:
        for i, (doc, metadata, distance) in enumerate(zip(
            results['documents'][0], 
            results['metadatas'][0], 
            results['distances'][0]
        )):
            similarity = 1 - distance
            if similarity >= similarity_threshold:
                relevant_chunks.append({
                    'text': doc,
                    'filename': metadata.get('original_filename', metadata.get('filename', 'unknown')),
                    'similarity': similarity,
                    'chunk_index': metadata.get('chunk_index', 0),
                    'document_id': metadata.get('document_id', '')
                })
    
    print(f"  ✅ {len(relevant_chunks)}개 관련 청크 발견 (임계값: {similarity_threshold})")
    return relevant_chunks

def search_evaluation_criteria(query_text, question_id, n_results=3, similarity_threshold=0.5):
    """평가기준문서용 벡터DB에서 관련 평가기준 및 해설 검색"""
    try:
        print(f"  🔍 평가기준문서용 벡터DB에서 평가기준 검색 중... (질문: {question_id})")
        
        query_embedding = embedding_model.encode([query_text]).tolist()
        
        # 해당 질문의 평가기준만 검색
        results = evaluation_collection.query(
            query_embeddings=query_embedding,
            n_results=n_results,
            where={"question_id": question_id}
        )
        
        relevant_criteria = []
        if results['documents'] and results['documents'][0]:
            for i, (doc, metadata, distance) in enumerate(zip(
                results['documents'][0], 
                results['metadatas'][0], 
                results['distances'][0]
            )):
                similarity = 1 - distance
                if similarity >= similarity_threshold:
                    relevant_criteria.append({
                        'text': doc,
                        'type': metadata.get('type', 'unknown'),
                        'similarity': similarity,
                        'question_id': question_id
                    })
        
        print(f"  ✅ {len(relevant_criteria)}개 관련 평가기준 발견")
        return relevant_criteria
        
    except Exception as e:
        print(f"평가기준 검색 오류: {e}")
        return []

def extract_relevant_text(chunk_text, question_text):
    """질문과 관련된 부분만 추출하여 의미있는 인용 텍스트 생성"""
    # HTML 태그 정리
    chunk_text = clean_html_text(chunk_text)
    
    print(f"  🔍 인용 텍스트 추출 중...")
    print(f"  청크 길이: {len(chunk_text)}자")
    print(f"  질문: {question_text[:50]}...")
    
    # 1. 키워드 기반 필터링 (더 정확한 관련성 확인)
    question_keywords = extract_keywords(question_text)
    print(f"  🔑 질문 키워드: {question_keywords}")
    
    # 2. 문단 단위로 먼저 분석 (문맥 보존)
    paragraphs = re.split(r'\n\s*\n', chunk_text)
    relevant_paragraphs = []
    
    for paragraph in paragraphs:
        if len(paragraph.strip()) < 30:
            continue
            
        # 키워드 매칭 확인
        keyword_matches = sum(1 for keyword in question_keywords if keyword in paragraph)
        if keyword_matches > 0:
            # 의미론적 유사도도 확인
            similarity = calculate_semantic_similarity(question_text, paragraph)
            if similarity > 0.5:  # 더 높은 임계값 적용
                relevant_paragraphs.append((paragraph, similarity, keyword_matches))
                print(f"  ✅ 관련 문단 발견: 키워드 {keyword_matches}개, 유사도 {similarity:.3f}")
    
        # 키워드 매칭과 유사도를 모두 고려하여 정렬
        relevant_paragraphs.sort(key=lambda x: (x[2], x[1]), reverse=True)
        
        if relevant_paragraphs:
            # 상위 2개 문단 선택 (문맥 보존) - 더 높은 임계점 적용
            selected_paragraphs = [p for p in relevant_paragraphs[:2] if p[1] > 0.7]  # 유사도 0.7 이상만
            if not selected_paragraphs:
                selected_paragraphs = relevant_paragraphs[:1]  # 최소 1개는 선택
            
            result = '\n\n'.join([p[0] for p in selected_paragraphs])
            
            if len(result) > 2500:  # 길이 제한 증가
                result = result[:2500] + "..."
            
            print(f"  ✅ 문단 단위 추출: {len(selected_paragraphs)}개 문단, {len(result)}자")
            return result
    
    # 3. 문단에서 찾지 못한 경우 문장 단위로 분석
    sentences = re.split(r'[.!?]\s+', chunk_text)
    
    if not sentences:
        if len(chunk_text) > 1000:
            return chunk_text[:1000] + "..."
        return chunk_text
    
    # 각 문장과 질문의 의미론적 유사도 계산
    sentence_scores = []
    for sentence in sentences:
        if len(sentence.strip()) < 15:
            continue
        
        # 키워드 매칭도 확인
        keyword_matches = sum(1 for keyword in question_keywords if keyword in sentence)
        similarity = calculate_semantic_similarity(question_text, sentence)
        
        # 키워드 매칭이 있으면 가중치 적용
        weighted_similarity = similarity + (keyword_matches * 0.1)
        sentence_scores.append((sentence, weighted_similarity, keyword_matches))
    
    # 가중치 적용된 유사도로 정렬
    sentence_scores.sort(key=lambda x: x[1], reverse=True)
    
    # 상위 관련 문장들 선택 (더 높은 임계값 적용)
    selected_sentences = []
    for sentence, weighted_similarity, keyword_matches in sentence_scores:
        if weighted_similarity > 0.8:  # 임계값을 0.6에서 0.8로 높임
            selected_sentences.append(sentence.strip())
            if len(selected_sentences) >= 2:  # 최대 2개 문장으로 제한 (더 정확하게)
                break
    
    if selected_sentences:
        result = ' '.join(selected_sentences)
        if len(result) > 2000:
            result = result[:2000] + "..."
        print(f"  ✅ 문장 단위 추출: {len(selected_sentences)}개 문장, {len(result)}자")
        return result
    
    # 관련 문장이 없으면 문단 단위로 분석
    paragraphs = re.split(r'\n\s*\n', chunk_text)
    
    if paragraphs:
        paragraph_scores = []
        for paragraph in paragraphs:
            if len(paragraph.strip()) < 30:  # 너무 짧은 문단 제외
                continue
            
            similarity = calculate_semantic_similarity(question_text, paragraph)
            paragraph_scores.append((paragraph, similarity))
        
        paragraph_scores.sort(key=lambda x: x[1], reverse=True)
        
        # 가장 관련성 높은 문단 1개만 선택 (임계값을 낮춤)
        if paragraph_scores and paragraph_scores[0][1] > 0.3:  # 0.5에서 0.3으로 낮춤
            paragraph = paragraph_scores[0][0].strip()
            if len(paragraph) > 2000:
                return paragraph[:2000] + "..."
            print(f"  ✅ 문단 단위 추출: {len(paragraph)}자")
            return paragraph
    
    # 모든 분석이 실패하면 원본 청크의 일부만 반환 (길이 증가)
    if len(chunk_text) > 1200:  # 800에서 1200으로 증가
        result = chunk_text[:1200] + "..."
        print(f"  ⚠️ 기본 추출: {len(result)}자")
        return result
    print(f"  ⚠️ 전체 청크 반환: {len(chunk_text)}자")
    return chunk_text

async def process_file(file: UploadFile) -> str:
    """파일 타입에 따른 통합 처리 - Upstage Document Parse 사용"""
    
    if file.filename.lower().endswith('.pdf'):
        # PDF 처리 (Upstage Document Parse만 사용)
        file_content = await file.read()
        print(f"파일 크기: {len(file_content)} bytes")
        
        if len(file_content) == 0:
            raise Exception("파일이 비어있습니다")
        
        print("Upstage Document Parse API 호출 중...")
        print(f"📤 파일명: {file.filename}")
        print(f"📤 파일 크기: {len(file_content)} bytes")
        print(f"📤 API 키: {UPSTAGE_API_KEY[:10]}...")
        
        # 변수 초기화
        extracted_data = None
        extracted_text = ""
        
        # PDF 파일 처리 (분할 비활성화 - 100페이지 제한 무시)
        if file.filename.lower().endswith('.pdf'):
            print(f"📄 PDF 파일 처리: {file.filename}")
            print(f"⚠️ 100페이지 제한 무시하고 원본 파일로 처리")
            extracted_data = await call_upstage_api(file_content, file.filename)
        else:
            # PDF가 아닌 경우 기존 방식 사용
            extracted_data = await call_upstage_api(file_content, file.filename)
        
        print(f"✅ Upstage API 호출 완료!")
        
        # extracted_data가 정의되지 않은 경우 처리
        if extracted_data is None:
            print(f"⚠️ extracted_data가 None입니다. 기본값으로 설정합니다.")
            extracted_data = {"error": "API 호출 실패"}
            extracted_text = ""
        
        # extracted_text가 정의되지 않았거나 None인 경우 처리
        try:
            if not extracted_text:
                extracted_text = ""
        except NameError:
            print(f"⚠️ extracted_text가 정의되지 않았습니다. 기본값으로 설정합니다.")
            extracted_text = ""
        
        # 텍스트 추출 처리 (모든 파일 타입)
        if extracted_data:
            print(f"📥 응답 타입: {type(extracted_data)}")
            print(f"📥 응답 미리보기: {str(extracted_data)[:200]}...")
            
            if isinstance(extracted_data, dict):
                print(f"📋 응답 딕셔너리 키들: {list(extracted_data.keys())}")
                
                # Upstage API 응답 구조에 맞게 수정
                if "content" in extracted_data and isinstance(extracted_data["content"], dict):
                    # content가 딕셔너리인 경우 HTML 추출
                    content_dict = extracted_data["content"]
                    if "html" in content_dict:
                        extracted_text = content_dict["html"]
                    else:
                        extracted_text = str(content_dict)
                else:
                    # 기존 방식
                    extracted_text = (extracted_data.get("html", "") or 
                                    extracted_data.get("text", "") or 
                                    extracted_data.get("content", "") or 
                                    extracted_data.get("data", {}).get("text", "") or
                                    extracted_data.get("result", "") or
                                    extracted_data.get("output", "") or
                                    str(extracted_data))
                
                # text가 문자열인지 확인
                if not isinstance(extracted_text, str):
                    extracted_text = str(extracted_text)
            elif isinstance(extracted_data, str):
                # extracted_data가 문자열인 경우
                extracted_text = extracted_data
                print(f"📄 문자열 응답: {extracted_text[:100]}...")
            else:
                # 기타 타입인 경우
                extracted_text = str(extracted_data)
                print(f"📄 기타 타입 응답: {extracted_text[:100]}...")
        
        # 최종 안전장치: extracted_text가 정의되지 않은 경우
        try:
            text_check = extracted_text
        except NameError:
            print(f"⚠️ extracted_text가 정의되지 않았습니다. 빈 문자열로 설정합니다.")
            extracted_text = ""
        
        if not extracted_text or not extracted_text.strip():
            print(f"❌ Upstage API 응답 분석:")
            print(f"   - 원본 응답: {extracted_data}")
            print(f"   - 응답 타입: {type(extracted_data)}")
            print(f"   - 추출된 텍스트: '{extracted_text}'")
            print(f"   - 텍스트 길이: {len(extracted_text) if extracted_text else 0}")
            
            # 응답 구조 상세 분석
            if isinstance(extracted_data, dict):
                print(f"🔍 딕셔너리 키들: {list(extracted_data.keys())}")
                for key, value in extracted_data.items():
                    print(f"   - {key}: {type(value)} = {str(value)[:200]}...")
            elif isinstance(extracted_data, str):
                print(f"🔍 문자열 내용: {extracted_data[:500]}...")
            else:
                print(f"🔍 기타 타입 상세: {str(extracted_data)[:500]}...")
            
            # PDF 분할 실패인 경우 특별 처리
            if file.filename.lower().endswith('.pdf') and extracted_data and isinstance(extracted_data, dict) and extracted_data.get("error"):
                raise Exception(f"PDF 분할 처리 실패: {extracted_data['error']}")
            
            # 대안: 원본 응답을 문자열로 변환하여 사용
            if extracted_data and isinstance(extracted_data, dict) and not extracted_data.get("error"):
                print(f"🔄 대안: 원본 응답을 문자열로 변환하여 사용")
                extracted_text = str(extracted_data)
                if extracted_text.strip():
                    print(f"✅ 대안 텍스트 추출 성공: {len(extracted_text)}자")
                    return extracted_text
            
            # 추가 대안: 다양한 키에서 텍스트 추출 시도
            if extracted_data and isinstance(extracted_data, dict):
                print(f"🔍 추가 대안: 다양한 키에서 텍스트 추출 시도")
                possible_keys = ['text', 'content', 'html', 'result', 'output', 'data', 'body', 'message']
                
                for key in possible_keys:
                    if key in extracted_data:
                        value = extracted_data[key]
                        print(f"   - {key}: {type(value)} - {str(value)[:100]}...")
                        
                        if isinstance(value, str) and value.strip():
                            extracted_text = value
                            print(f"✅ {key}에서 텍스트 추출 성공: {len(extracted_text)}자")
                            return extracted_text
                        elif isinstance(value, dict):
                            # 중첩된 딕셔너리에서 텍스트 찾기
                            for sub_key in ['text', 'content', 'html', 'body']:
                                if sub_key in value and isinstance(value[sub_key], str) and value[sub_key].strip():
                                    extracted_text = value[sub_key]
                                    print(f"✅ {key}.{sub_key}에서 텍스트 추출 성공: {len(extracted_text)}자")
                                    return extracted_text
            
            raise Exception("Upstage Document Parse에서 빈 텍스트 반환")
        
        print(f"Upstage Document Parse 완료: {len(extracted_text)}자")
        return extracted_text
    
    elif file.filename.lower().endswith('.docx'):
        # DOCX 처리
        return await process_docx(file)
    
    else:
        raise Exception(f"지원하지 않는 파일 타입: {file.filename}")

@app.get("/health")
async def health():
    return {"status": "healthy", "message": "API is running"}

@app.get("/vector-db/status")
async def get_vector_db_status():
    """벡터DB 상태 확인 (평가기준문서 + 회사실적문서 분리)"""
    try:
        # 평가기준문서용 컬렉션 상태
        eval_count = evaluation_collection.count()
        eval_sample_docs = []
        if eval_count > 0:
            results = evaluation_collection.get(limit=3)
            documents = results['documents']
            metadatas = results['metadatas']
            
            for i, (doc, metadata) in enumerate(zip(documents, metadatas)):
                eval_sample_docs.append({
                    "id": i + 1,
                    "type": "평가기준문서",
                    "question_id": metadata.get('question_id', 'Unknown'),
                    "chunk_type": metadata.get('type', 'Unknown'),
                    "text_preview": doc[:100] + "..." if len(doc) > 100 else doc
                })
        
        # 회사실적문서용 컬렉션 상태
        company_count = company_collection.count()
        company_sample_docs = []
        if company_count > 0:
            results = company_collection.get(limit=3)
            documents = results['documents']
            metadatas = results['metadatas']
            
            for i, (doc, metadata) in enumerate(zip(documents, metadatas)):
                company_sample_docs.append({
                    "id": i + 1,
                    "type": "회사실적문서",
                    "filename": metadata.get('filename', 'Unknown'),
                    "chunk_index": metadata.get('chunk_index', 0),
                    "text_preview": doc[:100] + "..." if len(doc) > 100 else doc
                })
        
        total_count = eval_count + company_count
        
        return {
            "success": True,
            "total_documents": total_count,
            "evaluation_documents": {
                "count": eval_count,
                "sample_documents": eval_sample_docs
            },
            "company_documents": {
                "count": company_count,
                "sample_documents": company_sample_docs
            },
            "message": f"벡터DB에 총 {total_count}개의 문서가 저장되어 있습니다. (평가기준문서: {eval_count}개, 회사실적문서: {company_count}개)"
        }
    except Exception as e:
        return {
            "success": False,
            "total_documents": 0,
            "evaluation_documents": {"count": 0, "sample_documents": []},
            "company_documents": {"count": 0, "sample_documents": []},
            "message": f"벡터DB 상태 확인 실패: {str(e)}"
        }

@app.delete("/vector-db/clear")
async def clear_vector_db():
    """벡터DB 초기화 (평가기준문서 + 회사실적문서 분리)"""
    try:
        # 기존 컬렉션들 삭제
        try:
            chroma_client.delete_collection("evaluation_documents")
        except:
            pass
        
        try:
            chroma_client.delete_collection("company_documents")
        except:
            pass
        
        # 새 컬렉션들 생성
        global evaluation_collection, company_collection
        evaluation_collection = chroma_client.create_collection(
            name="evaluation_documents",
            metadata={"hnsw:space": "cosine"}
        )
        
        company_collection = chroma_client.create_collection(
            name="company_documents",
            metadata={"hnsw:space": "cosine"}
        )
        
        return {
            "success": True,
            "message": "벡터DB가 성공적으로 초기화되었습니다. (평가기준문서 + 회사실적문서 분리)"
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"벡터DB 초기화 실패: {str(e)}"
        }

async def call_upstage_api(file_content: bytes, filename: str) -> str:
    """Upstage Document Parse API 호출"""
    print(f"🔗 Upstage API 호출 시작: {filename}")
    print(f"🔗 API URL: {UPSTAGE_BASE_URL}")
    print(f"🔗 파일 크기: {len(file_content)} bytes")
    
    headers = {
        "Authorization": f"Bearer {UPSTAGE_API_KEY}"
    }
    
    # 파일 확장자에 따라 MIME 타입 결정
    if filename.lower().endswith('.pdf'):
        mime_type = "application/pdf"
    elif filename.lower().endswith('.docx'):
        mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        mime_type = "application/octet-stream"
    
    files = {
        "document": (filename, file_content, mime_type)
    }
    
    print(f"🔗 요청 헤더: {headers}")
    print(f"🔗 요청 파일: {filename}")
    
    async with httpx.AsyncClient() as client:
        print(f"🔗 HTTP 요청 전송 중...")
        response = await client.post(
            UPSTAGE_BASE_URL,
            headers=headers,
            files=files,
            timeout=30.0
        )
        
        print(f"🔗 HTTP 응답 상태: {response.status_code}")
        print(f"🔗 HTTP 응답 헤더: {dict(response.headers)}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Upstage API 응답 성공!")
            print(f"📄 응답 타입: {type(result)}")
            print(f"📄 응답 키들: {list(result.keys()) if isinstance(result, dict) else 'N/A'}")
            print(f"📄 응답 내용 미리보기: {str(result)[:500]}...")
            
            # 다양한 가능한 키에서 텍스트 추출 시도
            if isinstance(result, dict):
                # Upstage API 응답 구조에 맞게 수정
                if "content" in result and isinstance(result["content"], dict):
                    # content가 딕셔너리인 경우 HTML 추출
                    content_dict = result["content"]
                    if "html" in content_dict:
                        text = content_dict["html"]
                    else:
                        text = str(content_dict)
                else:
                    # 기존 방식
                    text = (result.get("text", "") or 
                           result.get("content", "") or 
                           result.get("data", {}).get("text", "") or
                           result.get("result", "") or
                           result.get("output", "") or
                           result.get("html", ""))
                
                # text가 문자열인지 확인
                if not isinstance(text, str):
                    text = str(text)
            elif isinstance(result, str):
                # result가 문자열인 경우
                text = result
            else:
                # 기타 타입인 경우
                text = str(result)
            
            print(f"📄 최종 추출된 텍스트 길이: {len(text)}자")
            print(f"📄 텍스트 미리보기: {text[:200]}...")
            return text
        elif response.status_code == 413:
            # 파일이 너무 큰 경우 - 페이지 제한 초과
            print(f"⚠️ 파일이 너무 큽니다 (100페이지 초과)")
            print(f"📄 대안: 파일을 분할하거나 다른 방법 사용")
            raise Exception(f"파일이 너무 큽니다. 최대 100페이지까지만 처리 가능합니다. 현재 파일을 분할해주세요.")
        else:
            raise Exception(f"Upstage API 오류: {response.status_code} - {response.text}")

async def generate_detailed_reference(combined_text: str, question_text: str, selected_criteria: dict, best_chunk: dict) -> dict:
    """LLM을 사용하여 구체적인 근거와 출처 분석"""
    try:
        prompt = f"""
        당신은 문서 분석 전문가입니다. 주어진 텍스트에서 특정 기준을 충족하는 구체적인 근거를 찾아 분석해주세요.
        
        **분석할 질문:** {question_text}
        
        **선택된 기준:** {selected_criteria['description']} ({selected_criteria['score']}점)
        
        **분석할 텍스트:**
        {combined_text}
        
        **분석 요청사항:**
        1. 텍스트에서 선택된 기준을 충족하는 구체적인 문장을 찾으세요
        2. 해당 문장이 어떤 문서에서 나왔는지 확인하세요
        3. 왜 이 기준을 충족한다고 판단했는지 설명하세요
        4. 구체적인 인용문을 제공하세요
        
        **답변 형식:**
        근거: [구체적인 인용문과 분석]
        출처: [문서명과 위치]
        위치: [구체적인 문장 위치]
        분석: [왜 이 기준을 충족한다고 판단했는지 설명]
        """
        
        print(f"    🔍 LLM으로 상세 참조출처 분석 중...")
        llm_response = await call_ollama_llm(prompt)
        print(f"    LLM 참조분석 응답: {llm_response[:200]}...")
        
        # LLM 응답에서 정보 추출
        evidence_match = re.search(r'근거:\s*(.+?)(?=\n출처:|$)', llm_response, re.DOTALL)
        source_match = re.search(r'출처:\s*(.+?)(?=\n위치:|$)', llm_response, re.DOTALL)
        location_match = re.search(r'위치:\s*(.+?)(?=\n분석:|$)', llm_response, re.DOTALL)
        analysis_match = re.search(r'분석:\s*(.+?)$', llm_response, re.DOTALL)
        
        result = {}
        if evidence_match:
            result['evidence'] = evidence_match.group(1).strip()
        if source_match:
            result['source'] = source_match.group(1).strip()
        if location_match:
            result['location'] = location_match.group(1).strip()
        if analysis_match:
            result['analysis'] = analysis_match.group(1).strip()
        
        print(f"    ✅ LLM 참조분석 완료: {len(result)}개 정보 추출")
        return result
        
    except Exception as e:
        print(f"    ❌ LLM 참조분석 오류: {e}")
        return {}

async def evaluate_single_question(question: dict, question_index: int) -> dict:
    """단일 질문 평가 (15번 반복 포함)"""
    try:
        print(f"🚀 질문 {question_index + 1} 병렬 평가 시작: {question.get('question_text', '')[:50]}...")
        
        question_text = question.get('question_text', question.get('question', ''))
        if not question_text:
            print(f"  ❌ 질문 {question_index + 1}: 질문 텍스트를 찾을 수 없습니다.")
            return {
                "question_id": question.get('question_id', ''),
                "question_number": question.get('question_number', ''),
                "question_text": question_text,
                "max_score": question.get('max_score', 0),
                "achieved_score": 0,
                "error": "질문 텍스트를 찾을 수 없습니다."
            }
        
        # 1. 질문과 관련된 회사실적문서 청크 검색
        relevant_chunks = search_similar_chunks(question_text, n_results=3, similarity_threshold=0.3)
        print(f"  📊 질문 {question_index + 1}: 회사실적문서 관련 청크 {len(relevant_chunks)}개")
        
        # 2. 배점 기준 가져오기
        scoring_criteria = question.get('scoring_criteria', [])
        print(f"  📋 질문 {question_index + 1}: 배점 기준 {len(scoring_criteria)}개")
        
        # 3. 관련 문서 내용을 정리
        context_text = ""
        if relevant_chunks:
            context_text += "\n=== 회사실적문서 ===\n"
            for i, chunk in enumerate(relevant_chunks):
                filename = chunk.get('filename', f'문서{i+1}')
                context_text += f"\n[회사문서 {i+1} - {filename}]\n{chunk['text'][:800]}\n"
        else:
            context_text += "\n=== 회사실적문서 ===\n관련 회사실적문서를 찾을 수 없습니다.\n"
        
        context_text += "\n=== 평가기준문서 ===\n평가기준문서 검색이 비활성화되었습니다.\n"
        
        # 4. 배점 기준 텍스트 생성
        criteria_text = ""
        for i, criteria in enumerate(scoring_criteria):
            criteria_text += f"{i+1}. {criteria['description']} ({criteria['score']}점)\n"
        
        # 5. 15번 반복 실행
        max_attempts = 15
        score_counts = {}
        score_responses = {}
        
        print(f"  🔄 질문 {question_index + 1}: 15번 반복 실행 시작...")
        
        # 관련 청크들을 하나의 텍스트로 합치기
        combined_text = ""
        chunk_details = []
        
        for i, chunk in enumerate(relevant_chunks):
            filename = chunk.get('filename', 'unknown')
            text = chunk['text']
            similarity = chunk.get('similarity', 0)
            chunk_id = chunk.get('id', f'chunk_{i+1}')
            
            chunk_info = {
                'index': i + 1,
                'filename': filename,
                'text': text,
                'similarity': similarity,
                'chunk_id': chunk_id,
                'start_pos': text[:50] + "..." if len(text) > 50 else text,
                'end_pos': "..." + text[-50:] if len(text) > 50 else text,
                'source': 'company_documents'
            }
            chunk_details.append(chunk_info)
            
            combined_text += f"""
[회사문서 {i+1} - {filename}]
청크 ID: {chunk_id}
유사도: {similarity:.3f}
내용: {text}
---
"""
        
        if not combined_text.strip():
            combined_text = "관련 문서를 찾을 수 없습니다."
        
        # 15번 반복 실행
        for attempt in range(max_attempts):
            try:
                # LLM으로 통합 텍스트 분석 (약간의 랜덤성 추가)
                import random
                modified_text = combined_text
                if attempt > 0:
                    if len(combined_text) > 1000:
                        parts = combined_text.split('\n---\n')
                        if len(parts) > 1:
                            selected_parts = random.sample(parts, min(len(parts), max(1, len(parts)//2 + 1)))
                            modified_text = '\n---\n'.join(selected_parts)
                
                current_score = await calculate_llm_based_score(modified_text, question_text, scoring_criteria)
                
                # 점수 카운트
                if current_score not in score_counts:
                    score_counts[current_score] = 0
                    score_responses[current_score] = []
                score_counts[current_score] += 1
                
                response = f"점수: {current_score}점"
                score_responses[current_score].append(response)
                
            except Exception as e:
                print(f"  ❌ 질문 {question_index + 1} {attempt + 1}번째 실행 오류: {e}")
                if 0 not in score_counts:
                    score_counts[0] = 0
                    score_responses[0] = []
                score_counts[0] += 1
                score_responses[0].append("점수: 0점 (오류)")
        
        # 최종 결과 선택
        if score_counts:
            most_common_score = max(score_counts, key=score_counts.get)
            most_common_count = score_counts[most_common_score]
            
            print(f"  🏆 질문 {question_index + 1}: 15번 실행 완료")
            print(f"  📊 질문 {question_index + 1}: 점수 분포 {dict(sorted(score_counts.items(), key=lambda x: x[1], reverse=True))}")
            print(f"  🎯 질문 {question_index + 1}: 가장 많이 나온 점수 {most_common_score}점 ({most_common_count}번)")
            
            current_score = most_common_score
            
            # 해당 점수에 맞는 기준 찾기
            selected_criteria = None
            for criteria in scoring_criteria:
                if criteria['score'] == current_score:
                    selected_criteria = criteria
                    break
            
            if not selected_criteria:
                selected_criteria = min(scoring_criteria, key=lambda x: abs(x['score'] - current_score))
            
            # LLM이 분석한 구체적인 근거와 출처 생성
            best_chunk = max(chunk_details, key=lambda x: x['similarity']) if chunk_details else None
            llm_analysis = await generate_detailed_reference(combined_text, question_text, selected_criteria, best_chunk)
            
            # 참조 정보 생성
            evidence_text = llm_analysis.get('evidence', f"15번 반복 분석 결과, {selected_criteria['description']} 기준을 충족하는 내용을 발견")
            source_text = llm_analysis.get('source', "벡터 검색 결과")
            location_text = llm_analysis.get('location', "관련 문서 청크")
            
            # enhanced_reference 생성
            max_possible_score = question.get('max_score', 0)
            score_percentage = round((current_score / max_possible_score) * 100, 1) if max_possible_score > 0 else 0
            
            if current_score == max_possible_score:
                score_status = "🎯 만점 달성"
            elif current_score > max_possible_score * 0.7:
                score_status = "✅ 양호"
            elif current_score > max_possible_score * 0.3:
                score_status = "⚠️ 보통"
            else:
                score_status = "❌ 미흡"
            
            enhanced_reference = {
                "text": llm_analysis.get('evidence', evidence_text),
                "source": llm_analysis.get('source', source_text),
                "chunk_index": 0,
                "score_info": f"{score_status} | {current_score}점 / {max_possible_score}점 ({score_percentage}%)",
                "criteria_info": f"선택된 보기: {selected_criteria['description'] if selected_criteria else '없음'}",
                "confidence_info": f"신뢰도: {most_common_count / max_attempts:.2f} ({'높음' if most_common_count / max_attempts > 0.7 else '보통' if most_common_count / max_attempts > 0.4 else '낮음'})",
                "location": llm_analysis.get('location', location_text),
                "llm_analysis": llm_analysis.get('analysis', 'LLM 분석 결과 없음'),
                "detailed_evidence": llm_analysis.get('evidence', '구체적인 근거 없음'),
                "reasoning": f"LLM이 '{selected_criteria['description'][:50]}...' 기준을 충족한다고 판단한 이유: {llm_analysis.get('analysis', '분석 없음')}"
            }
            
            # 평가 결과 반환
            evaluation_result = {
                "question_id": question.get('question_id', ''),
                "question_number": question.get('question_number', ''),
                "question_text": question_text,
                "max_score": question.get('max_score', 0),
                "achieved_score": current_score,
                "scoring_info": {
                    "max_possible_score": question.get('max_score', 0),
                    "achieved_score": current_score,
                    "score_percentage": score_percentage,
                    "scoring_criteria": question.get('scoring_criteria', [])
                },
                "matched_criteria": selected_criteria,
                "reference_info": enhanced_reference,
                "confidence": most_common_count / max_attempts,
                "is_no_match": False,
                "debug_info": {
                    "matching_method": "회사실적문서 벡터 매칭 (병렬 처리)",
                    "extracted_options": len(scoring_criteria),
                    "company_documents_used": len(relevant_chunks),
                    "evaluation_criteria_used": 0,
                    "llm_reference_analysis": llm_analysis,
                    "score_distribution": dict(sorted(score_counts.items(), key=lambda x: x[1], reverse=True)),
                    "matching_reason": f"병렬 처리된 회사실적문서 벡터 매칭 결과, 회사문서 {len(relevant_chunks)}개를 분석하여 '{selected_criteria['description'][:50]}...' 기준을 충족하는 내용을 발견하여 {current_score}점 선택. LLM 분석 근거: {llm_analysis.get('evidence', evidence_text)[:100]}..."
                }
            }
            
            print(f"  ✅ 질문 {question_index + 1} 평가 완료: {current_score}점")
            return evaluation_result
        
        else:
            print(f"  ⚠️ 질문 {question_index + 1}: 유효한 응답이 없음")
            return {
                "question_id": question.get('question_id', ''),
                "question_number": question.get('question_number', ''),
                "question_text": question_text,
                "max_score": question.get('max_score', 0),
                "achieved_score": 0,
                "error": "유효한 응답이 없습니다."
            }
            
    except Exception as e:
        print(f"  ❌ 질문 {question_index + 1} 평가 오류: {e}")
        return {
            "question_id": question.get('question_id', ''),
            "question_number": question.get('question_number', ''),
            "question_text": question_text,
            "max_score": question.get('max_score', 0),
            "achieved_score": 0,
            "error": str(e)
        }

async def call_ollama_llm(prompt: str) -> str:
    """Ollama LLM 호출"""
    try:
        # 시스템 메시지 추가로 일관성 보장
        system_message = """당신은 문서 평가 전문가입니다. 
        - 같은 입력에 대해서는 항상 같은 출력을 제공해야 합니다.
        - 분석 과정을 정확히 따라 일관된 판단을 하세요.
        - 불확실한 경우 보수적으로 낮은 점수를 선택하세요.
        - 근거는 반드시 텍스트에서 직접 인용하세요."""
        
        full_prompt = f"{system_message}\n\n{prompt}"
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": OLLAMA_MODEL,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.01,  # 매우 낮은 온도로 일관성 극대화
                        "top_p": 0.8,        # 더 제한적인 토큰 선택
                        "repeat_penalty": 1.2,  # 반복 방지 강화
                        "top_k": 10          # 상위 10개 토큰만 고려
                    }
                },
                timeout=60.0
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "")
            else:
                raise Exception(f"Ollama API 오류: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Ollama LLM 호출 실패: {e}")
        return ""

def extract_questions_from_text(text: str) -> List[Dict[str, Any]]:
    """범용적인 질문과 배점 추출"""
    questions = []
    import re
    from bs4 import BeautifulSoup
    
    try:
        # HTML 파싱 시도
        soup = BeautifulSoup(text, 'html.parser')
        
        # 1. 테이블에서 추출 시도
        questions.extend(extract_from_tables(soup))
        
        # 2. HTML이 없거나 테이블에서 추출이 안되면 텍스트에서 직접 추출
        if not questions:
            questions.extend(extract_from_text(text))
            
    except Exception as e:
        print(f"HTML 파싱 오류: {e}")
        # 텍스트에서 직접 추출
        questions.extend(extract_from_text(text))
    
    return questions

def extract_from_tables(soup) -> List[Dict[str, Any]]:
    """테이블에서 질문과 배점 추출"""
    questions = []
    tables = soup.find_all('table')
    
    for table in tables:
        rows = table.find_all('tr')
        if len(rows) < 2:
            continue
            
        print(f"테이블 발견: {len(rows)}개 행")
        
        # 질문과 배점 추출
        current_question = None
        scoring_rows = []
        
        for i, row in enumerate(rows[1:], 1):
            cells = row.find_all('td')
            print(f"행 {i}: {len(cells)}개 셀")
            
            if len(cells) >= 2:
                # 각 셀의 내용 확인
                for j, cell in enumerate(cells):
                    cell_text = cell.get_text(strip=True)
                    print(f"  셀 {j}: '{cell_text[:30]}...'")
                
                # 질문 행 찾기 (첫 번째 셀에 번호가 있는 경우)
                first_cell = cells[0].get_text(strip=True)
                if re.match(r'\d+', first_cell) and len(cells) >= 3:
                    # 이전 질문이 있으면 저장
                    if current_question:
                        current_question['scoring_criteria'] = scoring_rows.copy()
                        questions.append(current_question)
                        print(f"질문 저장: {current_question['question_text'][:30]}... (배점 기준 {len(scoring_rows)}개)")
                    
                    # 새 질문 시작
                    question_num = first_cell
                    question_text = cells[1].get_text(strip=True)
                    max_score_text = cells[2].get_text(strip=True)
                    
                    # 배점 추출
                    max_score = 0
                    if '점' in max_score_text:
                        score_match = re.search(r'(\d+\.?\d*)\s*점', max_score_text)
                        if score_match:
                            max_score = float(score_match.group(1))
                    
                    print(f"새 질문: {question_num} - {question_text[:30]}... ({max_score}점)")
                    
                    current_question = {
                        "question_id": f"q_{question_num}",
                        "question_number": question_num,
                        "question_text": question_text,
                        "question_type": "checklist",
                        "scoring_criteria": [],
                        "max_score": max_score,
                        "confidence": 0.9,
                        "context": f"질문 {question_num}",
                        "raw_text": question_text,
                        "pattern_used": "table_extraction"
                    }
                    scoring_rows = []
                else:
                    # 배점 기준 행 - 첫 번째 셀이 비어있거나 colspan이 있는 경우
                    if current_question and len(cells) >= 2:
                        first_cell = cells[0].get_text(strip=True)
                        
                        # 2개 셀인 경우: 첫 번째가 설명, 두 번째가 점수
                        if len(cells) == 2:
                            criteria_text = first_cell
                            score_text = cells[1].get_text(strip=True)
                        # 3개 셀인 경우: 두 번째가 설명, 세 번째가 점수
                        else:
                            criteria_text = cells[1].get_text(strip=True)
                            score_text = cells[2].get_text(strip=True)
                        
                        print(f"  배점 기준 분석:")
                        print(f"    first_cell: '{first_cell}'")
                        print(f"    criteria_text: '{criteria_text}'")
                        print(f"    score_text: '{score_text}'")
                        
                        # ①②③④ 패턴 확인 (첫 번째 셀이 비어있거나 ①②③④가 있는 경우)
                        if (not first_cell or any(char in first_cell for char in ['①', '②', '③', '④', '⑤']) or 
                            any(char in criteria_text for char in ['①', '②', '③', '④', '⑤'])):
                            
                            # 점수 추출
                            score = 0
                            if '점' in score_text:
                                score_match = re.search(r'(\d+\.?\d*)\s*점', score_text)
                                if score_match:
                                    score = float(score_match.group(1))
                            
                            # 설명과 점수가 바뀌어 있는 경우 수정
                            if score == 0 and '점' in criteria_text:
                                # criteria_text에서 점수 추출
                                score_match = re.search(r'(\d+\.?\d*)\s*점', criteria_text)
                                if score_match:
                                    score = float(score_match.group(1))
                                    # score_text를 설명으로 사용
                                    criteria_text = score_text
                            
                            # 실제 설명 텍스트 사용 (criteria_text가 비어있으면 first_cell 사용)
                            description = criteria_text if criteria_text else first_cell
                            
                            print(f"    최종 description: '{description}'")
                            print(f"    최종 score: {score}")
                            
                            if description and score >= 0:
                                scoring_rows.append({
                                    "description": description,
                                    "score": score,
                                    "pattern_used": "table_extraction"
                                })
                                print(f"배점 기준 추가: {description[:30]}... ({score}점)")
        
        # 마지막 질문 저장
        if current_question:
            current_question['scoring_criteria'] = scoring_rows
            questions.append(current_question)
            print(f"마지막 질문 저장: {current_question['question_text'][:30]}... (배점 기준 {len(scoring_rows)}개)")
    
    return questions

def extract_from_text(text: str) -> List[Dict[str, Any]]:
    """텍스트에서 직접 질문과 배점 추출"""
    questions = []
    import re
    
    # 질문 패턴들 (다양한 형태 지원)
    question_patterns = [
        r'(\d+)\s*[\.\)]\s*([^?]+[?])',  # 1. 질문내용? 또는 1) 질문내용?
        r'질문\s*(\d+)[:：]\s*([^?]+[?])',  # 질문1: 질문내용?
        r'(\d+)\s*-\s*([^?]+[?])',  # 1- 질문내용?
    ]
    
    # 배점 패턴들
    scoring_patterns = [
        r'[①②③④⑤⑥⑦⑧⑨⑩]\s*([^①②③④⑤⑥⑦⑧⑨⑩]+?)(?=\s*[①②③④⑤⑥⑦⑧⑨⑩]|$)',
        r'(\d+)\s*[\.\)]\s*([^①②③④⑤⑥⑦⑧⑨⑩]+?)(?=\s*[①②③④⑤⑥⑦⑧⑨⑩]|$)',
    ]
    
    # 질문 찾기
    for pattern in question_patterns:
        matches = re.finditer(pattern, text, re.MULTILINE | re.DOTALL)
        for match in matches:
            question_num = match.group(1)
            question_text = match.group(2).strip()
            
            if len(question_text) > 10:  # 너무 짧은 텍스트 제외
                # 해당 질문 주변 텍스트에서 배점 기준 찾기
                start_pos = max(0, match.start() - 500)
                end_pos = min(len(text), match.end() + 1000)
                context = text[start_pos:end_pos]
                
                scoring_criteria = []
                
                # 배점 기준 추출
                for scoring_pattern in scoring_patterns:
                    scoring_matches = re.finditer(scoring_pattern, context, re.MULTILINE | re.DOTALL)
                    for scoring_match in scoring_matches:
                        criteria_text = scoring_match.group(1).strip()
                        if len(criteria_text) > 5:  # 너무 짧은 텍스트 제외
                            # 점수 추출 (숫자.숫자 패턴)
                            score_match = re.search(r'(\d+\.?\d*)\s*점', criteria_text)
                            score = float(score_match.group(1)) if score_match else 0.0
                            
                            scoring_criteria.append({
                                "description": criteria_text,
                                "score": score,
                                "pattern_used": "text_extraction"
                            })
                
                if scoring_criteria:
                    max_score = max([c["score"] for c in scoring_criteria])
                else:
                    max_score = 0
                
                questions.append({
                    "question_id": f"q_{question_num}",
                    "question_number": question_num,
                    "question_text": question_text,
                    "question_type": "checklist",
                    "scoring_criteria": scoring_criteria,
                    "max_score": max_score,
                    "confidence": 0.8,
                    "context": f"질문 {question_num}",
                    "raw_text": question_text,
                    "pattern_used": "text_extraction"
                })
    
    return questions

async def extract_evaluation_criteria_with_llm(text: str) -> Dict[str, Any]:
    """LLM을 사용하여 평가기준 및 해설 추출"""
    try:
        # 텍스트 길이 제한 (토큰 제한 고려)
        text_sample = text[:3000] if len(text) > 3000 else text
        
        prompt = f"""
        다음 문서에서 평가기준과 배점을 추출해주세요.
        
        **문서 내용:**
        {text_sample}
        
        **추출할 내용:**
        1. 질문: 평가할 질문
        2. 배점 기준: 각 기준과 점수
        
        **답변 형식:**
        질문: [질문 내용]
        배점기준:
        1. [기준1 내용] (2.0점)
        2. [기준2 내용] (1.5점)
        3. [기준3 내용] (1.0점)
        4. [기준4 내용] (0.0점)
        
        **중요사항:**
        - 배점 기준이 없으면 "없음"으로 표시
        - 정확한 내용만 추출하세요
        - 문서에서 직접 찾은 내용만 사용하세요
        - 점수는 0.0, 0.5, 1.0, 1.5, 2.0 중에서 선택하세요
        """
        
        print("  🤖 LLM으로 평가기준 추출 중...")
        llm_response = await call_ollama_llm(prompt)
        print(f"  LLM 응답: {llm_response[:200]}...")
        
        # LLM 응답 파싱
        evaluation_criteria = {}
        
        # 질문 추출
        question_patterns = [
            r'질문:\s*(.+?)(?:\n|$)',
            r'질문\s*[:\-]\s*(.+?)(?:\n|$)'
        ]
        
        question_text = ""
        for pattern in question_patterns:
            question_match = re.search(pattern, llm_response, re.IGNORECASE | re.DOTALL)
            if question_match:
                question_text = question_match.group(1).strip()
                if question_text and question_text != "없음":
                    evaluation_criteria['question'] = question_text
                    print(f"  ✅ 질문 추출: {question_text[:50]}...")
                    break
        
        # 배점 기준 추출
        scoring_criteria = []
        scoring_patterns = [
            r'(\d+)\.\s*(.+?)\s*\((\d+\.?\d*)\s*점\)',
            r'(\d+)\.\s*(.+?)\s*\((\d+\.?\d*)\s*점\)',
            r'(\d+)\.\s*(.+?)\s*\((\d+\.?\d*)\s*점\)'
        ]
        
        for pattern in scoring_patterns:
            scoring_matches = re.finditer(pattern, llm_response, re.MULTILINE | re.DOTALL)
            for scoring_match in scoring_matches:
                criteria_text = scoring_match.group(2).strip()
                score = float(scoring_match.group(3))
                
                if len(criteria_text) > 5:  # 너무 짧은 텍스트 제외
                    scoring_criteria.append({
                        "description": criteria_text,
                        "score": score,
                        "pattern_used": "llm_extraction"
                    })
                    print(f"  ✅ 배점 기준 추출: {criteria_text[:30]}... ({score}점)")
        
        evaluation_criteria['scoring_criteria'] = scoring_criteria
        
        # 해설 추출
        explanation_patterns = [
            r'해설:\s*(.+?)(?:\n|$)',
            r'해설\s*[:\-]\s*(.+?)(?:\n|$)',
            r'평가\s*해설:\s*(.+?)(?:\n|$)'
        ]
        
        for pattern in explanation_patterns:
            explanation_match = re.search(pattern, llm_response, re.IGNORECASE | re.DOTALL)
            if explanation_match:
                explanation_text = explanation_match.group(1).strip()
                if explanation_text and explanation_text != "없음" and len(explanation_text) > 5:
                    evaluation_criteria['explanation'] = explanation_text
                    print(f"  ✅ 해설 추출: {explanation_text[:50]}...")
                    break
        
        if not evaluation_criteria:
            print("  ⚠️ 평가기준 및 해설을 찾을 수 없음")
        
        return evaluation_criteria
        
    except Exception as e:
        print(f"LLM 평가기준 추출 오류: {e}")
        return {}

def extract_evaluation_criteria_from_text(text: str) -> Dict[str, Any]:
    """텍스트에서 평가기준 및 해설 추출 (기존 방식 - 백업용)"""
    import re
    from bs4 import BeautifulSoup
    
    evaluation_criteria = {}
    
    try:
        # HTML 파싱
        soup = BeautifulSoup(text, 'html.parser')
        
        # 평가기준 및 해설 패턴 찾기
        patterns = [
            r'평가기준[:\s]*([^가-힣]*[가-힣]+[^가-힣]*)',
            r'해설[:\s]*([^가-힣]*[가-힣]+[^가-힣]*)',
            r'평가\s*기준[:\s]*([^가-힣]*[가-힣]+[^가-힣]*)',
            r'평가\s*해설[:\s]*([^가-힣]*[가-힣]+[^가-힣]*)'
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                criteria_text = match.group(1).strip()
                if len(criteria_text) > 10:  # 너무 짧은 텍스트는 제외
                    if '평가기준' in match.group(0).lower():
                        evaluation_criteria['criteria'] = criteria_text
                    elif '해설' in match.group(0).lower():
                        evaluation_criteria['explanation'] = criteria_text
        
        # 테이블에서 평가기준 찾기
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    first_cell = cells[0].get_text(strip=True)
                    if '평가기준' in first_cell or '해설' in first_cell:
                        criteria_text = ' '.join([cell.get_text(strip=True) for cell in cells[1:]])
                        if len(criteria_text) > 10:
                            if '평가기준' in first_cell:
                                evaluation_criteria['criteria'] = criteria_text
                            elif '해설' in first_cell:
                                evaluation_criteria['explanation'] = criteria_text
        
        # evaluation_criteria가 딕셔너리인지 확인
        if isinstance(evaluation_criteria, dict):
            print(f"추출된 평가기준: {evaluation_criteria.get('criteria', '없음')[:50]}...")
            print(f"추출된 해설: {evaluation_criteria.get('explanation', '없음')[:50]}...")
        else:
            print(f"evaluation_criteria 타입 오류: {type(evaluation_criteria)}")
            print(f"evaluation_criteria 내용: {str(evaluation_criteria)[:100]}...")
        
    except Exception as e:
        print(f"평가기준 추출 오류: {e}")
    
    return evaluation_criteria

@app.post("/evaluation-standard/")
async def upload_evaluation_standard(file: UploadFile = File(...)):
    """평가기준문서 업로드 (질문+배점+평가기준)"""
    try:
        print(f"평가기준문서 업로드됨: {file.filename}")
        
        # 파일 타입 확인
        if not file.filename.lower().endswith(('.pdf', '.docx')):
            return {
                "success": False,
                "message": "PDF 또는 DOCX 파일만 지원됩니다.",
                "file_name": file.filename
            }
        
        # 파일 처리 (Upstage Document Parse 사용)
        print("평가기준문서 파싱 중...")
        extracted_text = await process_file(file)
        
        print(f"추출된 텍스트 길이: {len(extracted_text)}")
        print(f"텍스트 미리보기: {extracted_text[:500]}")
        
        # 질문과 배점 추출
        questions = extract_questions_from_text(extracted_text)
        print(f"추출된 질문 수: {len(questions)}")
        
        # 평가기준 추출 (LLM 사용)
        evaluation_criteria = await extract_evaluation_criteria_with_llm(extracted_text)
        
        # 각 질문에 평가기준 및 해설 추가
        for question in questions:
            question['evaluation_criteria'] = evaluation_criteria
            # 평가기준 및 해설을 벡터DB에 저장
            store_evaluation_criteria_in_vector_db(evaluation_criteria, question['question_id'])
        
        # 디버깅: 각 질문의 배점 기준 확인
        for i, q in enumerate(questions):
            print(f"질문 {i+1}: {q['question_text'][:50]}...")
            print(f"  배점 기준 수: {len(q['scoring_criteria'])}")
            print(f"  평가기준: {q['evaluation_criteria'].get('criteria', '없음')[:30]}...")
            print(f"  해설: {q['evaluation_criteria'].get('explanation', '없음')[:30]}...")
            for j, criteria in enumerate(q['scoring_criteria']):
                print(f"    {j+1}. {criteria['description'][:30]}... ({criteria['score']}점)")
        
        return {
            "success": True,
            "message": f"{len(questions)}개의 평가기준을 성공적으로 추출했습니다.",
            "file_type": "evaluation_standard",
            "total_questions": len(questions),
            "questions": questions,
            "evaluation_criteria": evaluation_criteria,
            "file_name": file.filename,
            "file_extension": file.filename.split('.')[-1].lower()
        }
        
    except Exception as e:
        import traceback
        print(f"오류 발생: {str(e)}")
        print(f"상세 에러 정보:")
        print(traceback.format_exc())
        return {
            "success": False,
            "message": f"평가기준문서 파싱 중 오류가 발생했습니다: {str(e)}",
            "file_name": file.filename
        }

@app.post("/company-documents/")
async def upload_company_documents(files: List[UploadFile] = File(...)):
    """회사실적문서들 업로드 (매뉴얼, 보고서 등)"""
    try:
        print(f"회사실적문서들 {len(files)}개 업로드됨")
        
        all_extracted_text = ""
        processed_files = []
        failed_files = []
        
        for file in files:
            try:
                print(f"파일 처리 중: {file.filename}")
                
                # 파일 타입 확인
                if not file.filename.lower().endswith(('.pdf', '.docx')):
                    print(f"지원하지 않는 파일 타입: {file.filename}")
                    failed_files.append({
                        "filename": file.filename,
                        "error": "PDF 또는 DOCX 파일만 지원됩니다."
                    })
                    continue
                
                # 파일 처리 (Upstage Document Parse 사용)
                extracted_text = await process_file(file)
                
                print(f"추출된 텍스트 길이: {len(extracted_text)}")
                print(f"텍스트 미리보기: {extracted_text[:200]}")
                
                # 모든 텍스트 합치기
                all_extracted_text += f"\n\n=== {file.filename} ===\n\n"
                all_extracted_text += extracted_text
                
                # 벡터DB에 저장
                chunks = create_simple_chunks(extracted_text, file.filename)
                if chunks:
                    # 파일명을 document_id로 사용 (더 명확하게)
                    document_id = file.filename.replace('.', '_').replace(' ', '_')
                    # 각 청크에 파일명 정보 추가
                    for chunk in chunks:
                        chunk['document_id'] = document_id
                    store_documents_in_vector_db(chunks, document_id)
                
                processed_files.append({
                    "filename": file.filename,
                    "file_type": file.filename.split('.')[-1].lower(),
                    "text_length": len(extracted_text),
                    "chunks_count": len(chunks),
                    "status": "success"
                })
                
            except Exception as e:
                print(f"파일 {file.filename} 처리 실패: {str(e)}")
                failed_files.append({
                    "filename": file.filename,
                    "error": str(e)
                })
        
        print(f"전체 처리 완료: 성공 {len(processed_files)}개, 실패 {len(failed_files)}개")
        print(f"전체 텍스트 길이: {len(all_extracted_text)}")
        
        return {
            "success": True,
            "message": f"회사실적문서들 {len(processed_files)}개가 성공적으로 분석되었습니다.",
            "file_type": "company_documents",
            "total_files": len(files),
            "processed_files": processed_files,
            "failed_files": failed_files,
            "combined_text": all_extracted_text,
            "processing_time": 2.0
        }
        
    except Exception as e:
        print(f"오류 발생: {str(e)}")
        return {
            "success": False,
            "message": f"회사실적문서들 파싱 중 오류가 발생했습니다: {str(e)}",
            "total_files": 0,
            "processed_files": [],
            "failed_files": [],
            "combined_text": ""
        }

@app.post("/evaluate/")
async def evaluate_performance(request: Dict[str, Any]):
    """회사 실적을 평가 기준과 비교하여 자동 평가 - Ollama LLM 사용 (활동문서만 사용)"""
    try:
        evaluation_criteria = request.get("evaluation_criteria", [])
        company_performance = request.get("company_performance", "")
        
        print(f"자동 평가 시작: {len(evaluation_criteria)}개 기준")
        print(f"회사 실적 텍스트 길이: {len(company_performance)}")
        print(f"📋 평가기준: {len(evaluation_criteria)}개 질문")
        print(f"📄 회사실적문서만 사용하여 평가합니다. (평가기준문서 검색 비활성화 - 질문 자체가 평가기준문서에 포함되어 만점 유발 방지)")
        
        # 병렬 처리로 모든 질문을 동시에 평가
        print(f"🚀 {len(evaluation_criteria)}개 질문을 병렬로 평가 시작...")
        
        # 각 질문을 병렬로 처리
        tasks = []
        for i, question in enumerate(evaluation_criteria):
            task = evaluate_single_question(question, i)
            tasks.append(task)
        
        # 모든 질문을 병렬로 실행
        evaluation_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 예외 처리
        processed_results = []
        for i, result in enumerate(evaluation_results):
            if isinstance(result, Exception):
                print(f"❌ 질문 {i+1} 처리 중 오류: {result}")
                processed_results.append({
                    "question_id": f"q_{i+1}",
                    "question_number": str(i+1),
                    "question_text": f"질문 {i+1}",
                    "max_score": 0,
                    "achieved_score": 0,
                    "error": str(result)
                })
            else:
                processed_results.append(result)
        
        evaluation_results = processed_results
        
        # 총점 계산
        total_score = sum(result.get('achieved_score', 0) for result in evaluation_results)
        max_total_score = sum(result.get('max_score', 0) for result in evaluation_results)
        total_percentage = round((total_score / max_total_score) * 100, 1) if max_total_score > 0 else 0
        
        print(f"✅ 병렬 평가 완료!")
        print(f"📊 총점: {total_score}점 / {max_total_score}점 ({total_percentage}%)")
        print(f"📋 평가된 질문: {len(evaluation_results)}개")
            
            # 6. 15번 반복 실행 + 가장 많이 나온 점수 선택
            print(f"  🔄 15번 반복 실행 시작...")
            
            # 벡터 캐시 기반 평가 (LLM 호출 없이)
            print(f"  🔄 하이브리드 벡터 기반 평가 시작")
            print(f"  📝 질문: {question_text}")
            print(f"  📄 회사실적문서 관련 청크 수: {len(relevant_chunks)}개")
            print(f"  📋 평가기준문서 관련 항목 수: {len(relevant_criteria)}개")
            print(f"  📋 배점 기준 수: {len(scoring_criteria)}개")
            
            # 15번 반복 실행
            max_attempts = 15
            score_counts = {}
            score_responses = {}
            
            print(f"  🔄 {max_attempts}번 반복 실행 시작...")
            
            # 관련 청크들을 하나의 텍스트로 합치기 (상세 정보 포함)
            combined_text = ""
            chunk_details = []  # 청크별 상세 정보 저장
            
            # 회사실적문서 청크들 추가
            for i, chunk in enumerate(relevant_chunks):
                filename = chunk.get('filename', 'unknown')
                text = chunk['text']
                similarity = chunk.get('similarity', 0)
                chunk_id = chunk.get('id', f'chunk_{i+1}')
                
                # 청크 상세 정보 저장
                chunk_info = {
                    'index': i + 1,
                    'filename': filename,
                    'text': text,
                    'similarity': similarity,
                    'chunk_id': chunk_id,
                    'start_pos': text[:50] + "..." if len(text) > 50 else text,
                    'end_pos': "..." + text[-50:] if len(text) > 50 else text,
                    'source': 'company_documents'
                }
                chunk_details.append(chunk_info)
                
                # 통합 텍스트에 상세 정보 포함
                combined_text += f"""
[회사문서 {i+1} - {filename}]
청크 ID: {chunk_id}
유사도: {similarity:.3f}
내용: {text}
---
"""
            
            # 평가기준문서 항목들 추가 (비활성화됨)
            # 평가기준문서 검색이 비활성화되어 있으므로 빈 리스트 처리
            
            if not combined_text.strip():
                combined_text = "관련 문서를 찾을 수 없습니다."
            
            print(f"  📄 통합 텍스트 길이: {len(combined_text)}자")
            print(f"  📊 총 참조 항목 수: {len(chunk_details)}개 (회사문서: {len(relevant_chunks)}개, 평가기준: 0개 - 비활성화)")
            
            # 15번 반복 실행
            for attempt in range(max_attempts):
                try:
                    print(f"  🔄 {attempt + 1}/{max_attempts}번째 실행...")
                    
                    # LLM으로 통합 텍스트 분석 (약간의 랜덤성 추가)
                    import random
                    # 텍스트에 약간의 변화를 주어 다양한 관점에서 분석
                    modified_text = combined_text
                    if attempt > 0:  # 첫 번째 시도 이후부터 약간의 변화
                        # 텍스트 순서를 약간 바꾸거나 일부만 사용
                        if len(combined_text) > 1000:
                            # 텍스트를 여러 부분으로 나누어 랜덤하게 선택
                            parts = combined_text.split('\n---\n')
                            if len(parts) > 1:
                                # 랜덤하게 일부 부분만 선택
                                selected_parts = random.sample(parts, min(len(parts), max(1, len(parts)//2 + 1)))
                                modified_text = '\n---\n'.join(selected_parts)
                    
                    current_score = await calculate_llm_based_score(modified_text, question_text, scoring_criteria)
                    print(f"  📊 {attempt + 1}번째 결과: {current_score}점")
                    
                    # 점수 카운트
                    if current_score not in score_counts:
                        score_counts[current_score] = 0
                        score_responses[current_score] = []
                    score_counts[current_score] += 1
                    
                    # 응답 저장 (간단한 형태)
                    response = f"점수: {current_score}점"
                    score_responses[current_score].append(response)
                    
                except Exception as e:
                    print(f"  ❌ {attempt + 1}번째 실행 오류: {e}")
                    # 오류 시 0점으로 처리
                    if 0 not in score_counts:
                        score_counts[0] = 0
                        score_responses[0] = []
                    score_counts[0] += 1
                    score_responses[0].append("점수: 0점 (오류)")
            
            # 최종 결과 선택
            if score_counts:
                most_common_score = max(score_counts, key=score_counts.get)
                most_common_count = score_counts[most_common_score]
                
                print(f"  🏆 {max_attempts}번 실행 완료")
                print(f"  📊 최종 점수 분포: {dict(sorted(score_counts.items(), key=lambda x: x[1], reverse=True))}")
                print(f"  🎯 가장 많이 나온 배점: {most_common_score}점 ({most_common_count}번)")
                print(f"  📈 점수 다양성: {len(score_counts)}가지 점수 발견")
                
                # 점수 분포 상세 분석
                for score, count in sorted(score_counts.items(), key=lambda x: x[1], reverse=True):
                    percentage = (count / max_attempts) * 100
                    print(f"    - {score}점: {count}번 ({percentage:.1f}%)")
                
                # 가장 많이 나온 점수 사용
                current_score = most_common_score
                
                # 해당 점수에 맞는 기준 찾기
                selected_criteria = None
                for criteria in scoring_criteria:
                    if criteria['score'] == current_score:
                        selected_criteria = criteria
                        break
                
                if not selected_criteria:
                    selected_criteria = min(scoring_criteria, key=lambda x: abs(x['score'] - current_score))
                
                print(f"  🎯 선택된 기준: {selected_criteria['description']} ({selected_criteria['score']}점)")
                
                # 최종 응답 생성
                final_response = f"""
선택된_기준: {scoring_criteria.index(selected_criteria) + 1}
점수: {current_score}
근거: {selected_criteria['description']}
출처: 벡터 검색 결과
상세위치: 관련 문서 청크
신뢰도: {most_common_count / max_attempts:.2f}
"""
                
                print(f"  ✅ 최종 평가 완료!")
                print(f"  📝 최종 응답: {final_response.strip()}")
                
            else:
                print(f"  ⚠️ 유효한 응답이 없음")
                current_score = 0
                selected_criteria = min(scoring_criteria, key=lambda x: x['score'])
                final_response = f"""
선택된_기준: 1
점수: 0
근거: 분석 중 오류가 발생했습니다.
출처: unknown
신뢰도: 0.0
"""
            
            # 결과를 evaluation_results에 추가
            try:
                print(f"  📝 15번 반복 결과를 최종 결과로 사용...")
                
                # 15번 반복에서 얻은 결과 사용
                print(f"  📊 최종 선택된 점수: {current_score}점")
                
                # 15번 반복 결과에서 LLM이 분석한 구체적인 근거 생성
                evidence_text = f"15번 반복 분석 결과, {selected_criteria['description']} 기준을 충족하는 내용을 발견"
                source_text = "벡터 검색 결과"
                location_text = "관련 문서 청크"
                
                # LLM이 분석한 구체적인 근거와 출처 생성
                llm_analysis = await generate_detailed_reference(combined_text, question_text, selected_criteria, best_chunk)
                if llm_analysis:
                    evidence_text = llm_analysis.get('evidence', evidence_text)
                    source_text = llm_analysis.get('source', source_text)
                    location_text = llm_analysis.get('location', location_text)
                
                # 15번 반복 결과에서 선택된 기준 인덱스 계산
                selected_index = scoring_criteria.index(selected_criteria) if selected_criteria in scoring_criteria else 0
                
                # 가장 유사도가 높은 항목 사용 (회사문서 또는 평가기준)
                best_chunk = max(chunk_details, key=lambda x: x['similarity']) if chunk_details else None
                
                # 상세 출처 정보 생성
                if best_chunk:
                    source_type = "회사실적문서" if best_chunk['source'] == 'company_documents' else "평가기준문서"
                    detailed_source = f"{source_type} - {best_chunk['filename']} (ID: {best_chunk['chunk_id']}, 유사도: {best_chunk['similarity']:.3f})"
                    detailed_location = f"{best_chunk['filename']} - {best_chunk['start_pos']} ... {best_chunk['end_pos']}"
                else:
                    detailed_source = source_text
                    detailed_location = location_text
                
                # selected_criteria는 이미 15번 반복에서 설정됨
                
                print(f"  🎯 선택된 기준: {selected_criteria['description']} ({selected_criteria['score']}점)")
                print(f"  📄 근거: {evidence_text[:100]}...")
                print(f"  📁 출처: {detailed_source}")
                print(f"  📍 상세위치: {detailed_location}")
                
                # 최종 응답 생성
                final_response = f"""
선택된_기준: {selected_index + 1}
점수: {current_score}
근거: {evidence_text}
출처: {detailed_source}
상세위치: {detailed_location}
신뢰도: 0.9
"""
                
                print(f"  ✅ LLM 단일 평가 완료!")
                print(f"  📝 최종 응답: {final_response.strip()}")
                
                # 결과 저장
                score_counts = {current_score: 1}
                score_responses = {current_score: [final_response]}
                
            except Exception as e:
                print(f"  ❌ LLM 평가 오류: {e}")
                # 오류 시 기본값
                current_score = 0
                selected_criteria = min(scoring_criteria, key=lambda x: x['score'])
                final_response = f"""
선택된_기준: 1
점수: 0
근거: 분석 중 오류가 발생했습니다.
출처: unknown
신뢰도: 0.0
"""
                score_counts = {0: 1}
                score_responses = {0: [final_response]}
            
            # 최종 결과 선택
            if score_counts:
                most_common_score = max(score_counts, key=score_counts.get)
                most_common_count = score_counts[most_common_score]
                
                print(f"  🏆 벡터 캐시 평가 완료: {max_attempts}번 실행")
                print(f"  📊 최종 점수 분포: {dict(sorted(score_counts.items(), key=lambda x: x[1], reverse=True))}")
                print(f"  🎯 가장 많이 나온 배점: {most_common_score}점 ({most_common_count}번)")
                
                # 가장 많이 나온 점수의 응답 중 가장 긴 것 선택
                best_response = max(score_responses[most_common_score], key=len)
                llm_response = best_response
            else:
                print(f"  ⚠️ 유효한 응답이 없음")
                llm_response = None
            
            # 4. 15번 반복 결과를 바로 사용
            best_score = current_score
            best_criteria = selected_criteria
            best_reference = None
            confidence = most_common_count / max_attempts if score_counts else 0.0
            
            # 점수 검증 및 제한
            max_possible_score = question.get('max_score', 0)
            if best_score > max_possible_score:
                print(f"  ⚠️ LLM 점수({best_score})가 최대 점수({max_possible_score})를 초과하여 제한합니다.")
                best_score = max_possible_score
            
            print(f"  📊 15번 반복 최종 결과:")
            print(f"  🎯 선택된 점수: {best_score}점")
            print(f"  📋 선택된 기준: {best_criteria['description'][:50]}...")
            print(f"  🔢 신뢰도: {confidence:.2f}")
            # 15번 반복 결과에서 참조 정보 생성
            best_reference = {
                "text": evidence_text,
                "source": source_text,
                "chunk_index": 0,
                "similarity": confidence,
                "detailed_source": detailed_source,
                "location": detailed_location
            }
            
            print(f"  📄 참조 정보 생성:")
            print(f"  📝 근거: {evidence_text[:100]}...")
            print(f"  📁 출처: {detailed_source}")
            print(f"  📍 위치: {detailed_location}")
            
            # 5. 기본값 설정 (15번 반복 결과가 없는 경우)
            if best_score == 0 and best_criteria is None:
                print(f"  ⚠️ 15번 반복 결과가 없음")
                # 가장 낮은 점수 기준을 기본값으로 사용
                best_criteria = min(scoring_criteria, key=lambda x: x['score'])
                best_score = best_criteria['score']
                confidence = 0.1
                best_reference = {
                    "text": "15번 반복 분석 실패, 기본값 사용",
                    "source": "시스템",
                    "chunk_index": 0
                }
                print(f"  ⚠️ 기본값 적용: {best_criteria['description'][:30]}... ({best_score}점)")
            
            print(f"  ✅ 하이브리드 매칭 완료: {best_criteria['description'][:30]}... (점수: {best_score})")
            
            # 참조 출처에 배점 정보 추가
            enhanced_reference = None
            if best_reference:
                # 배점 비율 계산
                score_percentage = round((best_score / max_possible_score) * 100, 1) if max_possible_score > 0 else 0
                
                # 배점 상태 결정
                if best_score == max_possible_score:
                    score_status = "🎯 만점 달성"
                elif best_score > max_possible_score * 0.7:
                    score_status = "✅ 양호"
                elif best_score > max_possible_score * 0.3:
                    score_status = "⚠️ 보통"
                else:
                    score_status = "❌ 미흡"
                
                # LLM 분석 결과를 enhanced_reference에 포함
                llm_analysis = llm_analysis if 'llm_analysis' in locals() else {}
                
                enhanced_reference = {
                    "text": llm_analysis.get('evidence', best_reference.get("text", "")),
                    "source": llm_analysis.get('source', best_reference.get("detailed_source", best_reference.get("source", ""))),
                    "chunk_index": best_reference.get("chunk_index", 0),
                    "score_info": f"{score_status} | {best_score}점 / {max_possible_score}점 ({score_percentage}%)",
                    "criteria_info": f"선택된 보기: {best_criteria['description'] if best_criteria else '없음'}" if best_criteria else "선택된 보기: 없음",
                    "confidence_info": f"신뢰도: {confidence:.2f} ({'높음' if confidence > 0.7 else '보통' if confidence > 0.4 else '낮음'})",
                    "location": llm_analysis.get('location', best_reference.get("location", "")),
                    "llm_analysis": llm_analysis.get('analysis', 'LLM 분석 결과 없음'),
                    "detailed_evidence": llm_analysis.get('evidence', '구체적인 근거 없음'),
                    "reasoning": f"LLM이 '{best_criteria['description'][:50]}...' 기준을 충족한다고 판단한 이유: {llm_analysis.get('analysis', '분석 없음')}"
                }
                
                print(f"  ✅ enhanced_reference 생성 완료:")
                print(f"  📝 text: {enhanced_reference['text'][:50]}...")
                print(f"  📁 source: {enhanced_reference['source']}")
                print(f"  📍 location: {enhanced_reference['location']}")
                print(f"  🤖 LLM 분석: {enhanced_reference.get('llm_analysis', '없음')[:100]}...")
                print(f"  🔍 상세 근거: {enhanced_reference.get('detailed_evidence', '없음')[:100]}...")
                print(f"  💭 추론 과정: {enhanced_reference.get('reasoning', '없음')[:100]}...")
            else:
                print(f"  ⚠️ best_reference가 없어서 enhanced_reference를 생성할 수 없습니다.")
            
            # 평가 결과 저장
            # 디버깅: enhanced_reference 상태 확인
            print(f"  🔍 enhanced_reference 상태: {enhanced_reference is not None}")
            if enhanced_reference:
                print(f"  📄 enhanced_reference 내용: {enhanced_reference}")
            else:
                print(f"  ⚠️ enhanced_reference가 None입니다!")
            
            evaluation_result = {
                "question_id": question.get('question_id', ''),
                "question_number": question.get('question_number', ''),
                "question_text": question_text,
                "max_score": question.get('max_score', 0),
                "achieved_score": best_score,
                "scoring_info": {
                    "max_possible_score": question.get('max_score', 0),
                    "achieved_score": best_score,
                    "score_percentage": round((best_score / question.get('max_score', 1)) * 100, 1) if question.get('max_score', 0) > 0 else 0,
                    "scoring_criteria": question.get('scoring_criteria', [])
                },
                "matched_criteria": best_criteria,
                "reference_info": enhanced_reference,
                "confidence": confidence,
                "is_no_match": False,
                "debug_info": {
                    "matching_method": "회사실적문서 벡터 매칭 (평가기준문서 검색 비활성화)",
                    "llm_response": llm_response,
                    "extracted_options": len(scoring_criteria),
                    "company_documents_used": len(relevant_chunks),
                    "evaluation_criteria_used": 0,
                    "llm_reference_analysis": llm_analysis if 'llm_analysis' in locals() else {},
                    "matching_reason": f"회사실적문서 벡터 매칭 결과, 회사문서 {len(relevant_chunks)}개를 분석하여 '{best_criteria['description'][:50]}...' 기준을 충족하는 내용을 발견하여 {best_score}점 선택. LLM 분석 근거: {llm_analysis.get('evidence', evidence_text)[:100]}... (평가기준문서 검색은 질문 자체가 평가기준문서에 포함되어 만점 유발하므로 비활성화)"
                }
            }
            
            evaluation_results.append(evaluation_result)
        
        return {
            "success": True,
            "message": "자동 평가가 완료되었습니다.",
            "evaluation_results": evaluation_results,
            "evaluation_time": 1.0
        }
        
    except Exception as e:
        import traceback
        print(f"평가 중 오류 발생: {str(e)}")
        print(f"오류 상세: {traceback.format_exc()}")
        return {
            "success": False,
            "message": f"자동 평가 중 오류가 발생했습니다: {str(e)}",
            "evaluation_results": [],
            "total_score": 0,
            "max_total_score": 0,
            "total_percentage": 0
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)