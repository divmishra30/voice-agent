"""FastAPI server for Voice Agent backend."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional, Dict
from conversation_engine import conversation_engine
from config import settings
import os

app = FastAPI(title="IndiaMART Voice Agent API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Message(BaseModel):
    """Message model."""
    role: str
    content: str


class ChatRequest(BaseModel):
    """Chat request model."""
    message: str
    conversation_history: List[Message] = []
    current_intent: Optional[str] = None


class ChatResponse(BaseModel):
    """Chat response model."""
    response: str
    intent: Optional[str] = None
    sops_loaded: int
    checklist: Optional[Dict[str, bool]] = {}


# API Endpoints MUST be defined BEFORE mounting StaticFiles at root "/"

@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "sops_loaded": len(conversation_engine.sops)
    }


@app.get("/api/sops")
async def get_sops():
    """Get all loaded SOPs."""
    return {
        "sops": list(conversation_engine.sops.keys()),
        "count": len(conversation_engine.sops)
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Handle chat messages."""
    try:
        # Convert Pydantic models to dicts
        history = [{"role": msg.role, "content": msg.content} 
                   for msg in request.conversation_history]
        
        # Get response from conversation engine
        response, intent, checklist = conversation_engine.get_response(
            user_message=request.message,
            conversation_history=history,
            current_intent=request.current_intent
        )
        
        return ChatResponse(
            response=response,
            intent=intent,
            sops_loaded=len(conversation_engine.sops),
            checklist=checklist
        )
        
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/reset")
async def reset_conversation():
    """Reset conversation history."""
    return {"status": "reset", "message": "Conversation history cleared"}


@app.post("/api/tts")
async def text_to_speech(request: dict):
    """Convert text to speech using Murf.ai."""
    import httpx
    
    text = request.get("text", "")
    if not text:
        raise HTTPException(status_code=400, detail="Text is required")
    
    # Check if API key is configured
    if not settings.elevenlabs_api_key or "sk_" not in settings.elevenlabs_api_key:
        print("⚠️ ElevenLabs API key not configured")
        return {"audio_url": None, "message": "ElevenLabs API key not configured. Using browser TTS."}
    
    print(f"🎙️ ElevenLabs TTS Request:")
    print(f"  Voice ID: {settings.elevenlabs_voice_id}")
    print(f"  Text: {text[:50]}...")
    
    try:
        # ElevenLabs API endpoint
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{settings.elevenlabs_voice_id}"
        
        headers = {
            "xi-api-key": settings.elevenlabs_api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "text": text,
            "model_id": "eleven_multilingual_v2", # Supports Hindi & English
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers, timeout=30.0)
            
            print(f"📡 ElevenLabs Response: {response.status_code}")
            
            if response.status_code == 200:
                import base64
                # ElevenLabs returns raw audio bytes
                audio_base64 = base64.b64encode(response.content).decode('utf-8')
                print(f"✅ ElevenLabs audio generated successfully ({len(audio_base64)} chars)")
                return {"audio_base64": audio_base64}
            else:
                print(f"❌ ElevenLabs API error: {response.status_code}")
                # print details if possible
                try:
                    print(f"   Details: {response.text}")
                except:
                    pass
                return {"audio_url": None, "message": "TTS API error. Using browser TTS."}
                
    except Exception as e:
        print(f"❌ ElevenLabs TTS exception: {type(e).__name__}: {str(e)}")
        return {"audio_url": None, "message": "TTS service unavailable. Using browser TTS."}



@app.get("/api/report")
async def get_call_report():
    """Generate quality report for the current session."""
    from report_generator import report_generator
    
    # Get the demo session
    session_id = "demo_user_123"
    session = conversation_engine.sessions.get(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="No active session found")
    
    # Get WC2 SOP
    wc2_sop = conversation_engine.sops.get("welcome_call_wc2")
    if not wc2_sop:
        raise HTTPException(status_code=500, detail="WC2 SOP not loaded")
    
    # Generate report
    report = report_generator.generate_report(session, wc2_sop)
    
    return report


@app.get("/api/report/markdown")
async def get_call_report_markdown():
    """Generate quality report in markdown format."""
    from report_generator import report_generator
    
    session_id = "demo_user_123"
    session = conversation_engine.sessions.get(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="No active session found")
    
    wc2_sop = conversation_engine.sops.get("welcome_call_wc2")
    if not wc2_sop:
        raise HTTPException(status_code=500, detail="WC2 SOP not loaded")
    
    report = report_generator.generate_report(session, wc2_sop)
    markdown = report_generator.format_report_markdown(report)
    
    return {"markdown": markdown}


# Serve frontend files - MUST be last to avoid catching API requests
frontend_path = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_path):
    print(f"Mounting frontend from: {frontend_path}")
    app.mount("/", StaticFiles(directory=frontend_path, html=True), name="frontend")
else:
    print(f"WARNING: Frontend directory not found at {frontend_path}")


if __name__ == "__main__":
    import uvicorn
    # Clean up old processes if needed manually, but reload=True should handle it
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
