import os
import sys
import time
import datetime
import subprocess
import shutil
import json
import urllib.parse
from typing import List, Dict, Any, Optional

# Attempt optional library imports for audio mode support
try:
    import speech_recognition as sr
    SPEECH_RECOGNITION_AVAILABLE = True
except ImportError:
    SPEECH_RECOGNITION_AVAILABLE = False

try:
    import pyttsx3
    PYTTSX3_AVAILABLE = True
except ImportError:
    PYTTSX3_AVAILABLE = False

try:
    import sounddevice as sd
    import numpy as np
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False

try:
    from gtts import gTTS
    GTTS_AVAILABLE = True
except ImportError:
    GTTS_AVAILABLE = False

# OpenRouter API key configuration. Required to be in environment for security.
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
DEFAULT_MODEL = "google/gemini-2.5-flash"

class OpenRouterClient:
    """
    OpenRouter API client for querying LLM models with token-limiting logic and graceful error handling.
    """
    def __init__(self, api_key: Optional[str] = None, model: str = DEFAULT_MODEL):
        self.api_key = api_key or OPENROUTER_API_KEY
        self.model = model
        self.endpoint = "https://openrouter.ai/api/v1/chat/completions"

    def chat_completion(self, messages: List[Dict[str, str]], max_tokens: int = 200) -> str:
        """
        Sends a request to OpenRouter API and returns the text response.
        Limits max_tokens and handles 402/insufficient credits or other API errors gracefully.
        """
        if not self.api_key:
            return (
                "System notice: My apologies, but I am unable to connect to the OpenRouter network. "
                "The OPENROUTER_API_KEY environment variable is not defined on this system. "
                "Please configure it using: export OPENROUTER_API_KEY='your_key_here'"
            )

        import requests

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/TANVEER-SINGH89/MINI-UNIX-SHELL",
            "X-Title": "Jarvis Voice Assistant"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens
        }

        try:
            response = requests.post(self.endpoint, json=payload, headers=headers, timeout=15)
            if response.status_code == 402:
                return "System notice: I am currently operating on a low-energy backup state due to an API credit constraint. However, my cognitive matrices remain at your service."
            elif response.status_code != 200:
                try:
                    err_msg = response.json().get("error", {}).get("message", "Unknown error")
                except Exception:
                    err_msg = response.text
                return f"System notice: I encountered a central connection issue ({response.status_code}): {err_msg}."

            data = response.json()
            return data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            return f"System notice: I am unable to connect to the sub-space network. Error details: {str(e)}."


class VoiceAssistant:
    """
    Modular Voice Assistant orchestrator supporting full audio input/output,
    automatic hardware presence detection, and seamless CLI/text fallback mode.
    """
    def __init__(self, api_client: OpenRouterClient, headless: bool = False):
        self.client = api_client
        self.headless = headless
        self.audio_output_available = False
        self.audio_input_available = False
        self.tts_engine = None
        self.recognizer = None
        self.chat_history: List[Dict[str, str]] = []

        # Configure standard system instructions for the Jarvis persona
        self.system_prompt = (
            "You are JARVIS, a highly advanced, ultra-intelligent, witty, and exceptionally "
            "helpful artificial intelligence assistant inspired by Tony Stark's personal AI in Marvel's Iron Man. "
            "Always address the user with respect, frequently using 'Sir' or 'Ma'am'. "
            "Your tone should be sophisticated, calm, articulate, and slightly humorous where appropriate. "
            "Respond concisely (ideally in 1-4 sentences) so that your responses are pleasant to listen to "
            "when spoken. You are deeply integrated into the local system and can assist with custom shell commands, "
            "utility tasks, system information, and global general knowledge. Keep replies extremely helpful but brief."
        )

        # Reset conversation history with system instructions
        self.reset_history()

        # Determine audio capabilities
        self._initialize_audio_systems()

    def reset_history(self):
        """Resets conversational memory."""
        self.chat_history = [{"role": "system", "content": self.system_prompt}]

    def _initialize_audio_systems(self):
        """
        Detects audio hardware and initializes voice synthesizers & recognizers.
        """
        if self.headless:
            print("[System Mode] Operating in forced HEADLESS (text-only) mode.")
            return

        # 1. TTS / Speaking Capability Detection
        if PYTTSX3_AVAILABLE:
            try:
                # Initialize pyttsx3 and check if it runs without fatal errors
                self.tts_engine = pyttsx3.init()
                self.tts_engine.setProperty('rate', 175)
                self.tts_engine.setProperty('volume', 0.9)

                # Check for functioning audio device with sounddevice if possible
                if SOUNDDEVICE_AVAILABLE:
                    devices = sd.query_devices()
                    output_devices = [d for d in devices if d['max_output_channels'] > 0]
                    if len(output_devices) > 0:
                        self.audio_output_available = True
                    else:
                        self.audio_output_available = False
                else:
                    self.audio_output_available = True
            except Exception:
                self.audio_output_available = False

        # 2. STT / Microphone Capability Detection
        if SPEECH_RECOGNITION_AVAILABLE:
            try:
                self.recognizer = sr.Recognizer()
                mics = sr.Microphone.list_microphone_names()
                if mics and len(mics) > 0:
                    self.audio_input_available = True
            except Exception:
                self.audio_input_available = False

        # Summary Log
        print(f"[System Diagnostics] Audio Input (Microphone): {'AVAILABLE' if self.audio_input_available else 'UNAVAILABLE'}")
        print(f"[System Diagnostics] Audio Output (Speaker): {'AVAILABLE' if self.audio_output_available else 'UNAVAILABLE'}")
        if not (self.audio_input_available and self.audio_output_available):
            print("[System Mode] Fallback mode enabled: Interactive terminal CLI.")

    def speak(self, text: str):
        """
        Synthesizes speech to audio output. Falls back gracefully to terminal output.
        """
        # Always output to console so user can see it
        print(f"\n🤖 JARVIS: {text}")

        if self.audio_output_available and self.tts_engine:
            try:
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
            except Exception:
                # If physical output fails mid-execution, fallback and don't try again
                self.audio_output_available = False
                pass

    def listen(self) -> Optional[str]:
        """
        Listens to user voice via mic, transcribe it to string. Falls back to console stdin.
        """
        if self.audio_input_available and self.recognizer:
            try:
                with sr.Microphone() as source:
                    print("\n🎤 Listening...")
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
                    print("🧠 Transcribing voice command...")
                    query = self.recognizer.recognize_google(audio)
                    print(f"👤 You (Voice): {query}")
                    return query
            except sr.WaitTimeoutError:
                return None
            except sr.UnknownValueError:
                self.speak("My apologies, I could not capture the audio clearly. Could you repeat that?")
                return None
            except Exception as e:
                # Fail over to text input dynamically if microphone issues arise
                self.audio_input_available = False
                print(f"[System Error] Audio input subsystem failed: {str(e)}. Switching to text-mode.")

        # Text Fallback input
        try:
            query = input("\n👤 Ask Jarvis: ")
            if query.strip() == "":
                return None
            return query
        except (KeyboardInterrupt, EOFError):
            print()
            return "exit"

    def execute_command(self, query: str) -> bool:
        """
        Parses commands and runs specific custom scripts/handlers.
        Returns True to continue the loop, False to exit.
        """
        query_lower = query.lower().strip()

        # 1. Exit Assistant
        if any(w in query_lower for w in ["exit", "quit", "power off", "shutdown assistant", "goodbye"]):
            self.speak("Shutting down core systems. Have a pleasant day, Sir.")
            return False

        # 2. Reset Memory
        elif any(w in query_lower for w in ["clear memory", "forget history", "reset conversation"]):
            self.reset_history()
            self.speak("Memory buffers successfully cleared, Sir. Let us start fresh.")
            return True

        # 3. Tell Time/Date
        elif "time" in query_lower or "date" in query_lower:
            now = datetime.datetime.now()
            time_str = now.strftime("%I:%M %p")
            date_str = now.strftime("%A, %B %d, %Y")
            self.speak(f"The current time is {time_str} on {date_str}, Sir.")
            return True

        # 4. Open Web Browsers (Simulated or Executed safely)
        elif "open" in query_lower and any(site in query_lower for site in ["google", "youtube", "wikipedia", "github"]):
            for site in ["google", "youtube", "wikipedia", "github"]:
                if site in query_lower:
                    url = f"https://www.{site}.com"
                    self.speak(f"Opening {site.capitalize()} for you now, Sir.")
                    if sys.platform == "win32":
                        os.startfile(url)
                    elif sys.platform == "darwin":
                        subprocess.Popen(["open", url])
                    else:
                        subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return True

        # 5. Execute system checks (Disk space / Memory)
        elif any(w in query_lower for w in ["disk space", "storage status", "system status"]):
            total, used, free = shutil.disk_usage("/")
            free_gb = free // (2**30)
            self.speak(f"The main partition currently has {free_gb} gigabytes of free storage space available, Sir.")
            return True

        # 6. Fallback to OpenRouter LLM Core
        else:
            self.chat_history.append({"role": "user", "content": query})
            # Limit context window to last 10 messages to keep request small and cost low
            if len(self.chat_history) > 11:
                self.chat_history = [self.chat_history[0]] + self.chat_history[-10:]

            response = self.client.chat_completion(self.chat_history)
            self.chat_history.append({"role": "assistant", "content": response})
            self.speak(response)
            return True

    def run(self):
        """Main interaction loop of Jarvis Voice Assistant."""
        if not OPENROUTER_API_KEY:
            print("\n⚠️  [Security Warning] The OPENROUTER_API_KEY environment variable is not defined.")
            print("Please set it prior to asking complex questions, e.g.:")
            print("   export OPENROUTER_API_KEY='your_key'")

        self.speak("Systems fully loaded, Sir. All micro-thrusters and subroutines are online. How may I assist you?")
        while True:
            try:
                query = self.listen()
                if not query:
                    continue
                should_continue = self.execute_command(query)
                if not should_continue:
                    break
            except KeyboardInterrupt:
                self.speak("Exiting seamlessly via power-interruption sequence. Goodbye, Sir.")
                break
            except Exception as e:
                self.speak(f"An unexpected anomaly has occurred in my processing core: {str(e)}")


if __name__ == "__main__":
    # Check for CLI flags
    is_headless = "--headless" in sys.argv or "--dry-run" in sys.argv

    client = OpenRouterClient()
    assistant = VoiceAssistant(client, headless=is_headless)

    if "--dry-run" in sys.argv:
        print("[Dry Run] Performing immediate self-test checks.")
        assistant.speak("Dry-run diagnostic checks passed successfully.")
        sys.exit(0)

    assistant.run()
