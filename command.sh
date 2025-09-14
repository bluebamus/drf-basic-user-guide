#!/bin/bash

# --- 설정 ---
# 1. Gemini가 실제로 처리할 프롬프트 목록을 정의합니다.
#    요청에 따라 1번 항목을 다시 프롬프트 목록에 추가했습니다.
PROMPTS=(
  "1. 출력되는 모든 로그는 한글로 만들어주고, 작업에 대해서는 HISTORY1.rm 문서에 누적으로 어떤 작업을 했는지 순차적으로 파일 및 코드 내용을 업데이트 해줘. 만약 에러가 발생했다면, 로그를 수정해 문제가 있었던 부분은 삭제 및 새로운 작업이 순차적으로 쌓이게 만들어줘. 3번 이상의 동일한 위치에서의 에러는 TESTERROR1.md에 누적해서 작성해줘. 이 로그에서는 문제가 있더라도 삭제 없이 누적해서 로그를 작성해줘. 동작을 수행할 때에는 대기시간이 길어지는 것을 방지하기 위해 현재 어떤 동작을 하는지 자세히 출력하고 해당 로그를 문서에 업데이트 해줘."
  "sample, sns_auth app 별로 test 케이스들이 view에 맞춰 잘 맞춰져 있는지, 적절한 app에 구현이 되어 있는지 확인하고 pytest 및 커버리지를 수행하는 방법에 대해 자세히 설명해줘. 100% 커버리지를 달성하는 코드 예시를 포함해줘."
  "pyproject.toml 의존성을 확인하고, 시리얼라이저 및 뷰 확장용 패키지(drf-flex-fields, drf-writable-nested, drf-extra-fields, django-filter, drf-nested-routers, drf-spectacular)를 uv add로 설치/업데이트하는 쉘 명령어를 알려줘."
  "Django REST Framework의 settings.py에 REST_FRAMEWORK 설정을 추가하는 예시 코드를 작성해줘. 필터, 검색, 정렬, 페이지네이션, 인증, 권한, 쓰로틀링, 렌더러, drf-spectacular 스키마 설정이 모두 포함되어야 해."
  "DRF 시리얼라이저를 확장하는 방법을 설명하고, drf-flex-fields(동적 필드), drf-writable-nested(중첩 쓰기), drf-extra-fields(특수 필드)를 모두 통합하여 '읽기/쓰기/확장'을 지원하는 고급 시리얼라이저 예시 코드를 작성해줘."
  "DRF의 APIView를 사용하여 API를 구현하는 예시 코드를 작성해줘. get/post/put/patch/delete 표준 메서드와 함께 인증, 권한, 쓰로틀링, JSON 렌더러, lookup_field, 페이지네이션, 필터, 검색, 정렬 기능이 모두 포함되어야 해."
  "DRF의 GenericView(ListCreateAPIView, RetrieveUpdateDestroyAPIView)를 사용하여 API를 구현하는 실무적인 예시 코드를 작성해줘. 필터, 검색, 정렬, 페이지네이션과 권한, 쓰로틀링, lookup 동작이 포함되어야 해."
  "DRF의 ViewSet을 사용하여 API를 구현하는 고급 예시 코드를 작성해줘. 액션별 시리얼라이저 선택, @action을 사용한 커스텀 액션, drf-nested-routers를 사용한 중첩 라우팅, 필터, 검색, 정렬, 페이지네이션이 모두 통합된 코드를 보여줘."
  "drf-spectacular를 사용하여 OpenAPI 3 스키마, Swagger UI, Redoc 문서를 자동으로 생성하는 방법을 설명하고, URL 설정 예시를 포함해줘."
  "pytest와 pytest-django를 사용하여 DRF API를 테스트하는 방법을 설명해줘. 단위 테스트와 통합 테스트 예시를 포함하고, 실패 시 재시도나 로깅 같은 전략에 대해서도 안내해줘."
)

MAX_RETRIES=30 # 최대 재시도 횟수
RETRY_DELAY=3  # 재시도 전 대기 시간 (초)

# --- 로그 파일 설정 ---
HISTORY_LOG="HISTORY1.rm"
ERROR_LOG="TESTERROR1.md"
TEMP_ERROR_LOG="temp_error_details.log" # gemini 에러 메시지를 임시 저장할 파일

# --- 로그 함수 정의 ---
# 작업 히스토리 로그 기록 함수
log_history() {
  # 날짜와 함께 로그 메시지를 HISTORY_LOG 파일에 추가
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" >> "$HISTORY_LOG"
}

# 3회 이상 실패 시 에러 로그 기록 함수
log_permanent_error() {
  echo "--- [$(date '+%Y-%m-%d %H:%M:%S')] 3회 이상 실패한 작업 ---" >> "$ERROR_LOG"
  echo "프롬프트: $1" >> "$ERROR_LOG"
  echo "마지막 에러 메시지:" >> "$ERROR_LOG"
  # 임시 에러 로그 파일의 내용을 영구 에러 로그에 추가
  if [ -f "$TEMP_ERROR_LOG" ]; then
    cat "$TEMP_ERROR_LOG" >> "$ERROR_LOG"
  else
    echo "상세 에러 메시지를 찾을 수 없습니다." >> "$ERROR_LOG"
  fi
  echo "--------------------------------------------------" >> "$ERROR_LOG"
  echo "" >> "$ERROR_LOG"
}

# --- 실행 로직 ---
# 로그 파일 초기화 또는 생성
echo "### 작업 히스토리 ###" > "$HISTORY_LOG"
if [ ! -f "$ERROR_LOG" ]; then
    echo "### 영구 실패 에러 로그 ###" > "$ERROR_LOG"
fi

# 'PROMPTS' 배열에 있는 각 프롬프트를 순서대로 처리하기 위한 외부 루프
for i in "${!PROMPTS[@]}"; do
  TASK_NUM=$((i+1))
  PROMPT_TEXT="${PROMPTS[$i]}"
  OUTPUT_FILE="result_$((TASK_NUM)).txt"
  
  CURRENT_TASK_INFO="[${TASK_NUM}번째 작업] 프롬프트: \"${PROMPT_TEXT:0:50}...\""
  echo "--- ${CURRENT_TASK_INFO} ---"
  log_history "작업 시작: ${CURRENT_TASK_INFO}"
  
  ATTEMPT=1
  # 각 프롬프트에 대한 재시도를 처리하는 내부 루프
  while [ $ATTEMPT -le $MAX_RETRIES ]; do
    
    echo "현재 동작: Gemini API 호출 시도 (${ATTEMPT}/${MAX_RETRIES})..."
    log_history "  - Gemini API 호출 시도 (${ATTEMPT}/${MAX_RETRIES})"

    # [업데이트된 부분]
    # --yolo 플래그가 추가되었습니다.
    # 이 플래그는 Gemini가 파일 수정/생성 등 시스템 변경을 제안할 때,
    # 사용자 확인 없이 자동으로 'yes'를 입력하여 작업을 허가합니다.
    # 'You Only Live Once' 모드로, 모든 제안을 허가하여 완전한 자동화를 가능하게 합니다.
    gemini --yolo "$PROMPT_TEXT" > "$OUTPUT_FILE" 2> "$TEMP_ERROR_LOG"
    
    # 명령어 실행 결과 확인 ($?는 직전 명령어의 종료 코드를 의미, 0이면 성공)
    if [ $? -eq 0 ]; then
      # 성공 시
      SUCCESS_MSG="✅ 성공했습니다! (시도 횟수: ${ATTEMPT}/${MAX_RETRIES}), 결과는 ${OUTPUT_FILE}에 저장되었습니다."
      echo "$SUCCESS_MSG"
      log_history "작업 성공: ${SUCCESS_MSG}"
      rm -f "$TEMP_ERROR_LOG" # 성공 시 임시 에러 로그 삭제
      break # 재시도 루프 탈출
    else
      # 실패 시
      ERROR_MSG="❌ 실패했습니다. (시도 횟수: ${ATTEMPT}/${MAX_RETRIES})"
      echo "$ERROR_MSG"
      log_history "  - 작업 실패: ${ERROR_MSG}"
      
      # 3번째 실패 시, 영구 에러 로그 파일에 기록
      if [ $ATTEMPT -eq 3 ]; then
          log_permanent_error "$PROMPT_TEXT"
      fi

      # 최대 재시도 횟수 도달 여부 확인
      if [ $ATTEMPT -eq $MAX_RETRIES ]; then
        FINAL_ERROR_MSG="🚨 최대 재시도 횟수(${MAX_RETRIES})에 도달했습니다. 이 작업을 건너뛰고 다음 작업을 시작합니다."
        echo "$FINAL_ERROR_MSG"
        log_history "작업 건너뜀: ${FINAL_ERROR_MSG}"
      else
        RETRY_INFO="⏳ $RETRY_DELAY 초 후 재시도합니다..."
        echo "$RETRY_INFO"
        log_history "  - ${RETRY_INFO}"
        sleep $RETRY_DELAY
      fi
      
      ((ATTEMPT++)) # 시도 횟수 증가
    fi
  done
  
  echo "" # 작업 간 구분을 위한 줄바꿈
done

FINAL_MSG="✅ 모든 작업이 완료되었습니다."
echo "$FINAL_MSG"
log_history "$FINAL_MSG"

