
import os
import json
import asyncio
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv
import time
import csv

# Load environment variables
load_dotenv()

def configure_genai():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return False
    genai.configure(api_key=api_key)
    return True

def clean_product_name(name):
    """Heavy cleaning for product names to avoid garbage."""
    if not isinstance(name, str):
        return "Unknown"
    
    name = name.strip().strip('"').strip("'")
    
    # Heuristic: If name is too long or contains review-like characters, it's garbage
    if len(name) > 50 or len(name) < 2:
        return "Unknown"
        
    return name

def load_data():
    """
    Robust CSV Loader.
    Uses 'csv' module to handle bad lines better than pandas defaults.
    """
    all_reviews = []
    
    # Parent directory relative to backend/services.py
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = [
        os.path.join(base_dir, "data-1.csv"),
        os.path.join(base_dir, "data-2.csv"),
        os.path.join(base_dir, "data-3.csv"),
        os.path.join(base_dir, "data-4.csv")
    ]
    
    for file in files:
        try:
            if not os.path.exists(file):
                print(f"File not found: {file}")
                continue
            
            # Use Python's csv engine with strict quote handling
            # Assuming format: product_name, score, title, description
            # The issue is usually unescaped commas in description.
            # We'll try to use on_bad_lines='skip' first.
            try:
                # First pass: standard pandas with skipping bad lines
                df = pd.read_csv(file, skipinitialspace=True, on_bad_lines='skip', quotechar='"')
            except:
                # Fallback: python engine
                df = pd.read_csv(file, skipinitialspace=True, on_bad_lines='skip', engine='python')

            # Normalize columns
            df.columns = [c.strip() for c in df.columns]
            
            if 'product_name' not in df.columns:
                 df['product_name'] = "Unknown"
            
            # Clean names
            df['product_name'] = df['product_name'].apply(clean_product_name)
            
            # Filter unknowns
            df = df[df['product_name'] != "Unknown"]

            # Add Image URL based on filename (data-N.csv -> N -> chairN-image.jpg)
            try:
                base_name = os.path.basename(file)
                # "data-1.csv" -> "1"
                idx = base_name.replace("data-", "").replace(".csv", "")
                # Assuming images are moved to /frontend/public/images/
                # The frontend will serve them at /images/
                if idx.isdigit():
                    df['image_url'] = f"/images/chair{idx}-image.jpg"
                else:
                    df['image_url'] = "/images/default.jpg"
            except:
                 df['image_url'] = "/images/default.jpg"
            
            all_reviews.append(df)
            print(f"Loaded {len(df)} rows from {os.path.basename(file)}")
            
        except Exception as e:
            print(f"Error loading {os.path.basename(file)}: {e}")
            
    if not all_reviews:
        return pd.DataFrame()
        
    combined_df = pd.concat(all_reviews, ignore_index=True)
    return combined_df

async def analyze_product_structure_async(product_name, reviews, image_url="/images/default.jpg"):
    """
    Analyzes aggregated reviews using the "Data-Driven Product Analyst" persona.
    """
    configure_genai()
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    # Sort reviews by length (descending) and take top 10 longest
    sorted_reviews = sorted(reviews, key=lambda x: len(str(x)), reverse=True)
    top_reviews = sorted_reviews[:10]
    
    review_context = "\n".join([f"- {str(r)}" for r in top_reviews])
    
    prompt = f"""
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
    
    {{
      "product_name": "{product_name}",
      "detected_category": "카테고리명 (예: 무선 이어폰)",
      "analysis_summary": "한 줄 요약 (예: 음질은 완벽하지만 착용감 호불호가 갈림)",
      "best_scenario": "밤에 몰래 게임하는 자취생",
      "worst_scenario": "더위 많이 타는 사람",
      "criteria_analysis": [
        {{
          "name": "평가 기준 1 (예: 노이즈 캔슬링)",
          "score": 88,
          "confidence_level": "High/Medium/Low",
          "evidence": {{
            "positive_count": 15,
            "negative_count": 2,
            "key_sentence": "지하철 소음이 아예 안 들릴 정도로 성능이 강력함 (+2점)"
          }}
        }},
        {{
          "name": "평가 기준 2 (예: 착용감)",
          "score": 40,
          "confidence_level": "High",
          "evidence": {{
            "positive_count": 5,
            "negative_count": 12,
            "key_sentence": "1시간만 껴도 귓바퀴가 너무 아파서 뺐음 (-2점)"
          }}
        }}
        // ... 총 5개 기준
      ]
    }}
    
    [Reviews]
    {review_context}
    """
    
    try:
        response = await model.generate_content_async(prompt)
        text = response.text.replace("```json", "").replace("```", "").strip()
        data = json.loads(text)
        # Inject Image URL
        data['image_url'] = image_url
        return data
    except Exception as e:
        print(f"Analysis failed for {product_name}: {e}")
        return {
            "product_name": product_name,
            "image_url": image_url,
            "detected_category": "분석 실패",
            "analysis_summary": "데이터 분석 중 오류가 발생했습니다.",
            "best_scenario": "분석 실패",
            "worst_scenario": "분석 실패",
            "criteria_analysis": []
        }

async def get_chat_response_async(user_query, product_summaries):
    """
    Generates a chat response based on the analyzed product summaries.
    """
    configure_genai()
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    context = json.dumps(product_summaries, ensure_ascii=False)
    
    prompt = f"""
    당신은 '실패 없는 쇼핑'을 돕는 전문가 AI 비서입니다.
    
    [상황]
    사용자 질문: "{user_query}"
    
    [상품 분석 데이터]
    {context}
    
    [지시사항]
    1. 사용자 질문이 모호한 경우 (예: "의자 추천해줘", "골라줘"):
       - 특정 상품을 추천하지 말고, `recommended_products`를 빈 리스트로 설정하세요.
       - 대신 사용자가 선택할 수 있는 **평가 기준(Criteria) 3~4개**를 `suggested_criteria`에 담아주세요. (예: ["#허리통증", "#가성비", "#수험생"])
       - 메시지는 "어떤 점을 가장 중요하게 생각하시나요?"와 같이 되묻는 형태로 작성하세요.
    
    2. 사용자 질문이 구체적인 경우:
       - 질문에 가장 적합한 상품 **2개**를 선정하세요.
       - `recommended_products`에 담고, `suggested_criteria`는 빈 리스트로 둡니다.
       - 추천 상품에 대해 '추천 이유'를 논리적으로 설명하세요.
       - **중요:** 사용자가 특정 속성(예: 통기성, 가성비)을 물어봤다면, 해당 제품의 `criteria_analysis` 목록 중 가장 연관된 **'기준 이름(name)'**을 `relevant_criteria` 필드에 정확히 복사해 넣으세요.
       - 추천되지 않은 상품에 대해서도 간략히 언급(Critique)하세요.
    
    3. 말투는 친절하고 전문적인 쇼핑 어시스턴트 톤으로 작성하세요.
    
    [Output JSON]
    {{
        "message": "메시지 내용",
        "recommended_products": [
            {{ 
                "product_name": "상품명", 
                "reasoning": "이유",
                "relevant_criteria": "연관된 기준 이름 (Optional)" 
            }}
        ],
        "others_critique": "평가 (Optional)",
        "suggested_criteria": ["#태그1", "#태그2"]
    }}
    """
    
    try:
        start = time.time()
        response = await model.generate_content_async(prompt)
        latency = time.time() - start
        
        raw_text = response.text
        print(f"DEBUG: Raw Gemini Response: {raw_text}")
        
        # Robust JSON Extraction
        import re
        json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        
        if json_match:
            json_str = json_match.group(0)
            data = json.loads(json_str)
        else:
            # Fallback: Try cleaning markdown if regex fails
            clean_text = raw_text.replace("```json", "").replace("```", "").strip()
            data = json.loads(clean_text)

        data['latency'] = latency
        return data
        
    except Exception as e:
        print(f"Chat failed: {e}")
        # Return error with details
        return {
            "message": "죄송합니다. 처리 중 오류가 발생했습니다.",
            "recommended_products": [],
            "others_critique": "",
            "error_details": f"{str(e)}",
            "latency": 0
        }
