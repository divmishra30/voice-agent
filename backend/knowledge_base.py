"""Knowledge Base - Semantic search over call transcripts for RAG."""
import pandas as pd
import json
from typing import List, Dict, Tuple
from pathlib import Path


class TranscriptKnowledgeBase:
    """Search call transcripts for relevant answers."""
    
    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.df = None
        self.load_transcripts()
    
    def load_transcripts(self):
        """Load call transcripts from CSV."""
        print(f"Loading knowledge base from {self.csv_path}...")
        self.df = pd.read_csv(self.csv_path)
        print(f"Loaded {len(self.df)} call transcripts")
    
    def search_similar_calls(self, query: str, top_k: int = 3) -> List[Dict]:
        """
        Search for similar calls based on query.
        Uses simple keyword matching for now (can be upgraded to embeddings).
        """
        if self.df is None:
            return []
        
        query_lower = query.lower()
        # Filter stopwords for better relevance
        stopwords = {'what', 'are', 'the', 'is', 'a', 'an', 'to', 'for', 'of', 'in', 'on', 'at', 'by', 'it', 'this', 'that', 'i', 'you', 'my', 'how', 'do', 'does', 'can'}
        keywords = [k for k in query_lower.split() if k not in stopwords]
        
        if not keywords:
            keywords = query_lower.split() # Fallback if everything was a stopword
        
        # Score each transcript based on keyword matches
        scores = []
        for idx, row in self.df.iterrows():
            transcript = str(row.get('Call Transcript', '')).lower()
            summary = str(row.get('Summary', '')).lower()
            combined = transcript + " " + summary
            
            # Weighted Scoring
            score = 0
            
            # 1. Check Keywords
            for keyword in keywords:
                if keyword in summary:
                    score += 3  # High weight for summary match
                if keyword in transcript:
                    score += 1  # Standard weight
            
            # 2. Check Exact Phrase Bonus (if query length > 1 word)
            if len(keywords) > 1 and query_lower in combined:
                score += 5  # Bonus for exact phrase match
            
            if score > 0:
                scores.append({
                    'index': idx,
                    'score': score,
                    'transcript': row.get('Call Transcript', ''),
                    'summary': row.get('Summary', ''),
                    'disposition': row.get('Call Disposition', 'Unknown')
                })
        
        # Sort by score and return top_k
        scores.sort(key=lambda x: x['score'], reverse=True)
        return scores[:top_k]
    
    def get_greeting_examples(self, limit: int = 5) -> str:
        """
        Extract greeting examples from transcripts.
        Executive = Agent, User = Customer
        """
        if self.df is None:
            return ""
        
        greeting_examples = []
        greeting_keywords = ['hello', 'hi', 'good morning', 'namaste', 'kya hal hai', 'how are you']
        
        for idx, row in self.df.iterrows():
            transcript = str(row.get('Call Transcript', '')).lower()
            
            # Check if transcript contains greetings
            if any(keyword in transcript for keyword in greeting_keywords):
                # Get first few lines of transcript (usually contains greeting)
                full_transcript = str(row.get('Call Transcript', ''))
                lines = full_transcript.split('\n')[:6]  # First 6 lines
                
                if len(lines) > 0:
                    greeting_examples.append('\n'.join(lines))
                    
                if len(greeting_examples) >= limit:
                    break
        
        if not greeting_examples:
            return ""
        
        context = "**Example Greetings from Real Calls (Executive = Agent, User = Customer):**\n\n"
        for i, example in enumerate(greeting_examples[:3], 1):
            context += f"Example {i}:\n{example}\n\n"
        
        return context
    
    def get_context_from_transcripts(self, query: str) -> Tuple[str, bool]:
        """
        Get relevant context from transcripts.
        Returns: (context_string, found_match)
        """
        query_lower = query.lower()
        
        # Check if this is a greeting
        greeting_keywords = ['hello', 'hi', 'hey', 'namaste', 'kya hal hai', 'how are you', 'good morning']
        is_greeting = any(keyword in query_lower for keyword in greeting_keywords)
        
        if is_greeting:
            # Return greeting examples from transcripts
            greeting_context = self.get_greeting_examples()
            if greeting_context:
                return greeting_context, True
        
        # Otherwise, search for similar calls
        similar_calls = self.search_similar_calls(query, top_k=3)
        
        if not similar_calls:
            return "", False
        
        # Build context from similar calls
        context = "**Relevant Past Conversations:**\n\n"
        
        for i, call in enumerate(similar_calls, 1):
            context += f"Example {i} ({call['disposition']}):\n"
            
            # Add summary if available
            if call['summary'] and call['summary'] != 'nan':
                context += f"Summary: {call['summary'][:200]}...\n"
            
            context += "\n"
        
        return context, True
    
    def is_in_scope(self, query: str) -> bool:
        """
        Check if query is related to IndiaMART topics or is a greeting/casual conversation.
        """
        query_lower = query.lower()
        
        # Common greetings and casual phrases (English + Hindi)
        greetings = [
            'hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening',
            'namaste', 'namaskar', 'kya hal hai', 'kaise ho', 'how are you',
            'what\'s up', 'whatsup', 'sup', 'howdy', 'greetings',
            'thanks', 'thank you', 'dhanyavaad', 'shukriya',
            'yes', 'no', 'okay', 'ok', 'sure', 'alright', 'fine',
            'haan', 'nahi', 'theek hai', 'accha', 'badhiya'
        ]
        
        # Check for greetings first
        if any(greeting in query_lower for greeting in greetings):
            print(f"DEBUG: Found greeting match in '{query_lower}'")
            return True
        
        print(f"DEBUG: No greeting match in '{query_lower}'")
        
        # IndiaMART business keywords
        indiamart_keywords = [
            'product', 'catalog', 'lead', 'buyer', 'seller', 'indiamart',
            'buy', 'sell', 'business', 'enquiry', 'inquiry', 'lms',
            'pns', 'rating', 'review', 'photo', 'image', 'price',
            'order', 'quotation', 'whatsapp', 'call', 'contact',
            'customer', 'supplier', 'manufacturer', 'dealer', 'trader',
            'gst', 'tax', 'invoice', 'bill', 'payment', 'charge', 'cost',
            'account', 'profile', 'login', 'password', 'otp', 'verification',
            'subscription', 'plan', 'package', 'paid', 'free', 'service',
            'feature', 'benefit', 'upgrade', 'gold', 'platinum', 'trustseal',
            'verified', 'label', 'badge', 'score', 'rank', 'boost',
            'promotion', 'advertisement', 'manager', 'description', 'rate',
            'refund', 'cancel', 'renew', 'expire', 'app', 'website',
            'desktop', 'mobile', 'logout', 'register', 'signup', 'signin',
            'support', 'help', 'email', 'ticket', 'complaint', 'feedback',
            'star', 'trade', 'company', 'industry', 'category', 'item',
            'good', 'search', 'find', 'wholesaler', 'distributor',
            'retailer', 'exporter', 'importer', 'agent', 'broker'
        ]
        
        # Check if any IndiaMART keyword is in the query
        return any(keyword in query_lower for keyword in indiamart_keywords)


# Global instance
kb_path = Path(__file__).parent / "../data/Call Transcriptions - IM Hackathon - Transciption.csv"
knowledge_base = TranscriptKnowledgeBase(str(kb_path))
