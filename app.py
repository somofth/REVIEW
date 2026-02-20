
import asyncio
import streamlit as st
import pandas as pd
import json
import utils

# Set page config
st.set_page_config(layout="wide", page_title="Review AI Assistant")

# Global CSS (Alwayz Style: Red #FF3B30 / White)
st.markdown("""
<style>
    .stApp {
        background-color: #f9f9f9;
        font-family: 'Suit', 'Pretendard', sans-serif;
    }
    
    /* Chips */
    .chip {
        display: inline-block;
        padding: 8px 16px;
        margin: 4px;
        background-color: white;
        border: 1px solid #e0e0e0;
        border-radius: 20px;
        color: #333;
        font-size: 14px;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.2s;
    }
    .chip:hover {
        border-color: #FF3B30;
        color: #FF3B30;
    }
    .chip.active {
        background-color: #FF3B30;
        color: white;
        border-color: #FF3B30;
    }
    
    /* Product Card */
    .product-card {
        background: white;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 16px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        border-left: 4px solid transparent;
        transition: transform 0.2s;
    }
    .product-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    .product-card.recommended {
        border-left: 4px solid #FF3B30;
        background-color: #fffafa; /* Very light red based */
    }
    
    /* Typography */
    .title-highlight {
        color: #FF3B30;
        font-weight: 700;
    }
    .score-badge {
        background-color: #f0f0f0;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 12px;
        color: #666;
        font-weight: 600;
    }
    
    /* Chat Message Styling */
    .chat-message-ai {
        background-color: white;
        border-radius: 12px;
        padding: 12px;
        margin-bottom: 8px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.05);
    }
    .latency-badge {
        font-size: 10px;
        color: #888;
        margin-top: 4px;
        display: block;
        text-align: right;
    }
</style>
""", unsafe_allow_html=True)

# Initialize Session State
if "messages" not in st.session_state:
    st.session_state.messages = []
if "product_analysis" not in st.session_state:
    st.session_state.product_analysis = None
if "recommended_products" not in st.session_state:
    st.session_state.recommended_products = [] # List of product names

async def initialize_app():
    """
    Load data and perform initial product analysis asynchronously.
    """
    if st.session_state.product_analysis is None:
        with st.spinner("상품 데이터를 분석 중입니다... (최초 1회)"):
            try:
                # 1. Load CSVs
                df = utils.load_data()
                if df.empty:
                    st.error("데이터를 불러오지 못했습니다.")
                    return

                # 2. Parallel Analysis
                results = await utils.get_initial_analysis(df)
                st.session_state.product_analysis = results
                
                # Default "Greeting"
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": "안녕하세요! 쇼핑 고민이 있으신가요? 편하게 물어보세요. 😊"
                })
                
            except Exception as e:
                st.error(f"초기화 중 오류 발생: {e}")

# Run initialization (needs separate loop handling in Streamlit)
if st.session_state.product_analysis is None:
    asyncio.run(initialize_app())

# --- UI Layout ---

st.markdown("### 🛍️ AI 쇼핑 비서 <span class='title-highlight'>BETA</span>", unsafe_allow_html=True)

# 1. Product Catalog (Top Section)
st.markdown("#### 🔥 추천 상품 리스트")

if st.session_state.product_analysis:
    cols = st.columns(len(st.session_state.product_analysis))
    
    # Sort: Recommended products first!
    sorted_products = sorted(
        st.session_state.product_analysis, 
        key=lambda x: x['product_name'] in st.session_state.recommended_products, 
        reverse=True
    )
    
    # Display in grid (wrapping manually if > 3 columns needed, simplified here)
    for idx, product in enumerate(sorted_products):
        is_recommended = product['product_name'] in st.session_state.recommended_products
        card_class = "product-card recommended" if is_recommended else "product-card"
        
        # Determine column index (modulo column count)
        col_idx = idx % 2 # Display in 2 columns for better readability
        
        # Custom HTML Card
        st.markdown(f"""
        <div class="{card_class}">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <h4 style="margin:0; font-size:16px;">
                    {'🏅 ' if is_recommended else ''}{product['product_name']}
                </h4>
            </div>
            <p style="font-size:12px; color:#666; margin: 5px 0;">{product['summary']}</p>
            <div style="margin-top:8px;">
                <span class="score-badge">자세 {product['score_posture']}점</span>
                <span class="score-badge">편안함 {product['score_comfort']}점</span>
            </div>
            <div style="margin-top:8px; display:flex; flex-wrap:wrap; gap:4px;">
                {''.join([f'<span style="background:#ffebeb; color:#FF3B30; font-size:10px; padding:2px 6px; border-radius:4px;">#{tag}</span>' for tag in product['pain_points_solved'][:3]])}
            </div>
        </div>
        """, unsafe_allow_html=True)

# 2. Chat Interface (Bottom)
st.markdown("---")
st.markdown("#### 💬 AI 상담소")

# Display History
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# User Input
if prompt := st.chat_input("어떤 의자를 찾으시나요? (예: 허리 통증, 10만원대 가성비)"):
    # User message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # AI Response
    with st.chat_message("assistant"):
        with st.spinner("리뷰 데이터를 꼼꼼히 읽고 있어요... 🧐"):
            # Call Async Chat Logic
            response = asyncio.run(utils.get_chat_response_async(prompt, st.session_state.product_analysis))
            
            # Format Response
            ai_text = f"{response['message']}\n\n"
            
            if response['recommended_products']:
                st.session_state.recommended_products = [p['product_name'] for p in response['recommended_products']]
                for rec in response['recommended_products']:
                    ai_text += f"**🏆 {rec['product_name']}**\n> {rec['reasoning']}\n\n"
            
            if response['others_critique']:
                ai_text += f"\n💡 *참고: {response['others_critique']}*"
            
            ai_text += f"\n<span class='latency-badge'>⚡ Analysis Time: {response.get('latency', 0):.2f}s</span>"
            
            st.markdown(ai_text, unsafe_allow_html=True)
            
            # Save to history
            st.session_state.messages.append({"role": "assistant", "content": ai_text})
            
            # Rerun to update product catalog order/highlight
            st.rerun()
