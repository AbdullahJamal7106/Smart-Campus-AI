# Smart Campus AI Decision Support and Automation System

An intelligent campus assistant and decision support system built with Streamlit, Artificial Neural Networks (ANN), First-Order Logic (FOL), Constraint Satisfaction Problems (CSP), and Graph-based Campus Navigation (BFS, UCS, A*) with an interactive 3D campus viewer.

---

## 👥 Team Work Distribution

| Member | Role | Core Modules & Responsibilities |
| :--- | :--- | :--- |
| **Member 1 (Team Lead)** | Backend & Neural Intelligence Lead | • Input & Preprocessing (`preprocessing.py`)<br>• Request Router (`router.py`)<br>• ANN Priority Module (`ann_model.py`)<br>• Central Streamlit Application & Dashboard (`app.py`, `ui_theme.py`)<br>• 3D Campus Modeling & Assets Integration |
| **Member 2** | Logic, Rules & Scheduling Specialist | • First-Order Logic & Knowledge Base Gatekeeper (`logic_kb.py`)<br>• CSP Room & Slot Scheduler (`csp_scheduler.py`)<br>• Eligibility Feedback & Alerts UI (`ui_member2.py`) |
| **Member 3** | Navigation & Aggregation Specialist | • Campus Graph Search Algorithms: BFS, UCS, A* (`search_nav.py`)<br>• Output Aggregation & XAI (`response_layer.py`)<br>• Interactive 3D Route Display & Result Cards (`ui_components.py`) |

---

## 🛠️ Project Architecture

```
smart_campus_ai/
│
├── .streamlit/
│   └── config.toml          # Custom theme settings
├── modules/
│   ├── __init__.py
│   ├── preprocessing.py     # Member 1: Input cleaning & normalization
│   ├── router.py            # Member 1: Control-flow request router
│   ├── ann_model.py         # Member 1: Perceptron & MLP urgency classifier
│   ├── logic_kb.py          # Member 2: FOL rules & eligibility gatekeeper
│   ├── csp_scheduler.py     # Member 2: Constraint satisfaction room scheduler
│   ├── ui_member2.py        # Member 2: Rules inspector & schedule UI
│   ├── search_nav.py        # Member 3: BFS, UCS, A* navigation algorithms
│   ├── response_layer.py    # Member 3: Final response aggregator & XAI
│   ├── ui_components.py     # Member 3: Interactive 3D campus viewer & cards
│   └── ui_theme.py          # Shared UI styles & dashboard theme
├── static/
│   ├── hdr/                 # Campus environment lighting
│   └── models/              # 3D GLB campus building & character models
├── test_member1.py          # Member 1 unit tests
├── test_member2.py          # Member 2 unit tests
├── test_search_nav.py       # Member 3 unit tests
├── app.py                   # Main Streamlit web application
├── requirements.txt         # Required Python packages
└── README.md                # Project documentation
```

---

## 🚀 Setup & Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd smart_campus_ai
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows:
   .\venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Streamlit application:**
   ```bash
   streamlit run app.py
   ```
