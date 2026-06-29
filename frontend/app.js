// Voice Agent Frontend Application
class VoiceAgent {
    constructor() {
        this.apiUrl = 'http://localhost:8000/api';
        this.conversationHistory = [];
        this.currentIntent = null;
        this.isListening = false;
        this.isMuted = false;
        this.lastActivityTime = Date.now();
        this.inactivityTimer = null;
        
        // Speech management
        this.isSpeaking = false;
        this.currentAudio = null;
        this.speechQueue = [];

        // Web Speech API
        this.recognition = null;
        this.synthesis = window.speechSynthesis;

        this.initializeSpeechRecognition();
        this.initializeUI();
        this.checkBackendStatus();

        // Filler phrases for latency masking
        this.fillers = [
            "Just a moment...",
            "Let me check that for you...",
            "Thinking...",
            "One second...",
            "Let me see...",
            "Hold on..."
        ];
        this.fillerTimeout = null;
        this.lang = 'en-US'; // Default language
    }

    initializeSpeechRecognition() {
        // Check browser support
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

        if (!SpeechRecognition) {
            this.showError('Speech recognition not supported in this browser. Please use Chrome or Edge.');
            return;
        }

        this.recognition = new SpeechRecognition();
        this.recognition.continuous = false; // Will be set to true in continuous mode
        this.recognition.interimResults = false;
        this.recognition.lang = this.lang;

        this.recognition.onstart = () => {
            this.isListening = true;
            this.updateVoiceButton(true);
            this.updateVisualizerState(true); // Visualizer ON (Listening)
            this.updateVoiceStatus('Listening...');
        };

        this.recognition.onresult = (event) => {
            const last = event.results.length - 1;
            const transcript = event.results[last][0].transcript;
            
            // User started speaking - stop agent immediately
            if (this.isSpeaking) {
                this.stopSpeaking();
            }
            
            // Only process final results
            if (event.results[last].isFinal) {
                console.log('Heard:', transcript);
                this.lastActivityTime = Date.now(); // Reset inactivity timer
                this.handleUserMessage(transcript);
            }
        };

        this.recognition.onerror = (event) => {
            console.error('Speech recognition error:', event.error);
            
            // Don't show error for aborted (user stopped)
            if (event.error !== 'aborted') {
                this.updateVoiceStatus('Error: ' + event.error);
            }
            
            // Restart if still in listening mode and error is not fatal
            if (this.isListening && event.error !== 'no-speech') {
                setTimeout(() => {
                    if (this.isListening) {
                        try {
                            this.recognition.start();
                        } catch (e) {
                            console.error('Failed to restart:', e);
                        }
                    }
                }, 1000);
            }
        };

        this.recognition.onend = () => {
            // Restart if still in listening mode AND agent is NOT speaking
            if (this.isListening && !this.isSpeaking) {
                try {
                    this.recognition.start();
                } catch (error) {
                    console.error('Error restarting recognition:', error);
                }
            } else if (!this.isListening) {
                this.updateVoiceButton(false);
                this.updateVoiceStatus('Ready');
            }
        };
    }

    initializeUI() {
        // Get UI elements
        this.controlButton = document.getElementById('controlButton');
        this.messagesContainer = document.getElementById('messages');
        this.voiceVisualizer = document.getElementById('voiceVisualizer');
        this.statusText = document.getElementById('statusText');
        this.checklistToggle = document.getElementById('checklistToggle');
        this.checklistSidebar = document.getElementById('checklistSidebar');
        this.exportButton = document.getElementById('exportButton');
        this.languageSelect = document.getElementById('languageSelect');

        // Event listeners
        if (this.controlButton) {
            this.controlButton.addEventListener('click', () => this.toggleListening());
        }
        
        if (this.exportButton) {
            this.exportButton.addEventListener('click', () => this.exportChat());
        }
        
        if (this.checklistToggle) {
            this.checklistToggle.addEventListener('click', () => {
                this.checklistSidebar.classList.toggle('active');
            });
        }
        
        if (this.languageSelect) {
            this.languageSelect.addEventListener('change', (e) => {
                this.lang = e.target.value;
                if (this.recognition) {
                    this.recognition.lang = this.lang;
                    console.log('Language changed to:', this.lang);
                }
            });
        }
    }

    async checkBackendStatus() {
        try {
            const response = await fetch(`${this.apiUrl}/health`);
            const data = await response.json();
            console.log('Backend connected:', data);
        } catch (error) {
            console.error('Backend not available:', error);
            this.showError('Cannot connect to backend. Make sure the server is running on port 8000.');
        }
    }

    toggleListening() {
        if (!this.recognition) {
            this.showError('Speech recognition not available');
            return;
        }

        if (this.isListening) {
            // Stop continuous listening
            this.isListening = false;
            this.recognition.stop();
            this.endConversation();
        } else {
            // Start listening state
            this.isListening = true;
            this.updateVoiceButton(true);
            
            const welcomeText = "Hi thanks for calling indiamart , my name is priya and what can i help you with";

            // Hide export button when starting
            if (this.exportButton) this.exportButton.style.display = 'none';

            // Add welcome to history
            this.conversationHistory.push({ role: 'assistant', content: welcomeText });

            if (this.isMuted) {
                this.addMessage(welcomeText, 'agent');
                this.startContinuousListening();
            } else {
                this.speak(welcomeText);
            }
        }
    }

    startContinuousListening() {
        this.lastActivityTime = Date.now();
        
        // Reconfigure recognition for continuous mode
        this.recognition.continuous = true;
        this.recognition.interimResults = true;
        
        try {
            this.recognition.start();
            this.updateVoiceButton(true);
            this.updateVoiceStatus('Listening continuously...');
        } catch (error) {
            console.error('Error starting recognition:', error);
            this.isListening = false;
            this.updateVoiceButton(false);
        }
    }

    async endConversation() {
        // Send closing greeting
        const closingMessage = "Thank you so much for your time today! It was great talking with you. If you need anything else, feel free to reach out anytime. Have a wonderful day!";
        
        // Add to history
        this.conversationHistory.push({ role: 'assistant', content: closingMessage });

        this.addMessage(closingMessage, 'agent');
        await this.speak(closingMessage);
        
        this.updateVoiceStatus('Conversation ended');
        
        if (this.exportButton) {
            this.exportButton.style.display = 'block';
        }
    }

    exportChat() {
        if (this.conversationHistory.length === 0) return;

        const timestamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
        const filename = `IndiaMART_Chat_${timestamp}.txt`;
        
        let content = "IndiaMART Voice Agent - Conversation History\\n";
        content += "===========================================\\n\\n";
        
        this.conversationHistory.forEach(msg => {
            const role = msg.role === 'user' ? 'Customer' : 'Priya (Agent)';
            content += `[${role}]: ${msg.content}\\n\\n`;
        });
        
        const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        document.body.appendChild(a); // Required for Firefox
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
    }

    async handleUserMessage(message) {
        // Add user message to UI
        this.addMessage(message, 'user');

        // Add to conversation history
        this.conversationHistory.push({
            role: 'user',
            content: message
        });

        // Show typing indicator
        this.showTypingIndicator();

        try {
            // Start filler timer (2 seconds)
            this.fillerTimeout = setTimeout(() => {
                this.playFiller();
            }, 2000);

            // Send to backend
            const response = await fetch(`${this.apiUrl}/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    message: message,
                    conversation_history: this.conversationHistory,
                    current_intent: this.currentIntent
                })
            });

            if (this.fillerTimeout) clearTimeout(this.fillerTimeout);

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();

            // Add agent response to history
            this.conversationHistory.push({
                role: 'assistant',
                content: data.response
            });

            // Start speaking (will handle adding message to UI when ready)
            if (this.isMuted) {
                this.hideTypingIndicator();
                this.addMessage(data.response, 'agent');
            } else {
                this.speak(data.response);
            }

        } catch (error) {
            console.error('Error getting response:', error);
            this.hideTypingIndicator();
            const errMsg = 'Sorry, I encountered an error. Please try again.';
            this.conversationHistory.push({ role: 'assistant', content: errMsg });
            this.addMessage(errMsg, 'agent');
            this.showError('Failed to get response from server');
        }
    }

    updateChecklistUI(checklist) {
        const container = document.getElementById('checklist-items');
        if (!container) return;
        
        container.innerHTML = ''; // Clear current
        
        for (const [key, isDone] of Object.entries(checklist)) {
            const itemDiv = document.createElement('div');
            itemDiv.style.cssText = `
                display: flex;
                align-items: center;
                gap: 10px;
                font-size: 0.9rem;
                opacity: ${isDone ? '1' : '0.7'};
                color: ${isDone ? '#4ade80' : 'white'};
            `;
            
            // Format key to text
            const label = key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
            
            itemDiv.innerHTML = `
                <span style="font-size: 1.2rem;">${isDone ? '✅' : '⬜'}</span>
                <span>${label}</span>
            `;
            
            container.appendChild(itemDiv);
        }
    }

    addMessage(text, sender) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}-message`;

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = sender === 'user' ? '👤' : '🤖';

        const content = document.createElement('div');
        content.className = 'message-content';

        const textP = document.createElement('p');
        textP.textContent = text;

        const time = document.createElement('span');
        time.className = 'message-time';
        time.textContent = new Date().toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit'
        });

        content.appendChild(textP);
        content.appendChild(time);
        messageDiv.appendChild(avatar);
        messageDiv.appendChild(content);

        this.messagesContainer.appendChild(messageDiv);

        // Scroll to bottom
        this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }

    showTypingIndicator() {
        const indicator = document.createElement('div');
        indicator.className = 'message agent-message typing-indicator-message';
        indicator.id = 'typingIndicator';

        const avatar = document.createElement('div');
        avatar.className = 'message-avatar';
        avatar.textContent = '🤖';

        const typing = document.createElement('div');
        typing.className = 'typing-indicator';
        typing.innerHTML = '<span></span><span></span><span></span>';

        indicator.appendChild(avatar);
        indicator.appendChild(typing);
        this.messagesContainer.appendChild(indicator);

        this.messagesContainer.scrollTop = this.messagesContainer.scrollHeight;
    }

    hideTypingIndicator() {
        const indicator = document.getElementById('typingIndicator');
        if (indicator) {
            indicator.remove();
        }
    }

    async speak(text) {
        if (this.isMuted) return;

        // Stop any ongoing speech first
        this.stopSpeaking();

        try {
            // Try ElevenLabs TTS (via same endpoint)
            const response = await fetch(`${this.apiUrl}/tts`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ text: text })
            });
            
            if (!response.ok) throw new Error('TTS failed');

            const data = await response.json();

            if (data.audio_base64) {
                // Murf.ai audio received
                const audioBlob = this.base64ToBlob(data.audio_base64, 'audio/mpeg');
                const audioUrl = URL.createObjectURL(audioBlob);
                const audio = new Audio(audioUrl);
                
                this.currentAudio = audio;
                this.isSpeaking = true;
                
                audio.onended = () => {
                    URL.revokeObjectURL(audioUrl);
                    this.isSpeaking = false;
                    this.currentAudio = null;
                    
                    // Restart recognition if listening mode is active (with small delay)
                    if (this.isListening) {
                        setTimeout(() => {
                            try {
                                if (this.isListening && !this.isSpeaking) {
                                    this.recognition.start();
                                }
                            } catch (e) {
                                console.log('Already started');
                            }
                        }, 100);
                    }
                };
                
                audio.onerror = () => {
                    this.isSpeaking = false;
                    this.currentAudio = null;
                    
                    // Restart recognition
                    if (this.isListening) {
                        setTimeout(() => {
                            try {
                                if (this.isListening && !this.isSpeaking) {
                                    this.recognition.start();
                                }
                            } catch (e) { console.log('Already started'); }
                        }, 100);
                    }
                };
                
                // Keep recognition stopped while speaking
                if (this.recognition) {
                    this.recognition.abort();
                }

                // Keep recognition stopped while speaking
                if (this.recognition) {
                    this.recognition.abort();
                }

                // Visualizer OFF (Mic Closed)
                this.updateVisualizerState(false);

                // Reveal message just before playing
                this.hideTypingIndicator();
                this.addMessage(text, 'agent');

                await audio.play();
                return;
            } else {
                // Keep recognition stopped while speaking
                if (this.recognition) {
                    this.recognition.abort();
                }
                
                // Fallback to browser TTS
                console.log('Using browser TTS:', data.message);
                this.speakBrowserTTS(text);
            }
        } catch (error) {
            console.error('TTS error:', error);
            // Fallback to browser TTS
            this.speakBrowserTTS(text);
        }
    }

    stopSpeaking() {
        // Stop current audio
        if (this.currentAudio) {
            this.currentAudio.pause();
            this.currentAudio.currentTime = 0;
            this.currentAudio = null;
        }
        
        // Stop browser TTS
        this.synthesis.cancel();
        
        this.isSpeaking = false;
    }

    base64ToBlob(base64, mimeType) {
        const byteCharacters = atob(base64);
        const byteNumbers = new Array(byteCharacters.length);
        for (let i = 0; i < byteCharacters.length; i++) {
            byteNumbers[i] = byteCharacters.charCodeAt(i);
        }
        const byteArray = new Uint8Array(byteNumbers);
        return new Blob([byteArray], { type: mimeType });
    }

    speakBrowserTTS(text) {
        // Original browser TTS implementation
        this.isSpeaking = true;
        
        // Reveal message just before playing fallback
        this.hideTypingIndicator();
        this.addMessage(text, 'agent');
        
        // Keep recognition stopped while speaking
        if (this.recognition) {
            this.recognition.abort();
        }
        
        // Visualizer OFF (Mic Closed)
        this.updateVisualizerState(false);

        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 1.0;
        utterance.pitch = 1.0;
        utterance.volume = 1.0;

        utterance.onend = () => {
            this.isSpeaking = false;
            // Restart recognition
            if (this.isListening) {
                setTimeout(() => {
                    try {
                        if (this.isListening && !this.isSpeaking) {
                            this.recognition.start();
                        }
                    } catch (e) { console.log('Already started'); }
                }, 100);
            }
        };
        
        utterance.onerror = () => {
            this.isSpeaking = false;
            // Restart recognition
            if (this.isListening) {
                setTimeout(() => {
                    try {
                        if (this.isListening && !this.isSpeaking) {
                            this.recognition.start();
                        }
                    } catch (e) { console.log('Already started'); }
                }, 100);
            }
        };

        // Try to use a more natural voice matching the language
        const voices = this.synthesis.getVoices();
        let preferredVoice;
        
        if (this.lang === 'hi-IN') {
             preferredVoice = voices.find(voice => 
                voice.lang.includes('hi') || voice.name.includes('Hindi')
             );
        } else {
             preferredVoice = voices.find(voice =>
                (voice.name.includes('Google') || voice.name.includes('Natural')) && 
                voice.lang.includes('en')
             );
        }

        if (preferredVoice) {
            utterance.voice = preferredVoice;
        }

        this.synthesis.speak(utterance);
    }

    playFiller() {
        if (this.isMuted) return;

        // Pick random filler
        const text = this.fillers[Math.floor(Math.random() * this.fillers.length)];
        console.log('Playing filler:', text);
        
        // Use visualizer for filler too
        this.updateVisualizerState(false); // keep closed or open? 
        // User said "Close mic when agent is talking". So closed.
        
        // We use speakBrowserTTS but without restarting recognition loop?
        // Actually simpler to just invoke synthesis directly to avoid complex state
        
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 1.1; // Slightly faster
        utterance.volume = 0.8;
        
        this.synthesis.speak(utterance);
    }

    stopSpeaking() {
        // Stop current audio (Murf/MP3)
        if (this.currentAudio) {
            this.currentAudio.pause();
            this.currentAudio = null;
        }

        // Cancel Browser TTS (Fillers/Fallback)
        if (this.synthesis) {
            this.synthesis.cancel();
        }

        this.isSpeaking = false;
        this.updateVisualizerState(false);
    }

    async resetConversation() {
        if (!confirm('Reset conversation?')) return;

        this.conversationHistory = [];
        this.currentIntent = null;
        this.currentIntentEl.textContent = 'None';

        // Clear messages except the first one
        this.messagesContainer.innerHTML = `
            <div class="message agent-message">
                <div class="message-avatar">🤖</div>
                <div class="message-content">
                    <p>Hello! I'm your IndiaMART assistant. How can I help you today?</p>
                    <span class="message-time">Just now</span>
                </div>
            </div>
        `;

        try {
            await fetch(`${this.apiUrl}/reset`, { method: 'POST' });
        } catch (error) {
            console.error('Error resetting:', error);
        }
    }

    toggleMute() {
        this.isMuted = !this.isMuted;
        this.muteButton.textContent = this.isMuted ? '🔇 Muted' : '🔊 Sound On';

        if (this.isMuted) {
            this.synthesis.cancel();
        }
    }

    updateVisualizerState(isActive) {
        if (this.voiceVisualizer) {
            this.voiceVisualizer.classList.toggle('active', isActive);
            // Optional: Change color or opacity to indicate "listening" vs "processing"
            this.voiceVisualizer.style.opacity = isActive ? '1' : '0.5';
        }
    }

    updateVoiceButton(isListening) {
        if (!this.controlButton) return;
        
        if (isListening) {
            this.controlButton.classList.add('active');
            this.controlButton.querySelector('.button-text').textContent = 'Stop';
            // Visualizer state is now controlled separately based on speaking/listening
        } else {
            this.controlButton.classList.remove('active');
            this.controlButton.querySelector('.button-text').textContent = 'Start';
            this.updateVisualizerState(false);
        }
    }

    updateVoiceStatus(status) {
        if (this.statusText) {
            this.statusText.textContent = status;
        }
    }

    showError(message) {
        console.error(message);
        // Could show a toast notification here
    }
}

// Initialize app when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.voiceAgent = new VoiceAgent();
});
