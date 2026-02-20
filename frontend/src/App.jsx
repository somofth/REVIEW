
import { useState, useEffect, useRef, useMemo } from 'react'
import axios from 'axios'
import { Send, ShoppingBag, Star, ThumbsUp, ChevronRight, Store, Search, Sparkles } from 'lucide-react'

// Backend URL
const API_URL = 'http://localhost:8000/api'

// Components
// Catalog Card (Left Side)
const ProductCard = ({ product, isRecommended }) => (
  <div className={`bg-white rounded-xl p-5 shadow-sm border-l-4 transition-transform hover:-translate-y-1 hover:shadow-md ${isRecommended ? 'border-primary bg-red-50/30' : 'border-transparent'}`}>
    {/* Product Image */}
    <div className="mb-4 rounded-lg overflow-hidden h-40 bg-gray-100 flex items-center justify-center relative">
       {product.image_url ? (
        <img 
          src={product.image_url} 
          alt={product.product_name} 
          className="w-full h-full object-cover"
          onError={(e) => {e.target.src = 'https://via.placeholder.com/300?text=No+Image'}}
        />
      ) : (
        <span className="text-gray-400 text-xs">No Image</span>
      )}
      <div className="absolute top-2 right-2 bg-black/60 text-white text-[10px] px-2 py-1 rounded backdrop-blur-sm">
        {product.detected_category || "Category"}
      </div>
    </div>

    <div className="flex justify-between items-start mb-2">
      <h3 className="font-bold text-gray-900 text-lg leading-tight line-clamp-1">
        {isRecommended && <span className="mr-2">🏅</span>}
        {product.product_name}
      </h3>
    </div>
    
    <p className="text-xs text-gray-500 mb-4 line-clamp-2 leading-relaxed italic bg-gray-50 p-2 rounded">
      "{product.analysis_summary}"
    </p>

    <div className="mb-4 text-xs space-y-1">
      <div className="flex gap-2">
        <span className="text-gray-400 font-semibold min-w-[30px]">Best</span>
        <span className="text-gray-700">{product.best_scenario}</span>
      </div>
      <div className="flex gap-2">
        <span className="text-gray-400 font-semibold min-w-[30px]">Worst</span>
        <span className="text-gray-500">{product.worst_scenario}</span>
      </div>
    </div>

    <div className="space-y-3">
      {product.criteria_analysis && product.criteria_analysis.slice(0, 3).map((crit, idx) => (
        <div key={idx} className="bg-white border border-gray-100 p-2 rounded-lg shadow-sm">
          <div className="flex justify-between items-center mb-1">
             <span className="font-bold text-xs text-gray-800">{crit.name}</span>
             <div className="flex items-center gap-1">
                <span className={`text-[10px] px-1.5 py-0.5 rounded ${crit.confidence_level === 'Low' ? 'bg-red-100 text-red-600' : 'bg-gray-100 text-gray-500'}`}>
                  {crit.confidence_level}
                </span>
                <span className={`font-bold text-xs ${crit.score >= 80 ? 'text-green-600' : crit.score >= 50 ? 'text-yellow-600' : 'text-red-500'}`}>
                  {crit.score}
                </span>
             </div>
          </div>
          <p className="text-[11px] text-gray-500 line-clamp-2 pl-2 border-l-2 border-gray-200 mt-1">
            {Array.isArray(crit.evidence?.key_sentences) ? crit.evidence.key_sentences[0] : crit.evidence?.key_sentence}
          </p>
        </div>
      ))}
    </div>
  </div>
)

// Chat Recommendation Card (Carousel Item)
const RecommendationCard = ({ product, reasoning, tags, relevantCriteria }) => {
  // Extract evidence quotes logic
  const quotes = useMemo(() => {
     if (!product.criteria_analysis) return []
     
     let sortedCriteria = [...product.criteria_analysis].sort((a, b) => b.score - a.score)
     
     // 1. Context Mode: If relevant criteria exists, grab ALL its quotes (max 2)
     if (relevantCriteria) {
         const target = sortedCriteria.find(c => c.name.includes(relevantCriteria) || relevantCriteria.includes(c.name))
         if (target?.evidence?.key_sentences) {
             return target.evidence.key_sentences.slice(0, 2)
         } else if (target?.evidence?.key_sentence) {
            // Fallback for old data or single sentence
             return [target.evidence.key_sentence]
         }
     }
     
     // 2. Default Mode: Mix top 2 criteria
     return sortedCriteria.slice(0, 2).map(c => {
         // Support both new array format and old string format
         if (Array.isArray(c.evidence?.key_sentences)) return c.evidence.key_sentences[0]
         return c.evidence?.key_sentence
     }).filter(Boolean)

  }, [product, relevantCriteria])

  return (
    <div className="min-w-[280px] w-[280px] bg-white rounded-2xl shadow-md border border-gray-100 overflow-hidden flex flex-col snap-center">
      {/* Header: Image & Title */}
      <div className="flex h-24 border-b border-gray-100">
        <div className="w-24 h-24 flex-shrink-0 bg-gray-100">
           <img 
            src={product.image_url || 'https://via.placeholder.com/150'} 
            alt={product.product_name} 
            className="w-full h-full object-cover"
            onError={(e) => {e.target.src = 'https://via.placeholder.com/150'}}
          />
        </div>
        <div className="flex-1 p-3 flex flex-col justify-center">
          <h3 className="font-bold text-gray-900 text-sm mb-1 leading-tight line-clamp-2">{product.product_name}</h3>
          <div className="flex flex-wrap gap-1">
             {tags.slice(0, 2).map((tag, i) => (
               <span key={i} className="text-[10px] text-primary bg-red-50 px-1.5 py-0.5 rounded-full font-medium">#{tag}</span>
             ))}
          </div>
        </div>
      </div>

      {/* Body: Reasoning */}
      <div className="p-4 flex-1">
        <p className="text-sm text-gray-700 leading-relaxed line-clamp-3">
          <span className="text-xl mr-1">💡</span>
          {reasoning}
        </p>
      </div>

      {/* Footer: Evidence */}
      <div className="bg-[#F5F5F7] p-4 text-xs space-y-2">
        {quotes.length > 0 ? quotes.map((q, i) => (
          <div key={i} className="flex gap-2">
            <span className="text-lg leading-none">🗣️</span>
            <p className="text-gray-600 leading-snug">"{q}"</p>
          </div>
        )) : (
          <p className="text-gray-400 italic">리뷰 데이터 부족</p>
        )}
      </div>
    </div>
  )
}

const Message = ({ role, content, recommendedItems, critique, suggestedCriteria, onChipClick, latency }) => (
  <div className={`flex flex-col mb-6 ${role === 'user' ? 'items-end' : 'items-start'}`}>
     {/* Bubble */}
     <div className={`max-w-[85%] rounded-2xl p-4 mb-2 ${role === 'user' ? 'bg-primary text-white rounded-br-none' : 'bg-white shadow-sm text-gray-800 rounded-bl-none border border-gray-100'}`}>
        <div className="whitespace-pre-wrap text-sm leading-relaxed">{content}</div>
        
        {/* Suggested Criteria Chips (Chat) */}
        {suggestedCriteria && suggestedCriteria.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {suggestedCriteria.map((tag, idx) => (
              <button 
                key={idx}
                onClick={() => onChipClick(tag.replace('#', ''))}
                className="bg-red-50 text-primary border border-red-100 px-3 py-1.5 rounded-full text-xs font-semibold hover:bg-primary hover:text-white transition-colors"
              >
                {tag}
              </button>
            ))}
          </div>
        )}

        {/* Collapsible Critique */}
        {critique && (
          <details className="mt-3 border-t border-gray-100 pt-2 group">
            <summary className="text-xs font-semibold text-gray-500 cursor-pointer list-none flex items-center gap-1 hover:text-primary transition-colors">
              <span className="group-open:rotate-90 transition-transform">▶</span>
              💡 참고: 다른 상품들은 어때요?
            </summary>
            <div className="mt-2 text-xs text-gray-600 bg-gray-50 p-3 rounded-lg leading-relaxed whitespace-pre-wrap">
              {critique}
            </div>
          </details>
        )}

        {/* {latency && (
          <div className="text-[10px] text-gray-400 mt-2 text-right">
            ⚡ Analysis Time: {latency.toFixed(2)}s
          </div>
        )} */}
     </div>

     {/* Recommendation Carousel */}
     {recommendedItems && recommendedItems.length > 0 && (
       <div className="w-full overflow-x-auto flex gap-4 px-1 pb-4 pt-2 snap-x no-scrollbar">
         {recommendedItems.map((item, idx) => (
           <RecommendationCard key={idx} {...item} />
         ))}
         {/* Peek element to encourage scroll */}
         <div className="w-4 flex-shrink-0"></div>
       </div>
     )}
  </div>
)

function App() {
  const [products, setProducts] = useState([])
  const [messages, setMessages] = useState([])
  const [inputValue, setInputValue] = useState('')
  const [loading, setLoading] = useState(false)
  const [recommendedProductNames, setRecommendedProductNames] = useState([])
  const [availableTags, setAvailableTags] = useState([])
  const [activeTag, setActiveTag] = useState(null)
  const messagesEndRef = useRef(null)

  // Initial Load
  useEffect(() => {
    fetchProducts()
    setMessages([{ role: 'assistant', content: '안녕하세요! 쇼핑 고민이 있으신가요? 편하게 물어보세요. 😊' }])
  }, [])

  // Auto-scroll to bottom of chat
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const fetchProducts = async () => {
    try {
      const res = await axios.get(`${API_URL}/products`)
      setProducts(res.data)
      
      // Extract unique criteria names for chips
      const allCriteria = res.data.flatMap(p => p.criteria_analysis?.map(c => c.name) || [])
      const uniqueCriteria = [...new Set(allCriteria)].slice(0, 6) // Limit to top 6
      setAvailableTags(uniqueCriteria)
      
    } catch (error) {
      console.error("Failed to load products", error)
    }
  }

  // Move handleChipClick up so handleSendMessage can use it if needed
  const handleChipClick = (tag) => {
      setActiveTag(tag)
      handleSendMessage(null, `${tag} 면에서 가장 훌륭한 제품 추천해줘`)
  }

  const handleSendMessage = async (e, textOverride = null) => {
    if (e) e.preventDefault()
    const queryText = textOverride || inputValue
    if (!queryText.trim() || loading) return

    if (!textOverride) setInputValue('') 
    
    setMessages(prev => [...prev, { role: 'user', content: queryText }])
    setLoading(true)

    try {
      const res = await axios.post(`${API_URL}/chat`, { query: queryText })
      const data = res.data

      // Format AI Response
      let aiContent = `${data.message}`
      
      const recommendedItems = []
      const newRecommendations = []

      if (data.recommended_products && data.recommended_products.length > 0) {
        data.recommended_products.forEach(rec => {
            const productDetail = products.find(p => p.product_name === rec.product_name)
            if (productDetail) {
                // Extract tags
                const tags = productDetail.criteria_analysis 
                    ? productDetail.criteria_analysis
                        .sort((a, b) => b.score - a.score)
                        .slice(0, 2)
                        .map(c => c.name)
                    : []
                
                recommendedItems.push({
                    product: productDetail,
                    reasoning: rec.reasoning,
                    tags: tags,
                    relevantCriteria: rec.relevant_criteria // Pass relevant criteria
                })
                newRecommendations.push(rec.product_name)
            }
        })
      }



      if (data.error_details) {
        aiContent += `\n\n🚨 **오류 상세:**\n${data.error_details}`
      }

      setMessages(prev => [...prev, { 
        role: 'assistant', 
        content: aiContent,
        recommendedItems: recommendedItems,
        critique: data.others_critique,
        suggestedCriteria: data.suggested_criteria, // New prop
        onChipClick: handleChipClick, // Pass handler
        latency: data.latency 
      }])
      
      setRecommendedProductNames(newRecommendations)

    } catch (error) {
      console.error(error)
      const errorMessage = error.response?.data?.detail || error.message || "알 수 없는 오류"
      setMessages(prev => [...prev, { role: 'assistant', content: `죄송합니다. 통신 오류가 발생했습니다.\n🚨 **상세:** ${errorMessage}` }])
    } finally {
      setLoading(false)
    }
  }

  // Sort products
  const sortedProducts = [...products].sort((a, b) => {
    // 1. If Active Tag, sort by criteria score descending
    if (activeTag) {
        const scoreA = a.criteria_analysis?.find(c => c.name === activeTag)?.score || 0
        const scoreB = b.criteria_analysis?.find(c => c.name === activeTag)?.score || 0
        if (scoreA !== scoreB) return scoreB - scoreA
    }
    
    // 2. Then by Recommendation status
    const aRec = recommendedProductNames.includes(a.product_name)
    const bRec = recommendedProductNames.includes(b.product_name)
    if (aRec !== bRec) return bRec - aRec
    
    return 0
  })

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col md:flex-row max-w-7xl mx-auto shadow-2xl overflow-hidden">
      
      {/* Left: Catalog (Mobile: Top) */}
      <div className="w-full md:w-1/2 p-4 md:p-6 overflow-y-auto bg-gray-50 border-r border-gray-100 flex-1 md:h-screen no-scrollbar">
        <div className="flex items-center gap-2 mb-6">
          <Store className="text-primary w-6 h-6" />
          <h1 className="text-2xl font-bold text-gray-900">니즈 기반 카탈로그</h1>
        </div>

        {/* Dynamic Chips Filter */}
        <div className="flex gap-2 overflow-x-auto pb-4 mb-2 no-scrollbar">
          {availableTags.map(tag => (
            <button 
                key={tag} 
                onClick={() => handleChipClick(tag)}
                className={`flex-shrink-0 px-4 py-2 border rounded-full text-sm font-medium transition-colors ${activeTag === tag ? 'bg-primary text-white border-primary' : 'bg-white border-gray-200 text-gray-600 hover:border-primary hover:text-primary'}`}
            >
              #{tag}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {products.length === 0 ? (
            <div className="col-span-2 text-center py-20 text-gray-400">
               <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-4"></div>
               상품 데이터를 불러오는 중...
            </div>
          ) : (
            sortedProducts.map((p, idx) => (
              <ProductCard 
                key={idx} 
                product={p} 
                isRecommended={recommendedProductNames.includes(p.product_name)} 
              />
            ))
          )}
        </div>
      </div>

      {/* Right: Chat Interface (Mobile: Bottom) */}
      <div className="w-full md:w-1/2 bg-white flex flex-col h-[600px] md:h-screen border-t md:border-t-0 shadow-lg md:shadow-none z-10">
        {/* Chat Header */}
        <div className="p-4 border-b border-gray-100 flex justify-between items-center bg-white sticky top-0 z-10">
          <div className="flex items-center gap-2">
            <Sparkles className="text-yellow-400 w-5 h-5" />
            <span className="font-bold text-gray-800">AI 쇼핑 비서 <span className="text-primary text-[10px] font-normal bg-red-100 px-1.5 py-0.5 rounded-full ml-1 align-middle">BETA</span></span>
          </div>
          <span className="text-xs text-gray-400">Powered by Gemini 2.5</span>
        </div>

        {/* Messages Field */}
        <div className="flex-1 overflow-y-auto p-4 bg-gray-50/50">
          {messages.map((msg, idx) => (
            <Message key={idx} {...msg} />
          ))}
          {loading && (
            <div className="flex justify-start mb-4">
              <div className="bg-white shadow-sm rounded-2xl rounded-bl-none p-4 flex gap-2 items-center">
                 <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                 <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-75"></div>
                 <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce delay-150"></div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-4 bg-white border-t border-gray-100">
          <form onSubmit={handleSendMessage} className="relative">
            <input
              type="text"
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              placeholder="무엇이 고민이신가요? (예: 튼튼한 의자 추천해줘)"
              className="w-full pl-4 pr-12 py-4 bg-gray-50 border border-gray-200 rounded-2xl focus:outline-none focus:ring-2 focus:ring-primary/20 focus:border-primary transition-all text-sm placeholder-gray-400"
            />
            <button 
              type="submit" 
              disabled={loading || !inputValue.trim()}
              className="absolute right-2 top-2 p-2 bg-primary text-white rounded-xl hover:bg-red-600 disabled:opacity-50 disabled:cursor-not-allowed transition-colors shadow-sm"
            >
              <Send className="w-5 h-5" />
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}

export default App
