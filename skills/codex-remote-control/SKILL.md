---
name: codex-remote-control
description: Set up or troubleshoot Codex mobile access to an SSH host, including remote-control authentication, enrollment, proxy inheritance, and missing remote sessions, while preserving custom model API configuration. Use for Codex remote access rather than generic SSH or remote desktop setup.
---

# Codex Remote Control

Enable access to an existing remote Codex environment without silently changing its model provider or interrupting work. This skill covers setup and diagnosis; persistent proxy configuration is a separate task, not a promised result.

## Establish the actual environment

Inspect before asking for discoverable facts. Obtain the intended host and proxy from the user or their existing configuration; never reuse addresses or credentials from an example. Determine:

- Which component is in use: official desktop app, CLI/app-server, or a third-party UI; mobile and desktop versions; remote CLI version and supported commands.
- The remote login user, effective `CODEX_HOME`, selected profile, provider, model, credential mechanism, and the process actually serving the desktop connection.
- Whether that process is a managed daemon or a separately launched app-server, which socket it owns, and whether any tasks are running on the host.

Consult current official documentation when command support or product behavior is unclear. Check the installed CLI's help before using version-dependent daemon commands. Do not assume a third-party UI implements the official workflow.

Keep three checks separate: desktop-to-host SSH access, ChatGPT identity/device enrollment for remote control, and host-to-model-provider authentication. A working SSH connection or a signed-in desktop does not prove the remote host is enrolled for mobile access.

## Diagnose the failing layer

Read the relevant error from logs; a generic “Couldn't update signed-in device availability” toast is insufficient. Use [troubleshooting](references/troubleshooting.md) for error-specific next actions and the version-qualified command examples.

Inspect authentication without printing secrets. Report provider IDs, authentication field names, credential presence and auth mode, not header values, token contents, full environment dumps or raw auth files.

- Preserve working custom headers or `env_key` credentials when they are independent of OpenAI login. Do not migrate them merely to enable remote control.
- A provider with `requires_openai_auth = true` uses OpenAI authentication and ignores `env_key`. Before changing its login, establish how the gateway authenticates and whether the transition changes model credentials. Do not blindly flip this flag or replace the provider.
- Back up configuration and any existing auth state with restricted permissions before authorized changes. Compare against the current configuration again before restoring anything: intervening user edits must survive.

## Apply the smallest authorized change

1. If remote ChatGPT authentication is missing, initiate a supported login and let the user complete browser/device authorization with the intended account and workspace. Use a user-approved proxy where needed; diagnose a 403 before retrying and respect service access restrictions.
2. If the serving process lacks the required proxy, arrange a safe restart. Confirm all host tasks are idle, not just the initially monitored chat. If activity is unknown, do not infer idleness from a missing UI entry. Honor a request to wait; use a follow-up capability only when available and authorized.
3. Prevent competing launches: temporarily disconnect the desktop's SSH connection when auto-reconnect can claim the socket. Prefer supported lifecycle commands. A non-managed server requires identifying its owner, active work and exact process before a targeted graceful stop; never kill all Codex processes or delete a live socket.
4. Pass the proxy environment to **every command that may start a process**, including `enable-remote-control`, `start`, `restart` and bootstrap commands. Inspect the resulting daemon's environment, not just the invoking shell. Enabling remote control itself may restart the daemon.
5. Reuse the existing user, home, socket and session store. Verify enrollment/pairing, reconnect the desktop, and have the user complete phone pairing when needed. If computer-use tools prohibit operating the app, ask for the specific click; do not work around that restriction.

After a failed retry, inspect the new error and process owner before another mutation. Stop dependent changes for unresolved provider compatibility, active work, access-policy errors, or a user-only authorization step. Do not repeatedly restart or switch billing routes to make a check pass.

## Verify and report precisely

Report these results separately:

- Remote ChatGPT authentication succeeded.
- The actual serving process has the intended proxy; registration/pairing requests succeed.
- A short, tool-free model request succeeds through the original provider. State any per-request model override; do not overwrite a newer default model.
- The phone discovers the intended host and opens an existing conversation, confirmed by the user when no phone control is available.
- If mobile command execution is requested, verify its remote hostname/work directory separately; opening a chat does not prove command execution.

Record configuration changes and unresolved checks. Distinguish model errors from optional ChatGPT connector errors. Never claim persistence from a process-local `export`, a successful restart, or enrollment alone. Do not publish pairing codes, private endpoints, backup credentials or raw diagnostics into repository artifacts. Short-lived codes may be shown to the user for the active pairing flow.
