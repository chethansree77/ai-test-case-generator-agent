# 🤖 AI Test Case Generator Agent

An AI-powered test case generation application that converts software requirements into structured test cases. The application uses a local LLM through Ollama to generate test cases, analyze them, and help manage test case history.

## 📌 Project Overview

Creating test cases manually can be time-consuming and repetitive. This project uses an AI agent to automate test case generation from user-provided software requirements.

Users can enter requirements, generate test cases, review and analyze the results, and export test cases for further use.

The project uses a locally running AI model through Ollama, making it possible to experiment with AI-powered test case generation without relying on paid APIs.

## ✨ Features

- 📝 Generate test cases from software requirements
- 🤖 AI-powered test case generation using a local LLM
- 🔍 Analyze and review generated test cases
- 🧪 Support for different test scenario types
- 📋 Structured test case output
- 📜 Save and search test case history
- 🔄 Correct and improve generated test cases
- 📥 Export test cases to CSV
- 🖥️ Interactive Streamlit user interface
- 🗄️ SQLite database for storing test case history
- 🆓 Local AI model support using Ollama

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend application logic |
| Streamlit | Web-based user interface |
| Ollama | Running local AI models |
| Gemma 3:1B | Local language model |
| SQLite | Database and history storage |
| CSV | Test case export |
| Git & GitHub | Version control and project hosting |

## 📂 Project Structure

```text
ai-test-case-generator-agent/
│
├── app.py
├── agent.py
├── test_case_generator.py
├── test_analysis_correction.py
├── database.py
├── export_utils.py
├── prompts.py
│
├── test_parser.py
├── test_export.py
├── test_history_search.py
│
├── requirements.txt
├── README.md
└── .gitignore
```

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/chethansree77/ai-test-case-generator-agent.git
```

### 2. Navigate to the project directory

```bash
cd ai-test-case-generator-agent
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the virtual environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

## 🤖 Set Up Ollama

This project uses Ollama to run the AI model locally.

1. Install Ollama from:

   https://ollama.com/

2. Download the Gemma 3 1B model:

```bash
ollama pull gemma3:1b
```

3. Start Ollama:

```bash
ollama serve
```

Make sure Ollama is running before starting the application.

## 🚀 Run the Application

Start the Streamlit application:

```bash
streamlit run app.py
```

The application will open in your browser.

## 🔄 How It Works

```text
User enters software requirements
            ↓
       Streamlit UI
            ↓
       AI Agent Layer
            ↓
   Test Case Generation
            ↓
   Local LLM using Ollama
            ↓
   Generated Test Cases
            ↓
  Analysis and Correction
            ↓
   Save to SQLite History
            ↓
       Export to CSV
```

## 🧪 Testing

The project includes test files for different components:

```bash
python -m pytest
```

Individual test files can also be executed:

```bash
python test_parser.py
python test_export.py
python test_history_search.py
```

## 💡 Example Use Case

### Requirement

An online shopping cart system should allow users to:

- Add products to the cart
- Remove products from the cart
- Display product name, price, and quantity
- Calculate the total price
- Support decimal prices
- Prevent negative prices
- Prevent zero or negative quantities
- Support multiple products
- Display an empty cart message

### Generated Test Cases

The AI agent can generate test scenarios covering:

- Adding a product successfully
- Removing a product
- Updating product quantity
- Calculating cart total
- Handling decimal prices
- Validating negative prices
- Validating invalid quantities
- Managing multiple products
- Handling an empty cart

## 🔒 Privacy and AI Model

The application is designed to use a local AI model through Ollama. This allows users to run the model on their own computer instead of depending on paid cloud AI APIs.

## 🔮 Future Improvements

- Support additional local LLM models
- Improve test case generation accuracy
- Add more test case formats
- Add test case prioritization
- Improve duplicate test case detection
- Add advanced requirement analysis
- Improve the user interface and reporting

## 👩‍💻 Author

**Chethana Sai Sree**

GitHub: https://github.com/chethansree77

---

⭐ If you find this project useful, feel free to explore it and give it a star!
