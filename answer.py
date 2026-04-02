import os
import google.generativeai as genai
from retrieval import build_context
from dotenv import load_dotenv
load_dotenv()  

genai.configure(api_key=os.environ["GEMINI_API_KEY"])
model = genai.GenerativeModel( "gemini-2.5-flash")

def ask(user_query: str) -> str:
    context = build_context(user_query)

    if "No relevant policy sections found" in context:
        return "Sorry, no relevant policy information found for your query."

    prompt = f"""You are a GRC compliance assistant. Answer questions strictly 
based on the policy excerpts provided below. Do not use any outside knowledge.
If the answer is not found in the excerpts, say "This is not covered in the policy."

{context}

Question: {user_query}
Answer:"""

    response = model.generate_content(prompt)
    return response.text


if __name__ == "__main__":
    test_queries = [
        "What are the backup requirements?",
        "Who approves policy exceptions?",
        "How often should contingency training happen?",
        "What security standards must the alternate processing site meet?",
    ]

    for q in test_queries:
        print(f"Q: {q}")
        print(f"A: {ask(q)}")
        print("-" * 60)