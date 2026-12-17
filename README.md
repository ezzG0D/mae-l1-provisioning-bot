# Basic Chatbot for L1 Support Provisioning

**IT26210 (DEVASC) Alternative Assessment — Group 6: Mae Team (4ITB)**

- **Formal Project Documentation (PDF):** [docs/IT26210_MaeTeam_Formal_Documentation.pdf](docs/IT26210_MaeTeam_Formal_Documentation.pdf)
- **Video Pitch & Live Demonstration:** https://www.youtube.com/watch?v=tveBxYYzJ7s

A ChatOps-driven **Webex Teams Chatbot** built in Python that empowers Level 1 (L1) IT support technicians to execute safe, standardized network checks and basic interface provisioning on Cisco IOS XE devices using **NETCONF**, **REST APIs over HTTPS**, and an automated **Jenkins CI/CD testing pipeline**.

---

## Team Members (Mae Team — 4ITB)

| Member | Role | Key Responsibilities |
| :--- | :--- | :--- |
| **Ezra Tecson** | Scrum Leader & Release Manager | Agile sprint planning, GitHub branch protection, PR reviews, release coordination |
| **Rei Matthew De Leon** | Lead Developer & CI/CD Pipeline Engineer | Webex HTTPS REST client, `bot.py` runtime, `Jenkinsfile`, Docker & Jenkins Webex alerts |
| **Jay Matthew Ganzan** | Network Automation Developer | NETCONF (`ncclient`) IOS XE module, YANG/XML payloads, L1 diagnostics (`ping`, `subnet`) |
| **John Edward Quinao** | QA / Test Automation & Documentation | Input validators, offline mocked `unittest` suite, formal documentation & demo prep |

---

## Core Features

| Command | Description | Technology |
| :--- | :--- | :--- |
| `/help` | Displays available L1 support commands and syntax | Python, Webex REST API (HTTPS) |
| `/status` | Queries running interface configurations and operational states | NETCONF (`ncclient`) + `ietf-interfaces` YANG |
| `/provision loopback <id> <ip> [desc]` | Provisions a Loopback interface (`id` restricted to safe range `100–999`) | NETCONF `edit_config` + Input Validation |
| `/desc <interface> <description>` | Updates an interface description (e.g., linking an L1 ticket ID) | NETCONF `edit_config` |
| `/delete loopback <id>` | Safely rolls back / removes a provisioned Loopback interface (`100–999`) | NETCONF `edit_config` (`nc:operation="delete"`) |
| `/ping <host>` | Cross-platform ICMP reachability and average latency check | Python `subprocess` |
| `/subnet <cidr>` | Offline IPv4/IPv6 CIDR subnet calculator | Python `ipaddress` |

---

## Project Structure

```text
mae-l1-provisioning-bot/
├── bot.py                      # Main entrypoint (Polling mode & Flask Webhook mode)
├── src/
│   ├── config.py               # Environment & .env configuration loader
│   ├── validators.py           # Strict input sanitization & L1 safety guardrails
│   ├── diagnostics.py          # Cross-platform ping & offline CIDR subnet analyzer
│   ├── netconf_service.py      # Cisco IOS XE NETCONF client & YANG/XML builders
│   ├── webex_client.py         # Webex Teams REST API (HTTPS) client
│   └── command_router.py       # Slash-command parser & Markdown response formatter
├── tests/                      # Offline mocked unittest suite (25+ test cases)
├── Jenkinsfile                 # Declarative Jenkins CI/CD pipeline + Webex build alerts
├── Dockerfile                  # Containerized runtime for repeatable builds
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── BACKLOG.md                  # Agile Scrum Product Backlog
└── CONTRIBUTING.md             # Git branching & Pull Request workflow
```

---

## Quick Start

### 1. Clone & Install
```bash
git clone https://github.com/ezzG0D/mae-l1-provisioning-bot.git
cd mae-l1-provisioning-bot
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
```bash
cp .env.example .env
```
Edit `.env` with your `WEBEX_BOT_TOKEN`, `WEBEX_ROOM_ID`, and Cisco IOS XE NETCONF credentials (defaults to the Cisco DevNet Always-On IOS XE Sandbox).

### 3. Run Automated Unit Tests (Offline)
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

### 4. Start the Chatbot
```bash
python3 bot.py
```
Then open your Webex Space and type `/help` or `/status`.

---

## Jenkins CI/CD Pipeline

The included `Jenkinsfile` automates:
1. **Checkout** from GitHub.
2. **Build & Install Dependencies** inside an isolated Python virtual environment.
3. **Syntax Check** across `bot.py`, `src/`, and `tests/`.
4. **Automated Unit Tests** (`unittest` with mocks — runs deterministically offline).
5. **Container Build Verification** via `Dockerfile` (when Docker is available on the agent).
6. **Webex Build Notification** posting `SUCCESS` or `FAILURE` results directly into Mae Team's Webex Space over HTTPS.
