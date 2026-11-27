# MCP OWASP Top 10 Security Guidance for Azure

Use this guide to design, build, and govern Model Context Protocol (MCP) systems on Microsoft Azure. It aligns with the [OWASP MCP Top 10, 2025 edition](https://owasp.org/www-project-mcp-top-10/) and MCP specification 2026-07-28.

**[Read the live guide](https://microsoft.github.io/mcp-azure-security-guide/)**

## Start here

Open the section that matches your role:

- **[Start here](https://microsoft.github.io/mcp-azure-security-guide/start/).** Role-based reading paths and the printable baseline checklist.
- **[OWASP MCP Top 10](https://microsoft.github.io/mcp-azure-security-guide/mcp/).** All 10 risks mapped to Azure services, OWASP crosswalks, and disclosed incidents.
- **[Adoption journey](https://microsoft.github.io/mcp-azure-security-guide/adoption/).** Guidance for deciding when to use MCP, migrating APIs, and building, deploying, operating, and governing MCP servers on Azure.
- **[Workshop labs](https://microsoft.github.io/mcp-azure-security-guide/workshop/).** Hands-on Sherpa camps paired with the guide's risk pages.

[![Try the MCP implementation security review skill](.github/images/banner.gif)](skills/mcp-implementation-security-review/SKILL.md)

Install the [MCP implementation security review skill](skills/mcp-implementation-security-review/SKILL.md) in your AI coding agent:

```bash
npx skills add microsoft/mcp-azure-security-guide --skill mcp-implementation-security-review
```

## OWASP MCP Top 10 coverage

Each risk page covers threat mechanics, a real-world scenario, Azure controls, checked implementation snippets, detection queries, and a review checklist:

- **MCP01.** Token Mismanagement and Secret Exposure
- **MCP02.** Privilege Escalation via Scope Creep
- **MCP03.** Tool Poisoning
- **MCP04.** Software Supply Chain Attacks and Dependency Tampering
- **MCP05.** Command Injection and Execution
- **MCP06.** Intent Flow Subversion
- **MCP07.** Insufficient Authentication and Authorization
- **MCP08.** Lack of Audit and Telemetry
- **MCP09.** Shadow MCP Servers
- **MCP10.** Context Injection and Over-Sharing

## Local development

Install the pinned documentation dependencies in a Python 3.12 virtual environment and run ProperDocs:

```bash
pip install -r requirements-docs.txt
python -m properdocs serve
python -m properdocs build --strict
```

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) for the repository layout, data schemas, tokens and markers, diagram style guide, verification checks, and release workflows.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
