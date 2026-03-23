"""
rag_engine.py v6 — Groq API (free, fast) + query expansion + Karnataka focus
"""
import os, logging
from pathlib import Path
from typing import Optional
from groq import Groq
from dotenv import load_dotenv
load_dotenv()
log = logging.getLogger(__name__)

CHROMA_DB_PATH    = Path(__file__).parent.parent / "data" / "chroma_db"
EMBEDDING_MODEL   = "sentence-transformers/all-MiniLM-L6-v2"
COLLECTION_NAME   = "kisan_schemes"
RETRIEVAL_K       = 8
CONFIDENCE_THRESH = 0.45
GROQ_MODEL        = "llama-3.3-70b-versatile"

_embeddings  = None
_vectorstore = None

def get_embeddings():
    global _embeddings
    if _embeddings is None:
        from langchain_community.embeddings import HuggingFaceEmbeddings
        _embeddings = HuggingFaceEmbeddings(
            model_name=EMBEDDING_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _embeddings

def get_vectorstore():
    global _vectorstore
    if _vectorstore is None:
        from langchain_community.vectorstores import Chroma
        _vectorstore = Chroma(
            persist_directory=str(CHROMA_DB_PATH),
            embedding_function=get_embeddings(),
            collection_name=COLLECTION_NAME,
        )
    return _vectorstore

# ── Agriculture query validator ───────────────────────────────────────────────
AGRI_KEYWORDS = [
    "farm","farmer","crop","scheme","subsidy","loan","bore","well","water",
    "irrigation","drip","sprinkler","pump","solar","tractor","equipment",
    "insurance","bima","ragi","paddy","coffee","areca","coconut","banana",
    "tomato","maize","sugarcane","vegetable","horticulture","organic","soil",
    "fertilizer","seed","harvest","yield","land","acre","hectare","cattle",
    "cow","dairy","sheep","goat","poultry","income","support","document",
    "aadhaar","rtc","pahani","bank","apply","eligibility","government","pond",
    "tank","storage","poly","lining","rainwater","kisan","raitha","bhagya",
    "kusum","pmksy","pmfby","kcc","nhm","smam","ganga","kalyana","bhoochetana",
    "pashu","mechanis","replant","rejuven","karnataka","well","bund",
    "ರೈತ","ಬೆಳೆ","ನೀರು","ಸಾಲ","ಸಹಾಯ","ಭೂಮಿ","ಕೃಷಿ","ಯೋಜನೆ","ಸಬ್ಸಿಡಿ",
    "ಕೊಳವೆ","ಬಾವಿ","ನೀರಾವರಿ","ವಿಮೆ","ಟ್ರ್ಯಾಕ್ಟರ್","ಸೌರ","ಹೊಂಡ",
]

def is_agri_query(query: str) -> bool:
    return any(kw in query.lower() for kw in AGRI_KEYWORDS)

# ── Re-ranker ─────────────────────────────────────────────────────────────────
def rerank(docs_scores: list, intent: dict) -> list:
    intent_crops = set(intent.get("crops", []))
    intent_infra = set(intent.get("infra_needs", []))
    intent_probs = set(intent.get("problem_types", []))
    community    = intent.get("community", "general")
    type_map = {
        "irrigation":     ["irrigation", "solar_irrigation"],
        "income_support": ["income_support"],
        "crop_insurance": ["crop_insurance"],
        "loan":           ["agricultural_loan", "infrastructure_loan"],
        "soil_health":    ["soil_health"],
        "organic":        ["organic_farming"],
        "equipment":      ["farm_equipment"],
        "livestock":      ["livestock"],
    }
    boosted = []
    for doc, score in docs_scores:
        meta  = doc.metadata
        boost = 0.0
        doc_crops = set(c.strip() for c in meta.get("crops","").split(",") if c.strip())
        if intent_crops & doc_crops: boost += 0.10
        doc_infra = set(i.strip() for i in meta.get("infra","").split(",") if i.strip())
        if intent_infra & doc_infra: boost += 0.10
        for prob in intent_probs:
            if meta.get("type","") in type_map.get(prob, []):
                boost += 0.08
        if community in ("sc_st","minority") and meta.get("scheme","") == "Ganga_Kalyana":
            boost += 0.12
        if meta.get("state") == "karnataka":
            boost += 0.05
        boosted.append((doc, min(score + boost, 1.0)))
    return sorted(boosted, key=lambda x: x[1], reverse=True)

# ── Web fallback ──────────────────────────────────────────────────────────────
def web_search_fallback(query: str, intent: dict) -> Optional[str]:
    api_key = os.getenv("TAVILY_API_KEY", "")
    if not api_key:
        return None
    try:
        from tavily import TavilyClient
        client   = TavilyClient(api_key=api_key)
        crops    = ", ".join(intent.get("crops", []))
        search_q = f"{query} Karnataka farmer government scheme subsidy {crops} 2024"
        results  = client.search(query=search_q, search_depth="advanced", max_results=3,
            include_domains=["agricoop.gov.in","pmkisan.gov.in","karnataka.gov.in",
                "raitamitra.kar.nic.in","indiacoffee.org","pmfby.gov.in"])
        texts = [f"[{r['url']}]\n{r['content']}" for r in results.get("results",[]) if r.get("content")]
        return "\n\n".join(texts) or None
    except Exception as e:
        log.warning(f"Tavily: {e}")
        return None

# ── Context builder ───────────────────────────────────────────────────────────
def build_context(docs_scores, web_results, intent, profile=None):
    parts = []
    ctx = []
    if intent.get("crops"):
        ctx.append(f"Crops: {', '.join(intent['crops'])}")
    if intent.get("infra_needs"):
        ctx.append(f"Need: {', '.join(intent['infra_needs'])}")
    if intent.get("community") != "general":
        ctx.append(f"Community: {intent['community']}")
    if profile:
        loc = [x for x in [intent.get("taluk",""), profile.get("district",""), "Karnataka"] if x]
        if loc:
            ctx.append(f"Location: {', '.join(loc)}")
    if intent.get("land_acres"):
        ctx.append(f"Land: {intent['land_acres']} acres")
    if ctx:
        parts.append("FARMER CONTEXT:\n" + " | ".join(ctx))

    if docs_scores:
        parts.append("\nSCHEME DATA:")
        seen = set()
        for doc, score in docs_scores[:6]:
            key = (doc.metadata.get("scheme"), doc.metadata.get("section"))
            if key in seen:
                continue
            seen.add(key)
            parts.append(f"\n[{doc.metadata.get('scheme')} — {doc.metadata.get('section')}]")
            parts.append(doc.page_content)

    if web_results:
        parts.append("\nWEB RESULTS:")
        parts.append(web_results[:2000])

    return "\n".join(parts)

# ── System prompts ────────────────────────────────────────────────────────────
SYSTEM_PROMPT_EN = """You are Kisan Saathi, a government scheme assistant for Karnataka farmers.
Only answer questions about farming, agriculture schemes, subsidies, loans, irrigation, crops, and livestock in Karnataka.

If the question is NOT about farming, reply ONLY:
"I can only help with farming and government agriculture schemes in Karnataka. Please ask about crops, subsidies, loans, irrigation, or livestock."

Respond in this exact format — SHORT and CLEAR, maximum 250 words:

🏆 **Best Scheme:** [Scheme Name]
💰 **What you get:** [benefit in rupees — one line with example]
✅ **Who can apply:** [2-3 conditions only]
📄 **Documents needed:**
- [document 1]
- [document 2]
📍 **Where to apply:** [exact office name]
📞 **Helpline:** [number]
🔜 **Your next step:** [single most important action]

📌 **Also useful:** [scheme 1], [scheme 2]
⚠️ **Note:** [1-2 important points only]

Rules:
- Always give rupee amounts with an example
- SC/ST farmers always get higher subsidy — mention it
- Never mention other states
- Never repeat information
- Be concise — farmers are busy"""

SYSTEM_PROMPT_KN = """ನೀವು ಕಿಸಾನ್ ಸಾಥಿ, ಕರ್ನಾಟಕ ರೈತರಿಗಾಗಿ ಸರ್ಕಾರಿ ಯೋಜನೆ ಸಹಾಯಕ.
ಕೇವಲ ಕರ್ನಾಟಕದ ಕೃಷಿ, ಯೋಜನೆ, ಸಬ್ಸಿಡಿ, ಸಾಲ ಮತ್ತು ನೀರಾವರಿ ಬಗ್ಗೆ ಉತ್ತರಿಸಿ.

ಕೃಷಿಗೆ ಸಂಬಂಧಿಸದ ಪ್ರಶ್ನೆಗೆ ಕೇವಲ ಇದನ್ನು ಹೇಳಿ:
"ನಾನು ಕರ್ನಾಟಕದ ಕೃಷಿ ಯೋಜನೆಗಳ ಬಗ್ಗೆ ಮಾತ್ರ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ."

ಈ ರಚನೆಯಲ್ಲಿ ಉತ್ತರಿಸಿ — ಗರಿಷ್ಠ 250 ಪದಗಳು:

🏆 **ಅತ್ಯುತ್ತಮ ಯೋಜನೆ:** [ಯೋಜನೆ ಹೆಸರು]
💰 **ನಿಮಗೆ ಸಿಗುವುದು:** [ರೂಪಾಯಿಯಲ್ಲಿ ಮೊತ್ತ]
✅ **ಯಾರು ಅರ್ಜಿ ಸಲ್ಲಿಸಬಹುದು:** [2-3 ಷರತ್ತುಗಳು]
📄 **ಬೇಕಾದ ದಾಖಲೆಗಳು:**
- [ದಾಖಲೆ 1]
- [ದಾಖಲೆ 2]
📍 **ಎಲ್ಲಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಬೇಕು:** [ಕಚೇರಿ ಹೆಸರು]
📞 **ಸಹಾಯವಾಣಿ:** [ಸಂಖ್ಯೆ]
🔜 **ಮುಂದಿನ ಹೆಜ್ಜೆ:** [ಒಂದು ಮುಖ್ಯ ಕ್ರಮ]

📌 **ಇತರ ಯೋಜನೆಗಳು:** [ಯೋಜನೆ 1], [ಯೋಜನೆ 2]
⚠️ **ಗಮನಿಸಿ:** [1-2 ಮುಖ್ಯ ಅಂಶಗಳು]"""

# ── Main function ─────────────────────────────────────────────────────────────
def generate_answer(query: str, profile: dict) -> dict:
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from scripts.intent_parser import parse_intent

    lang = profile.get("language", "english")

    # Step 1: Validate
    if not is_agri_query(query):
        msg = (
            "ನಾನು ಕರ್ನಾಟಕದ ಕೃಷಿ ಯೋಜನೆಗಳ ಬಗ್ಗೆ ಮಾತ್ರ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ."
            if lang == "kannada" else
            "I can only help with farming and government agriculture schemes in Karnataka. "
            "Please ask about crops, subsidies, loans, irrigation, or livestock."
        )
        return {"answer": msg, "sources": [], "confidence": 0.0,
                "used_web_fallback": False, "scheme_names": [], "intent": {}}

    # Step 2: Intent + query expansion
    intent = parse_intent(query, profile)
    query_variants = [intent["enriched_query"]]
    if intent.get("crops"):
        query_variants.append(f"{', '.join(intent['crops'])} scheme subsidy Karnataka eligibility")
    if intent.get("infra_needs"):
        query_variants.append(f"{', '.join(intent['infra_needs'])} subsidy Karnataka farmer apply")

    # Step 3: Retrieve with deduplication
    vs = get_vectorstore()
    seen_ids, raw = set(), []
    for qv in query_variants:
        for doc, score in vs.similarity_search_with_relevance_scores(qv, k=RETRIEVAL_K):
            did = doc.page_content[:80]
            if did not in seen_ids:
                seen_ids.add(did)
                raw.append((doc, score))

    ranked    = rerank(raw, intent)
    top_score = ranked[0][1] if ranked else 0.0

    # Step 4: Web fallback
    used_web, web_results = False, None
    if top_score < CONFIDENCE_THRESH:
        used_web    = True
        web_results = web_search_fallback(query, intent)

    # Step 5: Build context
    context = build_context(ranked, web_results, intent, profile)
    system  = SYSTEM_PROMPT_KN if lang == "kannada" else SYSTEM_PROMPT_EN

    # Step 6: Call Groq
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        answer = "ERROR: GROQ_API_KEY not set in .env file."
    else:
        try:
            client = Groq(api_key=api_key)
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user",   "content": f"Farmer question: {query}\n\n{context}"},
                ],
                max_tokens=700,
                temperature=0.2,
            )
            answer = response.choices[0].message.content
        except Exception as e:
            log.error(f"Groq error: {e}")
            answer = f"Error: {str(e)}"

    scheme_names = list({
        doc.metadata.get("scheme", "")
        for doc, _ in ranked[:5]
        if doc.metadata.get("scheme")
    })

    return {
        "answer":            answer,
        "sources":           list({doc.metadata.get("source_file","") for doc,_ in ranked[:5]}),
        "confidence":        round(top_score, 3),
        "used_web_fallback": used_web,
        "scheme_names":      scheme_names,
        "intent":            intent,
    }
