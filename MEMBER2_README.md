# ONBOARDIQ
ONBOARDIQ
# Member 2 – Agentic AI & API Automation

## Overview
This module handles employee onboarding requests by identifying user intent and executing appropriate functions.

## Features
1. Intent classification
2. Policy question handling
3. Software access ticket generation
4. Mentor meeting scheduling
5. Onboarding checklist generation
6. Checklist task updating

## Project Structure

agent/
├── __init__.py
├── agent.py
├── intent_classifier.py
├── tools.py
├── ticket_api.py
├── calendar_api.py
└── checklist.py

## Technologies
- Python
- Regular Expressions
- Datetime
- UUID

## Main Function

```python
from agent.agent import process_request

result = process_request("I need GitHub access", "EMP101")
print(result)