# PDF/A‑3 Web API

This is a Flask‑based REST API for generating and extracting PDF/A‑3 documents with embedded XML metadata and optional file attachments. It was built as part of **Lab 2** for the course, using `factur‑x` and `pypdf` under the hood.

## What it does

- `POST /pdf-a3/generate` – Embeds an XML invoice (Factur‑X / ZUGFeRD) and any extra attachments into a base PDF, returning a PDF/A‑3 compliant document.
- `POST /pdf-a3/extract` – Extracts **all** embedded files (including the XML) from a PDF/A‑3 document.
- All binary data (PDFs, XML, attachments) are sent and received as Base64‑encoded strings inside JSON.
- Authentication is handled via **JWT Bearer tokens** obtained from a Frontegg vendor application.

## Tech Stack

- Python 3.12
- Flask (with Blueprints)
- Flasgger (Swagger UI at `/pdf-a3/apidocs/`)
- PyJWT for token validation
- `factur‑x` and `pypdf` for PDF/A‑3 manipulation
- Frontegg for JWT issuance

## Getting Started

### 1. Clone the repo
```bash
git clone https://github.com/hanaslh/pdf-a3-api.git
cd pdf-a3-api
```

### 2. Create a virtual environment and install dependencies
```bash
python3 -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```
### 3. Run the server
```bash
python3 app.py
```
### 3. API Documentation (Swagger)
Open your browser to: http://127.0.0.1:5000/pdf-a3/apidocs/
