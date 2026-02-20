# Conversational Shopping Assistant: System Architecture & Process

This document details the internal logic of the "Data-Driven Product Analyst" system, comprising a **FastAPI Backend** and a **React Frontend**.

## 1. System Initialization (Backend Startup)
**File:** `backend/main.py` -> `backend/services.py`

When the server starts (`lifespan` event):
1.  **Data Loading (`services.load_data`)**
    -   Reads `data-*.csv` files using a robust CSV parser (handles bad lines/quotes).
    -   Cleans `product_name` to filter out garbage data.
    -   **Image Mapping:** Maps `data-N.csv` to `/images/chairN-image.jpg` so the frontend can serve them statically.

2.  **Asynchronous Analysis Pipeline (`analyze_product_structure_async`)**
    -   **Prompt Engineering:** Uses the "**Data-Driven Product Analyst**" persona.
    -   **Input:** Aggregated reviews (Top 10 longest for density).
    -   **Logic (Chain of Thought):**
        1.  **Category Detection:** Identifies what the product is (e.g., "Gaming Chair").
        2.  **Criteria Generation:** Dynamically creates 5 key buying factors (Rubric) based on the category (e.g., "Lumbar Support", "Assembly", "Material").
        3.  **Evidence Mining:** Finds categorical "Key Sentences" in reviews.
        4.  **Objective Scoring:** Calculates a 0-100 score based on evidence frequency/intensity (Bayesian smoothing applied).
    -   **Output:** Structured JSON (`criteria_analysis`, `best_scenario`, etc.) stored in memory (`app_state["products"]`).

## 2. Frontend Initialization (Client Load)
**File:** `frontend/src/App.jsx`

1.  **Fetch Data:** React calls `GET http://localhost:8000/api/products` on mount.
2.  **Render Catalog (Left Panel):**
    -   Iterates through the analyzed JSON.
    -   **Visuals:** Displays Product Image with "detected_category" badge.
    -   **Evidence:** Shows the dynamic criteria list.
        -   *Score Color Coding:* Green (80+), Yellow (50-79), Red (<50).
        -   *Key Sentence:* Displays the actual review excerpt proving the score.

## 3. Conversational Interaction (Chat Flow)
**File:** `frontend/src/App.jsx` -> `backend/services.py`

1.  **User Query:** User types "Recommend a chair for back pain".
2.  **API Call:** React sends `POST /api/chat` with `{ query }`.
3.  **RAG / Recommendation Logic (`services.get_chat_response_async`)**:
    -   The backend feeds the **pre-analyzed JSON summaries** (not raw reviews) to Gemini 2.5 Flash.
    -   **Instruction:** "Select top 2 products matching the user's need (Back Pain) based on the criteria scores."
    -   **Output Generation:**
        -   `recommended_products`: List of selected items with specific reasoning.
        -   `others_critique`: A summary of why other items were not chosen (e.g., "Lower support score").

4.  **Response Rendering (Right Panel):**
    -   **Text Part:** Displays the AI's empathetic message.
    -   **Carousel UI (`RecommendationCard`):**
        -   Renders swipeable cards for recommended items.
        -   **Smart Tags:** Dynamically pulls the top 2 criteria names (e.g., `#LumbarSupport`, `#TiltFunction`) as tags.
        -   **Evidence Footer:** Displays specific review quotes stored in the criteria analysis to back up the recommendation.
    -   **Collapsible Critique:** The "Considerations for other products" section is hidden in a `<details>` toggle to keep the chat clean.

## 4. Key UX Features
-   **Latency Transparency:** Shows `⚡ Analysis Time: 2.xxs` to build trust.
-   **Visual Proof:** Every score or recommendation is paired with a specific "Key Sentence" from actual reviews.
-   **Alwayz Theme:** Strict Red/White aesthetics with rounded corners and "Suit/Pretendard" font stack.
