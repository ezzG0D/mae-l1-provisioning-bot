# Contributing & Git Workflow — Mae Team (4ITB)

1. **Branching Strategy:**
   - `main` is protected and always deployable.
   - Create a feature branch for every user story:
     - `feat/webex-client` (Rei Matthew)
     - `feat/netconf-provisioning` (Jay Matthew)
     - `feat/validators-and-tests` (John Edward)
     - `ci/jenkins-pipeline` (Rei Matthew / Ezra)
2. **Commits:** Use clear, descriptive commit messages (e.g., `feat(netconf): add loopback provisioning and XML builder`).
3. **Local Testing:** Always run `python3 -m unittest discover -s tests -v` before opening a Pull Request.
4. **Pull Requests:** Every PR requires at least one teammate review and a green Jenkins CI/CD build before merging into `main`.
5. **Secrets Hygiene:** Never commit `.env`, Webex Bot tokens, or router credentials. Use `.env.example` for documentation only.
