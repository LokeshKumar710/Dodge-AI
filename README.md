# Code Documentation Generator

A Python + FastAPI backend that fetches source code from **GitHub** or **Azure DevOps**, analyses it statically, generates structured documentation via **Azure OpenAI**, and returns a styled **.docx file** in a single synchronous HTTP request.

---

## Project Structure

```
code-doc-sync/
├── app/
│   ├── main.py                      # FastAPI app factory
│   ├── config.py                    # Settings (pydantic-settings + .env)
│   ├── routers/
│   │   └── generate.py              # POST /api/v1/generate-doc
│   └── services/
│       ├── repo_service.py          # GitHub & Azure DevOps file fetcher
│       ├── analyzer/
│       │   ├── __init__.py          # Dispatcher + aggregator
│       │   ├── python_analyzer.py   # AST-based Python analysis
│       │   └── route_extractor.py   # HTTP route extraction (all languages)
│       ├── ai_service.py            # 3 Azure OpenAI calls
│       └── doc_service.py           # .docx builder (BytesIO)
├── template.docx                    # (optional) branded Word template
├── .env.example                     # Copy to .env and fill in values
├── requirements.txt
├── run.py                           # python run.py → starts server
└── README.md
```

---

## Setup

### 1. Clone / create the project

```bash
cd code-doc-sync
```

### 2. Create a virtual environment

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
# Edit .env and fill in your Azure OpenAI credentials
```

| Variable | Description |
|---|---|
| `AZURE_OPENAI_ENDPOINT` | Your Azure OpenAI resource endpoint |
| `AZURE_OPENAI_API_KEY` | Your API key |
| `AZURE_OPENAI_API_VERSION` | API version (default `2024-02-01`) |
| `AZURE_OPENAI_DEPLOYMENT` | Deployment name (e.g. `gpt-4o`) |
| `MAX_FILE_SIZE_KB` | Skip files larger than this (default `500`) |
| `MAX_FILES` | Max files to analyse per request (default `150`) |
| `REQUEST_TIMEOUT` | HTTP timeout for VCS calls in seconds (default `60`) |

### 5. (Optional) Add a Word template

Place a styled `template.docx` in the project root. The service will use it as the base document, inheriting your fonts, colours, and styles. Without it, a clean blank document is used.

---

## Running

```bash
python run.py
# or
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Interactive docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## API

### `POST /api/v1/generate-doc`

**Request body (JSON):**

```json
{
  "url":      "https://github.com/owner/repo",
  "token":    "ghp_xxxxxxxxxxxxx",
  "provider": "github"
}
```

| Field | Required | Values |
|---|---|---|
| `url` | ✅ | Full GitHub or Azure DevOps repo URL |
| `token` | ✅ | GitHub PAT or Azure DevOps PAT |
| `provider` | ✅ | `github` \| `azure_devops` |

**Response:**  
Binary `.docx` file streamed as `application/vnd.openxmlformats-officedocument.wordprocessingml.document`

---

### GitHub URL formats supported

```
https://github.com/owner/repo
https://github.com/owner/repo/tree/branch-name
```

### Azure DevOps URL formats supported

```
https://dev.azure.com/{org}/{project}/_git/{repo}
https://dev.azure.com/{org}/{project}/_git/{repo}?version=GBmain
```

---

## How It Works

```
POST /api/v1/generate-doc
        │
        ▼
  RepoService                 ← fetches file tree + blob contents via REST API
        │
        ▼
  analyzer.analyze()          ← Python AST + regex route extraction
        │
        ▼
  AiService (3 AI calls)
    1. Executive Overview
    2. API Reference
    3. Developer Guide
        │
        ▼
  DocService.build()          ← assembles .docx in memory (BytesIO)
        │
        ▼
  StreamingResponse           ← client downloads documentation.docx
```

---

## Supported Languages

| Language | Static Analysis | Route Extraction |
|---|---|---|
| Python | ✅ Full AST (functions, classes, docstrings) | ✅ FastAPI / Flask / Django |
| JavaScript / TypeScript | Snippet context | ✅ Express / NestJS |
| Java | Snippet context | ✅ Spring Boot |
| C# | Snippet context | ✅ ASP.NET Core |
| Go, Ruby, PHP, Rust, Kotlin, Swift, Scala, R, Bash | Snippet context | — |

---

## Example cURL

```bash
curl -X POST http://localhost:8000/api/v1/generate-doc \
  -H "Content-Type: application/json" \
  -d '{
    "url":      "https://github.com/tiangolo/fastapi",
    "token":    "ghp_your_token_here",
    "provider": "github"
  }' \
  --output documentation.docx
```
