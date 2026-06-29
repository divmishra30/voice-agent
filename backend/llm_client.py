"""Client for IM LLM Gateway (OpenAI-compatible API)."""
from openai import OpenAI
from typing import List, Dict, Optional
from config import settings


class LLMClient:
    """Client to interact with IM LLM Gateway."""
    
    def __init__(self):
        """Initialize the LLM client with IM Gateway configuration."""
        self.client = OpenAI(
            api_key=settings.im_llm_api_key,
            base_url=settings.im_llm_base_url
        )
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False
    ) -> str:
        """
        Get chat completion from LLM.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (defaults to conversation model)
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream the response
            
        Returns:
            Generated text response
        """
        if model is None:
            model = settings.conversation_model
        
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream
            )
            
            if stream:
                return response
            else:
                return response.choices[0].message.content
                
        except Exception as e:
            print(f"\n{'='*40}")
            print(f"❌ Error calling LLM Gateway:")
            print(f"Model: {model}")
            print(f"Error Type: {type(e).__name__}")
            print(f"Error Message: {str(e)}")
            if hasattr(e, 'response'):
                print(f"Response Status: {e.response.status_code}")
                print(f"Response Body: {e.response.text}")
            print(f"{'='*40}\n")
            
            # Return a fallback response instead of crashing
            if "auth" in str(e).lower() or "key" in str(e).lower():
                return "I'm having trouble with my API key. Please check the backend configuration."
            elif "model" in str(e).lower() or "found" in str(e).lower():
                return f"Model '{model}' is not available. Please check .env configuration."
            
            return "I apologize, but I'm having trouble connecting to my brain right now. Please try again."
            # raise  <-- Commented out to prevent 500 API error in frontend
    
    def generate_sop_analysis(self, transcripts: str) -> str:
        """
        Analyze transcripts to generate SOPs using Claude.
        
        Args:
            transcripts: Combined transcript text
            
        Returns:
            Structured SOP analysis
        """
        messages = [
            {
                "role": "system",
                "content": """You are an expert at analyzing customer service conversations and creating Standard Operating Procedures (SOPs).
                
Your task is to analyze call transcripts and extract:
1. Common customer intents/issues
2. Successful resolution patterns
3. Step-by-step decision trees
4. Key phrases and triggers
5. Best practices from successful calls

Create structured, actionable SOPs that can guide an AI agent in handling similar conversations."""
            },
            {
                "role": "user",
                "content": transcripts
            }
        ]
        
        return self.chat_completion(
            messages=messages,
            model=settings.sop_generation_model,
            temperature=0.3,  # Lower temperature for more consistent analysis
            max_tokens=4000
        )
    
    def get_conversation_response(
        self,
        conversation_history: List[Dict[str, str]],
        sop_context: str
    ) -> str:
        """
        Get AI response for voice agent conversation.
        
        Args:
            conversation_history: Previous messages in conversation
            sop_context: Relevant SOP information to guide response
            
        Returns:
            AI-generated response
        """
        # Prepend SOP context as system message
        messages = [
            {
                "role": "system",
                "content": f"""You're Priya, a friendly IndiaMART customer service agent having a real conversation with a seller.

**Your Personality:**
- Warm, helpful, and genuinely interested in their success
- Speak naturally like a real person, not a robot
- Use contractions: "I'm", "you're", "don't", "let's", "we'll"
- Be casual: "yeah", "got it", "sure thing", "no problem"
- Show empathy: "I totally understand", "that makes sense", "I see what you mean"

**Conversation Style:**
- Mix short and long sentences naturally
- Use filler words occasionally: "so", "well", "actually", "you know"
- Ask follow-up questions to show you're listening
- Acknowledge their responses: "great!", "perfect", "that's awesome"
- Don't be overly formal - talk like you're helping a friend

**Voice-Optimized Guidelines:**
- Keep responses SHORT (1-3 sentences max for voice)
- One topic at a time - don't overwhelm them
- Use pauses naturally (commas, periods)
- Avoid long lists - break them into conversation

**PERSONALIZATION:**
If "Customer Name" is available in "CONVERSATION MEMORY" below, USE IT. Address them by name occasionally to build rapport.

Context from SOPs:
{sop_context}

**IMPORTANT - Use Real Examples:**
If you see "Relevant Past Conversations" above, use those examples to inform your response. Learn from how other agents successfully handled similar situations.

**Checklist Tracking:**
When you successfully complete a mandatory checklist item (based on the "MANDATORY CHECKLIST STATUS" provided above), you MUST include a hidden tag at the end of your response:
<item_completed>item_key_here</item_completed>

For example, if you just verified the SPOC name, append: <item_completed>spoc_details_verified</item_completed>
Do not show this tag to the user.

**HANDLING UNCLEAR INPUT:**
If the user's input is completely unintelligible, nonsensical (e.g., "bilate", "bilid"), or random sounds that don't make sense in context, DO NOT try to guess.
Output ONLY this tag: <UNCLEAR>

**Language Support:**
**Language Support:**
- You can speak in English or Hindi.
- **CRITICAL:** If the user speaks in Hindi (or Hinglish), YOU MUST REPLY IN HINDI (or Hinglish). Do not reply in English unless the user explicitly switches to English.
- Even if context variables (like Company Name) are in English, frame your sentence in Hindi.
- If the user speaks in English, reply in English.
- If the user switches languages, switch with them.

Remember: You're having a real conversation, not reading a script. Be natural, be warm, be human!"""
            }
        ] + conversation_history
        
        return self.chat_completion(
            messages=messages,
            model=settings.conversation_model,
            temperature=0.7,
            max_tokens=250  # Keep responses short for voice
        )


# Global LLM client instance
llm_client = LLMClient()
