import unittest
from unittest.mock import MagicMock, patch
import datetime
import jarvis

class TestOpenRouterClient(unittest.TestCase):
    @patch('requests.post')
    def test_chat_completion_success(self, mock_post):
        # Mock successful API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": "Hello, Sir. I am at your service."
                    }
                }
            ]
        }
        mock_post.return_value = mock_response

        client = jarvis.OpenRouterClient(api_key="test_key")
        result = client.chat_completion([{"role": "user", "content": "hello"}])
        self.assertEqual(result, "Hello, Sir. I am at your service.")

    @patch('requests.post')
    def test_chat_completion_402_handling(self, mock_post):
        # Mock insufficient credit/payment response
        mock_response = MagicMock()
        mock_response.status_code = 402
        mock_post.return_value = mock_response

        client = jarvis.OpenRouterClient(api_key="test_key")
        result = client.chat_completion([{"role": "user", "content": "hello"}])
        self.assertIn("credit constraint", result)

    @patch('requests.post')
    def test_chat_completion_other_error(self, mock_post):
        # Mock server error response
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_post.return_value = mock_response

        client = jarvis.OpenRouterClient(api_key="test_key")
        result = client.chat_completion([{"role": "user", "content": "hello"}])
        self.assertIn("central connection issue", result)


class TestVoiceAssistant(unittest.TestCase):
    def setUp(self):
        self.mock_client = MagicMock(spec=jarvis.OpenRouterClient)
        # Force headless mode to prevent scanning hardware during unit tests
        self.assistant = jarvis.VoiceAssistant(api_client=self.mock_client, headless=True)

    def test_reset_history(self):
        self.assistant.chat_history = [{"role": "user", "content": "hello"}]
        self.assistant.reset_history()
        self.assertEqual(len(self.assistant.chat_history), 1)
        self.assertEqual(self.assistant.chat_history[0]["role"], "system")
        self.assertEqual(self.assistant.chat_history[0]["content"], self.assistant.system_prompt)

    @patch('sys.stdout')
    def test_speak(self, mock_stdout):
        # Test speaking simply prints the statement with prefix
        with patch('builtins.print') as mock_print:
            self.assistant.speak("Test text")
            mock_print.assert_any_call("\n🤖 JARVIS: Test text")

    def test_execute_exit_command(self):
        with patch.object(self.assistant, 'speak') as mock_speak:
            result = self.assistant.execute_command("exit")
            self.assertFalse(result)
            mock_speak.assert_called_with("Shutting down core systems. Have a pleasant day, Sir.")

    def test_execute_reset_command(self):
        self.assistant.chat_history = [{"role": "user", "content": "something"}]
        with patch.object(self.assistant, 'speak') as mock_speak:
            result = self.assistant.execute_command("clear memory")
            self.assertTrue(result)
            self.assertEqual(len(self.assistant.chat_history), 1)
            mock_speak.assert_called_with("Memory buffers successfully cleared, Sir. Let us start fresh.")

    def test_execute_time_command(self):
        with patch.object(self.assistant, 'speak') as mock_speak:
            result = self.assistant.execute_command("what time is it")
            self.assertTrue(result)
            # Check if self.assistant.speak was called with some string containing current hour/minute/time
            args, _ = mock_speak.call_args
            self.assertIn("The current time is", args[0])

    def test_execute_disk_space_command(self):
        with patch.object(self.assistant, 'speak') as mock_speak:
            result = self.assistant.execute_command("tell me the disk space")
            self.assertTrue(result)
            args, _ = mock_speak.call_args
            self.assertIn("gigabytes of free storage space available", args[0])

    @patch('subprocess.Popen')
    def test_execute_open_website_command(self, mock_popen):
        with patch.object(self.assistant, 'speak') as mock_speak:
            result = self.assistant.execute_command("open youtube")
            self.assertTrue(result)
            mock_speak.assert_called_with("Opening Youtube for you now, Sir.")
            mock_popen.assert_called()

    def test_execute_fallback_llm_query(self):
        self.mock_client.chat_completion.return_value = "This is a response from AI"
        with patch.object(self.assistant, 'speak') as mock_speak:
            result = self.assistant.execute_command("How is the weather today?")
            self.assertTrue(result)
            self.mock_client.chat_completion.assert_called_once()
            mock_speak.assert_called_with("This is a response from AI")
            # Verify chat history contains user request and assistant response
            self.assertEqual(self.assistant.chat_history[-2]["content"], "How is the weather today?")
            self.assertEqual(self.assistant.chat_history[-1]["content"], "This is a response from AI")


if __name__ == '__main__':
    unittest.main()
