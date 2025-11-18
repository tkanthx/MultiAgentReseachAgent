# Workflow Graph Description

## Overview
This graph represents a **multi-agent orchestration workflow** where tasks flow from planning → execution → synthesis, with specialized sub-agents handling research, chart generation, and summarization.

---

## Components

### 1. Planner
- Responsible for task planning and breaking down objectives.
- First node after `__start__`.

### 2. Executor
- Executes tasks based on the plan.
- Delegates work to specialized agents when required.

### 3. Web Researcher (Sub-Agent)
- Performs online research tasks.
- Contains its own workflow:
  - `__start__ → agent → tools → __end__`

### 4. Chart Generator (Sub-Agent)
- Generates data visualizations and charts.
- Workflow:
  - `__start__ → agent → tools → __end__`

### 5. Chart Summarizer (Sub-Agent)
- Provides concise summaries of generated charts.
- Structure:
  - `agent` only (no extended flow).

### 6. Synthesizer
- Collects outputs from Executor, Researcher, and Chart Generator.
- Merges them into a final structured result.

### 7. Start & End Nodes
- `__start__` marks workflow initiation.
- `__end__` marks workflow completion.

---

## Execution Flow
1. `__start__` → Planner → Executor
2. Executor may:
   - Call **Web Researcher** for information gathering
   - Call **Chart Generator** for visualizations
   - Use **Chart Summarizer** for chart insights
3. Synthesizer integrates outputs.
4. Final result flows to `__end__`.

---

## Purpose
This graph is useful for:
- Automating multi-step workflows with research + visualization.
- Coordinating multiple AI agents in a structured pipeline.
- Producing research-backed, visualization-supported synthesized outputs.