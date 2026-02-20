
import os
import json
import asyncio
import pandas as pd
import google.generativeai as genai
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

# Configure Gemini API
def configure_genai():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return False
    genai.configure(api_key=api_key)
    return True

def load_data():
    """
    Loads and consolidates all data-*.csv files.
    """
    all_reviews = []
    
    # List of files
    files = ["data-1.csv", "data-2.csv", "data-3.csv", "data-4.csv"]
    
    for file in files:
        try:
            if not os.path.exists(file):
                continue
                
            # Read CSV with robust options
            # skipinitialspace=True is critical for handling "Name", "Desc" format
            df = pd.read_csv(file, skipinitialspace=True)
            
            # Normalize column names
            df.columns = [c.strip() for c in df.columns]
            
            # Ensure 'product_name' exists
            if 'product_name' not in df.columns:
                 df['product_name'] = "Unknown Product"
            
            # Data Cleaning
            # 1. Strip whitespace/quotes from product name
            df['product_name'] = df['product_name'].astype(str).str.strip().str.strip('"').str.strip("'")
            
            # 2. Filter out rows where product_name is suspiciously long (likely a parsing error where description leaked)
            # A product name shouldn't be > 100 characters usually.
            df = df[df['product_name'].str.len() < 100]
            
            all_reviews.append(df)
        except Exception as e:
            print(f"Error loading {file}: {e}")
            
    if not all_reviews:
        return pd.DataFrame(columns=['product_name', 'score', 'title', 'description'])
        
    combined_df = pd.concat(all_reviews, ignore_index=True)
    
    # Filter out empty product names
    combined_df = combined_df[combined_df['product_name'] != "nan"]
    combined_df = combined_df[combined_df['product_name'] != ""]
    
    return combined_df

async def analyze_product_structure_async(product_name, reviews):
    """
    Async function to analyze a single product and return structured JSON.
    """
    configure_genai()
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    # Preparing review sample: Sort by length (descending) and take top 10
    # This ensures we get the most detailed reviews for analysis
    sorted_reviews = sorted(reviews, key=lambda x: len(str(x)), reverse=True)
    top_reviews = sorted_reviews[:10]
    review_sample = "\n".join([f"- {str(r)}" for r in top_reviews])
    
    prompt = f"""
    당신은 이커머스 분석 전문가입니다. 다음은 특정 상품에 대한 실제 구매자들의 상세 리뷰 모음입니다.
    이 리뷰들을 종합적으로 분석하여, 이 상품의 **핵심 프로필(JSON)**을 작성해주세요.
    
    1. **리뷰 데이터를 하나로 통합**하여 공통된 패턴을 찾으세요.
    2. 개별 리뷰의 지엽적인 내용보다는, **다수가 언급하는 장점/단점/특징**에 주목하세요.
    3. JSON 포맷을 정확히 준수해주세요.
    
    Product: {product_name}
    
    Output Format (JSON):
    {{
        "product_name": "{product_name}",
        "pain_points_solved": ["키워드1", "키워드2", "키워드3"],
        "best_for": "추천 대상 (구체적인 상황이나 사용자 유형 1문장)",
        "worst_for": "비추천 대상 (1문장)",
        "score_posture": 0-100 (자세 교정/지지력 점수),
        "score_comfort": 0-100 (편안함/쿠션감 점수),
        "summary": "AI 요약 (상품의 가장 큰 특징 1문장)"
    }}
    
    Reviews (Top 10 Longest):
    {review_sample}
    """
    
    try:
        # Run in executor to not block loop (Gemini library is sync by default unless using async client, 
        # but for simplicity we wrap the sync call or use the async generate_content if available.
        # Python's google-generativeai supports async generate_content_async since roughly v0.3.0)
        
        response = await model.generate_content_async(prompt)
        text_response = response.text.strip()
        
        # Clean markdown
        if text_response.startswith("```json"):
            text_response = text_response[7:]
        if text_response.endswith("```"):
            text_response = text_response[:-3]
            
        return json.loads(text_response)
    except Exception as e:
        print(f"Error analyzing {product_name}: {e}")
        # Return fallback
        return {
            "product_name": product_name,
            "pain_points_solved": [],
            "best_for": "정보 없음",
            "worst_for": "정보 없음",
            "score_posture": 50,
            "score_comfort": 50,
            "summary": "분석 실패"
        }

async def get_initial_analysis(df):
    """
    Perform parallel analysis for all unique products.
    """
    products = df['product_name'].unique()
    tasks = []
    
    for product in products:
        product_reviews = df[df['product_name'] == product]['description'].tolist()
        tasks.append(analyze_product_structure_async(product, product_reviews))
        
    results = await asyncio.gather(*tasks)
    return results

async def get_chat_response_async(user_query, product_summaries):
    """
    Async function to generate chat response and recommendations.
    """
    configure_genai()
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    # Create context from summaries
    context = json.dumps(product_summaries, ensure_ascii=False, indent=2)
    
    prompt = f"""
    너는 '실패 없는 쇼핑'을 돕는 AI 비서야.
    사용자의 고민을 해결해 줄 수 있는 **최고의 상품 2개**를 선정하고, 그 이유를 설명해 줘.
    
    User Query: "{user_query}"
    
    Product Data (Analysis Results):
    {context}
    
    Output Format (JSON):
    {{
        "message": "사용자에게 건네는 공감 및 추천 멘트 (친절하게)",
        "recommended_products": [
            {{
                "product_name": "상품명 1 (정확히 일치해야 함)",
                "reasoning": "추천 이유 (구체적)"
            }},
            {{
                "product_name": "상품명 2 (정확히 일치해야 함)",
                "reasoning": "추천 이유 (구체적)"
            }}
        ],
        "others_critique": "나머지 상품들에 대한 간략한 비평 (한 문장)"
    }}
    """
    
    start_time = time.time()
    try:
        response = await model.generate_content_async(prompt)
        text_response = response.text.strip()
        
        latency = time.time() - start_time
        
        if text_response.startswith("```json"):
            text_response = text_response[7:]
        if text_response.endswith("```"):
            text_response = text_response[:-3]
            
        result = json.loads(text_response)
        result['latency'] = latency
        return result
        
    except Exception as e:
        print(f"Chat Error: {e}")
        return {
            "message": "죄송합니다. 분석 중 오류가 발생했습니다.",
            "recommended_products": [],
            "others_critique": "",
            "latency": 0
        }
