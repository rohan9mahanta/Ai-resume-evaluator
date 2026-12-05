# AI Resume Evaluator

An AI-powered, Python-based resume screening tool that extracts structured information from candidate resumes, understands job requirements, evaluates candidate-to-role fit, and ranks candidates in a JSON report.

The project demonstrates an end-to-end workflow that combines document processing, large language models (LLMs), structured data validation, error handling, and candidate ranking.

## How it works

The application follows this pipeline:

1. **Load the job description**  
   The job description is currently defined in `job_schema.py`. The application sends it to the Groq API, which extracts the role, required and preferred skills, experience expectations, education requirements, and responsibilities.

2. **Find candidate resumes**  
   The application scans `candidate.py/candidate_resumes.py/` for supported resume files (`.pdf` and `.docx`).

3. **Extract text from each resume**  
   - **PDF:** PyMuPDF extracts selectable text. If a page has no extractable text, the application attempts OCR using Tesseract.
   - **DOCX:** python-docx extracts paragraph and table text.

4. **Convert resume text into structured data**  
   The extracted text is sent to the Groq LLM. The model returns JSON containing details such as the candidate's contact information, skills, work experience, education, projects, and certifications. Pydantic validates the response against the `Resume` model.

5. **Evaluate the candidate against the job**  
   The application sends the structured resume and structured job requirements to the LLM. It requests a match percentage, a short explanation, matching qualifications, and gaps. Pydantic validates the result using the `ResumeMatch` model.

6. **Rank candidates and collect errors**  
   Successfully evaluated candidates are sorted by match percentage, from highest to lowest. If processing a resume fails, its filename and error are recorded, and the application continues with the remaining resumes.

7. **Save the report**  
   The application writes the job details, ranked candidates, evaluation summaries, and processing errors to `resume_comparison.json`.

## Workflow at a glance

```text
Job description
      |
      v
Groq LLM + JobDescription (Pydantic)
      |
      v
Structured job requirements
      |
      +----------------------------------+
                                         |
Candidate PDF / DOCX files               |
      |                                  |
      v                                  |
Text extraction (PyMuPDF / python-docx)  |
      |                                  |
OCR fallback for scanned PDF pages      |
      |                                  |
      v                                  |
Groq LLM + Resume (Pydantic)             |
      |                                  |
      v                                  |
Structured candidate profile             |
      |                                  |
      +----------------+-----------------+
                       |
                       v
        Groq LLM compares candidate
             against job criteria
                       |
                       v
           ResumeMatch (Pydantic)
                       |
                       v
             Rank successful matches
                       |
                       v
          resume_comparison.json
        (rankings, explanations, gaps,
                and errors)
```

## Key features

- Supports PDF and DOCX resumes.
- Uses OCR as a fallback for scanned PDF pages (requires Tesseract OCR and English language data).
- Uses Groq-hosted LLM inference to extract job and candidate information.
- Uses Pydantic models to validate structured AI responses.
- Compares candidate profiles with job requirements.
- Produces match percentages, matching qualifications, and identified gaps.
- Ranks successfully evaluated candidates.
- Records per-file errors so one failed resume does not stop the entire batch.
- Exports results as a JSON report.

## Technology stack

| Technology | Purpose |
|---|---|
| Python | Application logic and workflow orchestration |
| Groq API | LLM-based job extraction, resume parsing, and comparison |
| Pydantic | Data models and response validation |
| PyMuPDF | PDF text extraction and OCR integration |
| python-docx | DOCX text extraction |
| python-dotenv | Loading the Groq API key from environment configuration |
| Tesseract OCR | Text recognition fallback for scanned PDF pages |

## Getting started

### Requirements

- Python 3.10 or newer
- A Groq API key
- Tesseract OCR with English language data if you need to process scanned PDFs

### Install dependencies

Clone the repository and install the project dependencies:

```bash
git clone https://github.com/rohan9mahanta/Ai-resume-evaluator.git
cd Ai-resume-evaluator
pip install groq pydantic python-dotenv pymupdf python-docx
```

### Configure the API key

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Do not commit your `.env` file or expose your API key.

### Add resumes

Place candidate `.pdf` and/or `.docx` files in:

```text
candidate.py/candidate_resumes.py/
```

The job description used for evaluation is currently stored in `job_schema.py`.

### Run the application

```bash
python main.py
```

After processing, the report is saved as `resume_comparison.json` in the project root.

## Example report structure

The output is a JSON object with this overall structure:

```json
{
  "job_role": "Example role",
  "job_requirements": {},
  "ranked_candidates": [
    {
      "file": "candidate_one.pdf",
      "candidate": "Candidate One",
      "match_percentage": 85,
      "summary": "Example evaluation summary",
      "matching_qualifications": [],
      "gaps": []
    }
  ],
  "errors": []
}
```

This is an illustrative example of the report format, not an actual evaluation result.

## Important notes and limitations

- The match percentage is generated by the LLM based on the instructions and information provided; it is not a calibrated statistical probability or a guarantee of job performance.
- LLM extraction and evaluation can make mistakes or omit information. Review the original resume and evidence before drawing conclusions.
- This project is a demonstration and decision-support tool, not an automated hiring decision system. Do not use its score as the sole basis for hiring or rejecting a person.
- OCR quality depends on scan quality and the local Tesseract installation.
- The current job description is hardcoded in `job_schema.py`; user-supplied job descriptions and a graphical interface are not currently part of this workflow.

## Project purpose

This project explores how document parsing, LLM-based information extraction, schema validation, and evidence-oriented comparison can be combined into a practical AI application. It is intended as a learning and portfolio project demonstrating an end-to-end AI-powered document processing workflow.
