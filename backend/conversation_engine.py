import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from llm_client import llm_client

class SessionState:
    """Tracks the state of a single conversation session."""
    def __init__(self, session_id: str, profile: str = "engaged"):
        self.session_id = session_id
        self.profile = profile  # "engaged" or "not_engaged"
        self.start_time = datetime.now()
        self.retry_count = 0  # Track consecutive failed recognitions
        self.checklist = {}  # {item_key: bool}
        self.transcript = [] # List[Dict]
        self.context_stack = [] # Stack of topic IDs for hold/resume
        self.current_step_index = 0
        self.current_topic = None  # Current active topic
        
        # Store extracted information from conversation
        self.extracted_info = {
            "customer_name": None,
            "designation": None,
            "company_name": None,
            "location": None,
            "business_type": None,
            "product_category": None,
            "pain_points": [],
            "questions_asked": [],
            "preferences": {}
        }
    
    def hold_current_topic(self, new_topic: str):
        """Put current topic on hold and switch to a new one."""
        if self.current_topic:
            self.context_stack.append({
                "topic": self.current_topic,
                "step_index": self.current_step_index
            })
        self.current_topic = new_topic
    
    def resume_previous_topic(self):
        """Resume the most recently held topic."""
        if self.context_stack:
            previous = self.context_stack.pop()
            self.current_topic = previous["topic"]
            self.current_step_index = previous["step_index"]
            return True
        return False

class ConversationEngine:
    """Manages conversation flow using generated SOPs."""
    
    def __init__(self, sops_dir: str = "../sops"):
        """
        Initialize conversation engine.
        
        Args:
            sops_dir: Directory containing SOP JSON files
        """
        self.sops_dir = Path(__file__).parent / sops_dir
        self.sops = {}
        self.sessions = {} # {session_id: SessionState}
        self.load_sops()
        
    def load_sops(self):
        """Load all SOP files from directory."""
        if not self.sops_dir.exists():
            print(f"Warning: SOPs directory not found: {self.sops_dir}")
            return
        
        # Load knowledge base
        kb_file = self.sops_dir / "knowledge_base.json"
        if kb_file.exists():
            with open(kb_file, 'r', encoding='utf-8') as f:
                self.sops = json.load(f)
            # Flatten if nested under intent keys
        
        # Load individual SOP files (override KB if duplicate)
        for sop_file in self.sops_dir.glob("*_sop.json"):
            try:
                with open(sop_file, 'r', encoding='utf-8') as f:
                    sop = json.load(f)
                    intent = sop.get("intent", sop_file.stem)
                    self.sops[intent] = sop
                    print(f"Loaded SOP: {intent}")
            except Exception as e:
                print(f"Error loading {sop_file}: {e}")
                
        print(f"Total SOPs loaded: {len(self.sops)}")

    def get_or_create_session(self, session_id: Optional[str] = None) -> SessionState:
        """Get existing session or create a new one."""
        if not session_id or session_id not in self.sessions:
            new_id = session_id or str(uuid.uuid4())
            # Default to 'engaged' for WC2 for this prototype
            self.sessions[new_id] = SessionState(new_id, profile="engaged")
            
            # Initialize checklist from WC2 SOP if available
            wc2_sop = self.sops.get("welcome_call_wc2")
            if wc2_sop:
                checklist_defs = wc2_sop.get("checklist_definitions", {})
                for item in checklist_defs.keys():
                    self.sessions[new_id].checklist[item] = False
                    
            return self.sessions[new_id]
        return self.sessions[session_id]

    def detect_intent(self, user_message: str) -> Optional[str]:
        """
        Detect user intent from message.
        """
        user_lower = user_message.lower()
        
        # Check each SOP's triggers
        for intent, sop in self.sops.items():
            triggers = sop.get("common_triggers", [])
            for trigger in triggers:
                if isinstance(trigger, str) and trigger.lower() in user_lower:
                    return intent
        
        # Fallback keywords
        if "welcome" in user_lower or "feedback" in user_lower:
            return "welcome_call_wc2"
            
        return None
    
    def get_sop_context(self, intent: Optional[str], session: SessionState) -> str:
        """
        Get relevant SOP context for an intent, including Checklist Status and Knowledge Base.
        """
        if not intent:
            intent = "welcome_call_wc2" # Default to WC2 for this demo
            
        sop = self.sops.get(intent)
        
        if not sop:
            return "You are a helpful IndiaMART agent."
            
        # Get specific workflow based on profile
        profile_key = session.profile
        profile_data = sop.get("profiles", {}).get(profile_key, {})
        workflow = profile_data.get("workflow", [])
        
        # Build Checklist Status String
        checklist_status = "\n\n**MANDATORY CHECKLIST STATUS:**\n"
        checklist_defs = sop.get("checklist_definitions", {})
        
        # Sort checklist to allow sequential processing
        all_items = list(checklist_defs.keys())
        
        pending_items = []
        for item_key in all_items:
            is_done = session.checklist.get(item_key, False)
            status_icon = "[x]" if is_done else "[ ]"
            checklist_status += f"{status_icon} {checklist_defs.get(item_key, item_key)}\n"
            if not is_done:
                pending_items.append(item_key)

        # Identify Next Step
        next_step_hint = ""
        current_step = None
        
        # Simple logic: Find the first workflow step that has a pending checklist item
        for step in workflow:
            item = step.get("checklist_item")
            if item and not session.checklist.get(item, False):
                current_step = step
                break
        
        if not current_step and workflow:
             # If all checklist items done, or current step has no checklist item, pick based on index
             if session.current_step_index < len(workflow):
                 current_step = workflow[session.current_step_index]

        if current_step:
            next_step_hint = f"\n**CURRENT OBJECTIVE:** {current_step.get('action')}\nSuggest saying: \"{current_step.get('agent_says')}\""
        else:
            next_step_hint = "\n**CURRENT OBJECTIVE:** Conclusion/Wrap-up"

        # Add hold/resume context
        hold_context = ""
        if session.context_stack:
            hold_context = f"\n**ON HOLD**: {len(session.context_stack)} topic(s) paused. You can resume them by saying 'Let me get back to [topic]'."
        
        # Add conversation memory
        memory_context = "\n\n**CONVERSATION MEMORY:**\n"
        if session.extracted_info.get("customer_name"):
            memory_context += f"- Customer Name: {session.extracted_info['customer_name']}\n"
        if session.extracted_info.get("designation"):
            memory_context += f"- Designation: {session.extracted_info['designation']}\n"
        if session.extracted_info.get("company_name"):
            memory_context += f"- Company: {session.extracted_info['company_name']}\n"
        if session.extracted_info.get("location"):
            memory_context += f"- Location: {session.extracted_info['location']}\n"
        if session.extracted_info.get("business_type"):
            memory_context += f"- Business Type: {session.extracted_info['business_type']}\n"
        if session.extracted_info.get("pain_points"):
            memory_context += f"- Pain Points Mentioned: {', '.join(session.extracted_info['pain_points'][:3])}\n"
        if session.extracted_info.get("questions_asked"):
            memory_context += f"- Questions Asked: {', '.join(session.extracted_info['questions_asked'][:3])}\n"
        
        # Base Context
        context = f"**Scenario:** {sop.get('description')}\n"
        context += f"**Customer Profile:** {profile_data.get('description')}\n"
        context += checklist_status
        context += next_step_hint
        context += hold_context
        context += memory_context
        
        return context
    
    def get_knowledge_context(self, user_message: str) -> Tuple[str, bool]:
        """
        Search knowledge base for relevant context.
        Returns: (context_string, is_in_scope)
        """
        from knowledge_base import knowledge_base
        
        # Check if query is in scope
        is_in_scope = knowledge_base.is_in_scope(user_message)
        
        if not is_in_scope:
            return "", False
        
        # Search for relevant transcripts
        kb_context, found_match = knowledge_base.get_context_from_transcripts(user_message)
        
        return kb_context, is_in_scope
    
    def update_state_from_response(self, session: SessionState, llm_response: str):
        """
        Parse tags like <item_completed>key</item_completed> from LLM response.
        """
        # Simple tag parsing
        import re
        completed_items = re.findall(r'<item_completed>(.*?)</item_completed>', llm_response)
        for item in completed_items:
            item = item.strip()
            if item in session.checklist:
                session.checklist[item] = True
                print(f"Checklist Item Completed: {item}")
                
                # Advance step index roughly
                session.current_step_index += 1

    def extract_information(self, session: SessionState, user_message: str, agent_response: str):
        """
        Extract key information from the conversation and store in session.
        """
        user_lower = user_message.lower()
        
        # Extract name (improved pattern matching)
        import re
        
        # Pattern 1: Explicit statements
        name_patterns = [
            r"my name is ([a-zA-Z\s]+)",
            r"i'?m ([a-zA-Z\s]+)",
            r"i am ([a-zA-Z\s]+)",
            r"this is ([a-zA-Z\s]+)",
            r"speaking (with|to) ([a-zA-Z\s]+)",
            r"name's ([a-zA-Z\s]+)"
        ]
        
        extracted_name = None
        for pattern in name_patterns:
            match = re.search(pattern, user_message, re.IGNORECASE)
            if match:
                potential_name = match.group(1).strip(' .,!?')
                # Filter out common non-names
                exclusions = [
                    "here", "listening", "sorry", "waiting", "angry", "happy",
                    "the seller", "the buyer", "a seller", "a buyer",
                    "seller", "buyer", "customer", "agent", "user",
                    "executive", "available", "interested", "looking"
                ]
                if len(potential_name.split()) <= 3 and potential_name.lower() not in exclusions:
                    extracted_name = potential_name
                    break
        
        # Pattern 2: Contextual assumption (if message is short and looks like a name)
        if not extracted_name and len(user_message.split()) <= 2:
            clean_user = user_lower.strip(' .,!?')
            stop_words = [
                "hello", "hi", "yes", "no", "okay", "thanks", "bye", "stop", "start",
                "seller", "buyer", "sir", "madam", "ma'am", "please", "sure", "yep", "nope"
            ]
            # If it's just 1-2 words and not a command/greeting
            if clean_user not in stop_words:
                 # Assume it might be a name if it's capitalized
                 if user_message[0].isupper():
                     extracted_name = user_message.strip(' .,!?')

        if extracted_name:
             # Clean up name (title case)
             extracted_name = extracted_name.title()
             session.extracted_info["customer_name"] = extracted_name
             print(f"DEBUG: Extracted Name: {extracted_name}")

        # Priority: Extract Business AND Location together (e.g., "manufacture shoes in agra")
        combined_patterns = [
            r"manufacture (.+?) in (.+)",
            r"produce (.+?) in (.+)",
            r"selling (.+?) in (.+)",
            r"deal in (.+?) in (.+)",
            r"business of (.+?) in (.+)"
        ]
        for pattern in combined_patterns:
            match = re.search(pattern, user_message, re.IGNORECASE)
            if match:
                 biz = match.group(1).strip().title()
                 loc = match.group(2).strip().title()
                 # Basic validation to ensure we didn't capture a whole sentence
                 if len(biz.split()) <= 6 and len(loc.split()) <= 4:
                     session.extracted_info["business_type"] = biz
                     session.extracted_info["product_category"] = biz
                     session.extracted_info["location"] = loc
                     print(f"DEBUG: Extracted Compound - Biz: {biz}, Loc: {loc}")
                     # Don't return, allow other extractions (like Name) to run if needed
                     # But we can skip individual biz/loc checks to avoid overwriting with partials
        
        # Extract Location
        location_patterns = [
            r"based in ([a-zA-Z\s]+)",
            r"located in ([a-zA-Z\s]+)",
            r"from ([a-zA-Z\s]+) city",
            r"calling from ([a-zA-Z\s]+)"
        ]
        for pattern in location_patterns:
            match = re.search(pattern, user_message, re.IGNORECASE)
            if match:
                 loc = match.group(1).strip()
                 if len(loc.split()) <= 3: # Avoid long matches
                    session.extracted_info["location"] = loc.title()
                    print(f"DEBUG: Extracted Location: {loc}")
                    break

        # Extract Business/Product Interest
        biz_patterns = [
            r"deal in ([a-zA-Z\s]+)",
            r"manufacture ([a-zA-Z\s]+)",
            r"sell ([a-zA-Z\s]+)",
            r"business of ([a-zA-Z\s]+)"
        ]
        for pattern in biz_patterns:
            match = re.search(pattern, user_message, re.IGNORECASE)
            if match:
                 biz = match.group(1).strip().title()
                 session.extracted_info["business_type"] = biz
                 session.extracted_info["product_category"] = biz # Assume related
                 print(f"DEBUG: Extracted Business: {biz}")
                 break
        
        # Extract designation
        designation_keywords = ["owner", "manager", "director", "ceo", "founder", "partner"]
        for keyword in designation_keywords:
            if keyword in user_lower:
                session.extracted_info["designation"] = keyword.title()
                break
        
        # Extract pain points
        pain_indicators = ["problem", "issue", "not working", "difficult", "hard to", "can't", "unable"]
        for indicator in pain_indicators:
            if indicator in user_lower and user_message not in session.extracted_info["pain_points"]:
                session.extracted_info["pain_points"].append(user_message[:100])
                break
        
        # Extract questions
        if "?" in user_message and user_message not in session.extracted_info["questions_asked"]:
            session.extracted_info["questions_asked"].append(user_message[:100])

    def get_response(
        self,
        user_message: str,
        conversation_history: List[Dict[str, str]],
        current_intent: Optional[str] = None
    ) -> tuple[str, Optional[str], Dict]:
        """
        Get AI response for user message.
        Returns: (response_text, intent, extra_metadata)
        """
        # Get/Create Session (Hardcoded ID for single user demo)
        session_id = "demo_user_123" 
        session = self.get_or_create_session(session_id)
        
        # Search knowledge base for relevant context
        kb_context, is_in_scope = self.get_knowledge_context(user_message)
        
        # If completely out of scope, return fallback
        if not is_in_scope:
            fallback_response = "I'm sorry, I don't have information about that right now. Let me connect you to a sales person who can help you better. A sales representative will reach out to you shortly for further assistance."
            return fallback_response, current_intent, session.checklist
        
        # Detect intent 
        if not current_intent:
            current_intent = self.detect_intent(user_message) or "welcome_call_wc2"
            
        # Extract information immediately so it's available for the prompt
        self.extract_information(session, user_message, "")
        
        # Get SOP Context
        sop_context = self.get_sop_context(current_intent, session)
        
        # Combine SOP context with knowledge base context
        full_context = sop_context
        if kb_context:
            full_context += f"\n\n{kb_context}"
        
        # Add current message to history if not already present
        # (Frontend might include it in history automatically)
        if conversation_history and conversation_history[-1].get("content") == user_message:
            full_history = conversation_history
        else:
            full_history = conversation_history + [
                {"role": "user", "content": user_message}
            ]
        
        # Get response from LLM
        response = llm_client.get_conversation_response(
            conversation_history=full_history,
            sop_context=full_context
        )
        
        if not response:
            print("ERROR: LLM returned None. Returning fallback.")
            return "I'm sorry, I encountered a technical glitch. Could you please say that again?", current_intent, session.checklist

        # Check for UNCLEAR input
        if "<UNCLEAR>" in response:
            session.retry_count += 1
            print(f"⚠️ Unclear Input Detected. Retry Count: {session.retry_count}")
            
            if session.retry_count >= 3:
                # 3rd strike: Fallback
                session.retry_count = 0 # Reset
                fallback = "I'm sorry, I don't have information about that right now. Let me connect you to a sales person who can help you better. A sales representative will reach out to you shortly for further assistance."
                return fallback, current_intent, session.checklist
            else:
                # 1st/2nd strike: Ask to repeat
                retry_msg = "Sorry, I didn't catch that. Could you please repeat?"
                return retry_msg, current_intent, session.checklist
        else:
            # Clear input - Reset retry count
            session.retry_count = 0
        
        # Update State
        self.update_state_from_response(session, response)
        
        # Extract information from conversation
        self.extract_information(session, user_message, response)
        
        # Clean response for user (remove tags)
        clean_response = response.replace("<item_completed>", "").replace("</item_completed>", "")
        # Remove the internal key if it leaked
        import re
        clean_response = re.sub(r'[a-z_]+', '', clean_response) if clean_response.strip() in session.checklist else clean_response
        
        # Better cleaner
        clean_response = re.sub(r'<.*?>', '', response).strip()

        return clean_response, current_intent, session.checklist


# Global conversation engine instance
conversation_engine = ConversationEngine()
