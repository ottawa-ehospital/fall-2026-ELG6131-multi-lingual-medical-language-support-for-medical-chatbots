# MedBridge-AI — Multilingual Medical Chatbot

**University of Ottawa eHospital AI Project | Group 11**  
**Team:** Sylvia Jamaho and Emmanuel Gyapong-Korsah

MedBridge-AI is an academic research prototype built with **Python**, **Streamlit**, **ChromaDB**, and the **OpenAI API**. It supports questions and conversation in **English, Arabic, French, and Spanish**, retrieves evidence from a small collection of public medical documents, and applies selected safety and evidence checks.

> **Research use only.** MedBridge-AI is not medically or clinically validated, is not a medical device, and must not be used for real patient records, diagnosis, treatment decisions, or emergencies.

## 1. Prerequisites

On a **Windows computer**, install:

1. **Python 3.13** (the version used for the project). During installation, enable the option to add Python to your PATH if available.
2. **Visual Studio Code** (recommended) or another code editor.
3. An **internet connection** for installing packages and communicating with the OpenAI API.
4. Your own **OpenAI API key** with access and available billing/credits. API usage, including embedding requests, may incur charges.

The `.venv` virtual environment is **not included** in this repository; it can be recreated on any compatible computer. Do not upload a virtual environment to GitHub.

## 2. Open the project folder

Download or clone the GitHub repository. Open the **`MedBridge-AI` folder containing `app.py` and `requirements.txt`** in VS Code:

1. In VS Code, select **File > Open Folder**.
2. Choose the `MedBridge-AI` folder.
3. Select **Terminal > New Terminal**.
4. Confirm you are in the right folder. The following command should list `app.py` and `requirements.txt`:

```powershell
Get-ChildItem app.py, requirements.txt
```

If you have opened the professor's repository root instead of the application folder, navigate into the `MedBridge-AI` subfolder before running the commands below.

## 3. Create a Python environment and install dependencies

In the **VS Code PowerShell terminal**, from the `MedBridge-AI` folder, run each command in order:

```powershell
# Confirm Python 3.13 is installed
py -3.13 --version

# Create an isolated Python environment
py -3.13 -m venv .venv

# Upgrade pip inside that environment
.\.venv\Scripts\python.exe -m pip install --upgrade pip

# Install the application's dependencies
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The project uses a pinned `requirements.txt` for Streamlit, OpenAI, ChromaDB, PyMuPDF and LangChain text splitters. Installation may download additional packages. You do **not** need to run `Activate.ps1`: the commands above call the environment's Python executable directly and avoid PowerShell script-execution-policy issues.

**Important:** A completed installation is necessary even though the small existing ChromaDB index is included in the project.

## 4. Configure the OpenAI API key privately

The application needs a private API key to generate responses and create query embeddings. **The key is intentionally not included in this GitHub submission.**

1. In VS Code, open the hidden-looking `.streamlit` folder inside `MedBridge-AI`.
2. Locate **`secrets.toml.example`**.
3. Make a copy in the same folder and rename the copy to **`secrets.toml`**.
4. Replace the example placeholder with your private API key:

```toml
OPENAI_API_KEY = "YOUR_OWN_API_KEY_HERE"
```

5. Save `secrets.toml`. **Never commit, email, or post this file**. The repository's `.gitignore` is configured to exclude it.

You may instead set the `OPENAI_API_KEY` environment variable on your own computer. Do not put actual keys in `README.md`, Python source files or commit messages.

### Optional: test your API connection

From the `MedBridge-AI` folder:

```powershell
.\.venv\Scripts\python.exe -m test_api_connection
```

This makes a small, real API request. A successful response confirms access to the configured model; failures may indicate an incorrect API key, unavailable model, internet connectivity problem, or insufficient billing/credits.

## 5. Check the medical documents and local RAG index

The academic submission includes the following PDFs in `rag_service/documents/`:

| PDF filename | Usage |
| --- | --- |
| `AHA-HBP-Categories-2025.pdf` | Active blood-pressure classification source |
| `AHA-HBP-Management-2026.pdf` | Active blood-pressure management source |
| `20-HL-8121WhatisAsthma.pdf` | Active asthma information source |
| `WES09-DASH-HBP.pdf` | Historical research document; **retired from live retrieval** |

A prebuilt local **ChromaDB** index is also included in `rag_service/storage/`. It contains indexed medical passages, so **you do not need to re-index the PDFs just to start the program**.

To inspect the existing index:

```powershell
.\.venv\Scripts\python.exe -m rag_service.diagnose_index
```

If the medical PDFs change, or the index is deleted or damaged, regenerate/update it using:

```powershell
.\.venv\Scripts\python.exe -m rag_service.ingest
```

**Note:** Re-indexing new or changed passages invokes the OpenAI embeddings API and may incur charges. Do not use `--prune-missing` unless you intentionally want missing document sources removed from the index. The former DASH brochure remains excluded from *active* retrieval by `rag_service/source_policy.py` even though its historical record may still be stored.

## 6. Run MedBridge-AI

In the VS Code terminal, from the `MedBridge-AI` folder, run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

After Streamlit starts, open a browser to:

**http://localhost:8501**

Select **English, Arabic, French, or Spanish** in the sidebar, and enter a *fictional, non-patient* medical-language question. Some responses use the retrieval database and require an internet connection and working OpenAI API credentials.

To stop the application, return to the terminal and press **Ctrl+C**.

## 7. Run automated tests

From a new VS Code terminal in the `MedBridge-AI` folder:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

These tests cover selected multilingual behavior, conversation context, retrieval, evidence checks, safety refusals, and regression scenarios. They are primarily **offline software tests**, not independent clinical validation.

You can also run the Stage 18 preflight check:

```powershell
.\.venv\Scripts\python.exe -m tools.stage18_preflight
```

The `evaluation/` folder contains historical CSV results, synthetic test cases, manual review records, and safety scenarios. Saved results document earlier testing; they are not proof of clinical safety or guaranteed performance in real situations.

## 8. Optional: open the evaluation dashboard

Keep the main app running in its own terminal if desired. Open **another** terminal in the `MedBridge-AI` folder and run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run tools/evaluation_dashboard.py --server.address 127.0.0.1 --server.port 8502
```

Open **http://localhost:8502**.

By default, the dashboard reads the saved baseline multilingual results. The later Stage 18 CSV is retained separately. The archived Stage 18 run contained a French-negation refusal that was subsequently corrected in the application, but there is **no replacement complete 19-case CSV campaign** demonstrating that all Stage 18 responses passed after the fix.

## 9. Project folder guide

```text
MedBridge-AI/
├── app.py                      Streamlit user interface
├── backend/                    Language handling, chatbot and safety logic
├── rag_service/
│   ├── documents/              Included medical reference PDFs
│   ├── storage/                Local ChromaDB vector index
│   ├── engine.py               Document retrieval and indexing logic
│   ├── ingest.py               PDF ingestion command
│   └── source_policy.py        Policy for retired documents
├── evaluation/                 Synthetic inputs and recorded evaluation results
├── tests/                      Automated software regression tests
├── tools/                      Evaluation, diagnostics and review tools
├── .streamlit/
│   ├── config.toml             Streamlit appearance configuration
│   └── secrets.toml.example    Safe key configuration template
├── requirements.txt           Python dependencies
├── test_api_connection.py     Optional API connection test
├── .gitignore                 Files Git must not upload
└── README.md                  This guide
```

## 10. Troubleshooting

| Issue | What to do |
| --- | --- |
| `py` or Python 3.13 is not recognized | Install Python 3.13 and reopen VS Code; verify `py -3.13 --version`. |
| `ModuleNotFoundError` or missing package | Run the `pip install -r requirements.txt` command from Step 3 using the project's `.venv` Python. |
| API key error | Confirm `.streamlit/secrets.toml` exists, contains the actual key, and is valid TOML. Do **not** share the contents. |
| API model unavailable or billing error | Check access, API account billing/credits and model availability for your API project. |
| No retrieved medical evidence | Confirm the three active PDFs are present and run the index diagnostic in Step 5. |
| Port `8501` is already in use | Stop the previous Streamlit process with **Ctrl+C** or change `--server.port 8501` to another free port. |
| PowerShell blocks activation of `.venv` | No activation is required when using `.\.venv\Scripts\python.exe` as shown above. |
| Repository is too large | Do not upload `.venv`, caches or your private secrets; keep the source files, PDFs, evaluation records and tests. |

## 11. Submission to the professor's repository

Follow the professor's required **fork → clone → commit → push → Pull Request** process:

1. Fork the **correct** repository from the professor's GitHub organization into your GitHub account.
2. Clone your fork onto your computer.
3. Place the **extracted `MedBridge-AI` folder and its files** in the designated project location within your fork (follow the professor's repository README; do not overwrite another group's work).
4. Verify `.streamlit/secrets.toml`, `.venv`, passwords and API keys are **not** staged.
5. From the root of the **cloned repository**, run `git status`, `git add .`, review `git diff --cached --name-only`, and commit your changes.
6. Push the commit to your fork, then open a **Pull Request** back to the professor's original repository.
7. Keep the fork and the Pull Request available until grading is complete.

**Do not upload only the ZIP file** in place of the source tree. The professor should be able to read `README.md`, inspect the medical PDFs and evaluation evidence, and run the application using the instructions above.

---

**Research limitations:** The project has not undergone independent clinical evaluation, production security review, patient consent or privacy governance, or medical-device certification. Use fictional test prompts only.
