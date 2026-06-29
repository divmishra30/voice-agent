
from knowledge_base import TranscriptKnowledgeBase

# Use absolute path or relative if CWD is backend
csv_path = r"c:/Users/Imart/Desktop/VOICE AGENT/data/Call Transcriptions - IM Hackathon - Transciption.csv"
kb = TranscriptKnowledgeBase(csv_path)
# kb.load_data() # Not needed, init calls it

queries = [
    "charcoal",
    "jeans",
    "subscription plan",
    "change product name",
    "GST",
    "IndiaMART"
]

print("--- Testing RAG queries ---")
for q in queries:
    print(f"\nQuery: {q}")
    results = kb.search_similar_calls(q)
    if results:
        print(f"Found {len(results)} results.")
        print(f"Top result score: {results[0]['score']}")
        print(f"Top result Summary snippet: {results[0]['summary'][:100]}...")
    else:
        print("No results found.")

print("\n--- Testing Scope ---")
print(f"Is 'charcoal' in scope? {kb.is_in_scope('charcoal')}")
print(f"Is 'subscription' in scope? {kb.is_in_scope('subscription')}")
