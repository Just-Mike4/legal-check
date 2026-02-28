import os
import time
from google import genai
from google.genai import types


class GeminiService:
    """Service for interacting with Google Gemini API"""
    
    def __init__(self, api_key=None):
        if api_key is None:
            api_key = os.getenv('GEMINI_API_KEY')
        
        if not api_key:
            raise ValueError("GEMINI_API_KEY is required")
        
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.5-flash"
    
    def upload_file(self, file_path):
        """Upload a file to Gemini"""
        import mimetypes
        try:
            if not os.path.exists(file_path):
                print(f"File not found: {file_path}")
                return None
            mime_type, _ = mimetypes.guess_type(file_path)
            if not mime_type:
                # Fallback for common types
                ext = os.path.splitext(file_path)[1].lower()
                if ext == ".pdf":
                    mime_type = "application/pdf"
                elif ext == ".docx":
                    mime_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                else:
                    mime_type = "application/octet-stream"
            file = self.client.files.upload(file=file_path, config={'mime_type': mime_type})
            return file
        except Exception as e:
            print(f"Gemini upload error: {str(e)}")
            return None

    def generate_content(self, contents, system_instruction=None, temperature=0.7, max_retries=3):
        """
        Generate content using Gemini API with retry logic
        
        Args:
            contents: The user prompt (string or list of [file, text])
            system_instruction: Optional system instruction
            temperature: Generation temperature (0.0-1.0)
            max_retries: Maximum number of retry attempts
        
        Returns:
            Generated text response
        """
        for attempt in range(max_retries):
            try:
                config = types.GenerateContentConfig(
                    temperature=temperature,
                    system_instruction=system_instruction
                )
                
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=config
                )
                
                if response and response.text:
                    return response.text
                else:
                    return None
            
            except Exception as e:
                print(f"Gemini API error (attempt {attempt + 1}/{max_retries}): {str(e)}")
                
                if attempt < max_retries - 1:
                    # Exponential backoff
                    wait_time = (2 ** attempt) * 1
                    time.sleep(wait_time)
                else:
                    raise
        
        return None
    
    def generate_structured_content(self, prompt_content, system_instruction=None, temperature=0.5):
        """
        Generate structured content (expects JSON response)
        
        Args:
            prompt_content: The user prompt (string or list)
            system_instruction: Optional system instruction
            temperature: Generation temperature
        
        Returns:
            Parsed JSON response or None
        """
        import json
        import re
        
        # Handle prompt_content which can be string or list
        if isinstance(prompt_content, str):
            contents = [prompt_content + "\n\nRespond with valid JSON only."]
        elif isinstance(prompt_content, list):
            contents = prompt_content.copy()
            contents.append("Respond with valid JSON only.")
        else:
            contents = [prompt_content]
        
        response_text = self.generate_content(
            contents,
            system_instruction=system_instruction,
            temperature=temperature
        )
        
        if not response_text:
            return None
        
        # Try to extract JSON from response
        try:
            # First, try direct parse
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to find JSON in code blocks (```json ... ```)
            json_match = re.search(r'```(?:json)?\s*\n(.*?)\n\s*```', response_text, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(1))
                except json.JSONDecodeError:
                    pass
            
            # Try to find a JSON array [...]
            json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(0))
                except json.JSONDecodeError:
                    pass
            
            # Try to find a JSON object {...}
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group(0))
                except json.JSONDecodeError:
                    pass
        
        print(f"Failed to parse JSON from response: {response_text[:200]}")
        return None
