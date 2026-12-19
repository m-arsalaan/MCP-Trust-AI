# MCP-Trust AI

**An Intelligent Red-Teaming and Evidence-Based Security Verification Framework for MCP-Enabled AI Agents**

MCP-Trust AI is a research prototype designed to assess the security of AI agents that interact with tools through the Model Context Protocol (MCP). It monitors agent activity, collects security evidence, identifies incomplete investigation traces, and uses adaptive evidence acquisition to support more informed security assessments.

The project focuses on three main capabilities: graph-based behavioral analysis, adaptive evidence selection, and uncertainty-aware security verdicts.

## Key Features

- **MCP-enabled agent:** Interacts with simulated tools through a local MCP environment.
- **Security monitoring:** Records requests, tool selections, validation, authorization, and execution events.
- **Evidence collection:** Stores security events in an SQLite database.
- **Graph-based analysis:** Represents relationships between recorded events using a directed graph.
- **Evidence gap detection:** Identifies missing or incomplete security evidence.
- **Adaptive evidence acquisition:** Retrieves additional relevant evidence within a configured evidence budget.
- **Action-aware evidence ranking:** Prioritizes evidence associated with relevant agent actions.
- **Uncertainty-aware assessment:** Produces security verdicts supported by available evidence.
- **Interactive dashboard:** Displays investigation results, evidence, graphs, and assessment details.
- **Benchmark evaluation:** Compares adaptive evidence acquisition against multiple baseline selection methods.

## System Architecture

The framework consists of the following main components:

| Component | Responsibility |
|---|---|
| `agent/` | Agent request processing and tool interaction |
| `mcp_environment/` | Simulated MCP server and tools |
| `evidence/` | SQLite-based security evidence storage |
| `ai_engine/` | Evidence selection, graph analysis, gap detection, and security assessment |
| `dashboard/` | Streamlit-based investigation dashboard |
| `evaluation/` | Benchmark experiments and comparison scripts |
| `tests/` | Unit and scenario-based tests |
| `results/` | Experimental results and evaluation data |

### Investigation Workflow

1. The user submits a request to the agent.
2. The agent selects an appropriate MCP tool.
3. Validation and authorization checks are performed.
4. Relevant events are recorded in the evidence store.
5. The analysis engine selects evidence for investigation.
6. Missing or incomplete evidence can trigger additional acquisition.
7. The framework builds an event relationship graph and evaluates the available evidence.
8. The dashboard presents the investigation results and security assessment.

## Technologies Used

- Python 3.12
- Model Context Protocol (MCP)
- FastMCP
- SQLite
- NetworkX
- Streamlit
- Pandas
- NumPy
- Pytest

## Installation

### 1. Clone the repository

    git clone https://github.com/m-arsalaan/MCP-Trust-AI.git
    cd MCP-Trust-AI

### 2. Create a virtual environment

    python -m venv .venv

### 3. Activate the environment

**Windows PowerShell:**

    .venv\Scripts\Activate.ps1

### 4. Install dependencies

    pip install -r requirements.txt

## Running the Project

### Run the MCP Agent Demonstration

From the project root directory:

    python -m tests.test_mcp_connection

This demonstration connects the agent to the local simulated MCP environment, submits a sample calendar request, displays the response, and shows the execution history.

### Launch the Dashboard

    streamlit run dashboard/app.py

Open the local URL displayed in the terminal, normally:

    http://localhost:8501

The dashboard provides an interface for examining stored security events, selecting investigation evidence, reviewing evidence gaps, and viewing the resulting security analysis.

### Run the Test Suite

    pytest -q

The test suite covers core components, evidence handling, security analysis, and agent scenarios.

## Experimental Evaluation

MCP-Trust AI includes a synthetic benchmark for evaluating evidence selection and adaptive evidence acquisition.

The benchmark compares five approaches:

1. Relevance-based selection
2. Diversity-based selection
3. Fixed action-aware selection
4. Random selection
5. Adaptive evidence acquisition

The experiment uses 30 trials across evidence budgets of 5, 10, 15, 20, 30, and 40 records.

Validation and authorization records are partially hidden from the initial investigation dataset. The adaptive approach can retrieve additional matching records from a retained evidence store, subject to the configured selection budget.

The paired comparison indicates that adaptive acquisition improves action-evidence completeness over fixed action-aware selection at several larger evidence budgets. The improvement depends on the available budget and experimental conditions.

**Important:** This is a controlled synthetic evaluation. It demonstrates the behavior of the implemented approach under the benchmark assumptions; it does not establish universal performance or real-world detection accuracy.

## Limitations

- The MCP environment uses simulated tools rather than real enterprise services.
- Benchmark datasets are synthetic and do not represent every real-world attack scenario.
- The confidence score is heuristic and should not be interpreted as a calibrated probability.
- Event relationships in the graph do not independently establish causation.
- Missing evidence does not prove that an action did not occur.
- A blocked or rejected action represents an attempted action, not necessarily a successful security violation.
- The dashboard is intended for investigation and visualization; it is not a production security operations platform.

## Project Purpose

MCP-Trust AI explores how evidence-based reasoning, graph analysis, and adaptive evidence acquisition can improve security verification for MCP-enabled AI agents, particularly when the initial investigation contains incomplete evidence.

The project is developed for academic research and demonstration purposes.
