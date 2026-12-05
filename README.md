# AI Resume Evaluator

This project reads candidate resumes, extracts their information, compares it with a job description, and ranks candidates based on the match results.

## Workflow

1. Reads the job description defined in `job_schema.py` and uses the Groq API to extract the role, skills, experience, education requirements, and responsibilities.
2. Finds PDF and DOCX resumes in `candidate.py/candidate_resumes.py/`.
3. Extracts text from PDF files using PyMuPDF. If a PDF page has no extractable text, it attempts OCR. DOCX text is extracted using python-docx.
4. Sends the extracted resume text to the Groq API to identify candidate details, skills, experience, education, projects, and certifications.
5. Uses Pydantic models to validate the structured job and resume data.
6. Compares each candidate's resume with the job requirements using the Groq LLM. The result includes a match percentage, matching qualifications, a summary, and gaps.
7. Sorts candidates by match percentage and saves the results and any file-processing errors to `resume_comparison.json`.

## Run

Install the dependencies:

```bash
pip install groq pydantic python-dotenv pymupdf python-docx
```

Add your Groq API key to a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key
```

Put PDF or DOCX resumes in `candidate.py/candidate_resumes.py/`, then run:

```bash
python main.py
```

OCR for scanned PDF pages requires Tesseract OCR with English language data.

The output file, `resume_comparison.json`, contains the job requirements, ranked candidate results, and errors encountered while processing resumes.

**Note:** The match percentage is an LLM-generated assessment, not a measured probability or a final hiring decision.