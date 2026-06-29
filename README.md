# IndiaMART Voice Agent - AI Policy Writer

Auto-generated SOPs from call transcripts + Working voice agent prototype

## 🎯 What This Does

1. **Analyzes 32K+ call transcripts** → Extracts patterns using Claude Sonnet 4
2. **Generates SOPs automatically** → No manual SOP writing needed
3. **Powers a voice agent** → Real conversations via microphone

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Modern browser (Chrome/Edge for voice features)
- IM LLM Gateway API key

### Step 1: Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### Step 2: Configure API Key

Create a `.env` file in the root directory:

```bash
cp .env.example .env
```

Edit `.env` and add your API key:
```
IM_LLM_API_KEY=your-actual-api-key-here
```

### Step 3: Generate SOPs

```bash
cd backend
python sop_generator.py
```

This will:
- Analyze the call transcripts CSV
- Generate structured SOPs
- Save to `sops/` directory

### Step 4: Start Backend Server

```bash
cd backend
python main.py
```

Server will start on `http://localhost:8000`

### Step 5: Open Frontend

Open in your browser:
```
http://localhost:8000
```

Or directly open `frontend/index.html`

## 🎤 How to Use

1. **Click the microphone button** 🎤
2. **Speak your query** (e.g., "I want to add a new product")
3. **AI responds** with voice and text
4. **Continue the conversation** naturally

### Example Queries

- "How do I add a product to my catalog?"
- "I want to delete some products"
- "Tell me about buy leads"
- "How can I edit my product details?"

## 📁 Project Structure

```
VOICE AGENT/
├── backend/
│   ├── main.py                 # FastAPI server
│   ├── sop_generator.py        # SOP generation script
│   ├── conversation_engine.py  # Conversation logic
│   ├── llm_client.py          # IM LLM Gateway client
│   ├── config.py              # Configuration
│   └── requirements.txt       # Dependencies
│
├── frontend/
│   ├── index.html             # UI
│   ├── style.css              # Styling
│   └── app.js                 # Voice agent logic
│
├── sops/                      # Generated SOPs (auto-created)
│   ├── add_edit_delete_products_sop.json
│   ├── knowledge_base.json
│   └── knowledge_base.md
│
├── data/
│   └── Call Transcriptions - IM Hackathon - Transciption.csv
│
└── .env                       # API configuration
```

## 🔧 Configuration

### Models Used

- **SOP Generation**: `anthropic/claude-sonnet-4` (best for analysis)
- **Conversations**: `google/gemini-2.5-flash` (fast, natural)

### Environment Variables

```bash
IM_LLM_API_KEY=your-api-key
IM_LLM_BASE_URL=https://imllm.intermesh.net/v1
SOP_GENERATION_MODEL=anthropic/claude-sonnet-4
CONVERSATION_MODEL=google/gemini-2.5-flash
HOST=localhost
PORT=8000
```

## 📊 Features

### ✅ Completed

- [x] Automatic SOP generation from transcripts
- [x] Intent detection and classification
- [x] Web-based voice interface
- [x] Microphone input (Web Speech API)
- [x] Text-to-speech output
- [x] Conversation history
- [x] Real-time status indicators
- [x] Modern, responsive UI

### 🎯 Use Cases Covered

- Product Management (Add/Edit/Delete)
- Buy Leads queries
- General IndiaMART support

## 🧪 Testing

1. **Test SOP Generation:**
   ```bash
   cd backend
   python sop_generator.py
   ```
   Check `sops/` directory for generated files

2. **Test Backend API:**
   ```bash
   curl http://localhost:8000/api/health
   curl http://localhost:8000/api/sops
   ```

3. **Test Voice Agent:**
   - Open frontend in browser
   - Click microphone
   - Speak a query
   - Verify response

## 🎨 UI Features

- **Gradient backgrounds** - Modern, vibrant design
- **Smooth animations** - Message slides, button pulses
- **Voice visualization** - Red pulse when listening
- **Status indicators** - Connection, intent, SOPs loaded
- **Responsive layout** - Works on desktop and mobile

## 🔊 Browser Support

### Voice Features

- ✅ Chrome/Edge (Recommended)
- ✅ Safari (limited)
- ❌ Firefox (Web Speech API support varies)

## 🐛 Troubleshooting

### "Backend Offline" Error
- Check if backend server is running: `python backend/main.py`
- Verify port 8000 is not in use

### "Speech recognition not supported"
- Use Chrome or Edge browser
- Allow microphone permissions

### No SOPs Generated
- Check if API key is set in `.env`
- Verify CSV file exists in `data/` directory
- Check console for errors

### Voice Not Working
- Check browser microphone permissions
- Unmute the voice output (speaker icon)
- Try refreshing the page

## 📝 API Endpoints

### GET `/api/health`
Check backend status and SOPs loaded

### GET `/api/sops`
List all loaded SOPs

### POST `/api/chat`
Send message and get AI response
```json
{
  "message": "How do I add a product?",
  "conversation_history": [],
  "current_intent": null
}
```

### POST `/api/reset`
Reset conversation history

## 🎓 How It Works

1. **SOP Generation Phase:**
   - Reads call transcripts from CSV
   - Groups by disposition (Add/Edit/Delete Products, Buy Leads, etc.)
   - Uses Claude Sonnet 4 to analyze patterns
   - Generates structured JSON SOPs with workflows

2. **Voice Agent Phase:**
   - User speaks into microphone
   - Browser converts speech to text (Web Speech API)
   - Text sent to backend
   - Intent detected, relevant SOP loaded
   - Gemini generates contextual response
   - Response converted to speech (Speech Synthesis API)

## 🎯 Hackathon Deliverables

### ✅ 1. Working Voice Agent
- Browser-based interface
- Microphone input/output
- Handles product management queries
- Handles buy leads queries
- Natural conversation flow

### ✅ 2. Generated SOPs
- Structured JSON format
- Decision trees and workflows
- Markdown knowledge base

### ✅ 3. One-Slide Presentation
- System architecture diagram
- Generated SOP examples
- Tech stack overview
- See: `presentation/` directory (to be created)

## 🔐 Security Notes

- Never commit `.env` file
- API keys are stored locally only
- No sensitive data in frontend
- CORS enabled for localhost only (update for production)

## 📈 Future Enhancements

- [ ] Add more dispositions/use cases
- [ ] Improve intent detection accuracy
- [ ] Add conversation analytics
- [ ] Multi-language support
- [ ] Voice activity detection
- [ ] Persistent conversation storage
- [ ] Admin dashboard

## 📄 License

Created for IndiaMART Hackathon 2025

---

**Made with ❤️ using IM LLM Gateway, Web Speech API, and FastAPI**
