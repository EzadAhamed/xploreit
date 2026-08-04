import os
import json
import urllib.request
import urllib.error

def _load_env_file():
    """Fallback reader for .env file if GROQ_API_KEY is not already in os.environ."""
    env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip("'").strip('"')
                    if key and key not in os.environ:
                        os.environ[key] = val

class GroqService:
    def __init__(self):
        _load_env_file()
        self.api_key = os.environ.get("GROQ_API_KEY", "").strip()
        self.model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
        self.api_url = "https://api.groq.com/openai/v1/chat/completions"

    def generate_recommendation(self, prompt_context, structured_data):
        """
        Sends structured recommendation data to Groq API for natural language formatting.
        If Groq API fails or key is missing, returns fallback formatted text.
        """
        if not self.api_key:
            return self._fallback_formatting(prompt_context, structured_data)

        system_instruction = (
            "You are an AI Batch Planning recommendation assistant. "
            "Your task is to take structured scheduling data calculated by a rule-based engine and format it "
            "into a clear, professional, natural-language recommendation for batch planning.\n"
            "CRITICAL CONSTRAINTS:\n"
            "1. You MUST NOT invent, guess, or modify any trainers, courses, slot times, dates, or availability.\n"
            "2. Use ONLY the exact structured data provided.\n"
            "3. Format the response clearly and concisely under the heading: **AI Recommendation:**\n"
            "4. Make sure all slots and details present in the structured data are displayed line-by-line."
        )

        user_content = f"Context: {prompt_context}\n\nStructured Data:\n{json.dumps(structured_data, indent=2)}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.2,
            "max_tokens": 800
        }

        data_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.api_url,
            data=data_bytes,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "User-Agent": "AI-Batch-Planner/1.0"
            },
            method="POST"
        )

        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    resp_body = response.read().decode("utf-8")
                    resp_json = json.loads(resp_body)
                    content = resp_json["choices"][0]["message"]["content"]
                    return content.strip()
        except Exception as e:
            print(f"[GroqService Warning] Groq API call failed ({e}). Falling back to rule-based formatting.")
            
        return self._fallback_formatting(prompt_context, structured_data)

    def _fallback_formatting(self, prompt_context, structured_data):
        """Generates fallback text directly from structured data."""
        lines = ["**AI Recommendation:**\n"]
        rec_type = structured_data.get("type")

        if rec_type == "course":
            course_name = structured_data.get("course_name", "Course")
            lines.append(f"Recommendations for course **{course_name}** across available slots:\n")
            slots = structured_data.get("slots", [])
            for s in slots:
                slot_name = s.get("slot_name")
                slot_time = s.get("slot_time")
                if not s.get("feasible"):
                    lines.append(f"* **{slot_name} ({slot_time})**: {s.get('reason', 'No feasible date/trainers available')}")
                else:
                    trainers_str = ", ".join(s.get("available_trainers", [])) or "No assigned trainer"
                    lines.append(
                        f"* **{slot_name} ({slot_time})**: Earliest available start date: **{s.get('earliest_start')}** "
                        f"to **{s.get('end_date')}**. Available trainers: {trainers_str}."
                    )
        elif rec_type == "trainer":
            trainer_name = structured_data.get("trainer_name", "Trainer")
            lines.append(f"Recommendations for trainer **{trainer_name}** across available slots:\n")
            slots = structured_data.get("slots", [])
            for s in slots:
                slot_name = s.get("slot_name")
                slot_time = s.get("slot_time")
                lines.append(f"* **{slot_name} ({slot_time})**:")
                courses = s.get("courses", [])
                if not courses:
                    lines.append("  - No available courses or schedule conflict in this slot.")
                else:
                    for c in courses:
                        if c.get("feasible"):
                            lines.append(
                                f"  - **{c.get('course_name')}**: Earliest available start date: **{c.get('earliest_start')}** "
                                f"to **{c.get('end_date')}**."
                            )
                        else:
                            lines.append(f"  - **{c.get('course_name')}**: {c.get('reason', 'Not available')}")
        else:
            lines.append(json.dumps(structured_data, indent=2))

        return "\n".join(lines)
