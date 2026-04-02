import streamlit as st
import os
import google.generativeai as genai
from dotenv import load_dotenv
from retrieval import build_context, retrieve

load_dotenv()

# ── Config ─────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="GRC Assistant",
    page_icon="🛡️",
    layout="centered"
)

# ── Minimal CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    section[data-testid="stSidebar"] { width: 260px !important; }
    .block-container { max-width: 760px; padding-top: 2rem; }
    .tag {
        display: inline-block;
        background: #f0f2f6;
        color: #555;
        font-size: 0.72rem;
        padding: 2px 8px;
        border-radius: 4px;
        margin: 2px 2px 6px 0;
        font-family: monospace;
    }
    .source-box {
        background: #f8f9fa;
        border-left: 3px solid #4CAF50;
        padding: 0.5rem 0.8rem;
        border-radius: 4px;
        font-size: 0.78rem;
        color: #444;
        margin-top: 0.4rem;
        font-family: monospace;
    }
    #MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ── Gemini setup ───────────────────────────────────────────────────────────────
@st.cache_resource
def load_model():
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        return None
    genai.configure(api_key=key)
    return genai.GenerativeModel("gemini-2.5-flash")

def ask(query: str):
    model = load_model()
    context = build_context(query)
    nodes = retrieve(query)

    if not nodes:
        return "This topic is not covered in the policy.", []
    if not model:
        return "⚠️ Set GEMINI_API_KEY in your environment to get answers.", nodes

    prompt = f"""You are a GRC compliance assistant. Answer strictly from the 
policy excerpts below. If the answer isn't there, say so clearly.

{context}

Question: {query}
Answer:"""

    response = model.generate_content(prompt)
    return response.text, nodes

# ── Session state ──────────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "pending" not in st.session_state:
    st.session_state.pending = ""

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🛡️ GRC Assistant")
    st.caption("Vectorless RAG — hierarchical tree traversal")
    st.divider()

    st.markdown("**Document loaded**")
    st.markdown("""
    <span class="tag">Contingency Planning Policy</span>
    <span class="tag">51 nodes</span>
    <span class="tag">NIST SP 800-53a</span>
    """, unsafe_allow_html=True)
    st.divider()

    st.markdown("**Try these**")
    suggestions = [
        "What are the backup requirements?",
        "Who approves policy exceptions?",
        "How often is training required?",
        "What must the alternate site provide?",
        "What happens during system recovery?",
    ]
    for s in suggestions:
        if st.button(s, use_container_width=True):
            st.session_state.pending = s
            st.rerun()

    st.divider()
    model_status = "✅ Gemini connected" if load_model() else "⚠️ API key not set"
    st.caption(model_status)

    if st.button("Clear chat", use_container_width=True):
        st.session_state.history = []
        st.rerun()

# ── Main ───────────────────────────────────────────────────────────────────────
st.title("GRC Compliance Assistant")
st.caption("Ask questions about your compliance policy. Answers are traced back to exact policy nodes.")
st.divider()

# Render history
for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander(f"📎 {len(msg['sources'])} source(s) retrieved", expanded=False):
                for s in msg["sources"]:
                    st.markdown(f'<div class="source-box">{s["path"]}</div>', unsafe_allow_html=True)

# Input
query = st.chat_input("Ask about the policy...")

# Handle suggestion button clicks
if st.session_state.pending:
    query = st.session_state.pending
    st.session_state.pending = ""

if query:
    # Show user message
    with st.chat_message("user"):
        st.markdown(query)
    st.session_state.history.append({"role": "user", "content": query})

    # Generate answer
    with st.chat_message("assistant"):
        with st.spinner("Traversing policy tree..."):
            answer, sources = ask(query)
        st.markdown(answer)
        if sources:
            with st.expander(f"📎 {len(sources)} source(s) retrieved", expanded=False):
                for s in sources:
                    st.markdown(f'<div class="source-box">{s["path"]}</div>', unsafe_allow_html=True)

    st.session_state.history.append({
        "role": "assistant",
        "content": answer,
        "sources": sources
    })