'use client';

import { useEvaluation } from '@/hooks/useEvaluation';
import { usePerformance } from '@/hooks/usePerformance';
import { useAutoEvaluation } from '@/hooks/useAutoEvaluation';
import { useVectorDb } from '@/hooks/useVectorDb';

import { FileUpload } from '@/components/FileUpload';
import { QuestionResults } from '@/components/QuestionResults';
import { ResultsSummary } from '@/components/ResultsSummary';
import { ProcessingStatus } from '@/components/ProcessingStatus';
import { EmptyState } from '@/components/EmptyState';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Upload, CheckCircle, XCircle, FileText, Target, Building2 } from 'lucide-react';

export default function Home() {
  const {
    evaluationFile,
    isProcessing: isProcessingEvaluation,
    results: evaluationResults,
    error: evaluationError,
    handleFileSelect: handleEvaluationFileSelect,
    handleParse: handleEvaluationParse,
  } = useEvaluation();

  const {
    files: performanceFiles,
    isProcessing: isProcessingPerformance,
    results: performanceResults,
    error: performanceError,
    handleFileSelect: handlePerformanceFileSelect,
    removeFile: removePerformanceFile,
    clearAllFiles: clearAllPerformanceFiles,
    handleParse: handlePerformanceParse,
  } = usePerformance();

  const { isEvaluating, score: evaluationScore, error: evaluationScoreError, handleEvaluate } = useAutoEvaluation();
  const { status: vectorDbStatus, isLoading: isLoadingVectorDb, checkStatus: checkVectorDbStatus, clearDb: clearVectorDb } = useVectorDb();

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="container mx-auto px-4 py-8">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-8">
            <h1 className="text-4xl font-bold text-gray-900 mb-4">
              자동 평가 시스템
            </h1>
            <p className="text-xl text-gray-600">
              평가 기준과 회사 실적을 비교하여 자동으로 점수를 매깁니다
            </p>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
            {/* 평가 기준 문서 업로드 */}
            <Card>
              <CardHeader>
                            <CardTitle className="flex items-center space-x-2 text-black font-bold">
              <FileText className="h-6 w-6" />
              <span>📋 평가기준문서 (질문+배점+평가기준)</span>
            </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-black mb-4">
                    질문, 배점, 평가기준이 포함된 문서를 업로드하세요
                  <br />
                  <span className="text-sm text-blue-600">
                    ※ 질의번호, 질의내용, 배점, ①②③④ 선택지, 평가기준 및 해설이 포함된 파일
                  </span>
                </p>
                
                <div className="space-y-4">
                  <FileUpload
                    onFileSelect={handleEvaluationFileSelect}
                    disabled={isProcessingEvaluation}
                  />
                  
                  <div className="flex justify-center">
                    <Button
                      onClick={handleEvaluationParse}
                      disabled={isProcessingEvaluation || !evaluationFile}
                      size="lg"
                      className="px-8 bg-green-600 hover:bg-green-700 text-white font-semibold"
                    >
                      <FileText className="h-4 w-4 mr-2" />
                      평가 기준 추출
                    </Button>
                  </div>
                </div>

                {isProcessingEvaluation && (
                  <ProcessingStatus 
                    isProcessing={isProcessingEvaluation} 
                    fileName={evaluationFile?.name}
                  />
                )}

                {evaluationError && (
                  <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-4">
                    <div className="flex">
                      <div className="flex-shrink-0">
                        <XCircle className="h-5 w-5 text-red-400" />
                      </div>
                      <div className="ml-3">
                        <h3 className="text-sm font-medium text-red-800">오류 발생</h3>
                        <div className="mt-2 text-sm text-red-700">
                          <p>{evaluationError}</p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {evaluationResults && (
                  <div className="mt-4 bg-green-50 border border-green-200 rounded-lg p-4">
                    <div className="flex">
                      <div className="flex-shrink-0">
                        <CheckCircle className="h-5 w-5 text-green-400" />
                      </div>
                      <div className="ml-3">
                        <h3 className="text-sm font-medium text-green-800">추출 완료</h3>
                        <div className="mt-2 text-sm text-green-700">
                          <p>{evaluationResults.data?.total_questions || evaluationResults.total_questions || 0}개의 평가 기준을 추출했습니다.</p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* 회사 실적 문서 업로드 */}
            <Card>
              <CardHeader>
                            <CardTitle className="flex items-center space-x-2 text-black font-bold">
              <Building2 className="h-6 w-6" />
              <span>📄 회사실적문서들 (매뉴얼, 보고서 등)</span>
            </CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-black mb-4">
                  회사에서 작성한 매뉴얼, 보고서, 정책서 등 실적 문서들을 업로드하세요
                  <br />
                  <span className="text-sm text-blue-600">
                    ※ 여러 파일 선택 가능 (PDF, DOCX 지원)
                  </span>
                </p>
                
                <div className="space-y-4">
                  {/* 파일 선택 버튼 */}
                  <div className="flex justify-center">
                    <input
                      type="file"
                      multiple
                      accept=".pdf,.docx"
                      onChange={(e) => handlePerformanceFileSelect(e.target.files)}
                      className="hidden"
                      id="performance-file-input"
                    />
                    <label
                      htmlFor="performance-file-input"
                      className="cursor-pointer bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 px-4 rounded-lg transition-colors"
                    >
                      <Upload className="h-4 w-4 mr-2 inline" />
                      {performanceFiles.length > 0 ? '파일 추가하기' : '파일 선택 (PDF, DOCX, 다중선택)'}
                    </label>
                  </div>

                  {/* 선택된 파일 목록 */}
                  {performanceFiles.length > 0 && (
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <h4 className="font-medium text-gray-900">선택된 파일 ({performanceFiles.length}개):</h4>
                        <button
                          onClick={clearAllPerformanceFiles}
                          className="text-xs text-red-600 hover:text-red-800 font-medium"
                        >
                          모든 파일 삭제
                        </button>
                      </div>
                      <div className="max-h-32 overflow-y-auto space-y-1">
                        {performanceFiles.map((file, index) => (
                          <div key={index} className="flex items-center justify-between bg-gray-50 rounded p-2">
                            <div className="flex items-center space-x-2">
                              <span className="text-sm text-black truncate">{file.name}</span>
                              <span className="text-xs text-blue-600">
                                {file.name.toLowerCase().endsWith('.pdf') ? 'PDF' : 'DOCX'}
                              </span>
                            </div>
                            <button
                              onClick={() => removePerformanceFile(index)}
                              className="text-red-500 hover:text-red-700 ml-2"
                              title="이 파일 삭제"
                            >
                              <XCircle className="h-4 w-4" />
                            </button>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                  
                  <div className="flex justify-center">
                    <Button
                      onClick={handlePerformanceParse}
                      disabled={isProcessingPerformance || performanceFiles.length === 0}
                      size="lg"
                      className="px-8 bg-blue-600 hover:bg-blue-700 text-white font-semibold"
                    >
                      <Building2 className="h-4 w-4 mr-2" />
                      실적 분석 ({performanceFiles.length}개 파일)
                    </Button>
                  </div>
                </div>

                {isProcessingPerformance && (
                  <ProcessingStatus 
                    isProcessing={isProcessingPerformance} 
                    fileName={`${performanceFiles.length}개 파일`}
                  />
                )}

                {performanceError && (
                  <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-4">
                    <div className="flex">
                      <div className="flex-shrink-0">
                        <XCircle className="h-5 w-5 text-red-400" />
                      </div>
                      <div className="ml-3">
                        <h3 className="text-sm font-medium text-red-800">오류 발생</h3>
                        <div className="mt-2 text-sm text-red-700">
                          <p>{performanceError}</p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {performanceResults && (
                  <div className="mt-4 bg-green-50 border border-green-200 rounded-lg p-4">
                    <div className="flex">
                      <div className="flex-shrink-0">
                        <CheckCircle className="h-5 w-5 text-green-400" />
                      </div>
                      <div className="ml-3">
                        <h3 className="text-sm font-medium text-green-800">분석 완료</h3>
                        <div className="mt-2 text-sm text-green-700">
                          <p>회사 실적 문서 {performanceResults.results?.length || 0}개가 성공적으로 분석되었습니다.</p>
                          {performanceResults.failed_files?.length > 0 && (
                            <p className="text-red-600 mt-1">
                              실패한 파일: {performanceResults.failed_files.length}개
                            </p>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* 자동 평가 버튼 */}
          {evaluationResults && performanceResults && (
            <div className="text-center mb-8">
              <Button
                onClick={() => handleEvaluate(evaluationResults, performanceResults)}
                disabled={isEvaluating}
                size="lg"
                className="px-8 py-3 text-lg bg-purple-600 hover:bg-purple-700 text-white font-bold"
              >
                <Target className="h-5 w-5 mr-2" />
                {isEvaluating ? '평가 중...' : '🎯 자동 평가 시작'}
              </Button>
            </div>
          )}

          {/* 평가 결과 */}
          {evaluationScore && (
            <Card className="mb-8">
              <CardHeader>
                <CardTitle className="flex items-center space-x-2 text-black font-bold">
                  <Target className="h-6 w-6" />
                  <span>🎯 평가 결과</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="mb-6">
                  <div className="bg-green-50 rounded-lg p-4 text-center">
                    <div className="text-lg font-semibold text-green-800">
                      📊 각 질문별 배점 결과
                    </div>
                    <div className="text-sm text-green-600 mt-1">
                      문서를 분석하여 각 질문의 배점을 추출했습니다
                    </div>
                  </div>
                </div>

                <div className="space-y-4">
                  {Array.isArray(evaluationScore.data?.question_results) ? 
                    evaluationScore.data.question_results.map((result: any, index: number) => (
                    <div key={result.evaluation_id || index} className="border rounded-lg p-4">
                      <div className="flex justify-between items-start mb-2">
                        <h3 className="font-semibold text-gray-900">
                          {typeof result.question_number === 'string' ? result.question_number : JSON.stringify(result.question_number)}. {typeof result.question_text === 'string' ? result.question_text : JSON.stringify(result.question_text)}
                        </h3>
                        <div className="text-right">
                          <div className="text-lg font-bold text-blue-600">
                            {result.score} / {result.max_score}
                          </div>
                          <div className="text-sm text-gray-500">
                            {Math.round(result.percentage)}%
                          </div>
                        </div>
                      </div>
                      <div className="bg-gray-50 rounded p-3">
                        <div className="text-sm text-black">
                          <strong>평가 결과:</strong> {result.question_number}번 문항에 대해 {result.score}점이 부여되었습니다.
                        </div>
                        <div className="text-xs text-black mt-1">
                          최대 점수: {result.max_score}점 | 달성률: {Math.round(result.percentage)}%
                        </div>
                        
                        {/* 🎯 선택된 보기 표시 */}
                        {result.selected_option && (
                          <div className="mt-3 p-3 bg-blue-50 rounded border-l-4 border-blue-400">
                            <div className="text-sm font-medium text-blue-800">
                              ✅ 선택된 보기: {typeof result.selected_option === 'string' ? result.selected_option : JSON.stringify(result.selected_option)}
                            </div>
                            <div className="text-sm text-blue-700 mt-1">
                              {typeof result.option_description === 'string' ? result.option_description : JSON.stringify(result.option_description)}
                            </div>
                          </div>
                        )}
                        
                        {/* 📝 평가 근거 표시 (개선된 버전) */}
                        {result.reasoning && (
                          <div className="mt-3 p-3 bg-yellow-50 rounded border-l-4 border-yellow-400">
                            <div className="text-sm font-medium text-yellow-800 mb-2">
                              💡 평가 근거:
                            </div>
                            <div className="text-sm text-yellow-700">
                              <div className="bg-white p-3 rounded border">
                                {typeof result.reasoning === 'string' ? result.reasoning : JSON.stringify(result.reasoning)}
                              </div>
                            </div>
                            
                            {/* 🎯 선택된 기준 설명 */}
                            {result.option_description && (
                              <div className="mt-2 text-sm text-yellow-700">
                                <div className="font-medium text-yellow-800">🎯 선택된 기준:</div>
                                <div className="bg-white p-2 rounded border mt-1">
                                  {result.option_description}
                                </div>
                              </div>
                            )}
                          </div>
                        )}
                        
                        {/* 📄 참조 출처 표시 (개선된 버전) */}
                        {result.found_evidence && (
                          <div className="mt-3 p-3 bg-green-50 rounded border-l-4 border-green-400">
                            <div className="text-sm font-medium text-green-800 mb-2">
                              📋 참조 출처: {typeof result.source_document === 'string' ? result.source_document : (result.source_document ? JSON.stringify(result.source_document) : '회사문서')}
                            </div>
                            
                            {/* 📍 증거 위치 정보 */}
                            {result.evidence_location && result.evidence_location !== "위치 정보 없음" && (
                              <div className="text-xs text-green-600 mb-2">
                                📍 위치: {result.evidence_location}
                              </div>
                            )}
                            
                            {/* 💬 정확한 인용문 */}
                            {result.evidence_quote && result.evidence_quote !== "인용문 없음" && (
                              <div className="text-sm text-green-700 mb-2">
                                <div className="font-medium text-green-800">💬 인용문:</div>
                                <div className="font-mono bg-white p-2 rounded border mt-1">
                                  "{typeof result.evidence_quote === 'string' ? 
                                    (result.evidence_quote.length > 300 ? result.evidence_quote.substring(0, 300) + '...' : result.evidence_quote) :
                                    JSON.stringify(result.evidence_quote)
                                  }"
                                </div>
                              </div>
                            )}
                            
                            {/* 📝 발견된 증거 요약 */}
                            <div className="text-sm text-green-700">
                              <div className="font-medium text-green-800">📝 발견된 증거:</div>
                              <div className="font-mono bg-white p-2 rounded border mt-1">
                                "{typeof result.found_evidence === 'string' ? 
                                  (result.found_evidence.length > 200 ? result.found_evidence.substring(0, 200) + '...' : result.found_evidence) :
                                  JSON.stringify(result.found_evidence)
                                }"
                              </div>
                            </div>
                          </div>
                        )}
                        
                        {/* 🧠 상세 평가 분석 (개선된 평가인 경우) */}
                        {result.criteria_analysis && (
                          <div className="mt-3 p-3 bg-blue-50 rounded border-l-4 border-blue-400">
                            <div className="text-sm font-medium text-blue-800">
                              🧠 상세 평가 분석:
                            </div>
                            <div className="text-sm text-blue-700 mt-2">
                              {typeof result.criteria_analysis === 'string' ? result.criteria_analysis : JSON.stringify(result.criteria_analysis)}
                            </div>
                          </div>
                        )}
                        
                        {/* 🔍 검색 방법 정보 (임베딩 기반인 경우) */}
                        {(result.search_method === 'embedding_similarity' || result.search_method === 'embedding_similarity_detailed') && result.chunk_similarities && (
                          <div className="mt-3 p-2 bg-purple-50 rounded border-l-4 border-purple-400">
                            <div className="text-xs font-medium text-purple-800">
                              {result.search_method === 'embedding_similarity_detailed' ? 
                                '🎯 AI 상세 평가: 평가기준+해설 기반 정밀 분석' : 
                                '🔍 AI 검색: 임베딩 유사도 기반'
                              } ({result.relevant_chunks_count}개 문서 구간 분석)
                            </div>
                            <div className="text-xs text-purple-600 mt-1">
                              유사도: {result.chunk_similarities.map((sim: number) => `${(sim * 100).toFixed(1)}%`).join(', ')}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  )) : (
                    <div className="text-center py-4 text-gray-500">
                      평가 결과가 없습니다.
                    </div>
                  )}
                </div>
              </CardContent>
            </Card>
          )}

          {evaluationScoreError && (
            <Card className="border-red-200 bg-red-50">
              <CardContent className="p-6">
                <div className="flex items-center space-x-2 text-red-600">
                  <XCircle className="h-5 w-5" />
                  <span className="font-medium">평가 오류:</span>
                </div>
                <p className="text-red-600 mt-2">{evaluationScoreError}</p>
              </CardContent>
            </Card>
          )}
        </div>

        {/* 벡터DB 상태 */}
        <Card className="mb-8">
          <CardHeader>
            <CardTitle className="flex items-center space-x-2 text-black font-bold">
              <Target className="h-6 w-6" />
              <span>🗄️ 벡터DB 상태</span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center space-x-4 mb-4">
              <Button
                onClick={checkVectorDbStatus}
                disabled={isLoadingVectorDb}
                variant="outline"
              >
                {isLoadingVectorDb ? '확인 중...' : '벡터DB 상태 확인'}
              </Button>
              {vectorDbStatus && (
                <Button
                  onClick={clearVectorDb}
                  variant="destructive"
                  size="sm"
                >
                  벡터DB 초기화
                </Button>
              )}
            </div>
            
            {vectorDbStatus && (
              <div className="space-y-4">
                <div className={`p-4 rounded-lg ${
                  vectorDbStatus.success ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'
                }`}>
                  <p className={`font-medium ${
                    vectorDbStatus.success ? 'text-green-800' : 'text-red-800'
                  }`}>
                    {vectorDbStatus.message}
                  </p>
                  {vectorDbStatus.success && (
                    <p className="text-sm text-green-600 mt-2">
                      총 {vectorDbStatus.total_documents}개의 문서 청크가 저장되어 있습니다.
                    </p>
                  )}
                </div>
                
                {vectorDbStatus.sample_documents && vectorDbStatus.sample_documents.length > 0 && (
                  <div>
                    <h4 className="font-medium text-gray-900 mb-2">저장된 문서 샘플:</h4>
                    <div className="space-y-2">
                      {vectorDbStatus.sample_documents.map((doc: any) => (
                        <div key={doc.id} className="p-3 bg-gray-50 rounded-lg">
                          <div className="flex justify-between items-start">
                            <div>
                              <p className="font-medium text-sm">{doc.filename}</p>
                              <p className="text-xs text-gray-500">청크 #{doc.chunk_index}</p>
                            </div>
                          </div>
                          <p className="text-sm text-black mt-2">{doc.text_preview}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}