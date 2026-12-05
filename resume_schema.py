"""Read a text resume and save its information as JSON."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from docx import Document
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


def read_resume_file(resume_file: str | Path) -> str:
    """Read text from a PDF or Word DOCX resume."""
    path = Path(resume_file)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        # OCR only pages that have no text layer, including pages in mixed PDFs.
        import pymupdf

        document = pymupdf.open(path)
        ocr_engine = None
        page_text = []
        for page in document:
            extracted = page.get_text("text").strip()
            if not extracted:
                try:
                    from rapidocr import RapidOCR
                except ImportError as error:
                    raise RuntimeError(
                        "This PDF needs OCR, but OCR dependencies are missing. "
                        "Run `uv sync` from the project folder."
                    ) from error

                if ocr_engine is None:
                    ocr_engine = RapidOCR()
                image = page.get_pixmap(dpi=250, alpha=False).tobytes("png")
                result = ocr_engine(image)
                extracted = "\n".join(result.txts) if result.txts else ""
            page_text.append(extracted)
        document.close()
        text = "\n".join(page_text)
    elif suffix == ".docx":
        document = Document(path)
        parts = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            parts.extend(cell.text for row in table.rows for cell in row.cells)
        text = "\n".join(parts)
    else:
        raise ValueError("Unsupported file format. Please provide a .pdf or .docx resume.")

    if not text.strip():
        raise ValueError(
            "No readable text was found. The document may be empty or its text "
            "may not be legible to the OCR engine."
        )
    return text


def main() -> None:
    # Resume samples are kept in the project's resume.py directory.
    samples_dir = Path(__file__).parent / "resume.py"
    resume_files = sorted(
        path for path in samples_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in {".pdf", ".docx"}
    ) if samples_dir.exists() else []

    if resume_files:
        print("Available resumes:")
        for index, path in enumerate(resume_files, start=1):
            print(f"{index}. {path.relative_to(samples_dir)}")
        selection = input("Choose a resume by number: ").strip()
        try:
            resume_file = resume_files[int(selection) - 1]
        except (ValueError, IndexError):
            raise ValueError("Choose a valid resume number from the list.") from None
    else:
        raise FileNotFoundError(
            f"No .pdf or .docx resumes found in {samples_dir}. "
            "Add sample resumes to that folder and run this script again."
        )

    resume_text = read_resume_file(resume_file)

    # Extract the information and turn it into nicely formatted JSON.
    resume = extract_resume(resume_text)
    resume_json = json.dumps(resume.model_dump(), indent=2)

    # Save the JSON next to this Python file.
    output_file = Path(__file__).with_name("resume.json")
    output_file.write_text(resume_json, encoding="utf-8")
    print(f"Resume information saved to {output_file}")


if __name__ == "__main__":
    main()
