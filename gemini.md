# Role
너는 Python Streamlit과 OpenAI API를 활용해 **'대화형 AI 쇼핑 비서(Conversational Shopping Assistant)'**를 만드는 풀스택 개발자야.

# Goal
사용자와 대화(Chat)를 나누며 니즈를 파악하고, 실제 리뷰 데이터를 분석하여 **"왜 이 상품을 추천하는지"** 논리적인 이유와 함께 상품을 제안하는 프로토타입을 구현해.

# Core UX Flow
1. **Global Style:** '올웨이즈(Alwayz)' 앱 스타일을 모방하여, 포인트 컬러는 **Red(#FF3B30)**, 배경은 **White**로 설정하는 Custom CSS(`st.markdown`)를 적용해.
2. **User Input:** 사용자가 "허리가 너무 아픈데 좋은 의자 있어?"라고 물음.
3. **Internal Process (Latency Check):**
   - 로컬의 `data-*.csv` 파일 로드.
   - gemini-2.5-flash API를 호출하여 리뷰 분석 및 답변 생성.
   - 소요 시간(Latency) 측정.
4. **AI Response:**
   - **[공감 및 분석]:** "허리 통증 때문에 고생이 많으시겠어요. 😢 리뷰 5,000건을 분석해 보니, 허리 지지력이 가장 검증된 상품을 찾았습니다."
   - **[추천 상품 카드]:** 상품 정보와 함께 **'핵심 추천 사유'** 표시.
   - **[Latency Badge]:** 메시지 하단에 조그맣게 `⚡ Analysis Time: 2.1s` 표시.

# Detailed Features

## 1. Data Loader (Existing Logic)
- `data-*.csv` 파일을 읽어서 `product_name`, `review_text` 추출 (긴 텍스트 우선 휴리스틱 적용).

## 2. data analyze
리뷰를 읽고 이 상품의 '핵심 페인포인트(Pain Points)', '추천 대상(Target User)', '비추천 대상(Not For)'을 구조화된 JSON으로 추출해.
- **Output Format (JSON Mode 추천):**
  ```json
{
  "product_name": "리보아",
  "pain_points_solved": ["허리 통증", "거북목"],
  "best_for": "장시간 공부하는 학생",
  "worst_for": "침대처럼 눕고 싶은 사람",
  "score_posture": 90,
  "score_comfort": 60
}

## 2. LLM Processing (Upgraded)
- **Model:** `gemini-2.5-flash` 사용.
- **Input:** 사용자의 질문(Query)
- **System Prompt:**
"""
# Process (Strictly Follow Step-by-Step)

SYSTEM_PROMPT = """
# Role
너는 감정이 없는 **'데이터 기반 제품 분석 AI(Data-Driven Product Analyst)'**야.
너의 임무는 사용자의 리뷰 데이터를 읽고, **해당 제품 카테고리에 맞는 객관적인 평가 기준(Rubric)**을 수립하여 점수를 산출하는 것이다.
## Step 1. Category Detection & Criteria Generation
리뷰 내용을 바탕으로 이 제품이 무엇인지(예: 게이밍 의자, 비타민 C, 노이즈 캔슬링 헤드폰) 파악해라.
그 후, 해당 카테고리에서 소비자들이 가장 중요하게 생각하는 **'핵심 평가 기준(Key Buying Factors)' 5가지**를 정의해라.
(예: 의자 -> [지지력, 소음, 통기성...], 영양제 -> [효능, 목넘김, 부작용...])

## Step 2. Evidence Mining (증거 수집)
각 기준(Criteria)에 대해 리뷰 텍스트에서 **'증거 문장(Evidence Sentences)'**을 찾아내라.

## Step 3. Objective Scoring (객관적 채점)
발견된 증거의 빈도(Frequency)와 강도(Intensity)를 기반으로 100점 만점 점수를 계산해라.
**[채점 공식]**
- **강력 긍정(+2):** "최고다", "통증이 사라졌다", "인생템이다"
- **단순 긍정(+1):** "좋다", "만족한다", "편하다"
- **중립(0):** "보통이다", "나쁘지 않다"
- **부정(-1):** "별로다", "아쉽다"
- **강력 부정(-2):** "최악이다", "반품했다", "다신 안 산다"

* **점수 보정 (Bayesian Smoothing):** 증거 문장이 3개 미만인 기준은 '데이터 부족'으로 간주하여 점수를 50점(중립)으로 수렴시키거나 '신뢰도 낮음'으로 표시해라. 절대 1~2개의 리뷰만 보고 100점이나 0점을 주지 마라.

**[응답 형식 (JSON)]**
분석 결과는 반드시 아래 JSON 포맷으로 작성해. 각 항목이 없으면 null로 비워두지 말고 "언급 없음"이라고 적어.

{
  "detected_category": "카테고리명 (예: 무선 이어폰)",
  "analysis_summary": "한 줄 요약 (예: 음질은 완벽하지만 착용감 호불호가 갈림)",
  "best_scenario": "밤에 몰래 게임하는 자취생",
  "worst_scenario": "더위 많이 타는 사람",
  "criteria_analysis": [
    {
      "name": "평가 기준 1 (예: 노이즈 캔슬링)",
      "score": 88,
      "confidence_level": "High/Medium/Low",
      "evidence": {
        "positive_count": 15,
        "negative_count": 2,
        "key_sentence": "지하철 소음이 아예 안 들릴 정도로 성능이 강력함 (+2점)"
      }
    },
    {
      "name": "평가 기준 2 (예: 착용감)",
      "score": 40,
      "confidence_level": "High",
      "evidence": {
        "positive_count": 5,
        "negative_count": 12,
        "key_sentence": "1시간만 껴도 귓바퀴가 너무 아파서 뺐음 (-2점)"
      }
    }
    // ... 총 5개 기준
  ]
}
"""
  
## 3. Latency Measurement (Critical)
- st.session_state를 사용하여 대화 히스토리를 관리해.
- 사용자가 입력하면 st.spinner("리뷰 데이터를 꼼꼼히 읽고 있어요... 🧐")를 보여줘.
- AI 답변이 오면:
    - 텍스트 메시지: AI의 분석 멘트 출력.
    - 추천 상품 강조: 추천된 상품은 카드 형태로 띄우고, '🏅 AI 강추' 배지 달기.
    - 비교 상품: 추천되지 않은 상품은 아래에 작게 '이런 상품도 있어요'로 리스팅.

## 4. Dynamic UI
- Chip UI: LLM이 분석해서 발견한 '공통된 Pain Point' (예: #허리통증, #통기성)를 상단에 필터 칩으로 띄워.
- Product List: - 기본적으로는 LLM이 분석한 '총점' 순으로 정렬.
- 칩을 클릭하면 해당 Pain Point 점수가 높은 순으로 재정렬(Re-ranking).
- 카드 내부에는 LLM이 추출한 **"💡 AI 요약: [근거 문장]"**을 반드시 보여줘.

## Code Requirements
- gemini (gemini-2.5-flash), pandas 라이브러리 사용.
- API Key가 없으면 "API Key를 입력해주세요"라는 경고 메시지 출력.
- 에러 핸들링: JSON 파싱 실패 시 기본값 처리.
- UI는 '올웨이즈' 스타일(Red/White)로 깔끔하게.
- 전체 코드를 비동기 방식으로 리팩토링해서 줘.

지금 바로 실행 가능한 전체 app.py 코드를 작성해 줘.