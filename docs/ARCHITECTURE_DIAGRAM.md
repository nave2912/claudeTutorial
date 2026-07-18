# Architecture / Network Diagrams

All diagrams are written in [Mermaid](https://mermaid.js.org/) and will
render natively on GitHub.

## 1. System / Component Diagram

```mermaid
flowchart LR
    User(["User"])

    subgraph AgentProcess["Calculator Agent Process (python -m src.main)"]
        Agent["CalculatorAgent\nsrc/agents/calculator_agent.py"]
        ToolClient["CalculatorToolClient\nsrc/tools/calculator/client.py"]
        Agent -->|"await tool.call(**kwargs)"| ToolClient
    end

    subgraph ServiceProcess["Calculator Service Process (uvicorn, port 8001)"]
        API["FastAPI app\nsrc/tools/calculator/service.py"]
        Logic["compute()\nbusiness logic"]
        API --> Logic
    end

    Claude(["Anthropic API\n(Claude, tool-use)"])

    User -->|"natural language query"| Agent
    Agent <-->|"HTTPS: messages.create()\ntools + conversation"| Claude
    ToolClient <-->|"HTTP/JSON\nPOST /calculate"| API
    Agent -->|"final text answer"| User
```

## 2. Request/Response Sequence Diagram

```mermaid
sequenceDiagram
    participant U as User
    participant A as CalculatorAgent
    participant C as Claude (Anthropic API)
    participant TC as CalculatorToolClient
    participant S as Calculator Service (FastAPI)

    U->>A: "What is 12 times 7?"
    A->>C: messages.create(system, tools=[calculate], messages)
    C-->>A: stop_reason = tool_use\n{name: calculate, input: {operation: multiply, a: 12, b: 7}}
    A->>TC: call(operation="multiply", a=12, b=7)
    TC->>TC: validate CalculationRequest (local)
    TC->>S: POST /calculate {operation, a, b}
    S->>S: validate request (Pydantic)
    S->>S: compute("multiply", 12, 7)
    S-->>TC: 200 {operation, a, b, result: 84}
    TC-->>A: {"operation": "multiply", ..., "result": 84}
    A->>C: messages.create(... tool_result: "84" ...)
    C-->>A: stop_reason = end_turn, text: "12 times 7 is 84."
    A-->>U: "12 times 7 is 84."
```

## 3. Error-Handling Flow (divide by zero example)

```mermaid
sequenceDiagram
    participant A as CalculatorAgent
    participant TC as CalculatorToolClient
    participant S as Calculator Service

    A->>TC: call(operation="divide", a=1, b=0)
    TC->>S: POST /calculate {operation: divide, a: 1, b: 0}
    S->>S: compute() raises ValidationError("Cannot divide by zero.")
    S-->>TC: 400 {"detail": "Cannot divide by zero."}
    TC-->>A: raises ValidationError("Cannot divide by zero.")
    A->>A: caught in _execute_tool(), converted to tool_result text
    A->>A: "Error: Cannot divide by zero." fed back to Claude
    Note over A: Claude then explains the error to the user in natural language
```

## 4. Deployment / Network View

```mermaid
flowchart TB
    subgraph Host["Local machine (or separate hosts in production)"]
        subgraph Proc1["Process: Calculator Agent\n(no listening port)"]
            direction TB
            A2[main.py]
        end
        subgraph Proc2["Process: Calculator Service\n127.0.0.1:8001"]
            direction TB
            S2[uvicorn / FastAPI]
        end
    end
    Ext["Anthropic API\napi.anthropic.com"]

    A2 -- "outbound HTTPS" --> Ext
    A2 -- "outbound HTTP :8001" --> S2
```

## 5. Extensibility View (adding a second agent/tool)

```mermaid
flowchart LR
    subgraph Agents["src/agents/"]
        CA["CalculatorAgent"]
        WA["WeatherAgent\n(future)"]
        Base1["BaseAgent (ABC)"]
        CA -.implements.-> Base1
        WA -.implements.-> Base1
    end

    subgraph Tools["src/tools/"]
        CT["CalculatorToolClient"]
        WT["WeatherToolClient\n(future)"]
        Base2["ToolClient (ABC)"]
        CT -.implements.-> Base2
        WT -.implements.-> Base2
    end

    CA --> CT
    WA --> WT
    WA -.optionally.-> CT
```
