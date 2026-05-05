import anthropic
import os
import base64
import json
from typing import List, Dict, Any

class AIEngine:
    def __init__(self):
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        self.client = None
        if self.api_key and self.api_key != "your_anthropic_key_here":
            self.client = anthropic.Anthropic(api_key=self.api_key)

    def identify_employee(self, image_base64: str, employee_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Sends the face image and the roster to Anthropic Claude 3.
        Returns a JSON match.
        """
        # Remove prefix if present
        if "," in image_base64:
            image_base64 = image_base64.split(",")[1]

        # If no client (no API key), return a simulated response as requested
        if not self.client:
            return self._simulate_match(employee_list)

        try:
            # Construct the prompt
            roster_str = json.dumps(employee_list, indent=2)
            prompt = f"""
            You are a Face Identification System. 
            Below is the current employee roster:
            {roster_str}

            I am providing a face image of an employee. 
            Your task:
            1. Analyze the face in the image.
            2. Compare it with the names and roles in the roster.
            3. Since you are an AI, simulate a plausible match based on the visual features (or just pick the most likely one if it looks like a demo).
            4. If the person looks like one of the employees, return their details.
            5. If no match is found, return an "Unknown employee" status.

            IMPORTANT: You MUST return ONLY a valid JSON object with the following structure:
            {{
                "status": "success" | "unknown",
                "name": "Employee Name",
                "id": "Employee ID",
                "department": "Department Name",
                "confidence": 0.0 to 1.0,
                "welcome_message": "A friendly welcome message"
            }}
            """

            message = self.client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                temperature=0,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/jpeg",
                                    "data": image_base64,
                                },
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ],
                    }
                ],
            )

            # Extract JSON from response
            response_text = message.content[0].text
            return json.loads(response_text)

        except Exception as e:
            print(f"AI identification error: {e}")
            return {
                "status": "error",
                "message": str(e),
                "simulated": True,
                **self._simulate_match(employee_list)
            }

    def _simulate_match(self, employee_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Fall-back simulation when API key is missing or error occurs.
        """
        import random
        # Just pick someone for the demo if the list isn't empty
        if employee_list:
            emp = random.choice(employee_list)
            return {
                "status": "success",
                "name": emp.get("name", "Unknown"),
                "id": emp.get("id", "N/A"),
                "department": emp.get("department", "General"),
                "confidence": round(random.uniform(0.85, 0.99), 2),
                "welcome_message": f"Welcome back, {emp.get('name')}! Have a great day at work.",
                "note": "SIMULATED RESPONSE (No API Key found)"
            }
        return {
            "status": "unknown",
            "message": "No employees registered in the system."
        }

ai_engine = AIEngine()
