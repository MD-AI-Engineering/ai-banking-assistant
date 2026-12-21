# Security Policy

## Project Overview

FinAssist AI is an AI-powered banking assistant developed under
MD-AI-Engineering.

The project aims to demonstrate secure AI engineering, responsible AI,
cloud integration, Retrieval-Augmented Generation (RAG), and
DevSecOps practices.

## Supported Versions

| Version | Supported |
|---------|-----------|
| Main development branch | Yes |
| Older development snapshots | No |

The application is currently under active development and is not
intended for production banking operations.

## Reporting a Vulnerability

Please report suspected security vulnerabilities privately through
GitHub Private Vulnerability Reporting, where enabled.

Do not disclose vulnerabilities, credentials, exploitation details,
or sensitive information through public GitHub issues.

A vulnerability report should include:

- A description of the vulnerability.
- The affected component.
- Steps to reproduce the issue.
- Potential security impact.
- Suggested remediation, where applicable.

## Security Practices

The project adopts the following security practices:

- Secure management of environment variables and credentials.
- Least-privilege access control.
- Automated application testing.
- Static application security analysis.
- Dependency vulnerability scanning.
- Secret detection and prevention.
- Pull request-based development.
- Protected development workflows.

## Data Privacy

FinAssist AI must not be used to process real customer banking
information during development.

Development and testing must use synthetic, anonymised,
or publicly available datasets.

Sensitive information must never be committed to source control,
including:

- API keys and access tokens.
- Azure credentials.
- Database connection strings.
- Customer banking information.
- Personal identification information.
- Confidential financial documents.

## Responsible AI

AI-generated responses must not be treated as professional
financial advice.

The project aims to implement:

- Grounded responses using verified information sources.
- Source attribution.
- Prompt injection mitigation.
- Responsible handling of sensitive information.
- AI output evaluation.
- Human oversight where appropriate.

## Security Automation

The repository uses or plans to implement:

- Ruff
- Pytest
- Bandit
- pip-audit
- GitHub Actions
- CodeQL
- Dependabot
- GitHub Secret Scanning
- GitHub Push Protection

Security controls will be reviewed as the application evolves.

## Maintainer

MD-AI-Engineering