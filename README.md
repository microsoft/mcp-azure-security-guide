# MCP OWASP Top 10 Security Guidance for Azure

Practical security guidance for designing, building, and governing Model Context Protocol (MCP) systems on Microsoft Azure, aligned with the [OWASP MCP Top 10](https://owasp.org/www-project-mcp-top-10/) and MCP specification 2026-07-28.

**[Read the live guide](https://microsoft.github.io/mcp-azure-security-guide/)**

## Start here

Begin with the section that matches your role:

- **[Start here](https://microsoft.github.io/mcp-azure-security-guide/start/).** Role-based reading paths and the printable baseline checklist.
- **[OWASP MCP Top 10](https://microsoft.github.io/mcp-azure-security-guide/mcp/).** All ten risks mapped to Azure services, OWASP crosswalks, and disclosed incidents.
- **[Adoption journey](https://microsoft.github.io/mcp-azure-security-guide/adoption/).** Guidance from deciding when to use MCP through building, deploying, operating, and governing servers on Azure.
- **[Workshop labs](https://microsoft.github.io/mcp-azure-security-guide/workshop/).** Hands-on Sherpa camps paired with the guide's risk pages.

[![Try the MCP Implementation Security Review skill](.github/images/banner.gif)](skills/mcp-implementation-security-review/SKILL.md)

Install the [MCP Implementation Security Review skill](skills/mcp-implementation-security-review/SKILL.md) in your AI coding agent:

```bash
npx skills add microsoft/mcp-azure-security-guide --skill mcp-implementation-security-review
```

## OWASP MCP Top 10 coverage

Each risk page covers threat mechanics, a real-world scenario, Azure controls, verified implementation snippets, detection queries, and a review checklist:

- **MCP01**: Token Mismanagement and Secret Exposure
- **MCP02**: Privilege Escalation via Scope Creep
- **MCP03**: Tool Poisoning
- **MCP04**: Software Supply Chain Attacks and Dependency Tampering
- **MCP05**: Command Injection and Execution
- **MCP06**: Intent Flow Subversion
- **MCP07**: Insufficient Authentication and Authorization
- **MCP08**: Lack of Audit and Telemetry
- **MCP09**: Shadow MCP Servers
- **MCP10**: Context Injection and Over-Sharing

## Local development

Install the pinned documentation dependencies in a Python 3.12 virtual environment and run MkDocs:

```bash
pip install -r requirements-docs.txt
python -m mkdocs serve
python -m mkdocs build --strict
```

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) for repository layout, data schemas, tokens and markers, the diagram style guide, verification checks, and release workflows.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
