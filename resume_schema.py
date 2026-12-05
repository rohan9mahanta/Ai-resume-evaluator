"""Read a text resume and save its information as JSON."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from docx import Document
from pydantic import BaseModel, Field

from job_schema import JobDescription, extract_job_description, job_description


# These classes describe the information we want to get from a resume.
class Experience(BaseModel):
    job_title: str | None = None
    company: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    responsibilities: list[str] = Field(default_factory=list)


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
    skills: list[str] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    education: list[Education] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class ResumeMatch(BaseModel):
    match_percentage: int = Field(ge=0, le=100)
    summary: str
    matching_qualifications: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)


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
Read the resume and fill in the fields in this schema. Return one valid JSON object
that follows the schema exactly:
{json.dumps(schema)}

Only include information written in the resume. Use null when information is missing.
Do not include Markdown fences or explanatory text outside the JSON object.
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


def compare_resume_to_job(resume: Resume, requirements: JobDescription) -> ResumeMatch:
    """Ask Groq to score a resume against the extracted job requirements."""
    load_dotenv()
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY was not found in the .env file.")

    schema = ResumeMatch.model_json_schema()
    instructions = f"""
Compare the candidate resume to the job requirements and return one valid JSON object
matching this schema:
{json.dumps(schema)}

Set match_percentage to an integer from 0 to 100. Base it on the evidence in the resume:
required skills, relevant years of experience, education requirements, and responsibility fit.
Give more weight to required qualifications than preferred ones. Do not award points for
unstated qualifications. Explain the score briefly and list specific evidence and gaps.
"""
    response = Groq(api_key=api_key).chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": instructions},
            {
                "role": "user",
                "content": (
                    "Job requirements JSON:\n"
                    + requirements.model_dump_json(indent=2)
                    + "\nCandidate resume JSON:\n"
                    + resume.model_dump_json(indent=2)
                ),
            },
        ],
        response_format={"type": "json_object"},
    )
    answer = response.choices[0].message.content
    if not answer:
        raise ValueError("The AI returned an empty resume comparison.")
    return ResumeMatch.model_validate_json(answer)


def read_resume_file(resume_file: str | Path) -> str:
    """Read text from a PDF or Word DOCX resume."""
    path = Path(resume_file)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        # OCR only pages that have no text layer, including pages in mixed PDFs.
        import pymupdf

        document = pymupdf.open(path)
        page_text = []
        for page in document:
            extracted = page.get_text("text").strip()
            if not extracted:
                try:
                    ocr_page = page.get_textpage_ocr(
                        language="eng", dpi=250, full=True
                    )
                except RuntimeError as error:
                    raise RuntimeError(
                        "This PDF needs OCR. Install Tesseract OCR with English "
                        "language data, then run the script again."
                    ) from error
                extracted = page.get_text("text", textpage=ocr_page).strip()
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
    # Compare every supported resume in the populated candidate resume folder.
    samples_dir = Path(__file__).parent / "candidate.py" / "candidate_resumes.py"
    resume_files = sorted(
        path for path in samples_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in {".pdf", ".docx"}
    ) if samples_dir.exists() else []
    if not resume_files:
        raise FileNotFoundError(
            f"No .pdf or .docx resumes found in {samples_dir}. "
            "Add one or more candidate resume files (.pdf or .docx) to that "
            "folder and run this script again."
        )

    print(f"Found {len(resume_files)} resumes. Extracting job requirements...")
    requirements = extract_job_description(job_description)
    results = []
    errors = []

    for resume_file in resume_files:
        relative_path = str(resume_file.relative_to(samples_dir))
        print(f"Comparing {relative_path}...")
        try:
            resume = extract_resume(read_resume_file(resume_file))
            match = compare_resume_to_job(resume, requirements)
            results.append(
                {
                    "file": relative_path,
                    "candidate": resume.name or resume_file.stem,
                    **match.model_dump(),
                }
            )
        except Exception as error:
            errors.append({"file": relative_path, "error": str(error)})
            print(f"Could not score {relative_path}: {error}")

    results.sort(key=lambda item: item["match_percentage"], reverse=True)
    report = {
        "job_role": requirements.role,
        "job_requirements": requirements.model_dump(),
        "ranked_candidates": results,
        "errors": errors,
    }
    output_file = Path(__file__).with_name("resume_comparison.json")
    output_file.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"\nComparison report saved to {output_file}")
    if results:
        print("\nCandidate ranking:")
        for rank, result in enumerate(results, start=1):
            print(
                f"{rank}. {result['candidate']} - "
                f"{result['match_percentage']}% match"
            )
        print(
            f"\nBest fit: {results[0]['candidate']} "
            f"({results[0]['match_percentage']}%)"
        )
        print(
            f"Worst fit: {results[-1]['candidate']} "
            f"({results[-1]['match_percentage']}%)"
        )
    else:
        print("No resumes could be scored; see the report errors.")


if __name__ == "__main__":
    main()
