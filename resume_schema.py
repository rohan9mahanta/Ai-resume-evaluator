"""Read a text resume and save its information as JSON."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel


# These classes describe the information we want to get from a resume.
class Experience(BaseModel):
    job_title: str | None = None
    company: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    responsibilities: list[str] = []


class Education(BaseModel):
    school: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    graduation_year: str | None = None


class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    summary: str | None = None
    skills: list[str] = []
    experience: list[Experience] = []
    education: list[Education] = []
    projects: list[str] = []
    certifications: list[str] = []


def extract_resume(resume_text: str) -> Resume:
    """Send resume text to Groq and turn its answer into a Resume object."""
    if not resume_text.strip():
        raise ValueError("The resume file is empty.")

    # Read the API key from the .env file.
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY was not found in the .env file.")

    # Show the AI what fields the JSON answer should contain.
    schema = Resume.model_json_schema()
    instructions = f"""
Read the resume and fill in the fields in this schema:
{json.dumps(schema)}

Only include information written in the resume. Use null when information is missing.
"""

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": instructions},
            {"role": "user", "content": resume_text},
        ],
        response_format={"type": "json_object"},
    )

    # The AI answer is JSON text. Check it and turn it into a Resume object.
    answer = response.choices[0].message.content
    if not answer:
        raise ValueError("The AI returned an empty answer.")

    resume = Resume.model_validate_json(answer)
    return resume


def main() -> None:
    # Ask where the plain text resume is stored.
    resume_file = input("Enter the path to your resume .txt file: ").strip()
    resume_text = Path(resume_file).read_text(encoding="utf-8")

    # Extract the information and turn it into nicely formatted JSON.
    resume = extract_resume(resume_text)
    resume_json = json.dumps(resume.model_dump(), indent=2)

    # Save the JSON next to this Python file.
    output_file = Path(__file__).with_name("resume.json")
    output_file.write_text(resume_json, encoding="utf-8")
    print(f"Resume information saved to {output_file}")


if __name__ == "__main__":
    main()
