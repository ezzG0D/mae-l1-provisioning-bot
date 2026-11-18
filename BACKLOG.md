# Product Backlog — Mae Team (4ITB)
**Project:** Basic Chatbot for L1 Support Provisioning (IT26210 DEVASC Alternative Assessment)

Priority: **H** = High, **M** = Medium, **L** = Low.

| ID | User Story | Priority | Story Points | Sprint | Status |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **US-01** | As an L1 technician, I want to type `/help` in Webex Teams so I can see all supported provisioning commands and examples. | H | 2 | Sprint 1 | Done |
| **US-02** | As an L1 technician, I want to type `/status` so the bot retrieves router interface states via NETCONF without needing CLI/SSH access. | H | 3 | Sprint 1 | Done |
| **US-03** | As an L1 technician, I want to provision a Loopback interface (`/provision loopback <id> <ip> [desc]`) via NETCONF with safe ID guardrails (`100–999`). | H | 5 | Sprint 2 | Done |
| **US-04** | As an L1 technician, I want to update an interface description (`/desc <iface> <text>`) so I can tag ports with L1 support ticket numbers. | H | 3 | Sprint 2 | Done |
| **US-05** | As an L1 technician, I want to roll back a provisioned Loopback (`/delete loopback <id>`) via NETCONF when testing is complete. | M | 2 | Sprint 2 | Done |
| **US-06** | As an L1 technician, I want `/ping <host>` and `/subnet <cidr>` diagnostics inside Webex so I can troubleshoot connectivity before provisioning. | M | 3 | Sprint 2 | Done |
| **US-07** | As a QA engineer, I want offline mocked unit tests covering validators, NETCONF XML, Webex HTTPS calls, and command routing so tests run reliably in CI. | H | 3 | Sprint 2 | Done |
| **US-08** | As a DevOps engineer, I want a Jenkins CI/CD pipeline (`Jenkinsfile`) that tests every GitHub push and posts build results to Webex Teams. | H | 5 | Sprint 3 | Done |
| **US-09** | As a security lead, I want strict input validation and `.env` secret management so no tokens are committed and XML/command injection is blocked. | H | 2 | Sprint 3 | Done |
| **US-10** | As an L2 engineer, I want role-based access control (RBAC) restricting `/delete` to approved Webex emails *(Future Enhancement)*. | L | 3 | Future | Backlog |
