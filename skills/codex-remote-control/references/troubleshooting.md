# Remote-control troubleshooting

These operational behaviors were observed with Codex CLI/app-server **0.163.0** on Linux and a Mac desktop client on 2026-10-24. Confirm the installed command surface before reuse. The reference is not a deployment script; choose only the steps relevant to the current error.

## Error progression

| Evidence | Meaning to establish | Next action |
| --- | --- | --- |
| `remote control requires ChatGPT authentication` | The remote server lacks a usable ChatGPT identity even if the desktop is signed in | Inspect remote auth mode and provider compatibility; initiate remote login |
| Device-code request returns 403 | HTTP denial; reason is not yet known | Inspect the error; do not assume that changing browsers fixes it |
| Token exchange reports `Country, region, or territory not supported` | The authentication service rejected that request's region | Verify deployment/egress eligibility and organization-approved routing; do not prescribe access-control evasion |
| Enrollment URL fails with `error sending request` | Transport failed after the authentication prerequisite | Check DNS, TLS and the serving process's proxy environment |
| `app-server control socket is already in use` | Another process owns the socket | Identify it; desktop auto-reconnect may have won the startup race |
| `app server is running but is not managed by codex app-server daemon` | Managed lifecycle commands do not own the listener | Confirm identity and idleness before stopping only that listener |
| Enable command says `enabled`, but phone access fails | Configuration was enabled; enrollment or pairing may still be incomplete | Check runtime state and pairing response rather than trusting the command label |

The desktop connection details may label the control “Available from signed-in devices,” “Control from phone or other device,” or “Allow connections.” Enrolling the desktop itself does not necessarily enroll its SSH hosts. Follow the actual version's UI and pairing behavior.

## Authentication routing

A custom provider can retain provider-specific HTTP headers or environment-key authentication while ChatGPT login supports remote control. This was verified for one custom-header gateway; it is not a guarantee for every gateway.

`requires_openai_auth = true` opts into OpenAI authentication and ignores `env_key`. A saved API-key login also shares the Codex authentication mechanism with ChatGPT login. Treat either case as a compatibility question before changing credentials. Never copy an auth file over an existing remote login as an unexplained shortcut.

Back up existing configuration/auth state with mode 0600 inside a mode-0700 directory; do not print auth files. Record the configuration digest and relevant redacted fields. If the digest later differs, inspect the field-level difference instead of blindly restoring the backup.

## Login and proxy scope

Use the actual remote account and effective `CODEX_HOME`. SSH noninteractive shells may lack the Node or Codex PATH; a verified login-shell invocation such as `bash -lc` can resolve that.

The following is a **placeholder example inside the remote shell**, not a fixed organization setting:

```bash
export HTTP_PROXY=http://proxy.example:3128
export HTTPS_PROXY="$HTTP_PROXY"
export http_proxy="$HTTP_PROXY"
export https_proxy="$HTTPS_PROXY"
export NO_PROXY=localhost,127.0.0.1,internal.example
export no_proxy="$NO_PROXY"
codex login --device-auth
```

Use the user's approved proxy. Typical `NO_PROXY` entries are hosts/IPs, not URLs with schemes and paths; check the client's semantics and intended direct routes before normalizing existing values. A successful request does not prove the bypass list matched. The provider's network route may also be affected, so retest it.

If supported device authorization is unavailable for a reason other than an access-policy rejection, standard `codex login` can use a temporary SSH localhost callback forward. Confirm the callback address/port from the installed CLI, check for local port conflicts, and close the forwarding connection afterward. Browser completion alone does not prove the remote token exchange succeeded.

## Managed daemon lifecycle and the reconnect race

With tasks idle and desktop auto-reconnect temporarily disabled, inspect:

```bash
codex app-server daemon --help
codex app-server daemon version
```

On the observed version, a managed restart could lose the socket to a desktop-launched server while the old process shut down. The restart command reported a spawned process, but that process immediately exited because the socket was occupied. Verify that the reported process survives and owns the expected socket.

Use the same proxy-bearing environment for the relevant lifecycle command:

```bash
# In the remote shell that already has the intended proxy exports:
codex app-server daemon enable-remote-control
codex app-server daemon version
codex remote-control pair --json
```

If an explicit start or restart is needed, run it in that environment too. Do not unconditionally restart again after enable: first inspect whether it already started/restarted a healthy process. Keep the installed version, effective home and session store unchanged unless the user requested otherwise.

On Linux, read only the expected proxy entries from `/proc/<verified-pid>/environ` and compare them to the intended values. Avoid dumping the full environment; authenticated proxy URLs themselves may contain secrets, so report value matches or redact credentials. Also verify the executable/arguments and current socket owner. A healthy `pair` response containing an environment ID and expiring pairing code is stronger evidence than an `enabled` flag, but phone verification is still needed.

## Model and mobile verification

For an existing provider, use a short request that does not invoke tools or read files:

```bash
codex exec --ephemeral --skip-git-repo-check --sandbox read-only \
  -C /tmp 'Do not use tools or read files. Reply exactly API_ROUTE_OK.'
```

Check the reported provider/model and the actual response. If the default model changed during the setup, preserve it; use a documented per-request `-m` override only when testing the earlier model is appropriate. This request still consumes model tokens. Optional ChatGPT connector errors do not automatically mean the custom model route failed.

Reconnect the desktop to the existing host and ask the user to verify that the phone opens an existing chat. Only report remote command execution as verified after a phone-originated read-only hostname/work-directory check.

## Persistence boundary and rollback

Shell exports persist in the spawned process, not necessarily across desktop launches, daemon updates, service restarts or machine reboots. Persistent service integration is outside this skill's verified workflow. State that limitation and treat persistence as a separately scoped implementation with restart/upgrade validation.

If a change breaks a previously working route, compare current state with the restricted backup, undo only this task's changes, and retest. Logging out can affect other users of the same Codex home; do not automatically remove a valid new login when an unrelated optional connector fails. Never restore older provider/model settings over intervening user changes.

## Official references

- [Authentication and custom providers](https://learn.chatgpt.com/docs/auth)
- [Remote connections and phone setup](https://learn.chatgpt.com/docs/remote-connections)
- [CLI command reference](https://learn.chatgpt.com/docs/cli/reference)
