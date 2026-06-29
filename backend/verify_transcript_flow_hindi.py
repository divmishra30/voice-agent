
import sys
import os
import time

# Add backend to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from conversation_engine import ConversationEngine

def run_verification():
    print("Initializing Conversation Engine (Hindi/Hinglish Verification)...")
    engine = ConversationEngine()
    session = engine.get_or_create_session("test_session_hindi")
    
    # Reset session info for clean test
    session.extracted_info = {}
    session.conversation_history = []
    session.current_topic = None
    
    inputs = [
        "Haan, ek Google image hua aur ek real image hua usme upload.",
        "Yes sir, SK Enterprise.", # Name/Company
        "Yes.", # Confirm name?
        "Haan, mujhe jo link mili hai na IndiaMART se, usme double double show ho rahe hai mere products.",
        "Nahi aap forward aap mujhe hai karke bhejiye, mai aapko link woh forward kar deta hu.",
        "Kya hona chahiye?",
        "Haan, mera relationship manager mein, uh, Nency Gupta is joined the chat, aisa ho raha hai.",
        "Usko call convert kar dijiye tab busy nahi aapko pata hai.",
        "Haan.",
        "Haan, ab dekhiye maine bheja dot karke. Woh link hai.",
        "Yeh jo aapne photo bheja hua hai nature nature karke, add product ka?",
        "Haan, usme niche Google photo bhi upload ho gaye hai, mobile mein aisa dikha raha hai, mai aapko screenshot dalta hu ek minute rukiye.",
        "Haan bataiye na aapke kitne catalog hai woh dikha du.",
        "Dekhiye ma'am, maine aapko dala dono photo, dono mein content same to same add on hue hai.",
        "Haan, mai aa jata hu chalo, aap link share kijiye.",
        "Okay okay ma'am chalo.",
        "Haan."
    ]
    
    print("\n--- Starting Hindi Conversation Verification ---\n")
    print("Agent: Two time photo upload ho gaya hai sir aapka?")
    
    for i, user_input in enumerate(inputs):
        print(f"\n[{i+1}] User: {user_input}")
        
        # Process message
        response_text, intent, _ = engine.get_response(
            user_input, 
            session.conversation_history,
            current_intent=session.current_topic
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

if __name__ == "__main__":
    run_verification()
