# Emergency Dispatch Agent - 8th GBM (Campinho)

A context-aware dispatch automation system tailored for the Rio de Janeiro Military Fire Department (CBMERJ). The application processes incoming emergency descriptions via a Large Language Model (LLM) and applies deterministic logic in Python to calculate real-time Estimated Time of Arrival (ETA) by factoring in live meteorological data and historical traffic patterns.

## Features

* **Automated Fleet Selection:** Evaluates emergency reports against official CBMERJ operational doctrine to dynamically assemble the appropriate response fleet (e.g., ABT, AR, ABS, ASE).
* **Live Environmental Ingestion:** Automatically queries the OpenMeteo REST API to fetch current weather conditions (precipitation levels) at the dispatch base coordinates.
* **Deterministic Speed Degradation:** Computes ETA adjustments using localized heuristics mapped to Rio de Janeiro's predictable traffic windows (rush hours) and safe driving speeds during heavy rain.
* **Structured Data Guardrails:** Enforces deterministic JSON schemas natively via Groq's API response format, preventing parsing errors during LLM-to-Python data handshakes.

## System Architecture

The core workflow follows a multi-stage execution pipeline:
1. **Input:** The operator enters the raw radio report.
2. **Context Enrichment:** The system fetches current weather data and determines the current traffic coefficient based on the system clock.
3. **LLM Evaluation:** Llama 3.3 parses the incident, extracts geographic targets, suggests an urban route, and determines the required vehicles.
4. **Logistics Calculation:** Python calculates speed reduction factors and outputs the final individualized ETA per unit.

## Tech Stack

* **Language:** Python 3.12
* **Inference Engine:** Groq SDK (Llama 3.3 70B)
* **Data Ingestion:** Requests (HTTP Client)
* **Configuration Management:** Python-dotenv

## Installation & Setup

1. Clone the repository:
```bash
   git clone [https://github.com/phnunes-dev/emergency-dispatch-agent-8gbm.git](https://github.com/phnunes-dev/emergency-dispatch-agent-8gbm.git)
   cd emergency-dispatch-agent-8gbm
Install dependencies:

Bash
   pip install groq requests python-dotenv
Configure environment variables in a .env file:

Snippet de código
   GROQ_API_KEY=your_groq_api_key_here
Run the application:

Bash
   python Agente_despacho.py