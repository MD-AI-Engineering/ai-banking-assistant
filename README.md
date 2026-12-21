# FinAssist AI

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![Azure](https://img.shields.io/badge/Microsoft-Azure-0078D4)
![DevSecOps](https://img.shields.io/badge/DevSecOps-Security-green)
![Status](https://img.shields.io/badge/Status-In%20Development-orange)

## Project Overview

FinAssist AI is an intelligent banking assistant being developed
under MD-AI-Engineering.

The project explores the application of generative AI,
Retrieval-Augmented Generation (RAG), intelligent document
processing and AI agents within the financial services domain.

Its objective is to demonstrate secure, scalable and responsible
AI engineering using Microsoft Azure and modern software
development practices.

## Planned Features

- AI-powered banking question answering
- Retrieval-Augmented Generation (RAG)
- Azure OpenAI integration
- Azure AI Search and vector retrieval
- Intelligent document processing
- Source attribution and citations
- Intelligent AI agents
- Responsible AI safeguards
- Prompt injection mitigation
- AI evaluation and monitoring

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Backend framework | FastAPI |
| Generative AI (planned) | Azure OpenAI |
| Vector search (planned) | Azure AI Search |
| Document processing (planned) | Azure Document Intelligence |
| Cloud storage (planned) | Azure Blob Storage |
| Automated testing | Pytest |
| Code quality | Ruff |
| Security analysis | Bandit and CodeQL |
| Dependency security | pip-audit and Dependabot |
| Continuous integration | GitHub Actions |

## Project Structure

```text
ai-banking-assistant/
├── .github/
│   ├── workflows/
│   └── dependabot.yml
├── backend/
│   ├── app/
│   ├── scripts/
│   └── tests/
├── docs/
├── .env.example
├── .gitignore
├── .gitattributes
├── requirements.txt
├── requirements-dev.txt
├── SECURITY.md
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12
- Git
- Visual Studio Code or another Python editor

### Clone the Repository

```bash
git clone https://github.com/MD-AI-Engineering/ai-banking-assistant.git
cd ai-banking-assistant
```

### Create a Virtual Environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

### Configure Environment Variables

```powershell
Copy-Item .env.example .env
```

Azure credentials are not required for the initial API scaffold.

### Run the Application

```bash
python -m uvicorn backend.app.main:app --reload
```

API documentation:

http://127.0.0.1:8000/docs

## Testing

```bash
python -m pytest backend/tests -v
```

### Code Coverage

```bash
python -m pytest backend/tests --cov=backend.app --cov-report=term-missing
```

## Security and Code Quality

```bash
python -m ruff check backend
python -m bandit -r backend/app
python -m pip_audit
```

The repository is configured locally with GitHub Actions,
CodeQL and Dependabot. Remote workflow validation is pending
the initial repository push.

For vulnerability reporting, refer to [SECURITY.md](SECURITY.md).

## Development Roadmap

- [x] Initialise project architecture
- [x] Implement initial FastAPI endpoints
- [x] Implement automated API tests
- [x] Configure local security analysis
- [x] Configure CI workflows
- [ ] Validate remote CI workflows
- [ ] Configure branch protection
- [ ] Integrate Azure AI services
- [ ] Implement document ingestion
- [ ] Implement vector search and embeddings
- [ ] Implement RAG
- [ ] Implement AI agents
- [ ] Implement responsible AI safeguards
- [ ] Implement frontend application
- [ ] Deploy to Microsoft Azure

## Disclaimer

FinAssist AI is an educational and portfolio project.
It is not intended for production banking operations or
professional financial advice.

## Maintainer

MD-AI-Engineering

Building intelligent, secure and scalable AI solutions.