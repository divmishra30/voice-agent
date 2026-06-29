
import sys
import os
import time

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from conversation_engine import ConversationEngine

def run_verification():
    print("Initializing Conversation Engine...")
    engine = ConversationEngine()
    session = engine.get_or_create_session("test_session_wc2")
    
    # Reset session info for clean test
    session.extracted_info = {}
    session.conversation_history = []
    session.current_topic = None
    
    inputs = [
        "Uh, I am the seller.",
        "I am the seller of the frozen fruits.",
        "Uh, yes.",
        "So I need some buyers.",
        "Bhavya, Bhavya.",
        "Yes. My gst is not available now.",
        "Yes.",
        "Nearby Bhavani Peth Jain Mandir.",
        "Bhavani Peth Jain Mandir.", 
        "Jain Mandir Chowk.",
        "Yes.", 
        "Yes.", 
        "Yes.", 
        "Frozen fruits, sir.",
        "Both, sir, both.", 
        "Okay.", 
        "Yes.", 
        "Hmm.",
        "No, I am not interested in premium services.",
        "Hmm.", 
        "Okay.", 
        "Yes.", 
        "Uh, opened.",
        "Hmm.",
        "Hmm.",
        "Seller, where is the seller?",
        "Yeah, yes, yes. Yes, seller tools.",
        "Two minutes, sir.",
        "Two minutes, sir. Email ID verification.",
        "Hmm.",
        "Yes. Okay.",
        "No. No.", 
        "Yes.",
        "Thank you."
    ]
    
    print("\n--- Starting Conversation Verification ---\n")
    
    for i, user_input in enumerate(inputs):
        print(f"\n[{i+1}] User: {user_input}")
        
        # Process message
        response_text, intent, _ = engine.get_response(
            user_input, 
            session.conversation_history,
            current_intent=session.current_topic # Use current_topic as intent context
        )
        
        # Update history
        session.conversation_history.append({"role": "user", "content": user_input})
        session.conversation_history.append({"role": "assistant", "content": response_text})
        
        print(f"Agent: {response_text}")
        
        # Check extraction logic
        if session.extracted_info:
            # print(f"    [INFO] Extracted: {session.extracted_info}")
            pass

    print("\n--- Verification Complete ---\n")
    print("Final Extracted Info:", session.extracted_info)
    print("Final Checklist Status:", session.checklist)

if __name__ == "__main__":
    run_verification()
